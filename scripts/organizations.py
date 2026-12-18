"""Validate and compose Yople's reference graphs locally. Never execute a workflow."""

import argparse
import hashlib
import json
import re
import shutil
from graphlib import CycleError, TopologicalSorter
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def fields(row, *names):
    require(isinstance(row, dict), "Expected an object")
    for name in names:
        value = row.get(name)
        require(isinstance(value, str) and value.strip(), f"Missing or invalid {name}")


def strings(items, label, *, empty=False):
    require(isinstance(items, list) and (empty or items), f"Invalid {label}")
    require(all(isinstance(x, str) and x.strip() for x in items), f"Invalid {label}")
    require(len(set(items)) == len(items), f"Duplicate {label}")


def keyed(rows, *, graph=None):
    """Index a list, reporting all node ID conflicts within a company graph."""
    require(isinstance(rows, list) and rows, "Expected a nonempty array")
    positions = {}
    for number, row in enumerate(rows, 1):
        fields(row, "id", "title")
        key = row["id"]
        require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key), f"Invalid ID {key}")
        if graph is None:
            require(key not in positions, f"Duplicate ID {key}")
        positions.setdefault(key, []).append(str(number))

    if graph is not None:
        errors = [f"Duplicate ID {key} (rows {', '.join(numbers)})"
                  for key, numbers in positions.items() if len(numbers) > 1]
        missing = {}
        for number, node in enumerate(rows, 1):
            strings(node["depends_on"], "dependencies", empty=True)
            for parent in node["depends_on"]:
                if parent not in positions:
                    missing.setdefault(parent, []).append(str(number))
        for parent, numbers in missing.items():
            where = "row" if len(numbers) == 1 else "rows"
            errors.append(f"Unknown dependency {parent!r} ({where} {', '.join(numbers)})")
        if errors:
            raise ValueError("\n".join([f"Invalid nodes in {graph}", *errors]))

    return {row["id"]: row for row in rows}


def order(dependencies):
    """One sink in a finite DAG also guarantees a connected graph."""
    parents = {parent for deps in dependencies.values() for parent in deps}
    require(parents <= dependencies.keys(), "Unknown dependency")
    try:
        result = list(TopologicalSorter(dependencies).static_order())
    except CycleError as err:
        raise ValueError("Dependency cycle") from err
    require(len(dependencies.keys() - parents) == 1, "Expected one final result")
    return result


def validate_company(company, root, ids):
    fields(company, "mission", "trigger", "domain", "deliverable")
    strings(company["inputs"], "company inputs")
    nodes = keyed(company["nodes"], graph=company["id"])
    for node in nodes.values():
        fields(node, "workflow", "sop", "role", "output", "acceptance", "stop_if", "mode")
        strings(node["inputs"], "node inputs")
        require(node["mode"] in ("local-draft", "human-review"), "Unknown work mode")
        for field in ("workflow", "role", "sop"):
            require(node[field] in ids[field], f"Unknown {field} on {company['id']}/{node['id']}")
        card = read(root / "workflows" / (node["workflow"] + ".json"))
        require(node["role"] in {s["role"] for s in card["stages"]}, "Role absent from workflow")
        require(node["sop"] in {s["sop"] for s in card["scenarios"]}, "SOP absent from workflow")

    sequence = order({k: n["depends_on"] for k, n in nodes.items()})
    external = set(company["inputs"])
    outputs = {n["output"] for n in nodes.values()}
    require(len(outputs) == len(nodes) and outputs.isdisjoint(external), "Ambiguous output")
    seen = set()
    used = set()
    for key, node in nodes.items():
        parents = node["depends_on"]
        require(seen.issuperset(parents), "Parents must come first")
        needed = {nodes[k]["output"] for k in parents}
        inputs = set(node["inputs"])
        require(needed == inputs - external, "Node inputs and dependencies disagree")
        used.update(inputs & external)
        seen.add(key)
    require(used == external, "Unused company input")
    last = nodes[sequence[-1]]
    require(last["output"] == company["deliverable"], "Incorrect final deliverable")
    require(last["mode"] == "human-review", "Final human review required")


