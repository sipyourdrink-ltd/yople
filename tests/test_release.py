"""Exercise release gates without access to GitHub, npm or credentials."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import release
from scripts.release_assets import REPO, digest, metadata, pin_note_links, semver

SHA = "1" * 40


def run_metadata():
    repo = {"full_name": REPO}
    return dict(repository=repo, head_repository=repo, head_sha=SHA, head_branch="main",
                event="push", path=".github/workflows/ci.yml", status="completed",
                conclusion="success", run_attempt=1)


def tag(name="v1.0.0", sha=SHA):
    return {"ref": "refs/tags/" + name, "object": {"type": "commit", "sha": sha}}


class ReleaseTests(unittest.TestCase):
    def test_downloaded_notes_pin_repository_links_and_keep_external_targets(self):
        notes = "\n".join((
            "[Reader](README.md#build-the-portable-reader-separately)",
            "[Atlas](docs/atlas.md)",
            "[Verification](docs/releases.md)",
            "[Website](https://yople.org/)",
            "[Downloads](#downloads)",
        ))
        rendered = pin_note_links(notes, SHA)
        source = f"https://github.com/{REPO}/blob/{SHA}/"
        for target in ("README.md#build-the-portable-reader-separately", "docs/atlas.md", "docs/releases.md"):
            self.assertIn(f"]({source}{target})", rendered)
        self.assertIn("[Website](https://yople.org/)", rendered)
        self.assertIn("[Downloads](#downloads)", rendered)

    def test_stable_versions(self):
        self.assertGreater(semver("1.10.1"), semver("1.9.9"))
        for invalid in ("1.0", "v1.0.0", "01.0.0", "1.2.3-rc.1", "1.2.3\n", "1.2.3+build"):
            with self.subTest(invalid), self.assertRaises(ValueError):
                semver(invalid)

    def test_notes_lockfile_and_private_app_must_agree(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            package = {"version": "1.0.0", "private": True}
            lock = {"version": "1.0.0", "packages": {"": dict(package)}}
            (root / "package.json").write_text(json.dumps(package))
            (root / "package-lock.json").write_text(json.dumps(lock))
            notes = root / "CHANGELOG.md"
            notes.write_text("# Notes\n## v1.0.0 · Week 1\nFirst\n## v0.1.0\nOlder")
            self.assertEqual(metadata(root), ("1.0.0", "First"))
            for file, value in [
                ("package.json", json.dumps(dict(package, private=False))),
                ("package-lock.json", json.dumps(dict(lock, version="1.1.0"))),
                ("CHANGELOG.md", "## v1.0.1\nWrong version"),
                ("CHANGELOG.md", "## v1.0.0\n\n## v0.1.0\nOlder"),
            ]:
                target = root / file
                old = target.read_bytes()
                target.write_text(value)
                with self.subTest(file), self.assertRaises(ValueError):
                    metadata(root)
                target.write_bytes(old)

    def test_ci_must_be_successful_for_same_repository_and_commit(self):
        run = run_metadata()
        release.check_run(run, SHA)
        for key, wrong in dict(event="pull_request", path="other.yml", conclusion="failure",
                               head_sha="2"*40, head_branch="fork", status="queued",
                               head_repository={"full_name": "fork/yople"}).items():
            with self.subTest(key), self.assertRaises(ValueError):
                release.check_run({**run, key: wrong}, SHA)

    def test_successful_pages_and_exact_artifacts_are_required(self):
        jobs = [{"name": j, "conclusion": "success"}
                for j in ("Reproducible distribution", "Publish GitHub Pages")]
        artifacts = [dict(id=i, name=n, workflow_run={"head_sha": SHA},
                          digest="sha256:" + "1"*64, expired=False)
                     for i, n in enumerate(("yople-dist", "yople-release"))]

        def check():
            with patch.object(release, "api", side_effect=[
                    run_metadata(), {"jobs": jobs}, {"artifacts": artifacts}]):
                release.check_ci("123", SHA)
        check()
        for key, value in [("expired", True), ("digest", None), ("workflow_run", {"head_sha": "other"})]:
            original = artifacts[0][key]
            artifacts[0][key] = value
            with self.subTest(key), self.assertRaises(ValueError):
                check()
            artifacts[0][key] = original
        artifacts.append(artifacts[0])
        with self.assertRaises(ValueError):
            check()
        artifacts.pop()
        jobs[-1]["conclusion"] = "skipped"
        with self.assertRaises(ValueError):
            check()
        with self.assertRaises(ValueError):
            release.check_ci("123?other", SHA)

    def test_never_retarget_a_tag_or_downgrade(self):
        self.assertFalse(release.check_version([tag("v0.9.0")], "1.0.0", SHA))
        self.assertTrue(release.check_version([tag()], "1.0.0", SHA))
        for ref in (tag(sha="2"*40), tag("v1.0.1"), tag("v2.0.0")):
            with self.assertRaises(ValueError):
                release.check_version([ref], "1.0.0", SHA)

    def test_new_main_blocks_writes(self):
        with patch.object(release, "api", return_value=tag(sha="2"*40)), self.assertRaises(ValueError):
            release.check_main(SHA)

    def test_metadata_failures_name_predicates_without_disclosing_values(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            private_notes = "fixture notes must not appear in diagnostic output"
            (root / "RELEASE_NOTES.md").write_text(private_notes + "\n")
            draft = dict(id=12, tag_name="v1.0.0", name="Yople v1.0.0", body=private_notes,
                         target_commitish=SHA, prerelease=False, draft=True, assets=[])
            changes = [
                ("prerelease", dict(prerelease=True)),
                ("name", dict(name="untrusted title must not be logged")),
                ("target_commitish", dict(target_commitish="untrusted target")),
                ("body", dict(body="untrusted notes must not be logged")),
            ]
            for predicate, change in changes:
                with self.subTest(predicate), patch.object(release, "gh") as command, \
                        patch.object(release, "check_main"), \
                        patch.object(release, "existing_release", return_value={**draft, **change}):
                    with self.assertRaisesRegex(ValueError, "Conflicting release metadata: " + predicate) as caught:
                        release.publish_step("stage", "1.0.0", SHA, True, root)
                    self.assertNotIn(private_notes, str(caught.exception))
                    self.assertNotIn("untrusted", str(caught.exception))
                    command.assert_not_called()

    def test_immediate_draft_read_miss_stops_without_upload_or_automatic_retry(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "RELEASE_NOTES.md").write_text("Original release notes\n")
            draft = dict(id=12, tag_name="v1.0.0", name="Yople v1.0.0",
                         body="Original release notes", target_commitish=SHA,
                         prerelease=False, draft=True, assets=[])
            with patch.object(release, "check_main"), \
                    patch.object(release, "existing_release", return_value=None) as lookup, \
                    patch.object(release, "api", side_effect=[tag(), draft, None]) as api, \
                    patch.object(release, "gh") as command:
                with self.assertRaisesRegex(ValueError, "Conflicting release metadata: release_present"):
                    release.publish_step("stage", "1.0.0", SHA, True, root)
                self.assertEqual(lookup.call_count, 1)
                self.assertEqual(api.call_count, 3)
                self.assertEqual(api.call_args.args, ("releases/12",))
                command.assert_not_called()

    def test_metadata_reports_all_failed_fields_but_keeps_line_ending_equivalence(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "RELEASE_NOTES.md").write_text("One\nTwo\n")
            path = root / "RELEASE_NOTES.md"
            asset = dict(name=path.name, size=path.stat().st_size, state="uploaded",
                         digest="sha256:" + digest(path))
            good = dict(id=12, tag_name="v1.0.0", name="Yople v1.0.0", body="One\r\nTwo",
                        target_commitish="main", prerelease=False, draft=True, assets=[asset])
            with patch.object(release, "check_main"), patch.object(release, "gh") as command, \
                    patch.object(release, "api", side_effect=lambda p: good if p == "releases/12" else tag()), \
                    patch.object(release, "existing_release", return_value=good):
                release.publish_step("stage", "1.0.0", SHA, True, root)
                command.assert_not_called()
            with patch.object(release, "check_main"), patch.object(release, "gh") as command, \
                    patch.object(release, "existing_release", return_value={**good, "prerelease": True, "name": "wrong"}):
                with self.assertRaisesRegex(ValueError, "Conflicting release metadata: prerelease, name$"):
                    release.publish_step("stage", "1.0.0", SHA, True, root)
                command.assert_not_called()

    def test_public_release_replay_is_read_only_and_conflicts_stop(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "RELEASE_NOTES.md"
            path.write_text("Release\n")
            asset = dict(name=path.name, size=path.stat().st_size, state="uploaded",
                         digest="sha256:" + digest(path))
            public = dict(id=12, tag_name="v1.0.0", name="Yople v1.0.0", body="Release", target_commitish=SHA,
                          prerelease=False, draft=False, assets=[asset], html_url="fixture")
            with patch.object(release, "gh") as command, patch.object(release, "api") as api, \
                    patch.object(release, "existing_release", return_value=public):
                api.side_effect = lambda key: public if key.startswith("releases/") else tag()
                release.publish_step("finish", "1.0.0", SHA, True, root)
                for change in (dict(assets=[]), dict(body="Changed"),
                               dict(assets=[dict(asset, digest="wrong")]), dict(assets=[asset, asset])):
                    with self.subTest(change), self.assertRaises(ValueError):
                        with patch.object(release, "existing_release", return_value={**public, **change}):
                            release.publish_step("stage", "1.0.0", SHA, True, root)
                command.assert_not_called()
