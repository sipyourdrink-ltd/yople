"""Guard the release transaction. Run only against the approved main checkout."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

from scripts.release_assets import REPO, digest, metadata, require, semver


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def api(path, *args):
    return json.loads(gh("api", f"repos/{REPO}/{path}", *args))


def all_pages(path):
    pages = api(path, "--paginate", "--slurp")
    require(isinstance(pages, list) and pages and all(isinstance(p, list) for p in pages),
            "Invalid paginated response")
    return [entry for page in pages for entry in page]


def check_run(run, sha):
    require(run["repository"]["full_name"] == run["head_repository"]["full_name"] == REPO
            and run["path"] == ".github/workflows/ci.yml"
            and run["event"] in {"push", "workflow_dispatch"}
            and run["head_branch"] == "main" and run["head_sha"] == sha
            and run["status"] == "completed" and run["conclusion"] == "success",
            "Use a successful main CI run for this exact repository and commit")


def check_version(refs, version, sha):
    current = semver(version)
    found = False
    for ref in refs:
        name = ref["ref"].removeprefix("refs/tags/")
        if re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", name):
            require(semver(name[1:]) <= current, "A newer release already exists")
        if name == "v" + version:
            require(ref["object"]["type"] == "commit" and ref["object"]["sha"] == sha,
                    "This tag is already bound to a different object")
            found = True
    return found


def check_main(sha):
    require(api("git/ref/heads/main")["object"]["sha"] == sha, "main has advanced")


def check_ci(run_id, sha):
    require(re.fullmatch("[1-9][0-9]*", run_id), "Invalid CI run ID")
    run = api("actions/runs/" + run_id)
    check_run(run, sha)
    jobs = api(f"actions/runs/{run_id}/attempts/{run['run_attempt']}/jobs?per_page=100")["jobs"]
    for job in ("Reproducible distribution", "Publish GitHub Pages"):
        require(any(j["name"] == job and j["conclusion"] == "success" for j in jobs), "Missing " + job)
    artifacts = api(f"actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]
    for name in ("yople-dist", "yople-release"):
        rows = [a for a in artifacts if a["name"] == name]
        require(len(rows) == 1 and not rows[0]["expired"] and rows[0]["workflow_run"]["head_sha"] == sha
                and re.fullmatch(r"sha256:[0-9a-f]{64}", rows[0]["digest"] or ""), "Missing CI artifact " + name)
        print(name, rows[0]["id"], rows[0]["digest"] or "")


def existing_release(tag):
    releases = all_pages("releases?per_page=100")
    require(all(isinstance(r, dict) and isinstance(r.get("tag_name"), str)
                and r["tag_name"] for r in releases), "Invalid release listing")
    matches = [r for r in releases if r["tag_name"] == tag]
    require(len(matches) <= 1, "Conflicting release metadata: duplicate_tag")
    return matches[0] if matches else None


def check_release(release, tag, sha, notes, *, release_id=None, draft=None):
    require(isinstance(release, dict) and release,
            "Conflicting release metadata: release_present")
    metadata_checks = {
        "prerelease": release.get("prerelease") is False,
        "name": release.get("name") == "Yople " + tag,
        "target_commitish": release.get("target_commitish") in (sha, "main"),
        "body": isinstance(release.get("body"), str)
                and release["body"].splitlines() == notes.splitlines(),
        "id": type(release.get("id")) is int and release["id"] > 0
              and (release_id is None or release["id"] == release_id),
        "tag_name": release.get("tag_name") == tag,
        "draft": type(release.get("draft")) is bool
                 and (draft is None or release["draft"] is draft),
        "assets": isinstance(release.get("assets"), list),
    }
    failed = [name for name, matches in metadata_checks.items() if not matches]
    # Log fixed field names only: never remote titles, notes or other values.
    require(not failed, "Conflicting release metadata: " + ", ".join(failed))
    return release["id"]


def check_tag(tag, sha):
    ref = api("git/ref/tags/" + tag)
    obj = ref.get("object") if isinstance(ref, dict) else None
    require(isinstance(obj, dict) and obj.get("type") == "commit" and obj.get("sha") == sha,
            "Unexpected tag target")


def compare_assets(release, folder):
    expected = {p.name: p for p in folder.iterdir()}
    require(all(p.is_file() and not p.is_symlink() for p in expected.values()),
            "Expected regular release files")
    for asset in release["assets"]:
        require(isinstance(asset, dict) and isinstance(asset.get("name"), str),
                "Conflicting release asset: metadata")
        path = expected.pop(asset["name"], None)
        require(path and asset.get("state") == "uploaded" and type(asset.get("size")) is int
                and asset["size"] == path.stat().st_size
                and asset.get("digest") == "sha256:" + digest(path),
                "Conflicting release asset: name, state, size or digest")
    return sorted(expected.values())


def publish_step(mode, version, sha, tagged, folder=Path("release")):
    tag = "v" + version
    notes = folder / "RELEASE_NOTES.md"
    approved_notes = notes.read_text()
    release = existing_release(tag)
    check_main(sha)
    if release is not None:
        require(tagged, "Existing release has no corresponding tag")
    else:
        require(mode == "stage", "Expected an existing draft")
        if not tagged:
            api("git/refs", "--method", "POST", "-f", f"ref=refs/tags/{tag}", "-f", f"sha={sha}")
        # target_commitish does not verify an existing tag. Check it before POST.
        check_tag(tag, sha)
        check_main(sha)
        release = api("releases", "--method", "POST",
                      "-f", f"tag_name={tag}", "-f", f"target_commitish={sha}",
                      "-f", f"name=Yople {tag}", "-F", f"body=@{notes}",
                      "-F", "draft=true", "-F", "prerelease=false",
                      "-F", "generate_release_notes=false")
        check_release(release, tag, sha, approved_notes, draft=True)
    release_id = check_release(release, tag, sha, approved_notes)
    was_draft = release["draft"]
    require(not compare_assets(release, folder) or was_draft, "Existing release is incomplete")
    # A list can lag creation or uploads. Once identified, never rediscover by tag.
    release = api(f"releases/{release_id}")
    check_release(release, tag, sha, approved_notes, release_id=release_id, draft=was_draft)
    check_tag(tag, sha)
    missing = compare_assets(release, folder)
    if missing:
        require(mode == "stage" and release["draft"], "Existing release is incomplete")
        upload_url = f"https://uploads.github.com/repos/{REPO}/releases/{release_id}/assets"
        require(release.get("upload_url") == upload_url + "{?name,label}",
                "Conflicting release metadata: upload_url")
        check_main(sha)
        check_tag(tag, sha)
        for path in missing:
            gh("api", upload_url + "?name=" + quote(path.name, safe=""), "--method", "POST",
               "--input", str(path), "-H", "Content-Type: application/octet-stream")
        release = api(f"releases/{release_id}")
        check_release(release, tag, sha, approved_notes, release_id=release_id, draft=True)
        require(not compare_assets(release, folder), "Missing release assets")
        check_main(sha)
        check_tag(tag, sha)
    if mode == "finish":
        if release["draft"]:
            check_main(sha)
            check_tag(tag, sha)
            release = api(f"releases/{release_id}", "--method", "PATCH",
                          "-F", "draft=false", "-f", "make_latest=true")
            check_release(release, tag, sha, approved_notes, release_id=release_id, draft=False)
            require(not compare_assets(release, folder), "Missing release assets")
        public = api("releases/tags/" + tag)
        check_release(public, tag, sha, approved_notes, release_id=release_id, draft=False)
        require(not compare_assets(public, folder), "Public release verification failed")
        print(f"https://github.com/{REPO}/releases/tag/{tag}")


def approved_checkout():
    version, _ = metadata()
    sha = os.environ["GITHUB_SHA"]
    require(re.fullmatch("[0-9a-f]{40}", sha) and sha != "0"*40, "Invalid commit")
    require(os.environ["GITHUB_REPOSITORY"] == REPO and os.environ["GITHUB_REF"] == "refs/heads/main"
            and os.environ["GITHUB_EVENT_NAME"] == "workflow_dispatch"
            and os.environ["APPROVED_SHA"] == sha and os.environ["VERSION"] == version,
            "Dispatch from main with the exact version and full reviewed commit")
    check_main(sha)
    tagged = check_version(all_pages("git/matching-refs/tags/v"), version, sha)
    return version, sha, tagged


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "stage", "finish"])
    args = parser.parse_args()
    version, sha, tagged = approved_checkout()
    if args.mode == "check":
        check_ci(os.environ["CI_RUN"], sha)
    else:
        publish_step(args.mode, version, sha, tagged)


if __name__ == "__main__":
    main()
