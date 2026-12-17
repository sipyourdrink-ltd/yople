"""Print a one-way HowTo view of a checked local workflow, or its loss report."""
import argparse
from functools import partial
from hashlib import sha256
from pathlib import Path
import sys

from portable_record import COLLECTIONS, IDENTIFIER, MAX_BYTES, canonical, envelope, load_record, parse_json, serialize


class IneligibleWorkflow(ValueError):
    """The workflow cannot be represented by an ordered list of instructions."""


def _file(root, relative):
    path = root / relative
    if not path.is_file() or path.resolve() != path or path.stat().st_size > MAX_BYTES:
        raise ValueError(f"Expected a regular local catalog file of at most {MAX_BYTES} bytes")
    return path


def _catalog(root):
    library = parse_json(_file(root, "library.json").read_bytes())
    context = parse_json(_file(root, "exports/v1/context.json").read_bytes())
    if (type(library["version"]) is not int or library["version"] != 1 or library["mode"] != "reference-only"
            or type(context["schema_version"]) is not int or context["schema_version"] != 1):
        raise ValueError("Expected a reference-only catalog and export context v1")
    rows = library["records"]
    if not isinstance(rows, list) or sha256(canonical(rows).encode()).hexdigest() != library["snapshot"]:
        raise ValueError("Catalog snapshot mismatch")
    identities = {(row["kind"], row["id"]): row for row in rows}
    if len(identities) != len(rows):
        raise ValueError("Duplicate catalog identity")
    roles = frozenset(key for kind, key in identities if kind == "role")
    return library["snapshot"], context, identities, roles


def _source(root, key, read_record, catalog):
    if not isinstance(key, str) or not IDENTIFIER.fullmatch(key):
        raise ValueError("Invalid workflow ID")
    snapshot, _, identities, roles = _catalog(root) if catalog is None else catalog
    if ("workflow", key) not in identities:
        raise ValueError("Unknown catalog workflow")

    _file(root, f"workflows/{key}.json")
    record = read_record("workflow", key)
    if record["snapshot"] != snapshot:
        raise ValueError("Workflow snapshot mismatch")
    # The source digest checked by load_record covers the original file bytes.
    # Independently check the exact JSON envelope named by isBasedOn.
    path = "exports/v1/" + record["provenance"]["record_path"]
    envelope = _file(root, path).read_bytes()
    if envelope != serialize(record, "json").encode():
        raise ValueError("Portable JSON envelope mismatch")
    return record, envelope, roles


def _fields(obj, path, required, optional=()):
    if not isinstance(obj, dict):
        raise IneligibleWorkflow(f"{path} must be an object")
    missing = set(required) - obj.keys()
    if missing:
        raise IneligibleWorkflow(f"{path} is missing {min(missing)}")
    if obj.keys() - set(required) - set(optional):
        raise IneligibleWorkflow(f"{path} contains unsupported fields")


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _gates(value, path):
    if not isinstance(value, list) or not value or not all(map(_text, value)):
        raise IneligibleWorkflow(f"{path}/approval_gates must be a nonempty list of warnings")
    return set(value)


def _check(root, record, roles, read_record):
    data = record["data"]
    if (type(data.get("version")) is not int or data["version"] != 1 or data.get("kind") != "brief"
            or data.get("mode") != "reference-only"):
        raise IneligibleWorkflow("Expected a reference-only v1 brief with instructions")
    _fields(data, "/data", ("id", "version", "kind", "mode", "brief", "scenarios", "stages", "completion_nodes"),
            ("case", "delta", "locale", "nearest_id", "plan_hash", "references", "search_topics", "source"))
    brief = data["brief"]
    _fields(brief, "/data/brief", ("inputs", "deliverable", "blocked_if"))
    if not all(map(_text, brief.values())):
        raise IneligibleWorkflow("Inputs, deliverable and stop condition must be nonblank text")
    scenarios = data["scenarios"]
    if not isinstance(scenarios, list) or len(scenarios) != 1:
        raise IneligibleWorkflow("Expected one workflow scenario")
    scenario = scenarios[0]
    _fields(scenario, "/data/scenarios/0", ("title", "workflow"), ("department", "id", "sop"))
    if scenario["workflow"] != record["id"] or not _text(scenario["title"]):
        raise IneligibleWorkflow("Expected a titled scenario matching the workflow ID")

    stages = data["stages"]
    if not isinstance(stages, list) or not stages:
        raise IneligibleWorkflow("Expected at least one stage")
    ids, instructions, required = set(), set(), {}
    previous = []
    for i, stage in enumerate(stages):
        path = f"/data/stages/{i}"
        _fields(stage, path, ("id", "role", "instruction", "depends_on", "timeout_seconds", "approval_gates"))
        sid, instruction, role = stage["id"], stage["instruction"], stage["role"]
        if not _text(sid) or not IDENTIFIER.fullmatch(sid) or sid in ids:
            raise IneligibleWorkflow(f"{path} needs a unique stage ID")
        if not _text(instruction) or instruction.strip() in instructions:
            raise IneligibleWorkflow(f"{path} needs a distinct nonblank instruction")
        if stage["depends_on"] != previous:
            raise IneligibleWorkflow(f"{path}/depends_on breaks the single predecessor chain")
        if type(stage["timeout_seconds"]) is not int or stage["timeout_seconds"] <= 0:
            raise IneligibleWorkflow(f"{path} needs a positive integer timeout")
        if not _text(role) or role not in roles or not IDENTIFIER.fullmatch(role):
            raise IneligibleWorkflow(f"{path} has an unknown role")
        if role not in required:
            _file(root, f"roles/{role}.json")
            charter = read_record("role", role)
            if charter["snapshot"] != record["snapshot"] or charter["data"].get("role") != role:
                raise ValueError("Role identity or snapshot mismatch")
            required[role] = _gates(charter["data"].get("approval_gates"), f"roles/{role}")
        if not required[role] <= _gates(stage["approval_gates"], path):
            raise IneligibleWorkflow(f"{path} is missing a required role approval gate")
        ids.add(sid)
        instructions.add(instruction.strip())
        previous = [sid]
    if data["completion_nodes"] != previous:
        raise IneligibleWorkflow("Only the final stage may complete the workflow")


