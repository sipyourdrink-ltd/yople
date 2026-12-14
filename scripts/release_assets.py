"""Assemble reproducible release files from an already verified Pages distribution."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urljoin, urlsplit
from zipfile import ZipFile

from scripts.catalog_package import build_package, NAME
from scripts.verify_dist import verify
from scripts.agent_plugin import verify_archive

ROOT = Path(__file__).resolve().parents[1]
REPO = "sipyourdrink-ltd/yople"
ARCHIVES = ("yople.zip", "yople-skill.zip", "yople-agent-plugin.zip", "press/yople-press-kit.zip")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def semver(version):
    require(re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version),
            "Expected a stable X.Y.Z version without a v prefix")
    return tuple(map(int, version.split(".")))


def metadata(root=ROOT):
    package = json.loads((root / "package.json").read_text())
    version = package["version"]
    semver(version)
    lock = json.loads((root / "package-lock.json").read_text())
    require(package.get("private") is True, "The web application must remain private")
    require(lock["version"] == lock["packages"][""]["version"] == version, "Version and lockfile differ")
    text = (root / "CHANGELOG.md").read_text()
    parts = re.split(r"^## ", text, flags=re.MULTILINE)
    require(len(parts) >= 2, "Add release notes to CHANGELOG.md")
    header, _, body = parts[1].partition("\n")
    require(header.split(" · ")[0] == f"v{version}" and body.strip(), "Current release notes missing")
    return version, body.strip()


def pin_note_links(notes, sha):
    """Keep repository links usable in a release body or downloaded notes file."""
    source = f"https://github.com/{REPO}/blob/{sha}/"

    def pin(match):
        target = match[1]
        if urlsplit(target).scheme or target.startswith(("#", "/")):
            return match[0]
        return f"]({urljoin(source, target)})"

    return re.sub(r"\]\(([^\s)]+)\)", pin, notes)


def assemble(dist, out, sha):
    require(re.fullmatch("[0-9a-f]{40}", sha) and sha != "0"*40, "Invalid build commit")
    version, notes = metadata()
    manifest = verify(dist)
    for path in (".nojekyll", ".well-known/api-catalog", "library.json"):
        require((dist / path).is_file(), "Missing " + path)
    base = "https://github.com/" + REPO
    home = (dist / "index.html").read_text()
    require(f'{base}/commit/{sha}' in home and f'{base}/blob/{sha}/CHANGELOG.md' in home
            and f'v{version} ' in home, "The hosted build does not match the release")
    catalog = json.loads((dist / "library.json").read_bytes())
    plugin = verify_archive(dist / "yople-agent-plugin.zip", version, catalog["snapshot"])
    index = json.loads((dist / "index.json").read_bytes())
    out.mkdir(parents=True, exist_ok=False)
    for name in ARCHIVES:
        path = dist / name
        with ZipFile(path) as archive:
            require(archive.testzip() is None, "Corrupt archive " + name)
            if name == "yople.zip":
                for item in ("library.json", "index.json", "yople-skill.zip", "yople-agent-plugin.zip"):
                    require(archive.read("Yople/" + item) == (dist / item).read_bytes(), "Mismatched " + item)
        shutil.copyfile(path, out / path.name)
    build_package(dist, out / f"yople-{version}.tgz", version)
    counts = {"records": len(catalog["records"]), "workflows": len(index["workflows"]),
              "scenarios": sum(len(w["scenarios"]) for w in index["workflows"])}
    tag = "v" + version
    intro = f'{counts["workflows"]} workflows · {counts["scenarios"]} scenarios · {counts["records"]} catalog records'
    notes = pin_note_links(notes, sha)
    body = f"""{intro}

{notes}

## Downloads

- **yople.zip** — Offline library with the reader, exercises and local MCP server.
- **yople-skill.zip** — Standalone Yople skill.
- **yople-agent-plugin.zip** — Agent Plugins 1.0 package with the read-only skill and existing hosted MCP connection; no bundled catalog or workflow execution.
- **yople-{version}.tgz** — Data-only npm package `{NAME}@{version}`. Install this file directly or use GitHub Packages.
- **yople-press-kit.zip** — Images, notices and a bilingual introduction.
- **release.json** and **SHA256SUMS** — Build identity and file checksums.

[Source commit]({base}/commit/{sha}) · [Verify the downloads]({base}/blob/{sha}/docs/releases.md)
"""
    (out / "RELEASE_NOTES.md").write_text(body, encoding="utf-8")
    info = dict(version=version, tag=tag, commit=sha, repository=REPO, counts=counts,
                snapshot=catalog["snapshot"], distribution_manifest_sha256=manifest, package=NAME,
                agent_plugin=plugin, files={f.name: digest(f) for f in sorted(out.iterdir())})
    (out / "release.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n")
    sums = "".join(f"{digest(path)}  {path.name}\n" for path in sorted(out.iterdir()))
    (out / "SHA256SUMS").write_text(sums)
    print(f"Prepared {tag} from {sha} · SHA256SUMS {digest(out / 'SHA256SUMS')}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("distribution", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("sha")
    args = parser.parse_args()
    assemble(args.distribution, args.output, args.sha)
