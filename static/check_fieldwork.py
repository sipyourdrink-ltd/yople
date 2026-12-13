"""Small fictional examples. Results describe comparisons only, never approvals."""

import argparse
import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from itertools import product
from math import prod
from pathlib import Path

from check_practice import compare, read


def require(test, reason="Missing or invalid fixture data."):
    if not test:
        raise ValueError(reason)


def natural(n):
    return type(n) is int and n >= 0


def result(discrepancy, **metrics):
    return dict(status="review" if discrepancy else "match", **metrics)


def transfer(x):
    # A single resolved rule and one service day. Extended GTFS hours are allowed.
    def seconds(t):
        h, m, s = map(int, t.split(":"))
        require(h >= 0 and 0 <= m < 60 and 0 <= s < 60)
        return h * 3600 + m * 60 + s

    require(len(x["routes"]) == 2 and all(x["routes"]) and x["same_service_day"] is True)
    free = seconds(x["departure"]) - seconds(x["arrival"])
    require(free >= 0, "Verify service-day normalization.")
    if x["transfer_type"] == 3:
        return result(True, prohibited=True, available_s=free)
    require(x["transfer_type"] == 2, "A resolved type 2 or type 3 rule is required.")
    minimum = x.get("minimum_s")
    require(natural(minimum), "Type 2 minimum is missing or invalid.")
    return result(free < minimum, available_s=free, minimum_s=minimum, shortfall_s=max(minimum - free, 0))


def bundle(x):
    require(
        x.get("backorders") is False and x.get("substitutions") is False,
        "Confirm disabled backorders and substitutions.",
    )
    require(datetime.fromisoformat(x["snapshot"]).tzinfo is not None)
    stock, reserved = x["on_hand"], x["reserved"]
    kits, recipes = x["advertised"], x["recipes"]
    require(stock and kits and kits.keys() == recipes.keys())
    require(all(natural(n) for n in kits.values()))
    parts = {}
    for kit, recipe in recipes.items():
        require(recipe)
        for sku, units in recipe.items():
            require(natural(units) and units and natural(stock[sku]) and natural(reserved[sku]))
            require(stock[sku] >= reserved[sku])
            parts.setdefault(sku, {})[kit] = units * kits[kit]
    components = {}
    for sku, by_kit in parts.items():
        available = stock[sku] - reserved[sku]
        required = sum(by_kit.values())
        components[sku] = dict(
            available=available, by_kit=by_kit, required=required, shortfall=max(0, required - available)
        )
    return result(any(c["shortfall"] for c in components.values()), components=components)


