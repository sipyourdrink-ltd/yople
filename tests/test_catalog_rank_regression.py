"""Regression for matching literal task terms before related spellings."""

from pathlib import Path
import json
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CatalogRankingTests(unittest.TestCase):
    def test_timekeeping_and_timeout_are_distinct(self):
        script = ("import json,catalog_mcp as m; "
                  "print(json.dumps([[r['id'] for r in m.search_workflows(q)['rows']] "
                  "for q in ('time', 'timed out', 'timeout', 'time export')]))")
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT / "dist",
                                text=True, capture_output=True, timeout=60, check=True)
        ordinary, elapsed, timeout, exported = json.loads(result.stdout)
        # More than three records can tie on the single word. Require literal
        # hits, then check the named export task with the specific second term.
        self.assertEqual(len(ordinary), 3)
        for wid in ordinary:
            self.assertIn("time", wid.split("-"))
        self.assertIn("audit-time-export-decimal-conversion", exported)
        self.assertNotIn("disputed-crate-commit", ordinary)
        for rows in (elapsed, timeout):
            self.assertIn("disputed-crate-commit", rows)

    def test_full_historical_titles_still_find_the_translated_cards(self):
        queries = '{"Проверить готовность возвращённого набора": "kit-return-readiness", "Рассчитать день напоминания о проверке описи": "reminder-anchor-review", "Сравнить время выпуска записи TRACE с архивными отметками": "trace-historical-window", "核对共享套件的实际交接": "kit-handoff-review", "核对美术课的打包清单": "reusable-session-packing"}'
        script = (
            "import json,catalog_mcp as m; "
            "q=json.loads(" + repr(queries) + "); "
            "print(json.dumps({s:[row['id'] for row in m.search_workflows(s,limit=3)['rows']] for s in q}))"
        )
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT / "dist",
                                text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        resolved = json.loads(result.stdout)
        for old_title, id in json.loads(queries).items():
            self.assertIn(id, resolved[old_title], old_title)

    def test_partial_historical_titles_use_local_search_terms(self):
        queries = {
            "готовность возвращённого набора": "kit-return-readiness",
            "实际交接": "kit-handoff-review",
            "美术课的打包清单": "reusable-session-packing",
            "время выпуска записи TRACE": "trace-historical-window",
        }
        script = (
            "import json,catalog_mcp as m; "
            "q=json.loads(" + repr(json.dumps(queries, ensure_ascii=False)) + "); "
            "print(json.dumps({s:[row['id'] for row in m.search_workflows(s,limit=3)['rows']] for s in q}))"
        )
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT / "dist",
                                text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        resolved = json.loads(result.stdout)
        for old_query, expected in queries.items():
            self.assertIn(expected, resolved[old_query], old_query)

    def test_short_chinese_title_fragments_and_russian_stopwords(self):
        script = (
            "import json,catalog_mcp as m; "
            "print(json.dumps({q:[r['id'] for r in m.search_workflows(q)['rows']] "
            "for q in ['共享套件','美术课','перевод с английского']}))"
        )
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT / "dist",
                                text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        got = json.loads(result.stdout)
        self.assertIn("kit-handoff-review", got["共享套件"])
        self.assertIn("reusable-session-packing", got["美术课"])
        self.assertEqual(got["перевод с английского"], [])

    def test_russian_stopword_and_reviewed_han_boundaries(self):
        cases = {
            "TRACE с checkpoint": "trace-historical-window",
            "共享套件？": "kit-handoff-review",
            "「共享套件」": "kit-handoff-review",
            "《共享套件》": "kit-handoff-review",
            "《美术课》": "reusable-session-packing",
            "美术课！": "reusable-session-packing",
        }
        queries = [*cases, "的打", "перевод с английского", "TRACE checkpoint"]
        script = (
            "import json,catalog_mcp as m; "
            "q=json.loads(" + repr(json.dumps(queries, ensure_ascii=False)) + "); "
            "print(json.dumps({s:[row['id'] for row in m.search_workflows(s)['rows']] for s in q}))"
        )
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT / "dist",
                                text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        got = json.loads(result.stdout)
        for query, expected in cases.items():
            self.assertIn(expected, got[query], query)
        self.assertEqual(got["TRACE checkpoint"][0], "trace-historical-window")
        self.assertEqual(got["TRACE checkpoint"], got["TRACE с checkpoint"])
        self.assertEqual(got["的打"], [])
        self.assertEqual(got["перевод с английского"], [])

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
