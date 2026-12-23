"""Exercise the built comparison page with a local server and no public requests."""
import json
import os
from pathlib import Path
import subprocess
import unittest

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = "export-row-multiplicity"


class VerificationBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preview = subprocess.Popen(
            ["node", "scripts/preview.mjs"], cwd=ROOT,
            env={**os.environ, "PORT": "0"}, stdout=subprocess.PIPE, text=True)
        cls.addClassCleanup(preview.stdout.close)
        cls.addClassCleanup(preview.wait, timeout=5)
        cls.addClassCleanup(preview.terminate)
        cls.site = preview.stdout.readline().strip().removeprefix("Preview ")
        if not cls.site.startswith("http://127.0.0.1:"):
            raise RuntimeError("Local preview did not start")
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        cls.addClassCleanup(cls.browser.close)
        cls.keys = json.loads((ROOT / "dist/answers/verification.json").read_text())

    def open_case(self, width):
        page = self.browser.new_page(viewport={"width": width, "height": 800})
        self.addCleanup(page.close)
        page.route("**/*", lambda route: route.continue_()
                   if route.request.url.startswith(self.site + "/") else route.abort())
        self.requests = []
        page.on("request", lambda request: self.requests.append(
            (request.method, request.url, request.post_data))
            if "/answers/" in request.url else None)
        page.goto(self.site + "/workflows/" + WORKFLOW + "#compare")
        self.panel = page.locator("#compare")
        expect(self.panel.locator(".grade")).to_be_visible()
        self.picks = self.panel.get_by_role("combobox")
        expect(self.picks).to_have_count(3)
        self.assertFalse(self.requests)
        return page

    def choose(self):
        for pick in self.picks.all():
            key = pick.get_attribute("data-variant")
            pick.select_option(self.keys[WORKFLOW][key]["status"])

    def test_keyboard_and_private_score(self):
        page = self.open_case(360)
        self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))
        grade = self.panel.locator(".grade")
        grade.focus()
        page.keyboard.press("Enter")
        expect(self.picks.first).to_be_focused()
        self.assertFalse(self.requests)
        self.choose()
        grade.press("Enter")
        expect(self.panel.get_by_role("status")).to_contain_text("3 of 3")
        self.assertEqual(self.requests, [("GET", self.site + "/answers/verification.json", None)])
        expect(self.panel.get_by_role("listitem")).to_have_count(3)
        self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))
        self.picks.first.select_option("hold" if self.picks.first.input_value() != "hold" else "match")
        expect(self.panel.get_by_role("status")).to_be_empty()
        grade.click()
        expect(self.panel.get_by_role("status")).to_contain_text("2 of 3")
        self.panel.locator(".clear").click()
        expect(self.picks.first).to_be_focused()
        self.assertTrue(all(not item.input_value() for item in self.picks.all()))
        self.assertTrue(page.evaluate("!localStorage.length && !sessionStorage.length"))

    def test_reset_invalidates_a_pending_grade(self):
        page = self.open_case(760)
        delayed = []
        page.route("**/answers/verification.json", lambda route: delayed.append(route), times=1)
        self.choose()
        grade = self.panel.locator(".grade")
        with page.expect_request("**/answers/verification.json"):
            grade.click()
        expect(grade).to_be_disabled()
        self.panel.locator(".clear").click()
        self.choose()
        grade.click()
        message = self.panel.get_by_role("status")
        expect(message).to_contain_text("3 of 3")
        with page.expect_response("**/answers/verification.json"):
            delayed[0].fulfill(status=500, body="unavailable")
        page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        expect(message).to_contain_text("3 of 3")

    def test_unavailable_key_allows_recovery(self):
        page = self.open_case(1100)
        page.route("**/answers/verification.json", lambda route: route.fulfill(json={}), times=1)
        self.choose()
        self.panel.locator(".grade").click()
        expect(self.panel.get_by_role("status")).to_contain_text("unavailable")
        self.panel.locator(".grade").click()
        expect(self.panel.get_by_role("status")).to_contain_text("3 of 3")


if __name__ == "__main__":
    unittest.main()
