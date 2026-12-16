"""Evaluate supplied fictional community cases. No inventory, accounts or messages."""
import json
from pathlib import Path
import re

if __package__:
    from . import check_service_signals, check_review_evidence, check_everyday_planning, check_trace_reports
else:
    import check_service_signals, check_review_evidence, check_everyday_planning, check_trace_reports

SUPPLEMENTS = (check_service_signals, check_review_evidence, check_everyday_planning, check_trace_reports)


def identifier(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9-]{1,32}", value))


def minute(value):
    return type(value) is int and 0 <= value <= 1440


def fields(row, keys):
    return isinstance(row, dict) and set(row) == set(keys.split())


def identifiers(values):
    return isinstance(values, list) and 0 < len(values) <= 100 and all(identifier(v) for v in values) and len(set(values)) == len(values)


def times(values):
    return isinstance(values, list) and len(values) <= 200 and all(minute(v) for v in values) and len(set(values)) == len(values)


def evaluate(workflow, row):
    hold = {"status": "hold"}
    if not isinstance(row, dict) or row.get("fictional") is not True:
        return hold
    for package in SUPPLEMENTS:
        if workflow in package.IDS:
            return package.evaluate(workflow, row)
    if workflow == "kit-return-readiness":
        if not fields(row, "fictional kit reservation expected_pieces returned_pieces return_event turnaround_minutes"):
            return hold
        event = row["return_event"]
        if (not identifier(row["kit"]) or not identifier(row["reservation"])
                or not identifiers(row["expected_pieces"]) or not identifiers(row["returned_pieces"])
                or set(row["expected_pieces"]) != set(row["returned_pieces"])
                or not fields(event, "kit reservation minute") or event["kit"] != row["kit"]
                or event["reservation"] != row["reservation"] or not minute(event["minute"])
                or not minute(row["turnaround_minutes"])):
            return hold
        ready = event["minute"] + row["turnaround_minutes"]
        return {"status": "review", "kit": row["kit"], "ready_at": ready} if minute(ready) else hold
    if workflow == "kit-loan-window":
        if not fields(row, "fictional request preparer kit ready duration_minutes candidates staffed_pickup staffed_return reservations turnaround_minutes"):
            return hold
        ready = row["ready"]
        reservations = row["reservations"]
        if (not all(identifier(row[k]) for k in ("request", "preparer", "kit"))
                or not fields(ready, "kit minute") or ready["kit"] != row["kit"]
                or not minute(ready["minute"]) or not minute(row["duration_minutes"]) or row["duration_minutes"] == 0
                or not minute(row["turnaround_minutes"]) or not all(times(row[k]) for k in ("candidates", "staffed_pickup", "staffed_return"))
                or not isinstance(reservations, list) or len(reservations) > 200):
            return hold
        for r in reservations:
            if (not fields(r, "kit start end") or not identifier(r["kit"]) or not minute(r["start"])
                    or not minute(r["end"]) or r["start"] >= r["end"]):
                return hold
        for pickup in sorted(row["candidates"]):
            due = pickup + row["duration_minutes"]
            if (pickup < ready["minute"] or pickup not in row["staffed_pickup"] or due not in row["staffed_return"]
                    or not minute(due + row["turnaround_minutes"])):
                continue
            conflict = any(r["kit"] == row["kit"] and pickup < r["end"] + row["turnaround_minutes"]
                           and due + row["turnaround_minutes"] > r["start"] for r in reservations)
            if not conflict:
                return {"status": "review", "request": row["request"], "preparer": row["preparer"],
                        "kit": row["kit"], "pickup": pickup, "due": due}
        return hold
    if workflow == "kit-handoff-review":
        if not fields(row, "fictional request kit pickup due preparer reviewer event"):
            return hold
        event = row["event"]
        if (not all(identifier(row[k]) for k in ("request", "kit", "preparer", "reviewer"))
                or row["preparer"] == row["reviewer"] or not minute(row["pickup"]) or not minute(row["due"])
                or row["pickup"] >= row["due"] or not fields(event, "request kit minute due kind complete witness")
                or event["request"] != row["request"] or event["kit"] != row["kit"]
                or not minute(event["minute"]) or not minute(event["due"])
                or event["minute"] != row["pickup"] or event["due"] != row["due"]
                or event["kind"] != "collected" or event["complete"] is not True
                or not identifier(event["witness"]) or event["witness"] == row["preparer"]):
            return hold
        return {"status": "review", "request": row["request"], "kit": row["kit"]}
    if workflow == "onboarding-alias-state-review":
        if not fields(row, "fictional request alias receipt confirmed approved preparer reviewer"):
            return hold
        receipt = row["receipt"]
        if (not all(identifier(row[k]) for k in ("request", "alias", "preparer", "reviewer"))
                or row["preparer"] == row["reviewer"] or row["confirmed"] is not True or row["approved"] is not True
                or not fields(receipt, "request alias state") or receipt["request"] != row["request"]
                or receipt["alias"] != row["alias"] or receipt["state"] != "REGISTERED"):
            return hold
        return {"status": "review", "request": row["request"], "alias": row["alias"]}
    return hold


def check_lending_chain(row):
    """Check fictional receipt bindings; this does not execute the company graph."""
    hold = {"status": "hold"}
    if not fields(row, "fictional readiness window handoff") or row["fictional"] is not True:
        return hold
    ready = evaluate("kit-return-readiness", row["readiness"])
    window = row["window"]
    handoff = row["handoff"]
    if (ready.get("status") != "review" or not isinstance(window, dict)
            or window.get("ready") != {"kit": ready["kit"], "minute": ready["ready_at"]}):
        return hold
    proposed = evaluate("kit-loan-window", window)
    if (proposed.get("status") != "review" or not isinstance(handoff, dict)
            or any(handoff.get(key) != proposed[key] for key in ("request", "preparer", "kit", "pickup", "due"))):
        return hold
    return evaluate("kit-handoff-review", handoff)


def main():
    root = Path(__file__).resolve().parent
    if not (root / "community").is_dir():
        root = root.parent
    inputs = json.loads((root / "community/inputs.json").read_bytes())
    expected_path = root / "answers/community.json"
    if not expected_path.exists():
        expected_path = root / "community/expected.json"
    expected = json.loads(expected_path.read_bytes())
    actual = {key: {name: evaluate(key, value) for name, value in variants.items()} for key, variants in inputs.items()}
    if actual != expected:
        raise ValueError("Community control mismatch")
    composition = json.loads((root / "community/composition.json").read_bytes())
    if any(check_lending_chain(case["input"]) != case["expected"] for case in composition["cases"]):
        raise ValueError("Fictional lending receipt binding mismatch")
    print(f"Verified {len(inputs)} fictional workflows and lending receipt bindings; no external actions.")


if __name__ == "__main__":
    main()
