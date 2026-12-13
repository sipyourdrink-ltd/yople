"""List eligible local drafts from a verified Yople graph. Never run tasks or approve work."""

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

if __package__:
    from .organizations import read, records, require, strings, validate
elif (HERE / "compose.py").is_file():
    from compose import read, records, require, strings, validate
else:
    from organizations import read, records, require, strings, validate


def load_graph(root, path):
    """Use packaged data, accepting only a byte-identical copy as a selector."""
    rows = read(root / "graphs.json")["graphs"]
    matches = [e for e in rows if e["id"] == path.stem]
    require(len(matches) == 1 and path.suffix == ".json", "Expected a packaged graph ID")
    row = matches[0]
    key = f"graphs/{path.name}"
    require(row["path"] == key, "Graph path mismatch")
    raw = (root / key).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == row["sha256"] and path.read_bytes() == raw,
            "Changed graph")
    graph = json.loads(raw)
    catalog = read(root / "organizations.json")
    validate(catalog, root)
    expected = [g for g in records(catalog)["graphs"] if g["id"] == path.stem]
    # A build can additionally embed an advisory schedule. Recompute readiness.
    require(len(expected) == 1 and {k: v for k, v in graph.items() if k != "schedule"} == expected[0],
            "Graph and company definitions disagree")
    index = read(root / "index.json")
    for field in ("workflow", "role", "sop"):
        group = field + "s"
        checksums = {e["id"]: e["sha256"] for e in index[group]}
        for key in sorted({n[field] for n in graph["nodes"]}):
            content = (root / group / (key + ".json")).read_bytes()
            require(hashlib.sha256(content).hexdigest() == checksums[key], f"Changed {field}")
    return graph


def next_tasks(graph, progress):
    """Inputs are retained external labels. Only completed parents can supply internal results."""
    require(isinstance(progress, dict) and not progress.keys() - {"available", "completed", "blocked"},
            "Expected a progress object with available, completed and blocked arrays")
    for name, items in progress.items():
        strings(items, name, empty=True)
    available = set(progress.get("available", []))
    completed = set(progress.get("completed", []))
    blocked = set(progress.get("blocked", []))
    nodes = {n["id"]: n for n in graph["nodes"]}
    require(available <= set(graph["inputs"]), "Unknown input or attempted internal result")
    require((completed | blocked) <= nodes.keys(), "Unknown task ID")
    require(completed.isdisjoint(blocked), "Task is both completed and blocked")
    result = {"id": graph["id"], "ready": [], "needs_inputs": {}, "human_review": [],
              "waiting": [], "blocked": [], "completed": []}
    for key, node in nodes.items():
        parents = node["depends_on"]
        waiting = not completed.issuperset(parents)
        supplied = available | {nodes[p]["output"] for p in parents if p in completed}
        missing = [name for name in node["inputs"] if name not in supplied]
        if key in completed:
            require(node["mode"] == "local-draft", "Cannot complete a human review")
            require(not waiting and not missing, "Completion lacks dependencies or inputs")
            result["completed"].append(key)
        elif key in blocked:
            result["blocked"].append(key)
        elif waiting:
            result["waiting"].append(key)
        elif missing:
            result["needs_inputs"][key] = missing
        elif node["mode"] == "human-review":
            result["human_review"].append(key)
        else:
            require(node["mode"] == "local-draft", "Unknown work mode")
            result["ready"].append(key)
    return result


def unique_pairs(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate progress key")
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path, help="Packaged graph, e.g. graphs/harvest-network.json")
    parser.add_argument("progress", type=Path, nargs="?", help="JSON arrays of available external inputs, completed and blocked IDs")
    args = parser.parse_args()
    root = HERE if (HERE / "graphs.json").exists() else HERE.parent / "dist"
    try:
        graph = load_graph(root, args.graph)
        progress = json.loads(args.progress.read_bytes(), object_pairs_hook=unique_pairs) if args.progress else {}
        result = next_tasks(graph, progress)
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
