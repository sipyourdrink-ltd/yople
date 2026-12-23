"""Read-only stdio catalog. Run alongside index.json with mcp==2.3.0."""

import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError
from mcp.types import ToolAnnotations

from catalog_search import create_search, keywords
from portable_record import MEDIA_TYPES, load_record, serialize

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


def _verified_workflow_card(id: str) -> dict[str, Any]:
    """Load the indexed raw card once, bound to the manifest digest."""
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
    return card


@SERVER.tool(annotations=READ_ONLY)
def get_workflow(id: str) -> dict[str, Any]:
    """Read one checked workflow with search topics excluded from tool output."""
    card = _verified_workflow_card(id)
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
            "references",
            "nearest_id",
            "delta",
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


# Suppress non-semantic function words only in the five historical topic sets.
LEGACY_RU_STOP = frozenset({"с", "о", "от", "в", "к", "на", "по", "из", "для", "и", "у", "а"})
LEGACY_DISPLAY_TITLES = {title.casefold(): slug for title, slug in (
    ('Проверить готовность возвращённого набора', 'kit-return-readiness'),
    ('核对共享套件的实际交接', 'kit-handoff-review'),
    ('核对美术课的打包清单', 'reusable-session-packing'),
    ('Рассчитать день напоминания о проверке описи', 'reminder-anchor-review'),
    ('Сравнить время выпуска записи TRACE с архивными отметками', 'trace-historical-window'),
)}


def _weights(slug: str, entry: dict) -> dict[str, float]:
    # Record at most one weight per term per workflow. Never index answer keys.
    detail = _verified_workflow_card(slug)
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
    weights = {term: weight for weight, text in fields for term in _terms(text)}
    # Only the five English-migrated records gain their historical localized
    # search vocabulary. Do not index keys or change any other workflow scores.
    if slug in LEGACY_DISPLAY_TITLES.values():
        # Use the very same verified card bytes as other searchable fields.
        # Keep the public get_workflow projection free of search metadata.
        topics = detail.get("search_topics") or ()
        # Curated aliases for these five cards act as alternate titles. Use
        # the title weight so a common word in a step cannot drown them out.
        for term in _terms(" ".join(topics)) - LEGACY_RU_STOP:
            weights[term] = max(weights.get(term, 0.0), 1.8)
    return weights


TERMS = {slug: _weights(slug, entry) for slug, entry in ENTRIES.items()}
FREQUENCY = Counter(term for row in TERMS.values() for term in row)


# Search only. Preserve the original spelling for exact identifiers and
# the stored term weights so existing corpus snapshots remain comparable.
RELATED_TERMS = (
    "translation translator translated translate",
    "quote quoted quotation",
    "hedge hedges qualifier caveat",
    "rider riders passenger passengers",
    "protocol preregistration preregistered",
    "retrieval retrieve retrieved",
    "assistant chatbot",
    "evaluate evaluation evaluator",
    "classify classification classifier",
    "annotate annotation annotator",
    "deploy deployed deployment",
    "calibrate calibration calibrated",
    "disagree disagreement contradictory contradict conflict",
    "correction corrections retraction",
    "citation cited cite",
    "printing printings edition editions",
    "leaflet pamphlet sheet",
    "simplify simplifying plain",
    "survey poll polling",
    "submit submission submitting",
)
RELATED = {term: group for group in map(_terms, RELATED_TERMS) for term in group}
# A multilingual request can use records that name their languages.
# A generic language query does not require more than one language.
for term in _terms("bilingual multilingual"):
    RELATED[term] = frozenset(_terms("language languages"))
RELATED["neural interface"] = frozenset({"bci"})
RELATED["timed out"] = frozenset({"timeout"})
RELATED["legal hold"] = frozenset(_terms("preservation disposal custodian"))
RELATED["interview excerpts"] = frozenset(_terms("oral history transcript"))
RELATED["manual correction"] = frozenset(_terms("revision revised documentation"))
NOISE = _terms("any would actually each")

# Only deliberately reviewed meaningful fragments of historical Han titles.
# Arbitrary character slices (for example, grammatical joins) are not aliases.
LEGACY_HAN_FRAGMENTS = {
    "共享套件": "kit-handoff-review",
    "美术课": "reusable-session-packing",
}

