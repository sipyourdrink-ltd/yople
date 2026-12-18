"""Offline checks for exactly the supplied fictional pairs. No operational authority."""

import json
from pathlib import Path

here = Path(__file__).resolve().parent


# Each rule below is valid only for its specific fictional facts. Matching
# the two copies alone would allow both to drift together.
CONTEXTS = {
    "runtime-pair-check": "For kiln K7 the approved pairs are M2/P8 and M3/P9. A trusted appraisal for run R4 covers both fields.",
    "challenge-run-match": "Render job J3 restarted. The verifier issued challenge C8 for this run. All supplied results meet the age limit of five minutes.",
    "fallback-coverage": "Caption job B4 used local encoder E1 and fallback F6. The appraisal names E1 and the router. A separate supplement lists measured fallback components.",
    "receipt-field-boundary": "An offline verifier accepts a signature for a move request. The disputed HTTP component is the path. The signed method is POST and the only other covered component is listed below.",
    "checkpoint-extension": "An offline report places ticket L5 in a 42-entry log. The previous trusted size was 36. A verified consistency result ends at 42 and identifies its start below. Assume the same log and one trusted root per size for this exercise.",
    "collector-blind-interval": "The collector is silent over minutes [12,20). A separately operated meter covers [12,16) and a second meter covers the interval below. All clocks agree.",
    "principal-seat-map": "For work order B2 the requestor is desk D, the planning agent is A, the approving desk is V and broker B is the designated executor. The current actor is B. The order ledger below labels the originating desk.",
    "broker-output-contract": "An inventory broker may return exactly bin and count to the planning agent. A paper schema shows bin plus the following fields. No values are supplied.",
    "alias-duty-split": "The curator proposes a display move as C4 and the reviewer signs as R8. The directory maps C4 to team seat T2 and R8 as below. Local rules require separate seats.",
    "expanded-batch-effect": "A human approved binding at most 30 volumes. The agent selected two disjoint shelf groups. Shelf A holds 18 volumes and shelf B holds the number below.",
    "verb-map-drift": "Catalog approval covered the tidy verb when it meant sort and tag. The new dictionary retains those effects and adds the following set.",
    "audience-partition": "A mapping agent sends two paper requests. The tile request names the tile service. The legend request targets the legend service and carries the audience below.",
    "sponsor-transfer-gap": "A layout agent changes teams. The old sponsor ends at minute 40 exclusive. The new sponsor starts at the minute below inclusive. The local rule requires exactly one sponsor at every minute.",
    "delegated-quota-return": "Parent allowance is 20 pages. Child A reserves 12 and reports 5 unused. Child B requests 11. The parent ledger confirms the following release from A.",
    "parent-stop-fanout": "After the parent job stops, child queues West and East must each acknowledge generation 6. West acknowledges 6 and East reports below.",
    "policy-cutover-queue": "A job was queued under policy A at minute 8. Policy B applies from minute 10 inclusive and requires a new decision. A minute 10 press request presents the decision revision below.",
    "status-source-outage": "A dispatch requires a current affirmative status from the designated registry. Yesterday's status was active. The current lookup outcome is below.",
    "exception-use-ledger": "A human issued exception X9 for one inspection of pump P during this shift. The ordinary rule denies inspection. The matching request arrives in the shift with the completed-use count below.",
    "unused-grant-cycle": "A local reviewer may recommend retirement of an unused export right after three complete zero-use cycles. Cycles 1 and 3 report zero. Cycle 2 appears below.",
    "agent-exit-schedule": "Agent A7 is retired. The direct assignment list is empty. Two repeating jobs remain. J1 has an accepted transfer to active desk D. J2 has the state below.",
    "disputed-crate-commit": "The move is non-idempotent. Local rules prohibit retries during review. A permit and a signed request name move Q8 for crate K to bay B. The response timed out. A separately maintained bay ledger records one committed move for K to B with the operation ID below.",
    "mirror-origin-test": "Local policy requires two independent collection roots for the same event. A signed dashboard export traces to collector R. A signed incident extract traces to the source below. R and S are separately operated observers.",
    "rollback-net-state": "A complete ordered journal starts with 14 tiles. Commit H1 removes 4. A later return of 4 references the event below. Only H1 is in scope.",
    "approval-payload-lock": "A human approved floor plan F at revision 3 for hall North only. The installation agent presents F revision 3 with the destination below."
}


def verdict(k, x):
    if not isinstance(x, dict) or x.get("fictional") is not True:
        return "hold"
    if not isinstance(k, str) or k not in CONTEXTS or x.get("context") != CONTEXTS[k]:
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


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key {key}")
        result[key] = value
    return result


def main():
    source = here if (here / "governance").is_dir() else here.parent
    folder = source / "governance"

    def read(path):
        return json.loads(path.read_bytes(), object_pairs_hook=unique_object)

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
        if not isinstance(case["context"], str) or not case["context"].strip() or case["context"] != control["context"] or case["context"] != CONTEXTS.get(k):
            raise ValueError(f"Invalid shared context for {k}")
        variable = next(iter(set(case) - {"fictional", "context"}))
        if (not isinstance(case[variable], str) or not isinstance(control[variable], str)
                or not case[variable] or not control[variable]
                or case[variable] == control[variable]):
            raise ValueError(f"Invalid counterexample for {k}")
        # The input and answer key can drift together and erase the contrast.
        for variant, status in (("case", "hold"), ("control", "review")):
            if verdict(k, pair[variant]) != status or expected[k][variant]["status"] != status:
                raise ValueError(f"Unexpected result for {k}/{variant}")
        if (
            verdict(k, {"fictional": True}) != "hold"
            or verdict(k, dict(pair["control"], fictional=False)) != "hold"
        ):
            raise ValueError(f"Missing hold for {k}")
    print("48 outcomes and 48 missing-field / non-fiction guards passed")


if __name__ == "__main__":
    main()
