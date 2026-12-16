"""Offline checks for exactly the supplied fictional pairs. No operational authority."""

import json
from pathlib import Path

here = Path(__file__).resolve().parent


def verdict(k, x):
    if not isinstance(x, dict) or x.get("fictional") is not True:
        return "hold"
    try:
        match k:
            case "runtime-pair-check":
                ok = x["measurement"] in {"M2/P8", "M3/P9"}
            case "challenge-run-match":
                ok = x["returned_challenge"] == "C8"
            case "fallback-coverage":
                ok = {"F6", "E1"} <= {"E1", "router", x["supplement"]}
            case "receipt-field-boundary":
                ok = x["component"] == "@path"
            case "checkpoint-extension":
                ok = x["start"] == "36"
            case "collector-blind-interval":
                ok = x["second"] == "[16,20)"
            case "principal-seat-map":
                ok = x["origin"] == "D"
            case "broker-output-contract":
                ok = x["fields"] == "count"
            case "alias-duty-split":
                ok = x["review_seat"] == "T9"
            case "expanded-batch-effect":
                ok = x["shelf_b"].isdigit() and 18 + int(x["shelf_b"]) <= 30
            case "verb-map-drift":
                ok = x["added"] == "none"
            case "audience-partition":
                ok = x["legend_audience"] == "legend"
            case "sponsor-transfer-gap":
                ok = x["start"] == "40"
            case "delegated-quota-return":
                ok = (
                    x["released"].isdigit() and 11 <= 20 - 12 + int(x["released"]) <= 13
                )
            case "parent-stop-fanout":
                ok = x["east"] == "6"
            case "policy-cutover-queue":
                ok = x["revision"] == "B"
            case "status-source-outage":
                ok = x["lookup"] == "active"
            case "exception-use-ledger":
                ok = x["uses"] == "0"
            case "unused-grant-cycle":
                ok = x["cycle_two"] == "zero"
            case "agent-exit-schedule":
                ok = x["job_two"] == "disabled_confirmed"
            case "disputed-crate-commit":
                ok = x["commit_id"] == "Q8"
            case "mirror-origin-test":
                ok = x["second_root"] == "S"
            case "rollback-net-state":
                ok = x["return_for"] == "H1"
            case "approval-payload-lock":
                ok = x["hall"] == "North"
            case _:
                return "hold"
    except (KeyError, AttributeError, TypeError, ValueError):
        return "hold"
    return "review" if ok else "hold"


def main():
    source = here if (here / "governance").is_dir() else here.parent
    folder = source / "governance"

    def read(path):
        return json.loads(path.read_bytes())

    cases = read(folder / "inputs.json")
    expected = read(
        source / "answers" / "governance.json"
        if source == here
        else folder / "expected.json"
    )
    if cases.keys() != expected.keys() or len(cases) != 24:
        raise ValueError("Mismatched case set")
    for k, pair in cases.items():
        if not isinstance(pair, dict) or set(pair) != {"case", "control"} or set(pair) != set(expected[k]):
            raise ValueError(k)
        case, control = pair["case"], pair["control"]
        # A successful hold for missing inputs does not make an empty or
        # overwritten fixture valid. Require a genuine paired counterexample.
        if not isinstance(case, dict) or not isinstance(control, dict):
            raise ValueError(f"Invalid pair for {k}")
        if set(case) != set(control) or len(case) != 3 or "fictional" not in case or "context" not in case:
            raise ValueError(f"Invalid pair fields for {k}")
        if case["fictional"] is not True or control["fictional"] is not True:
            raise ValueError(f"Non-fictional pair for {k}")
        if not isinstance(case["context"], str) or not case["context"].strip() or case["context"] != control["context"]:
            raise ValueError(f"Invalid shared context for {k}")
        variable = next(iter(set(case) - {"fictional", "context"}))
        if (not isinstance(case[variable], str) or not isinstance(control[variable], str)
                or not case[variable] or not control[variable]
                or case[variable] == control[variable]):
            raise ValueError(f"Invalid counterexample for {k}")
        for variant, x in pair.items():
            if verdict(k, x) != expected[k][variant]["status"]:
                raise ValueError(f"Unexpected result for {k}/{variant}")
        if (
            verdict(k, {"fictional": True}) != "hold"
            or verdict(k, dict(pair["control"], fictional=False)) != "hold"
        ):
            raise ValueError(f"Missing hold for {k}")
    print("48 outcomes and 48 missing-field / non-fiction guards passed")


if __name__ == "__main__":
    main()
