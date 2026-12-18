"""Check the offline site notices and any local dist/ produced by the build."""

import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
LEGAL = ROOT / "static" / "legal"
DIST = ROOT / "dist"
PAGES = (
    "index.html",
    "privacy/index.html",
    "terms/index.html",
    "attribution/index.html",
)
NOTICES = {"NOTICE": "bernstein-addons", "NOTICE-org-kit": "bernstein-org-kit"}


class Page(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.elements = []
        self.paragraphs = []
        self._paragraph = None
        self.feed(file.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if tag == "p":
            self._paragraph = []
            self._paragraph_class = attrs.get("class")

    def handle_data(self, data):
        if self._paragraph is not None:
            self._paragraph.append(data)

    def handle_endtag(self, tag):
        if tag == "p" and self._paragraph is not None:
            text = " ".join("".join(self._paragraph).split())
            self.paragraphs.append((self._paragraph_class, text))
            self._paragraph = None


class LegalPages(unittest.TestCase):
    def test_local_links_and_navigation(self):
        for name in PAGES:
            file = LEGAL / name
            with self.subTest(page=name):
                elements = Page(file).elements
                self.assertEqual(sum(tag == "h1" for tag, _ in elements), 1)
                current = []
                targets = set()
                for tag, attrs in elements:
                    if tag not in {"a", "link"}:
                        continue
                    url = urlsplit(attrs["href"])
                    if tag == "a" and url.scheme in {"https", "mailto"}:
                        continue
                    if tag == "link" and attrs.get("rel") == "canonical":
                        expected = "https://yople.org/" + file.parent.name
                        self.assertEqual(attrs["href"], expected)
                        continue
                    self.assertFalse(
                        url.scheme or url.netloc or url.path.startswith("/")
                    )
                    path = (file.parent / url.path).resolve()
                    # The catalog and licensing files sit beside legal/ after packaging.
                    if path.parent == LEGAL.parent:
                        self.assertIn(path.name, {"index.html", "LICENSE", "ATTRIBUTION.md", *NOTICES})
                        if path.name == "ATTRIBUTION.md":
                            self.assertTrue((ROOT / path.name).is_file())
                    else:
                        self.assertIn(LEGAL, path.parents)
                        self.assertTrue(path.is_file(), path)
                    targets.add(path)
                    if attrs.get("aria-current") == "page":
                        current.append(path)
                self.assertEqual(current, [file])
                self.assertTrue({LEGAL / page for page in PAGES} <= targets)
                self.assertIn(LEGAL.parent / "index.html", targets)

    def test_no_runtime_dependencies(self):
        for name in PAGES:
            with self.subTest(page=name):
                elements = Page(LEGAL / name).elements
                for tag, attrs in elements:
                    self.assertNotIn(
                        tag, {"script", "iframe", "form", "object", "embed"}
                    )
                    self.assertNotIn("src", attrs)
                    self.assertFalse(any(key.startswith("on") for key in attrs))
                self.assertEqual(
                    [attrs.get("rel") for tag, attrs in elements if tag == "link"],
                    ["canonical", "stylesheet"],
                )
        css = (LEGAL / "legal.css").read_text(encoding="utf-8").lower()
        self.assertNotIn("@import", css)
        self.assertNotIn("url(", css)

    def test_remote_service_disclosure(self):
        for name in ("index.html", "privacy/index.html", "terms/index.html"):
            self.assertIn(
                "https://yople.org/mcp", (LEGAL / name).read_text(encoding="utf-8")
            )
        privacy = (LEGAL / "privacy/index.html").read_text(encoding="utf-8")
        for phrase in (
            "Cloudflare Worker",
            "GitHub Pages",
            "stateless",
            "local MCP adapter",
            "Do not send secrets",
        ):
            self.assertIn(phrase, privacy)

    def test_catalog_search_scope(self):
        privacy = Page(LEGAL / "privacy/index.html")
        leads = [text for style, text in privacy.paragraphs if style == "lead"]
        self.assertEqual(len(leads), 1)
        self.assertIn("catalog search box on yople.org", leads[0])
        self.assertIn("stays on your device", leads[0])
        self.assertIn("public MCP service", leads[0])

    def test_search_urls_and_site_preferences(self):
        privacy = Page(LEGAL / "privacy/index.html")
        menu = (ROOT / "src/components/LanguageMenu.astro").read_text(encoding="utf-8")
        self.assertIn("yople.language", menu)
        docs = (ROOT / "docs-site/mkdocs.yml").read_text(encoding="utf-8")
        self.assertIn("search.highlight", docs)
        for marker, phrases in (
            ("yople.language", ("local storage", "clear site data for yople.org")),
            (
                "/.__palette",
                ("first visit", "theme", "local storage", "clear site data for docs.yople.org"),
            ),
            (
                "/start/?h=workflow",
                ("docs.yople.org", "open a result", "matched terms", "Cloudflare", "browser history"),
            ),
            ("api.yople.org", ("keywords", "URL", "Cloudflare")),
        ):
            with self.subTest(marker=marker):
                matches = [text for _, text in privacy.paragraphs if marker in text and all(phrase in text for phrase in phrases)]
                self.assertEqual(len(matches), 1)
                for phrase in phrases:
                    self.assertIn(phrase, matches[0])

    def test_exchange_privacy(self):
        notice = (LEGAL / "privacy/index.html").read_text(encoding="utf-8")
        for phrase in ('id="exchange"', "private review queue", "full IP address",
                       "31-day", "seven days", "database recovery history", "receipt"):
            self.assertIn(phrase, notice)

    def test_playground_data_flow(self):
        privacy = (LEGAL / "privacy/index.html").read_text(encoding="utf-8")
        for phrase in ("API Playground", "local storage", "in memory", "Basic Auth username",
                       "authentication settings", "Running a request sends", "response bodies",
                       "does not proxy", "cannot recognize every secret", "CORS"):
            self.assertIn(phrase, privacy)

    def test_upstream_notices(self):
        page = (LEGAL / "attribution/index.html").read_text(encoding="utf-8")
        self.assertIn("../../LICENSE", page)
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("Version 2.0, January 2004", license_text)
        self.assertIn("END OF TERMS AND CONDITIONS", license_text)
        for filename, project in NOTICES.items():
            lines = (ROOT / filename).read_text(encoding="utf-8").splitlines()
            self.assertIn(project, lines)
            self.assertIn("Copyright 2026 Alex Chernysh", lines)
            self.assertIn(f'href="../../{filename}">{project}</a>', page)

    @unittest.skipUnless(
        (DIST / "index.html").is_file(), "Build the site to verify packaging"
    )
    def test_built_distribution(self):
        # The hosted build replaces the HTML in dist/ after sealing the offline ZIP.
        hosted = (DIST / "_astro").is_dir()
        with ZipFile(DIST / "yople.zip") as archive:
            for name in (*PAGES, "legal.css"):
                source = (LEGAL / name).read_bytes()
                self.assertEqual(archive.read(f"Yople/legal/{name}"), source)
                if not hosted or name == "legal.css":
                    self.assertEqual((DIST / "legal" / name).read_bytes(), source)
        for name in ("LICENSE", *NOTICES):
            self.assertEqual((DIST / name).read_bytes(), (ROOT / name).read_bytes())
        links = [
            attrs.get("href", "")
            for tag, attrs in Page(DIST / "index.html").elements
            if tag == "a"
        ]
        if hosted:
            self.assertIn("/privacy", links)
            self.assertEqual(
                Page(DIST / "legal/privacy/index.html").paragraphs,
                Page(LEGAL / "privacy/index.html").paragraphs,
            )
        else:
            self.assertTrue(
                any(link.removeprefix("./").startswith("legal/") for link in links)
            )


if __name__ == "__main__":
    unittest.main()
