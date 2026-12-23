"""Exercise the upload boundary without modifying the real distribution."""

import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.verify_dist import REQUIRED, verify


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in REQUIRED:
            (self.root / name).write_bytes(b"fixture")
        (self.root / "openapi.json").write_bytes(
            b'{"paths":{"/index.json":{"get":{}}}}'
        )
        (self.root / ".well-known").mkdir()
        (self.root / ".well-known/api-catalog").write_bytes(b"discovery")
        self.manifest = self.root / "SHA256SUMS"
        self.rehash()

    def rehash(self):
        self.manifest.write_text(
            "".join(
                f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(self.root).as_posix()}\n"
                for p in sorted(self.root.rglob("*"))
                if p.is_file() and p != self.manifest
            ),
            encoding="utf-8",
        )

    def test_discovery_file_is_included(self):
        self.assertEqual(
            verify(self.root), hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        )
        (self.root / ".well-known/api-catalog").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            verify(self.root)

    def test_hosted_mcp_byte_limits(self):
        catalogs = ("index.json", "library.json", "summaries/catalog.search.json")
        folders = ("companies", "enterprises", "graphs", "roles", "sops", "workflows")
        limits = {name: 524288 for name in catalogs}
        limits["index.json"] = 1048576
        limits["summaries/catalog.search.json"] = 1572864
        limits.update({f"{folder}/example.json": 131072 for folder in folders})
        for name, limit in limits.items():
            with self.subTest(name=name):
                path = self.root / name
                path.parent.mkdir(exist_ok=True)
                # One more byte still fits if a check incorrectly counts characters.
                payload = '"é"'.encode("utf-8").ljust(limit)
                path.write_bytes(payload)
                self.rehash()
                verify(self.root)
                path.write_bytes(payload + b"\n")
                self.rehash()
                with self.assertRaisesRegex(ValueError, f"{name}.*{limit + 1}.*{limit}"):
                    verify(self.root)
                path.write_bytes(payload)

    def test_offline_build_without_search_summary(self):
        for name in ("answers/example.json", "workflows/example.html", "summaries/other.json"):
            path = self.root / name
            path.parent.mkdir()
            path.write_bytes(b" " * 524289)
        self.rehash()
        verify(self.root)

    def test_library_is_required_before_astro(self):
        (self.root / "library.json").unlink(missing_ok=True)
        self.rehash()
        with self.assertRaisesRegex(ValueError, "Missing distribution.*library.json"):
            verify(self.root)

    def test_unlisted_or_missing_files(self):
        extra = self.root / "extra.txt"
        extra.touch()
        with self.assertRaisesRegex(ValueError, "disagree"):
            verify(self.root)
        extra.unlink()
        (self.root / "index.html").unlink()
        with self.assertRaisesRegex(ValueError, "Missing distribution"):
            verify(self.root)

    def test_hidden_file_even_if_listed(self):
        (self.root / ".env").touch()
        self.rehash()
        with self.assertRaisesRegex(ValueError, "hidden path"):
            verify(self.root)

    def test_duplicate_checksum_line(self):
        lines = self.manifest.read_bytes()
        self.manifest.write_bytes(lines + lines)
        with self.assertRaisesRegex(ValueError, "duplicate checksum"):
            verify(self.root)

    def test_mutating_endpoint(self):
        (self.root / "openapi.json").write_bytes(
            b'{"paths":{"/x":{"get":{},"post":{}}}}'
        )
        self.rehash()
        with self.assertRaisesRegex(ValueError, "read-only"):
            verify(self.root)

    def test_link_is_rejected_even_if_listed(self):
        try:
            (self.root / "other.json").symlink_to("index.json")
        except (NotImplementedError, OSError):
            self.skipTest("Symlinks unavailable on this host")
        self.rehash()
        with self.assertRaisesRegex(ValueError, "Links"):
            verify(self.root)


    def test_large_offline_catalog_requires_consistent_portable_parts(self):
        from scripts.catalog_parts import encode, export_plan
        folder = self.root / "exports/v1"
        (folder / "parts").mkdir(parents=True)
        rows = [{"kind": "workflow", "id": "fixture"}]
        snapshot = "e" * 64
        data = dict(schema_version=1, snapshot=snapshot, records=rows)
        (self.root / "library.json").write_bytes(encode(data).ljust(524289))
        index = folder / "index.json"
        index.write_bytes(encode(data))
        for name, raw in export_plan(snapshot, rows):
            (folder / name).write_bytes(raw)
        self.rehash()
        verify(self.root)
        index.write_bytes(encode(dict(data, snapshot="f" * 64)))
        self.rehash()
        with self.assertRaisesRegex(ValueError, "snapshots differ"):
            verify(self.root)
        index.write_bytes(encode(dict(data, records=[])))
        self.rehash()
        with self.assertRaisesRegex(ValueError, "record order"):
            verify(self.root)
        index.write_bytes(encode(data))
        (folder / "parts.json").write_bytes(b"{}")
        self.rehash()
        with self.assertRaisesRegex(ValueError, "Export part mismatch"):
            verify(self.root)
