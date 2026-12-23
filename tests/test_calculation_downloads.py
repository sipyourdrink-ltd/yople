"""Check download contracts against the files readers receive."""
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from scripts import academic_kit, newsroom_kits

ROOT = Path(__file__).resolve().parents[1]


class CalculationDownloads(unittest.TestCase):
    def test_newsroom_downloads_match_their_sources_and_local_calculations(self):
        catalog = json.loads((ROOT / "src/lib/automations.json").read_bytes())["items"]
        guides = {row["id"]: row for row in json.loads((ROOT / "src/lib/procedures.json").read_bytes())}
        self.assertEqual({key for key in catalog if key.startswith("newsroom-")},
                         {"newsroom-" + short for short in newsroom_kits.CHECKS})
        for short in newsroom_kits.CHECKS:
            key = "newsroom-" + short
            source = newsroom_kits.bundle(short, guides[key], catalog[key])
            with self.subTest(key=key), ZipFile(ROOT / "public/automations" / (key + ".zip")) as kit:
                # Compare uncompressed bytes across different operating systems.
                self.assertEqual(kit.namelist(), sorted(source))
                for path, content in source.items():
                    self.assertEqual(kit.read(path), content, path)
                flow = json.loads(kit.read("n8n.json"))
                screen = next(node["parameters"]["jsCode"] for node in flow["nodes"]
                              if node["name"] == "Prepare decision").split("\nreturn $input.all()")[0]
                self.assertIn(screen, json.loads(kit.read("zapier.json"))["/workflow.ts"])
                self.assertIn(screen, kit.read("zapier.js").decode())
                self.assertIn(screen, kit.read("workato.js").decode())
                recipe = json.loads(kit.read(f"yople-{key}.recipe.json"))
                self.assertEqual(recipe["name"], "yople-" + key)
                review = recipe["code"]["block"][0]["block"][0]["input"]["result"]
                self.assertEqual(review["route"], "review")
                self.assertEqual(review["task_id"], key)
                self.assertEqual(review["human_action"], catalog[key]["gate"])

    def test_academic_download_matches_its_local_calculation(self):
        key = academic_kit.KEY
        catalog = json.loads((ROOT / "src/lib/automations.json").read_bytes())["items"]
        guides = {row["id"]: row for row in json.loads((ROOT / "src/lib/procedures.json").read_bytes())}
        source = academic_kit.bundle(guides[key], catalog[key])
        with ZipFile(ROOT / "public/automations" / (key + ".zip")) as kit:
            self.assertEqual(kit.namelist(), sorted(source))
            for path, content in source.items():
                self.assertEqual(kit.read(path), content, path)
            flow = json.loads(kit.read("n8n.json"))
            self.assertFalse(flow["active"])
            screen = next(node["parameters"]["jsCode"] for node in flow["nodes"]
                          if node["name"] == "Prepare decision").split("\nreturn $input.all()")[0]
            self.assertEqual(screen, academic_kit.KERNEL)
            self.assertIn(screen, json.loads(kit.read("zapier.json"))["/workflow.ts"])
            self.assertIn(screen, kit.read("zapier.js").decode())
            self.assertIn(screen, kit.read("workato.js").decode())
            recipe = json.loads(kit.read(f"yople-{key}.recipe.json"))
            self.assertTrue(recipe["private"])
            review = recipe["code"]["block"][0]["block"][0]["input"]["result"]
            self.assertEqual(review["route"], "review")
            self.assertEqual(review["task_id"], key)
            self.assertEqual(review["human_action"], catalog[key]["gate"])

    def test_kits(self):
        catalog = json.loads((ROOT / "src/lib/automations.json").read_bytes())
        assets = ROOT / "public/automations"
        for key in catalog["items"]:
            with self.subTest(key=key), ZipFile(assets / (key + ".zip")) as kit:
                self.assertIsNone(kit.testzip())
                self.assertEqual(kit.read("LICENSE"), (ROOT / "LICENSE").read_bytes())
                self.assertTrue(kit.read("NOTICE"))
                self.assertTrue(kit.read("job-briefs/" + key + ".md"))
                for member in kit.namelist():
                    self.assertFalse(member.startswith("/") or ".." in Path(member).parts)
                recipe_name = f"yople-{key}.recipe.json"
                for name in ("n8n.json", "zapier.json", recipe_name):
                    self.assertEqual(kit.read(name), (assets / key / name).read_bytes())
                self.assertEqual(
                    [member for member in kit.namelist() if member.endswith(".recipe.json")],
                    [recipe_name],
                )
                recipe = json.loads(kit.read(recipe_name))
                self.assertIs(recipe["private"], True)
                self.assertEqual(recipe["name"], f"yople-{key}")
                results = json.loads(kit.read("results.json"))
                self.assertEqual([r["route"] for r in results], ["review", "hold", "hold"])
                self.assertTrue(all(r["task"] == key and r["approved"] is False for r in results))
                self.assertEqual(json.loads(kit.read("sample.json")), json.loads(kit.read("examples.json"))["review"])
