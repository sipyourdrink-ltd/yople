"""Exercise both the published files and new inputs outside the supplied examples."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from static.check_teamwork import CHECKS, evaluate

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def read(file):
    return json.loads(file.read_bytes())


class TeamworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read(DIST / "teamwork/inputs.json")
        cls.expected = read(DIST / "answers/teamwork.json")

    def test_manifest_and_handoff(self):
        cards = read(ROOT / "data/teamwork.json")
        sources = read(ROOT / "teamwork/references.json")
        old = {r["id"] for r in read(ROOT / "data/index.json")["workflows"]}
        for group in ["pilot", "practice", "fieldwork"]:
            old.update(r["id"] for r in read(ROOT / f"data/{group}.json"))
        self.assertEqual(len(old), 192)
        self.assertEqual(len(cards), 37)
        self.assertEqual(len({r["delta"] for r in cards}), 37)
        self.assertEqual({r["id"] for r in cards}, CHECKS.keys())
        self.assertEqual(sources.keys(), CHECKS.keys())
        self.assertFalse(old.intersection(CHECKS))
        for card in cards:
            key = card["id"]
            public = read(DIST / f"workflows/{key}.json")
            info = sources[key]
            self.assertIn(public["nearest_id"], old)
            old.add(key)
            self.assertEqual(public["mode"], "reference-only")
            self.assertEqual(public["version"], info["version"])
            self.assertEqual(public["completion_nodes"], ["handoff"])
            first, last = public["stages"]
            self.assertEqual(last["depends_on"], [first["id"]])
            self.assertTrue(first["instruction"].endswith("Stop if " + public["brief"]["blocked_if"]))
            self.assertTrue(last["instruction"] and last["approval_gates"])
            self.assertEqual(info["exercise_license"], "Apache-2.0")
            urls = [entry["url"] for entry in info["sources"]]
            if key in {"review-export-field-boundary", "inventory-root-overlap"}:
                self.assertEqual((info["support"], info["author"]), ("comparison", "Yople"))
                self.assertEqual(public["references"], urls)
                self.assertEqual(len(set(urls)), 2)
                for url in urls:
                    self.assertIn(url, {"https://yople.org/workflows/" + item for item in old - {key}})
            elif key in {"fuzzy-translation-review", "epub-spine-resolution"}:
                self.assertEqual((info["support"], info["author"]), ("documentation", "Yople"))
                self.assertEqual(public["references"], urls)
                self.assertEqual(len(set(urls)), 2)
                self.assertRegex(urls[1], r"^https://github\.com/[^/]+/[^/]+/blob/[a-f0-9]{40}/")
            else:
                self.assertIn(info["support"], ("activity", "theme"))
                self.assertTrue(info["task"] and info["soc"] and info["dwa"])
                self.assertIn("tasks_to_dwas", urls[1])
                self.assertEqual(public["references"], urls[:1] + urls[2:])
            for src in info["sources"]:
                self.assertRegex(src["sha256"], "^[a-f0-9]{64}$")
                self.assertTrue(src["url"].startswith("https://") and src["observed"])

    def test_fixtures_keys_and_offline_package(self):
        self.assertEqual(self.cases.keys(), CHECKS.keys())
        self.assertEqual(self.expected.keys(), CHECKS.keys())
        with ZipFile(DIST / "yople.zip") as package:
            names = {f"Yople/teamwork/{key}.json" for key in CHECKS}
            names.update({"Yople/teamwork/README.md", "Yople/teamwork/inputs.json"})
            self.assertEqual(names, {n for n in package.namelist() if n.startswith("Yople/teamwork/")})
            for name in names | {"Yople/check_teamwork.py", "Yople/answers/teamwork.json"}:
                self.assertEqual(package.read(name), (DIST / name[6:]).read_bytes())
            for key in CHECKS:
                path = f"teamwork/{key}.json"
                self.assertEqual(read(DIST / path), {"workflow": key, "examples": self.cases[key]})
                explanation = read(DIST / f"answers/{key}.json")
                for ext in ("json", "md", "html"):
                    page = (DIST / f"workflows/{key}.{ext}").read_text()
                    for field in ("gap", "check"):
                        self.assertNotIn(explanation[field], page)
                    if ext != "json":
                        self.assertIn(path, page)

    def test_all_outcomes_and_untrusted_variants(self):
        for key, examples in self.cases.items():
            with self.subTest(key=key):
                self.assertEqual(set(examples), {"case", "control", "hold"})
                for name, status in {"case": "review", "control": "match", "hold": "hold"}.items():
                    actual = evaluate(key, examples[name])
                    self.assertEqual(actual["status"], status)
                    self.assertEqual(json.dumps(actual, sort_keys=True),
                                     json.dumps(self.expected[key][name], sort_keys=True))
                data = examples["case"]
                for invalid in [None, {}, dict(data, fictional=1), dict(data, extra="x")]:
                    self.assertEqual(evaluate(key, invalid), {"status": "hold"})
                for field in data:
                    incomplete = {k: v for k, v in data.items() if k != field}
                    self.assertEqual(evaluate(key, incomplete), {"status": "hold"})

    def test_replay_rejects_boolean_in_place_of_an_integer(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("check_teamwork.py", "teamwork/inputs.json", "answers/teamwork.json"):
                (root / name).parent.mkdir(exist_ok=True)
                (root / name).write_bytes((DIST / name).read_bytes())
            key = root / "answers/teamwork.json"
            values = read(key)
            values["syndicated-source-count"]["case"]["distinct_roots"] = True
            key.write_text(json.dumps(values))
            proc = subprocess.run([sys.executable, "-B", str(root / "check_teamwork.py")],
                                  capture_output=True, text=True, timeout=10)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("Mismatch for syndicated-source-count/case", proc.stderr)

    def test_mixed_containers_and_split_delivery(self):
        weight = CHECKS["shipment-tare-check"]
        self.assertEqual(weight(130, 100, [[20, 1], [40, 1]], 0)["count_pairs"], [])
        self.assertEqual(weight(130, 100, [[20, 1], [40, 1]], 10)["count_pairs"], [[0, 1], [1, 0]])
        scans = CHECKS["parcel-number-coverage"]([["X", 2, 2], ["Y", 5, 5]], [["X", 5], ["Y", 2]])
        self.assertEqual(scans["missing"], [["X", 2], ["Y", 5]])
        self.assertEqual(scans["misrouted"], [["X", 5], ["Y", 2]])

    def test_time_boundaries_and_matching(self):
        self.assertEqual(CHECKS["projector-overlap"]([[1, 3, 5], [3, 4, 4]], 5)["peak_units"], 5)
        options = [["a", ["1", "2"]], ["b", ["1"]]]
        self.assertEqual(CHECKS["backup-owner-coverage"](options, ["3"])["uncovered_count"], 0)
        times = [["A", 2, 2], ["B", 2, 2]]
        rooms = CHECKS["room-turnover-gap"](3, 5, times, ["x", "y"])
        self.assertEqual(len(rooms["feasible_assignments"]), 2)
        sends = [[1, "A", "v2"], [2, "A", "v1"]]
        self.assertEqual(CHECKS["revision-distribution-recall"]("v2", sends, ["A", "B"]),
                         {"status": "review", "never_sent": ["B"], "stale_channels": ["A"]})

    def test_graph_scope_and_unresolved_ancestry(self):
        edges = [["a", "b"], ["b", "c"], ["c", "b"]]
        self.assertEqual(CHECKS["jira-ticket-blocker-cycle"](["a", "b", "c"], edges)["loop_members"], ["b", "c"])
        for reports in [edges, [["a", "b"]], [["a", "x"], ["a", "y"]], [["x", "y"]]]:
            self.assertEqual(evaluate("syndicated-source-count",
                                      dict(fictional=True, reports=reports, roots=["x", "y"], minimum=1)),
                             {"status": "hold"})

    def test_cli_rejects_ambiguous_data_and_nonfictional_holds(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            script = root / "check_teamwork.py"
            script.write_bytes((DIST / script.name).read_bytes())
            src, ref = "teamwork/inputs.json", "answers/teamwork.json"
            for name in (src, ref):
                (root / name).parent.mkdir()
            for name, before, after in [
                (src, '"fictional": true', '"fictional": false, "fictional": true'),
                (ref, '"status": "review"', '"status": "match", "status": "review"'),
                (src, '"hold": {', '"hold": {"bad": NaN, '),
                (ref, '"hold": {', '"hold": {"bad": Infinity, '),
                (src, '"hold": {"fictional": true', '"hold": {"fictional": false'),
                (src, '"hold": {"fictional": true', '"hold": {"fictional": 1'),
            ]:
                for key in (src, ref):
                    text = json.dumps(read(DIST / key), sort_keys=True)
                    if key == name:
                        self.assertIn(before, text)
                        text = text.replace(before, after, 1)
                    (root / key).write_text(text)
                self.assert_cli_fails(script)
            for replacement in (None, {}, {"fictional": True}):
                inputs = read(DIST / src)
                inputs["agenda-timebox"]["hold"] = replacement
                (root / src).write_text(json.dumps(inputs))
                self.assert_cli_fails(script)

            inputs = read(DIST / src)
            cases = inputs["agenda-timebox"]
            inputs["agenda-timebox"] = {"control": cases["control"], "hold": cases["hold"], "case": None}
            (root / src).write_text(json.dumps(inputs))
            self.assert_cli_fails(script)

    def assert_cli_fails(self, script):
        result = subprocess.run([sys.executable, "-B", str(script)], capture_output=True,
                                text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("Verified", result.stdout)

    def test_ambiguous_location(self):
        for key, field in [("translation-context-split", "uses"), ("figure-credit-match", "placements")]:
            sample = self.cases[key]["control"]
            repeated = dict(sample, **{field: sample[field] * 2})
            self.assertEqual(evaluate(key, repeated), {"status": "hold"})
        self.assertEqual(evaluate("nested-folder-alias", dict(fictional=True, paths=[r"one\two"])),
                         {"status": "hold"})
