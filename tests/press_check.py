"""Verify the hosted edition after npm run build, without touching source inputs."""
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
KIT = DIST / "press"
ASSETS = {"yople-wordmark.svg", "yople-wordmark.png", "yople-mark.svg", "yople-reversed.svg",
          "yople-en.md", "yople-ru.md", "yople-desktop.webp", "yople-mobile.webp"}
FILES = ASSETS | {"manifest.json", "SHA256SUMS"}


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.images = {}
        self.links = set()
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "img":
            self.images[data["src"]] = data
        if tag == "a":
            self.links.add(data["href"])
        assert tag not in {"audio", "video", "iframe"}


def check():
    kit = KIT / "yople-press-kit.zip"
    assert (KIT / (kit.name + ".sha256")).read_text() == sha256(kit.read_bytes()).hexdigest() + "  " + kit.name + "\n"
    assert set(p.name for p in KIT.iterdir()) == FILES | {"index.html", kit.name, kit.name + ".sha256"}
    manifest = json.loads((KIT / "manifest.json").read_bytes())
    assert set(manifest["files"]) == ASSETS
    lib = json.loads((DIST / "library.json").read_bytes())
    idx = json.loads((DIST / "index.json").read_bytes())
    counts = Counter(x["kind"] for x in lib["records"])
    counts.update(records=len(lib["records"]), scenarios=sum(len(x["scenarios"]) for x in idx["workflows"]))
    assert counts == manifest["counts"] and lib["snapshot"] == manifest["snapshot"]
    assert (KIT / "yople-mark.svg").read_bytes() == (DIST / "favicon.svg").read_bytes()
    body = (KIT / "index.html").read_text(encoding="utf-8")
    page = Page(body)
    assert {"#english", "#russian", "/press/" + kit.name, "mailto:" + manifest["contact"],
            manifest["links"]["ZIP"], manifest["links"]["GitHub"], "/agents"} <= page.links
    assert manifest["links"]["MCP"] in body
    assert "/press/" in Page((DIST / "index.html").read_text(encoding="utf-8")).links
    assert all("/press/" + name in page.links for name in ASSETS)
    for shot in manifest["screens"]["items"]:
        img = page.images["/press/" + shot["name"]]
        assert img["alt"] == shot["en"] and shot["ru"] in body
        raw = (KIT / shot["name"]).read_bytes()
        assert raw[:4] == b"RIFF" and raw[8:16] == b"WEBPVP8L" and raw[20] == 47
        dims = int.from_bytes(raw[21:25], "little")
        assert ((dims & 16383)+1, ((dims >> 14) & 16383)+1) == (shot["width"], shot["height"])
    texts = [body]
    with ZipFile(kit) as z:
        assert len(z.namelist()) == len(FILES) and set(z.namelist()) == FILES
        assert not z.testzip()
        expected = []
        for name in sorted(FILES):
            content = z.read(name)
            assert content == (KIT / name).read_bytes()
            if name.endswith((".md", ".json", ".svg")):
                texts.append(content.decode())
            if name.endswith(".svg"):
                for element in ET.fromstring(content).iter():
                    assert element.tag.split("}")[-1] not in {"script", "image", "foreignObject"}
                    for key, value in element.attrib.items():
                        assert not key.startswith("on")
                        if key.endswith("href"):
                            assert value.startswith("#")
            digest = sha256(content).hexdigest()
            if name != "SHA256SUMS":
                expected.append(f"{digest}  {name}\n")
            if name in ASSETS:
                assert manifest["files"][name] == {"bytes": len(content), "sha256": digest}
            if name.endswith(".md"):
                assert manifest["snapshot"].encode() in content
        assert z.read("SHA256SUMS").decode() == "".join(expected)
    assert not re.search(r"\.mp3|/workspace/|private review|editorial.drafts|pronunciation|произношени|libfile_", "\n".join(texts), re.I)
    with ZipFile(DIST / "yople.zip") as product:
        assert not any("/press/" in name for name in product.namelist())
    print("PASS public press files, hashes, source counts, EN/RU, images and separate product ZIP")


if __name__ == "__main__":
    check()
