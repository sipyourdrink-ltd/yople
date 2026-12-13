"""Exercise GitHub Packages release decisions with a mocked npm CLI."""

import base64
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from scripts.catalog_package import ATTRIBUTION, build_package, NAME, REGISTRY
from scripts.release_assets import REPO
from scripts.release_npm import main, publish_or_verify


VERSION = "1.0.0"
SPEC = f"{NAME}@{VERSION}"
SHA = "a"*40


def result(payload=None, code=None, stderr=""):
    if code is not None:
        payload = {"error": {"code": code, "detail": "secret diagnostic"}}
    return subprocess.CompletedProcess([], int(code is not None), json.dumps(payload), stderr)


class NpmReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.release = self.root / "release"
        self.release.mkdir()
        self.tarball = self.release / f"yople-{VERSION}.tgz"
        self.dist = self.root / "dist"
        self.dist.mkdir()
        for name in ATTRIBUTION:
            (self.dist / name).write_text("Fixture credits\n")
        card = self.dist / "workflows/intake.json"
        card.parent.mkdir()
        card.write_text('{"id":"intake"}\n')
        rows = [{"id": "intake", "kind": "workflow", "path": "workflows/intake.json",
                 "sha256": hashlib.sha256(card.read_bytes()).hexdigest()}]
        canonical = json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.snapshot = hashlib.sha256(canonical.encode()).hexdigest()
        (self.dist / "library.json").write_text(json.dumps({"version": 1, "mode": "reference-only",
                                                           "snapshot": self.snapshot, "records": rows}))
        (self.dist / "SHA256SUMS").write_text("".join(
            f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(self.dist).as_posix()}\n"
            for path in self.dist.rglob("*") if path.is_file() and path.name != "SHA256SUMS"
        ))
        build_package(self.dist, self.tarball, VERSION)
        self.bind_release()
        self.approval = self.enterContext(patch("scripts.release_npm.approved_checkout",
                                                return_value=(VERSION, SHA, True)))
        self.run_npm = self.enterContext(patch("scripts.release_npm.subprocess.run"))
        self.enterContext(patch("scripts.release_npm.time.sleep"))

    def bind_release(self):
        contents = self.tarball.read_bytes()
        checksum = hashlib.sha256(contents).hexdigest()
        self.remote = {"name": NAME, "version": VERSION,
                       "dist": {"integrity": "sha512-" + base64.b64encode(hashlib.sha512(contents).digest()).decode()}}
        (self.release / "SHA256SUMS").write_text(f"{checksum}  {self.tarball.name}\n")
        (self.release / "release.json").write_text(json.dumps({"version": VERSION, "repository": REPO, "commit": SHA,
                                                              "package": NAME, "snapshot": self.snapshot,
                                                              "files": {self.tarball.name: checksum}}))

    def actions(self):
        commands = [call.args[0] for call in self.run_npm.call_args_list]
        for command in commands:
            self.assertEqual(command[0], "npm")
            self.assertIn(f"--registry={REGISTRY}", command)
            self.assertIn("--ignore-scripts", command)
            if command[1] != "publish":
                self.assertEqual(command[2], SPEC)
        return [command[1] for command in commands]

    def publish(self):
        publish_or_verify(self.release, VERSION)

    def test_matching_integrity_skips_publish(self):
        self.run_npm.return_value = result(self.remote)
        self.publish()
        self.assertEqual(self.actions(), ["view"])

    def test_404_publishes_once_and_waits_for_exact_version(self):
        replies = iter([result(code="E404"), result(), result(code="E404"), result(self.remote)])

        def npm(command, **kwargs):
            if command[1] == "publish":
                self.assertEqual(Path(command[2]).read_bytes(), self.tarball.read_bytes())
            return next(replies)

        self.run_npm.side_effect = npm
        self.publish()
        self.assertEqual(self.actions(), ["view", "publish", "view", "view"])

    def test_main_advanced_between_draft_and_package_never_writes(self):
        self.run_npm.return_value = result(code="E404")
        self.approval.side_effect = ValueError("main has advanced")
        with self.assertRaisesRegex(ValueError, "main has advanced"):
            self.publish()
        self.assertEqual(self.actions(), ["view"])

    def test_missing_tag_or_changed_approval_never_writes(self):
        self.run_npm.return_value = result(code="E404")
        for approval in ((VERSION, SHA, False), (VERSION, "b"*40, True), ("2.0.0", SHA, True)):
            self.approval.return_value = approval
            with self.subTest(approval), self.assertRaisesRegex(ValueError, "approved release"):
                self.publish()
        self.assertEqual(self.actions(), ["view"] * 3)

    def test_access_denied_cannot_publish(self):
        self.run_npm.return_value = result(code="E403", stderr="secret diagnostic")
        with self.assertRaisesRegex(ValueError, r"^npm view failed \(E403\)$"):
            self.publish()
        self.assertEqual(self.actions(), ["view"])

    def test_empty_success_is_not_a_missing_version(self):
        self.run_npm.return_value = subprocess.CompletedProcess([], 0, "", "")
        with self.assertRaisesRegex(ValueError, "invalid version metadata"):
            self.publish()
        self.assertEqual(self.actions(), ["view"])

    def test_registry_identity_and_integrity_mismatches(self):
        for remote, message in ((dict(self.remote, name="wrong"), "identity differs"),
                                (dict(self.remote, version="9.9.9"), "identity differs"),
                                (dict(self.remote, dist={"integrity": "sha512-wrong"}), "integrity differs")):
            with self.subTest(message=message):
                self.run_npm.reset_mock()
                self.run_npm.return_value = result(remote)
                with self.assertRaisesRegex(ValueError, message):
                    self.publish()
                self.assertEqual(self.actions(), ["view"])

    def test_missing_integrity_checks_clean_remote_pack_bytes(self):
        for downloaded in (self.tarball.read_bytes(), b"different"):
            with self.subTest(matches=downloaded != b"different"):
                self.run_npm.reset_mock()
                caches = []

                def npm(command, **kwargs):
                    cache = next(arg.split("=", 1)[1] for arg in command if arg.startswith("--cache="))
                    caches.append(cache)
                    if command[1] == "view":
                        return result(dict(self.remote, dist={}))
                    self.assertFalse(Path(cache).exists())
                    destination = Path(command[command.index("--pack-destination") + 1])
                    self.assertEqual(list(destination.iterdir()), [])
                    (destination / "from-registry.tgz").write_bytes(downloaded)
                    return result()

                self.run_npm.side_effect = npm
                if downloaded == b"different":
                    with self.assertRaisesRegex(ValueError, "tarball bytes differ"):
                        self.publish()
                else:
                    self.publish()
                self.assertEqual(len(set(caches)), 2)
                self.assertEqual(self.actions(), ["view", "pack"])

    def test_ambiguous_publish_reconciles_without_second_write(self):
        self.run_npm.side_effect = [result(code="E404"), subprocess.TimeoutExpired("npm publish", 45),
                                    result(self.remote)]
        self.publish()
        self.assertEqual(self.actions(), ["view", "publish", "view"])

    def test_unconfirmed_publish_fails_without_second_write(self):
        self.run_npm.side_effect = [result(code="E404"), result(code="E403"), *[result(code="E404")] * 5]
        with self.assertRaisesRegex(ValueError, r"^Registry did not confirm identical package bytes after npm publish failed \(E403\)$"):
            self.publish()
        self.assertEqual(self.actions(), ["view", "publish", *["view"] * 5])

    def test_local_asset_digest_mismatch_never_calls_npm(self):
        self.tarball.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Release manifest and tarball differ"):
            self.publish()
        self.run_npm.assert_not_called()

    def test_local_package_version_mismatch_never_calls_npm(self):
        build_package(self.dist, self.tarball, "2.0.0")
        self.bind_release()
        with self.assertRaisesRegex(ValueError, "Unexpected npm package manifest"):
            self.publish()
        self.run_npm.assert_not_called()

    def test_extra_executable_in_rehashed_archive_never_calls_npm(self):
        original = io.BytesIO(self.tarball.read_bytes())
        with tarfile.open(fileobj=original, mode="r:gz") as source, tarfile.open(self.tarball, "w:gz") as target:
            for member in source.getmembers():
                target.addfile(member, source.extractfile(member))
            target.addfile(tarfile.TarInfo("package/install.js"))
        self.bind_release()
        with self.assertRaisesRegex(ValueError, "Unexpected package files"):
            self.publish()
        self.run_npm.assert_not_called()

    def test_cli_uses_actions_auth_and_dynamic_version(self):
        with patch("scripts.release_npm.publish_or_verify") as handler, patch("builtins.print"):
            with patch.dict(os.environ, {"GITHUB_ACTIONS": "true", "VERSION": "2.3.4"}, clear=True):
                self.assertEqual(main(), 1)
                handler.assert_not_called()
            with patch.dict(os.environ, {"GITHUB_ACTIONS": "true", "VERSION": "2.3.4", "NODE_AUTH_TOKEN": "mock"},
                            clear=True):
                self.assertEqual(main(), 0)
                handler.assert_called_once_with(Path("release"), "2.3.4")