def compose(catalog, members, handoffs):
    """Join validated companies through exact artifact matches. Return a plan only."""
    companies = keyed(catalog["organizations"])
    strings(members, "members")
    require(len(members) >= 2 and companies.keys() >= set(members), "Select at least two known companies")
    require(isinstance(handoffs, list), "Expected a handoff array")
    incoming = {m: {} for m in members}
    for edge in handoffs:
        fields(edge, "from", "to", "artifact", "acceptance")
        source, target, artifact = edge["from"], edge["to"], edge["artifact"]
        require(source in incoming and target in incoming and source != target, "Invalid handoff endpoints")
        require(set(edge) == {"from", "to", "artifact", "acceptance"}, "Unexpected handoff fields")
        require(artifact == companies[source]["deliverable"], "Incorrect producer artifact")
        require(artifact in companies[target]["inputs"], "Recipient cannot consume this artifact")
        require(artifact not in incoming[target], "Multiple handoffs for one input")
        incoming[target][artifact] = source

    sequence = order({m: list(edges.values()) for m, edges in incoming.items()})
    nodes, inputs = [], []
    for m in sequence:
        company = companies[m]
        inputs.extend(x for x in company["inputs"] if x not in incoming[m])
        for node in company["nodes"]:
            deps = [f"{m}:{key}" for key in node["depends_on"]]
            for item in node["inputs"]:
                if item in incoming[m]:
                    source = incoming[m][item]
                    deps.append(f"{source}:{companies[source]['nodes'][-1]['id']}")
            nodes.append({**node, "id": f"{m}:{node['id']}", "organization": m, "depends_on": deps})
    return {"version": 1, "members": sequence, "handoffs": handoffs, "inputs": list(dict.fromkeys(inputs)),
            "nodes": nodes, "deliverable": companies[sequence[-1]]["deliverable"]}


def validate(catalog, root):
    require(catalog["version"] == 1, "Unsupported organization library version")
    index = read(root / "index.json")
    ids = {k: {e["id"] for e in index[k + "s"]} for k in ("workflow", "role", "sop")}
    keyed(catalog["organizations"] + catalog["enterprises"])
    for company in catalog["organizations"]:
        validate_company(company, root, ids)
    for enterprise in catalog["enterprises"]:
        fields(enterprise, "mission", "deliverable")
        plan = compose(catalog, enterprise["members"], enterprise["handoffs"])
        require(enterprise["deliverable"] == plan["deliverable"], "Wrong enterprise deliverable")


def write(path, record):
    raw = (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode()
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def records(catalog):
    companies = [{"version": 1, **company} for company in catalog["organizations"]]
    enterprises = [{**e, **compose(catalog, e["members"], e["handoffs"])} for e in catalog["enterprises"]]
    graphs = [{**row, "kind": kind} for kind, rows in (("company", companies), ("enterprise", enterprises))
              for row in rows]
    return {"companies": companies, "enterprises": enterprises, "graphs": graphs}


def build(root):
    """Generate stable records separately from the upstream snapshot index."""
    catalog = read(root / "organizations.json")
    validate(catalog, root)
    for group, rows in records(catalog).items():
        (root / group).mkdir(exist_ok=True)
        entries = []
        for row in rows:
            path = f"{group}/{row['id']}.json"
            digest = write(root / path, row)
            summary = {k: row[k] for k in ("id", "title", "mission", "kind", "domain") if k in row}
            entries.append({**summary, "path": path, "sha256": digest})
        write(root / (group + ".json"), {"version": 1, group: entries})
    shutil.copyfile(__file__, root / "compose.py")
    shutil.copyfile(Path(__file__).with_name("next_tasks.py"), root / "next_tasks.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON object with members and handoffs")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    root = here if (here / "organizations.json").exists() else here.parent / "data"
    try:
        catalog = read(root / "organizations.json")
        validate(catalog, root)
        plan = read(args.plan)
        require(isinstance(plan, dict), "Expected a JSON plan object")
        result = compose(catalog, plan["members"], plan["handoffs"])
        require(plan.get("deliverable", result["deliverable"]) == result["deliverable"],
                "Wrong enterprise deliverable")
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
