"""Verify localized footer links against a local production build; no external traffic.

Run after npm run build using the repository's Playwright runtime.
SCREENSHOTS optionally retains the four localized mobile footers.
"""
import json
import os
from pathlib import Path
import subprocess
import unittest

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DESTINATIONS = ["https://bernstein.run/", "https://www.roplu.com/infrastructure/"]
LOCALES = {"en": "", "ru": "/ru", "zh-Hans": "/zh-hans", "hi": "/hi"}
WIDTHS = (320, 375, 768, 1280)


def stop(process):
    process.terminate()
    process.wait(timeout=5)
    process.stdout.close()


class EcosystemFooters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preview = subprocess.Popen(["node", "scripts/preview.mjs"], cwd=ROOT,
                                   env={**os.environ, "PORT": "0"}, stdout=subprocess.PIPE, text=True)
        cls.addClassCleanup(stop, preview)
        cls.site = preview.stdout.readline().strip().removeprefix("Preview ")
        if not cls.site.startswith("http://127.0.0.1:"):
            raise RuntimeError("Local preview did not start")
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        cls.addClassCleanup(cls.browser.close)

    def test_localized_links_wrap_and_remain_accessible_with_and_without_scripts(self):
        for scripting in (True, False):
            context = self.browser.new_context(java_script_enabled=scripting,
                viewport={"width": 320, "height": 900}, color_scheme="dark" if scripting else "light",
                reduced_motion="reduce", service_workers="block", has_touch=True)
            self.addCleanup(context.close)
            external = []

            def route(request):
                if request.request.url.startswith(self.site + "/"):
                    request.continue_()
                else:
                    external.append(request.request.url)
                    request.abort()

            context.route("**/*", route)
            page = context.new_page()
            for lang, prefix in LOCALES.items():
                labels = json.loads((ROOT / "src/i18n" / (lang + ".json")).read_text())["ecosystem"]
                for suffix in ("/", "/agents", "/playground"):
                    with self.subTest(lang=lang, page=suffix, scripting=scripting):
                        page.goto(self.site + prefix + suffix)
                        if scripting:
                            expect(page.locator("astro-island[ssr]")).to_have_count(0)
                        page.evaluate("document.fonts.ready")
                        nav = page.get_by_role("navigation", name=labels["name"], exact=True)
                        links = nav.get_by_role("link")
                        expect(links).to_have_count(2)
                        self.assertEqual(links.evaluate_all("els => els.map(el => el.href)"), DESTINATIONS)
                        self.assertEqual(links.all_text_contents(), [labels["bernstein"], labels["roplu"]])
                        for width in WIDTHS:
                            page.set_viewport_size({"width": width, "height": 900})
                            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                            for link in links.all():
                                self.assertTrue(link.evaluate("""el => {
                                    const r = el.getBoundingClientRect();
                                    return r.left >= 0 && r.right <= innerWidth + 1 &&
                                        el.scrollWidth <= el.clientWidth + 1;
                                }"""), f"{lang} {suffix} at {width}px")
                        links.first.focus()
                        page.keyboard.press("Tab")
                        expect(links.last).to_be_focused()
                        self.assertTrue(links.last.evaluate("""el =>
                            el.matches(':focus-visible') && getComputedStyle(el).outlineStyle !== 'none'
                        """))
                        if scripting:
                            page.set_viewport_size({"width": 320, "height": 900})
                            page.add_script_tag(content=(ROOT / "node_modules/axe-core/axe.min.js").read_text())
                            violations = page.evaluate("""async () => (await axe.run('footer', {
                                runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}
                            })).violations""")
                            self.assertEqual(violations, [])
                            if folder := os.getenv("SCREENSHOTS"):
                                target = Path(folder)
                                target.mkdir(parents=True, exist_ok=True)
                                page.locator("footer").screenshot(path=str(target / (lang + suffix.replace('/', '-') + "-footer.png")))
            self.assertEqual(external, [], "Displaying footer links must not contact sibling sites")
            context.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
