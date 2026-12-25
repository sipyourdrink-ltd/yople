"""Exercise the downloadable checker with the documented public examples."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ControlTests(unittest.TestCase):
    def setUp(self):
        doc = (ROOT / "docs/pilot.md").read_text(encoding="utf-8")
        self.rows = json.loads(doc.split("```json\n", 1)[1].split("```", 1)[0])

    def run_checker(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "controls.json"
            path.write_text(json.dumps(self.rows), encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-B", str(ROOT / "static/check_examples.py"), str(path)],
                cwd=directory, capture_output=True, text=True,
            )

    def test_documented_pairs(self):
        result = self.run_checker()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("12 discrepancies and 12 corrected fixtures", result.stdout)

    def test_scheduled_recovery_requires_one_verified_automatic_run(self):
        row = next(r for r in self.rows if r["id"] == "scheduled-run-recovery")
        correction = row["replace"]
        for change in ({"launch_slot": "06:00"}, {"trigger": "manual"}, {"completed_id": "F2"},
                       {"succeeded": False}, {"output_checked": False},
                       {"launch_id": "", "completed_id": "", "output_id": ""}):
            with self.subTest(change=change):
                row["replace"] = correction | change
                result = self.run_checker()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(row["id"], result.stderr)

    def test_missing_and_duplicate(self):
        self.rows[-1] = self.rows[0]
        self.assertNotEqual(self.run_checker().returncode, 0)

    def test_false_negative(self):
        self.rows[0]["problem"].update(self.rows[0]["replace"])
        result = self.run_checker()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(self.rows[0]["id"], result.stderr)

    def test_bad_correction(self):
        for row in self.rows:
            with self.subTest(pilot=row["id"]):
                patch = row["replace"]
                row["replace"] = {}
                result = self.run_checker()
                row["replace"] = patch
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(row["id"], result.stderr)
