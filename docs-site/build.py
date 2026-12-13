"""Build and verify the documentation in an isolated directory before copying it."""
import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urljoin, urlsplit

HERE = Path(__file__).resolve().parent
BASE = "https://docs.yople.org/"


class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.refs = []
        self.canonical = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in {"link", "a", "img", "script"}:
            if attributes.get("rel") == "canonical":
                self.canonical.append(attributes["href"])
            self.refs.extend(attributes[k] for k in ("href", "src") if k in attributes)


def verify(root):
    paths = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    docs = sorted(p.name for p in (HERE / "content").glob("*.md"))
    for name in docs:
        slug = "" if name == "index.md" else name[:-3] + "/"
        url = BASE + slug
        parsed = Links((root / slug / "index.html").read_text(encoding="utf-8"))
        if parsed.canonical != [url] or not any(urljoin(url, h) == BASE + name for h in parsed.refs):
            raise ValueError(f"Missing canonical or Markdown link on {url}")
        for ref in parsed.refs:
            target = urlsplit(urljoin(url, ref))
            if target.netloc != "docs.yople.org":
                continue
            path = target.path.removeprefix("/")
            if not path or path.endswith("/"):
                path += "index.html"
            if path not in paths:
                raise ValueError(f"Broken link from {url} to {ref}")
    for required in ["robots.txt", "llms.txt", "llms-full.txt", "sitemap.xml", *docs]:
        if required not in paths:
            raise ValueError(f"Missing {required}")
    search = json.loads((root / "search/search_index.json").read_bytes())
    if len(search["docs"]) < len(docs):
        raise ValueError("Incomplete search index")
    print(f"Verified {len(docs)} documentation pages, Markdown, search and internal links")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        site = Path(tmp) / "manual"
        env = dict(os.environ, SOURCE_DATE_EPOCH="1797120000", PYTHONDONTWRITEBYTECODE="1")
        subprocess.run(
            [sys.executable, "-m", "mkdocs", "build", "--strict", "--config-file",
             str(HERE / "mkdocs.yml"), "--site-dir", str(site)], env=env, check=True,
        )
        verify(site)
        shutil.copytree(site, args.output, dirs_exist_ok=True)
