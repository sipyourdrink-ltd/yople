"""Exercise fictional TRACE summaries and independent counterexamples offline."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest

from import_record import convert
from static.check_community import evaluate
from static.check_trace_reports import IDS

ROOT = Path(__file__).resolve().parents[1]
TRANSCRIPT, HISTORY, BRIEF = IDS
HOLD = {"status": "hold"}
INPUTS = json.loads((ROOT / "community/inputs.json").read_bytes())


def control(wid):
    return deepcopy(INPUTS[wid]["control"])


class TraceReports(unittest.TestCase):
    def test_case_and_control_change_one_input_only(self):
        expected = json.loads((ROOT / "community/expected.json").read_bytes())
        for wid in IDS:
            case, comparison = INPUTS[wid]["case"], control(wid)
            self.assertEqual(case.keys(), comparison.keys())
            self.assertEqual(sum(case[k] != comparison[k] for k in case), 1)
            for variant, status in (("case", "hold"), ("control", "review")):
                with self.subTest(wid=wid, variant=variant):
                    row = deepcopy(INPUTS[wid][variant])
                    result = evaluate(wid, row)
                    self.assertEqual(row, INPUTS[wid][variant])
                    self.assertEqual(result["status"], status)
                    self.assertEqual(result, expected[wid][variant])

    def test_reject_bad_ids_missing_fields_and_mixed_exercises(self):
        for wid in IDS:
            row = control(wid)
            for patch in (dict(fictional=1), dict(fictional=False), dict(record="R0"), dict(preparer="P01"),
                          dict(reviewer=row["preparer"]), dict(reviewer=[]), dict(extra=True)):
                self.assertEqual(evaluate(wid, dict(row, **patch)), HOLD)
            for name in row:
                self.assertEqual(evaluate(wid, {k: v for k, v in row.items() if k != name}), HOLD)
            for other in IDS:
                if wid != other:
                    self.assertEqual(evaluate(wid, control(other)), HOLD)

    def test_transcript_binding_is_required_even_if_counts_match(self):
        row = control(TRANSCRIPT)
        for patch in (dict(signature_ok=False), dict(digest_matches=1), dict(format_known=False),
                      dict(record="R6"), dict(transcript="T9"), dict(extra="Q1")):
            updated = dict(row, finding={**row["finding"], **patch})
            self.assertEqual(evaluate(TRANSCRIPT, updated), HOLD)
        row["calls"][1]["attempt"] = "A1"
        self.assertEqual(evaluate(TRANSCRIPT, row), HOLD)
        for n in (True, "2", -1, 101):
            self.assertEqual(evaluate(TRANSCRIPT, dict(control(TRANSCRIPT), declared_attempts=n)), HOLD)

    def test_retries_are_attempts_even_for_one_request(self):
        row = control(TRANSCRIPT)
        row["calls"] = [{"attempt": f"A{i}", "request": "Q7"} for i in range(1, 101)]
        self.assertEqual(evaluate(TRANSCRIPT, dict(row, declared_attempts=100)),
                         dict(status="review", record="R7", transcript="T4", declared_attempts=100,
                              attempts=100, requests=1))
        row["calls"].append({"attempt": "A101", "request": "Q7"})
        self.assertEqual(evaluate(TRANSCRIPT, row), HOLD)

    def test_both_time_limits_and_all_independent_bounds(self):
        for minute, result in [(118, "too_early"), (119, "within"), (132, "within"), (133, "late")]:
            row = control(HISTORY)
            row["observations"][0]["minute"] = minute
            note = evaluate(HISTORY, row)
            self.assertEqual(note["status"], "review" if result == "within" else "hold")
            self.assertEqual(note["comparisons"][0]["result"], result)
            row["observations"].reverse()
            reverse = evaluate(HISTORY, row)
            self.assertEqual(reverse["status"], note["status"])
            self.assertEqual(reverse["comparisons"], note["comparisons"][::-1])

    def test_unbound_observation_never_falls_back_to_issuer_time(self):
        for key in ("independent", "inclusion_ok"):
            row = control(HISTORY)
            row["observations"][0][key] = False
            note = evaluate(HISTORY, row)
            self.assertEqual(note["status"], "hold")
            self.assertEqual(note["comparisons"][0], dict(source="M1", minute=119, elapsed=None, result="unbound"))
            self.assertEqual(note["comparisons"][1]["result"], "within")
        for field, value in (("minute", False), ("minute", 43201), ("independent", 1), ("source", "M2"),
                             ("record", "R7"), ("extra", "M1")):
            row = control(HISTORY)
            row["observations"][0][field] = value
            self.assertEqual(evaluate(HISTORY, row), HOLD)

    def test_report_preserves_gaps_and_contradictions_even_at_the_floor(self):
        for issue, minimum in product(("unresolved", "contradicted"), ("builder", "transitive")):
            row = control(BRIEF)
            acceptable = issue == "unresolved" and minimum == "builder"
            row["report"].update(finding=issue, floor=minimum, status="affirming" if acceptable else "contraindicated")
            note = evaluate(BRIEF, row)
            self.assertEqual(note["finding"], issue)
            self.assertEqual(note["evidence"], "E4")
            self.assertEqual(note["keep"], row["draft"] if acceptable else [])
            self.assertEqual(note["status"], "review" if acceptable else "hold")
            row["report"]["status"] = "contraindicated" if acceptable else "affirming"
            self.assertEqual(evaluate(BRIEF, row), HOLD)

    def test_declared_policy_and_reached_depth_do_not_prove_success(self):
        row = control(BRIEF)
        row["report"].update(depth="surface", floor="surface")
        row["draft"] = ["surface", "builder", "named_only", "completed", "enforced"]
        note = evaluate(BRIEF, row)
        self.assertEqual(note["keep"], ["surface", "named_only"])
        self.assertEqual(note["remove"], ["builder", "completed", "enforced"])
        for patch in (dict(record="R8"), dict(evidence=""), dict(mode="enforce"), dict(status="unknown")):
            self.assertEqual(evaluate(BRIEF, dict(row, report={**row["report"], **patch})), HOLD)
        for draft in ([], ["unknown"], ["builder", "builder"], [[]]):
            self.assertEqual(evaluate(BRIEF, dict(row, draft=draft)), HOLD)

    def test_source_credit_gates_and_reimport_of_the_shipped_records(self):
        dist = ROOT / "dist"
        sources = json.loads((dist / "community/sources.json").read_bytes())
        credits = (dist / "ATTRIBUTION.md").read_text(encoding="utf8")
        self.assertIn("https://creativecommons.org/licenses/by/4.0/", credits)
        for wid in IDS:
            source, = [s for s in sources if wid in s["workflows"]]
            ref = source["reference"]
            self.assertEqual(ref["repository"], "agentrust-io/trace-spec")
            self.assertRegex(ref["sha256"], r"^[a-f0-9]{64}$")
            self.assertRegex(ref["revision"], r"^[a-f0-9]{40}$")
            self.assertEqual(ref["content_license"], "CC-BY-4.0")
            self.assertEqual(source["record_license"], "Apache-2.0")
            self.assertEqual(source["decision"], "original-ideas")
            self.assertEqual(source["raw_publication"], "disabled")
            self.assertIn(ref["author"], credits)
            self.assertIn(ref["url"], credits)
            self.assertIn(ref["license_url"], credits)
            card = json.loads((dist / f"workflows/{wid}.json").read_bytes())
            self.assertEqual(card["mode"], "reference-only")
            self.assertEqual(card["references"], [ref["url"]])
            first, last = card["stages"]
            self.assertNotEqual(first["role"], last["role"])
            self.assertEqual(last["depends_on"], [first["id"]])
            self.assertEqual(card["completion_nodes"], [last["id"]])
            for step in card["stages"]:
                for path in ("sops/SOP-GOV-01", "roles/" + step["role"]):
                    gates = json.loads((dist / (path + ".json")).read_bytes())["approval_gates"]
                    self.assertTrue(set(gates) <= set(step["approval_gates"]))
            for fmt in ("json", "yaml", "md"):
                raw = (dist / f"exports/v1/workflows/{wid}.{fmt}").read_bytes()
                result = convert(raw, f"portable-{fmt}@1")
                self.assertEqual(result["record"]["data"], card)
                self.assertEqual(result["losses"], [])
                self.assertEqual(result["validation"]["catalog_admission"], "not-run")
                self.assertEqual(result["publication"], "disabled")
