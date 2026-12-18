"""Local reference composition contracts. No network, execution or shared build directory."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.organizations import build, compose, read, validate

DATA = Path(__file__).resolve().parents[1] / "data"


class OrganizationTests(unittest.TestCase):
    def setUp(self):
        self.catalog = read(DATA / "organizations.json")
        self.enterprise = self.catalog["enterprises"][0]
        self.members = self.enterprise["members"]
        self.links = self.enterprise["handoffs"]
        self.nodes = self.catalog["organizations"][0]["nodes"]

    def test_complete_graphs_keep_review_boundaries(self):
        validate(self.catalog, DATA)
        for e in self.catalog["enterprises"]:
            result = compose(self.catalog, e["members"][::-1], e["handoffs"])
            self.assertEqual(result["members"], e["members"])
            self.assertEqual(result["deliverable"], e["deliverable"])
            seen = {}
            for n in result["nodes"]:
                self.assertNotIn(n["id"], seen)
                self.assertLessEqual(set(n["depends_on"]), seen.keys())
                seen[n["id"]] = n
            for edge in result["handoffs"]:
                self.assertNotIn(edge["artifact"], result["inputs"])
                consumers = [n for n in seen.values() if n["organization"] == edge["to"]
                             and edge["artifact"] in n["inputs"]]
                self.assertTrue(consumers)
                for node in consumers:
                    self.assertTrue(any(seen[k]["organization"] == edge["from"]
                                        and seen[k]["output"] == edge["artifact"]
                                        and seen[k]["mode"] == "human-review"
                                        for k in node["depends_on"]))

    def test_invalid_references_and_final_review(self):
        for key, value in [("role", "ceo"), ("workflow", "unknown"), ("sop", "SOP-ENG-01"),
                           ("mode", "local-draft"), ("stop_if", ""), ("id", "../invalid"),
                           ("inputs", ["Untracked artifact"]), ("depends_on", ["missing"])]:
            with self.subTest(key=key):
                old = self.nodes[-1][key]
                self.nodes[-1][key] = value
                with self.assertRaises(ValueError):
                    validate(self.catalog, DATA)
                self.nodes[-1][key] = old

    def test_company_cycle(self):
        self.nodes[0]["depends_on"].append(self.nodes[-1]["id"])
        with self.assertRaisesRegex(ValueError, "cycle"):
            validate(self.catalog, DATA)

    def test_reports_conflicting_nodes_and_missing_parents_together(self):
        company = self.catalog["organizations"][0]
        company["nodes"] = [
            {**self.nodes[0], "id": "pack", "depends_on": ["label", "weigh"]},
            {**self.nodes[1], "id": "weigh", "depends_on": ["inspect"]},
            {**self.nodes[1], "id": "weigh", "depends_on": ["label"]},
            {**self.nodes[0], "id": "pack", "depends_on": ["inspect"]},
            {**self.nodes[0], "id": "pack", "depends_on": []},
        ]
        with self.assertRaises(ValueError) as caught:
            validate(self.catalog, DATA)
        self.assertEqual(str(caught.exception).splitlines(), [
            f"Invalid nodes in {company['id']}",
            "Duplicate ID pack (rows 1, 4, 5)",
            "Duplicate ID weigh (rows 2, 3)",
            "Unknown dependency 'label' (rows 1, 3)",
            "Unknown dependency 'inspect' (rows 2, 4)",
        ])

    def test_reference_checks_keep_dependency_list_rules(self):
        for invalid, message in [("a", "Invalid dependencies"), (["a", "a"], "Duplicate dependencies")]:
            with self.subTest(invalid=invalid):
                self.nodes[0]["depends_on"] = invalid
                with self.assertRaisesRegex(ValueError, message):
                    validate(self.catalog, DATA)

    def test_missing_parent_names_the_referring_row(self):
        self.nodes[1]["depends_on"] = ["inspect"]
        with self.assertRaisesRegex(ValueError, r"Unknown dependency 'inspect' \(row 2\)"):
            validate(self.catalog, DATA)

    def test_company_id_conflicts_keep_the_catalog_error(self):
        company = self.catalog["organizations"][0]
        self.catalog["organizations"].append(company)
        with self.assertRaises(ValueError) as caught:
            validate(self.catalog, DATA)
        self.assertEqual(str(caught.exception), f"Duplicate ID {company['id']}")

    def test_enterprise_cycle(self):
        artifact = self.enterprise["deliverable"]
        self.catalog["organizations"][0]["inputs"].append(artifact)
        edge = {"from": self.members[-1], "to": self.members[0],
                "artifact": artifact, "acceptance": "Review the mock input."}
        with self.assertRaisesRegex(ValueError, "cycle"):
            compose(self.catalog, self.members, self.links + [edge])

    def test_unusable_handoffs(self):
        for changes in ({"artifact": "Missing"}, {"acceptance": " "}, {"to": self.members[-1]},
                        {"from": "unknown"}, {"to": self.members[0]}, {"run": True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compose(self.catalog, self.members, [{**self.links[0], **changes}, self.links[1]])
        for members, links in ((self.members, self.links[:1]), (self.members, self.links * 2),
                               (self.members * 2, self.links), (self.members[:1], [])):
            with self.assertRaises(ValueError):
                compose(self.catalog, members, links)

    def test_portable_plan_and_indexes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Yople"
            shutil.copytree(DATA, root)
            build(root)
            for group in ("companies", "enterprises", "graphs"):
                entries = read(root / (group + ".json"))[group]
                self.assertTrue(entries)
                for entry in entries:
                    raw = (root / entry["path"]).read_bytes()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), entry["sha256"])
                    self.assertEqual(json.loads(raw)["id"], entry["id"])
            plan = Path(tmp) / "custom-enterprise.json"
            command = [sys.executable, "-B", str(root / "compose.py"), str(plan)]
            plan.write_text(json.dumps({"members": self.members[:2], "handoffs": self.links[:1]}))
            output = json.loads(subprocess.check_output(command, cwd=tmp))
            self.assertEqual(output["deliverable"], self.links[1]["artifact"])
            plan.write_text(json.dumps({"members": self.members, "handoffs": []}))
            result = subprocess.run(command, cwd=tmp, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)
