"""Follow an edition through the packaged newsroom and its local practice material."""
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

from import_record import convert
from scripts.next_tasks import load_graph, next_tasks
from scripts.organizations import compose, read

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


class NewsroomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = load_graph(DIST, DIST / "graphs/multilingual-newsroom.json")
        cls.guide = (ROOT / "docs/newsroom.md").read_text(encoding="utf-8")
        cls.keys = read(ROOT / "newsroom/keys.json")

    def test_every_assignment_has_a_separate_review_and_a_procedure(self):
        links = read(ROOT / "src/lib/procedure-links.json")
        guides = {p["id"]: p for p in read(ROOT / "src/lib/procedures.json")
                  if p["id"].startswith("newsroom-")}
        self.assertEqual(len(guides), 8)
        self.assertEqual(set(guides), {links[key]["id"] for key in self.keys})
        self.assertCountEqual([node["workflow"] for node in self.graph["nodes"]], list(self.keys))
        self.assertEqual(set(re.findall(r"/workflows/([\w-]+)", self.guide)), set(self.keys))
        cases = set()
        for node in self.graph["nodes"]:
            wid = node["workflow"]
            with self.subTest(workflow=wid):
                card = read(DIST / f"workflows/{wid}.json")
                sop = read(DIST / f"sops/{node['sop']}.json")
                self.assertEqual(card["mode"], "reference-only")
                self.assertEqual(card["scenarios"][0]["sop"], node["sop"])
                self.assertEqual(card["brief"]["blocked_if"], node["stop_if"])
                inspect, prepare, review = card["stages"]
                self.assertEqual(review["depends_on"], [prepare["id"]])
                self.assertNotIn(review["role"], {inspect["role"], prepare["role"]})
                owner = review if node["mode"] == "human-review" else prepare
                self.assertEqual(node["role"], owner["role"])
                for stage in card["stages"]:
                    self.assertIn(stage["role"], sop["participants"])
                    self.assertIn("public-post", stage["approval_gates"])
                link = links[wid]
                self.assertIn(link["step"], range(1, 1 + len(guides[link["id"]]["steps"])))
                cases.add(card["case"])
                self.assertEqual(read(DIST / f"answers/{wid}.json"), {"id": wid, **self.keys[wid]})
                for fmt in ("json", "md"):
                    raw = (DIST / f"exports/v1/workflows/{wid}.{fmt}").read_bytes()
                    record = convert(raw, f"portable-{fmt}@1")["record"]
                    self.assertEqual(record["data"], card)
                    for answer in self.keys[wid].values():
                        self.assertNotIn(answer, json.dumps(record, ensure_ascii=False))
        self.assertEqual(len(cases), 14)

    def test_progress_example_cannot_approve_rights_or_skip_a_handoff(self):
        progress = json.loads(self.guide.split("```json\n")[1].split("```")[0])
        result = next_tasks(self.graph, progress)
        self.assertEqual(result["ready"], ["newsroom-intake:group"])
        self.assertEqual(result["human_review"], ["newsroom-intake:terms"])
        self.assertIn("newsroom-intake:brief", result["waiting"])
        self.assertIn("newsroom-edition:claims", result["waiting"])
        with self.assertRaisesRegex(ValueError, "Cannot complete a human review"):
            next_tasks(self.graph, dict(progress, completed=progress["completed"] + result["human_review"]))
        for edge in self.graph["handoffs"]:
            with self.assertRaisesRegex(ValueError, "internal result"):
                next_tasks(self.graph, {"available": [edge["artifact"]]})

    def test_manifest_cannot_replace_delivery_observations(self):
        catalog = read(DIST / "organizations.json")
        first, second = self.graph["handoffs"]
        plan = compose(catalog, self.graph["members"], [first, second])
        self.assertIn("Page and feed captures", plan["inputs"])
        observation = next(n for n in plan["nodes"] if n["id"] == "newsroom-verification:observe")
        self.assertEqual(set(observation["inputs"]), {"Page and feed captures", second["artifact"]})
        with self.assertRaises(ValueError):
            compose(catalog, self.graph["members"], [first, dict(second, artifact="Page and feed captures")])

    def test_offline_discovery(self):
        queries = {
            "newsroom-slot-recovery": "newsroom-slot-recovery",
            "newsroom spend reserve": "newsroom-spend-reserve",
            "check RSS feeds bilingual edition": "newsroom-feed-readback",
        }
        search = ("from catalog_mcp import search_workflows as find\n"
                  "import sys\n"
                  "for term in sys.argv[1:]: print(find(term)['rows'][0]['id'])")
        result = subprocess.run([sys.executable, "-B", "-c", search, *queries], cwd=DIST,
                                text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.splitlines(), list(queries.values()))
