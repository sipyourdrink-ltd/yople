"""Build the offline reader and its HTTP mirror from a single checked snapshot."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from discovery import build as discover
import library
import organizations
import agent_plugin
import portable
import community
import howto

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://yople.org/"
PUBLIC = (
    "catalog_mcp.py", "catalog_search.py", "smoke_mcp.py", "verify.py", "requirements-test.txt",
    "pilot-1.json", "pilot-2.json", "LICENSE", "NOTICE", "NOTICE-org-kit",
    "openapi.json", "ATTRIBUTION.md", "README.md",
    "portable_record.py", "export_record.py", "import_record.py", "import_batch.py", "source_adapters.py", "prompt_adapter.py", "requirements-import.txt", "howto_projection.py",
)
PUBLIC_PATHS = (
    "examples/portable/read.py", "examples/portable/read.mjs", "shared/portable.mjs",
    "src/lib/playground/generated/yople.ts", "docs/portable-clients.md", "docs/howto.md",
)


def embedded(value):
    data = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    return data.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")


def reader(out):
    index = json.loads((out / "index.json").read_bytes())

    def fetch(entry):
        return json.loads((out / entry["path"]).read_bytes())

    cards = [{**r, **fetch(r)} for r in index["workflows"]]
    answers = {r["id"]: fetch(r) for r in index["answers"]}
    if {r["id"] for r in cards} != answers.keys():
        raise ValueError("Missing or unexpected answer")
    schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "@id": BASE + "#website", "url": BASE, "name": "Yople",
         "description": "Your people. Human or otherwise.", "inLanguage": "en"},
        {"@type": "Dataset", "@id": BASE + "#catalog", "name": "Yople workflow library",
         "isPartOf": {"@id": BASE + "#website"}, "url": BASE,
         "description": "Open workflows, role descriptions and practice cases for people and agents.",
         "license": "https://www.apache.org/licenses/LICENSE-2.0",
         "distribution": [{"@type": "DataDownload", "contentUrl": BASE + name, "encodingFormat": mime}
                          for name, mime in (("index.json", "application/json"), ("yople.zip", "application/zip"))]}
    ]}
    template = (ROOT / "ui/index.html").read_text(encoding="utf8")
    scenarios = sum(len(card["scenarios"]) for card in cards)
    totals = f"{len(cards)} workflows, {len(index['roles'])} roles and {scenarios} scenarios"
    for name, value in (("ROOT", BASE), ("TOTALS", totals), ("SCHEMA", embedded(schema)),
                        ("CARDS", embedded(cards)), ("KEYS", embedded(answers))):
        template = template.replace("@@" + name + "@@", value)
    (out / "index.html").write_text(template, encoding="utf8")
    catalog = {"linkset": [{"anchor": BASE,
        "service-desc": [{"href": BASE + "openapi.json", "type": "application/json"}],
        "service-doc": [{"href": BASE + "agents", "type": "text/html"}]}]}
    (out / ".well-known").mkdir()
    for name in (".well-known/api-catalog", "api-catalog.json"):
        (out / name).write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf8")


def files(out):
    return sorted(p for p in out.rglob("*") if p.is_file())


def manifest(out):
    dest = out / "SHA256SUMS"
    dest.write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out).as_posix()}\n"
        for p in files(out) if p != dest), encoding="utf8")


def add_practice(out, collection):
    """Keep fictional inputs separate from keys in the browser and the archive."""
    source = ROOT / collection
    rows = library.read(ROOT / "data" / f"{collection}.json")
    if collection in ("fieldwork", "teamwork", "atlas", "community", "governance", "verification"):
        keys = library.read(source / "keys.json")
        library.require(keys.keys() == {row["id"] for row in rows}, f"Mismatched {collection} keys")
        library.require(all("answer" not in row for row in rows), f"Keep answers out of {collection} cards")
        rows = [dict(row, answer=keys[row["id"]]) for row in rows]
    library.extend(out, rows, collection=collection)
    inputs = library.read(source / "inputs.json")
    answers = library.read(source / "expected.json")
    ids = {row["id"] for row in rows}
    library.require(inputs.keys() == ids == answers.keys(), f"Mismatched {collection} records")
    dest = out / collection
    dest.mkdir()
    for name in ("inputs.json", "README.md"):
        shutil.copyfile(source / name, dest / name)
    if collection == "verification":
        shutil.copyfile(source / "stdio.json", dest / "stdio.json")
    if collection == "atlas":
        for name in ("sources.json", "stdio.json"):
            shutil.copyfile(source / name, dest / name)
    if collection == "community":
        for name in ("sources.json", "stdio.json", "composition.json"):
            shutil.copyfile(source / name, dest / name)
    for wid, cases in inputs.items():
        library.save(dest / f"{wid}.json", {"workflow": wid, "examples": cases})
    shutil.copyfile(source / "expected.json", out / "answers" / f"{collection}.json")


def build(out):
    for folder in ("data", "static"):
        src = ROOT / folder
        if any(p.is_symlink() for p in src.rglob("*")):
            raise ValueError(f"Link in {folder}")
        shutil.copytree(src, out, dirs_exist_ok=True, ignore=shutil.ignore_patterns("pilot.json", "practice.json", "fieldwork.json", "teamwork.json", "atlas.json", "community.json", "governance.json", "applied.json", "fieldguide.json", "studio.json", "workshop.json", "longform.json", "newsroom.json", "academic.json", "verification.json", "inspection.json", "methods.json"))
    pilots = library.read(ROOT / "data/pilot.json")
    library.extend(out, pilots)
    examples = json.loads((ROOT / "docs/pilot.md").read_text(encoding="utf8").split("```json\n")[1].split("```")[0])
    library.require([e["id"] for e in examples] == [p["id"] for p in pilots], "Mismatched controls")
    library.save(out / "answers/controls.json", examples)
    for collection in ("practice", "fieldwork", "teamwork", "atlas"):
        add_practice(out, collection)
    community.stage(out, ROOT / "community")
    add_practice(out, "community")
    add_practice(out, "governance")
    for group in ("applied", "fieldguide", "studio", "workshop", "longform", "newsroom", "academic"):
        if group == "newsroom":
            community.stage_newsroom(out, ROOT / group)
        elif group == "academic":
            community.stage_academic(out, ROOT / group)
        rows = library.read(ROOT / f"data/{group}.json")
        keys = library.read(ROOT / group / "keys.json")
        library.require(keys.keys() == {row["id"] for row in rows}, f"Mismatched {group} keys")
        library.require(all("answer" not in row for row in rows), f"Keep answers out of {group} cards")
        library.extend(out, [dict(row, answer=keys[row["id"]]) for row in rows], collection=group)
        (out / group).mkdir()
        shutil.copyfile(ROOT / group / "stdio.json", out / group / "stdio.json")
    add_practice(out, "verification")
    inspection = library.read(ROOT / "data/inspection.json")
    answers = library.read(ROOT / "inspection/keys.json")
    library.require(answers.keys() == {row["id"] for row in inspection}, "Incomplete inspection keys")
    library.require(all("answer" not in row for row in inspection), "Keep exercise answers separate")
    library.extend(out, [dict(row, answer=answers[row["id"]]) for row in inspection], collection="inspection")
    (out / "inspection").mkdir()
    shutil.copyfile(ROOT / "inspection/stdio.json", out / "inspection/stdio.json")
    methods = library.read(ROOT / "data/methods.json")
    answers = library.read(ROOT / "methods/keys.json")
    library.require(answers.keys() == {row["id"] for row in methods}, "Incomplete method keys")
    library.require(all("answer" not in row for row in methods), "Keep method answers separate")
    library.extend(out, [dict(row, answer=answers[row["id"]]) for row in methods], collection="methods")
    (out / "methods").mkdir()
    shutil.copyfile(ROOT / "methods/stdio.json", out / "methods/stdio.json")
    organizations.build(out)
    library.publish_library(out)
    portable.build(out)
    howto.build(out)
    for name in PUBLIC:
        shutil.copyfile(ROOT / name, out / name)
    for name in PUBLIC_PATHS:
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    (out / ".nojekyll").touch()
    subprocess.run([sys.executable, "-B", str(out / "verify.py")], check=True)
    reader(out)
    discover(out, BASE)
    agent_plugin.build(out)
    manifest(out)
    contents = files(out)
    with ZipFile(out / "yople.zip", "w") as archive:
        for p in contents:
            info = ZipInfo("Yople/" + p.relative_to(out).as_posix(), (2026, 12, 13, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, p.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    manifest(out)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        staged = Path(tmp) / "dist"
        build(staged)
        dest = ROOT / "dist"
        if dest.exists():
            dest.rename(Path(tmp) / "old")
        staged.rename(dest)
