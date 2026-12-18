"""Run against the local site preview only, using fictional cards."""
import os
from playwright.sync_api import sync_playwright

origin = "http://127.0.0.1:" + str(int(os.getenv("PORT", "4321")))
with sync_playwright() as runtime:
    browser = runtime.chromium.launch()
    context = browser.new_context(permissions=["clipboard-read", "clipboard-write"])
    requests = []

    def intercept(route):
        requests.append((route.request.method, route.request.url))
        if route.request.url.startswith(origin + "/"):
            route.continue_()
        else:
            route.abort()

    context.route("**/*", intercept)
    page = context.new_page()
    page.goto(origin)
    page.get_by_role("link", name="Yople Exchange", exact=False).click()
    page.wait_for_load_state("networkidle")
    assert page.url == origin + "/exchange.html"
    assert page.locator('link[href="/exchange.json"]').count()
    assert all(method == "GET" and url.startswith(origin + "/") for method, url in requests)
    requests.clear()
    page.click("#copy")
    page.wait_for_selector("#message:text('Copied')")
    assert "Farm Yople" in page.evaluate("navigator.clipboard.readText()")
    for width in (375, 1280):
        page.set_viewport_size({"width": width, "height": 850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for name, value in dict(title="Return a kit", trigger="Missing cable",
                            outcome="Record discrepancies", stop="Disputed custody").items():
        page.fill(f'[name="{name}"]', value)
    page.click("#card")
    assert not page.locator("textarea").is_visible()
    page.check('[name="rights"]')
    page.click("#card")
    page.wait_for_selector("#result:text('Copied')")
    copied = page.evaluate("async () => JSON.parse(await navigator.clipboard.readText())")
    assert copied["title"] == "Return a kit" and copied["rights"] is True
    page.fill('[name="title"]', "<private>")
    page.click("#card")
    assert not page.locator("textarea").is_visible()
    assert not requests, requests
    browser.close()
    print("Local Exchange discovery, clipboard, layout, rights and network checks passed")
