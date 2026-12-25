"""Independent input variations for the two read-only agent exercises."""
from copy import deepcopy
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from unittest import TestCase

from static.check_teamwork import evaluate

ROOT = Path(__file__).resolve().parents[1]
EXPORT = "review-export-field-boundary"
INVENTORY = "inventory-root-overlap"


class AgentOperations(TestCase):
    def setUp(self):
        self.examples = json.loads((ROOT / "teamwork/inputs.json").read_bytes())
        self.control = self.examples[EXPORT]["control"]
        self.inventory = self.examples[INVENTORY]["case"]

    def check_export(self, text):
        return evaluate(EXPORT, dict(self.control, staged=text))

    def test_digest_binds_the_staged_text_without_serializing_the_draft(self):
        compact = self.control["staged"]
        spaced = ' { "summary": {"count": 2,"result":"ready"}, "item": "S7" }\n'
        for text in (compact, spaced):
            self.assertEqual(self.check_export(text), {
                "status": "match", "disposition": "review-ready",
                "sha256": sha256(text.encode()).hexdigest(), "issues": {},
            })
        self.assertNotEqual(self.check_export(compact)["sha256"], self.check_export(spaced)["sha256"])

    def test_rejected_fields_and_values_are_never_reported(self):
        report = self.check_export('{"item":"S9","hidden":{"mock":"note"},'
                                   '"summary":{"result":"ready","count":2,"extra":"note"}}')
        self.assertEqual(report["issues"], {"unexpected_field": 2, "different_value": 1})
        self.assertEqual((report["status"], report["disposition"]), ("review", "hold"))
        for token in ("S9", "extra", "note", "hidden", "mock"):
            self.assertNotIn(token, json.dumps(report))

    def test_duplicate_keys_constants_and_ambiguous_text(self):
        for text in ('{"item":"S7","item":"S7"}', '{"summary":{"count":2,"count":2}}',
                     '{"summary":{"count":NaN}}', 'invalid json', '[' * 1500):
            result = self.check_export(text)
            self.assertEqual(result["issues"], {"ambiguous_json": 1})
            self.assertEqual(result["status"], "hold")

    def test_fixed_schema_bounds_and_exact_types(self):
        payload = json.loads(self.control["staged"])
        for value in (True, "2", 2.0, 101, -1, None):
            payload["summary"]["count"] = value
            self.assertEqual(self.check_export(json.dumps(payload))["issues"], {"invalid_value": 1})
        for value in (0, 100):
            sample = deepcopy(self.control)
            sample["draft"]["summary"]["count"] = value
            payload["summary"]["count"] = value
            sample["staged"] = json.dumps(payload)
            self.assertEqual(evaluate(EXPORT, sample)["status"], "match")
        for text in ('{}', 'null', '{"summary":[]}', '{"item":"X1"}', ' ' * 16385):
            self.assertEqual(self.check_export(text)["status"], "hold")

    def test_unapproved_projection_and_bad_draft_stop(self):
        for changes in (dict(schema="review-v2"), dict(draft={}), dict(staged=12),
                        dict(draft={"item": "S1", "summary": {"result": "go", "count": 2}})):
            self.assertEqual(evaluate(EXPORT, dict(self.control, **changes)), {"status": "hold"})

    def test_inventory_is_invariant_to_request_order(self):
        for order in permutations(self.inventory["reports"]):
            report = evaluate(INVENTORY, dict(self.inventory, reports=list(order)))
            self.assertEqual(report, dict(status="review", retained=["A", "C"],
                                          redundant={"B": "A"}, excluded_links=1, distinct_files=4))

    def test_identity_is_independent_of_display_names(self):
        sample = deepcopy(self.inventory)
        sample["reports"][2]["entries"].extend([["F1", "alias", False], ["F9", "intro.txt", False]])
        self.assertEqual(evaluate(INVENTORY, sample)["distinct_files"], 5)
        sample["reports"][2]["entries"] = []
        self.assertEqual(evaluate(INVENTORY, sample)["distinct_files"], 3)

    def test_all_selected_ancestors_must_cover_the_child(self):
        sample = deepcopy(self.inventory)
        sample["folders"].append(["D", "B", False])
        report = dict(sample["reports"][0], root="D", entries=[["F2", "plan.txt", False]])
        sample["reports"].append(report)
        self.assertEqual(evaluate(INVENTORY, sample)["redundant"], {"B": "A", "D": "A"})
        report["entries"] = [["F1", "intro.txt", False]]
        self.assertEqual(evaluate(INVENTORY, sample), {"status": "hold"})

    def test_incomplete_and_cyclic_graphs_or_linked_roots_stop(self):
        for row in (["A", None, False], ["X", "MISSING", False], ["X", "X", False],
                    ["Z", None, True], ["Z", None, 0]):
            sample = deepcopy(self.inventory)
            sample["folders"].append(row)
            self.assertEqual(evaluate(INVENTORY, sample), {"status": "hold"})
        sample = deepcopy(self.inventory)
        sample["folders"][0][1] = "B"
        self.assertEqual(evaluate(INVENTORY, sample), {"status": "hold"})

    def test_snapshot_filter_link_and_root_mismatches_stop(self):
        for changes in (dict(snapshot="T2"), dict(filter="pdf"), dict(root="A"), dict(root="missing"),
                        dict(entries=[["F5", "extra", False]]), dict(entries=[["F2", "x", 0]])):
            sample = deepcopy(self.inventory)
            sample["reports"][0].update(changes)
            self.assertEqual(evaluate(INVENTORY, sample), {"status": "hold"})

    def test_search_topics_are_bound_to_the_declared_records(self):
        dist = ROOT / "dist"
        rows = json.loads((dist / "library.json").read_bytes())["records"]
        tagged = set()
        departments = {EXPORT: "agent-operations", INVENTORY: "agent-operations",
                       "radio-listener-disconnects": "operations", "scheduled-run-recovery": "operations",
                       "fuzzy-translation-review": "localization", "epub-spine-resolution": "publishing"}
        departments.update({c["id"]: c["department"] for c in json.loads((ROOT / "data/atlas.json").read_bytes())})
        departments.update({c["id"]: c["department"] for c in json.loads((ROOT / "data/community.json").read_bytes())})
        for group in ("applied", "governance", "fieldguide", "studio", "workshop", "longform", "newsroom", "academic"):
            departments.update({c["id"]: c["department"] for c in json.loads((ROOT / f"data/{group}.json").read_bytes())})
        for row in rows:
            if row["kind"] != "workflow":
                continue
            card = json.loads((dist / row["path"]).read_bytes())
            if "search_topics" in card:
                tagged.add(row["id"])
                self.assertEqual(row["topics"], [departments[row["id"]]])
                self.assertTrue(all(isinstance(term, str) and term.strip() for term in card["search_topics"]))
        self.assertEqual(tagged, set(departments))
