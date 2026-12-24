"""Convert an explicit local source manifest into private, review-only staging.

No discovery, downloads, source execution or publication. Declared rights are
recorded for a reviewer, never treated as an automatic license clearance.
"""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.parse import urlsplit

from import_record import ADAPTERS, convert, stage
from portable_record import MAX_BYTES, canonical, https_link, parse_json

MAX_ITEMS = 2000
MAX_TOTAL_BYTES = 64 * 1024 * 1024
DECISIONS = {"adapt", "original-ideas", "link-only", "hold"}


def local(root, relative):
    if not isinstance(relative, str) or "\\" in relative:
        raise ValueError("Expected a relative POSIX source path")
    pure = PurePosixPath(relative)
    if pure.is_absolute() or str(pure) != relative or any(p in (".", "..") for p in pure.parts):
        raise ValueError("Invalid relative source path")
    path = root / relative
    if path.resolve() != path or not path.is_file():
        raise ValueError("Expected a regular local source without symlinks")
    return path


def read_bounded(path, limit=MAX_BYTES):
    if path.stat().st_size > limit:
        raise ValueError("Source size limit exceeded")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Source size limit exceeded")
    return raw


def validate_manifest(doc):
    if not isinstance(doc, dict) or set(doc) != {"version", "items"} or type(doc["version"]) is not int or doc["version"] != 1:
        raise ValueError("Expected import manifest v1")
    rows = doc["items"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ITEMS:
        raise ValueError("Expected 1–2000 explicitly listed sources")
    seen = set()
    for row in rows:
        keys = {"path", "sha256", "adapter", "canonical_url", "revision", "license", "rights_decision", "rights_evidence"}
        if not isinstance(row, dict) or set(row) != keys or not all(isinstance(row[k], str) for k in keys):
            raise ValueError("Incomplete source identity or rights declaration")
        if (not re.fullmatch(r"[a-f0-9]{64}", row["sha256"])
                or not row["revision"].strip() or not row["license"].strip()):
            raise ValueError("A source digest, explicit revision and license decision are required")
        if row["adapter"] not in ADAPTERS or row["rights_decision"] not in DECISIONS:
            raise ValueError("Unknown adapter or rights decision")
        for key in ("canonical_url", "rights_evidence"):
            if not https_link(row[key]):
                raise ValueError("Expected HTTPS source and rights evidence links; they will not be fetched")
        identity = (row["canonical_url"], row["revision"], row["path"])
        if identity in seen:
            raise ValueError("Duplicate source entry")
        seen.add(identity)
    return rows


def _evidence_host(url):
    """Compare declared hostnames locally. A match says nothing about rights."""
    try:
        parts = urlsplit(url)
        if parts.username is not None or not parts.hostname or "\\" in parts.netloc:
            return None
        _ = parts.port
        return parts.hostname.encode("idna").decode("ascii").lower()
    except (UnicodeError, ValueError):
        return None


def duplicate_review(first, current):
    """Keep the first staged copy and flag distinct declarations on later rows."""
    result = {"status": "duplicate", "first_path": first["path"]}
    fields = ("adapter", "canonical_url", "revision", "license", "rights_evidence")
    differences = [key for key in fields if first[key] != current[key]]
    if differences:
        result["review_differences"] = differences
    if "rights_evidence" in differences:
        a = _evidence_host(first["rights_evidence"])
        b = _evidence_host(current["rights_evidence"])
        result["evidence_host_comparison"] = (
            "unknown" if not a or not b else "same" if a == b else "different"
        )
    return result


def run(manifest, root, staging):
    rows = validate_manifest(manifest)
    root = Path(root).absolute()
    if root.resolve() != root or not root.is_dir():
        raise ValueError("Source root must be a local directory without symlinks")
    results, used, digests = [], 0, {}
    for row in rows:
        item = {"path": row["path"], "source_sha256": row["sha256"], "canonical_url": row["canonical_url"]}
        if row["rights_decision"] in ("hold", "link-only"):
            results.append({**item, "status": "held", "reason": row["rights_decision"]})
            continue
        if row["rights_decision"] == "original-ideas":
            results.append({**item, "status": "held", "reason": "Write an independent exercise; this adapter does not establish permission to copy source expression."})
            continue
        try:
            source = local(root, row["path"])
            if used + source.stat().st_size > MAX_TOTAL_BYTES:
                raise ValueError("Batch byte limit exceeded")
            raw = read_bounded(source)
            used += len(raw)
            if hashlib.sha256(raw).hexdigest() != row["sha256"]:
                raise ValueError("Source digest mismatch")
            if row["sha256"] in digests:
                results.append({**item, **duplicate_review(digests[row["sha256"]], row)})
                continue
            report = convert(raw, row["adapter"])
            report["declared_rights"] = {key: row[key] for key in ("canonical_url", "revision", "license", "rights_decision", "rights_evidence")}
            report["manual_review"].append("Independently verify the manifest's declared rights and all third-party material. The declaration is not clearance.")
            parse_json(canonical(report))
            output = stage(report, staging)
            digests[row["sha256"]] = row
            results.append({**item, "status": "staged", "report": output.name,
                            "valid_envelope": report["validation"]["valid"], "losses": len(report["losses"]),
                            "catalog_admission": "not-run"})
        except (ValueError, OSError, KeyError, TypeError) as exc:
            results.append({**item, "status": "error", "reason": str(exc)})
    return {"version": 1, "manifest_sha256": hashlib.sha256(canonical(manifest).encode()).hexdigest(),
            "publication": "disabled", "total_source_bytes_read": used, "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--staging", type=Path, required=True)
    args = parser.parse_args()
    try:
        manifest_path = args.manifest.absolute()
        if manifest_path.resolve() != manifest_path or not manifest_path.is_file():
            raise ValueError("Expected a local manifest without symlinks")
        report = run(parse_json(read_bounded(manifest_path)), args.source_root, args.staging)
        sys.stdout.buffer.write((canonical(report) + "\n").encode())
        return 1 if any(row["status"] == "error" for row in report["results"]) else 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, "Batch import failed: " + str(exc) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
