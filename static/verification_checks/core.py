"""Deterministic checks over fictional records from the verification collection."""
from collections import Counter
from math import isfinite


def is_json_value(value):
    """Validate the JSON data model, including finite numbers and string keys."""
    if value is None or type(value) in (bool, str, int):
        return True
    if type(value) is float:
        return isfinite(value)
    if type(value) is list:
        return all(is_json_value(item) for item in value)
    if type(value) is dict:
        return all(type(key) is str and is_json_value(item) for key, item in value.items())
    return False


def json_equal(left, right):
    """Compare JSON values without Python's boolean-to-number coercion."""
    if type(left) in (int, float) and type(right) in (int, float):
        return is_json_value(left) and is_json_value(right) and left == right
    if type(left) is not type(right):
        return False
    if type(left) is list:
        return len(left) == len(right) and all(json_equal(a, b) for a, b in zip(left, right))
    if type(left) is dict:
        return (left.keys() == right.keys()
                and all(type(key) is str and json_equal(value, right[key])
                        for key, value in left.items()))
    return (left is None or type(left) in (bool, str)) and left == right


def require(condition):
    if not condition:
        raise ValueError("Invalid fixture")


def status(problems):
    return "review" if problems else "match"


def names(values):
    require(type(values) is list and bool(values)
            and all(type(v) is str and v for v in values) and len(values) == len(set(values)))
    return set(values)


def interval(value):
    require(type(value) is list and len(value) == 2 and
            all(type(v) is int for v in value) and value[0] < value[1])
    return value


def row_multiplicity(x):
    require(x["types"] == ["text", "integer"])

    def count(rows):
        require(type(rows) is list)
        for row in rows:
            require(type(row) is list and len(row) == 2 and type(row[0]) is str and type(row[1]) is int)
        return Counter(tuple(row) for row in rows)

    left, right = count(x["left"]), count(x["right"])
    missing = [list(row) + [n] for row, n in sorted((left - right).items())]
    extra = [list(row) + [n] for row, n in sorted((right - left).items())]
    return dict(status=status(missing or extra), missing=missing, extra=extra)


def export_selection(x):
    require(type(x["unit"]) is str and bool(x["unit"]))
    for row in (x["left"], x["right"]):
        require(type(row) is list and len(row) == 4 and
                all(type(v) is str and v for v in row[:2]))
        interval(row[2:])
    differences = [field for field, left, right in
                   zip(("revision", "predicate", "start", "end"), x["left"], x["right"]) if left != right]
    return dict(status=status(differences), differences=differences)


def distribution_binding(x):
    def digest(s):
        return type(s) is str and len(s) == 64 and all(c in "0123456789abcdef" for c in s)

    artifacts, built, tested, revision = (x[k] for k in ("artifacts", "built", "tested", "revision"))
    require(type(revision) is str and revision and type(artifacts) is dict and bool(artifacts)
            and all(type(k) is str and k and digest(v) for k, v in artifacts.items()))
    require(type(built) is dict and type(tested) is dict and set(built) == set(tested) == set(artifacts))
    for row in built.values():
        require(type(row) is list and len(row) == 2 and type(row[0]) is str and digest(row[1]))
    for row in tested.values():
        require(type(row) is list and len(row) == 2 and digest(row[0]) and type(row[1]) is bool)
    unsupported = sorted(name for name, value in artifacts.items()
                         if built[name] != [revision, value] or tested[name] != [value, True])
    return dict(status=status(unsupported), unsupported=unsupported)


def installation_origin(x):
    required = names(x["required"])
    runs = x["runs"]
    require(type(runs) is dict and set(runs) == required)
    for row in runs.values():
        require(type(row) is list and len(row) == 3 and type(row[0]) is str and bool(row[0])
                and row[1] in ("installed", "checkout") and type(row[2]) is bool)
    require(len({row[0] for row in runs.values()}) == len(required))
    unsupported = sorted(name for name in required if runs[name][1:] != ["installed", True])
    return dict(status=status(unsupported), unsupported=unsupported)


def read_closure(x):
    require(x["complete"] is True and x["offline"] is True)
    manifest, read = x["manifest"], x["read"]
    for record in (manifest, read):
        require(type(record) is dict and all(type(k) is str and k and type(v) is str and v for k, v in record.items()))
    require(bool(manifest))
    missing = sorted(set(manifest) - set(read))
    undeclared = sorted(set(read) - set(manifest))
    changed = sorted(k for k in set(manifest) & set(read) if manifest[k] != read[k])
    return dict(status=status(missing or undeclared or changed), missing=missing, undeclared=undeclared, changed=changed)


