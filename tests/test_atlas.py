"""Test the full Atlas roster, exceptional inputs and the previous search corpus."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import unittest
from zipfile import ZipFile

from static.check_atlas import RULES, evaluate, unique

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


class Atlas(unittest.TestCase):
    def test_replay_and_invalid_records(self):
        subprocess.run([sys.executable, "-B", str(DIST / "check_atlas.py")], check=True)
        inputs = read(DIST / "atlas/inputs.json")
        self.assertEqual(len(inputs), 150)
        self.assertEqual(set(inputs), set(RULES))
        for key, variants in inputs.items():
            case, control = variants["case"], variants["control"]
            self.assertEqual(case.keys(), control.keys())
            self.assertEqual(sum(case[k] != control[k] for k in case), 1)
            self.assertEqual(read(DIST / f"atlas/{key}.json"), dict(workflow=key, examples=variants))
            for field in case:
                partial = case.copy()
                del partial[field]
                self.assertEqual(evaluate(key, partial), {"status": "hold"})
                for invalid in (-1, 0.5, 10**9 + 1, None, False, "0", []):
                    self.assertEqual(evaluate(key, {**case, field: invalid}), {"status": "hold"})
            self.assertEqual(evaluate(key, dict(case, extra=0)), {"status": "hold"})
            for boundary in (0, 1, 10**9):
                row = dict.fromkeys(case, boundary)
                row["fictional"] = True
                self.assertIn(evaluate(key, row)["status"], {"hold", "review", "match"})
        with self.assertRaises(ValueError):
            unique([("x", 1), ("x", 2)])

    def test_response_overcount_is_not_a_missing_category(self):
        row = dict(fictional=True, eligible=8, named_choices=4, other_choices=2)
        for skips, status in [(1, "review"), (2, "match"), (4, "hold")]:
            result = evaluate("detect-missing-response-categories", dict(row, intentional_skips=skips))
            self.assertEqual(result["status"], status)

    def test_round_half_up_at_the_reporting_resolution(self):
        for factor, tenths in [(240, 2), (250, 3), (251, 3)]:
            row = dict(fictional=True, tips=1, micrometres_per_tip=factor, reported_tenths_mm=tenths)
            self.assertEqual(evaluate("recover-rain-gauge-tip-totals", row)["status"], "match")
        for percent, tenths in [(33, 3), (35, 4), (36, 4)]:
            row = dict(fictional=True, north_mm=1, south_mm=0, north_percent=percent,
                       reported_tenths_mm=tenths)
            self.assertEqual(evaluate("check-area-weighted-basin-depth", row)["status"], "match")

    def test_crop_uses_intersection_even_for_disjoint_or_odd_widths(self):
        for width in range(1, 10):
            for span in range(1, width+1):
                x = (width-span)//2
                retained = set(range(x, x+span))
                for left in range(width):
                    for right in range(left+1, width+1):
                        row = dict(fictional=True, canvas_width=width, crop_width=span,
                                   subject_left=left, subject_right=right)
                        actual = evaluate("protect-a-subject-during-centre-crop", row)
                        self.assertEqual(actual["variance"], len(set(range(left, right))-retained))

    def test_provenance_handoffs_and_delivery(self):
        sources = read(DIST / "atlas/sources.json")
        self.assertEqual(len(sources), 15)
        self.assertEqual(Counter(k for f in sources.values() for k in f["workflows"]), Counter(list(RULES)))
        hashes = set()
        with ZipFile(DIST / "yople.zip") as zipped:
            for f in sources.values():
                self.assertEqual(len(f["workflows"]), 10)
                refs = f["references"]
                self.assertEqual(len({r["repository"].split("/")[0].lower() for r in refs}), 2)
                for r in refs:
                    self.assertIn("/blob/" + r["commit"] + "/", r["url"])
                    self.assertRegex(r["sha256"], "^[0-9a-f]{64}$")
                    self.assertNotIn(r["license"], ("NOASSERTION", "", None))
                for key in f["workflows"]:
                    card = read(DIST / f"workflows/{key}.json")
                    hashes.add(card["plan_hash"])
                    self.assertEqual(card["references"], [r["url"] for r in refs])
                    self.assertEqual(card["completion_nodes"], ["handoff"])
                    self.assertNotEqual(*[s["role"] for s in card["stages"]])
                    self.assertEqual(card["stages"][1]["depends_on"], ["measure"])
                    self.assertEqual(card["mode"], "reference-only")
                    self.assertIn(f"atlas/{key}.json", (DIST / f"workflows/{key}.html").read_text())
                    for prefix in ("workflows", "answers", "atlas"):
                        name = f"{prefix}/{key}.json"
                        self.assertEqual(zipped.read("Yople/" + name), (DIST / name).read_bytes())
        self.assertEqual(len(hashes), len(RULES))

    def test_original_rankings_on_original_corpus(self):
        # Recreate the historical vocabulary and corpus in an isolated subprocess.
        program = """
import catalog_mcp as m
import json
from collections import Counter
m.RELATED = {}
m.NOISE = set()
for row in json.load(open('index.json'))['workflows']:
    # These pilots joined the collection after the 228-record ranking baseline.
    if row['id'] in ('radio-listener-disconnects', 'scheduled-run-recovery') or row['scenarios'][0]['id'].startswith(('atlas-', 'community-', 'governance-', 'applied-', 'fieldguide-', 'studio-', 'workshop-', 'longform-', 'newsroom-', 'academic-', 'verification-', 'inspection-', 'methods-')):
        del m.ENTRIES[row['id']]
        del m.TERMS[row['id']]
if len(m.ENTRIES) != 228:
    raise SystemExit('Historical corpus changed')
m.FREQUENCY = Counter(term for row in m.TERMS.values() for term in row)
for pilot in ('pilot-1.json', 'pilot-2.json'):
    for row in json.load(open(pilot)):
        if [x['id'] for x in m.search_workflows(row['query'])['rows']] != row['mcp']:
            raise SystemExit(row['query'])
"""
        subprocess.run([sys.executable, "-B", "-c", program], cwd=DIST, check=True)
