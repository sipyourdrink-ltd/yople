"""Assemble the website press kit only from reviewed sources, after the offline ZIP."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "press"
DIST = ROOT / "dist"
KIT = DIST / "press"
ZIP = "yople-press-kit.zip"
SITE = "https://yople.org/"
ASSETS = ("yople-desktop.webp", "yople-mobile.webp", "yople-wordmark.svg", "yople-wordmark.png")


def load(path):
    return json.loads(path.read_bytes())


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def inverse_mark():
    # The reversed mark and its background are the existing social card's left panel.
    svg = (ROOT / "ui/social.svg").read_text(encoding="utf-8")
    background = re.search(r'<path fill="#A05A41" d="M0 0H288V630H0Z"/>', svg)
    mark = re.search(r'<g fill="#fff" transform="translate\(54 225\) scale\(5\)">.*?</g>', svg, re.S)
    if not background or not mark:
        raise ValueError("Review the updated social card before exporting the mark")
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="432" height="432" '
            'viewBox="36 207 216 216" role="img" aria-label="Yople">\n'
            + background[0] + "\n" + mark[0] + "\n</svg>\n").encode()


def facts():
    library = load(DIST / "library.json")
    index = load(DIST / "index.json")
    server = load(ROOT / "server.json")
    counts = Counter(row["kind"] for row in library["records"])
    if counts["workflow"] != len(index["workflows"]):
        raise ValueError("Index and library disagree")
    counts["records"] = len(library["records"])
    counts["scenarios"] = sum(len(w["scenarios"]) for w in index["workflows"])
    notes = (DIST / "legal/index.html").read_text(encoding="utf-8")
    emails = set(re.findall(r'href="mailto:([^"?]+)"', notes))
    if len(emails) != 1:
        raise ValueError("Check the studio contact in the site notices")
    return {
        "snapshot": library["snapshot"], "counts": dict(counts), "contact": emails.pop(),
        "mcp_version": server["version"],
        "links": {
            "Yople": SITE, "GitHub": server["repository"]["url"],
            "ZIP": SITE + "yople.zip", "MCP": server["remotes"][0]["url"],
            "API": "https://api.yople.org/", "Docs": "https://docs.yople.org/",
            "Harvest Network": SITE + "graphs/harvest-network",
            "Identifier Roundtrip Loss": SITE + "workflows/identifier-roundtrip-loss",
            "Catalog": SITE + "library.json", "Index": SITE + "index.json",
            "Credits": SITE + "attribution", "Studio": "https://sipyourdrink.ltd/",
        },
        "screens": load(SOURCE / "screens.json"),
    }


def notes(lang, copy, info):
    labels = {
        "en": ["Records", "Workflows", "Scenarios", "Companies", "Graphs", "Roles", "SOPs", "Enterprises"],
        "ru": ["Записи", "Процессы", "Сценарии", "Компании", "Графы", "Роли", "Регламенты", "Объединения"],
    }
    fields = ["records", "workflow", "scenarios", "company", "graph", "role", "sop", "enterprise"]
    lines = ["# " + copy["title"], "", copy["summary"], "", copy["description"], "",
             copy["example"], "", copy["scope"], "", "## " + ("Facts" if lang == "en" else "Факты"), ""]
    lines.extend(f"- {label} · {info['counts'][key]}" for label, key in zip(labels[lang], fields))
    lines.extend([f"- MCP · {info['mcp_version']}", "", "Snapshot · " + info["snapshot"], ""])
    lines.extend(f"- [{key}]({url})" for key, url in info["links"].items())
    lines.extend(["", "## " + ("Screenshots" if lang == "en" else "Снимки экрана"), ""])
    for screen in info["screens"]["items"]:
        lines.append(f"- [{screen['name']}]({screen['source']}) · {screen[lang]}")
    lines.extend(["", copy["rights"], "", "Sip Your Drink · " + info["contact"], ""])
    return "\n".join(lines).encode()


def build():
    assets = {name: (SOURCE / "assets" / name).read_bytes() for name in ASSETS}
    assets["yople-mark.svg"] = (DIST / "favicon.svg").read_bytes()
    assets["yople-reversed.svg"] = inverse_mark()
    info = facts()
    for lang, copy in load(SOURCE / "copy.json").items():
        if lang not in ("en", "ru"):
            raise ValueError("Unexpected language")
        assets[f"yople-{lang}.md"] = notes(lang, copy, info)
    info["files"] = {name: {"bytes": len(data), "sha256": checksum(data)} for name, data in assets.items()}
    assets["manifest.json"] = encode(info)
    assets["SHA256SUMS"] = "".join(f"{checksum(data)}  {name}\n" for name, data in sorted(assets.items())).encode()
    KIT.mkdir(exist_ok=False)
    with ZipFile(KIT / ZIP, "w") as archive:
        for name, data in sorted(assets.items()):
            (KIT / name).write_bytes(data)
            entry = ZipInfo(name, (2026, 12, 13, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    digest = checksum((KIT / ZIP).read_bytes())
    (KIT / (ZIP + ".sha256")).write_text(f"{digest}  {ZIP}\n", encoding="utf-8")
    print(f"Press kit · {len(assets)} files · {digest}")


if __name__ == "__main__":
    build()
