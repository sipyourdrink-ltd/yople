import hashlib
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from scripts.library import read, schedule

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


class ExtensionTests(unittest.TestCase):
    def test_pinned_workflows_and_answers_are_unchanged(self):
        old = read(ROOT / "data/index.json")
        index = read(DIST / "index.json")
        pilots = read(ROOT / "data/pilot.json")
        for kind in ("workflows", "answers"):
            current = {r["id"]: r for r in index[kind]}
            self.assertEqual(len(current), 171)
            for row in old[kind]:
                self.assertEqual(row, current.pop(row["id"]))
            self.assertEqual(set(current), {p["id"] for p in pilots})
        for p in pilots:
            card = read(DIST / "workflows" / (p["id"] + ".json"))
            answer = read(DIST / "answers" / (p["id"] + ".json"))
            self.assertNotIn("answer", card)
            self.assertEqual(answer, dict(id=p["id"], **p["answer"]))
            self.assertEqual(card["references"], p["references"])
            self.assertNotEqual(card["id"], card["nearest_id"])

    def test_machine_catalog(self):
        rows = read(DIST / "library.json")["records"]
        self.assertEqual(len(rows), 257)
        self.assertEqual(len({r["url"] for r in rows}), len(rows))
        self.assertEqual(len({r["path"] for r in rows}), len(rows))
        for row in rows:
            self.assertNotIn("answers/", row["path"])
            self.assertEqual(hashlib.sha256((DIST / row["path"]).read_bytes()).hexdigest(), row["sha256"])
            self.assertTrue((DIST / row["path"].lower().replace(".json", ".md")).is_file())
        for entry in read(DIST / "graphs.json")["graphs"]:
            g = read(DIST / entry["path"])
            self.assertEqual(g["schedule"], schedule(g["nodes"]))
            holds = set(g["schedule"]["requires_review_or_waits"])
            for n in g["nodes"]:
                if n["mode"] == "human-review" or holds.intersection(n["depends_on"]):
                    self.assertIn(n["id"], holds)

    def test_packaging(self):
        with ZipFile(DIST / "yople.zip") as z:
            self.assertNotIn("Yople/pilot.json", z.namelist())
            for path in ("compose.py", "next_tasks.py", "check_examples.py", "library.json",
                         "graphs/harvest-network.json", "answers/controls.json", "yople-skill.zip"):
                self.assertEqual(z.read("Yople/" + path), (DIST / path).read_bytes())
        with ZipFile(DIST / "yople-skill.zip") as z:
            self.assertEqual(z.namelist(), ["yople/SKILL.md"])
            self.assertEqual(z.read("yople/SKILL.md"), (DIST / "SKILL.md").read_bytes())
