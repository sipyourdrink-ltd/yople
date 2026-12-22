"""Collection-level admission, fixture and portable-link checks."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

from static.check_verification import CHECKS, evaluate, replay, read

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
GROUP = ROOT / "verification"


class VerificationCollection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = read(ROOT / "data/verification.json")
        cls.inputs = read(GROUP / "inputs.json")
        cls.expected = read(GROUP / "expected.json")
        cls.keys = read(GROUP / "keys.json")
        cls.references = read(GROUP / "references.json")
        cls.transfer = read(GROUP / "transfer.json")
        cls.ids = {card["id"] for card in cls.cards}

    def test_admission_and_source_rosters(self):
        self.assertEqual(len(self.cards), len(self.ids))
        for register in (self.inputs, self.expected, self.keys, self.references, self.transfer):
            self.assertEqual(register.keys(), self.ids)
        self.assertEqual(CHECKS.keys(), self.ids)
        for card in self.cards:
            wid = card["id"]
            with self.subTest(workflow=wid):
                self.assertNotIn("answer", card)
                self.assertNotIn(card["nearest_id"], self.ids)
                self.assertEqual(len(self.inputs[wid]), 3)
                self.assertEqual({k: v["status"] for k, v in self.expected[wid].items()},
                                 {"case": "review", "control": "match", "hold": "hold"})
                contexts = self.transfer[wid]
                self.assertTrue(all(contexts[key] for key in ("context_a", "context_b", "prerequisites",
                                                               "failure", "acceptance", "handoff")))
                self.assertNotEqual(contexts["context_a"], contexts["context_b"])
                self.assertEqual(self.references[wid]["use"], "citation-only")
                self.assertEqual(card["references"], [r["url"] for r in self.references[wid]["references"]])
                for ref in self.references[wid]["references"]:
                    self.assertTrue(ref["url"].startswith("https://") and ref["publisher"] and ref["supports"])
                self.assertNotEqual(card["stages"][-1]["role"], card["stages"][-2]["role"])

    def test_executable_variants_and_closed_inputs(self):
        result = replay(self.inputs)
        self.assertEqual(result, {key: self.expected[key] for key in CHECKS})
        with self.assertRaises(ValueError):
            replay(dict(self.inputs, unexpected={}))
        self.assertEqual(evaluate("export-row-multiplicity", {}), {"status": "hold"})
        case = self.inputs["export-row-multiplicity"]["control"]
        # Reordering preserves multiplicity; boolean and integer values are not interchangeable.
        self.assertEqual(evaluate("export-row-multiplicity", {**case, "right": list(reversed(case["right"]))}),
                         self.expected["export-row-multiplicity"]["control"])
        self.assertEqual(evaluate("export-row-multiplicity", {**case, "right": [["A", True]]}), {"status": "hold"})
        artifact = self.inputs["distribution-test-binding"]["control"]
        amended = dict(artifact["built"])
        amended["alpha.zip"] = ["other", "a" * 64]
        self.assertEqual(evaluate("distribution-test-binding", {**artifact, "built": amended}),
                         {"status": "review", "unsupported": ["alpha.zip"]})
        capture = self.inputs["image-acquisition-precision"]["control"]
        # A claim ending exactly at the capture end includes the complete capture interval.
        self.assertEqual(evaluate("image-acquisition-precision", {**capture, "claim": [168, 191]}),
                         {"status": "review", "supported": [168, 192]})
        linked = self.inputs["snapshot-resource-closure"]["control"]
        dependencies = dict(linked["dependencies"])
        dependencies["font.woff"] = ["index.html"]
        self.assertEqual(evaluate("snapshot-resource-closure", {**linked, "dependencies": dependencies}),
                         {"status": "match", "missing": []})

    def test_archive_and_civil_time_decision_edges(self):
        replica = self.inputs["archive-replica-fixity"]["control"]
        bad = {key: "c" * 64 for key in replica["replicas"]}
        self.assertEqual(evaluate("archive-replica-fixity", {**replica, "replicas": bad}),
                         {"status": "hold", "matching": [], "discrepant": ["R1", "R2", "R3"]})
        ordered = self.inputs["normalized-instant-order"]["control"]
        self.assertEqual(evaluate("normalized-instant-order",
                                  {**ordered, "records": {"A": [1445, 60], "B": [1385, 0]},
                                   "proposed": [["A", "B"]]}),
                         {"status": "match", "instants": {"A": 1385, "B": 1385}, "order": [["A", "B"]]})
        fold = self.inputs["civil-time-fold-disambiguation"]["control"]
        self.assertEqual(evaluate("civil-time-fold-disambiguation", {**fold, "selected": 0}),
                         {"status": "hold"})
        bucket = self.inputs["civil-date-bucket-ownership"]["control"]
        self.assertEqual(evaluate("civil-date-bucket-ownership",
                                  {**bucket, "records": {"P": [0, -1], "Q": [0, 0]},
                                   "reported": {"P": -1, "Q": 0}}),
                         {"status": "match", "days": {"P": -1, "Q": 0}, "misassigned": []})

    def test_portable_distribution_and_answer_separation(self):
        for wid in self.ids:
            path = f"verification/{wid}.json"
            with self.subTest(workflow=wid):
                self.assertEqual(read(DIST / path), {"workflow": wid, "examples": self.inputs[wid]})
                public = read(DIST / f"workflows/{wid}.json")
                self.assertNotIn("answer", public)
                self.assertTrue(public["source"].endswith("/docs/verification.md"))
                key = read(DIST / f"answers/{wid}.json")
                self.assertEqual({k: key[k] for k in ("check", "gap")}, self.keys[wid])
                for suffix in ("html", "md"):
                    text = (DIST / f"workflows/{wid}.{suffix}").read_text()
                    self.assertIn(path, text)
                    self.assertNotIn(key["check"], text)
                    self.assertNotIn(key["gap"], text)
        with ZipFile(DIST / "yople.zip") as archive:
            names = set(archive.namelist())
            required = {"verification/README.md", "verification/inputs.json", "answers/verification.json",
                        "check_verification.py"}
            required.update(f"verification/{wid}.json" for wid in self.ids)
            required.update(path.relative_to(DIST).as_posix()
                            for path in (DIST / "verification_checks").glob("*.py"))
            for path in required:
                self.assertEqual(archive.read(f"Yople/{path}"), (DIST / path).read_bytes())
            self.assertNotIn("Yople/verification/keys.json", names)
            self.assertNotIn("Yople/verification.json", names)
        shown = subprocess.run([sys.executable, "-B", str(DIST / "check_verification.py"), "--show"],
                               check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(shown.stdout), {key: self.expected[key] for key in CHECKS})
        subprocess.run([sys.executable, "-B", str(DIST / "check_verification.py")], check=True)


if __name__ == "__main__":
    unittest.main()
