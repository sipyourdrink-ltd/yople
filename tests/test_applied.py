"""Exercise the AI collections against the actual offline distribution."""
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
        original_ids = {r["id"] for r in read(DIST / "index.json")["workflows"]
                        if not r["scenarios"][0]["id"].startswith(("governance-", "applied-", "fieldguide-", "studio-", "workshop-", "longform-", "newsroom-", "academic-", "verification-"))}
        titles = set()
        cases = set()
        plans = set()
        for name, size in (("governance", 24), ("applied", 400), ("fieldguide", 192), ("studio", 192), ("workshop", 144), ("longform", 30)):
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
            if name == "fieldguide":
                self.assertEqual(Counter(r["search_topics"][0] for r in cards), {
                    "Spreadsheet review": 32, "Software maintenance": 32, "Localization": 32,
                    "Teaching": 32, "Research methods": 32, "Logistics planning": 32,
                })
            if name == "studio":
                self.assertEqual(Counter(r["search_topics"][0] for r in cards), {
                    "Accessible interfaces": 32, "Chart review": 32, "Mapping": 32,
                    "Archival description": 32, "Service support": 32, "Project delivery": 32,
                })
            if name == "workshop":
                self.assertEqual(Counter(r["search_topics"][0] for r in cards), {
                    "Agent panels": 24, "Resource allocation": 24, "Score editing": 24,
                    "Motion design": 24, "Knowledge graphs": 24, "Event simulation": 24,
                })
            if name == "longform":
                self.assertEqual(Counter(len(r["stages"]) for r in cards), {20:10, 30:10, 40:10})
            prior = set(ids)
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
                    if name in ("fieldguide", "studio", "workshop", "longform"):
                        self.assertNotIn(row["nearest_id"], keys)
                        self.assertIn(row["nearest_id"], original_ids | prior)
                        for stage in card["stages"]:
                            role = read(DIST / "roles" / (stage["role"] + ".json"))
                            self.assertEqual(stage["approval_gates"], role["approval_gates"])
                        if name == "longform":
                            stages = card["stages"]
                            count = Counter(p for s in stages for p in s["depends_on"])
                            self.assertEqual(sum(not s["depends_on"] for s in stages), 1)
                            self.assertGreaterEqual(len({s["role"] for s in stages}), 4)
                            self.assertGreaterEqual(sum(n > 1 for n in count.values()), 3)
                            self.assertGreaterEqual(sum(len(s["depends_on"]) > 1 for s in stages), 3)
                            self.assertEqual({s["id"] for s in stages} - set(count), {"review"})
                        else:
                            self.assertEqual(card["stages"][-1]["depends_on"], [card["stages"][0]["id"]])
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
        self.assertEqual([len(ids), len(titles), len(cases), len(plans)], [982] * 4)
        for name in ("governance", "applied"):
            for row in read(ROOT / "data" / f"{name}.json"):
                self.assertNotIn(row["nearest_id"], ids)
            for wid in re.findall(r"https://yople.org/workflows/([a-z0-9-]+)",
                                  (ROOT / "docs" / f"{name}.md").read_text()):
                self.assertIn(wid, ids)

    def test_project_instructions_and_final_review_are_independent(self):
        instructions = {}
        for project in read(ROOT / "data/longform.json"):
            wid = project["id"]
            stages = project["stages"]
            with self.subTest(workflow=wid):
                self.assertEqual(stages[-1]["id"], "review")
                self.assertNotIn(stages[-1]["role"], {s["role"] for s in stages[:-1]})
                for stage in stages:
                    deps = stage["depends_on"]
                    self.assertEqual(len(deps), len(set(deps)), stage["id"])
                    text = " ".join(stage["instruction"].casefold().split())
                    self.assertNotIn(text, instructions, (stage["id"], instructions.get(text)))
                    instructions[text] = (wid, stage["id"])
        self.assertEqual(len(instructions), 900)

    def test_default_exercise_text_and_keys(self):
        for group in ("studio", "workshop", "longform"):
            for row in read(ROOT / f"data/{group}.json"):
                wid = row["id"]
                with self.subTest(workflow=wid):
                    card = read(DIST / "workflows" / f"{wid}.json")
                    answer = read(DIST / "answers" / f"{wid}.json")
                    self.assertEqual(card["locale"], "en")
                    # Search aliases may be multilingual. Check only the exercise and key.
                    prose = [card[k] for k in ("scenarios", "brief", "case", "delta", "stages")]
                    self.assertNotRegex(json.dumps([prose, answer], ensure_ascii=False),
                                        r"[\u0400-\u052f\u3400-\u9fff]{2,}")

    def test_field_guide_against_the_full_catalog(self):
        self.check_collection("fieldguide")

    def test_studio_against_the_full_catalog(self):
        self.check_collection("studio")

    def test_workshop_against_the_full_catalog(self):
        self.check_collection("workshop")

    def test_longform_against_the_full_catalog(self):
        self.check_collection("longform")

    def check_collection(self, name):
        new = read(ROOT / f"data/{name}.json")
        current = {row["id"] for row in new}
        notes = (ROOT / f"docs/{name}.md").read_text()
        examples = set(re.findall(r"https://yople.org/workflows/([a-z0-9-]+)", notes))
        self.assertTrue(examples <= current)
        self.assertEqual(len({row["search_topics"][0] for row in new if row["id"] in examples}), 6)

        def signatures(card):
            for text in (card["scenarios"][0]["title"], card.get("case", ""),
                         (card.get("stages") or [{}])[0].get("instruction", "")):
                if isinstance(text, str) and text:
                    yield " ".join(re.findall(r"[^\W\d_]+", text.casefold()))

        seen = set()
        for entry in read(DIST / "index.json")["workflows"]:
            if entry["id"] not in current:
                seen.update(signatures(read(DIST / entry["path"])))
        for row in new:
            key = row["id"]
            with self.subTest(workflow=key):
                card = read(DIST / "workflows" / f"{key}.json")
                parts = set(signatures(card))
                self.assertEqual(len(parts), 3)
                self.assertFalse(parts & seen)
                seen.update(parts)
                heading = row["search_topics"][0]
                self.assertIn("## " + heading + "\n", notes)
                self.assertEqual(card["references"], [card["source"] + "#" + heading.lower().replace(" ", "-")])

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
            for name in ("applied", "governance", "fieldguide", "studio", "workshop", "longform"):
                self.assertNotIn(f"Yople/{name}.json", archive.namelist())
                self.assertNotIn(f"Yople/{name}/keys.json", archive.namelist())
