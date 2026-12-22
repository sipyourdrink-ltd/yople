"""Verify exported content. Optional --mcp additionally tests local stdio calls."""

import argparse
import asyncio
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def read(path, digest=None):
    p = ROOT / path
    ensure(p.resolve() == p and ROOT in p.resolve().parents, "Unexpected path")
    raw = p.read_bytes()
    if digest:
        ensure(hashlib.sha256(raw).hexdigest() == digest, f"Changed file {path}")
    return json.loads(raw)


def verify():
    idx = read("index.json")
    directory = read("departments.json", idx["directory_sha256"])
    ensure(directory["departments"] == idx["departments"], "Bad directory")
    found = {"index.json", "departments.json"}
    cards = {}
    for group in ("roles", "workflows", "sops", "answers", "departments"):
        for row in idx[group]:
            item = row["path"]
            ensure(
                item not in found and item == f"{group}/{row['id']}.json",
                "Duplicate or invalid path",
            )
            found.add(item)
            record = read(item, row["sha256"])
            if group == "workflows":
                ensure(record["id"] == row["id"], "Workflow ID mismatch")
                cards[row["id"]] = record
    ensure(len(found) == 5155 and len(cards) == 2516, "Wrong snapshot size")
    library = read("library.json")
    records = library["records"]
    encoded = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ensure(hashlib.sha256(encoded).hexdigest() == library["snapshot"], "Bad library digest")
    for r in records:
        read(r["path"], r["sha256"])
    print(f"Verified {len(found)} indexed files and {len(records)} public records.")
    return cards


async def client_test(cards):
    from mcp import ClientSession, StdioServerParameters, stdio_client

    params = StdioServerParameters(
        command=sys.executable, args=["-B", str(ROOT / "catalog_mcp.py")]
    )
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        init = await session.initialize()
        for key, card in cards.items():
            result = await session.call_tool("get_workflow", {"id": key})
            ensure(not result.is_error, key)
            projection = result.structured_content
            ensure(
                projection["id"] == key
                and all(card[k] == v for k, v in projection.items()),
                key,
            )
            resource = await session.read_resource("catalog://workflows/" + key)
            ensure(json.loads(resource.contents[0].text) == projection, key)
        print(
            f"Verified {len(cards)} cards via MCP tool and resource on {init.protocol_version}"
        )
        result = await session.call_tool("search_library", {"kind": "graph", "query": "harvest-network"})
        ensure(result.structured_content["rows"][0]["id"] == "harvest-network", "Graph lookup failed")
        for r in read("library.json")["records"]:
            value = await session.call_tool("get_record", {"kind": r["kind"], "id": r["id"]})
            ensure(not value.is_error and value.structured_content["data"] == read(r["path"]), r["id"])
        for pilot in ("pilot-1.json", "pilot-2.json"):
            rows = read(pilot)
            # Corpus frequencies change with new records. Keep original relevance labels.
            previous = read("community/stdio.json")[pilot]
            applied = read("applied/stdio.json")[pilot]
            guide = read("fieldguide/stdio.json")[pilot]
            studio = read("studio/stdio.json")[pilot]
            workshop = read("workshop/stdio.json")[pilot]
            longform = read("longform/stdio.json")[pilot]
            newsroom = read("newsroom/stdio.json")[pilot]
            academic = read("academic/stdio.json")[pilot]
            prior_verification = read("verification/stdio.json")[pilot]
            prior_inspection = read("inspection/stdio.json")[pilot]
            ranking = read("methods/stdio.json")[pilot]
            ensure(len(prior_inspection) == len(ranking) and all(
                x["id"] not in old or x["id"] in new
                for x, old, new in zip(rows, prior_inspection, ranking)), "Lost inspection hit")
            ensure(len(prior_verification) == len(ranking) and all(
                x["id"] not in old or x["id"] in new
                for x, old, new in zip(rows, prior_verification, ranking)), "Lost verification hit")
            ensure(len(rows) == len(ranking) == len(previous) == len(applied) == len(guide) == len(studio)
                   == len(workshop) == len(longform) == len(newsroom) == len(academic) == 24, "Incomplete pilot")
            for x, expected, old, prior, prior_guide, prior_studio, prior_workshop, prior_longform, prior_desk, prior_academic in zip(
                    rows, ranking, previous, applied, guide, studio, workshop, longform, newsroom, academic):
                ensure(x["id"] not in prior_academic or x["id"] in expected, "Lost academic hit")
                ensure(x["id"] not in prior_desk or x["id"] in expected, "Lost newsroom hit")
                ensure(x["id"] not in prior_longform or x["id"] in expected, "Lost longform hit")
                ensure(x["id"] not in prior_workshop or x["id"] in expected, "Lost workshop hit")
                ensure(x["id"] not in prior_studio or x["id"] in expected, "Lost studio hit")
                ensure(x["id"] not in prior_guide or x["id"] in expected, "Lost field guide hit")
                ensure(x["id"] not in prior or x["id"] in expected, "Lost applied hit")
                ensure(x["id"] not in old or x["id"] in expected, "Lost community hit")
                ensure(x["id"] not in x["mcp"] or x["id"] in expected, "Lost pilot hit")
                result = await session.call_tool(
                    "search_workflows", {"query": x["query"]}
                )
                ensure(
                    not result.is_error
                    and [r["id"] for r in result.structured_content["rows"]]
                    == expected,
                    x["query"],
                )
            print(
                pilot, "top 3", sum(d["id"] in ids for d, ids in zip(rows, ranking)), "/", len(rows)
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mcp", action="store_true")
    args = parser.parse_args()
    data = verify()
    if args.mcp:
        asyncio.run(client_test(data))
