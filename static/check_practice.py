"""Replay fictional practice cases from the extracted library. No action is authorized."""

import argparse
import json
from collections import defaultdict
from datetime import date
from fractions import Fraction
from pathlib import Path


def invoices(x):
    reverse = set(x["fully_reversed"])
    groups = defaultdict(list)
    ids = [r[1] for r in x["paid"]]
    if not ids or len(set(ids)) != len(ids) or reverse.difference(ids):
        return {"hold": "ambiguous voucher or reversal"}
    for vendor, ref, period, scan, amount, currency in x["paid"]:
        if vendor not in x["verified_vendors"] or not scan:
            return {"hold": "unknown supplier or bill"}
        if ref not in reverse:
            groups[x["verified_vendors"][vendor], period, scan, amount, currency].append(ref)
    singles, clusters = [], []
    for (_, _, _, amount, currency), refs in groups.items():
        if len(refs) == 1:
            singles.extend(refs)
        else:
            clusters.append(dict(invoices=sorted(refs), possible_excess=amount*(len(refs)-1), currency=currency))
    return dict(review_clusters=clusters, singletons=sorted(singles), excluded=sorted(reverse))


def identifiers(x):
    original, saved = x["source"], x["returned"]
    if not original or original.keys() != saved.keys():
        return {"hold": "row anchor mismatch"}
    changes, rows = {}, defaultdict(list)
    for key, before in original.items():
        after = saved[key]
        rows[after].append(key)
        if before == after:
            continue
        why = "other change"
        if before.isdecimal() and after.isdecimal():
            if (before.lstrip("0") or "0") == after:
                why = "leading zeros lost"
            elif len(before) > 15 and len(before) == len(after) and before[:15] == after[:15]:
                why = "numeric precision suspect"
        changes[key] = why
    collisions = {value: sorted(keys) for value, keys in rows.items()
                  if len({original[key] for key in keys}) > 1}
    return dict(changes=changes, collisions=collisions, distinct=[len(set(original.values())), len(rows)])


def termination(x):
    missing = set(x["required"])
    for pos, (actor, kind, text, artifacts) in enumerate(x["messages"], 1):
        missing.difference_update(artifacts)
        marker, limit = x["marker"] in text, pos >= x["limit"]
        if marker and limit:
            return {"hold": "simultaneous triggers without precedence"}
        if marker or limit:
            reviewed = actor == x["reviewer"] and kind == "verdict" and text == x["marker"]
            return dict(cause="text" if marker else "limit", position=pos, actor=actor,
                        missing=sorted(missing), reviewed=reviewed, accepted=reviewed and not missing)
    return {"hold": "no trigger"}


def form(x):
    fields = x["fields"].copy()
    wrong, history = {}, []
    for edit in [None] + x["edits"]:
        if edit:
            fields[edit[0]] = edit[1]
        faults = []
        if not fields["month"].isdigit() or not 1 <= int(fields["month"]) <= 12:
            faults.append("month")
        if not fields["town"].strip():
            faults.append("town")
        for name in faults:
            target = x["summary_links"].get(name)
            if name != target:
                wrong[name] = target
        history.append(faults)
    return dict(wrong_targets=wrong, open_errors=history, final=fields)


def judges(x):
    order = x["orders"]
    if order != ["AB", "BA", "AB"] or not x["pairs"]:
        return {"hold": "unmatched orders"}
    stable = {}
    rev, ties, skip, lost, repeat = [], [], [], [], []
    for key, labels in x["pairs"].items():
        if len(labels) != 3 or any(type(v) is bool or v not in (1, 2, None, "tie", "abstain") for v in labels):
            raise ValueError("Invalid judge record")
        if None in labels:
            lost.append(key)
            continue
        a, b, c = [o[z-1] if z in (1, 2) else z for o, z in zip(order, labels)]
        if a != c:
            repeat.append(key)
        if "abstain" in (a, b):
            skip.append(key)
        elif "tie" in (a, b):
            ties.append(key)
        elif a != b:
            rev.append(key)
        else:
            stable[key] = a
    return dict(decisive_pairs=len(rev)+len(stable), reversals=rev, stable=stable,
                ties=ties, abstentions=skip, incomplete=lost, repeat_disagreements=repeat)


def reflow(x):
    widths = {int(k): v for k, v in x["visible_by_css_px"].items()}
    missing, neighbors = {}, {}
    for action in x["required"]:
        failures = sorted(w for w, actions in widths.items() if action not in actions)
        if failures:
            missing[action] = failures
            neighbors[action] = [max((w for w in widths if w < failures[0]), default=None),
                                 min((w for w in widths if w > failures[-1]), default=None)]
    local, approved = set(x["local_scroll"]), set(x["approved_regions"])
    return dict(zoom_percent=x["zoom_percent"], missing_at_px=missing, passing_flanks=neighbors,
                excepted=sorted(local & approved), unapproved=sorted(local-approved))


def calendar(x):
    differences, matching = {}, []
    start, end = map(date.fromisoformat, x["valid"])
    for day, expected in sorted(x["promised"].items()):
        when = date.fromisoformat(day)
        if not start <= when <= end:
            return {"hold": "outside feed coverage"}
        active = {s for s, weekdays in x["iso_weekdays"].items() if when.isoweekday() in weekdays}
        for d, service, action in x["exceptions"]:
            if d == day:
                {"add": active.add, "remove": active.discard}[action](service)
        actual = {trip for service in active for trip in x["trips"][service]}
        if actual == set(expected):
            matching.append(day)
        else:
            differences[day] = dict(active=sorted(active), surplus=sorted(actual-set(expected)),
                                    missing=sorted(set(expected)-actual))
    return dict(differences=differences, matching_dates=matching)


