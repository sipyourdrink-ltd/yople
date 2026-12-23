"""Produce deterministic, digest-addressed pages of public MCP rows."""
from hashlib import sha256
import json
from pathlib import Path

MANIFEST = "summaries/parts.json"
LIMIT = 256 * 1024
MAX_PARTS = 32
ROOT_LIMIT = 16 * 1024


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def partition(snapshot, section, rows):
    """Count encoded bytes including commas and the snapshot envelope."""
    if not rows:
        raise ValueError("Empty catalog section")
    start = 0
    while start < len(rows):
        prefix = encode(dict(snapshot=snapshot, section=section, start=start))[:-1] + b',"rows":['
        size = len(prefix) + 2
        batch = []
        for i in range(start, len(rows)):
            line = encode(rows[i])
            size += len(line) + bool(batch)
            if size > LIMIT:
                break
            batch.append(line)
        if not batch:
            raise ValueError("Single catalog row exceeds part budget")
        end = start + len(batch)
        raw = prefix + b",".join(batch) + b"]}"
        ids = [row["id"].lower() for row in rows[start:end]]
        yield dict(start=start, count=len(batch), lo=min(ids), hi=max(ids),
                   bytes=len(raw), sha256=sha256(raw).hexdigest()), raw
        start = end


def plan(root: Path):
    search = json.loads((root / "summaries/catalog.search.json").read_bytes())
    library = json.loads((root / "library.json").read_bytes())
    snapshot = library["snapshot"]
    if search["snapshot"] != snapshot or search["records"] != library["records"]:
        raise ValueError("Search and library differ")
    master = dict(version=1, snapshot=snapshot)
    total = 0
    for section in ("records", "workflows"):
        rows = search[section]
        parts = []
        for desc, raw in partition(snapshot, section, rows):
            total += 1
            if total > MAX_PARTS:
                raise ValueError("Too many catalog parts")
            parts.append(desc)
            yield "summaries/parts/" + desc["sha256"] + ".json", raw
        master[section] = {"count": len(rows), "parts": parts}
    # Bind the entire ordered directory, including ranges used by exact lookups.
    master["directory_sha256"] = sha256(encode(master)).hexdigest()
    manifest = encode(master)
    if len(manifest) > ROOT_LIMIT:
        raise ValueError("Catalog manifest too large")
    yield MANIFEST, manifest


def publish(root: Path):
    (root / "summaries/parts").mkdir()
    for name, data in plan(root):
        (root / name).write_bytes(data)


def verify(root: Path):
    expected = set()
    for name, data in plan(root):
        path = root / name
        if not path.is_file() or path.read_bytes() != data:
            raise ValueError(f"Catalog part mismatch in {name}")
        expected.add(path)
    if set((root / "summaries/parts").iterdir()) != expected - {root / MANIFEST}:
        raise ValueError("Unexpected catalog part")


def export_plan(snapshot, rows):
    manifest = dict(schema_version=1, snapshot=snapshot, count=len(rows), parts=[])
    for desc, raw in partition(snapshot, "exports", rows):
        if len(manifest["parts"]) >= MAX_PARTS:
            raise ValueError("Too many export index parts")
        manifest["parts"].append(desc)
        yield "parts/" + desc["sha256"] + ".json", raw
    master = encode(manifest) + b"\n"
    if len(master) > ROOT_LIMIT:
        raise ValueError("Export manifest too large")
    yield "parts.json", master


def verify_exports(root: Path):
    """Recreate every portable page from the same snapshot and record order."""
    library = json.loads((root / "library.json").read_bytes())
    folder = root / "exports/v1"
    index = json.loads((folder / "index.json").read_bytes())
    if index.get("schema_version") != 1 or index["snapshot"] != library["snapshot"]:
        raise ValueError("Export and library snapshots differ")

    def identities(rows):
        return [(row["kind"], row["id"]) for row in rows]

    if identities(index["records"]) != identities(library["records"]):
        raise ValueError("Export record order differs from library")
    expected = set()
    for name, raw in export_plan(index["snapshot"], index["records"]):
        path = folder / name
        if not path.is_file() or path.read_bytes() != raw:
            raise ValueError(f"Export part mismatch in {name}")
        expected.add(path)
    if set((folder / "parts").iterdir()) != expected - {folder / "parts.json"}:
        raise ValueError("Unexpected export part")
