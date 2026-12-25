"""Replay paired synthetic checks locally. These checks confer no approval."""

import argparse
import json
import math
from pathlib import Path


def energy(d):
    rows = zip(d["wh"], d["accepted"], d["reported_wh_per_accepted"], strict=True)
    return bool(d["wh"]) and all(
        count > 0 and wh >= 0 and math.isclose(wh / count, reported)
        for wh, count, reported in rows
    )


def radio_connections(d):
    east, west, total, reported = (d[key] for key in ("east", "west", "total", "reported"))
    return all(type(n) is int and n >= 0 for n in (east, west, total, reported)) and (
        east + west == total == reported
    )


def scheduled_run(d):
    # One job, one day and one clock. Each ID must refer to the same attempt.
    return (
        all(isinstance(d[k], str) and d[k].strip() for k in ("expected_slot", "launch_id"))
        and d["launch_slot"] == d["expected_slot"]
        and d["trigger"] == "scheduled"
        and d["launch_id"] == d["completed_id"] == d["output_id"]
        and d["succeeded"] is True and d["output_checked"] is True
    )


CHECKS = {
    "scheduled-run-recovery": scheduled_run,
    "radio-listener-disconnects": radio_connections,
    "ai-use-case-risk-intake": lambda d: sorted(d["paths"]) == sorted(d["review_owners"]),
    "ai-tender-requirement-matrix": lambda d: d["required"] == d["demonstrated"],
    "wcag-release-gate": lambda d: d["candidate"] == d["success"] == d["error_recovery"],
    "clinical-data-interoperability-preflight": lambda d: (
        d["profile_checked"] is True and d["required_identifiers"] == d["observed"]
    ),
    "digital-ingest-risk-triage": lambda d: (
        d["objects"] == d["version_guidance"] == d["dependencies_complete"]
    ),
    "scope-3-data-quality-triage": lambda d: (
        0 <= d["shared"] <= min(d["covered_a"], d["covered_b"])
        and d["total"] == d["covered_a"] + d["covered_b"] - d["shared"] + d["uncovered"]
        and d["uncovered"] >= 0
    ),
    "ai-workload-energy-baseline": energy,
    "situation-report-evidence-assembly": lambda d: (
        d["combined"] is None and d["shown_households"] == d["revised_households"]
        and d["shown_people"] == d["people"]
    ),
    "agent-tool-permission-review": lambda d: sorted(d["required"]) == sorted(d["proposed"]),
    "data-story-reproducibility-pack": lambda d: d["from_rate"] > 0 and math.isclose(
        100 * (d["to_rate"] - d["from_rate"]) / d["from_rate"], d["relative_percent"]
    ),
}


def verify(rows):
    if not isinstance(rows, list) or sorted(row["id"] for row in rows) != sorted(CHECKS):
        raise ValueError("Expected exactly one pair per pilot")
    for row in rows:
        name = row["id"]
        check = CHECKS[name]
        problem = row["problem"]
        if check(problem):
            raise ValueError(f"{name} failed to detect the original discrepancy")
        if not check(problem | row["replace"]):
            raise ValueError(f"{name} rejected the corrected fixture")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("controls", type=Path)
    args = parser.parse_args()
    try:
        verify(json.loads(args.controls.read_text(encoding="utf-8")))
    except (OSError, KeyError, ValueError, TypeError, ArithmeticError) as exc:
        parser.error(str(exc))
    print(f"Verified {len(CHECKS)} discrepancies and {len(CHECKS)} corrected fixtures.")
