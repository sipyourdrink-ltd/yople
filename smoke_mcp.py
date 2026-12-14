"""Exercise both catalog interfaces using a temporary fixture and real MCP stdio."""

import asyncio
import hashlib
import json
import shutil
import sys
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from mcp import ClientSession, MCPError, StdioServerParameters, stdio_client


def fixture(root: Path) -> None:
    (root / "workflows").mkdir()
    rows = []
    for slug in ("invoice-review", "invoice-tax", "invoice-total", "invoice-date"):
        scenarios = [
            {
                "id": "01-" + slug,
                "department": "finance",
                "title": "Invoice café " + slug,
                "workflow": slug,
                "sop": "DEMO-01",
            }
        ]
        card = {
            "id": slug,
            "scenarios": scenarios,
            "brief": None,
            "stages": [],
            "plan_hash": "a" * 64,
            "case": {"case": "Demo only.", "gap": "HIDDEN", "check": "HIDDEN"},
            "answer": "HIDDEN",
        }
        raw = json.dumps(card, ensure_ascii=False).encode("utf-8")
        path = f"workflows/{slug}.json"
        (root / path).write_bytes(raw)
        rows.append(
            {
                "id": slug,
                "kind": "graph",
                "scenarios": scenarios,
                "path": path,
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    index = {"version": 1, "source": "https://example.org/catalog", "workflows": rows}
    (root / "index.json").write_text(json.dumps(index), encoding="utf-8")


async def smoke(root: Path) -> None:
    fixture(root)
    script = shutil.copy(Path(__file__).with_name("catalog_mcp.py"), root)
    shutil.copy(Path(__file__).with_name("catalog_search.py"), root)
    params = StdioServerParameters(
        command=sys.executable, args=["-B", script], cwd=root.parent
    )
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        init = await client.initialize()
        tools = (await client.list_tools()).tools
        assert {x.name for x in tools} == {"search_workflows", "get_workflow", "search_library", "get_record"}
        assert all(x.annotations.read_only_hint for x in tools)

        async def search(query, **kwargs):
            result = await client.call_tool(
                "search_workflows", dict(query=query, **kwargs)
            )
            assert not result.is_error
            return result.structured_content["rows"]

        assert len(await search("invoice")) == len(await search("счёт", limit=99)) == 3
        assert len(await search("café", limit=1)) == 1
        assert await search("qzxk") == await search("") == []
        assert await search("invoice", limit=0) == []
        slug = "invoice-review"
        assert (await search(slug))[0]["id"] == slug
        result = await client.call_tool("get_workflow", {"id": slug})
        assert not result.is_error and result.structured_content["id"] == slug
        assert "HIDDEN" not in result.model_dump_json()
        for bad in ("invoice", "../index", "unknown"):
            assert (await client.call_tool("get_workflow", {"id": bad})).is_error
        assert "catalog://index" in {
            str(x.uri) for x in (await client.list_resources()).resources
        }
        templates = (await client.list_resource_templates()).resource_templates
        assert "catalog://workflows/{id}" in {str(t.uri_template) for t in templates}
        manifest = await client.read_resource("catalog://index")
        assert len(json.loads(manifest.contents[0].text)["workflows"]) == 4
        uri = f"catalog://workflows/{slug}"
        card = await client.read_resource(uri)
        assert json.loads(card.contents[0].text) == result.structured_content
        (root / f"workflows/{slug}.json").write_bytes(b"{}")
        failed = await client.call_tool("get_workflow", {"id": slug})
        assert failed.is_error and "digest mismatch" in failed.content[0].text
        try:
            await client.read_resource(uri)
        except MCPError:
            pass
        else:
            raise AssertionError("Resource served a modified card")
        print(f"PASS stdio, mcp {version('mcp')}, protocol {init.protocol_version}")


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        asyncio.run(smoke(Path(temp)))
