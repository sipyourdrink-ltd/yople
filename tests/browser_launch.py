"""Virtual origin only. The parent process connects browser requests to isolated Workers."""
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

origin = "https://yople.org"
posts = []
external = []


def intercept(route):
    request = route.request
    if not request.url.startswith(origin + "/"):
        external.append(True)
        return route.abort()
    path = urlsplit(request.url).path
    if path in ("/exchange.json", "/exchange/events", "/exchange/status", "/exchange/cards"):
        assert "?" not in request.url and "cookie" not in request.all_headers()
        if request.method == "POST":
            posts.append(request.headers["idempotency-key"])
        message = dict(path=path, method=request.method, headers=request.all_headers(), body=request.post_data)
        print(json.dumps(message), flush=True)
        reply = json.loads(sys.stdin.readline())
        if request.method == "POST" and len(posts) == 1:
            return route.abort()
        return route.fulfill(content_type="application/json", **reply)
    assert request.method == "GET"
    asset = (Path("dist") / path.lstrip("/")).resolve()
    assert asset.is_relative_to(Path("dist").resolve())
    if asset.is_dir():
        asset /= "index.html"
    if asset.is_file():
        return route.fulfill(path=asset)
    route.abort()


with sync_playwright() as runtime:
    browser = runtime.chromium.launch()
    page = browser.new_page(service_workers="block")
    page.set_default_timeout(5000)
    page.route("**/*", intercept)
    page.goto(origin)
    for link in ("/farm-yople/SKILL.md", "/exchange-openapi.json", "/exchange.json"):
        assert page.locator(f'.quick a[href="{link}"]').count()
    page.click('a[href="/exchange/"]')
    page.wait_for_selector("#send")
    page.select_option("[name=kind]", "recommendation")
    assert page.is_hidden("#send")
    page.select_option("[name=kind]", "proposal")
    for field, value in dict(title="Inspect fixture", trigger="Delivery",
                             outcome="Compare count", stop="Mismatch").items():
        page.fill(f"[name={field}]", value)
    page.click("#send")
    page.check("[name=rights]")
    assert not posts
    page.click("#send")
    page.wait_for_selector("#result:text('Delivery uncertain')")
    page.click("#send")
    page.wait_for_selector("#result:text('Queued')")
    assert len(posts) == 2 and posts[0] == posts[1] and page.is_disabled("#send")
    page.click("#check")
    page.wait_for_selector("#state:text('pending')")
    assert not external
    browser.close()
