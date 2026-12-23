"""Offline arithmetic decisions for fictional aggregate review exercises."""
from functools import wraps
from fractions import Fraction
from statistics import median
from decimal import Decimal
from collections import Counter
from math import isfinite


def _safe(function):
    @wraps(function)
    def checked(inputs):
        try:
            if not isinstance(inputs, dict):
                raise ValueError
            return function(inputs)
        except (KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError, ArithmeticError):
            return {"status": "hold"}
    return checked


def _number(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError
    return Fraction(str(value))


def _count(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError
    return value


def _json_number(value):
    # Arithmetic stays rational until the number crosses the JSON boundary.
    if value.denominator == 1:
        return int(value)
    number = float(value)
    if not isfinite(number) or number == 0:
        raise ValueError
    return number


def _result(reported, actual, **diagnostics):
    computed = _json_number(actual)
    # Compare to the value the reader can actually reproduce from the answer.
    correct = _number(reported) == _number(computed)
    return {"status": "match" if correct else "review",
            **diagnostics, "computed": computed}


def _list(value, size=None):
    if not isinstance(value, list) or not value or (size is not None and len(value) != size):
        raise ValueError
    return value


def _labels(values):
    if any(type(value) is not str or not value for value in _list(values)):
        raise ValueError
    return values


def _stratum_rate(row):
    success, total = _list(row, 2)
    success, total = _count(success), _count(total, 1)
    if success > total:
        raise ValueError
    return Fraction(success, total)


@_safe
def fixed_mix(data):
    reference = [_number(w) for w in _list(data["reference"])]
    if any(w < 0 for w in reference) or sum(reference) <= 0:
        raise ValueError
    old = [_stratum_rate(r) for r in _list(data["old"], len(reference))]
    new = [_stratum_rate(r) for r in _list(data["new"], len(reference))]
    if data["strata_agree"] is not True:
        raise ValueError
    old_mix = 100 * sum(w * r for w, r in zip(reference, old)) / sum(reference)
    new_mix = 100 * sum(w * r for w, r in zip(reference, new)) / sum(reference)
    return _result(data["reported"], new_mix - old_mix,
                   old_percent=_json_number(old_mix), new_percent=_json_number(new_mix))


@_safe
def pooled_mean(data):
    if data["scope_agrees"] is not True:
        raise ValueError
    rows = [(_count(row[0], 1), _number(row[1])) for row in
            (_list(item, 2) for item in _list(data["batches"]))]
    count = sum(n for n, _ in rows)
    return _result(data["reported"], sum(n * mean for n, mean in rows) / count, count=count)


@_safe
def pooled_variance(data):
    if data["variance_convention"] != "sample" or data["scope_agrees"] is not True:
        raise ValueError
    groups = [(_count(row[0], 2), _number(row[1]), _number(row[2])) for row in
              (_list(item, 3) for item in _list(data["groups"]))]
    if any(var < 0 for _, _, var in groups):
        raise ValueError
    count = sum(n for n, _, _ in groups)
    mean = sum(n * avg for n, avg, _ in groups) / count
    within = sum((n - 1) * var for n, _, var in groups)
    between = sum(n * (avg - mean) ** 2 for n, avg, _ in groups)
    return _result(data["reported"], (within + between) / (count - 1),
                   count=count, within_ss=_json_number(within), between_ss=_json_number(between))


@_safe
def exposure_rate(data):
    if data["hours_qualified"] is not True:
        raise ValueError
    rows = [(_count(row[0]), _number(row[1])) for row in
            (_list(item, 2) for item in _list(data["intervals"]))]
    if any(hours <= 0 for _, hours in rows):
        raise ValueError
    events = sum(n for n, _ in rows)
    hours = sum(h for _, h in rows)
    return _result(data["reported"], 100 * events / hours, events=events, hours=_json_number(hours))


@_safe
def chained_change(data):
    start = _number(data["start"])
    if start <= 0 or data["same_series"] is not True:
        raise ValueError
    value = start
    for movement in _list(data["percent_changes"]):
        factor = 1 + _number(movement) / 100
        if factor <= 0:
            raise ValueError
        value *= factor
    return _result(data["reported"], 100 * (value / start - 1), ending=_json_number(value))


@_safe
def annual_window(data):
    if data["same_basis"] is not True:
        raise ValueError
    a = [_number(x) for x in _list(data["year_a"], 12)]
    b = [_number(x) for x in _list(data["year_b"], 12)]
    if min(a + b) <= 0:
        raise ValueError
    return _result(data["reported"], 100 * (sum(b) / sum(a) - 1),
                   december_change=_json_number(100 * (b[-1] / a[-1] - 1)))


@_safe
def directional_score(data):
    if data["rule_declared"] is not True:
        raise ValueError
    components = []
    for item in _list(data["metrics"]):
        baseline, current, direction = _list(item, 3)
        baseline, current = _number(baseline), _number(current)
        if baseline <= 0 or current < 0 or direction not in ("up", "down"):
            raise ValueError
        orientation = 1 if direction == "up" else -1
        components.append(100 * orientation * (current - baseline) / baseline)
    return _result(data["reported"], sum(components) / len(components),
                   component_percent=[_json_number(x) for x in components])


@_safe
def conversion_precision(data):
    value = _number(data["value"])
    factor = _number(data["factor"])
    increment = _number(data["target_increment"])
    reported = data["reported"]
    if factor <= 0 or increment <= 0 or not isinstance(reported, str):
        raise ValueError
    exact = value * factor
    text = data["target_increment_str"]
    if type(text) is not str or not text or len(text) > 64:
        raise ValueError
    q = Decimal(text)
    if (not q.is_finite() or q <= 0 or q.as_tuple().digits != (1,)
            or abs(q.as_tuple().exponent) > 324 or Fraction(q) != increment):
        raise ValueError
    # Round once to the nearest whole increment, ties to even. Decimal tuple
    # construction preserves the requested zeros independently of context.
    count = round(exact / increment)
    display = format(Decimal((int(count < 0), Decimal(abs(count)).as_tuple().digits,
                              q.as_tuple().exponent)), "f")
    return {"status": "match" if reported == display else "review", "display": display}


@_safe
def withheld_cells(data):
    cells = _list(data["cells"])
    legend = data["legend"]
    if not isinstance(legend, dict) or set(legend.values()) != {"withheld", "rounded-zero", "unavailable"}:
        raise ValueError
    total = Fraction(0)
    counts = Counter({"numeric": 0, "withheld": 0, "rounded-zero": 0, "unavailable": 0})
    for cell in cells:
        if isinstance(cell, str):
            counts[legend[cell]] += 1
        else:
            number = _number(cell)
            if number < 0:
                raise ValueError
            total += number
            counts["numeric"] += 1
    proposed = data["reported"]
    if not isinstance(proposed, dict) or type(proposed.get("complete")) is not bool:
        raise ValueError
    complete = counts["numeric"] == len(cells)
    correct = (proposed["complete"] == complete and
               _number(proposed["numeric_subtotal"]) == _number(_json_number(total)))
    return {"status": "match" if correct else "review", "complete": complete,
            "numeric_subtotal": _json_number(total), **dict(counts)}


@_safe
def frame_gaps(data):
    if data["target_certified"] is not True or data["alias_map_complete"] is not True:
        raise ValueError
    target = _labels(data["target"])
    entries = _labels(data["canonical_entries"])
    if len(set(target)) != len(target):
        raise ValueError
    missing = sorted(set(target) - set(entries))
    extra = sorted(set(entries) - set(target))
    counts = Counter(entries)
    dup = sum(n - 1 for n in counts.values())
    covered = len(set(target) & set(entries))
    return _result(data["reported"], Fraction(covered), missing=missing, extra=extra, duplicate_rows=dup)


@_safe
def collection_response(data):
    if data["convention"] != "pending-in-denominator":
        raise ValueError
    full, partial, failed, outside, pending = [
        _count(data[key]) for key in ("full", "partial", "failed", "outside", "pending")]
    if data["partials_qualify"] is not True:
        raise ValueError
    numerator = full + partial
    denominator = full + partial + failed + pending
    return _result(data["reported"], Fraction(100 * numerator, denominator),
                   numerator=numerator, denominator=denominator, excluded=outside)


@_safe
def finite_population(data):
    if data["design"] != "simple-random-without-replacement-complete":
        raise ValueError
    n, population = _count(data["sample"], 2), _count(data["population"], 2)
    variance = _number(data["sample_variance"])
    if n > population or variance < 0:
        raise ValueError
    return _result(data["reported"], (1 - Fraction(n, population)) * variance / n,
                   sampling_fraction=_json_number(Fraction(n, population)))


@_safe
def combined_median(data):
    if data["scope_agrees"] is not True:
        raise ValueError
    groups = [[_number(value) for value in _list(group)] for group in _list(data["groups"])]
    members = [value for group in groups for value in group]
    return _result(data["reported"], Fraction(median(members)), count=len(members))


@_safe
def scaled_variance(data):
    variance = _number(data["variance"])
    factor = _number(data["factor"])
    _number(data["offset"])
    if variance < 0 or not factor or data["conversion_exact"] is not True:
        raise ValueError
    return _result(data["reported"], variance * factor ** 2)


@_safe
def inverse_probability_total(data):
    if data["design_qualified"] is not True:
        raise ValueError
    rows = [(_number(row[0]), _number(row[1])) for row in
            (_list(item, 2) for item in _list(data["sample"]))]
    if any(probability <= 0 or probability > 1 for _, probability in rows):
        raise ValueError
    total = sum(value / probability for value, probability in rows)
    return _result(data["reported"], total, sample_count=len(rows))


CHECKS = {
    "aggregate-reference-mix": fixed_mix,
    "aggregate-batch-mean": pooled_mean,
    "aggregate-overall-variance": pooled_variance,
    "aggregate-exposure-rate": exposure_rate,
    "aggregate-chained-percent": chained_change,
    "aggregate-annual-window": annual_window,
    "aggregate-score-direction": directional_score,
    "aggregate-converted-precision": conversion_precision,
    "aggregate-withheld-cells": withheld_cells,
    "aggregate-frame-gaps": frame_gaps,
    "aggregate-collection-response": collection_response,
    "aggregate-finite-population": finite_population,
    "aggregate-combined-median": combined_median,
    "aggregate-scaled-variance": scaled_variance,
    "aggregate-design-total": inverse_probability_total,
}
