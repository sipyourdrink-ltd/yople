"""Read real standalone output with an independent, offline JSON-LD client."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import rdflib
from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD

from howto_projection import IneligibleWorkflow, project
from import_record import convert
from portable_record import MAX_BYTES, MEDIA_TYPES, canonical, parse_json

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
KEY = "kit-loan-window"
SCHEMA = Namespace("https://schema.org/")


def ordered(graph, subject):
    """A consumer must recover order from RDF without trusting array order."""
    steps = {}
    for step in graph.objects(subject, SCHEMA.step):
        positions = list(graph.objects(step, SCHEMA.position))
        if len(positions) != 1 or positions[0].datatype != XSD.integer:
            raise ValueError("Expected one integer position")
        position = int(positions[0])
        if position in steps:
            raise ValueError("Duplicate position")
        steps[position] = step
    if sorted(steps) != list(range(1, len(steps) + 1)):
        raise ValueError("Expected contiguous positions")
    return [steps[i] for i in sorted(steps)]


class HowToClient(unittest.TestCase):
    def setUp(self):
        self.assertEqual(rdflib.__version__, "7.6.0")
        for target in ("socket.getaddrinfo", "socket.socket.connect", "socket.socket.connect_ex",
                       "urllib.request.urlopen", "subprocess.Popen", "os.system"):
            guard = patch(target, side_effect=AssertionError("Unexpected I/O — " + target))
            mock = guard.start()
            self.addCleanup(guard.stop)
            self.addCleanup(mock.assert_not_called)

    def test_real_briefs_read_offline_even_with_reversed_arrays(self):
        for key, locale, count in ((KEY, "en", 2), ("kit-return-readiness", "en", 2),
                                   ("kit-handoff-review", "en", 2), ("agent-failure-regression", "en", 5)):
            with self.subTest(key=key):
                body, _ = project(DIST, key)
                data = parse_json((DIST / "workflows" / (key + ".json")).read_bytes())
                doc = parse_json(body)
                self.assertEqual(doc["@context"], {"@vocab": "https://schema.org/"})
                self.assertTrue(all(type(s["position"]) is int for s in doc["step"]))
                graph = Graph().parse(data=body, format="json-ld")
                doc["step"].reverse()
                reverse = Graph().parse(data=json.dumps(doc), format="json-ld")
                self.assertEqual(set(graph), set(reverse))
                url = "https://yople.org/workflows/" + key
                subject = URIRef(url + "#howto")
                self.assertEqual(list(graph.subjects(RDF.type, SCHEMA.HowTo)), [subject])
                self.assertEqual(graph.value(subject, SCHEMA.name), Literal(data["scenarios"][0]["title"]))
                self.assertEqual(graph.value(subject, SCHEMA.inLanguage), Literal(locale))
                self.assertEqual(graph.value(subject, SCHEMA.url), URIRef(url))
                self.assertEqual(graph.value(subject, SCHEMA.isBasedOn),
                                 URIRef(f"https://yople.org/exports/v1/workflows/{key}.json"))
                description = str(graph.value(subject, SCHEMA.description))
                self.assertIn("Reference only", description)
                for value in data["brief"].values():
                    self.assertIn(value, description)
                self.assertIn("Stop if " + data["brief"]["blocked_if"], description)
                steps = ordered(reverse, subject)
                self.assertEqual(len(steps), count)
                for node, stage in zip(steps, data["stages"], strict=True):
                    self.assertEqual(node, URIRef(url + "#howto-step-" + stage["id"]))
                    self.assertIn((node, RDF.type, SCHEMA.HowToStep), graph)
                    self.assertEqual(graph.value(node, SCHEMA.name), Literal(stage["id"]))
                    text = str(graph.value(node, SCHEMA.text))
                    self.assertIn(stage["role"], text)
                    self.assertTrue(text.endswith(stage["instruction"]))
                    for gate in stage["approval_gates"]:
                        self.assertIn("Human approval required for " + gate + ".", text)

    def test_corrupt_positions_cannot_be_read_as_a_sequence(self):
        doc = parse_json(project(DIST, KEY)[0])
        for value in (1, 3, "2", True, None):
            with self.subTest(value=value):
                doc["step"][1]["position"] = value
                graph = Graph().parse(data=json.dumps(doc), format="json-ld")
                with self.assertRaises(ValueError):
                    ordered(graph, URIRef(doc["@id"]))

    def test_bytes_provenance_losses_and_no_round_trip(self):
        self.assertEqual(set(MEDIA_TYPES), {"json", "yaml", "md"})
        exports = DIST / "exports/v1"
        for key in (KEY, "agent-failure-regression"):
            with self.subTest(key=key):
                files = [exports / "index.json", *(exports / "workflows" / f"{key}.{ext}" for ext in MEDIA_TYPES)]
                before = [p.read_bytes() for p in files]
                body, sidecar = project(DIST, key)
                self.assertEqual((body, sidecar), project(DIST, key))
                self.assertEqual([p.read_bytes() for p in files], before)
                report = parse_json(sidecar)
                envelope = (exports / "workflows" / (key + ".json")).read_bytes()
                record = parse_json(envelope)
                raw = (DIST / record["provenance"]["record_path"]).read_bytes()
                self.assertEqual(report["version"], 1)
                self.assertEqual(report["projection"], "howto@1")
                self.assertFalse(report["round_trip"])
                self.assertEqual(report["publication"], "disabled")
                self.assertEqual(report["media_type"], "application/ld+json")
                self.assertEqual(report["snapshot"], record["snapshot"])
                self.assertEqual(report["provenance"], record["provenance"])
                self.assertEqual(report["source_record_url"], record["url"])
                self.assertEqual(report["envelope_url"], parse_json(body)["isBasedOn"]["@id"])
                self.assertEqual(report["source_file_sha256"], sha256(raw).hexdigest())
                self.assertEqual(report["envelope_sha256"], sha256(envelope).hexdigest())
                self.assertEqual(report["projection_sha256"], sha256(body).hexdigest())
                paths = {loss["path"] for loss in report["losses"] if loss["reason"]}
                self.assertEqual(len(paths), len(report["losses"]))
                self.assertTrue({"/data/brief/blocked_if", "/data/completion_nodes", "/data/case",
                                 "/data/plan_hash", "/data/scenarios/0/department", "/provenance"} <= paths)
                if "search_topics" in record["data"]:
                    self.assertTrue({"/data/search_topics", "/data/nearest_id", "/data/delta"} <= paths)
                for i in range(len(record["data"]["stages"])):
                    for field in ("role", "approval_gates", "depends_on", "timeout_seconds", "instruction"):
                        self.assertIn(f"/data/stages/{i}/{field}", paths)
                with self.assertRaisesRegex(ValueError, "portable Record"):
                    convert(body, "portable-json@1")


class HowToEligibility(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.workflow = self.root / "workflows" / (KEY + ".json")
        self.export = self.root / "exports/v1/workflows" / (KEY + ".json")
        self.context = self.root / "exports/v1/context.json"
        self.original = parse_json((DIST / "exports/v1/workflows" / (KEY + ".json")).read_bytes())
        self.library = parse_json((DIST / "library.json").read_bytes())
        roles = {s["role"] for s in self.original["data"]["stages"]}
        self.library["records"] = [r for r in self.library["records"] if r["id"] in roles | {KEY}]
        for directory in (self.workflow.parent, self.export.parent, self.root / "roles"):
            directory.mkdir(parents=True)
        for role in roles:
            path = f"roles/{role}.json"
            (self.root / path).write_bytes((DIST / path).read_bytes())

    def fixture(self, data=None, raw=None):
        """Re-index a tiny catalog so semantic checks run after valid digest checks."""
        record = deepcopy(self.original)
        if data is not None:
            record["data"] = data
        if raw is None:
            raw = json.dumps(record["data"], indent=2).encode()
        self.workflow.write_bytes(raw)
        for row in self.library["records"]:
            row["sha256"] = sha256((self.root / row["path"]).read_bytes()).hexdigest()
        snapshot = sha256(canonical(self.library["records"]).encode()).hexdigest()
        self.library["snapshot"] = snapshot
        (self.root / "library.json").write_text(canonical(self.library))
        context = parse_json((DIST / "exports/v1/context.json").read_bytes())
        context["snapshot"] = snapshot
        self.context.write_text(canonical(context))
        record.update(snapshot=snapshot, sha256=sha256(raw).hexdigest())
        self.export.write_bytes((canonical(record) + "\n").encode())

    def test_noncanonical_raw_bytes_and_extra_warning_are_preserved(self):
        data = deepcopy(self.original["data"])
        stage = data["stages"][0]
        stage["approval_gates"].append("review-особый-复核")
        stage["instruction"] = '{"@context":"https://example.invalid/unused"}\nKeep this as text.'
        self.fixture(data)
        with patch("socket.socket.connect", side_effect=AssertionError), patch("subprocess.Popen", side_effect=AssertionError):
            body, report = project(self.root, KEY)
            graph = Graph().parse(data=body, format="json-ld")
        step = ordered(graph, URIRef(parse_json(body)["@id"]))[0]
        text = str(graph.value(step, SCHEMA.text))
        self.assertIn("Human approval required for review-особый-复核.", text)
        self.assertIn(stage["instruction"], text)
        digest = parse_json(report)["source_file_sha256"]
        self.assertEqual(digest, sha256(self.workflow.read_bytes()).hexdigest())
        self.assertNotEqual(digest, sha256(canonical(data).encode()).hexdigest())

    def test_refuses_ambiguous_or_incomplete_briefs(self):
        stages = self.original["data"]["stages"]
        for path, value, reason in (
                ("mode", "run", "reference-only"), ("version", True, "v1"), ("kind", "graph", "brief"),
                ("scenarios", [], "scenario"), ("scenarios", self.original["data"]["scenarios"] * 2, "scenario"),
                ("scenarios/0/title", " ", "titled"), ("scenarios/0/workflow", "other", "matching"),
                ("brief/inputs", None, "nonblank"), ("brief/blocked_if", " ", "nonblank"),
                ("brief/deliverable", [], "nonblank"), ("stages", [], "at least one"),
                ("stages/0/depends_on", ["review"], "chain"), ("stages/1/depends_on", [], "chain"),
                ("stages/1/depends_on", ["match", "other"], "chain"), ("stages/1/id", "match", "unique"),
                ("stages/0/id", "bad#id", "unique"), ("stages/0/instruction", None, "instruction"),
                ("stages/1/instruction", stages[0]["instruction"], "distinct"),
                ("stages/0/timeout_seconds", False, "timeout"), ("stages/1/timeout_seconds", 0, "timeout"),
                ("stages/0/role", "unknown-role", "unknown"), ("stages/1/approval_gates", [], "warnings"),
                ("stages/0/approval_gates", ["money", "external-send"], "missing a required"),
                ("stages/0/approval_gates", ["", "money"], "warnings"), ("stages/0/when", "if", "unsupported"),
                ("branch", "other", "unsupported"), ("brief/condition", True, "unsupported"),
                ("completion_nodes", ["match"], "final"), ("completion_nodes", ["match", "review"], "final"),
                ("completion_nodes", ["review", "review"], "final")):
            with self.subTest(path=path, reason=reason):
                data = deepcopy(self.original["data"])
                obj = data
                *parts, field = path.split("/")
                for key in parts:
                    obj = obj[int(key)] if isinstance(obj, list) else obj[key]
                obj[field] = value
                self.fixture(data)
                with self.assertRaisesRegex(IneligibleWorkflow, reason):
                    project(self.root, KEY)

    def test_catalog_integrity_and_answer_boundary(self):
        for path, reason in ((self.workflow, "digest"), (self.root / "roles/chief-of-staff.json", "digest"),
                             (self.export, "envelope")):
            with self.subTest(path=path):
                self.fixture()
                raw = path.read_bytes()
                path.write_bytes(raw + b" ")
                with self.assertRaisesRegex(ValueError, reason):
                    project(self.root, KEY)
                path.write_bytes(raw)
        self.fixture()
        self.context.write_text(canonical(dict(parse_json(self.context.read_bytes()), snapshot="0" * 64)))
        with self.assertRaisesRegex(ValueError, "snapshot"):
            project(self.root, KEY)
        self.fixture(dict(self.original["data"], answer={"gap": "private"}))
        with self.assertRaisesRegex(ValueError, "not public"):
            project(self.root, KEY)
        self.library["mode"] = "run"
        self.fixture()
        with self.assertRaisesRegex(ValueError, "reference-only"):
            project(self.root, KEY)

    def test_role_requirements_come_from_the_same_checked_catalog(self):
        role = self.root / "roles/chief-of-staff.json"
        charter = parse_json(role.read_bytes())
        charter["approval_gates"].append("additional-review")
        role.write_text(canonical(charter))
        self.fixture()
        with self.assertRaisesRegex(IneligibleWorkflow, "required role approval"):
            project(self.root, KEY)
        charter["approval_gates"] = []
        role.write_text(canonical(charter))
        self.fixture()
        with self.assertRaisesRegex(ValueError, "nonempty list"):
            project(self.root, KEY)

    def test_limits_and_local_files(self):
        for raw in (b"\xff", b"x" * (MAX_BYTES + 1), b"[" * 40 + b"0" + b"]" * 40):
            with self.subTest(size=len(raw)):
                self.fixture(raw=raw)
                with self.assertRaises(ValueError):
                    project(self.root, KEY)
        self.fixture()
        self.workflow.rename(self.root / "other.json")
        self.workflow.symlink_to(self.root / "other.json")
        with self.assertRaisesRegex(ValueError, "regular local"):
            project(self.root, KEY)

    def test_large_document_or_report_is_refused_before_any_output(self):
        data = deepcopy(self.original["data"])
        data["stages"][0]["approval_gates"].extend(["gate"] * 32000)
        self.fixture(data)
        with self.assertRaisesRegex(ValueError, "document or report exceeds"):
            project(self.root, KEY)
        data = deepcopy(self.original["data"])
        data["stages"] = [dict(data["stages"][0], id=str(i), instruction=str(i),
                               depends_on=[str(i - 1)] if i else []) for i in range(2500)]
        data["completion_nodes"] = ["2499"]
        self.fixture(data)
        with self.assertRaisesRegex(ValueError, "document or report exceeds"):
            project(self.root, KEY)

    def test_cli_uses_only_the_standard_library_and_failure_has_no_stdout(self):
        command = [sys.executable, "-B", "-S", str(ROOT / "howto_projection.py"), "--catalog", str(DIST)]
        document, report = project(DIST, KEY)
        self.assertEqual(subprocess.check_output(command + [KEY]), document)
        self.assertEqual(subprocess.check_output(command + [KEY, "--report"]), report)
        for key, reason in (("term-bank-reconciliation", "chain"), ("document-review", "brief"),
                            ("unlisted", "Unknown catalog workflow"), ("../answers", "Invalid workflow ID")):
            with self.subTest(key=key):
                result = subprocess.run(command + [key], capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertIn(reason, result.stderr.decode())


if __name__ == "__main__":
    unittest.main()