def clock(x):
    # Exactly one pending interval at a fixed UTC offset, no DST transition.
    raw = [x.get(k) for k in ("open", "paused", "resumed", "closed")]
    require(all(raw), "A ticket transition is missing.")
    start, pause, resume, end = stamps = [datetime.fromisoformat(t + x["fixed_utc_offset"]) for t in raw]
    require(all(t.tzinfo and not t.second and not t.microsecond for t in stamps))
    require(start <= pause < resume <= end and end - start <= timedelta(days=366))
    a, b = x["hours"]
    require(x["calendar"] and 0 <= a < b <= 24 and natural(x["reported_minutes"]))
    require(x["iso_days"] and set(x["iso_days"]) <= set(range(1, 8)))
    holidays = {date.fromisoformat(d) for d in x["holidays"]}
    day = start.replace(hour=0, minute=0)
    by_day, pending = {}, 0
    while day < end:
        if day.isoweekday() in x["iso_days"] and day.date() not in holidays:
            left = max(day + timedelta(hours=a), start)
            right = min(day + timedelta(hours=b), end)
            if right > left:
                overlap = max(0, int((min(right, resume) - max(left, pause)).total_seconds() // 60))
                by_day[day.date().isoformat()] = int((right - left).total_seconds() // 60) - overlap
                pending += overlap
        day += timedelta(days=1)
    active = sum(by_day.values())
    delta = x["reported_minutes"] - active
    return result(
        delta,
        active_by_day=by_day,
        active_minutes=active,
        paused_office_minutes=pending,
        outside_office_minutes=int((end - start).total_seconds() // 60) - active - pending,
        reported_minus_active=delta,
    )


def reflectance(x):
    require(
        x.get("product") == "C2-L2-optical" and x.get("state") == "packed",
        "A known packed C2 optical input is required.",
    )
    gain, offset, tolerance = [Decimal(str(x[k])) for k in ("gain", "offset", "tolerance")]
    require(all(v.is_finite() for v in (gain, offset, tolerance)) and gain > 0 and tolerance >= 0)
    require(x["codes"] and len(x["codes"]) == len(x["export"]) and natural(x["fill"]))
    expected, flags = [], []
    for code, raw in zip(x["codes"], x["export"]):
        require(natural(code))
        if code == x["fill"]:
            expected.append(None)
            flags.append("masked" if raw is None else "fill_as_measurement")
            continue
        wanted = gain * code + offset
        expected.append(float(wanted))
        if raw is None:
            flags.append("missing_measurement")
            continue
        value = Decimal(str(raw))
        require(value.is_finite())
        signatures = {
            "scaled_once": wanted,
            "offset_omitted": gain * code,
            "transform_omitted": code,
            "scaled_twice": gain * wanted + offset,
        }
        hits = [label for label, ref in signatures.items() if abs(value - ref) <= tolerance]
        require(len(hits) <= 1, "Scaling signatures overlap at this tolerance.")
        flags.append(hits[0] if hits else "unexplained")
    return result(any(f not in {"masked", "scaled_once"} for f in flags), expected=expected, flags=flags)


def gallery(x):
    require(
        x.get("meter_unit") == "lux" and natural(x.get("reading")) and x["reading"] > 0,
        "A documented lux reading is required.",
    )
    limit, used, hours = x["limit_lux_h"], x["used_lux_h"], x["booked_hours"]
    require(x["object"] and all(natural(v) for v in (limit, used, hours)) and limit >= used)
    remaining = limit - used
    projected = used + hours * x["reading"]
    span = remaining / x["reading"]
    return result(
        projected > limit,
        object=x["object"],
        remaining_before_lux_h=remaining,
        projected_lux_h=projected,
        excess_lux_h=max(projected - limit, 0),
        hours_at_reading=span,
        excess_hours=max(hours - span, 0),
    )


def balance(x):
    require(
        x.get("boundary_period")
        and x.get("estimate_basis") == x["boundary_period"]
        and x.get("estimate_reference"),
        "The estimate must cover the same system and period with a source.",
    )
    total, billed, free, estimate, duplicate = [
        x[k]
        for k in (
            "input_m3",
            "billed_m3",
            "authorized_unbilled_m3",
            "apparent_m3",
            "confirmed_duplicate_m3",
        )
    ]
    require(all(natural(n) for n in (total, billed, free, estimate, duplicate)) and duplicate <= billed)
    corrected = billed - duplicate
    before = total - billed - free - estimate
    after = total - corrected - free - estimate
    return result(
        before != after or after < 0,
        corrected_billed_m3=corrected,
        apparent_m3=estimate,
        residual_before_m3=before,
        residual_after_m3=after,
        change_m3=after - before,
    )


def degree(x):
    # One course from each term. Prerequisites must be completed in earlier terms.
    terms, prereq, stages, required = x["terms"], x["prerequisites"], x["stages"], x["required"]
    require(x["outcome"] and required == ["introduce", "practice", "mastery"])
    require(
        len(terms) <= 64
        and terms
        and all(isinstance(t, list) and t and len(set(t)) == len(t) for t in terms)
    )
    require(prod(map(len, terms)) <= 1000, "Too many routes for this exercise.")
    courses = {c for term in terms for c in term}
    for course in courses:
        require(stages.get(course) in required + ["none"], "A course stage is missing or ambiguous.")
        require(isinstance(prereq[course], list) and set(prereq[course]) <= courses)
    valid, gaps = 0, []
    for path in product(*terms):
        if any(not set(prereq[c]) <= set(path[:i]) for i, c in enumerate(path)):
            continue
        valid += 1
        position = 0
        for course in path:
            stage = stages[course]
            if stage == required[position]:
                position += 1
            if stage == "mastery":
                break
        if position < len(required):
            gaps.append({"route": list(path), "missing": required[position]})
    require(valid, "No valid route to inspect.")
    return result(
        gaps, outcome=x["outcome"], valid_routes=valid, covered_routes=valid - len(gaps), gaps=gaps
    )


def photo(p):
    if p.get("edit_rights") is not True:
        return {"status": "hold", "reason": "edit-rights"}
    # These are mock source records. Never infer preservation of real pixels from metadata.
    original = p["input"]
    w, h = original["size"]
    x, y, x2, y2 = p["crop"]
    a, b, c, d = original["label"]
    width, height = p["target"]
    if not (
        0 <= x < x2 <= w
        and 0 <= y < y2 <= h
        and 0 <= a < c <= w
        and 0 <= b < d <= h
        and width > 0
        and height > 0
    ):
        return {"status": "hold", "reason": "geometry"}
    problems = []
    if (
        json.dumps(original, sort_keys=True) != json.dumps(p["after"], sort_keys=True)
        or p["output"] == original["name"]
    ):
        problems.append("source-changed")
    if not (x <= a and y <= b and x2 >= c and y2 >= d):
        problems.append("label-clipped")
    if (x2 - x) * height != (y2 - y) * width:
        problems.append("aspect")
    if not p["layers"] or any(layer.get("can_disable") is not True for layer in p["layers"]):
        problems.append("flattened")
    if p["export"] != {"format": "PNG", "size": p["target"]}:
        problems.append("export")
    return {"status": "review" if problems else "match", "issues": problems}


def castle(p):
    if p.get("purpose") != "fictional-concept":
        return {"status": "hold", "reason": "scope"}
    require(p["must_touch"] and p["keep_apart"] and p["motif"] and len(p["concepts"]) == 2)
    board = {}
    for name, concept in p["concepts"].items():
        edges = {frozenset(pair) for pair in concept["adjacent"]}
        errors = []
        if not all(frozenset(pair) in edges for pair in p["must_touch"]):
            errors.append("missing-adjacency")
        if any(frozenset(pair) in edges for pair in p["keep_apart"]):
            errors.append("unwanted-adjacency")
        if concept["service"] != ["wing", "garden"]:
            errors.append("shared-route")
        if not all(frozenset(pair) in edges for pair in zip(concept["service"], concept["service"][1:])):
            errors.append("missing-route")
        if concept["motif"] != p["motif"]:
            errors.append("visual-brief")
        board[name] = errors
    eligible = [k for k, v in board.items() if not v]
    return {
        "status": "match" if len(eligible) == 1 else "review",
        "eligible": sorted(eligible),
        "issues": board,
    }


def jira(p):
    if p.get("allowed_project") != "ART" or p.get("mode") != "offline":
        return {"status": "hold", "reason": "scope"}
    require(p["observations"] and p["mapping"])
    require(all(isinstance(k, str) and k and isinstance(v, str) and v for k, v in p["mapping"].items()))
    seen = defaultdict(list)
    for key, rev, topic in p["observations"]:
        require(isinstance(key, str) and key and natural(rev) and isinstance(topic, str))
        seen[(key, rev)].append(topic)
    result = []
    for (key, rev), topics in sorted(seen.items()):
        target = None
        if key.partition("-")[0] != p["allowed_project"]:
            reason = "outside"
        elif not natural(p["latest"].get(key)) or rev != p["latest"][key]:
            reason = "stale-or-unverified"
        elif len(set(topics)) != 1:
            reason = "conflict"
        elif topics[0] not in p["mapping"]:
            reason = "unmapped"
        else:
            reason = "proposal"
            target = p["mapping"][topics[0]]
        result.append([key, rev, reason, target, len(topics) - len(set(topics))])
    return {
        "status": "review" if any(x[2] != "proposal" for x in result) else "match",
        "rows": result,
        "writes": 0,
    }


CHECKS = {
    "reversible-photo-edit": photo,
    "castle-concept-brief": castle,
    "jira-intake-dry-run": jira,
    "interchange-minimum-replay": transfer,
    "bundle-component-ceiling": bundle,
    "paused-ticket-clock": clock,
    "landsat-reflectance-decoding": reflectance,
    "gallery-light-budget": gallery,
    "water-balance-residual": balance,
    "degree-route-gaps": degree,
}


STATES = {"case": "review", "control": "match", "hold": "hold"}


def evaluate(slug, sample):
    try:
        require(isinstance(sample, dict))
        return CHECKS[slug](sample)
    except ValueError as exc:
        return {"status": "hold", "reason": str(exc)}
    except (LookupError, TypeError, ArithmeticError, AttributeError):
        return {"status": "hold", "reason": "Missing or invalid fixture data."}


def replay(groups, index):
    require(
        isinstance(groups, dict) and groups.keys() == CHECKS.keys(), "Missing or extra fieldwork groups"
    )
    workflows = [r["id"] for r in index["workflows"]]
    output = {}
    for slug, examples in groups.items():
        require(workflows.count(slug) == 1, slug + " absent or duplicated in the index")
        require(
            isinstance(examples, dict) and examples.keys() == STATES.keys(),
            slug + " requires a case, control and hold",
        )
        output[slug] = {}
        for name, sample in examples.items():
            result = evaluate(slug, sample)
            require(result["status"] == STATES[name], f"{slug}/{name} lost its expected contrast")
            output[slug][name] = result
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true", help="Print computed outcomes without reading keys.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    try:
        results = replay(read(root / "fieldwork/inputs.json"), read(root / "index.json"))
        if args.show:
            print(json.dumps(results, indent=2, ensure_ascii=False, allow_nan=False))
            return
        compare(results, read(root / "answers/fieldwork.json"))
    except (OSError, ValueError, TypeError, LookupError, AttributeError, ArithmeticError) as exc:
        parser.error(str(exc))
    print(f"Matched {sum(map(len, results.values()))} fictional outcomes across {len(results)} workflows.")
    print("Practice only. Human review is required before any action.")


if __name__ == "__main__":
    main()
