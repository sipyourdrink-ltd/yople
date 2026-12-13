"""Keep human navigation, JSON, canonical URLs and assistant guides in sync."""

import json
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from scripts.discovery import build, page

DIST = Path(__file__).resolve().parents[1] / "dist"


class Elements(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class DiscoveryTests(unittest.TestCase):
    def test_untrusted_title_cannot_end_json_ld(self):
        title = '</script><img src=x onerror="alert(1)">'
        html = page("https://example.org/yople/", [(title, "workflows/example.html")],
                    "workflows/example.json", title, "")
        tags = Elements(html).tags
        self.assertEqual([a["src"] for t, a in tags if t == "img"], ["../favicon.svg"])
        self.assertEqual(html.count("</script>"), 1)
        graph = json.loads(html.split('application/ld+json">')[1].split("</script>")[0])
        self.assertEqual(graph["@graph"][1]["name"], title)

    def test_bad_canonicals_rejected_before_writing(self):
        for url in ("https://user:password@example.org", "https://example.org/../",
                    "https://example.org/?preview", "https://example.org/\nUser-agent:*"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                build(DIST, url)

    @unittest.skipUnless((DIST / "index.json").exists(), "Build dist first")
    def test_generated_catalogue(self):
        index = json.loads((DIST / "index.json").read_bytes())
        pages = [DIST / "departments/index.html"]
        for kind in ("departments", "workflows"):
            pages += [(DIST / entry["path"]).with_suffix(".html") for entry in index[kind]]
        sitemap = ET.parse(DIST / "sitemap.xml")
        locations = [loc.text for loc in sitemap.findall(".//{*}loc")]
        self.assertEqual(len(locations), len(set(locations)))
        root = locations[0]
        self.assertIn(f"Sitemap: {root}sitemap.xml", (DIST / "robots.txt").read_text())
        self.assertIn(f"Entity-ID: {root}#website", (DIST / "ai.txt").read_text())
        full = (DIST / "llms-full.txt").read_text(encoding="utf-8")
        guide = (DIST / "llms.txt").read_text(encoding="utf-8")
        for text in (full, guide):
            self.assertIn(f"({root}mcp)", text)
            self.assertIn(f"({root}agents.html)", text)
        urls = {root, root + "agents.html"}
        for path in pages:
            with self.subTest(page=path.name):
                html = path.read_text(encoding="utf-8")
                tags = Elements(html).tags
                self.assertEqual(sum(t == "h1" for t, _ in tags), 1)
                self.assertEqual([a.get("type") for t, a in tags if t == "script"], ["application/ld+json"])
                canonical, = (a["href"] for _, a in tags if a.get("rel") == "canonical")
                urls.add(canonical)
                graph = json.loads(html.split('application/ld+json">')[1].split("</script>")[0])
                self.assertEqual(graph["@graph"][1]["url"], canonical)
                self.assertEqual(graph["@graph"][0]["@id"], root + "#website")
                self.assertEqual([a["content"] for _, a in tags if a.get("property") == "og:url"], [canonical])
                for _, attrs in tags:
                    url = urlsplit(attrs.get("href") or attrs.get("src") or "")
                    if url.path and not url.scheme:
                        target = (path.parent / url.path).resolve()
                        self.assertTrue(target.is_relative_to(DIST) and target.is_file(), target)
                if path.parent.name == "workflows":
                    self.assertIn(canonical, full)
                    self.assertIn(f'../index.html#{path.stem}"', html)
                    answer = json.loads((DIST / "answers" / f"{path.stem}.json").read_bytes())
                    for field in ("gap", "check"):
                        self.assertNotIn(answer[field], full)
                        self.assertNotIn(answer[field], html)
                else:
                    self.assertIn(canonical, guide)
        self.assertEqual(urls, set(locations))
