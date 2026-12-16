"""Publish plain Markdown alongside each page, including under Read the Docs."""
from pathlib import Path
import re

BASE = "https://docs.yople.org/"


def on_post_build(config):
    root = Path(config.site_dir)
    source = Path(config.docs_dir)
    shared = Path(__file__).resolve().parents[1] / "shared"
    for script in ("usage-client.js", "usage-policy.js"):
        (root / "assets" / script).write_bytes((shared / script).read_bytes())
    links = ["# Yople documentation", "",
             "> Public reference material for local drafts and human review.", "",
             "- [Library](https://yople.org/library.json)",
             "- [API](https://api.yople.org/openapi.json)",
             "- [MCP](https://yople.org/mcp)", ""]
    full = []
    for path in sorted(source.glob("*.md"), key=lambda p: (p.name != "index.md", p.name)):
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].removeprefix("# ")
        text = re.sub(r"\(([-a-z]+\.md)\)", r"(" + BASE + r"\1)", text)
        text = re.sub(r"\{\.md-button[^}]*\}", "", text)
        (root / path.name).write_text(text, encoding="utf-8")
        links.append(f"- [{title}]({BASE}{path.name})")
        full.append(text)
    (root / "llms.txt").write_text("\n".join(links) + "\n", encoding="utf-8")
    (root / "llms-full.txt").write_text("\n\n".join(full), encoding="utf-8")
    (root / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    # MkDocs generates a gzip copy with the build time. The edge handles compression.
    (root / "sitemap.xml.gz").unlink(missing_ok=True)
    sitemap = root / "sitemap.xml"
    if sitemap.exists():
        xml = re.sub(r"[ \t]*<lastmod>[^<]+</lastmod>\n?", "", sitemap.read_text(encoding="utf-8"))
        sitemap.write_text(xml, encoding="utf-8")
