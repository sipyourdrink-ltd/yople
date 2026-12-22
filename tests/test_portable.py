"""Check real public records, byte identity and portable representation boundaries."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from zipfile import ZipFile

import yaml

from portable_record import read_export_index, envelope, parse_json, parse_markdown, serialize, validate

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


class PortableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library = parse_json((DIST / "library.json").read_bytes())
        cls.context = parse_json((DIST / "exports/v1/context.json").read_bytes())

    def test_all_records_round_trip_and_archive(self):
        exports = read_export_index(DIST, self.library["snapshot"])
        self.assertEqual(exports, json.loads((DIST / "exports/v1/index.json").read_bytes()))
        self.assertEqual(exports["snapshot"], self.library["snapshot"])
        self.assertEqual([(r["kind"], r["id"]) for r in exports["records"]],
                         [(r["kind"], r["id"]) for r in self.library["records"]])
        with ZipFile(DIST / "yople.zip") as archive:
            for row, entry in zip(self.library["records"], exports["records"]):
                data = parse_json((DIST / row["path"]).read_bytes())
                record = envelope(row, data, self.context)
                self.assertEqual(record["data"], data)
                for format, parser in (("json", parse_json), ("yaml", yaml.safe_load), ("md", parse_markdown)):
                    with self.subTest(id=row["id"], kind=row["kind"], format=format):
                        item = entry["formats"][format]
                        body = (DIST / item["path"]).read_bytes()
                        self.assertEqual(body, serialize(record, format).encode())
                        self.assertEqual(archive.read("Yople/" + item["path"]), body)
                        self.assertEqual(hashlib.sha256(body).hexdigest(), item["sha256"])
                        self.assertEqual(parser(body), record)

    def test_cli_reuses_catalog_and_digest(self):
        row = next(r for r in self.library["records"] if r["kind"] == "sop")
        expected = (DIST / ("exports/v1/" + row["path"][:-5] + ".yaml")).read_bytes()
        out = subprocess.check_output([sys.executable, "-B", str(DIST / "export_record.py"),
                                       "sop", row["id"], "--format", "yaml"])
        self.assertEqual(out, expected)
        bad = subprocess.run([sys.executable, "-B", str(DIST / "export_record.py"),
                              "workflow", "../../answers"], capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertFalse(bad.stdout)

    def test_json_and_markdown_reject_ambiguous_input(self):
        for raw in ('{"a":1,"a":2}', '{"n":NaN}', '{"n":9007199254740992}', '{"n":1.5}',
                    '{"s":"\\ud800"}', '[' * 40 + '0' + ']' * 40, ' ' * 1048577):
            with self.subTest(raw=raw[:40]), self.assertRaises(ValueError):
                parse_json(raw)
        row = self.library["records"][0]
        record = envelope(row, parse_json((DIST / row["path"]).read_bytes()), self.context)
        text = serialize(record, "md")
        for bad in ("# A document without metadata\n", text + "tail", text.replace("yople-record-v1", "other", 1), text + text):
            with self.assertRaises(ValueError):
                parse_markdown(bad)
        for patch in ({"schema_version": True}, {"schema_version": 2}, {"kind": []},
                      {"snapshot": "unknown"}, {"locale": "not a locale"}, {"url": "https://example.org"}):
            with self.assertRaises(ValueError):
                validate(dict(record, **patch))
        unsafe = copy.deepcopy(record)
        unsafe["data"]["answer"] = "not public"
        with self.assertRaises(ValueError):
            validate(unsafe)

    def test_fence_and_yaml_preserve_special_strings(self):
        row = self.library["records"][0]
        record = envelope(row, parse_json((DIST / row["path"]).read_bytes()), self.context)
        record["data"]["example"] = ["on", "2026-12-15", "null", "001", "a: b", "```", "\n````\n", "Работа 工作 🌱"]
        self.assertEqual(parse_markdown(serialize(record, "md")), record)
        self.assertEqual(yaml.safe_load(serialize(record, "yaml")), record)

    def test_yaml_preserves_controls_separators_whitespace_and_keys(self):
        row = self.library["records"][0]
        record = envelope(row, parse_json((DIST / row["path"]).read_bytes()), self.context)
        codes = (*range(0x7f, 0xa0), 0x2028, 0x2029, 0xfffe, 0xffff)
        values = ["A " + chr(c) + "   B" for c in codes]
        record["data"]["example"] = {key: values for key in values}
        text = serialize(record, "yaml")
        self.assertEqual(yaml.safe_load(text), record)
        from import_record import convert
        self.assertEqual(convert(text.encode(), "portable-yaml@1")["record"], record)

    def test_provenance_requires_more_than_an_https_scheme(self):
        row = self.library["records"][0]
        record = envelope(row, parse_json((DIST / row["path"]).read_bytes()), self.context)
        from import_record import convert
        for field in ("source", "notices", "references"):
            for link in ("https://", "https://example.invalid/has space", "https://example.invalid/\n"):
                changed = copy.deepcopy(record)
                changed["provenance"][field] = link if field == "source" else [link]
                with self.subTest(field=field, link=link), self.assertRaisesRegex(ValueError, "HTTPS"):
                    convert(json.dumps(changed).encode(), "portable-json@1")


if __name__ == "__main__":
    unittest.main()
