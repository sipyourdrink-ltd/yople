"""Offline practice checker contracts. Build the distribution for the archive test."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
AGENT = "agent-stop-reason-replay"
HEADLINE = "headline-risk-baseline"


def invoke(folder, *options):
    return subprocess.run(
        [sys.executable, "-B", str(folder / "check_practice.py"), *options],
        cwd=folder.parent, capture_output=True, text=True, check=False,
    )


class PracticeTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "Yople"
        (self.folder / "practice").mkdir(parents=True)
        (self.folder / "answers").mkdir()
        shutil.copy(ROOT / "static/check_practice.py", self.folder)
        self.inputs = self.folder / "practice/inputs.json"
        self.answers = self.folder / "answers/practice.json"
        self.index = self.folder / "index.json"
        shutil.copy(ROOT / "practice/inputs.json", self.inputs)
        shutil.copy(ROOT / "practice/expected.json", self.answers)
        self.data = json.loads(self.inputs.read_bytes())
        self.key = json.loads(self.answers.read_bytes())
        self.ids = [{"id": k} for k in self.data] + [{"id": "unrelated-workflow"}]
        self.index.write_text(json.dumps({"workflows": self.ids}), encoding="utf-8")

    def reject(self, *options):
        result = invoke(self.folder, *options)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Matched", result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_offline_replay_from_another_directory(self):
        result = invoke(self.folder)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Matched 22 synthetic outcomes across 10 workflows", result.stdout)
        self.answers.unlink()
        result = invoke(self.folder, "--show")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), self.key)
        self.reject()

    def test_missing_or_duplicate_index_entry(self):
        for rows in (self.ids[1:], self.ids + self.ids[:1]):
            self.index.write_text(json.dumps({"workflows": rows}), encoding="utf-8")
            self.reject("--show")

    def test_duplicate_keys_and_unknown_groups(self):
        for path in (self.inputs, self.answers):
            original = path.read_text(encoding="utf-8")
            path.write_text(original.replace('"case":', '"case":{},"case":', 1), encoding="utf-8")
            self.reject()
            path.write_text(original, encoding="utf-8")
        self.inputs.write_text(json.dumps(dict(self.data, unknown={})), encoding="utf-8")
        self.reject("--show")

    def test_group_and_hold_cannot_disappear_from_both_files(self):
        for data, path in ((self.data, self.inputs), (self.key, self.answers)):
            del data[AGENT]["collision"]
            path.write_text(json.dumps(data), encoding="utf-8")
        self.reject()
        self.reject("--show")
        for data, path in ((self.data, self.inputs), (self.key, self.answers)):
            del data[AGENT]
            path.write_text(json.dumps(data), encoding="utf-8")
        self.reject()

    def test_holds_are_distinct_from_success(self):
        for name, label in ((AGENT, "collision"), (HEADLINE, "mismatched_windows")):
            with self.subTest(workflow=name):
                group = self.data[name]
                original = group[label]
                group[label] = group["control"]
                self.inputs.write_text(json.dumps(self.data), encoding="utf-8")
                self.reject("--show")
                group[label] = original

    def test_all_ten_cases_need_their_own_contrast(self):
        for name, group in self.data.items():
            with self.subTest(workflow=name):
                changed = self.data | {name: group | {"case": group["control"]}}
                self.inputs.write_text(json.dumps(changed), encoding="utf-8")
                self.reject("--show")

    def test_incorrect_or_incomplete_answer_key(self):
        self.key[AGENT]["case"]["accepted"] = 0  # False is not a numeric label.
        self.answers.write_text(json.dumps(self.key), encoding="utf-8")
        self.reject()
        del self.key[AGENT]["case"]
        self.answers.write_text(json.dumps(self.key), encoding="utf-8")
        self.reject()


class PracticeDistributionTests(unittest.TestCase):
    def test_checker_and_practice_records_in_archive(self):
        dist = ROOT / "dist"
        with TemporaryDirectory() as folder, ZipFile(dist / "yople.zip") as archive:
            extracted = Path(folder) / "Yople"
            for item in ("check_practice.py", "index.json", "practice/README.md",
                         "practice/inputs.json", "answers/practice.json"):
                payload = archive.read("Yople/" + item)
                self.assertEqual(payload, (dist / item).read_bytes())
                destination = extracted / item
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(payload)
            result = invoke(extracted)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Matched 22 synthetic outcomes across 10 workflows", result.stdout)
            self.assertEqual(
                json.loads(invoke(extracted, "--show").stdout),
                json.loads((ROOT / "practice/expected.json").read_bytes()),
            )
