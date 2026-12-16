"""Independent examples and boundary checks for the fictional planning exercises."""
import copy
import json
from pathlib import Path
import unittest

from static.check_everyday_planning import IDS, evaluate


HERE = Path(__file__).resolve().parents[1] / "community"
COVERAGE, PACKING, REMINDER = IDS
HOLD = {"status": "hold"}


def read(name):
    if name == "workflows.json":
        return [row for row in json.loads((HERE.parent / "data/community.json").read_bytes()) if row["id"] in IDS]
    value = json.loads((HERE / name).read_bytes())
    if name == "sources.json":
        return [row for row in value if set(row["workflows"]) & set(IDS)]
    return {key: value[key] for key in IDS}


CASES = read("inputs.json")


def example(workflow, variant="control"):
    return copy.deepcopy(CASES[workflow][variant])


class Controls(unittest.TestCase):
    def test_pairs_and_keys_are_separate(self):
        answers, keys = read("expected.json"), read("keys.json")
        cards, sources = read("workflows.json"), read("sources.json")
        self.assertEqual([card["id"] for card in cards], list(IDS))
        self.assertEqual([card["locale"] for card in cards], ["en"] * len(IDS))
        for table in (CASES, answers, keys):
            self.assertEqual(set(table), set(IDS))
        for card, source in zip(cards, sources):
            wid = card["id"]
            self.assertNotIn("answer", card)
            self.assertEqual(set(keys[wid]), {"check", "gap"})
            self.assertEqual(source["workflows"], [wid])
            self.assertEqual(source["decision"], "original-ideas")
            self.assertEqual(source["raw_disposition"], "hold")
            self.assertEqual(source["raw_publication"], "disabled")
            self.assertEqual(card["references"], [source["reference"]["url"]])
            self.assertEqual(set(CASES[wid]), {"case", "control"})
            self.assertEqual(set(answers[wid]), {"case", "control"})
            for name, row in CASES[wid].items():
                with self.subTest(workflow=wid, variant=name):
                    before = copy.deepcopy(row)
                    self.assertEqual(evaluate(wid, row), answers[wid][name])
                    self.assertEqual(row, before)

    def test_community_shape_role_gates_and_review_order(self):
        root = HERE.parent
        model = json.loads((root / "data/community.json").read_bytes())[0]
        extra = json.loads((root / "community/records.json").read_bytes())
        roles = {record["role"]: record for record in extra["roles"]}
        for card in read("workflows.json"):
            self.assertEqual(set(card), set(model))
            self.assertEqual(set(card["brief"]), set(model["brief"]))
            self.assertTrue((root / "data/departments" / (card["department"] + ".json")).is_file())
            self.assertTrue((root / "data/sops" / (card["sop"] + ".json")).is_file())
            author, reviewer = card["stages"]
            self.assertNotEqual(author["role"], reviewer["role"])
            self.assertEqual(author["depends_on"], [])
            self.assertEqual(reviewer["depends_on"], [author["id"]])
            self.assertEqual(card["completion_nodes"], [reviewer["id"]])
            for stage in card["stages"]:
                self.assertEqual(set(stage), set(model["stages"][0]))
                role = stage["role"]
                if role not in roles:
                    roles[role] = json.loads((root / "data/roles" / (role + ".json")).read_bytes())
                self.assertEqual(stage["approval_gates"], roles[role]["approval_gates"])

    def test_unknown_extra_missing_and_self_review(self):
        for wid in IDS:
            row = example(wid)
            for extra in ({"fictional": 1}, {"fictional": False}, {"reviewer": row["preparer"]},
                          {"preparer": "P00"}, {"reviewer": []}, {"status": "review"}):
                self.assertEqual(evaluate(wid, {**row, **extra}), HOLD)
            for key in row:
                reduced = row.copy()
                del reduced[key]
                self.assertEqual(evaluate(wid, reduced), HOLD)
            for unknown in ("", "other", None, []):
                self.assertEqual(evaluate(unknown, row), HOLD)
                self.assertEqual(evaluate(wid, unknown), HOLD)

    def test_partial_availability_and_reset_boundary(self):
        row = example(COVERAGE)
        row["volunteers"][0]["end"] = 59
        row["duties"][1]["eligible"] = ["A", "B"]
        self.assertEqual(evaluate(COVERAGE, row), {
            "status": "hold", "draft": {"desk": "B"}, "uncovered": ["sort"],
            "limits": {"sort": {"A": "availability", "B": "overlap"}}})
        row["volunteers"][0]["end"] = 60
        row["reset_minutes"] = 11
        self.assertEqual(evaluate(COVERAGE, row)["limits"], {"sort": {"A": "reset", "B": "overlap"}})
        row["reset_minutes"] = 10
        row["duties"].reverse()
        row["duties"][1]["eligible"].reverse()
        self.assertEqual(evaluate(COVERAGE, row)["draft"], {"desk": "A", "sort": "B"})

    def test_skip_a_long_duty_to_cover_two_with_one_token(self):
        row = example(COVERAGE)
        row["locked"] = []
        row["duties"] = [
            {"duty": "desk", "start": 0, "end": 60, "eligible": ["B"]},
            {"duty": "sort", "start": 1, "end": 25, "eligible": ["B"]},
            {"duty": "D1", "start": 35, "end": 60, "eligible": ["B"]},
        ]
        self.assertEqual(evaluate(COVERAGE, row), {
            "status": "hold", "draft": {"sort": "B", "D1": "B"},
            "uncovered": ["desk"], "limits": {"desk": {"B": "overlap"}}})
        row["duties"][2]["start"] = 34
        self.assertEqual(evaluate(COVERAGE, row)["draft"], {"desk": "B"})

    def test_inconsistent_locks_or_eligibility_stop_before_matching(self):
        for start in (29, 39):
            row = example(COVERAGE)
            row["locked"].insert(0, {"token": "A", "start": start, "end": 50})
            self.assertEqual(evaluate(COVERAGE, row), HOLD)
        for eligible in (None, [], ["Z"], ["A", "A"], [[]]):
            row = example(COVERAGE)
            row["duties"][0]["eligible"] = eligible
            self.assertEqual(evaluate(COVERAGE, row), HOLD)
        row = example(COVERAGE)
        row["volunteers"][0]["start"] = 1
        self.assertEqual(evaluate(COVERAGE, row), HOLD)
        row = example(COVERAGE)
        row["duties"][0].pop("eligible")
        self.assertEqual(evaluate(COVERAGE, row), HOLD)

    def test_reassignment_and_right_hand_lock(self):
        row = example(COVERAGE)
        row["duties"].reverse()
        self.assertEqual(evaluate(COVERAGE, row)["draft"], {"desk": "B", "sort": "A"})
        row["locked"] = [{"token": "A", "start": 50, "end": 60}]
        row["duties"] = [{"duty": "desk", "start": 10, "end": 41, "eligible": ["A"]}]
        self.assertEqual(evaluate(COVERAGE, row)["limits"], {"desk": {"A": "reset"}})
        row["duties"][0]["end"] = 40
        self.assertEqual(evaluate(COVERAGE, row)["draft"], {"desk": "A"})

    def test_separate_tool_peaks_and_total_consumables(self):
        row = example(PACKING)
        row["items"]["I1"] = "immediate_reuse"
        row["sessions"][0]["needs"] = {"sheet": 2, "stencil": 3, "I1": 0}
        row["sessions"][1]["needs"] = {"sheet": 1, "stencil": 1, "I1": 2}
        row["sessions"].append({"session": "S3", "start": 15, "end": 25,
                                "needs": {"sheet": 1, "stencil": 1, "I1": 1}})
        row["tote_slots"] = 10
        self.assertEqual(evaluate(PACKING, row), {
            "status": "hold", "packing": {"sheet": 4, "stencil": 4, "I1": 3},
            "slots": 11, "shortfall": 1})
        row["tote_slots"] = 11
        row["sessions"].reverse()
        self.assertEqual(evaluate(PACKING, row)["status"], "review")

    def test_unknown_reuse_missing_line_and_duplicate_session(self):
        row = example(PACKING)
        for rule in ("maybe", None, {}, "delayed"):
            row["items"]["stencil"] = rule
            self.assertEqual(evaluate(PACKING, row), HOLD)
        row = example(PACKING)
        row["sessions"][1]["needs"].pop("sheet")
        self.assertEqual(evaluate(PACKING, row), HOLD)
        row = example(PACKING)
        row["sessions"][1]["session"] = "S1"
        self.assertEqual(evaluate(PACKING, row), HOLD)

    def test_inclusive_threshold_and_explicit_lead(self):
        row = example(REMINDER)
        row.update(today=18, interval_days=9, lead_days=4)
        self.assertEqual(evaluate(REMINDER, row), {
            "status": "review", "evidence": "E1", "next_due_day": 22,
            "reminder_day": 18, "threshold": "reached"})
        row.update(lead_days=0)
        self.assertEqual(evaluate(REMINDER, row)["threshold"], "upcoming")
        row["today"] = 22
        self.assertEqual(evaluate(REMINDER, row)["threshold"], "reached")
        row["today"] = 31
        self.assertEqual(evaluate(REMINDER, row), HOLD)

    def test_mismatched_ambiguous_and_stale_evidence(self):
        row = example(REMINDER)
        event = row["completions"][0]
        for changes in ({"file": "F2"}, {"due_day": 11}, {"evidence": ""},
                        {"completed_day": 17}, {"completed_day": 3}):
            self.assertEqual(evaluate(REMINDER, dict(row, completions=[{**event, **changes}])), HOLD)
        for changes in ({"anchor": "auto"}, {"today": 12}, {"lead_days": 7}, {"interval_days": 0},
                        {"completions": []}, {"completions": [event, dict(event, completed_day=15)]}):
            self.assertEqual(evaluate(REMINDER, {**row, **changes}), HOLD)
        row.update(anchor="fixed", today=24)
        self.assertEqual(evaluate(REMINDER, row), HOLD)

    def test_integer_and_size_limits(self):
        for wid, field in ((COVERAGE, "reset_minutes"), (PACKING, "tote_slots"), (REMINDER, "lead_days")):
            for invalid in (True, -1, 1.0, "1", 36501, [], {}):
                self.assertEqual(evaluate(wid, {**example(wid), field: invalid}), HOLD)
        for wid, field in ((COVERAGE, "duties"), (COVERAGE, "locked"), (PACKING, "sessions")):
            row = example(wid)
            row[field] *= 13
            self.assertEqual(evaluate(wid, row), HOLD)
            for invalid in (True, 0, 1441, 60.0):
                row = example(wid)
                row[field][0]["end"] = invalid
                self.assertEqual(evaluate(wid, row), HOLD)


if __name__ == "__main__":
    unittest.main()
