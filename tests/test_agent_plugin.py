"""Exercise the portable plugin contract without a client, network or install."""

import hashlib
import json
from pathlib import Path
import shutil
import stat
import tempfile
import unittest
import warnings
from zipfile import ZipFile, ZipInfo

from jsonschema import Draft202012Validator

from scripts import agent_plugin as plugin


ROOT = Path(__file__).resolve().parents[1]


class AgentPluginTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source"
        self.source.mkdir()
        for name in ("plugin.json", "mcp.json", plugin.SKILL, "static/SKILL.md", *plugin.ATTRIBUTION):
            target = self.source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        shutil.copytree(ROOT / "plugins", self.source / "plugins")
        self.version = json.loads((ROOT / "plugin.json").read_bytes())["version"]
        (self.source / "package.json").write_text(json.dumps({"private": True, "version": self.version}))
        self.out = self.root / "dist"
        self.out.mkdir()
        self.record = {"kind": "graph", "id": "harvest-demo", "path": "graphs/harvest-demo.json",
                       "sha256": "1" * 64, "url": "https://yople.org/graphs/harvest-demo"}
        records = [self.record]
        raw = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        self.snapshot = hashlib.sha256(raw).hexdigest()
        self.catalog = {"version": 1, "mode": "reference-only", "snapshot": self.snapshot, "records": records}
        self.write_json(self.out / "library.json", self.catalog)

    @staticmethod
    def write_json(path, value):
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def schema(self, name):
        raw = (ROOT / f"plugins/agent-plugins/schemas/1.0.0/{name}.schema.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), plugin.SCHEMAS[name])
        schema = json.loads(raw)
        Draft202012Validator.check_schema(schema)
        return Draft202012Validator(schema)

    def test_actual_manifests_conform_to_pinned_official_schemas(self):
        for name in ("plugin", "mcp"):
            with self.subTest(manifest=name):
                self.schema(name).validate(json.loads((ROOT / (name + ".json")).read_bytes()))
        self.assertEqual((ROOT / plugin.SKILL).read_bytes(), (ROOT / "static/SKILL.md").read_bytes())

    def test_deterministic_flat_archive_preserves_sources_and_catalog_identity(self):
        first = plugin.build(self.out, source=self.source)
        path = self.out / plugin.ARCHIVE
        before = path.read_bytes()
        self.assertEqual(first, plugin.build(self.out, source=self.source))
        self.assertEqual(before, path.read_bytes())
        self.assertEqual(first["version"], self.version)
        self.assertEqual(first["snapshot"], self.snapshot)
        self.assertEqual(first["sha256"], hashlib.sha256(before).hexdigest())
        with ZipFile(path) as archive:
            self.assertEqual(archive.namelist(), sorted(plugin.FILES))
            self.assertTrue(all(entry.date_time == plugin.STAMP for entry in archive.infolist()))
            self.assertTrue(all(entry.external_attr >> 16 == stat.S_IFREG | 0o644 for entry in archive.infolist()))
            self.assertEqual(archive.read(plugin.SKILL), (self.source / "static/SKILL.md").read_bytes())
            receipt = json.loads(archive.read("catalog-snapshot.json"))
            self.assertEqual(receipt["snapshot"], self.catalog["snapshot"])
            self.assertEqual(receipt["mode"], "reference-only")
            self.assertEqual(receipt["plugin_version"], self.version)
            self.assertNotIn("records", receipt)
            self.assertNotIn("library.json", archive.namelist())
            for name in plugin.ATTRIBUTION:
                self.assertEqual(archive.read(name), (self.source / name).read_bytes())
        self.assertEqual(plugin.verify_archive(path, self.version, self.snapshot, source=self.source), first)

    def test_mirror_drift_fails_without_modifying_either_source(self):
        target = self.source / plugin.SKILL
        canonical = (self.source / "static/SKILL.md").read_bytes()
        target.write_bytes(canonical + b"\nChanged copy\n")
        with self.assertRaisesRegex(ValueError, "Generated skill differs"):
            plugin.build(self.out, source=self.source)
        self.assertEqual((self.source / "static/SKILL.md").read_bytes(), canonical)
        self.assertIn(b"Changed copy", target.read_bytes())
        self.assertFalse((self.out / plugin.ARCHIVE).exists())
        plugin.sync_skill(self.source)
        self.assertEqual(target.read_bytes(), canonical)
        plugin.source_files(self.source)

    def test_version_private_app_and_description_are_required(self):
        package = self.source / "package.json"
        for value in ({"version": "0.0.1", "private": True},
                      {"version": self.version, "private": False},
                      {"version": self.version}):
            with self.subTest(package=value):
                self.write_json(package, value)
                with self.assertRaisesRegex(ValueError, "private app version"):
                    plugin.source_files(self.source)
        self.write_json(package, {"version": self.version, "private": True})
        manifest = self.source / "plugin.json"
        original = json.loads(manifest.read_bytes())
        for changes in ({"version": "1.3.0-rc.1"}, {"version": "01.3.0"},
                        {"description": " "}, {"description": 123}):
            with self.subTest(changes=changes):
                self.write_json(manifest, {**original, **changes})
                with self.assertRaises(ValueError):
                    plugin.source_files(self.source)

    def test_schema_valid_but_unwanted_transports_and_headers_are_rejected(self):
        path = self.source / "mcp.json"
        original = json.loads(path.read_bytes())
        alternatives = (
            {"yople": {"type": "streamable-http", "url": "https://example.invalid/mcp"}},
            {"yople": {"type": "streamable-http", "url": "https://yople.org/mcp", "headers": {}}},
            {"yople": {"type": "streamable-http", "url": "https://yople.org/mcp",
                       "headers": {"Authorization": "fixture-only"}}},
            {"yople": {"type": "sse", "url": "https://yople.org/mcp"}},
            {"yople": {"type": "stdio", "command": "fixture-not-executed"}},
            {**original["mcpServers"], "other": {"type": "streamable-http", "url": "https://example.invalid/mcp"}},
        )
        for servers in alternatives:
            document = {**original, "mcpServers": servers}
            with self.subTest(servers=servers):
                self.schema("mcp").validate(document)
                self.write_json(path, document)
                with self.assertRaisesRegex(ValueError, "one keyless"):
                    plugin.source_files(self.source)

    def test_invalid_schema_and_extra_configuration_are_rejected(self):
        for name, changes in (("plugin", {"skills": ["./skills"]}),
                              ("plugin", {"$schema": "https://example.invalid/plugin.json"}),
                              ("mcp", {"hooks": {"postInstall": "fixture-not-executed"}})):
            path = self.source / (name + ".json")
            original = path.read_bytes()
            document = {**json.loads(original), **changes}
            with self.subTest(manifest=name, changes=changes):
                self.assertTrue(list(self.schema(name).iter_errors(document)))
                self.write_json(path, document)
                with self.assertRaises(ValueError):
                    plugin.source_files(self.source)
            path.write_bytes(original)
        path = self.source / "plugin.json"
        document = json.loads(path.read_bytes())
        document["extensions"] = {"org.example": {"fixture": True}}
        self.schema("plugin").validate(document)
        self.write_json(path, document)
        with self.assertRaisesRegex(ValueError, "Unexpected plugin manifest"):
            plugin.source_files(self.source)

    def test_pinned_schemas_and_duplicate_json_keys_fail_closed(self):
        schema = self.source / "plugins/agent-plugins/schemas/1.0.0/plugin.schema.json"
        original = schema.read_bytes()
        schema.write_bytes(original + b"\n")
        with self.assertRaisesRegex(ValueError, "Pinned schema changed"):
            plugin.source_files(self.source)
        schema.write_bytes(original)
        path = self.source / "mcp.json"
        original = path.read_text()
        path.write_text(original.replace('"mcpServers":', '"mcpServers": {}, "mcpServers":', 1))
        with self.assertRaisesRegex(ValueError, "Duplicate JSON"):
            plugin.source_files(self.source)

    def test_catalog_identity_is_checked_before_writing(self):
        for changes in ({"snapshot": "0" * 64}, {"mode": "execute"},
                        {"version": 2}, {"records": []}, {"records": {}}):
            with self.subTest(changes=changes):
                self.write_json(self.out / "library.json", {**self.catalog, **changes})
                with self.assertRaises(ValueError):
                    plugin.build(self.out, source=self.source)
                self.assertFalse((self.out / plugin.ARCHIVE).exists())

    def test_source_and_output_symlinks_are_rejected(self):
        target = self.source / "mcp.json"
        original = target.read_bytes()
        other = self.root / "outside.json"
        other.write_bytes(original)
        target.unlink()
        target.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "Symbolic link"):
            plugin.build(self.out, source=self.source)
        target.unlink()
        target.write_bytes(original)
        output = self.out / plugin.ARCHIVE
        output.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "Symbolic link"):
            plugin.build(self.out, source=self.source)
        self.assertEqual(other.read_bytes(), original)

    def rewrite_archive(self, change):
        path = self.out / plugin.ARCHIVE
        plugin.build(self.out, source=self.source)
        with ZipFile(path) as archive:
            entries = [(info, archive.read(info)) for info in archive.infolist()]
        with warnings.catch_warnings(), ZipFile(path, "w") as archive:
            warnings.simplefilter("ignore", UserWarning)
            for info, data in change(entries):
                archive.writestr(info, data)
        return path

    def test_archive_extras_duplicates_and_path_escapes_are_rejected(self):
        for name in ("hooks.json", "../outside", "/outside", "skills\\yople\\SKILL.md", "plugin.json"):
            with self.subTest(name=name):
                path = self.rewrite_archive(lambda entries: entries + [(ZipInfo(name), b"fixture")])
                with self.assertRaisesRegex(ValueError, "file set differs"):
                    plugin.verify_archive(path, self.version, self.snapshot, source=self.source)

    def test_archive_symlink_tamper_and_wrong_identity_are_rejected(self):
        def symlink(entries):
            entries[0][0].external_attr = (stat.S_IFLNK | 0o777) << 16
            return entries

        path = self.rewrite_archive(symlink)
        with self.assertRaisesRegex(ValueError, "non-regular"):
            plugin.verify_archive(path, self.version, self.snapshot, source=self.source)

        def tamper(entries):
            info, data = entries[0]
            return [(info, b"X" + data[1:]), *entries[1:]]

        path = self.rewrite_archive(tamper)
        with self.assertRaisesRegex(ValueError, "content differs"):
            plugin.verify_archive(path, self.version, self.snapshot, source=self.source)
        plugin.build(self.out, source=self.source)
        for version, snapshot in (("0.0.1", self.snapshot), (self.version, "2" * 64)):
            with self.subTest(version=version, snapshot=snapshot), self.assertRaises(ValueError):
                plugin.verify_archive(path, version, snapshot, source=self.source)


if __name__ == "__main__":
    unittest.main()
