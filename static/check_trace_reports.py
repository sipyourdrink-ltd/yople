"""Compare fictional TRACE report summaries. No cryptography, network or approval."""
import re


DEPTHS = ("surface", "builder", "transitive")


def _fields(row, names):
    return type(row) is dict and row.keys() == set(names.split())


def _code(value, prefix):
    return type(value) is str and re.fullmatch(prefix + r"[1-9][0-9]{0,2}", value) is not None


def _number(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def _transcript(row):
    finding, calls = row["finding"], row["calls"]
    if (not _code(row["transcript"], "T") or not _number(row["declared_attempts"], 100)
            or not _fields(finding, "record transcript signature_ok format_known digest_matches")
            or finding["record"] != row["record"] or finding["transcript"] != row["transcript"]
            or any(finding[k] is not True for k in ("signature_ok", "format_known", "digest_matches"))
            or type(calls) is not list or len(calls) > 100):
        return None
    attempts, requests = set(), set()
    for call in calls:
        if (not _fields(call, "attempt request") or not _code(call["attempt"], "A")
                or not _code(call["request"], "Q") or call["attempt"] in attempts):
            return None
        attempts.add(call["attempt"])
        requests.add(call["request"])
    return {"status": "review" if len(attempts) == row["declared_attempts"] else "hold",
            "record": row["record"], "transcript": row["transcript"],
            "declared_attempts": row["declared_attempts"], "attempts": len(attempts), "requests": len(requests)}


def _history(row):
    observations = row["observations"]
    if (not all(_number(row[k], 43200) for k in ("issued", "max_age", "skew"))
            or type(observations) is not list or not 1 <= len(observations) <= 32):
        return None
    sources, comparisons = set(), []
    for obs in observations:
        if (not _fields(obs, "source record minute independent inclusion_ok")
                or not _code(obs["source"], "M") or obs["source"] in sources
                or obs["record"] != row["record"] or not _number(obs["minute"], 43200)
                or type(obs["independent"]) is not bool or type(obs["inclusion_ok"]) is not bool):
            return None
        sources.add(obs["source"])
        elapsed, result = None, "unbound"
        if obs["independent"] and obs["inclusion_ok"]:
            elapsed = obs["minute"] - row["issued"]
            if elapsed < -row["skew"]:
                result = "too_early"
            elif elapsed > row["max_age"]:
                result = "late"
            else:
                result = "within"
        comparisons.append({"source": obs["source"], "minute": obs["minute"], "elapsed": elapsed, "result": result})
    within = all(item["result"] == "within" for item in comparisons)
    return {"status": "review" if within else "hold", "record": row["record"], "comparisons": comparisons}


def _brief(row):
    report, draft = row["report"], row["draft"]
    fields = "record appraisal_policy workload_policy mode floor depth evidence finding status"
    labels = (*DEPTHS, "named_only", "enforced", "completed")
    if (not _fields(report, fields) or report["record"] != row["record"]
            or not _code(report["appraisal_policy"], "V") or not _code(report["workload_policy"], "W")
            or not _code(report["evidence"], "E") or report["mode"] != "declared"
            or report["floor"] not in DEPTHS or report["depth"] not in DEPTHS[:2]
            or report["finding"] not in ("unresolved", "contradicted")
            or type(draft) is not list or not 1 <= len(draft) <= len(labels)
            or any(label not in labels for label in draft) or len(set(draft)) != len(draft)):
        return None

    # This exercise considers one unresolved or contradicted next level and no other findings.
    reached = DEPTHS.index(report["depth"])
    blocked = report["finding"] == "contradicted" or reached < DEPTHS.index(report["floor"])
    if report["status"] != ("contraindicated" if blocked else "affirming"):
        return None
    supported = () if blocked else (*DEPTHS[:reached + 1], "named_only")
    keep = [item for item in draft if item in supported]
    remove = [item for item in draft if item not in supported]
    note = {k: report[k] for k in ("record", "appraisal_policy", "workload_policy", "floor", "depth",
                                   "evidence", "finding")}
    return {"status": "hold" if remove else "review", **note, "keep": keep, "remove": remove}


_CHECKS = {
    "trace-transcript-review": ("transcript declared_attempts finding calls", _transcript),
    "trace-historical-window": ("issued max_age skew observations", _history),
    "trace-outcome-brief": ("report draft", _brief),
}
IDS = tuple(_CHECKS)


def evaluate(workflow, row):
    hold = {"status": "hold"}
    if workflow not in IDS:
        return hold
    fields, check = _CHECKS[workflow]
    if (not _fields(row, "fictional record preparer reviewer " + fields) or row["fictional"] is not True
            or not _code(row["record"], "R") or not _code(row["preparer"], "P")
            or not _code(row["reviewer"], "P") or row["preparer"] == row["reviewer"]):
        return hold
    return check(row) or hold