def member_tolerance(x):
    expected = names(x["expected"])
    reference, candidate, tolerance = (x[k] for k in ("reference", "candidate", "tolerance"))
    require(type(tolerance) is int and tolerance >= 0 and type(x["unit"]) is str and bool(x["unit"]))
    for record in (reference, candidate):
        require(type(record) is dict and all(type(k) is str and k and type(v) is int for k, v in record.items()))
    require(set(reference) == expected)
    missing, extra = sorted(expected - set(candidate)), sorted(set(candidate) - expected)
    deviations = sorted(k for k in expected & set(candidate) if abs(candidate[k] - reference[k]) > tolerance)
    return dict(status=status(missing or extra or deviations), missing=missing, extra=extra, deviations=deviations)


def capture_precision(x):
    capture, claim = interval(x["capture"]), interval(x["claim"])
    require(type(x["unit"]) is str and bool(x["unit"]) and type(x["digitized"]) is int)
    return dict(status=status(not (claim[0] <= capture[0] and capture[1] <= claim[1])), supported=capture)


def mosaic_window(x):
    cells = names(x["cells"])
    start, end = interval(x["window"])
    chosen = x["chosen"]
    require(type(chosen) is dict and set(chosen) <= cells)
    for row in chosen.values():
        require(type(row) is list and len(row) == 2 and type(row[0]) is int and type(row[1]) is bool)
    usable = sorted(c for c, (day, valid) in chosen.items() if start <= day < end and valid)
    excluded = sorted(cells - set(usable))
    return dict(status=status(excluded), usable=usable, excluded=excluded)


def qualified_zero(x):
    windows = names(x["windows"])
    minimum = x["minimum_minutes"]
    require(type(minimum) is int and minimum > 0)
    observed = x["observed"]
    require(type(observed) is dict and set(observed) <= windows)
    for row in observed.values():
        require(type(row) is list and len(row) == 3 and type(row[0]) is int and row[0] >= 0
                and type(row[1]) is bool and type(row[2]) is int and row[2] >= 0)
    valid = {k: count for k, (count, ready, minutes) in observed.items() if ready and minutes >= minimum}
    unsupported = sorted(windows - set(valid))
    return dict(status=status(unsupported), zeros=sorted(k for k, v in valid.items() if v == 0),
                positives=sorted(k for k, v in valid.items() if v > 0), unsupported=unsupported)


def archive_closure(x):
    require(x["complete"] is True and type(x["entry"]) is str)
    manifest = names(x["manifest"])
    dependencies = x["dependencies"]
    require(type(dependencies) is dict and x["entry"] in dependencies)
    for links in dependencies.values():
        require(type(links) is list and all(type(v) is str and v for v in links))
    reached = set()
    pending = [x["entry"]]
    while pending:
        node = pending.pop()
        if node not in reached:
            reached.add(node)
            require(node in dependencies)
            pending.extend(dependencies[node])
    missing = sorted(reached - manifest)
    return dict(status=status(missing), missing=missing)


def correction_descendants(x):
    require(x["complete"] is True and all(type(x[k]) is str and x[k] for k in ("old", "field")))
    outputs = names(x["outputs"])
    pending = [x["old"]]
    reached = set()
    edges = x["links"]
    require(type(edges) is list)
    for row in edges:
        require(type(row) is list and len(row) == 3 and all(type(v) is str and v for v in row))
    while pending:
        node = pending.pop()
        if node not in reached:
            reached.add(node)
            pending.extend(dst for src, dst, field in edges if src == node and field == x["field"])
    affected = sorted((reached - {x["old"]}) & outputs)
    return dict(status=status(affected), affected=affected)


CHECKS = {
    "export-row-multiplicity": row_multiplicity,
    "export-selection-boundary": export_selection,
    "distribution-test-binding": distribution_binding,
    "package-install-origin-isolation": installation_origin,
    "offline-run-input-closure": read_closure,
    "analysis-member-tolerance": member_tolerance,
    "image-acquisition-precision": capture_precision,
    "mosaic-acquisition-window": mosaic_window,
    "qualified-zero-observation": qualified_zero,
    "snapshot-resource-closure": archive_closure,
    "source-correction-descendants": correction_descendants,
}
