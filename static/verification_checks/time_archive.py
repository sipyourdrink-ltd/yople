"""Independent deterministic checks for fictional archive and civil-time records."""
from collections import defaultdict


def require(condition):
    if not condition:
        raise ValueError("Invalid fixture")


def integer(value):
    require(type(value) is int)
    return value


def offset(value):
    value = integer(value)
    require(-24 * 60 < value < 24 * 60)
    return value


def digest(value):
    require(type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value))
    return value


def records(value):
    require(type(value) is dict and value and all(type(k) is str and k for k in value))
    return value


def status(problem):
    return "review" if problem else "match"


def replica_fixity(x):
    require(x["algorithm"] == "sha256")
    expected = digest(x["expected"])
    replicas = records(x["replicas"])
    matching = sorted(k for k, v in replicas.items() if digest(v) == expected)
    discrepant = sorted(set(replicas) - set(matching))
    return dict(status=status(discrepant) if matching else "hold", matching=matching, discrepant=discrepant)


def archive_payload(x):
    require(x["algorithm"] == "sha256" and type(x["require_outer_equal"]) is bool)
    require(type(x["outer"]) is list and len(x["outer"]) == 2)
    outer = [digest(v) for v in x["outer"]]
    left, right = records(x["left"]), records(x["right"])
    for roster in (left, right):
        for value in roster.values():
            digest(value)
    missing = sorted(left.keys() - right.keys())
    extra = sorted(right.keys() - left.keys())
    changed = sorted(k for k in left.keys() & right.keys() if left[k] != right[k])
    equal = outer[0] == outer[1]
    return dict(status=status(missing or extra or changed or (x["require_outer_equal"] and not equal)),
                missing=missing, extra=extra, changed=changed, container_equal=equal)


def archive_spread(x):
    required = x["required"]
    capture = records(x["capture"])
    require(type(required) is list and sorted(required) == sorted(capture))
    values = [integer(v) for v in capture.values()]
    limit = integer(x["limit"])
    require(limit >= 0)
    spread = max(values) - min(values)
    return dict(status=status(spread > limit), spread=spread)


def instant_order(x):
    instants = {}
    for name, row in records(x["records"]).items():
        require(type(row) is list and len(row) == 2)
        instants[name] = integer(row[0]) - offset(row[1])
    groups = defaultdict(list)
    for name, utc in instants.items():
        groups[utc].append(name)
    result = [sorted(groups[k]) for k in sorted(groups)]
    require(type(x["proposed"]) is list and all(type(row) is list for row in x["proposed"]))
    return dict(status=status(result != x["proposed"]), instants=instants, order=result)


def civil_fold(x):
    local = integer(x["local_minute"])
    candidates = x["offset_candidates"]
    require(type(candidates) is list and len(candidates) == 2)
    candidates = [offset(v) for v in candidates]
    require(len(set(candidates)) == 2)
    possible = sorted(local - candidate for candidate in candidates)
    selected = x["selected"]
    if selected is None:
        return {"status": "hold", "possible": possible}
    selected = offset(selected)
    require(selected in candidates)
    normalized = local - selected
    return dict(status=status(normalized != integer(x["reported"])), possible=possible, normalized=normalized)


def zone_agreement(x):
    require(type(x["rule_version"]) is str and x["rule_version"] and type(x["consistent"]) is bool)
    allowed = x["allowed"]
    require(type(allowed) is list and allowed)
    allowed = sorted({offset(v) for v in allowed})
    consistent = offset(x["offset"]) in allowed
    return dict(status=status(consistent != x["consistent"]), actual_consistent=consistent, allowed=allowed)


def day_bucket(x):
    origin = integer(x["origin"])
    require(x["day_minutes"] == 1440)
    days = {}
    for name, row in records(x["records"]).items():
        require(type(row) is list and len(row) == 2)
        days[name] = (integer(row[0]) + offset(row[1]) - origin) // 1440
    proposed = records(x["reported"])
    require(days.keys() == proposed.keys() and all(type(v) is int for v in proposed.values()))
    misassigned = sorted(k for k in days if days[k] != proposed[k])
    return dict(status=status(misassigned), days=days, misassigned=misassigned)


CHECKS = {
    "archive-replica-fixity": replica_fixity,
    "archive-container-payload-parity": archive_payload,
    "archive-composite-capture-spread": archive_spread,
    "normalized-instant-order": instant_order,
    "civil-time-fold-disambiguation": civil_fold,
    "timestamp-zone-offset-agreement": zone_agreement,
    "civil-date-bucket-ownership": day_bucket,
}
