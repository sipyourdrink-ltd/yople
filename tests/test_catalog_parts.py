"""Catalog partition boundaries and artifact integrity."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from hashlib import sha256
from scripts import catalog_parts as pages


class CatalogParts(TestCase):
    def test_multibyte_order_and_oversize(self):
        rows = [{"id":f"case-{i}", "value":"é" * 2500} for i in range(1001)]
        parts = list(pages.partition("a"*64, "workflows", rows))
        self.assertGreater(len(parts), 1)
        flat = []
        for meta, raw in parts:
            self.assertLessEqual(len(raw), pages.LIMIT)
            self.assertEqual(len(raw), meta["bytes"])
            self.assertEqual(sha256(raw).hexdigest(),meta["sha256"])
            self.assertEqual(len(flat),meta["start"])
            flat.extend(json.loads(raw)["rows"])
        self.assertEqual(flat, rows)
        with self.assertRaisesRegex(ValueError, "Single catalog row"):
            list(pages.partition("a"*64, "records", [dict(id="huge",value="א"*pages.LIMIT)]))

    def test_tampering_or_mixed_release(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "summaries").mkdir()
            section = {"records":[{"id":"example"}],"snapshot":"a"*64}
            library = root / "library.json"
            library.write_bytes(pages.encode(section))
            (root / "summaries/catalog.search.json").write_bytes(pages.encode(dict(
                section, workflows=[{"id":"exam"}])))
            pages.publish(root)
            pages.verify(root)
            parts = root / "summaries/parts"
            path = next(parts.iterdir())
            payload = path.read_bytes()
            path.write_bytes(payload + b" ")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                pages.verify(root)
            path.write_bytes(payload)
            (parts / "unreferenced").write_bytes(payload)
            with self.assertRaisesRegex(ValueError, "Unexpected catalog part"):
                pages.verify(root)
            library.write_bytes(pages.encode(dict(section, snapshot="b"*64)))
            with self.assertRaisesRegex(ValueError, "Search and library differ"):
                pages.verify(root)

    def test_reader_rejects_damaged_export_parts(self):
        from portable_record import read_export_index
        rows = [{"id": "example", "kind": "workflow"}]
        snapshot = sha256(pages.encode(rows)).hexdigest()
        with TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "exports/v1"
            parts = target / "parts"
            parts.mkdir(parents=True)
            library = root / "library.json"
            library.write_bytes(pages.encode(dict(snapshot=snapshot, records=rows)))
            (meta, raw), = pages.partition(snapshot, "exports", rows)
            file = parts / (meta["sha256"]+".json")
            file.write_bytes(raw)
            manifest = dict(schema_version=1,snapshot=snapshot,count=1,parts=[meta])
            master = target / "parts.json"
            master.write_bytes(pages.encode(manifest))
            self.assertEqual(read_export_index(root,snapshot)["records"], rows)
            for invalid in (dict(manifest, schema_version=True), dict(manifest, parts=[None]), []):
                master.write_bytes(pages.encode(invalid))
                with self.assertRaises(ValueError):
                    read_export_index(root, snapshot)
            master.write_bytes(pages.encode(manifest))
            library.write_bytes(pages.encode(dict(snapshot=snapshot, records=[])))
            with self.assertRaisesRegex(ValueError, "mismatched export library"):
                read_export_index(root, snapshot)
            library.write_bytes(pages.encode(dict(snapshot=snapshot, records=rows)))
            with self.assertRaises(ValueError):
                read_export_index(root,"a"*64)
            file.write_bytes(raw+b" ")
            with self.assertRaises(ValueError):
                read_export_index(root,snapshot)
            file.write_bytes(raw)
            for new in [dict(meta, start=2), dict(meta, sha256="../other"), dict(meta,count=3)]:
                master.write_bytes(pages.encode(dict(manifest,parts=[new])))
                with self.assertRaises(ValueError):
                    read_export_index(root,snapshot)

    def test_forged_shorter_export_manifest(self):
        from portable_record import read_export_index
        rows = [{"id": name, "kind": "workflow"} for name in ("first", "second")]
        snapshot = sha256(pages.encode(rows)).hexdigest()
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "library.json").write_bytes(pages.encode(dict(snapshot=snapshot, records=rows)))
            target = root / "exports/v1"
            (target / "parts").mkdir(parents=True)
            for name, raw in pages.export_plan(snapshot, rows[:1]):
                (target / name).write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                read_export_index(root, snapshot)
