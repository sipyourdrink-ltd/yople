"""Reproduce release discovery and readback failures without network access."""
from copy import deepcopy
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import release
from scripts.release_assets import REPO, digest

SHA = "1" * 40
TAG = "v1.0.0"
UPLOAD = f"https://uploads.github.com/repos/{REPO}/releases/12/assets"


class ReleaseTransactionTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.folder = Path(self.directory.name)
        (self.folder / "RELEASE_NOTES.md").write_text("Approved notes\n")
        (self.folder / "data + local.json").write_text("{}\n")
        self.files = sorted(self.folder.iterdir())
        self.assets = [dict(name=p.name, state="uploaded", size=p.stat().st_size,
                            digest="sha256:" + digest(p)) for p in self.files]
        self.draft = dict(id=12, tag_name=TAG, name="Yople " + TAG,
                          target_commitish=SHA, body="Approved notes",
                          prerelease=False, draft=True, assets=[],
                          upload_url=UPLOAD + "{?name,label}")
        self.complete = dict(self.draft, assets=self.assets)
        self.public = dict(self.complete, draft=False)
        self.tag = {"object": {"type": "commit", "sha": SHA}}
        self.calls = []

    def exercise(self, initial, reads, *, mode="stage", create=None, public=None,
                 tag=None, command_error=None, tagged=True):
        remaining = iter(reads)

        def api(path, *args):
            self.calls.append(("api", path, *args))
            if path == "git/ref/tags/" + TAG:
                return self.tag if tag is None else tag
            if path == "releases" and args[:2] == ("--method", "POST"):
                return deepcopy(create)
            if path == "releases/12" and not args:
                return deepcopy(next(remaining))
            if path == "releases/12" and args[:2] == ("--method", "PATCH"):
                return deepcopy(self.public)
            if path == "releases/tags/" + TAG:
                return deepcopy(self.public if public is None else public)
            if path == "git/refs" and args[:2] == ("--method", "POST"):
                return self.tag
            raise AssertionError(("Unexpected request", path, args))

        def gh(*args):
            self.calls.append(("gh", *args))
            if args[:1] != ("api",):
                raise AssertionError("Do not rediscover a draft through gh release")
            if command_error:
                raise command_error
            return "{}"

        with patch.object(release, "existing_release", return_value=deepcopy(initial)) as lookup, \
                patch.object(release, "check_main") as main, \
                patch.object(release, "api", side_effect=api), \
                patch.object(release, "gh", side_effect=gh):
            try:
                release.publish_step(mode, "1.0.0", SHA, tagged, self.folder)
            finally:
                self.assertEqual(lookup.call_count, 1, "Never rediscover the release")
        return main

    def writes(self):
        return [c for c in self.calls if c[0] == "gh" or "--method" in c]

    def test_new_draft_uses_create_id_and_never_repeats_collection_lookup(self):
        self.exercise(None, [self.draft, self.complete], create=self.draft, tagged=False)
        creates = [c for c in self.calls if c[:2] == ("api", "releases")]
        self.assertEqual(len(creates), 1)
        create = creates[0]
        for value in ("tag_name=" + TAG, "target_commitish=" + SHA, "name=Yople " + TAG,
                      "body=@" + str(self.folder / "RELEASE_NOTES.md"),
                      "draft=true", "prerelease=false", "generate_release_notes=false"):
            self.assertIn(value, create)
        self.assertLess(self.calls.index(("api", "git/ref/tags/" + TAG)),
                        self.calls.index(create))
        uploads = [c for c in self.calls if c[0] == "gh"]
        self.assertEqual(len(uploads), 2)
        self.assertEqual({c[2] for c in uploads},
                         {UPLOAD + "?name=RELEASE_NOTES.md", UPLOAD + "?name=data%20%2B%20local.json"})
        for call in uploads:
            self.assertIn("--input", call)
            self.assertIn("Content-Type: application/octet-stream", call)
            self.assertNotIn("--clobber", call)
            self.assertEqual(Path(call[call.index("--input") + 1]).read_bytes(),
                             next(p for p in self.files if str(p) in call).read_bytes())

    def test_partial_draft_reuses_good_assets_and_sends_only_missing_file(self):
        partial = dict(self.draft, assets=self.assets[:1])
        self.exercise(partial, [partial, self.complete])
        uploads = [c for c in self.calls if c[0] == "gh"]
        self.assertEqual(len(uploads), 1)
        self.assertIn(str(self.files[1]), uploads[0])
        self.assertFalse(any(c[:2] == ("api", "releases") for c in self.calls))

    def test_failed_or_malformed_create_does_not_upload_or_retry(self):
        changes = [None, {}, dict(self.draft, id=True), dict(self.draft, id=0),
                   dict(self.draft, id="12"), dict(self.draft, tag_name="other"),
                   dict(self.draft, draft="false"), dict(self.draft, draft=False),
                   dict(self.draft, body="different"), dict(self.draft, prerelease=None)]
        for created in changes:
            with self.subTest(created=created):
                self.calls.clear()
                with self.assertRaises(ValueError):
                    self.exercise(None, [], create=created)
                self.assertEqual(len(self.writes()), 1)
                self.assertEqual(self.writes()[0][:2], ("api", "releases"))

    def test_missing_exact_read_and_metadata_changes_stop_before_upload(self):
        changes = [None, {}, dict(self.draft, id=13), dict(self.draft, body="different"),
                   dict(self.draft, tag_name="other"), dict(self.draft, draft=False),
                   dict(self.draft, draft="false"), dict(self.draft, assets={})]
        for changed in changes:
            with self.subTest(changed=changed):
                self.calls.clear()
                with self.assertRaises(ValueError):
                    self.exercise(self.draft, [changed])
                self.assertEqual(self.writes(), [])

    def test_post_upload_identity_state_metadata_and_assets_are_rechecked(self):
        changes = [None, dict(self.complete, id=13), dict(self.complete, body="changed"),
                   dict(self.complete, name="changed"), dict(self.complete, draft=False),
                   dict(self.complete, assets=self.assets[:1])]
        for changed in changes:
            with self.subTest(changed=changed):
                self.calls.clear()
                with self.assertRaises(ValueError):
                    self.exercise(self.draft, [self.draft, changed])
                self.assertEqual(len([c for c in self.calls if c[0] == "gh"]), 2)
                self.assertFalse(any("PATCH" in c for c in self.calls))

    def test_upload_url_is_fixed_and_asset_conflicts_never_write(self):
        for wrong in (UPLOAD.replace("uploads.github.com", "example.invalid") + "{?name,label}",
                      UPLOAD.replace("/12/", "/13/") + "{?name,label}",
                      UPLOAD + "?name=other", None):
            with self.subTest(url=wrong):
                self.calls.clear()
                draft = dict(self.draft, upload_url=wrong)
                with self.assertRaises(ValueError):
                    self.exercise(draft, [draft])
                self.assertEqual(self.writes(), [])
        for assets in ([self.assets[0], self.assets[0]],
                       [dict(self.assets[0], digest="wrong")],
                       [dict(self.assets[0], size=0)],
                       [dict(self.assets[0], state="starter")],
                       [dict(self.assets[0], name="untrusted secret name")],
                       [None]):
            with self.subTest(assets=assets):
                self.calls.clear()
                draft = dict(self.draft, assets=assets)
                with self.assertRaises(ValueError) as caught:
                    self.exercise(draft, [draft])
                self.assertNotIn("untrusted secret name", str(caught.exception))
                self.assertEqual(self.writes(), [])

    def test_upload_failure_stops_without_retry_or_delete(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.exercise(self.draft, [self.draft],
                          command_error=subprocess.CalledProcessError(1, ["gh", "api"]))
        self.assertEqual(len(self.writes()), 1)

    def test_tag_type_and_target_are_verified_before_draft_creation(self):
        for obj in ({"type": "tag", "sha": SHA}, {"type": "commit", "sha": "2" * 40}):
            with self.subTest(obj=obj):
                self.calls.clear()
                with self.assertRaises(ValueError):
                    self.exercise(None, [], create=self.draft, tag={"object": obj})
                self.assertEqual(self.writes(), [])

    def test_finish_patches_only_pinned_id_and_checks_final_public_metadata(self):
        self.exercise(self.complete, [self.complete], mode="finish")
        self.assertEqual(self.writes(), [
            ("api", "releases/12", "--method", "PATCH", "-F", "draft=false", "-f", "make_latest=true")
        ])
        for change in (dict(id=13), dict(body="changed"), dict(name="changed"),
                       dict(draft=True), dict(prerelease=True), dict(assets=[])):
            with self.subTest(change=change):
                self.calls.clear()
                with self.assertRaises(ValueError):
                    self.exercise(self.complete, [self.complete], mode="finish",
                                  public={**self.public, **change})
                self.assertEqual(len(self.writes()), 1)
        self.calls.clear()
        self.exercise(self.public, [self.public], mode="finish")
        self.assertEqual(self.writes(), [])

    def test_missing_assets_or_moved_main_block_publication(self):
        with self.assertRaises(ValueError):
            self.exercise(self.draft, [self.draft], mode="finish")
        self.assertEqual(self.writes(), [])
        self.calls.clear()
        with patch.object(release, "existing_release", return_value=self.complete), \
                patch.object(release, "check_main", side_effect=[None, ValueError("main has advanced")]), \
                patch.object(release, "api", side_effect=lambda p, *a: (
                    self.complete if p == "releases/12" else self.tag)) as api, \
                patch.object(release, "gh") as command:
            with self.assertRaisesRegex(ValueError, "main has advanced"):
                release.publish_step("finish", "1.0.0", SHA, True, self.folder)
            self.assertFalse(any("--method" in c.args for c in api.call_args_list))
            command.assert_not_called()

    def test_duplicate_releases_and_malformed_pages_are_not_absence(self):
        with patch.object(release, "api", return_value=[[self.draft], [self.draft]]):
            with self.assertRaisesRegex(ValueError, "duplicate_tag"):
                release.existing_release(TAG)
        for pages in ({}, [None], [[{}]], [[{"tag_name": None}]]):
            with self.subTest(pages=pages), patch.object(release, "api", return_value=pages):
                with self.assertRaises(ValueError):
                    release.existing_release(TAG)
        with patch.object(release, "api", side_effect=RuntimeError("read unavailable")):
            with self.assertRaises(RuntimeError):
                release.existing_release(TAG)