# Preserve exact former localized display titles after English-only content migration.
# Normal ranking and historical pilot scores are deliberately unchanged.

@SERVER.tool(annotations=READ_ONLY)
def search_workflows(query: str, limit: int = 3) -> dict[str, Any]:
    """Suggest up to three workflows by task, stage, title, topic or exact ID. Check applicability."""
    label = query.strip().casefold()
    # Strip only outer Unicode punctuation. Inner text is never segmented,
    # and Han matching remains restricted to the two curated phrases.
    while label and unicodedata.category(label[0]).startswith("P"):
        label = label[1:].lstrip()
    while label and unicodedata.category(label[-1]).startswith("P"):
        label = label[:-1].rstrip()
    legacy = LEGACY_DISPLAY_TITLES.get(label) or LEGACY_HAN_FRAGMENTS.get(label)
    if legacy in ENTRIES and isinstance(limit, int) and limit > 0:
        item = ENTRIES[legacy]["scenarios"][0]
        return {"rows": [{"id": legacy, "title": item["title"],
                          "department": item["department"], "kind": ENTRIES[legacy]["kind"]}]}
    # Apply the same Russian stopword rule to queries and the legacy index.
    terms = _terms(query) - NOISE - LEGACY_RU_STOP
    related = set().union(*(RELATED.get(term, ()) for term in terms)) - terms
    if re.search(r"\btimed\s+out\b", query, re.IGNORECASE):
        related.update(RELATED.get("timed out", frozenset()) - terms)
    if re.search(r"\bneural[ -]+interfaces?\b", query, re.IGNORECASE):
        related.update(RELATED.get("neural interface", frozenset()) - terms)
    if re.search(r"\b(?:litigation|legal)[ -]+holds?\b", query, re.IGNORECASE):
        related.update(RELATED.get("legal hold", frozenset()) - terms)
    if {"manual", "manuals", "documentation"} & terms and {"correction", "corrections", "corrected"} & terms:
        related.update(RELATED.get("manual correction", frozenset()) - terms)
    if {"interview", "interviews"} & terms and {"excerpts", "excerpt", "embargo"} & terms:
        related.update(RELATED.get("interview excerpts", frozenset()) - terms)
    return _rank(query, limit, terms, related)


