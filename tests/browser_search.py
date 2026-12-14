"""Run with npm run preview in another terminal. Requires Python Playwright."""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ORIGIN = "http://127.0.0.1:4321"
ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = json.loads((ROOT / "dist/library.json").read_text())["snapshot"]
LOCALES = {"/": "AI news", "/ru/": "новости ИИ", "/zh-hans/": "人工智能新闻", "/hi/": "एआई समाचार"}
SEED = "seed-to-news-draft"
BACKUP = "alternate-source-readiness"


def check_more(page, mobile, links, dept):
    # Publishing spans three batches, so the second activation removes the button.
    dept.select_option("publishing")
    more = page.locator(".dir-more")
    expect(links).to_have_count(12)
    if mobile:
        more.tap()
        expect(links).to_have_count(24)
        expect(links.nth(12)).not_to_be_focused()
    else:
        more.press("Enter")
        expect(links.nth(12)).to_be_focused()
        page.keyboard.press("Tab")
        expect(links.nth(13)).to_be_focused()
        more.press("Space")
        expect(more).to_have_count(0)
        expect(links.nth(24)).to_be_focused()
    dept.select_option("")
    expect(links).to_have_count(12)


def verify(browser, mobile):
    context = browser.new_context(viewport={"width": 360 if mobile else 1280, "height": 800},
                                  has_touch=mobile, is_mobile=mobile and browser.browser_type.name == "chromium")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(3500)
    for base, native in LOCALES.items():
        page.goto(ORIGIN + base)
        expect(page.locator("astro-island[ssr]")).to_have_count(0)
        page.evaluate("document.fonts.ready")
        expect(page.locator(".directory")).to_have_attribute("data-snapshot", SNAPSHOT)
        requests = []
        def observe(request):
            requests.append(request.url)
        page.on("request", observe)
        field = page.locator("#query")
        expect(field).to_have_attribute("aria-describedby", "search-scope")
        expect(page.locator("#search-scope")).to_contain_text("Yople")
        links = page.locator("#results a")
        for query, target in [("back", BACKUP), ("backup supplier", BACKUP), (BACKUP, BACKUP),
                              ("AI news", SEED), (native, SEED), ("news draft", SEED), (SEED, SEED)]:
            field.fill(query)
            expect(links.first).to_have_attribute("href", "/workflows/" + target)
            if query in [BACKUP, SEED]:
                expect(links).to_have_count(1)
            if query == "back":
                assert links.count() >= 1
            if query == native:
                expect(page.locator(".directory p[role=status]")).to_be_visible()
            field.press("Enter")
            expect(page).to_have_url(ORIGIN + base)
            expect(links.first).to_be_focused()
            expect(field).to_have_value(query)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        dept = page.locator("#department")
        dept.select_option("editorial")
        field.fill("backup supplier")
        field.press("Enter")
        expect(page.locator(".dir-empty")).to_be_visible()
        expect(dept).to_have_value("editorial")
        expect(field).to_have_value("backup supplier")
        expect(page).to_have_url(ORIGIN + base)
        field.fill("news zzznomatch")
        expect(links).to_have_count(0)
        expect(page.locator(".directory p[role=status]")).to_have_count(0)
        page.locator(".dir-empty button").click()
        expect(dept).to_have_value("")
        expect(field).to_have_value("")
        expect(links).to_have_count(12)
        check_more(page, mobile, links, dept)
        field.fill("backup supplier")
        button = page.locator(".dir-search button[type=submit]")
        button.tap() if mobile else button.click()
        expect(page).to_have_url(ORIGIN + base)
        expect(links.first).to_be_focused()
        page.remove_listener("request", observe)
        assert not requests and not errors, (requests, errors)
        assert page.evaluate("!localStorage.length && !sessionStorage.length")
        links.first.tap() if mobile else links.first.press("Enter")
        expect(page).to_have_url(ORIGIN + "/workflows/" + BACKUP)
        print("PASS", browser.browser_type.name, browser.version, "touch" if mobile else "keyboard", base)
    context.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        for name in os.getenv("BROWSERS", "chromium firefox").split():
            engine = getattr(pw, name)
            app = engine.launch(executable_path=os.getenv(name.upper() + "_PATH"))
            for mobile in (False, True):
                verify(app, mobile)
            app.close()
