"""Package the verified public Yople catalog as a data-only npm tarball."""

import gzip
import hashlib
import io
import json
import os
import re
import tarfile
import tempfile
from pathlib import Path


NAME = "@sipyourdrink-ltd/yople"
REGISTRY = "https://npm.pkg.github.com"
ATTRIBUTION = ("LICENSE", "NOTICE", "NOTICE-org-kit", "ATTRIBUTION.md")
RECORD_DIRECTORIES = {
    "company": "companies",
    "enterprise": "enterprises",
    "graph": "graphs",
    "role": "roles",
    "sop": "sops",
    "workflow": "workflows",
}


def read_regular(root, name):
    path = root
    for part in name.split("/"):
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Symbolic link in distribution path: {name}")
    if not path.is_file():
        raise ValueError(f"Missing or non-regular distribution file: {name}")
    return path.read_bytes()


def public_files(dist):
    if dist.is_symlink() or not dist.is_dir():
        raise ValueError("Expected a distribution directory")
    checksums = {}
    for line in read_regular(dist, "SHA256SUMS").decode("utf-8").splitlines():
        digest, _, name = line.partition("  ")
        if not name or name in checksums or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError(f"Invalid distribution checksum entry: {name!r}")
        checksums[name] = digest

    def verified(name):
        data = read_regular(dist, name)
        if hashlib.sha256(data).hexdigest() != checksums.get(name):
            raise ValueError(f"Distribution checksum mismatch: {name}")
        return data

    files = {name: verified(name) for name in ("library.json", *ATTRIBUTION)}
    catalog = json.loads(files["library.json"])
    if not isinstance(catalog, dict) or catalog.get("version") != 1 or catalog.get("mode") != "reference-only":
        raise ValueError("Expected a version 1 reference-only catalog")
    records = catalog.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("Expected a nonempty catalog records list")
    # Match the canonical snapshot digest produced by library.publish_library.
    canonical = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if hashlib.sha256(canonical).hexdigest() != catalog.get("snapshot"):
        raise ValueError("Catalog snapshot digest mismatch")

    seen = set()
    for row in records:
        if not isinstance(row, dict):
            raise ValueError("Invalid catalog record")
        kind, record_id, name = row.get("kind"), row.get("id"), row.get("path")
        directory = RECORD_DIRECTORIES.get(kind) if isinstance(kind, str) else None
        if not directory or not isinstance(record_id, str) or not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", record_id):
            raise ValueError(f"Invalid catalog record kind or ID: {kind!r}/{record_id!r}")
        if name != f"{directory}/{record_id}.json" or re.fullmatch(r"(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])", record_id):
            raise ValueError(f"Unsafe catalog record path: {name!r}")
        if name.lower() in seen:
            raise ValueError(f"Duplicate catalog record path: {name}")
        seen.add(name.lower())
        data = verified(name)
        if row.get("sha256") != checksums[name]:
            raise ValueError(f"Catalog record checksum mismatch: {name}")
        if not isinstance(json.loads(data), dict):
            raise ValueError(f"Expected a JSON record object: {name}")
        files[name] = data
    return files


def build_package(dist: Path, target: Path, version: str) -> None:
    """Write a deterministic npm tarball from the verified distribution."""
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version):
        raise ValueError(f"Expected a stable release version: {version!r}")
    files = public_files(dist)
    metadata = {
        "name": NAME,
        "version": version,
        "description": "Yople's public workflow and organization catalog as JSON data",
        "license": "Apache-2.0",
        "homepage": "https://yople.org/",
        "repository": {"type": "git", "url": "git+https://github.com/sipyourdrink-ltd/yople.git"},
        "publishConfig": {"registry": REGISTRY},
    }
    files["package.json"] = (json.dumps(metadata, indent=2, sort_keys=True) + "\n").encode("utf-8")
    files["README.md"] = f"""# Yople catalog

This package contains the public Yople catalog as reference-only JSON. Configure
the scope in your project's `.npmrc` to use GitHub Packages.

```ini
@sipyourdrink-ltd:registry={REGISTRY}
```

```sh
npm install {NAME}@{version}
```

```js
const library = require('{NAME}/library.json');
const entry = library.records[0];
const record = require(`{NAME}/${{entry.path}}`);
```

Each `entry.path` is a path relative to the package root. Records are in
`companies/`, `enterprises/`, `graphs/`, `roles/`, `sops/` and `workflows/`.
Use `entry.sha256` to check the indicated JSON bytes. `library.snapshot`
identifies the catalog revision shared with [yople.org](https://yople.org/).

See [LICENSE](LICENSE), [NOTICE](NOTICE), [NOTICE-org-kit](NOTICE-org-kit) and
[ATTRIBUTION.md](ATTRIBUTION.md) for licensing and sources. The attribution
document describes the full public Yople distribution.
""".encode("utf-8")

    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temp:
        staged = Path(temp.name)
        try:
            with gzip.GzipFile(filename="", mode="wb", fileobj=temp, mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as archive:
                    for name, data in sorted(files.items()):
                        entry = tarfile.TarInfo(f"package/{name}")
                        entry.mode = 0o644
                        entry.size = len(data)
                        archive.addfile(entry, io.BytesIO(data))
            temp.close()
            os.replace(staged, target)
        finally:
            staged.unlink(missing_ok=True)
