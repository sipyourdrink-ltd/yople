"""After npm run build and npm run preview, run python tests/browser_languages.py.

Uses Python Playwright and Chromium (optionally set CHROMIUM_PATH). Local preview only.
"""
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ORIGIN = "http://127.0.0.1:4321"
SUGGEST = "https://github.com/sipyourdrink-ltd/yople/issues/new?template=suggest-workflow.yml"
COMMAND = "claude mcp add --transport http yople https://yople.org/mcp"
LANGUAGES = {
    "en": ("/", "AI news"),
    "ru": ("/ru/", "новости ИИ"),
    "zh-Hans": ("/zh-hans/", "人工智能新闻"),
    "hi": ("/hi/", "एआई समाचार"),
}
WIDTHS = (320, 390, 768, 1024, 1440)


def load(page, route):
    page.goto(ORIGIN + route)
    expect(page.locator("astro-island[ssr]")).to_have_count(0)
    page.evaluate("document.fonts.ready")
    expect(page).to_have_url(ORIGIN + route)


def fits(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url
    for item in page.locator(".bar, .quick, .library-heading, .suggestion, .dir-list, .prose, .connect-panel, .language-menu div").all():
        if item.is_visible():
            assert item.evaluate("""el => el.scrollWidth <= el.clientWidth + 1 &&
               el.getBoundingClientRect().left >= 0 && el.getBoundingClientRect().right <= innerWidth+1"""), item


def suggestion(page):
    link = page.locator(".suggestion a")
    expect(link).to_have_attribute("href", SUGGEST)
    expect(link).to_have_accessible_description(page.locator("#suggest-note").inner_text())
    page.locator(".quick-action").focus()
    page.keyboard.press("Tab")
    expect(link).to_be_focused()
    assert link.evaluate("el => el.matches(':focus-visible') && getComputedStyle(el).outlineStyle !== 'none'")
    for activate in (lambda: page.keyboard.press("Enter"), link.click):
        with page.expect_request(SUGGEST) as request:
            activate()
        assert request.value.method == "GET"
        assert "referer" not in request.value.headers


def search(page, query):
    page.keyboard.press("/")
    field = page.locator("#query")
    expect(field).to_be_focused()
    requests = []
    def observe(request):
        # Chromium rechecks the static icon when a history entry changes the URL.
        if request.resource_type == "other" and request.url == ORIGIN + "/favicon.svg":
            assert "referer" not in request.headers
            return
        requests.append(request.url)
    page.on("request", observe)
    for text in [query, "news draft", "seed-to-news-draft"]:
        field.fill(text)
        expect(page.locator("#results a").first).to_have_attribute("href", "/workflows/seed-to-news-draft")
    field.press("Escape")
    expect(field).to_have_value("")
    department = page.locator("#department")
    department.select_option(index=1)
    chosen = department.input_value()
    field.fill("zznomatchyople")
    field.press("Enter")
    expect(page.locator(".dir-empty")).to_be_visible()
    expect(field).to_have_value("zznomatchyople")
    expect(department).to_have_value(chosen)
    page.locator(".dir-empty button").press("Enter")
    expect(department).to_have_value("")
    expect(field).to_be_focused()
    expect(page.locator("#results a")).to_have_count(12)
    page.remove_listener("request", observe)
    assert requests == [], requests
    assert page.evaluate("!localStorage.length && !sessionStorage.length")


def quick(page, base):
    hint = page.locator(".quick-hint")
    expect(hint).to_contain_text("Claude")
    expect(hint).to_contain_text("ChatGPT")
    assert hint.inner_text().index("Claude") < hint.inner_text().index("ChatGPT")
    tab = page.locator("#quick-tab-0")
    tab.focus()
    page.keyboard.press("ArrowRight")
    expect(page.locator("#quick-tab-1")).to_be_focused()
    expect(page.locator(".quick-hint code")).to_have_text(COMMAND)
    page.locator(".quick-action").click()
    assert page.evaluate("navigator.clipboard.readText()") == COMMAND
    page.locator("#quick-tab-1").press("End")
    expect(page.locator(".quick-hint code")).to_have_text("https://yople.org/mcp")
    page.keyboard.press("Home")
    expect(tab).to_be_focused()
    page.locator(".quick-view").press("Enter")
    prompt = page.locator("#quick-text textarea").input_value()
    assert all(token in prompt for token in ["search_library", "get_record", "https://yople.org/library.json"])
    expect(page.locator(".quick-top a")).to_have_attribute("href", base + "agents")
    fits(page)


def check(browser):
    context = browser.new_context(locale="de-DE", permissions=["clipboard-read", "clipboard-write"])
    page = context.new_page()
    page.set_default_timeout(4000)
    # Inspect suggestion links without contacting GitHub or filing an issue.
    page.route("https://github.com/**", lambda route: route.fulfill(status=204))
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    for lang, (base, query) in LANGUAGES.items():
        for suffix in ("", "agents"):
            load(page, base + suffix)
            expect(page.locator("html")).to_have_attribute("lang", lang)
            expect(page.locator(".brand")).to_have_attribute("href", base)
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 860})
                fits(page)
                if os.getenv("SCREENSHOTS"):
                    dest = Path(os.environ["SCREENSHOTS"])
                    dest.mkdir(exist_ok=True, parents=True)
                    page.screenshot(path=dest / f"{lang}-{suffix or 'home'}-{width}.png")
            page.set_viewport_size({"width": 320, "height": 640})
            summary = page.locator(".language-menu summary")
            summary.press("Enter")
            page.keyboard.press("Tab")
            expect(page.locator("[data-language=en]")).to_be_focused()
            fits(page)
            page.keyboard.press("Escape")
            expect(summary).to_be_focused()
            expect(page.locator(".language-menu div")).to_be_hidden()
            trigger = page.locator(".actions-bar .connect-button")
            trigger.press("Enter")
            expect(page.locator("[role=dialog]")).to_be_visible()
            expect(page.locator(".endpoint code").first).to_have_text(COMMAND)
            expect(page.locator(".endpoint code").last).to_have_text("https://yople.org/mcp")
            expect(page.locator(".connect-panel a").last).to_have_attribute("href", base + "agents")
            fits(page)
            page.keyboard.press("Escape")
            expect(trigger).to_be_focused()
            if not suffix:
                suggestion(page)
                search(page, query)
                quick(page, base)
            print("OK", base + suffix, query if not suffix else "setup")
    summary.press("Enter")
    page.locator("[data-language=ru]").press("Enter")
    expect(page).to_have_url(ORIGIN + "/ru/agents")
    assert page.evaluate("localStorage.getItem('yople.language')") == "ru"
    load(page, "/")
    summary.press("Enter")
    expect(page.locator("[data-language=ru] span")).to_be_visible()
    page.locator("[data-language=ru]").press("Enter")
    expect(page).to_have_url(ORIGIN + "/ru/")
    assert not errors, errors
    context.close()

    nojs = browser.new_page(java_script_enabled=False)
    nojs.goto(ORIGIN + "/hi/")
    nojs.locator("summary").first.press("Enter")
    nojs.locator('[data-language="zh-Hans"]').click()
    expect(nojs).to_have_url(ORIGIN + "/zh-hans/")
    expect(nojs.locator(".quick pre")).to_be_visible()
    nojs.close()

    blocked = browser.new_page()
    blocked.add_init_script("Object.defineProperty(window,'localStorage',{get(){ throw Error('blocked') }})")
    load(blocked, "/agents")
    blocked.locator(".language-menu summary").press("Enter")
    blocked.locator("[data-language=hi]").click()
    expect(blocked).to_have_url(ORIGIN + "/hi/agents")
    blocked.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        check(chromium)
        chromium.close()
        print("PASS 8 routes × 5 widths, keyboard, search, clipboard, storage, no JS")
