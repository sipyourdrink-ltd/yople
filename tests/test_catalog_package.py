"""Check the data-only npm archive without a registry or a hosted build."""

import hashlib
import json
import os
import tarfile
import tempfile
import unittest
from pathlib import Path

from scripts.catalog_package import build_package


ROOT = Path(__file__).resolve().parents[1]
NOTICES = ("LICENSE", "NOTICE", "NOTICE-org-kit", "ATTRIBUTION.md")
RECORD = "workflows/synthetic-intake.json"


class CatalogPackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.dist = self.dir / "dist"
        self.target = self.dir / "catalog.tgz"
        for name in NOTICES:
            self.write(name, b"Attribution fixture\n")
        card = b'{"id":"synthetic-intake","title":"Synthetic intake"}\n'
        self.write(RECORD, card)
        self.records = [{"id": "synthetic-intake", "kind": "workflow", "path": RECORD,
                         "sha256": hashlib.sha256(card).hexdigest()}]
        self.publish_fixture()

    def write(self, name, data):
        path = self.dist / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def publish_fixture(self, *, snapshot=None):
        rows = json.dumps(self.records, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        if snapshot is None:
            snapshot = hashlib.sha256(rows.encode("utf-8")).hexdigest()
        self.write("library.json", json.dumps({"version": 1, "mode": "reference-only",
                                               "snapshot": snapshot, "records": self.records}).encode("utf-8"))
        self.rehash()

    def rehash(self):
        self.write("SHA256SUMS", "".join(
            f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(self.dist).as_posix()}\n"
            for path in sorted(self.dist.rglob("*"))
            if path.is_file() and path.name != "SHA256SUMS"
        ).encode("utf-8"))

    def build(self):
        build_package(self.dist, self.target, "1.0.0")

    def test_allowlist_and_deterministic_metadata(self):
        for name in ("answers/synthetic-intake.json", "workflows/unlisted.json", "foo.py", ".env"):
            self.write(name, b"Excluded\n")
        self.rehash()
        self.build()
        first = self.target.read_bytes()
        os.utime(self.dist / RECORD, (1, 1))
        (self.dist / RECORD).chmod(0o755)
        self.build()
        self.assertEqual(self.target.read_bytes(), first)

        with tarfile.open(self.target, "r:gz") as archive:
            expected = ["library.json", "README.md", "package.json", RECORD, *NOTICES]
            self.assertEqual(archive.getnames(), sorted(f"package/{name}" for name in expected))
            for member in archive.getmembers():
                self.assertTrue(member.isfile())
                self.assertEqual((member.uid, member.gid, member.mtime, member.mode), (0, 0, 0, 0o644))
            for name in ("library.json", RECORD, *NOTICES):
                self.assertEqual(archive.extractfile(f"package/{name}").read(), (self.dist / name).read_bytes())
            metadata = json.load(archive.extractfile("package/package.json"))
            self.assertEqual(metadata["name"], "@sipyourdrink-ltd/yople")
            self.assertEqual(metadata["version"], "1.0.0")
            self.assertEqual(metadata["license"], "Apache-2.0")
            self.assertEqual(metadata["publishConfig"], {"registry": "https://npm.pkg.github.com"})
            self.assertEqual(metadata["repository"]["url"], "git+https://github.com/sipyourdrink-ltd/yople.git")
            self.assertTrue({"scripts", "private", "dependencies", "devDependencies", "bin"}.isdisjoint(metadata))
            self.assertIn(b"require('@sipyourdrink-ltd/yople/library.json')",
                          archive.extractfile("package/README.md").read())

    def test_path_allowlist(self):
        for name in ("../private.json", "/etc/passwd", "answers/synthetic-intake.json",
                     "workflows/../workflows/synthetic-intake.json", "workflows//synthetic-intake.json",
                     r"workflows\synthetic-intake.json", "workflows/synthetic-intake.js"):
            with self.subTest(name=name):
                self.records[0]["path"] = name
                self.publish_fixture()
                with self.assertRaisesRegex(ValueError, "Unsafe catalog record path"):
                    self.build()
                self.assertFalse(self.target.exists())

    def test_directory_and_file_symlinks(self):
        card = self.dist / RECORD
        original = self.dist / "original.json"
        card.rename(original)
        card.symlink_to(original)
        with self.assertRaisesRegex(ValueError, "Symbolic link"):
            self.build()
        card.unlink()
        original.rename(card)

        folder = self.dist / "workflows"
        original = self.dir / "workflows"
        folder.rename(original)
        folder.symlink_to(original, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Symbolic link"):
            self.build()

    def test_catalog_and_distribution_digests(self):
        self.publish_fixture(snapshot="0" * 64)
        with self.assertRaisesRegex(ValueError, "Catalog snapshot digest mismatch"):
            self.build()
        self.publish_fixture()
        self.build()
        first = self.target.read_bytes()
        self.write(RECORD, b"{}\n")
        with self.assertRaisesRegex(ValueError, "Distribution checksum mismatch"):
            self.build()
        self.rehash()
        with self.assertRaisesRegex(ValueError, "Catalog record checksum mismatch"):
            self.build()
        self.assertEqual(self.target.read_bytes(), first)

    def test_repeated_catalog_path_and_tampered_notice(self):
        self.records *= 2
        self.publish_fixture()
        with self.assertRaisesRegex(ValueError, "Duplicate catalog record path"):
            self.build()
        self.records.pop()
        self.publish_fixture()
        self.write("NOTICE", b"Changed notice\n")
        with self.assertRaisesRegex(ValueError, "Distribution checksum mismatch: NOTICE"):
            self.build()

    def test_invalid_release_version(self):
        with self.assertRaisesRegex(ValueError, "Expected a stable release version"):
            build_package(self.dist, self.target, "v1.0.0")

    @unittest.skipUnless((ROOT / "dist/library.json").is_file(), "Build the offline catalog first")
    def test_snapshot_file_set(self):
        dist = ROOT / "dist"
        build_package(dist, self.target, "1.0.0")
        library = (dist / "library.json").read_bytes()
        expected = {f"package/{row['path']}" for row in json.loads(library)["records"]}
        expected.update(f"package/{name}" for name in ("library.json", "README.md", "package.json", *NOTICES))
        with tarfile.open(self.target, "r:gz") as archive:
            self.assertEqual(set(archive.getnames()), expected)
            self.assertEqual(archive.extractfile("package/library.json").read(), library)
