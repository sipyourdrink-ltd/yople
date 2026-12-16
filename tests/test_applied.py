"""Exercise both AI collections against the actual offline distribution."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
from zipfile import ZipFile

from import_record import convert
from static.check_governance import verdict

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def read(path):
    return json.loads(path.read_bytes())


class AppliedTests(unittest.TestCase):
    def test_distinct_workflows_and_separate_keys(self):
        ids = set()
        titles = set()
        cases = set()
        plans = set()
        for name, size in (("governance", 24), ("applied", 400)):
            cards = read(ROOT / "data" / f"{name}.json")
            keys = read(ROOT / name / "keys.json")
            self.assertEqual(len(cards), size)
            self.assertEqual(set(keys), {r["id"] for r in cards})
            if name == "applied":
                self.assertEqual(Counter(r["search_topics"][0] for r in cards), {
                    "Agent coordination": 16, "Human oversight": 64, "Model evaluation": 64,
                    "Training data": 64, "Retrieval and grounding": 64,
                    "Inference operations": 64, "Multimodal review": 64,
                })
            for row in cards:
                wid = row["id"]
                with self.subTest(workflow=wid):
                    card = read(DIST / "workflows" / f"{wid}.json")
                    self.assertEqual(card["mode"], "reference-only")
                    self.assertEqual(card["scenarios"][0]["id"], f"{name}-{wid}")
                    self.assertEqual(card["completion_nodes"], ["review"])
                    self.assertNotEqual(card["stages"][0]["role"], card["stages"][-1]["role"])
                    self.assertTrue(card["source"].endswith(f"/docs/{name}.md"))
                    self.assertNotIn("answer", row)
                    self.assertNotIn(wid, ids)
                    ids.add(wid)
                    titles.add(row["title"].casefold())
                    cases.add(" ".join(row["case"].casefold().split()))
                    plans.add(card["plan_hash"])
                    for fmt in ("json", "md"):
                        raw = (DIST / "exports/v1/workflows" / f"{wid}.{fmt}").read_bytes()
                        record = convert(raw, f"portable-{fmt}@1")["record"]
                        self.assertEqual(record["data"], card)
                        self.assertEqual(record["sha256"], hashlib.sha256(
                            (DIST / "workflows" / f"{wid}.json").read_bytes()).hexdigest())
                        for key in ("check", "gap"):
                            self.assertNotIn(keys[wid][key], json.dumps(record, ensure_ascii=False))
        self.assertEqual([len(ids), len(titles), len(cases), len(plans)], [424] * 4)
        for name in ("governance", "applied"):
            for row in read(ROOT / "data" / f"{name}.json"):
                self.assertNotIn(row["nearest_id"], ids)
            for wid in re.findall(r"https://yople.org/workflows/([a-z0-9-]+)",
                                  (ROOT / "docs" / f"{name}.md").read_text()):
                self.assertIn(wid, ids)

    def test_governance_variants_and_offline_checker(self):
        inputs = read(DIST / "governance/inputs.json")
        expected = read(DIST / "answers/governance.json")
        self.assertEqual(set(inputs), set(expected))
        for wid, pair in inputs.items():
            a, b = pair["case"], pair["control"]
            self.assertEqual(a.keys(), b.keys())
            changed = [key for key in a if a[key] != b[key]]
            self.assertEqual(len(changed), 1)
            for variant, status in (("case", "hold"), ("control", "review")):
                self.assertEqual(verdict(wid, pair[variant]), status)
                self.assertEqual(expected[wid][variant], {"status": status})
            self.assertEqual(verdict(wid, dict(b, fictional=False)), "hold")
            self.assertEqual(verdict(wid, {k: v for k, v in b.items() if k != changed[0]}), "hold")
            self.assertIn(f"governance/{wid}.json", (DIST / "workflows" / f"{wid}.md").read_text())
        subprocess.run([sys.executable, "-B", str(DIST / "check_governance.py")], check=True)
        with ZipFile(DIST / "yople.zip") as archive:
            for filename in ("catalog_search.py", "catalog_mcp.py"):
                self.assertEqual(archive.read("Yople/" + filename), (ROOT / filename).read_bytes())
            for path in ("check_governance.py", "governance/inputs.json", "answers/governance.json"):
                self.assertEqual(archive.read("Yople/" + path), (DIST / path).read_bytes())
            for name in ("applied", "governance"):
                self.assertNotIn(f"Yople/{name}.json", archive.namelist())
                self.assertNotIn(f"Yople/{name}/keys.json", archive.namelist())
