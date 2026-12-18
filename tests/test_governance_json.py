"""Run the downloadable governance checker against ambiguous fictional JSON."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]


class GovernanceJsonTests(unittest.TestCase):
    def run_checker(self, layout, changed_file=None, old=b"", new=b""):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            script = base / "check_governance.py"
            answer = base / "answers/governance.json"
            if layout == "source":
                script = base / "static/check_governance.py"
                answer = base / "governance/expected.json"
            script.parent.mkdir(parents=True, exist_ok=True)
            script.write_bytes((ROOT / "static/check_governance.py").read_bytes())
            for name, destination in (
                ("inputs", base / "governance/inputs.json"),
                ("expected", answer),
            ):
                content = (ROOT / "governance" / f"{name}.json").read_bytes()
                if name == changed_file:
                    self.assertIn(old, content)
                    content = content.replace(old, new, 1)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(content)
            return subprocess.run(
                [sys.executable, "-I", "-B", str(script)],
                cwd=base, capture_output=True, text=True, timeout=10,
            )

    def test_valid_files_pass_both_layouts(self):
        for layout in ("source", "portable"):
            with self.subTest(layout=layout):
                result = self.run_checker(layout)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("48 outcomes and 48", result.stdout)

    def test_repeated_decoded_keys_fail_even_when_last_value_is_correct(self):
        for layout in ("source", "portable"):
            for name, old, new in (
                ("inputs", b'"measurement": "M3/P8"',
                 b'"measurement": "M3/P9", "measurement": "M3/P8"'),
                ("inputs", b'"measurement": "M3/P8"',
                 b'"measure\\u006dent": "M3/P9", "measurement": "M3/P8"'),
                ("expected", b'"status": "hold"',
                 b'"status": "review", "status": "hold"'),
                ("expected", b'"status": "hold"',
                 b'"sta\\u0074us": "review", "status": "hold"'),
            ):
                with self.subTest(layout=layout, name=name, new=new):
                    result = self.run_checker(layout, name, old, new)
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn("Duplicate JSON key", result.stderr)
                    self.assertNotIn("48 outcomes and 48", result.stdout)


if __name__ == "__main__":
    unittest.main()
