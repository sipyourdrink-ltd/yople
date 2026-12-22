"""Check the entire local distribution before upload. Uses only the standard library."""

import argparse
import hashlib
import json
from pathlib import Path

if __package__:
    from . import catalog_parts
else:
    import catalog_parts

REQUIRED = {
    "index.html",
    "index.json",
    "library.json",
    "openapi.json",
    "catalog_mcp.py",
    "verify.py",
    "LICENSE",
}
MCP_RECORD_DIRS = {"companies", "enterprises", "graphs", "roles", "sops", "workflows"}


def mcp_size_limit(relative: Path, partitioned=False) -> int | None:
    """Mirror the origin fetch limits in edge/worker.mjs. Only Astro emits the summary."""
    if relative.as_posix() == catalog_parts.MANIFEST:
        return catalog_parts.ROOT_LIMIT
    if relative.parent.as_posix() == "summaries/parts":
        return catalog_parts.LIMIT
    if partitioned and relative.as_posix() in ("summaries/catalog.search.json", "index.json", "library.json"):
        return None  # Bulk downloads and local readers only
    if relative.as_posix() == "summaries/catalog.search.json":
        return 1572864
    if relative.as_posix() == "index.json":
        return 1048576
    if relative.as_posix() == "library.json":
        return 524288
    if relative.suffix == ".json" and relative.parent.as_posix() in MCP_RECORD_DIRS:
        return 131072
    return None


def verify(root: Path) -> str:
    """Bind each packaged file to exactly one manifest line. Return the manifest digest."""
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Expected a distribution directory")
    partitioned = (root / catalog_parts.MANIFEST).is_file()
    portable = (root / "exports/v1/parts.json").is_file()
    offline = portable and not (root / "summaries/catalog.search.json").exists() and not (root / "_astro").exists()
    actual = {}
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        name = relative.as_posix()
        if path.is_symlink():
            raise ValueError(f"Links are not distributable: {name}")
        for i, part in enumerate(relative.parts):
            if part.startswith(".") and not (
                (i == 0 and part == ".well-known") or name == ".nojekyll"
            ):
                raise ValueError(f"Unexpected hidden path: {name}")
        if path.is_dir():
            continue
        if not path.is_file() or any(c in name for c in "\n\r\\"):
            raise ValueError(f"Unsupported archive entry: {name!r}")
        if limit := mcp_size_limit(relative, partitioned or offline):
            size = path.stat().st_size
            if size > limit:
                raise ValueError(f"{name} is {size} bytes, above the hosted MCP limit of {limit}")
        if name != "SHA256SUMS":
            actual[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    if missing := REQUIRED - actual.keys():
        raise ValueError(f"Missing distribution files: {sorted(missing)}")

    if portable:
        catalog_parts.verify_exports(root)
    elif (root / "exports/v1/parts").exists() or partitioned:
        raise ValueError("Missing portable export manifest")
    if partitioned:
        catalog_parts.verify(root)
    elif (root / "summaries/parts").exists() or (root / "summaries/catalog.search.json").is_file() and (root / "_astro").is_dir():
        raise ValueError("Missing catalog parts")
    sums = (root / "SHA256SUMS").read_bytes()
    expected = {}
    for line in sums.decode("utf-8").splitlines():
        digest, _, name = line.partition("  ")
        if not name or name in expected:
            raise ValueError(f"Invalid or duplicate checksum entry: {name!r}")
        expected[name] = digest
    if extras := expected.keys() ^ actual.keys():
        raise ValueError(f"Manifest and archive disagree: {sorted(extras)}")
    for name, digest in actual.items():
        if expected[name] != digest:
            raise ValueError(f"Checksum mismatch: {name}")

    api = json.loads((root / "openapi.json").read_bytes())
    if not api["paths"] or any(
        "get" not in route
        or route.keys() - {"get", "parameters", "summary", "description", "servers"}
        for route in api["paths"].values()
    ):
        raise ValueError("Expected read-only OpenAPI routes")
    return hashlib.sha256(sums).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("dist"))
    print(verify(parser.parse_args().directory))
