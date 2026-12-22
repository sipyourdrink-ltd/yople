"""Exercise the public study, paired audit and candidate handoffs."""
import json
from pathlib import Path
import re
import unittest

from import_record import convert
from scripts.next_tasks import load_graph, next_tasks
from scripts.organizations import read

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


class AcademicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = load_graph(DIST, DIST / "graphs/academic-paper-lab.json")
        cls.guide = (ROOT / "docs/academic.md").read_text(encoding="utf-8")
        cls.keys = read(ROOT / "academic/keys.json")

    def test_complete_collection_is_navigable_and_keeps_keys_separate(self):
        self.assertEqual(len(self.keys), 15)
        self.assertCountEqual(self.keys, [n["workflow"] for n in self.graph["nodes"]])
        self.assertEqual(set(re.findall(r"/workflows/([\w-]+)", self.guide)), set(self.keys))
        links = read(ROOT / "src/lib/procedure-links.json")
        procedures = {p["id"]: p for p in read(ROOT / "src/lib/procedures.json")}
        examples = set()
        for n in self.graph["nodes"]:
            wid = n["workflow"]
            with self.subTest(wid=wid):
                card = read(DIST / f"workflows/{wid}.json")
                self.assertEqual(card["scenarios"][0]["sop"], n["sop"])
                self.assertEqual(card["mode"], "reference-only")
                self.assertTrue(card["source"].endswith("/docs/academic.md"))
                self.assertNotEqual(wid, card["nearest_id"])
                self.assertTrue((DIST / "workflows" / (card["nearest_id"] + ".json")).is_file())
                examples.add(card["case"])
                link = links[wid]
                guide = procedures[link["id"]]
                self.assertIn(link["step"], range(1, len(guide["steps"]) + 1))
                self.assertEqual(read(DIST / f"answers/{wid}.json"), {"id": wid, **self.keys[wid]})
                for fmt in ("json", "md"):
                    raw = (DIST / f"exports/v1/workflows/{wid}.{fmt}").read_bytes()
                    record = convert(raw, f"portable-{fmt}@1")["record"]
                    self.assertEqual(record["data"], card)
                    for answer in self.keys[wid].values():
                        self.assertNotIn(answer, json.dumps(record, ensure_ascii=False))
        self.assertEqual(len(examples), 15)

    def test_example_preserves_parallel_checks_and_review_boundaries(self):
        progress = json.loads(self.guide.split("```json\n")[1].split("```")[0])
        step = next_tasks(self.graph, progress)
        self.assertCountEqual(step["ready"], ["study-design:research-prior-art", "study-design:research-rights"])
        self.assertIn("study-design:research-protocol", step["waiting"])
        progress["completed"].extend(step["ready"])
        self.assertEqual(next_tasks(self.graph, progress)["ready"], ["study-design:research-protocol"])
        progress["completed"].append("study-design:research-protocol")
        result = next_tasks(self.graph, progress)
        self.assertEqual(result["human_review"], ["study-design:research-design-review"])
        self.assertFalse(result["ready"])
        self.assertIn("evidence-audit:evidence-freeze", result["waiting"])
        with self.assertRaisesRegex(ValueError, "Cannot complete a human review"):
            next_tasks(self.graph, dict(progress, completed=progress["completed"] + result["human_review"]))

    def test_protocol_cannot_supply_observations_and_reviews_are_independent(self):
        audit = load_graph(DIST, DIST / "graphs/evidence-audit.json")
        state = next_tasks(audit, {"available": ["reviewed-study-protocol"]})
        self.assertEqual(state["needs_inputs"]["evidence-freeze"], ["observation-package"])
        paper = load_graph(DIST, DIST / "graphs/paper-review.json")
        state = {"available": paper["inputs"], "completed": ["paper-claims", "paper-draft"]}
        result = next_tasks(paper, state)
        self.assertCountEqual(result["ready"], ["paper-text-review", "paper-repo-review"])
        state["completed"].append("paper-text-review")
        self.assertIn("paper-reconcile", next_tasks(paper, state)["waiting"])
        self.assertEqual([n["mode"] for n in self.graph["nodes"]].count("human-review"), 3)
