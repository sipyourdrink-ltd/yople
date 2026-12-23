"""Emit portable representations from the checked public catalog allowlist."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from portable_record import MEDIA_TYPES, envelope, parse_json, serialize, unique_object, checked_json
from scripts.catalog_parts import export_plan


def build(root):
    library = parse_json((root / "library.json").read_bytes())
    # This is the local aggregate generated immediately before this step.
    # Externally supplied portable documents keep their one MiB limit.
    raw_index = (root / "index.json").read_bytes()
    if len(raw_index) > 8 * 1024 * 1024:
        raise ValueError("Build index exceeds aggregate budget")
    index = checked_json(json.loads(raw_index, object_pairs_hook=unique_object))
    context = {"schema_version": 1, "snapshot": library["snapshot"], "source": index["source"],
        "source_verified": index["source_verified"], "license": index["license"],
        "original_source": "https://github.com/sipyourdrink-ltd/yople",
        "notices": ["https://yople.org/ATTRIBUTION.md", "https://yople.org/NOTICE", "https://yople.org/NOTICE-org-kit"]}
    target = root / "exports/v1"
    target.mkdir(parents=True)
    (target / "context.json").write_text(json.dumps(context, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf8")
    exports = []
    for row in library["records"]:
        path = root / row["path"]
        raw = path.read_bytes()
        if path.resolve() != path or hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("Unexpected catalog source: " + row["path"])
        record = envelope(row, parse_json(raw), context)
        formats = {}
        for format, mime in MEDIA_TYPES.items():
            relative = "exports/v1/" + row["path"][:-5] + "." + format
            dest = root / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            body = serialize(record, format).encode("utf-8")
            dest.write_bytes(body)
            formats[format] = {"path": relative, "media_type": mime, "sha256": hashlib.sha256(body).hexdigest()}
        exports.append({"kind": row["kind"], "id": row["id"], "formats": formats})
    (target / "index.json").write_text(json.dumps({"schema_version": 1, "snapshot": library["snapshot"], "records": exports}, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf8")

    # Page the canonical, sorted index so verification reproduces key order.
    canonical = json.loads((target / "index.json").read_bytes())["records"]
    (target / "parts").mkdir()
    for name, raw in export_plan(library["snapshot"], canonical):
        (target / name).write_bytes(raw)
