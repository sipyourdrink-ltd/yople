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
        practice = read(ROOT / "data/practice.json")
        keys = read(ROOT / "fieldwork/keys.json")
        fieldwork = [dict(row, answer=keys[row["id"]]) for row in read(ROOT / "data/fieldwork.json")]
        team_keys = read(ROOT / "teamwork/keys.json")
        teamwork = [dict(row, answer=team_keys[row["id"]]) for row in read(ROOT / "data/teamwork.json")]
        atlas_keys = read(ROOT / "atlas/keys.json")
        atlas = [dict(row, answer=atlas_keys[row["id"]]) for row in read(ROOT / "data/atlas.json")]
        community_keys = read(ROOT / "community/keys.json")
        community = [dict(row, answer=community_keys[row["id"]]) for row in read(ROOT / "data/community.json")]
        additions = []
        for group in ("governance", "applied", "fieldguide", "studio", "workshop", "longform", "newsroom", "academic", "verification", "inspection", "methods"):
            group_keys = read(ROOT / group / "keys.json")
            additions.extend(dict(r, answer=group_keys[r["id"]]) for r in read(ROOT / f"data/{group}.json"))
        for kind in ("workflows", "answers"):
            current = {r["id"]: r for r in index[kind]}
            self.assertEqual(len(current), 2517)
            for row in old[kind]:
                self.assertEqual(row, current.pop(row["id"]))
            self.assertEqual(set(current), {p["id"] for p in pilots + practice + fieldwork + teamwork + atlas + community + additions})
        for p in pilots + practice + fieldwork + teamwork + atlas + community + additions:
            card = read(DIST / "workflows" / (p["id"] + ".json"))
            answer = read(DIST / "answers" / (p["id"] + ".json"))
            self.assertNotIn("answer", card)
            self.assertEqual(answer, dict(id=p["id"], **p["answer"]))
            self.assertEqual(card["references"], p["references"])
            self.assertNotEqual(card["id"], card["nearest_id"])

    def test_practice_sources_and_examples(self):
        index = read(DIST / "index.json")
        self.assertEqual(index["extensions"], read(DIST / "departments.json")["extensions"])
        self.assertEqual([url.rsplit("/", 1)[1] for url in index["extensions"]], ["pilot.md", "practice.md", "fieldwork.md", "teamwork.md", "atlas.md", "community.md", "governance.md", "applied.md", "fieldguide.md", "studio.md", "workshop.md", "longform.md", "newsroom.md", "academic.md", "verification.md", "inspection.md", "methods.md"])
        earlier = {r["id"] for r in read(ROOT / "data/index.json")["workflows"]}
        earlier.update(r["id"] for r in read(ROOT / "data/pilot.json"))
        inputs = read(DIST / "practice/inputs.json")
        self.assertEqual(len(inputs), 10)
        for wid, examples in inputs.items():
            with self.subTest(workflow=wid):
                card = read(DIST / f"workflows/{wid}.json")
                self.assertEqual(card["source"], index["extensions"][1])
                self.assertIn(card["nearest_id"], earlier)
                self.assertGreaterEqual(len(set(card["references"])), 2)
                path = f"practice/{wid}.json"
                self.assertEqual(read(DIST / path), {"workflow": wid, "examples": examples})
                for ext in ("html", "md"):
                    self.assertIn(path, (DIST / f"workflows/{wid}.{ext}").read_text())

    def test_machine_catalog(self):
        rows = read(DIST / "library.json")["records"]
        self.assertEqual(len(rows), 2644)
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
            self.assertNotIn("Yople/practice.json", z.namelist())
            self.assertNotIn("Yople/methods.json", z.namelist())
            self.assertFalse((DIST / "methods.json").exists())
            for path in ("practice/inputs.json", "answers/practice.json", "check_practice.py",
                         "practice/README.md", "compose.py", "next_tasks.py", "check_examples.py", "library.json",
                         "graphs/harvest-network.json", "answers/controls.json", "yople-skill.zip"):
                self.assertEqual(z.read("Yople/" + path), (DIST / path).read_bytes())
        with ZipFile(DIST / "yople-skill.zip") as z:
            self.assertEqual(z.namelist(), ["yople/SKILL.md"])
            self.assertEqual(z.read("yople/SKILL.md"), (DIST / "SKILL.md").read_bytes())