def headers(x):
    wrong = {}
    for key, (value, ids, intended) in x["cells"].items():
        resolved = [x["headers"][i] for i in ids]
        if resolved != intended:
            wrong[key] = dict(value=value, resolved=resolved, intended=intended)
    return dict(mismatches=wrong, manual_check=sorted(x["cells"]))


def headline(x):
    a, n, duration = x["before"]
    b, m, later = x["after"]
    if not (0 <= a <= n and 0 <= b <= m and min(n, m, duration, later) > 0):
        raise ValueError("Invalid counts or duration")
    if duration != later:
        return {"hold": "incomparable windows"}
    left, right = Fraction(a, n), Fraction(b, m)
    return dict(denominators=[n, m], percent=[float(100*left), float(100*right)],
                change_per_10000=float(10000*(right-left)), percentage_points=float(100*(right-left)),
                ratio=float(right/left) if left else None)


def kitchen(x):
    rows = x["weighed_shifts"]
    n = sum(row[0] for row in rows)
    if not n or any(len(row) != 4 or row[0] <= 0 or min(row[1:]) < 0 for row in rows):
        return {"hold": "missing meal denominator"}
    rates = {stage: 100*sum(row[i] for row in rows)/n
             for i, stage in enumerate(["spoilage","preparation","plate"], 1)}
    return dict(meals=n, kg_per_100=rates, largest=[s for s in rates if rates[s] == max(rates.values())],
                excluded=x["unmatched"])


# Each pair must still demonstrate its intended contrast, even if a case
# and its answer are both accidentally replaced with the control.
CHECKS = {
    "invoice-alias-collision": (invoices, lambda r: bool(r["review_clusters"])),
    "identifier-roundtrip-loss": (identifiers, lambda r: bool(r["collisions"])),
    "agent-stop-reason-replay": (termination, lambda r: not r["accepted"]),
    "form-error-routing": (form, lambda r: bool(r["wrong_targets"])),
    "judge-order-swap": (judges, lambda r: bool(r["reversals"])),
    "reflow-breakpoint-loss": (reflow, lambda r: bool(r["missing_at_px"])),
    "service-calendar-exceptions": (calendar, lambda r: bool(r["differences"])),
    "table-header-paths": (headers, lambda r: bool(r["mismatches"])),
    "headline-risk-baseline": (headline, lambda r: r["ratio"] is not None),
    "kitchen-loss-profile": (kitchen, lambda r: len(r["largest"]) == 1),
}

HOLDS = {
    "agent-stop-reason-replay": "collision",
    "headline-risk-baseline": "mismatched_windows",
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key {key}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Invalid JSON number {value}")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)


def replay(data, index):
    workflow_ids = [entry["id"] for entry in index["workflows"]]
    if not isinstance(data, dict) or data.keys() != CHECKS.keys():
        raise ValueError("Expected one group for each practice workflow")
    outcomes = {}
    for name, (check, is_case) in CHECKS.items():
        if workflow_ids.count(name) != 1:
            raise ValueError(f"{name} missing or duplicated in the workflow index")
        required = {"case", "control"}
        if name in HOLDS:
            required.add(HOLDS[name])
        samples = data[name]
        if not isinstance(samples, dict) or samples.keys() != required:
            raise ValueError(f"Missing or extra example in {name}")
        results = {}
        for label, sample in samples.items():
            outcome = check(sample)
            if label == HOLDS.get(name):
                if not outcome.get("hold"):
                    raise ValueError(f"Expected a hold in {name}/{label}")
            elif "hold" in outcome or is_case(outcome) != (label == "case"):
                raise ValueError(f"Lost case/control contrast in {name}/{label}")
            results[label] = outcome
        outcomes[name] = results
    return outcomes


def compare(outcomes, expected):
    if not isinstance(expected, dict) or expected.keys() != outcomes.keys():
        raise ValueError("Answer key has missing or extra workflow IDs")
    for name, results in outcomes.items():
        answers = expected[name]
        if not isinstance(answers, dict) or answers.keys() != results.keys():
            raise ValueError(f"Missing or extra answers in {name}")
        for label, found in results.items():
            # JSON separates boolean labels from numeric values even though False == 0.
            reference = json.dumps(answers[label], sort_keys=True, allow_nan=False)
            if json.dumps(found, sort_keys=True, allow_nan=False) != reference:
                raise ValueError(f"Answer mismatch in {name}/{label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true",
                        help="Print computed JSON without opening the answer key.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    try:
        outcomes = replay(read(root / "practice/inputs.json"), read(root / "index.json"))
        if args.show:
            print(json.dumps(outcomes, indent=2, ensure_ascii=False, allow_nan=False))
            return
        compare(outcomes, read(root / "answers/practice.json"))
    except (OSError, LookupError, TypeError, ValueError, ArithmeticError, AttributeError) as exc:
        parser.error(str(exc))
    count = sum(len(group) for group in outcomes.values())
    print(f"Matched {count} synthetic outcomes across {len(outcomes)} workflows.")
    print("Practice fixtures only. No live actions, professional approvals or compliance findings.")


if __name__ == "__main__":
    main()