def _losses(data):
    losses = []

    def add(path, reason):
        losses.append({"path": path, "reason": reason})

    for key in ("snapshot", "sha256", "provenance"):
        add("/" + key, "Retained in the companion report only.")
    for key in ("id", "schema_version", "mode", "kind"):
        add("/" + key, "No separate portable Record field in HowTo.")
    for key in sorted(data.keys() - {"brief", "scenarios", "stages", "completion_nodes", "locale"}):
        add("/data/" + key, "No separate workflow field in HowTo.")
    for key in sorted(data["scenarios"][0].keys() - {"title"}):
        add("/data/scenarios/0/" + key, "Only the scenario title is projected.")
    for key in ("inputs", "deliverable", "blocked_if"):
        add("/data/brief/" + key, "Description text only. A human must check the stop condition.")
    for i in range(len(data["stages"])):
        path = f"/data/stages/{i}/"
        add(path + "role", "Step text cannot assign authority.")
        add(path + "approval_gates", "Human warnings only. No approvals are enforced.")
        add(path + "instruction", "Combined with the role and warnings in step text.")
        add(path + "depends_on", "Position represents order only.")
        add(path + "timeout_seconds", "Omitted. A time limit does not estimate duration.")
    add("/data/completion_nodes", "HowTo has no completion predicate.")
    return losses


def _encode(value):
    body = (canonical(value) + "\n").encode()
    if len(body) > MAX_BYTES:
        raise ValueError(f"HowTo document or report exceeds {MAX_BYTES} bytes")
    return body


def project(root, key):
    """Return (JSON-LD bytes, report bytes). Skip only IneligibleWorkflow in batches."""
    root = Path(root).resolve()
    return _project(root, key, partial(load_record, root))


def prepare_batch(root):
    """Validate one build's catalog and return its snapshot, workflow IDs and projector."""
    root = Path(root).resolve()
    catalog = _catalog(root)
    snapshot, context, identities, _ = catalog
    if context["snapshot"] != snapshot:
        raise ValueError("Export context snapshot mismatch")
    workflow_ids = tuple(key for kind, key in identities if kind == "workflow")

    def read_record(kind, key):
        row = identities.get((kind, key))
        if row is None or row["path"] != f"{COLLECTIONS[kind]}/{key}.json":
            raise ValueError("Unknown catalog record")
        raw = _file(root, row["path"]).read_bytes()
        if sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("Catalog record digest mismatch")
        return envelope(row, parse_json(raw), context)

    return snapshot, workflow_ids, partial(_project, root, read_record=read_record, catalog=catalog)


def _project(root, key, read_record, catalog=None):
    record, envelope, roles = _source(root, key, read_record, catalog)
    _check(root, record, roles, read_record)
    data, url = record["data"], record["url"]
    brief = data["brief"]
    source = "https://yople.org/exports/v1/" + record["provenance"]["record_path"]
    steps = []
    for position, stage in enumerate(data["stages"], 1):
        text = [f"Role — {stage['role']}"]
        text.extend(f"Human approval required for {gate}." for gate in stage["approval_gates"])
        text.append(stage["instruction"])
        steps.append({"@type": "HowToStep", "@id": url + "#howto-step-" + stage["id"],
                      "name": stage["id"], "position": position, "text": "\n".join(text)})
    description = "\n".join(["Reference only. Human approval is required at every gate.",
                             "Inputs — " + brief["inputs"], "Intended output — " + brief["deliverable"],
                             "Stop if " + brief["blocked_if"]])
    document = _encode({"@context": {"@vocab": "https://schema.org/"}, "@type": "HowTo",
                        "@id": url + "#howto", "url": {"@id": url}, "isBasedOn": {"@id": source},
                        "name": data["scenarios"][0]["title"], "inLanguage": record["locale"],
                        "description": description, "step": steps})
    report = _encode({"version": 1, "projection": "howto@1", "media_type": "application/ld+json",
                      "round_trip": False, "publication": "disabled", "source_record_url": url,
                      "envelope_url": source, "snapshot": record["snapshot"], "provenance": record["provenance"],
                      "source_file_sha256": record["sha256"], "envelope_sha256": sha256(envelope).hexdigest(),
                      "projection_sha256": sha256(document).hexdigest(), "losses": _losses(data)})
    return document, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", help="Exact public workflow ID")
    parser.add_argument("--catalog", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--report", action="store_true", help="Print the separate JSON loss report")
    args = parser.parse_args()
    try:
        document, report = project(args.catalog, args.id)
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(2, "HowTo projection failed — " + str(exc) + "\n")
    sys.stdout.buffer.write(report if args.report else document)


if __name__ == "__main__":
    main()
