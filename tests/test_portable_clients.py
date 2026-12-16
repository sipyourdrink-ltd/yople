"""Open actual downloads with the Python example and render Markdown separately."""
import hashlib
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from examples.portable.read import read_record
from portable_record import MARKER, serialize

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "dist"
EXPORTS = CATALOG / "exports/v1"
SAMPLES = {
    "workflows/access-request-coverage": "en",
    "workflows/kit-return-readiness": "en",
    "workflows/kit-handoff-review": "en",
    "roles/accounting-analyst": "en",
    "sops/SOP-ENG-01": "en",
    "companies/orchard-union": "en",
    "graphs/orchard-union": "en",
    "enterprises/harvest-network": "en",
}
KIT_RETURN = EXPORTS / "workflows/kit-return-readiness"


class PortableClients(unittest.TestCase):
    def test_downloads_match_original_catalog_and_python_json(self):
        library = json.loads((CATALOG / "library.json").read_bytes())
        for stem, locale in SAMPLES.items():
            row = next(r for r in library["records"] if r["path"] == stem + ".json")
            source = (CATALOG / row["path"]).read_bytes()
            expected = json.loads((EXPORTS / (stem + ".json")).read_bytes())
            self.assertEqual((expected["kind"], expected["id"]), (row["kind"], row["id"]))
            self.assertEqual(expected["snapshot"], library["snapshot"])
            self.assertEqual(expected["locale"], locale)
            self.assertEqual(expected["sha256"], hashlib.sha256(source).hexdigest())
            self.assertEqual(expected["provenance"]["record_path"], row["path"])
            self.assertEqual(expected["data"], json.loads(source))
            for format in ("json", "yaml", "md"):
                with self.subTest(sample=stem, format=format):
                    raw = (EXPORTS / f"{stem}.{format}").read_bytes()
                    self.assertEqual(read_record(raw, format, CATALOG), expected)

    @unittest.skipUnless(find_spec("markdown"), "Python-Markdown requires the docs dependencies")
    def test_markdown_renders_a_readable_view_and_one_code_block(self):
        import markdown
        for stem in SAMPLES:
            with self.subTest(sample=stem):
                raw = (EXPORTS / (stem + ".md")).read_bytes()
                record = read_record(raw, "md", CATALOG)
                title = record["data"].get("title") or record["data"]["scenarios"][0]["title"]
                html = markdown.markdown(raw.decode("utf-8"), extensions=["fenced_code"])
                view, heading, block = html.partition("<h2>Portable record</h2>")
                self.assertTrue(heading)
                self.assertIn(f"<h1>{title}</h1>", view)
                self.assertIn("Human review and approval gates still apply.", view)
                self.assertIn(f'href="{record["url"]}"', view)
                self.assertIn("<h2>Provenance</h2>", view)
                self.assertIn(record["sha256"], view)
                self.assertEqual(block.count('<code class="language-yople-record-v1">'), 1)

    def test_only_one_closed_terminal_block_supplies_data(self):
        raw = KIT_RETURN.with_suffix(".md").read_bytes()
        view, marker, block = raw.partition(MARKER.encode())
        edited = b"# Different heading\n\n" + marker + block
        self.assertEqual(read_record(edited, "md", CATALOG), read_record(raw, "md", CATALOG))
        for bad in (view, raw[:-3], raw + raw, raw + b"trailing text"):
            with self.assertRaises(ValueError):
                read_record(bad, "md", CATALOG)

    def test_reject_wrong_format_corruption_and_inert_source_text(self):
        raw = KIT_RETURN.with_suffix(".json").read_bytes()
        changed = json.loads(raw)
        changed["data"]["script"] = "print('do not run')"
        changed["data"]["url"] = "https://example.invalid/reference"
        with patch("urllib.request.urlopen") as fetch, patch("builtins.print") as output:
            for format in ("json", "yaml", "md"):
                with self.assertRaises(ValueError):
                    read_record(serialize(changed, format).encode(), format, CATALOG)
            fetch.assert_not_called()
            output.assert_not_called()
        for body, format in ((raw, "yaml"), (raw, "md"), (raw, "toml"), (raw[:-3], "json"),
                             (b'{"id":"kit-return-readiness",' + raw[1:], "json"),
                             (KIT_RETURN.with_suffix(".yaml").read_bytes()[:80], "yaml")):
            with self.assertRaises(ValueError):
                read_record(body, format, CATALOG)

    def test_stdlib_cli_and_dependency_boundary(self):
        for format in ("json", "md", "yaml"):
            result = subprocess.run([sys.executable, "-B", "-E", "-S", "-m", "examples.portable.read",
                                     "dist", format], cwd=ROOT, capture_output=True,
                                    input=KIT_RETURN.with_suffix("." + format).read_bytes())
            if format == "yaml":
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertNotIn(b"Traceback", result.stderr)
            else:
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["locale"], "en")
