"""Check and package Yople's read-only Agent Plugins bundle using only stdlib."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "yople-agent-plugin.zip"
SKILL = "skills/yople/SKILL.md"
ATTRIBUTION = ("LICENSE", "NOTICE", "NOTICE-org-kit", "ATTRIBUTION.md")
FILES = frozenset(("plugin.json", "mcp.json", SKILL, "catalog-snapshot.json", *ATTRIBUTION))
SCHEMA_BASE = "https://agent-plugins.org/schemas/1.0.0/"
SCHEMAS = {
    "plugin": "0a4aad95ce337878ad38802ebf0daa3fde76abe3f65400c86bcbb1ec0b3ab883",
    "mcp": "6539175bfcdf43085855183e86da40ea94b166547a72b47ae9a0a390516d3acb",
}
STAMP = (2026, 12, 13, 0, 0, 0)
MODE = stat.S_IFREG | 0o644


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_path(root, name):
    """Accept only a contained, regular path; never follow package symlinks."""
    parts = PurePosixPath(name).parts
    require(parts and not name.startswith("/") and "\\" not in name
            and all(part not in (".", "..") for part in parts), "Unsafe plugin path")
    require(root.is_dir() and not root.is_symlink(), "Expected a regular source directory")
    path = root
    for part in parts:
        path /= part
        require(not path.is_symlink(), "Symbolic link in plugin path: " + name)
    return path


def read_regular(root, name):
    path = safe_path(root, name)
    require(path.is_file(), "Missing regular file: " + name)
    return path.read_bytes()


def decode(data):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, "Duplicate JSON key")
            value[key] = item
        return value

    def invalid_constant(_):
        raise ValueError("Non-JSON number")

    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid_constant)


def check_skill(data):
    text = data.decode("utf-8")
    require(re.match(r"\A---\nname: yople\ndescription: [^\n]{1,1024}\n---\n\n", text)
            and len(text.split("\n---\n", 1)[1].strip()) > 0, "Invalid Yople skill frontmatter")


def source_files(source=ROOT):
    """Enforce this package's exact contract, not a general schema evaluator."""
    for name, expected in SCHEMAS.items():
        raw = read_regular(source, f"plugins/agent-plugins/schemas/1.0.0/{name}.schema.json")
        require(digest(raw) == expected, "Pinned schema changed: " + name)

    files = {name: read_regular(source, name) for name in ("plugin.json", "mcp.json", SKILL, *ATTRIBUTION)}
    plugin = decode(files["plugin.json"])
    package = decode(read_regular(source, "package.json"))
    expected = {
        "$schema": SCHEMA_BASE + "plugin.schema.json",
        "name": "yople",
        "homepage": "https://yople.org/",
        "repository": "https://github.com/sipyourdrink-ltd/yople",
        "license": "Apache-2.0",
        "keywords": ["workflows", "catalog", "read-only", "mcp"],
    }
    require(isinstance(plugin, dict) and set(plugin) == set(expected) | {"version", "description"},
            "Unexpected plugin manifest fields")
    require(all(plugin[key] == value for key, value in expected.items()), "Plugin identity differs")
    version = plugin["version"]
    require(isinstance(version, str) and re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version),
            "Expected a stable plugin version")
    require(isinstance(package, dict) and package.get("private") is True
            and package.get("version") == version, "Plugin and private app version differ")
    require(isinstance(plugin["description"], str) and 1 <= len(plugin["description"].strip()) <= 1024,
            "Invalid plugin description")
    require(decode(files["mcp.json"]) == {
        "$schema": SCHEMA_BASE + "mcp.schema.json",
        "mcpServers": {"yople": {"type": "streamable-http", "url": "https://yople.org/mcp"}},
    }, "Expected one keyless Yople Streamable HTTP server without headers")
    canonical = read_regular(source, "static/SKILL.md")
    check_skill(canonical)
    require(files[SKILL] == canonical, "Generated skill differs; run scripts/agent_plugin.py --sync-skill")
    require(all(files[name].strip() for name in ATTRIBUTION), "Empty attribution file")
    return files, version


