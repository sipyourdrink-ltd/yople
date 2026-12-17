"""Check download contracts against the files readers receive."""
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class CalculationDownloads(unittest.TestCase):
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
                for name in ("n8n.json", "zapier.json", "yople-" + key + ".recipe.json"):
                    self.assertEqual(kit.read(name), (assets / key / name).read_bytes())
                results = json.loads(kit.read("results.json"))
                self.assertEqual([r["route"] for r in results], ["review", "hold", "hold"])
                self.assertTrue(all(r["task"] == key and r["approved"] is False for r in results))
                self.assertEqual(json.loads(kit.read("sample.json")), json.loads(kit.read("examples.json"))["review"])
