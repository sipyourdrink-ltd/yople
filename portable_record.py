"""Versioned representations of the existing public Record, without execution.

JSON and YAML preserve JSON values. Markdown carries the same JSON in a uniquely
delimited terminal block. The sha256 field identifies the original catalog file,
not this envelope or its representation. Everything here uses the standard library.
"""
import hashlib
import json
from pathlib import Path
import re

SCHEMA_VERSION = 1
COLLECTIONS = {"workflow": "workflows", "role": "roles", "sop": "sops",
               "company": "companies", "enterprise": "enterprises", "graph": "graphs"}
MEDIA_TYPES = {"json": "application/json", "yaml": "application/yaml", "md": "text/markdown"}
MAX_BYTES = 1048576
MAX_DEPTH = 32
MAX_NODES = 100000
MARKER = "<!-- yople-record-v1 -->"
HEX = re.compile(r"[a-f0-9]{64}\Z")
IDENTIFIER = re.compile(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*\Z")


def https_link(value):
    """Check the nonempty HTTPS link syntax; never dereference the value."""
    return (isinstance(value, str) and value.startswith("https://") and len(value) > 8
            and not any(c.isspace() for c in value))


def checked_json(value):
    """Reject values that cannot be represented identically by our JSON clients."""
    pending = [(value, 0)]
    nodes = 0
    while pending:
        item, depth = pending.pop()
        nodes += 1
        if depth > MAX_DEPTH or nodes > MAX_NODES:
            raise ValueError("Document exceeds the depth or node limit")
        if item is None or isinstance(item, bool):
            continue
        if isinstance(item, str):
            if any(0xD800 <= ord(char) <= 0xDFFF for char in item):
                raise ValueError("Unpaired surrogate in JSON string")
        elif isinstance(item, int):
            if abs(item) > 9007199254740991:
                raise ValueError("Number exceeds the portable integer range")
        elif isinstance(item, list):
            pending.extend((x, depth + 1) for x in item)
        elif isinstance(item, dict):
            if not all(isinstance(k, str) for k in item):
                raise ValueError("JSON object keys must be strings")
            pending.extend((x, depth + 1) for pair in item.items() for x in pair)
        else:
            raise ValueError("Version 1 accepts JSON values with safe integers only")
    return value


def canonical(value):
    checked_json(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def parse_json(raw):
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise ValueError("Document exceeds 1048576 bytes")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Non-finite number")))
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("Invalid UTF-8 JSON or excessive nesting") from exc
    return checked_json(value)


def validate(record):
    checked_json(record)
    required = {"schema_version", "mode", "locale", "snapshot", "kind", "id", "url",
                "sha256", "provenance", "data"}
    if not isinstance(record, dict) or set(record) != required:
        raise ValueError("Expected a complete portable Record v1")
    if type(record["schema_version"]) is not int or record["schema_version"] != 1 or record["mode"] != "reference-only":
        raise ValueError("Unsupported schema version or mode")
    kind, key = record["kind"], record["id"]
    if not isinstance(kind, str) or kind not in COLLECTIONS or not isinstance(key, str) or not IDENTIFIER.fullmatch(key):
        raise ValueError("Unknown record kind or invalid ID")
    if not isinstance(record["locale"], str) or not re.fullmatch(r"[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", record["locale"]):
        raise ValueError("Invalid content locale")
    if not all(isinstance(record[f], str) and HEX.fullmatch(record[f]) for f in ("snapshot", "sha256")):
        raise ValueError("Invalid snapshot or source digest")
    if record["url"] != f"https://yople.org/{COLLECTIONS[kind]}/{key.lower()}":
        raise ValueError("Record URL does not match its kind and ID")
    data = record["data"]
    if not isinstance(data, dict) or data.get("id", data.get("role")) != key:
        raise ValueError("Record ID does not match its data")
    forbidden = {"answers", "answer", "answer_key", "solution", "gap", "check"}
    pending = [data]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            if forbidden.intersection(item):
                raise ValueError("Rehearsal answers are not public records")
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    provenance = record["provenance"]
    pkeys = {"record_path", "hash_basis", "source", "source_revision", "source_verified",
             "license", "notices", "references"}
    if not isinstance(provenance, dict) or set(provenance) != pkeys:
        raise ValueError("Missing or unexpected provenance field")
    if provenance["record_path"] != f"{COLLECTIONS[kind]}/{key}.json" or provenance["hash_basis"] != "raw-file":
        raise ValueError("Invalid source-file identity")
    if provenance["source_verified"] is not None and type(provenance["source_verified"]) is not bool:
        raise ValueError("Invalid source verification status")
    revision = provenance["source_revision"]
    if revision is not None and (not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision)):
        raise ValueError("Invalid source revision")
    if not isinstance(provenance["license"], str) or not provenance["license"]:
        raise ValueError("Missing record license")
    links = [provenance["source"]]
    for field in ("notices", "references"):
        if not isinstance(provenance[field], list):
            raise ValueError("Expected provenance links")
        links.extend(provenance[field])
    if not all(https_link(link) for link in links):
        raise ValueError("Expected HTTPS provenance links")
    return record


def envelope(row, data, context):
    kind, key = row["kind"], row["id"]
    upstream = kind in ("workflow", "role", "sop")
    source = data.get("source") or (context["source"] if upstream else context["original_source"])
    revision = re.search(r"/(?:tree|blob)/([a-f0-9]{40})(?:/|$)", source)
    return validate({"schema_version": 1, "mode": "reference-only", "locale": data.get("locale", "en"),
        "snapshot": context["snapshot"], "kind": kind, "id": key, "url": row["url"], "sha256": row["sha256"],
        "provenance": {"record_path": row["path"], "hash_basis": "raw-file", "source": source,
            "source_revision": revision.group(1) if revision else None,
            "source_verified": context["source_verified"] if source == context["source"] else None,
            "license": context["license"], "notices": context["notices"], "references": data.get("references", [])},
        "data": data})


def yaml_scalar(value):
    # YAML readers reject some JSON characters or fold Unicode line breaks and
    # adjacent spaces. Escape those characters in both values and mapping keys.
    return re.sub(r"[\u007f-\u009f\u2028\u2029\ufffe\uffff]", lambda m: "\\u%04x" % ord(m.group()), canonical(value))


def yaml_text(value, depth=0):
    """A deterministic YAML 1.2 subset; all strings are JSON double quoted."""
    indent = "  " * depth
    if isinstance(value, dict) and value:
        lines = []
        for key in sorted(value):
            item = value[key]
            prefix = indent + yaml_scalar(key) + ":"
            nested = isinstance(item, (dict, list)) and bool(item)
            lines.append(prefix + ("\n" + yaml_text(item, depth + 1) if nested else " " + yaml_scalar(item)))
        return "\n".join(lines)
    if isinstance(value, list) and value:
        return "\n".join(indent + "-" + ("\n" + yaml_text(item, depth + 1)
            if isinstance(item, (dict, list)) and item else " " + yaml_scalar(item)) for item in value)
    return indent + yaml_scalar(value)


def markdown(record):
    data = record["data"]
    title = data.get("title") or (data.get("scenarios") or [{}])[0].get("title") or record["id"]
    lines = ["# " + title, "", "Reference only. Human review and approval gates still apply.", "",
             f"[Catalog record]({record['url']}) · {record['kind']} · {record['locale']}", "",
             f"Schema: {record['schema_version']} · ID: `{record['id']}`",
             f"Snapshot: `{record['snapshot']}`", f"Source file SHA-256: `{record['sha256']}`", ""]
    if data.get("body"):
        lines.extend([data["body"], ""])
    if data.get("brief"):
        for label, key in (("Inputs", "inputs"), ("Deliverable", "deliverable"), ("Stop if", "blocked_if")):
            lines.extend(["## " + label, "", data["brief"][key], ""])
    for key in ("mission", "trigger", "deliverable"):
        if data.get(key):
            lines.extend(["## " + key.capitalize(), "", data[key], ""])
    if data.get("inputs"):
        lines.extend(["## Inputs", "", *["- " + item for item in data["inputs"]], ""])
    if data.get("case"):
        lines.extend(["## Fictional case", "", data["case"], ""])
    for step in data.get("stages", data.get("nodes", [])):
        lines.extend(["## " + step["id"], "", "Role: " + step["role"],
                      "After: " + (", ".join(step.get("depends_on", [])) or "intake"), ""])
        if step.get("mode"):
            lines.extend(["Mode: " + step["mode"], ""])
        if step.get("inputs"):
            lines.extend(["Inputs: " + " / ".join(step["inputs"]), ""])
        for key in ("instruction", "output", "acceptance", "stop_if"):
            if step.get(key):
                lines.extend([key.replace("_", " ").capitalize() + ": " + step[key], ""])
        if step.get("approval_gates"):
            lines.extend(["Approval: " + ", ".join(step["approval_gates"]), ""])
    for item in data.get("handoffs", []):
        lines.extend(["## " + item["from"] + " → " + item["to"], "", item["artifact"], item["acceptance"], ""])
    lines.extend(["## Provenance", "", "Record license: " + record["provenance"]["license"], "",
                  "Source: " + record["provenance"]["source"], "",
                  "References describe context; their licenses apply separately.", ""])
    lines.extend(record["provenance"]["notices"] + record["provenance"]["references"])
    payload = canonical(record)
    fence = "`" * max(3, 1 + max((len(m.group()) for m in re.finditer(r"`+", payload)), default=0))
    lines.extend(["", "## Portable record", "", "Keep this terminal block intact for a lossless import.", "",
                  MARKER, fence + "yople-record-v1", payload, fence])
    return "\n".join(lines) + "\n"


def serialize(record, format):
    validate(record)
    if format == "json":
        text = canonical(record) + "\n"
    elif format == "yaml":
        text = yaml_text(record) + "\n"
    elif format == "md":
        text = markdown(record)
    else:
        raise ValueError("Unsupported format; use json, yaml or md")
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Export exceeds 1048576 bytes")
    return text


def parse_markdown(raw):
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    if len(raw.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Document exceeds 1048576 bytes")
    # Only a terminal, fenced canonical block carries a round-trip guarantee.
    matches = list(re.finditer(r"(?m)^<!-- yople-record-v1 -->\n(`{3,})yople-record-v1\n", raw))
    if len(matches) != 1:
        raise ValueError("Expected one terminal portable record block")
    match = matches[0]
    suffix = "\n" + match.group(1) + "\n"
    if not raw.endswith(suffix):
        raise ValueError("Portable record block must be terminal and closed")
    return validate(parse_json(raw[match.end():-len(suffix)]))


def load_record(root: Path, kind, key):
    if kind not in COLLECTIONS or not isinstance(key, str) or not IDENTIFIER.fullmatch(key):
        raise ValueError("Unknown kind or invalid ID")
    root = root.resolve()
    def local(name):
        path = root / name
        if path.resolve() != path or not path.is_file():
            raise ValueError("Expected a regular local catalog file")
        return path.read_bytes()
    library = parse_json(local("library.json"))
    row = next((r for r in library["records"] if r["kind"] == kind and r["id"] == key), None)
    if row is None or row["path"] != f"{COLLECTIONS[kind]}/{key}.json":
        raise ValueError("Unknown catalog record")
    raw = local(row["path"])
    if hashlib.sha256(raw).hexdigest() != row["sha256"]:
        raise ValueError("Catalog record digest mismatch")
    context = parse_json(local("exports/v1/context.json"))
    if context["snapshot"] != library["snapshot"]:
        raise ValueError("Export context snapshot mismatch")
    return envelope(row, parse_json(raw), context)


def read_export_index(root: Path, snapshot: str):
    """Read the local export index in bounded parts pinned to a known catalog."""
    def load(name, limit):
        path = root.resolve() / name
        if path.resolve() != path or not path.is_file():
            raise ValueError("Expected a regular export index file")
        with path.open("rb") as stream:
            raw = stream.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("Export index page too large")
        return raw

    manifest = parse_json(load("exports/v1/parts.json", 16384))
    if not isinstance(manifest, dict) or type(manifest.get("schema_version")) is not int:
        raise ValueError("Unexpected export manifest")
    parts = manifest.get("parts")
    if (not isinstance(snapshot, str) or not HEX.fullmatch(snapshot)
            or manifest.get("snapshot") != snapshot or manifest.get("schema_version") != 1
            or not isinstance(parts, list) or not 1 <= len(parts) <= 32):
        raise ValueError("Unexpected export index")
    rows = []
    for desc in parts:
        if not isinstance(desc, dict) or type(desc.get("bytes")) is not int:
            raise ValueError("Invalid export index descriptor")
        digest = desc.get("sha256")
        if not isinstance(digest, str) or not HEX.fullmatch(digest):
            raise ValueError("Invalid export index digest")
        raw = load(f"exports/v1/parts/{digest}.json", 262144)
        if hashlib.sha256(raw).hexdigest() != digest or len(raw) != desc["bytes"]:
            raise ValueError("Export index digest mismatch")
        page = parse_json(raw)
        if (not isinstance(page, dict) or page.get("snapshot") != snapshot or page.get("section") != "exports"
                or type(page.get("start")) is not int or page["start"] != len(rows)
                or type(desc.get("start")) is not int or desc["start"] != len(rows)
                or not isinstance(page.get("rows"), list) or not page["rows"]
                or type(desc.get("count")) is not int or len(page["rows"]) != desc["count"]):
            raise ValueError("Inconsistent export index")
        rows.extend(page["rows"])
    if type(manifest.get("count")) is not int or len(rows) != manifest["count"]:
        raise ValueError("Incomplete export index")
    # A self-consistent prefix of the manifest still has valid page digests.
    # Bind every record in order to the independently pinned library snapshot.
    library = parse_json(load("library.json", MAX_BYTES))
    if (not isinstance(library, dict) or library.get("snapshot") != snapshot
            or not isinstance(library.get("records"), list)):
        raise ValueError("Invalid library snapshot")
    expected = library["records"]
    raw = json.dumps(expected, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if hashlib.sha256(raw).hexdigest() != snapshot or len(expected) != len(rows):
        raise ValueError("Incomplete or mismatched export library")
    for item, row in zip(expected, rows):
        if (not isinstance(item, dict) or not isinstance(row, dict)
                or any(key not in item or item[key] != row.get(key) for key in ("kind", "id"))):
            raise ValueError("Export index order differs from library")
    return {"schema_version": 1, "snapshot": snapshot, "records": rows}
