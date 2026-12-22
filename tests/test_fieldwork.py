"""Acceptance tests for isolated rehearsal data and the offline fieldwork checker."""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.library import read

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
PHOTO = "reversible-photo-edit"
CASTLE = "castle-concept-brief"
JIRA = "jira-intake-dry-run"


class FieldworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = read(DIST / "index.json")
        cls.cards = read(ROOT / "data/fieldwork.json")
        cls.inputs = read(DIST / "fieldwork/inputs.json")
        cls.expected = read(DIST / "answers/fieldwork.json")
        cls.ids = {c["id"] for c in cls.cards}

    def test_canonical_identity_and_provenance(self):
        evidence = read(ROOT / "fieldwork/references.json")
        earlier = {e["id"] for e in read(ROOT / "data/index.json")["workflows"]}
        for group in ("pilot", "practice"):
            earlier.update(e["id"] for e in read(ROOT / f"data/{group}.json"))
        self.assertEqual(len(earlier), 182)
        self.assertFalse(self.ids & earlier)
        self.assertEqual(len(self.ids), 10)
        self.assertEqual(self.ids, evidence.keys())
        for card in self.cards:
            wid = card["id"]
            item = evidence[wid]
            self.assertEqual((item["license"], item["use"]), ("Apache-2.0", "citation-only"))
            self.assertIn(card["nearest_id"], earlier)
            self.assertTrue(card["delta"].strip())
            self.assertEqual([r["url"] for r in item["references"]], card["references"])
            self.assertGreaterEqual(len(set(card["references"])), 2)
            self.assertNotIn("answer", card)
            for source in item["references"]:
                self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
                self.assertRegex(source["observed"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertTrue(source["publisher"] and source["supports"])
            public = read(DIST / f"workflows/{wid}.json")
            self.assertEqual((public["mode"], public["version"]), ("reference-only", item["version"]))
            self.assertTrue(public["source"].endswith("/docs/fieldwork.md"))
            self.assertTrue(
                card["stages"][0]["instruction"].endswith("Stop if " + card["brief"]["blocked_if"])
            )
            self.assertEqual(public["completion_nodes"], [public["stages"][-1]["id"]])

    def test_visible_prompts_and_separate_keys(self):
        self.assertEqual(self.ids, self.inputs.keys())
        self.assertEqual(self.ids, self.expected.keys())
        for wid in self.ids:
            row = f"fieldwork/{wid}.json"
            self.assertEqual(read(DIST / row), {"workflow": wid, "examples": self.inputs[wid]})
            key = read(DIST / f"answers/{wid}.json")
            for ext in ("json", "html", "md"):
                doc = (DIST / f"workflows/{wid}.{ext}").read_text()
                for field in ("gap", "check"):
                    self.assertNotIn(key[field], doc)
                if ext != "json":
                    self.assertIn(row, doc)
            self.assertEqual(set(self.inputs[wid]), {"case", "control", "hold"})
            self.assertEqual(
                {k: v["status"] for k, v in self.expected[wid].items()},
                dict(case="review", control="match", hold="hold"),
            )

    def test_only_allowlisted_rehearsal_files_ship(self):
        files = {f"Yople/fieldwork/{k}.json" for k in self.ids}
        files.update(("Yople/fieldwork/inputs.json", "Yople/fieldwork/README.md"))
        with ZipFile(DIST / "yople.zip") as z:
            self.assertEqual({n for n in z.namelist() if n.startswith("Yople/fieldwork/")}, files)
            for file in files | {"Yople/answers/fieldwork.json", "Yople/check_fieldwork.py"}:
                self.assertEqual(z.read(file), (DIST / file.removeprefix("Yople/")).read_bytes())
            self.assertNotIn("Yople/fieldwork.json", z.namelist())
            # The statistical term occurs in two public workflow IDs.
            # Permit only those cards and their standard generated formats.
            public = {
                f"Yople/{folder}/{key}.{extension}"
                for key in ("aggregate-benchmarking-constraint-and-movement",
                            "aggregate-nonresponse-bias-benchmark")
                for folder, extensions in (
                    ("answers", ("json",)),
                    ("exports/howto-v1", ("jsonld", "report.json")),
                    ("exports/v1/workflows", ("json", "md", "yaml")),
                    ("workflows", ("html", "json", "md")),
                ) for extension in extensions
            }
            self.assertEqual(public, {n for n in z.namelist()
                                      if "quarantine" in n.lower() or "benchmark" in n.lower()})

    def run_fixture(self, inputs, expected=None, success=True):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            for name in ("check_fieldwork.py", "check_practice.py", "index.json"):
                (path / name).write_bytes((DIST / name).read_bytes())
            (path / "fieldwork").mkdir()
            file = path / "fieldwork/inputs.json"
            file.write_text(json.dumps(inputs))
            command = [sys.executable, "-B", str(path / "check_fieldwork.py")]
            if expected is None:
                command.append("--show")
            else:
                (path / "answers").mkdir()
                (path / "answers/fieldwork.json").write_text(json.dumps(expected))
            before = file.read_bytes()
            result = subprocess.run(command, cwd=path.parent, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode == 0, success, result.stderr)
            self.assertEqual(before, file.read_bytes())
            if success and expected is None:
                return json.loads(result.stdout)
            if success:
                self.assertIn("Matched 30 fictional outcomes", result.stdout)
            else:
                self.assertNotIn("Traceback", result.stderr)

    def test_replay_without_keys_and_with_keys(self):
        self.assertEqual(self.run_fixture(self.inputs), self.expected)
        self.run_fixture(self.inputs, self.expected)

    def test_missing_hold_unexpected_workflow_and_corrupt_key(self):
        examples = copy.deepcopy(self.inputs)
        del examples[PHOTO]["hold"]
        self.run_fixture(examples, success=False)
        self.run_fixture(dict(self.inputs, extra={}), success=False)
        bad = copy.deepcopy(self.expected)
        bad[JIRA]["case"]["writes"] = False
        self.run_fixture(self.inputs, bad, success=False)

    def test_crop_rights_original_and_layers(self):
        for edit in (
            {"output": "still.mock"},
            {"after": {}},
            {"layers": [{"can_disable": False}]},
            {"export": {"format": "JPEG", "size": [640, 480]}},
            {"edit_rights": False},
        ):
            with self.subTest(edit=edit):
                examples = copy.deepcopy(self.inputs)
                examples[PHOTO]["control"].update(edit)
                self.run_fixture(examples, success=False)

    def test_tied_concepts_and_request_for_plans(self):
        examples = copy.deepcopy(self.inputs)
        boards = examples[CASTLE]["control"]["concepts"]
        boards["Moon"] = copy.deepcopy(boards["Reed"])
        self.run_fixture(examples, success=False)
        self.assertEqual(self.expected[CASTLE]["hold"]["reason"], "scope")

    def test_ticket_retry_conflict_and_order(self):
        examples = copy.deepcopy(self.inputs)
        rows = examples[JIRA]["case"]["observations"]
        rows.reverse()
        self.assertEqual(self.run_fixture(examples), self.expected)
        rows.append(["ART-1", 3, "another-topic"])
        ledger = self.run_fixture(examples)[JIRA]["case"]
        self.assertEqual(ledger["writes"], 0)
        self.assertEqual(ledger["rows"][0], ["ART-1", 3, "conflict", None, 1])
        self.assertTrue(all(r[3] is None for r in ledger["rows"]))
