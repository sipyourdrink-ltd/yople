"""Check that damaged fictional governance pairs cannot pass the offline checker."""

import copy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from static import check_governance

ROOT = Path(__file__).resolve().parents[1]


class GovernanceIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads((ROOT / "governance/inputs.json").read_text())
        self.expected = json.loads((ROOT / "governance/expected.json").read_text())

    def exercise(self, cases):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base / "governance"
            folder.mkdir()
            (folder / "inputs.json").write_text(json.dumps(cases))
            (folder / "expected.json").write_text(json.dumps(self.expected))
            # Nonexistent static subfolder forces source mode, without writes.
            with patch.object(check_governance, "here", base / "static"):
                with patch("sys.stdout", new_callable=io.StringIO):
                    check_governance.main()

    def test_shared_context_drift_is_rejected(self):
        for key in self.cases:
            with self.subTest(workflow=key):
                cases = copy.deepcopy(self.cases)
                for record in cases[key].values():
                    record["context"] = "Only M2/P8 is approved for this fictional review."
                self.assertEqual(check_governance.verdict(key, cases[key]["control"]), "hold")
                with self.assertRaisesRegex(ValueError, "Invalid shared context"):
                    self.exercise(cases)

    def test_valid_pairs_pass(self):
        self.exercise(self.cases)

    def test_matching_answers_cannot_erase_case_control_contrast(self):
        key = "runtime-pair-check"
        for variant, measurement, status in (
            ("control", "M1/P8", "hold"),
            ("case", "M2/P8", "review"),
        ):
            with self.subTest(variant=variant):
                cases = copy.deepcopy(self.cases)
                cases[key][variant]["measurement"] = measurement
                with patch.dict(self.expected[key][variant], status=status):
                    with self.assertRaisesRegex(ValueError, f"Unexpected result for {key}/{variant}"):
                        self.exercise(cases)

    def test_missing_context_or_empty_pair_fails_before_verdict(self):
        for mode in ("empty_case", "missing_context", "empty_context", "changed_context",
                     "not_fictional", "no_difference", "additional_field", "wrong_shape"):
            with self.subTest(mode):
                cases = copy.deepcopy(self.cases)
                pair = cases["runtime-pair-check"]
                if mode == "empty_case":
                    pair["case"] = {}
                elif mode == "missing_context":
                    del pair["case"]["context"]
                elif mode == "empty_context":
                    pair["case"]["context"] = " "
                elif mode == "changed_context":
                    pair["case"]["context"] += " Extra assertion."
                elif mode == "not_fictional":
                    pair["case"]["fictional"] = False
                elif mode == "no_difference":
                    pair["case"]["measurement"] = pair["control"]["measurement"]
                elif mode == "additional_field":
                    pair["case"]["personal_id"] = "example"
                else:
                    pair["case"] = []
                with self.assertRaises(ValueError):
                    self.exercise(cases)

    def test_all_empty_cases_and_no_context_do_not_pass(self):
        cases = copy.deepcopy(self.cases)
        for pair in cases.values():
            pair["case"] = {}
            pair["control"].pop("context")
        with self.assertRaises(ValueError):
            self.exercise(cases)


if __name__ == "__main__":
    unittest.main()