def _rank(query: str, limit: int, terms: set[str], related: set[str]) -> dict[str, Any]:
    ranked = []
    for slug, entry in ENTRIES.items():
        weights = TERMS[slug]
        score = sum(
            weights[w] * math.log((len(ENTRIES) + 1) / (FREQUENCY[w] + 0.5))
            for w in sorted(terms & weights.keys())
        )
        score += sum(
            0.65 * weights[w] * math.log((len(ENTRIES) + 1) / (FREQUENCY[w] + 0.5))
            for w in sorted(related & weights.keys())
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
        # Prefer complete literal matches for multiword queries. Among partial
        # matches keep term specificity, including the weight of rare words.
        complete = len(terms) > 1 and terms <= weights.keys()
        ranked.append((not exact, not complete, -score, slug, row))
    return {"rows": [row for *_, row in sorted(ranked)[: max(0, min(limit, 3))]]}


FOLDERS = {"company": "companies", "enterprise": "enterprises", "graph": "graphs",
           "role": "roles", "workflow": "workflows", "sop": "sops"}


def library_rows(kind: str):
    if kind and kind not in FOLDERS:
        raise ResourceError("Unknown record type")
    library = json.loads((ROOT / "library.json").read_bytes(), object_hook=_public)
    return (r for r in library["records"] if not kind or r["kind"] == kind)


_LIBRARY_SEARCH = None


def _library_search():
    """Bind public search metadata to the checked local library and raw cards."""
    global _LIBRARY_SEARCH
    path = ROOT / "library.json"
    if path.resolve() != path or not path.is_file():
        raise ResourceError("Missing or invalid local library")
    try:
        library = json.loads(path.read_bytes(), object_hook=_public)
        records, snapshot = library["records"], library["snapshot"]
        if (library["version"] != 1 or library["mode"] != "reference-only"
                or not isinstance(records, list) or not isinstance(snapshot, str)
                or not re.fullmatch(r"[a-f0-9]{64}", snapshot)):
            raise ValueError("Invalid library metadata")
        raw = json.dumps(records, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        if hashlib.sha256(raw).hexdigest() != snapshot:
            raise ResourceError("Library snapshot mismatch")
        if _LIBRARY_SEARCH is not None and _LIBRARY_SEARCH[0] == snapshot:
            return _LIBRARY_SEARCH
        rows = [row for row in records if row["kind"] == "workflow"]
        if len(rows) != len(ENTRIES) or {row["id"] for row in rows} != ENTRIES.keys():
            raise ResourceError("Inconsistent workflow search snapshot")
        vocabulary = []
        for row in rows:
            entry = ENTRIES[row["id"]]
            if row["path"] != entry["path"] or row["sha256"] != entry["sha256"]:
                raise ResourceError("Inconsistent workflow search snapshot")
            path = ROOT / row["path"]
            if path.resolve() != path or not path.is_file():
                raise ResourceError("Missing or invalid local card")
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != row["sha256"]:
                raise ResourceError("Workflow digest mismatch")
            card = json.loads(raw, object_hook=_public)
            if card["id"] != row["id"] or card["scenarios"] != entry["scenarios"]:
                raise ResourceError("Inconsistent workflow search snapshot")
            vocabulary.append({"id": row["id"], "sha256": row["sha256"],
                               "scenarios": card["scenarios"], "keywords": keywords(card)})
        _LIBRARY_SEARCH = snapshot, create_search(records, vocabulary)
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise ResourceError("Invalid library search snapshot") from error
    return _LIBRARY_SEARCH


@SERVER.tool(annotations=READ_ONLY)
def search_library(query: str = "", kind: str = "", limit: int = 5) -> dict[str, Any]:
    """Find public records by labels, exact ID or prefix, with fallback and snapshot.

    Kinds: company, enterprise, graph, workflow, sop and role.
    """
    if not 1 <= limit <= 10 or len(query) > 400:
        raise ResourceError("Invalid limit or query")
    if kind and kind not in FOLDERS:
        raise ResourceError("Unknown record type")
    snapshot, search = _library_search()
    result = search(query, lambda row: not kind or row["kind"] == kind)
    return {**result, "rows": result["rows"][:limit], "snapshot": snapshot}


@SERVER.tool(annotations=READ_ONLY)
def get_record(kind: str, id: str) -> dict[str, Any]:
    """Get one catalog record and canonical URL. Use graph for schedules. No authority to act."""
    if kind not in FOLDERS or len(id) > 128 or not re.fullmatch("[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*", id):
        raise ResourceError("Invalid record")
    r = next((r for r in library_rows(kind) if r["id"].casefold() == id.casefold()), None)
    if r is None or r["path"] != f"{FOLDERS[kind]}/{r['id']}.json":
        raise ResourceError("Unknown record")
    path = ROOT / r["path"]
    if path.resolve() != path or not path.is_file():
        raise ResourceError("Invalid local file")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != r["sha256"]:
        raise ResourceError("Record digest mismatch")
    data = json.loads(raw, object_hook=_public)
    if data.get("role" if kind == "role" else "id") != r["id"]:
        raise ResourceError("Record ID mismatch")
    return {**{k: r[k] for k in ("kind", "id", "url", "sha256")}, "data": data}


@SERVER.tool(annotations=READ_ONLY)
def export_record(kind: str, id: str, format: str) -> dict[str, Any]:
    """Export one public record as json, yaml or md with schema, snapshot and provenance. No execution."""
    if format not in MEDIA_TYPES:
        raise ResourceError("Unsupported format; use json, yaml or md")
    # Use the same case-insensitive lookup as get_record; preserve exact public ID.
    record = get_record(kind, id)
    try:
        doc = load_record(ROOT, kind, record["id"])
        content = serialize(doc, format)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise ResourceError("Export unavailable or content integrity check failed") from exc
    return {"schema_version": 1, **{k: doc[k] for k in ("kind", "id", "snapshot", "sha256", "url")},
            "format": format, "media_type": MEDIA_TYPES[format], "content": content}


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
