"""Check the effective language of text in the offline, no-JavaScript pages."""

import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from zipfile import ZipFile


class TextLanguages(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.stack = []
        self.text = []
        self.links = {}
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.links[attrs["href"]] = attrs.get("hreflang")
        if tag not in {"img", "link", "meta"}:
            parent = self.stack[-1][1] if self.stack else None
            self.stack.append((tag, attrs.get("lang", parent)))

    def handle_endtag(self, tag):
        self.stack.pop()

    def handle_data(self, data):
        if self.stack and data.strip():
            self.text.append((*self.stack[-1], data.strip()))


class OfflineContentLanguages(unittest.TestCase):
    def test_translated_and_legacy_workflows_in_the_archive(self):
        with ZipFile(Path(__file__).resolve().parents[1] / "dist/yople.zip") as archive:
            def read(path):
                return archive.read("Yople/" + path).decode("utf-8")

            for wid, locale in (("kit-return-readiness", "ru"), ("kit-handoff-review", "zh-Hans"),
                                ("trace-historical-window", "ru"),
                                ("seed-to-news-draft", "en")):
                with self.subTest(workflow=wid):
                    card = json.loads(read(f"workflows/{wid}.json"))
                    scenario = card["scenarios"][0]
                    directory = TextLanguages(read(f"departments/{scenario['department']}.html"))
                    self.assertIn(("a", locale, scenario["title"]), directory.text)
                    self.assertEqual(directory.links[f"../workflows/{wid}.html"], locale)
                    page = TextLanguages(read(f"workflows/{wid}.html"))
                    self.assertIn(("h1", locale, scenario["title"]), page.text)
                    for text in card["brief"].values():
                        self.assertIn(("dd", locale, text), page.text)
                    for step in card["stages"]:
                        self.assertIn(("p", locale, step["instruction"]), page.text)
                    self.assertIn(("p", locale, card["case"]), page.text)
                    self.assertIn(("dt", "en", "Stop if"), page.text)
                    self.assertIn(("h2", "en", "Try a fictional case"), page.text)
                    self.assertIn(("a", "en", "Open answer key (JSON)"), page.text)
                    self.assertEqual(page.links[f"../answers/{wid}.json"], locale)
                    schema, = (text for tag, _, text in page.text if tag == "script")
                    self.assertEqual(json.loads(schema)["@graph"][1]["inLanguage"], locale)
