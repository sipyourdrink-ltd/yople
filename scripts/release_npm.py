"""Publish or verify the immutable npm version from the approved CI artifact."""

import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import time

from scripts.catalog_package import ATTRIBUTION, NAME, RECORD_DIRECTORIES, REGISTRY
from scripts.release import approved_checkout
from scripts.release_assets import REPO, require, semver


RETRY_DELAYS = (0, 2, 4, 8, 16)
RETRY_CODES = {"TIMEOUT", "ETIMEDOUT", "ECONNRESET", "EAI_AGAIN", "E500", "E502", "E503", "E504"}


def validate(folder, version):
    filename = f"yople-{version}.tgz"
    path = folder / filename
    require(path.is_file() and not path.is_symlink(), "Expected a regular release tarball")
    contents = path.read_bytes()
    release = json.loads((folder / "release.json").read_bytes())
    digest = hashlib.sha256(contents).hexdigest()
    sums = (folder / "SHA256SUMS").read_text().splitlines()
    require(release["version"] == version and release["package"] == NAME
            and release["repository"] == REPO and release["files"][filename] == digest
            and [line for line in sums if line.endswith("  " + filename)] == [f"{digest}  {filename}"],
            "Release manifest and tarball differ")

    with tarfile.open(fileobj=io.BytesIO(contents), mode="r:gz") as archive:
        members = archive.getmembers()
        require(all(member.isreg() for member in members), "Expected regular package files")
        names = {member.name for member in members}
        require(len(names) == len(members), "Duplicate package files")
        package = json.load(archive.extractfile("package/package.json"))
        require(package["name"] == NAME and package["version"] == version
                and package["license"] == "Apache-2.0"
                and package["publishConfig"] == {"registry": REGISTRY}
                and package["repository"] == {"type": "git", "url": f"git+https://github.com/{REPO}.git"}
                and package.keys() <= {"name", "version", "license", "description", "homepage", "repository",
                                       "publishConfig"}, "Unexpected npm package manifest")
        catalog = json.load(archive.extractfile("package/library.json"))
        records = catalog["records"]
        canonical = json.dumps(records, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        require(isinstance(records, list) and records and catalog["version"] == 1
                and catalog["mode"] == "reference-only"
                and catalog["snapshot"] == release["snapshot"] == hashlib.sha256(canonical.encode()).hexdigest(),
                "Package catalog does not match the release snapshot")
        allowed = {f"package/{name}" for name in ("package.json", "README.md", "library.json", *ATTRIBUTION)}
        seen = set()
        for row in records:
            record_id = row["id"]
            require(re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", record_id), "Invalid record ID")
            expected = f"{RECORD_DIRECTORIES[row['kind']]}/{record_id}.json"
            require(row["path"] == expected and expected.lower() not in seen, "Invalid package record path")
            seen.add(expected.lower())
            member = "package/" + expected
            allowed.add(member)
            require(hashlib.sha256(archive.extractfile(member).read()).hexdigest() == row["sha256"],
                    "Package record checksum mismatch")
        require(allowed == names, "Unexpected package files")
    return path.name, contents, release["commit"]


class RegistryError(ValueError):
    def __init__(self, action, code):
        self.code = code
        suffix = f" ({code})" if code in RETRY_CODES | {"E401", "E403", "E404", "E409", "EPUBLISHCONFLICT"} else ""
        super().__init__(f"npm {action} failed{suffix}")


def npm(cache, action, *args):
    command = ["npm", action, *map(str, args), "--json", "--ignore-scripts", f"--registry={REGISTRY}",
               f"--cache={cache}", "--prefer-online", "--fetch-retries=0", "--fetch-timeout=15000"]
    try:
        result = subprocess.run(command, text=True, capture_output=True, timeout=45, check=False)
    except subprocess.TimeoutExpired:
        raise RegistryError(action, "TIMEOUT") from None
    if result.returncode:
        try:
            code = json.loads(result.stdout)["error"]["code"]
        except (ValueError, KeyError, TypeError):
            match = re.search(r"^npm (?:error|ERR!) code ([A-Z0-9_]+)\s*$", result.stderr, re.MULTILINE)
            code = match[1] if match else "UNKNOWN"
        raise RegistryError(action, code if isinstance(code, str) else "UNKNOWN")
    return result.stdout


def lookup(cache, spec):
    try:
        record = json.loads(npm(cache, "view", spec))
    except RegistryError as exc:
        if exc.code == "E404":
            return None
        raise
    except ValueError:
        raise ValueError("npm view returned invalid version metadata") from None
    require(isinstance(record, dict), "npm view returned invalid version metadata")
    require(record.get("name") == NAME and record.get("version") == spec.rsplit("@", 1)[1],
            "Registry package identity differs")
    return record


def verify_remote(record, spec, contents):
    registry_dist = record.get("dist", {})
    require(isinstance(registry_dist, dict), "Registry distribution metadata is invalid")
    integrity = registry_dist.get("integrity")
    if integrity is not None:
        expected = "sha512-" + base64.b64encode(hashlib.sha512(contents).digest()).decode("ascii")
        require(integrity == expected, "Registry tarball integrity differs from the release asset")
        return

    with tempfile.TemporaryDirectory(prefix="yople-npm-pack-") as scratch:
        root = Path(scratch)
        dest = root / "pack"
        dest.mkdir()
        npm(root / "cache", "pack", spec, "--pack-destination", dest)
        files = list(dest.iterdir())
        require(len(files) == 1 and files[0].suffix == ".tgz" and not files[0].is_symlink()
                and files[0].is_file() and files[0].read_bytes() == contents,
                "Registry tarball bytes differ from the release asset")


def publish_or_verify(folder, version):
    semver(version)
    filename, contents, commit = validate(folder, version)
    spec = f"{NAME}@{version}"
    with tempfile.TemporaryDirectory(prefix="yople-npm-release-") as scratch:
        root = Path(scratch)
        cache = root / "cache"
        for delay in RETRY_DELAYS:
            if delay:
                time.sleep(delay)
            try:
                initial = lookup(cache, spec)
                break
            except RegistryError as exc:
                if exc.code not in RETRY_CODES or delay == RETRY_DELAYS[-1]:
                    raise
        publish_error = None
        if initial is None:
            # One write attempt. The registry decides if another writer won the race.
            path = root / filename
            path.write_bytes(contents)
            # A retry can resume much later than the draft job.
            approved_version, sha, tagged = approved_checkout()
            require(tagged and (approved_version, sha) == (version, commit),
                    "Expected the approved release commit and tag")
            try:
                npm(cache, "publish", path)
            except RegistryError as exc:
                publish_error = exc

        for delay in RETRY_DELAYS:
            if delay:
                time.sleep(delay)
            try:
                record = initial if delay == 0 and initial is not None else lookup(cache, spec)
                if record is not None:
                    verify_remote(record, spec, contents)
                    return
            except RegistryError as exc:
                if exc.code not in RETRY_CODES | {"E404"}:
                    raise
        message = "Registry did not confirm identical package bytes"
        if publish_error is not None:
            message += f" after {publish_error}"
        raise ValueError(message)


def main():
    version = os.environ.get("VERSION", "")
    try:
        require(os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("NODE_AUTH_TOKEN"),
                "Expected authenticated GitHub Actions release context")
        publish_or_verify(Path("release"), version)
    except (ValueError, KeyError, TypeError, OSError, EOFError, tarfile.TarError) as exc:
        # Keep npm responses, environment values and parser diagnostics out of CI logs.
        print(str(exc) if type(exc) in {ValueError, RegistryError} else "Could not read release input or run npm",
              file=sys.stderr)
        return 1
    print(f"Verified {NAME}@{version} on GitHub Packages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
