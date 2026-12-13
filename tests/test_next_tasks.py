"""Offline task selection, including negative progress and graph cases."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.next_tasks import load_graph, next_tasks
from scripts.organizations import build, read, write

DATA = Path(__file__).resolve().parents[1] / "data"


class NextTasksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name) / "Yople"
        shutil.copytree(DATA, cls.root)
        build(cls.root)
        cls.path = cls.root / "graphs/harvest-network.json"
        cls.graph = load_graph(cls.root, cls.path)
        cls.inputs = cls.graph["inputs"]
        cls.local = ["orchard-union:trace", "orchard-union:count"]
        cls.gate = "orchard-union:manifest"

    def test_parallel_work_and_human_boundary(self):
        initial = next_tasks(self.graph, {})
        self.assertFalse(initial["ready"])
        self.assertEqual(list(initial["needs_inputs"]), self.local)
        partial = next_tasks(self.graph, {"available": initial["needs_inputs"][self.local[0]]})
        self.assertEqual(partial["ready"], self.local[:1])
        self.assertIn(self.local[1], partial["needs_inputs"])
        self.assertEqual(next_tasks(self.graph, {"available": self.inputs})["ready"], self.local)
        held = next_tasks(self.graph, {"available": self.inputs, "completed": self.local})
        self.assertEqual(held["human_review"], [self.gate])
        self.assertFalse(held["ready"])
        self.assertIn("market-desk:match", held["waiting"])
        stop = next_tasks(self.graph, {"available": self.inputs, "blocked": self.local[:1]})
        self.assertEqual(stop["ready"], self.local[1:])
        self.assertIn(self.gate, stop["waiting"])

    def test_reject_impossible_or_ambiguous_progress(self):
        for progress in (
                {"available": ["Reviewed harvest manifest"]}, {"completed": self.local},
                {"available": self.inputs, "completed": self.local + [self.gate]},
                {"available": self.inputs, "completed": ["market-desk:match"]},
                {"completed": self.local, "blocked": self.local}, {"blocked": ["unknown"]},
                {"available": self.inputs * 2}, {"completed": "trace"}, {"reviewed": [self.gate]},
                [], None):
            with self.subTest(progress=progress), self.assertRaises(ValueError):
                next_tasks(self.graph, progress)

    def test_completion_requires_earlier_local_stage(self):
        path = self.root / "graphs/language-lab.json"
        graph = load_graph(self.root, path)
        with self.assertRaises(ValueError):
            next_tasks(graph, {"available": graph["inputs"], "completed": ["messages"]})
        result = next_tasks(graph, {"available": graph["inputs"], "completed": ["terms"]})
        self.assertEqual(result["ready"], ["messages"])

    def test_cli_reloads_package_and_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Yople"
            shutil.copytree(self.root, root)
            graph = root / "graphs/harvest-network.json"
            index = read(root / "graphs.json")
            row = next(e for e in index["graphs"] if e["id"] == "harvest-network")
            data = read(graph)
            data["schedule"] = {"local_draft_waves": [[self.gate]]}
            row["sha256"] = write(graph, data)
            write(root / "graphs.json", index)
            command = [sys.executable, "-B", str(root / "next_tasks.py"), str(graph)]
            output = json.loads(subprocess.check_output(command, cwd=tmp))
            self.assertEqual(output, next_tasks(self.graph, {}))
            progress = Path(tmp) / "progress.json"
            write(progress, {"available": self.inputs})
            self.assertEqual(json.loads(subprocess.check_output(command + [str(progress)], cwd=tmp))["ready"], self.local)
            progress.write_text('{"completed":["bad"],"completed":[]}')
            self.assertNotEqual(subprocess.run(command + [str(progress)], capture_output=True).returncode, 0)
            foreign = Path(tmp) / graph.name
            data["nodes"][2]["mode"] = "local-draft"
            write(foreign, data)
            with self.assertRaisesRegex(ValueError, "Changed graph"):
                load_graph(root, foreign)
            row["sha256"] = write(graph, data)
            write(root / "graphs.json", index)
            with self.assertRaisesRegex(ValueError, "disagree"):
                load_graph(root, graph)

    def test_detect_changed_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Yople"
            shutil.copytree(self.root, root)
            role = root / "roles/bi-automations.json"
            role.write_bytes(role.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "Changed role"):
                load_graph(root, self.path)
