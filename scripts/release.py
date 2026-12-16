"""Guard the release transaction. Run only against the approved main checkout."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from scripts.release_assets import REPO, digest, metadata, require, semver


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def api(path, *args):
    return json.loads(gh("api", f"repos/{REPO}/{path}", *args))


def all_pages(path):
    return [entry for page in api(path, "--paginate", "--slurp") for entry in page]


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
    return next((r for r in all_pages("releases?per_page=100") if r["tag_name"] == tag), None)


def compare_assets(release, folder):
    expected = {p.name: p for p in folder.iterdir()}
    for asset in release["assets"]:
        path = expected.pop(asset["name"], None)
        require(path and asset["state"] == "uploaded" and asset["size"] == path.stat().st_size
                and asset.get("digest") == "sha256:" + digest(path),
                "Conflicting asset " + asset["name"])
    return sorted(expected.values())


def publish_step(mode, version, sha, tagged, folder=Path("release")):
    tag = "v" + version
    title = "Yople " + tag
    notes = folder / "RELEASE_NOTES.md"
    release = existing_release(tag)
    check_main(sha)
    if release is not None:
        require(tagged, "Existing release has no corresponding tag")
    if release is None:
        require(mode == "stage", "Expected an existing draft")
        if not tagged:
            api("git/refs", "--method", "POST", "-f", f"ref=refs/tags/{tag}", "-f", f"sha={sha}")
        gh("release", "create", tag, "--repo", REPO, "--verify-tag", "--draft", "--target", sha,
           "--title", title, "--notes-file", str(notes))
        release = existing_release(tag)
    require(release, "Conflicting release metadata: release_present")
    metadata_checks = {
        "prerelease": not release["prerelease"],
        "name": release["name"] == title,
        "target_commitish": release["target_commitish"] in (sha, "main"),
        "body": (release["body"] or "").splitlines() == notes.read_text().splitlines(),
    }
    failed = [name for name, matches in metadata_checks.items() if not matches]
    # Log fixed field names only: never remote titles, notes or other values.
    require(not failed, "Conflicting release metadata: " + ", ".join(failed))
    require(api("git/ref/tags/" + tag)["object"]["sha"] == sha, "Unexpected tag target")
    missing = compare_assets(release, folder)
    if missing:
        require(mode == "stage" and release["draft"], "Existing release is incomplete")
        gh("release", "upload", tag, "--repo", REPO, *map(str, missing))
        release = existing_release(tag)
        require(not compare_assets(release, folder), "Missing release assets")
    if mode == "finish":
        if release["draft"]:
            check_main(sha)
            gh("release", "edit", tag, "--repo", REPO, "--draft=false", "--latest")
        public = api("releases/tags/" + tag)
        require(public["id"] == release["id"] and not public["draft"]
                and not compare_assets(public, folder), "Public release verification failed")
        print(public["html_url"])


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
