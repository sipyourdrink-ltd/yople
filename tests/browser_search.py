"""After npm run build, use --preview or run npm run preview separately. Requires Playwright."""
import json
import os
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ORIGIN = "http://127.0.0.1:4321"
ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = json.loads((ROOT / "dist/library.json").read_text())["snapshot"]
LOCALES = {"/": "AI news", "/ru/": "новости ИИ", "/zh-hans/": "人工智能新闻", "/hi/": "एआई समाचार"}
SEED = "seed-to-news-draft"
BACKUP = "alternate-source-readiness"


def check_more(page, mobile, links, dept):
    # Use the published scenario memberships to check every result page,
    # including keyboard focus as the last button disappears.
    workflows = json.loads((ROOT / "dist/index.json").read_bytes())["workflows"]
    total = sum(any(s["department"] == "publishing" for s in row["scenarios"])
                for row in workflows)
    assert total > 24, "Keep a multi-page keyboard and touch fixture"
    dept.select_option("publishing")
    more = page.locator(".dir-more")
    expect(links).to_have_count(12)
    for offset in range(12, total, 12):
        expect(more).to_have_count(1)
        if mobile:
            more.tap()
        else:
            more.press("Enter" if offset == 12 else "Space")
        expect(links).to_have_count(min(offset + 12, total))
        if mobile:
            expect(links.nth(offset)).not_to_be_focused()
        else:
            expect(links.nth(offset)).to_be_focused()
            if offset == 12:
                page.keyboard.press("Tab")
                expect(links.nth(13)).to_be_focused()
    expect(more).to_have_count(0)
    dept.select_option("")
    expect(links).to_have_count(12)


def check_filters(page, base, field, links, dept):
    steps, sort = page.locator("#steps"), page.locator("#sort")
    dept.select_option("privacy")
    dept.focus()
    for control in (steps, sort):
        page.keyboard.press("Tab")
        expect(control).to_be_focused()
        expect(control).to_have_attribute("aria-controls", "results")
        assert control.get_attribute("aria-label")
        assert control.evaluate("el => getComputedStyle(el.parentElement).outlineStyle !== 'none'")
    sort.select_option("title-asc")
    field.fill("data")
    expect(links.first).to_have_attribute("href", "/workflows/processing-register-drift")
    expect(links.first.locator(".dir-title")).to_have_text(
        "The data catalog lists pipelines missing from the processing register")
    steps.select_option("5")
    expect(links).to_have_count(2)
    expect(links.first).to_have_attribute("href", "/workflows/access-request-coverage")
    sort.select_option("title-desc")
    expect(links.first).to_have_attribute("href", "/workflows/privacy-impact-intake")
    expect(page).to_have_url(ORIGIN + base + "?department=privacy&steps=5&sort=title-desc")
    assert "data" not in page.evaluate("JSON.stringify(history.state)")
    page.go_back()
    expect(sort).to_have_value("title-asc")
    expect(field).to_have_value("data")
    expect(links.first).to_have_attribute("href", "/workflows/access-request-coverage")
    page.go_forward()
    expect(sort).to_have_value("title-desc")
    field.press("Escape")
    expect(links).to_have_count(4)
    expect(dept).to_have_value("privacy")
    expect(steps).to_have_value("5")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.add_script_tag(content=(ROOT / "node_modules/axe-core/axe.min.js").read_text())
    violations = page.evaluate("""async () => (await axe.run('.directory', {
        runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21aa']}
    })).violations""")
    assert not violations, violations
    page.locator(".dir-tally button").press("Enter")
    expect(field).to_be_focused()
    expect(links).to_have_count(12)
    expect(page).to_have_url(ORIGIN + base)
    for control in (dept, steps, sort):
        expect(control).to_have_value("")


def check_bookmark(page, base):
    bookmark = ORIGIN + base + "?view=full&department=publishing&sort=title-asc#query"
    page.goto(bookmark)
    expect(page.locator("#department")).to_have_value("publishing")
    expect(page.locator("#sort")).to_have_value("title-asc")
    links = page.locator("#results a")
    page.locator(".dir-more").press("Enter")
    expect(links).to_have_count(24)
    target = links.nth(12).get_attribute("href")
    links.nth(12).press("Enter")
    expect(page).to_have_url(ORIGIN + target)
    page.go_back()
    expect(page).to_have_url(bookmark)
    expect(links).to_have_count(24)
    expect(links.nth(12)).to_have_attribute("href", target)
    page.locator("#sort").select_option("steps-desc")
    expect(links).to_have_count(12)
    expect(page).to_have_url(bookmark.replace("title-asc", "steps-desc"))
    page.locator(".dir-tally button").click()
    expect(page).to_have_url(ORIGIN + base + "?view=full#query")


def verify(browser, mobile, width=None):
    context = browser.new_context(viewport={"width": width or (360 if mobile else 1280), "height": 800},
                                  has_touch=mobile, is_mobile=mobile and browser.browser_type.name == "chromium")
    page = context.new_page()
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(ORIGIN + "/") else route.abort())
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
            # Chromium rechecks the static icon when a history entry changes the URL.
            if request.resource_type == "other" and request.url == ORIGIN + "/favicon.svg":
                assert "referer" not in request.headers
                return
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
        expect(page).to_have_url(ORIGIN + base + "?department=editorial")
        field.fill("news zzznomatch")
        expect(links).to_have_count(0)
        expect(page.locator(".directory p[role=status]")).to_have_count(0)
        page.locator(".dir-empty button").click()
        expect(dept).to_have_value("")
        expect(field).to_have_value("")
        expect(links).to_have_count(12)
        check_more(page, mobile, links, dept)
        check_filters(page, base, field, links, dept)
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
        if base == "/":
            check_bookmark(page, base)
        assert not errors, errors
        print("PASS", browser.browser_type.name, browser.version, page.viewport_size["width"], base)
    context.close()


if __name__ == "__main__":
    preview = None
    try:
        if "--preview" in sys.argv:
            preview = subprocess.Popen(["node", "scripts/preview.mjs"], cwd=ROOT, stdout=subprocess.PIPE, text=True)
            if ORIGIN not in preview.stdout.readline():
                raise RuntimeError("Local preview did not start")
        with sync_playwright() as pw:
            for name in os.getenv("BROWSERS", "chromium firefox").split():
                engine = getattr(pw, name)
                app = engine.launch(executable_path=os.getenv(name.upper() + "_PATH"))
                for width in (1280, 320, 390):
                    verify(app, width < 660, width)
                app.close()
    finally:
        if preview:
            preview.terminate()
            preview.wait(timeout=5)
            preview.stdout.close()
