"""Read-only stdio catalog. Run alongside index.json with mcp==2.3.0."""

import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError
from mcp.types import ToolAnnotations

ROOT = Path(__file__).resolve().parent
SERVER = MCPServer("Yople", log_level="WARNING")
READ_ONLY = ToolAnnotations(
    read_only_hint=True,
    destructive_hint=False,
    idempotent_hint=True,
    open_world_hint=False,
)


def _public(obj: dict) -> dict:
    # Never serve a rehearsal key, even if an export accidentally includes one.
    for key in ("gap", "check", "answer", "answers", "answer_key", "solution"):
        obj.pop(key, None)
    return obj


def _index() -> dict:
    path = ROOT / "index.json"
    if path.is_symlink():
        raise ValueError("Expected a local index")
    doc = json.loads(path.read_text(encoding="utf-8"), object_hook=_public)
    if doc["version"] != 1:
        raise ValueError("Unsupported catalog version")
    seen = set()
    for entry in doc["workflows"]:
        slug = entry["id"]
        if (
            not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
            or slug in seen
            or entry["path"] != f"workflows/{slug}.json"
            or not re.fullmatch(r"[a-f0-9]{64}", entry["sha256"])
        ):
            raise ValueError("Invalid catalog entry")
        seen.add(slug)
    return doc


INDEX = _index()
ENTRIES = {row["id"]: row for row in INDEX["workflows"]}
ALIASES = {
    term: group.split()[0]
    for group in (
        "ai ии בינה",
        "agent agents agentic multiagent multiagents мультиагент агенты агентов агент סוכן סוכנים",
        "governance управление надзор ממשל",
        "news article новости новость статья статью חדשות",
        "invoice invoices einvoice счет счёт счета חשבונית",
        "contract contracts договор контракт חוזה",
        "privacy приватность פרטיות",
        "accessibility доступность נגישות",
    )
    for term in group.split()
}
STOP = {
    "a",
    "an",
    "the",
    "of",
    "for",
    "and",
    "or",
    "on",
    "with",
    "to",
    "in",
    "is",
    "how",
    "do",
    "i",
    "workflow",
    "workflows",
}


@SERVER.tool(annotations=READ_ONLY)
def get_workflow(id: str) -> dict[str, Any]:
    """Read a digest-checked draft workflow by exact catalog ID. No execution."""
    entry = ENTRIES.get(id)
    if entry is None:
        raise ResourceError("Unknown workflow ID")
    path = ROOT / entry["path"]
    if path.resolve() != path or not path.is_file():
        raise ResourceError("Missing or invalid local card")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ResourceError("Workflow digest mismatch")
    card = json.loads(raw.decode("utf-8"), object_hook=_public)
    if card["id"] != id:
        raise ResourceError("Workflow ID mismatch")
    return {
        k: card[k]
        for k in (
            "id",
            "scenarios",
            "brief",
            "stages",
            "case",
            "plan_hash",
            "source",
            "mode",
            "kind",
            "completion_nodes",
        )
        if k in card
    }


STOP.update(
    [
        "an",
        "this",
        "that",
        "or",
        "is",
        "as",
        "can",
        "need",
        "from",
        "been",
        "was",
        "who",
        "after",
        "how",
        "where",
        "want",
        "what",
        "why",
        "get",
        "have",
        "but",
        "our",
        "their",
        "its",
        "should",
        "we",
        "were",
        "had",
        "us",
        "it",
        "when",
        "be",
        "at",
        "no",
        "into",
        "are",
        "my",
        "by",
        "with",
    ]
)


def _stem(word: str) -> str:
    if not word.isascii() or len(word) < 5:
        return word
    if word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    for suffix in ["ing", "ed", "e"]:
        if word.endswith(suffix) and len(word) > 3 + len(suffix):
            return word[: -len(suffix)]
    return word


def _terms(text: str) -> set[str]:
    return {
        _stem(ALIASES.get(w, w))
        for w in re.findall(r"[^\W_]+", text.casefold())
        if w not in STOP
    }


def _weights(slug: str, entry: dict) -> dict[str, float]:
    # Record at most one weight per term per workflow. Never index answer keys.
    detail = get_workflow(slug)
    fields = [
        (0.75, str(detail.get("case") or "")),
        (
            1.0,
            " ".join(
                (s.get("instruction") or "") + " " + s["id"] for s in detail["stages"]
            ),
        ),
        (1.35, " ".join((detail.get("brief") or {}).values())),
        (1.8, " ".join(s["title"] for s in entry["scenarios"])),
        (2.1, slug + " " + " ".join(s["department"] for s in entry["scenarios"])),
    ]
    return {term: weight for weight, text in fields for term in _terms(text)}


TERMS = {slug: _weights(slug, entry) for slug, entry in ENTRIES.items()}
FREQUENCY = Counter(term for row in TERMS.values() for term in row)


@SERVER.tool(annotations=READ_ONLY)
def search_workflows(query: str, limit: int = 3) -> dict[str, Any]:
    """Suggest up to three workflows by task, stage, title, topic or exact ID. Check applicability."""
    terms = _terms(query)
    ranked = []
    for slug, entry in ENTRIES.items():
        weights = TERMS[slug]
        score = sum(
            weights[w] * math.log((len(ENTRIES) + 1) / (FREQUENCY[w] + 0.5))
            for w in sorted(terms & weights.keys())
        )
        exact = query.strip().casefold() == slug
        if not exact and score <= 0:
            continue
        item = max(entry["scenarios"], key=lambda s: len(terms & _terms(s["title"])))
        row = {
            "id": slug,
            "title": item["title"],
            "department": item["department"],
            "kind": entry["kind"],
        }
        ranked.append((not exact, -score, slug, row))
    return {"rows": [row for *_, row in sorted(ranked)[: max(0, min(limit, 3))]]}


@SERVER.resource("catalog://index", mime_type="application/json")
def catalog_index() -> str:
    """Read the local catalog manifest."""
    return json.dumps(INDEX, ensure_ascii=False)


@SERVER.resource("catalog://workflows/{id}", mime_type="application/json")
def workflow_card(id: str) -> str:
    """Read a single local workflow card."""
    return json.dumps(get_workflow(id), ensure_ascii=False)


if __name__ == "__main__":
    SERVER.run(transport="stdio")