def sync_skill(source=ROOT):
    """Explicitly refresh the checked-in mirror; builds only check it."""
    data = read_regular(source, "static/SKILL.md")
    check_skill(data)
    target = safe_path(source, SKILL)
    require(not target.exists() or target.is_file(), "Skill mirror is not a regular file")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def expected_files(source, version, snapshot):
    files, actual_version = source_files(source)
    require(actual_version == version, "Unexpected plugin version")
    require(isinstance(snapshot, str) and re.fullmatch(r"[0-9a-f]{64}", snapshot), "Invalid catalog snapshot")
    receipt = {
        "format": "yople-catalog-snapshot-1",
        "mode": "reference-only",
        "plugin_version": version,
        "catalog_url": "https://yople.org/library.json",
        "snapshot": snapshot,
    }
    files["catalog-snapshot.json"] = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return files


def verify_archive(path, expected_version, expected_snapshot, *, source=ROOT):
    """Check exact source bytes and receipt before release copying or install."""
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "Expected a regular plugin archive")
    files = expected_files(source, expected_version, expected_snapshot)
    with ZipFile(path) as archive:
        entries = archive.infolist()
        require(len(entries) == len(FILES) and {item.filename for item in entries} == FILES,
                "Plugin archive file set differs")
        for entry in entries:
            require(entry.create_system == 3 and entry.external_attr >> 16 == MODE
                    and not entry.is_dir(), "Plugin archive contains a non-regular file")
            expected = files[entry.filename]
            require(entry.file_size == len(expected), "Plugin archive size differs: " + entry.filename)
            require(archive.read(entry) == expected, "Plugin archive content differs: " + entry.filename)
    return {"artifact": path.name, "version": expected_version, "snapshot": expected_snapshot,
            "sha256": digest(path.read_bytes())}


def build(out, *, source=ROOT):
    """Generate the flat plugin ZIP before scripts.build seals the offline ZIP."""
    out = Path(out)
    catalog = decode(read_regular(out, "library.json"))
    require(isinstance(catalog, dict) and catalog.get("version") == 1
            and catalog.get("mode") == "reference-only", "Expected the reference-only catalog")
    records = catalog.get("records")
    require(isinstance(records, list) and records, "Expected nonempty catalog records")
    canonical = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    snapshot = catalog.get("snapshot")
    require(snapshot == digest(canonical), "Catalog snapshot digest mismatch")
    _, version = source_files(source)
    files = expected_files(source, version, snapshot)
    target = safe_path(out, ARCHIVE)
    require(not target.exists() or target.is_file(), "Plugin archive target is not a regular file")
    with tempfile.NamedTemporaryFile(dir=out, prefix="agent-plugin-", delete=False) as temporary:
        staged = Path(temporary.name)
    try:
        with ZipFile(staged, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
            for name, data in sorted(files.items()):
                entry = ZipInfo(name, STAMP)
                entry.create_system = 3
                entry.external_attr = MODE << 16
                entry.compress_type = ZIP_DEFLATED
                archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        metadata = verify_archive(staged, version, snapshot, source=source)
        os.replace(staged, target)
        return {**metadata, "artifact": ARCHIVE}
    finally:
        staged.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--sync-skill", action="store_true", help="Update the checked-in skill mirror")
    action.add_argument("--check", action="store_true", help="Check source manifests and skill without writing")
    parser.add_argument("distribution", type=Path, nargs="?", default=Path("dist"))
    args = parser.parse_args()
    if args.sync_skill:
        sync_skill()
        print("Updated " + SKILL + " from static/SKILL.md")
    elif args.check:
        _, version = source_files()
        print("Checked Yople Agent Plugins package " + version)
    else:
        print(json.dumps(build(args.distribution), sort_keys=True))


if __name__ == "__main__":
    main()
