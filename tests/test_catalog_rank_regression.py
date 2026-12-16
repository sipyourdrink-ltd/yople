"""Regression for matching literal task terms before related spellings."""

from pathlib import Path
import json
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CatalogRankingTests(unittest.TestCase):
    def test_two_direct_terms_beat_related_timeout_terms(self):
        script = "import json,catalog_mcp; print(json.dumps(catalog_mcp.search_workflows('time log', limit=3)))"
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT / "dist",
                                text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        matches = json.loads(result.stdout)["rows"]
        self.assertEqual(matches[0]["id"], "check-work-log-submission-cadence")
        self.assertEqual(len(matches), 3)


if __name__ == "__main__":
    unittest.main()
