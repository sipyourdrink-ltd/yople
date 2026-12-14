"""Run python -B tests/browser_playground.py after npm run build.

Requires Python Playwright + Chromium (optionally CHROMIUM_PATH). Starts the site
preview on port 4321. Every API call is intercepted before it can leave Chromium.
Set SCREENSHOTS to a directory to save the six public example states.
"""
from base64 import b64decode
import json
import os
from pathlib import Path
import re
import subprocess
import unittest
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SITE = "http://127.0.0.1:4321"
API = "https://api.yople.org"
SEARCH = API + "/v1/search?q=harvest&kind=graph&limit=5&offset=0"
GRAPH = API + "/v1/graphs/harvest-network"
STORAGE = "yople.playground.v1"
ECHO = "https://one.example.test"
OTHER = "https://two.example.test"
# This is a public test sentinel, never a real credential.
SENTINEL = "dummy-playground-value"
EXPORTS = {"cURL": "curl", "Python": "import", "JavaScript": "fetch(", "Rust": "reqwest"}
SPEC_JSON = json.dumps({
    "openapi": "3.1.0", "info": {"title": "Local echo", "version": "1"},
    "servers": [{"url": ECHO}], "paths": {"/echo": {"post": {
        "operationId": "submitEcho",
        "requestBody": {"content": {"application/json": {"schema": {"type": "object"}}}},
        "responses": {"200": {"description": "Received"}},
    }}},
})
SPEC_YAML = f"""openapi: 3.0.3
info:
  title: Local stock
  version: '1'
servers:
  - url: {OTHER}
paths:
  /stock:
    get:
      operationId: getStock
      responses:
        '200':
          description: Available
"""


def stop(process):
    process.terminate()
    process.wait(timeout=5)
    for pipe in (process.stdin, process.stdout):
        if pipe:
            pipe.close()


class Playground(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.axe = (ROOT / "node_modules/axe-core/axe.min.js").read_text()
        preview = subprocess.Popen(["node", "scripts/preview.mjs"], cwd=ROOT,
                                   stdout=subprocess.PIPE, text=True)
        cls.addClassCleanup(stop, preview)
        if SITE not in preview.stdout.readline():
            raise RuntimeError("Local site preview did not start")
        cls.api = subprocess.Popen(["node", "tests/playground-fixture.mjs"], cwd=ROOT,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        cls.addClassCleanup(stop, cls.api)
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), args=["--disable-gpu"])
        cls.addClassCleanup(cls.browser.close)
        print(f"Chromium {cls.browser.version}, local production build", flush=True)

    def worker(self, url, accept="application/json", limited=False):
        """Call the bundled Worker, never a hosted API or rate limiter."""
        print(json.dumps(dict(url=url, accept=accept, limited=limited)), file=self.api.stdin, flush=True)
        reply = json.loads(self.api.stdout.readline())
        reply["body"] = b64decode(reply["body"])
        return reply

    def open(self, *, width=1440, theme="light", init=None, zoom=1, api_root=False):
        if hasattr(self, "page"):
            self.settle()
            self.context.close()
        mobile = width < 600 and zoom == 1
        self.calls, self.failures, self.pending = [], [], []
        self.api_root = api_root
        self.reply = None
        self.context = self.browser.new_context(
            viewport={"width": width, "height": 1000 // zoom}, device_scale_factor=zoom,
            service_workers="block",
            color_scheme=theme, reduced_motion="reduce", has_touch=mobile,
            is_mobile=mobile, permissions=["clipboard-read", "clipboard-write"])
        self.addCleanup(self.context.close)
        self.context.route("**/*", self.route)
        self.page = self.context.new_page()
        self.page.set_default_timeout(4500)
        self.page.on("pageerror", lambda error: self.failures.append(str(error)))
        self.page.on("console", self.console)
        if init:
            self.page.add_init_script(init)
        response = self.page.goto(API + "/" if api_root else SITE + "/playground")
        self.assertEqual(response.status, 200)
        self.assertIn("connect-src", response.headers["content-security-policy"])
        self.app = self.page.locator(".playground")
        self.result = self.app.get_by_role("region", name="Response", exact=True)
        self.ready()
        self.assertEqual(self.calls, [], "An operation ran on load")

    def console(self, message):
        # Intentional HTTP and CORS error fixtures still generate Chromium diagnostics.
        if message.type == "error" and not message.text.startswith("Failed to load resource:") and (
                "blocked by CORS policy" not in message.text):
            self.failures.append(message.text)

    def ready(self):
        expect(self.app).to_be_visible()
        expect(self.page.locator("astro-island[ssr]")).to_have_count(0)
        self.page.evaluate("document.fonts.ready")
        self.settle()

    def settle(self):
        # Let React commit and paint, independent of any network response.
        self.page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        self.assertEqual(self.failures, [])

    def tearDown(self):
        if hasattr(self, "page"):
            for route in self.pending:
                route.abort()
            self.assertEqual(self.failures, [])

    def route(self, route):
        request = route.request
        path = urlsplit(request.url).path
        document = request.resource_type == "document" and (path.rstrip("/") or "/") in {
            "/", "/ru", "/hi", "/zh-hans", "/playground", "/ru/playground", "/hi/playground", "/zh-hans/playground"}
        asset = request.resource_type in {"script", "stylesheet", "font", "image"} and (
            path.startswith("/_astro/") or path == "/favicon.svg")
        if request.method == "GET" and (document or asset):
            if not self.api_root and request.url.startswith(SITE + "/"):
                return route.continue_()
            if self.api_root and request.url.startswith(API + "/"):
                reply = self.worker(request.url, request.headers.get("accept", "*/*"))
                if reply["status"] != 200:
                    self.failures.append(f"Asset failed to load: {request.url}")
                return route.fulfill(**reply)
        self.calls.append(request)
        if self.reply is None or request.resource_type != "fetch":
            self.failures.append(f"Unrequested {request.method} to {urlsplit(request.url).hostname}")
            return route.abort()
        reply, self.reply = self.reply, None
        if reply == "hold":
            self.pending.append(route)
            return
        if reply == "offline":
            return route.abort("internetdisconnected")
        if reply in ("worker", "limited"):
            if request.method != "GET" or not request.url.startswith(API + "/"):
                self.failures.append("Built-in API requests must be public GETs")
                return route.abort()
            reply = self.worker(request.url, request.headers["accept"], reply == "limited")
        route.fulfill(**reply)

    def button(self, name):
        return self.app.get_by_role("button", name=name, exact=True)

    def field(self, name):
        return self.app.locator("#pg-" + name)

    def send(self, url=SEARCH, *, method="GET", reply="worker", action=None):
        """Arm one request for one explicit action. All other fetches fail."""
        self.assertIsNone(self.reply)
        self.reply = reply
        before = len(self.calls)
        with self.page.expect_request(lambda r: r.resource_type == "fetch") as event:
            (action or self.button("Run").click)()
        self.settle()
        self.assertEqual(len(self.calls), before + 1)
        request = event.value
        self.assertEqual(request.method, method)
        if isinstance(url, str):
            self.assertEqual(request.url, url)
        else:
            self.assertRegex(request.url, url)
        headers = request.all_headers()
        self.assertFalse({"cookie", "referer"} & headers.keys())
        if request.url.startswith(API + "/"):
            self.assertNotIn("authorization", headers)
        return request

    def copy(self, name):
        self.page.evaluate("navigator.clipboard.writeText('')")
        self.button("Copy " + name).click()
        expect(self.app.locator(".pg-notice")).to_contain_text("Copied")
        return self.page.evaluate("navigator.clipboard.readText()")

    def status_icon(self):
        icon = self.result.get_by_role("status").locator("svg")
        expect(icon).to_be_visible()
        expect(icon).to_have_attribute("aria-hidden", "true")

    def fits(self):
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        controls = self.app.locator("button:visible, input:visible, textarea:visible, select:visible")
        outside = controls.evaluate_all("""nodes => nodes.filter(el => {
            const box = el.getBoundingClientRect()
            return box.left < -1 || box.right > innerWidth + 1
        }).map(el => el.id || el.textContent)""")
        self.assertEqual(outside, [])

    def audit(self, state):
        self.fits()
        if not self.page.evaluate("!!window.axe"):
            self.page.evaluate(self.axe)
        audit = self.page.evaluate("""async () => {
          const {passes, violations} = await axe.run(document, {resultTypes:['violations']})
          return {version: axe.version, passed: passes.length, violations: violations.map(v =>
            [v.impact, v.id, v.nodes.map(n => n.target)])}
        }""")
        self.assertGreater(audit["passed"], 10)
        print(state, audit, flush=True)
        self.assertFalse([v for v in audit["violations"] if v[0] in ("serious", "critical")])

    def screenshot(self, state):
        if directory := os.getenv("SCREENSHOTS"):
            path = Path(directory)
            path.mkdir(exist_ok=True, parents=True)
            self.page.screenshot(path=path / (state + ".png"), full_page=True, animations="disabled")

    def test_api_root_and_localized_assets(self):
        self.open(api_root=True)
        self.send()
        expect(self.result).to_contain_text("Harvest Network")
        for prefix, lang in (("/ru", "ru"), ("/zh-hans", "zh-Hans"), ("/hi", "hi")):
            link = self.page.locator(f'[data-pg-locale="{lang}"]')
            alias = self.worker(API + link.get_attribute("href"), "text/html")
            self.assertEqual(alias["status"], 308)
            self.assertEqual(alias["headers"]["location"], API + prefix + "/")
            self.page.goto(alias["headers"]["location"])
            self.ready()
            expect(self.page.locator("html")).to_have_attribute("lang", lang)
            expect(self.field("q")).to_have_value("harvest")
        self.assertEqual(len(self.calls), 1)

    def test_public_search_and_exports(self):
        self.open()
        expect(self.field("q")).to_have_value("harvest")
        expect(self.field("kind")).to_have_value("graph")
        expect(self.field("limit")).to_have_value("5")
        expect(self.field("offset")).to_have_value("0")
        request = self.send()
        self.assertEqual(request.headers["accept"], "application/json")
        expect(self.result).to_contain_text("Harvest Network")
        expected = json.loads(self.worker(SEARCH)["body"])
        self.button("Raw").click()
        self.assertEqual(json.loads(self.copy("response")), expected)
        with self.page.expect_download() as download:
            self.button("Download").click()
        self.assertEqual(json.loads(download.value.path().read_bytes()), expected)
        self.button("Headers").click()
        expect(self.result).to_contain_text(re.compile("x-yople-snapshot", re.I))
        self.button("Timing").click()
        expect(self.result).to_contain_text(re.compile(r"\d+\s*ms"))
        for language, fragment in EXPORTS.items():
            code = self.copy(language)
            self.assertIn(fragment, code)
            self.assertIn(SEARCH, code)
        self.assertEqual(len(self.calls), 1)

    def test_operation_registry_and_record(self):
        self.open()
        selector = self.field("operations")
        paths = json.loads(self.worker(API + "/openapi.json")["body"])["paths"]
        self.assertEqual(len(paths), 22)
        selector.press("Enter")
        values = self.app.locator(".pg-catalog button small").all_text_contents()
        self.assertCountEqual([p["get"]["operationId"] for p in paths.values()], values)
        selector.fill("getGraph")
        self.app.locator(".pg-catalog button").filter(has_text=re.compile("getGraph$")).click()
        self.field("id").fill("harvest-network")
        self.send(GRAPH)
        expect(self.result).to_contain_text("harvest-network")
        self.assertEqual(json.loads(self.copy("response")), json.loads(self.worker(GRAPH)["body"]))
        self.field("accept").select_option("text/markdown")
        request = self.send(GRAPH)
        self.assertEqual(request.headers["accept"], "text/markdown")
        expect(self.result).to_contain_text("# Harvest Network")
        self.assertEqual(self.copy("response"), self.worker(GRAPH, "text/markdown")["body"].decode())
        expect(self.result.locator("a")).to_have_count(0)

    def test_bundle_and_plan(self):
        self.open()
        for name in ("Bundle", "Plan"):
            self.button(name).click()
            url = GRAPH + "/" + name.lower()
            self.send(url)
            body = json.loads(self.worker(url)["body"])
            if name == "Bundle":
                expect(self.result).to_contain_text(str(len(body["related"])))
                expect(self.result).to_contain_text(body["related"][0]["id"])
            else:
                for node in body["local_draft_waves"][0] + body["requires_review_or_waits"]:
                    expect(self.result).to_contain_text(node)
            self.assertEqual(json.loads(self.copy("response")), body)

    def test_pagination_and_empty(self):
        self.open()
        self.field("q").fill("")
        search = re.compile(r"^https://api\.yople\.org/v1/search\?")
        first = self.send(search)
        page = json.loads(self.worker(first.url)["body"])
        self.assertEqual(page["next_offset"], 5)
        second = self.send(search, action=self.button("Next page").click)
        self.assertEqual(parse_qs(urlsplit(second.url).query), {"offset": ["5"], "limit": ["5"], "kind": ["graph"]})
        expect(self.result).to_contain_text(json.loads(self.worker(second.url)["body"])["items"][0]["title"])
        self.field("q").fill("harvest")
        self.field("offset").fill("5")
        self.send(search)
        expect(self.result).to_contain_text("Empty page")
        expect(self.result).not_to_contain_text("No results")
        self.field("q").fill("zzznomatchyople")
        expect(self.field("offset")).to_have_value("0")
        self.send(search)
        expect(self.result).to_contain_text(re.compile("no (results|matches)|0 results", re.I))
        self.status_icon()

    def test_fallback_and_catalog_change(self):
        self.open()
        original = json.loads(self.worker(SEARCH)["body"])
        for marker in ("partial", "without-ai"):
            self.send(reply={"json": {**original, "fallback": marker}})
            expect(self.result).to_contain_text(marker)
        self.field("q").fill("")
        search = re.compile(r"^https://api\.yople\.org/v1/search\?")
        first = self.send(search)
        changed = json.loads(self.worker(first.url)["body"])
        changed["snapshot"] = "a" * 64
        self.send(search, action=self.button("Next page").click, reply={"json": changed})
        expect(self.result).to_contain_text(re.compile("catalog changed", re.I))
        expect(self.field("offset")).to_have_value("0")
        self.assertEqual(len(self.calls), 4)

    def test_editor_and_undo(self):
        self.open()
        self.field("limit").fill("26")
        expect(self.button("Run")).to_be_disabled()
        self.field("limit").fill("3")
        self.button("JSON").click()
        raw = self.field("json")
        draft = json.loads(raw.input_value())
        self.assertIn({"name": "limit", "value": "3"}, draft["query"])
        raw.fill('{"method":')
        raw.press("Tab")
        expect(raw).to_have_value('{"method":')
        expect(self.button("Run")).to_be_disabled()
        draft["query"][0]["value"] = "orchard"
        raw.fill(json.dumps(draft))
        self.button("Form").click()
        expect(self.field("q")).to_have_value("orchard")
        self.button("Clear").click()
        expect(self.field("origin")).to_have_value("")
        self.button("Undo").click()
        expect(self.field("q")).to_have_value("orchard")
        self.button("Redo").click()
        expect(self.field("origin")).to_have_value("")
        self.assertEqual(self.calls, [])

    def test_history_edit_replay_and_reload(self):
        self.open()
        self.send()
        expect(self.result).to_contain_text("Harvest Network")
        self.field("q").fill("changed")
        self.button("History").click()
        self.button("Edit").click()
        expect(self.field("q")).to_have_value("harvest")
        self.field("q").fill("custom")
        self.page.reload()
        self.ready()
        expect(self.field("q")).to_have_value("custom")
        self.assertEqual(len(self.calls), 1)
        expect(self.result).not_to_contain_text("Harvest Network")
        self.button("History").click()
        self.send(action=self.button("Replay").click)
        expect(self.result).to_contain_text("Harvest Network")
        self.assertEqual(len(self.calls), 2)

    def test_quick_actions_and_last_replay(self):
        self.open()
        replay = self.field("replay-last")
        expect(replay).to_be_disabled()
        self.page.keyboard.press("Control+k")
        expect(self.field("operations")).to_be_focused()
        actions = self.field("panel").locator(".pg-quick-actions")
        for label in ("Run", "Save", "Import", "History", "Clear"):
            expect(actions.get_by_role("button", name=label, exact=True)).to_be_visible()
        self.send(action=actions.get_by_role("button", name="Run", exact=True).click)
        expect(self.result).to_contain_text("Harvest Network")
        self.field("q").fill("changed")
        expect(replay).to_be_enabled()
        self.send(action=replay.click)
        expect(self.field("q")).to_have_value("harvest")
        expect(self.result).to_contain_text("Harvest Network")
        self.page.keyboard.press("Control+k")
        actions.get_by_role("button", name="History", exact=True).click()
        expect(self.field("panel").get_by_role("button", name="Edit", exact=True)).to_have_count(2)
        self.page.keyboard.press("Escape")
        self.import_curl(f"curl '{ECHO}/echo' --data-raw fruit")
        self.send(ECHO + "/echo", method="POST", reply={"json": {"ok": True}})
        expect(replay).to_be_disabled()
        self.assertEqual(len(self.calls), 3)

    def test_saved_and_delete_undo(self):
        self.open()
        self.field("q").fill("apples")
        self.button("Save").click()
        self.field("q").fill("pears")
        self.page.reload()
        self.ready()
        expect(self.field("q")).to_have_value("pears")
        self.button("Saved").click()
        self.button("Edit").click()
        expect(self.field("q")).to_have_value("apples")
        self.button("Saved").click()
        expect(self.button("Delete")).to_have_count(1)
        self.button("Delete").click()
        expect(self.button("Delete")).to_have_count(0)
        self.button("Undo").click()
        expect(self.button("Delete")).to_have_count(1)
        self.button("Redo").click()
        expect(self.button("Delete")).to_have_count(0)
        self.assertEqual(self.calls, [])

    def test_storage_unavailable(self):
        self.open(init="""Storage.prototype.setItem = () => {
            throw new DOMException('Full','QuotaExceededError')
        }""")
        self.field("q").fill("harvest-network")
        expect(self.app).to_contain_text(re.compile("storage|memory", re.I))
        self.send(SEARCH.replace("harvest", "harvest-network"))
        expect(self.result).to_contain_text("Harvest Network")

    def test_corrupt_storage(self):
        self.open(init=f"localStorage.setItem('{STORAGE}', '{{')")
        expect(self.field("q")).to_have_value("harvest")
        self.send()
        expect(self.result).to_contain_text("Harvest Network")

    def begin_import(self, mode):
        self.button("Import").click()
        self.field("panel").get_by_role("button", name=mode, exact=True).click()
        return self.field("import-" + mode.lower())

    def import_curl(self, text):
        self.begin_import("cURL").fill(text)
        self.button("Apply import").click()

    def test_openapi_file_paste_url(self):
        self.open()
        self.begin_import("Paste").fill(SPEC_JSON)
        self.button("Apply import").click()
        expect(self.app).to_contain_text(ECHO + "/echo")
        expect(self.field("body-type")).to_have_value("json")
        self.begin_import("File").set_input_files({
            "name": "stock.yaml", "mimeType": "application/yaml", "buffer": SPEC_YAML.encode()
        })
        self.button("Apply import").click()
        expect(self.app).to_contain_text(OTHER + "/stock")
        spec_url = ECHO + "/openapi.json"
        self.begin_import("URL").fill(spec_url)
        self.assertEqual(self.calls, [])
        self.send(spec_url, action=self.button("Load OpenAPI").click,
                  reply={"body": SPEC_JSON, "content_type": "application/json"})
        expect(self.app).to_contain_text(ECHO + "/echo")
        expect(self.field("body-type")).to_have_value("json")
        self.assertEqual(len(self.calls), 1)
        self.field("body").fill('{"fruit":"pears"}')
        request = self.send(ECHO + "/echo", method="POST", reply={"json": {"ok": True}})
        self.assertEqual(request.post_data_json, {"fruit": "pears"})

    def test_rejected_imports_leave_request_intact(self):
        self.open()
        self.import_curl(f"curl --verbose '{ECHO}/echo'")
        panel = self.field("panel")
        expect(panel.get_by_role("alert")).to_be_visible()
        panel.get_by_role("button", name="Paste", exact=True).click()
        self.field("import-paste").fill('{"openapi":')
        self.button("Apply import").click()
        expect(panel.get_by_role("alert")).to_be_visible()
        panel.get_by_role("button", name="File", exact=True).click()
        self.field("import-file").set_input_files({
            "name": "large.json", "mimeType": "application/json", "buffer": b" " * (512 * 1024 + 1)
        })
        self.button("Apply import").click()
        expect(panel.get_by_role("alert")).to_contain_text("512 KiB")
        expect(self.field("q")).to_have_value("harvest")
        self.assertEqual(self.calls, [])

    def test_curl_and_post(self):
        self.open()
        self.import_curl(f"""curl -X POST '{ECHO}/echo?lang=en' -H 'Content-Type: application/json' """
                         """--data '{"product":"apples"}'""")
        expect(self.field("method")).to_have_value("POST")
        expect(self.field("path")).to_have_value("/echo")
        self.assertEqual(self.calls, [])
        request = self.send(ECHO + "/echo?lang=en", method="POST",
                            reply={"status": 201, "json": {"message": "Received apples"}})
        self.assertEqual(request.post_data_json, {"product": "apples"})
        self.assertEqual(request.headers["content-type"], "application/json")
        expect(self.result).to_contain_text("Received apples")
        self.field("body").fill('{"product":')
        self.field("body").press("Tab")
        expect(self.button("Run")).to_be_disabled()
        expect(self.field("body")).to_have_value('{"product":')
        self.field("body").fill('{"product":"pears"}')
        self.button("cURL").click()
        expect(self.field("curl")).to_have_value(re.compile("pears"))
        self.field("curl").fill(f"curl '{OTHER}/stock'")
        self.button("Apply cURL").click()
        self.button("Form").click()
        expect(self.field("origin")).to_have_value(OTHER)
        self.assertEqual(len(self.calls), 1)

    def test_invalid_target_never_sends_previous_post(self):
        self.open()
        self.import_curl(f"""curl '{ECHO}/echo' --json '{{"fruit":"pear"}}'""")
        for name, invalid, corrected in (("origin", OTHER + "/list?q=seed", OTHER),
                                          ("path", "/new?count=5", "/new")):
            field = self.field(name)
            field.fill(invalid)
            field.press("Tab")
            expect(field).to_have_value(invalid)
            expect(field).to_have_attribute("aria-invalid", "true")
            expect(self.field(name + "-hint")).to_be_visible()
            for label in ("Run", "Save", *("Copy " + lang for lang in EXPORTS)):
                expect(self.button(label)).to_be_disabled()
            field.press("Control+Enter")
            # Click the visible button with a real pointer even when aria-disabled.
            run = self.button("Run")
            run.scroll_into_view_if_needed()
            box = run.bounding_box()
            self.page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            self.settle()
            self.assertEqual(self.calls, [])
            expect(field).to_have_value(invalid)
            field.fill(corrected)
            field.press("Tab")
            expect(run).to_be_enabled()
        self.field("origin").fill(ECHO + "/extra?q=seed")
        self.field("path").fill("/other?count=2")
        expect(self.field("origin")).to_have_value(ECHO + "/extra?q=seed")
        expect(self.field("path")).to_have_value("/other?count=2")
        expect(self.button("Run")).to_be_disabled()
        self.button("Restore valid request").click()
        expect(self.field("origin")).to_have_value(OTHER)
        expect(self.field("path")).to_have_value("/new")
        self.field("path").fill("/next?count=3")
        self.field("origin").fill(OTHER + "/list?q=seed")
        self.field("path").fill("/next")
        expect(self.button("Run")).to_be_disabled()
        expect(self.field("origin")).to_have_value(OTHER + "/list?q=seed")
        self.field("origin").fill(OTHER)
        expect(self.button("Run")).to_be_enabled()
        self.assertEqual(self.calls, [])
        request = self.send(OTHER + "/next", method="POST", reply={"json": {"ok": True}})
        self.assertEqual(request.post_data_json, {"fruit": "pear"})

    def test_mixed_edits_preserve_unfinished_drafts(self):
        self.open()
        self.import_curl(f"""curl '{ECHO}/echo' --json '{{"fruit":"pear"}}'""")
        body, path = self.field("body"), self.field("path")
        for draft in ('{"fruit":', "x" * 65537):
            body.fill(draft)
            body.press("Tab")
            expect(path).to_be_disabled()
            expect(self.field("origin")).to_be_disabled()
            expect(self.field("auth")).to_be_disabled()
            for name in ("Run", "Save", "Copy Python"):
                expect(self.button(name)).to_be_disabled()
            body.press("Control+Enter")
            self.settle()
            self.assertEqual(body.input_value(), draft)
            body.fill('{"fruit":"kiwi"}')
            body.press("Tab")
            expect(path).to_be_enabled()
        path.fill("/echo?q=seed")
        expect(body).to_be_disabled()
        self.page.keyboard.press("Control+k")
        actions = self.field("panel").locator(".pg-quick-actions")
        for label in ("Run", "Save"):
            expect(actions.get_by_role("button", name=label, exact=True)).to_be_disabled()
        self.page.keyboard.press("Escape")
        expect(path).to_have_value("/echo?q=seed")
        path.fill("/corrected")
        expect(body).to_be_enabled()
        for label, field, draft in (("JSON", "json", '{"method":'), ("cURL", "curl", "curl ")):
            self.button(label).click()
            self.field(field).fill(draft)
            self.button("Form").click()
            expect(path).to_be_disabled()
            expect(body).to_be_disabled()
            expect(self.button("Run")).to_be_disabled()
            self.button(label).click()
            expect(self.field(field)).to_have_value(draft)
            self.button("Restore valid request").click()
            self.button("Form").click()
            expect(path).to_be_enabled()
        self.assertEqual(self.calls, [])
        request = self.send(ECHO + "/corrected", method="POST", reply={"json": {"ok": True}})
        self.assertEqual(request.post_data_json, {"fruit": "kiwi"})

    def test_body_limits_and_media_type(self):
        self.open()
        self.import_curl(f"curl '{ECHO}/echo' -H 'Content-Type: text/plain' --data-raw initial")
        body = self.field("body")
        body.fill("x" * 65537)
        body.press("Tab")
        self.assertEqual(body.evaluate("el => el.value.length"), 65537)
        expect(self.field("path")).to_be_disabled()
        for name in ("Run", "Save", "Copy Python"):
            expect(self.button(name)).to_be_disabled()
        body.press("Control+Enter")
        self.settle()
        self.assertEqual(self.calls, [])
        body.fill("edited")
        body.press("Tab")
        for mode, value, mime in (("json", "{}", "application/json"), ("raw", "fruit", "text/plain")):
            self.field("body-type").select_option(mode)
            body.fill(value)
            body.press("Tab")
            expect(self.button("Save")).to_be_enabled()
            self.assertIn(mime, self.copy("Python"))
            request = self.send(ECHO + "/echo", method="POST", reply={"json": {"ok": True}})
            self.assertEqual(request.post_data, value)
            self.assertEqual(request.headers["content-type"].split(";")[0], mime)

        self.import_curl(f"curl '{ECHO}/echo' -H 'Content-Type: application/xml' --data-raw '<fruit/>'")
        self.field("body-type").select_option("json")
        body.fill("{}")
        body.press("Tab")
        expect(self.app.locator(".pg-request").get_by_role("alert")).to_be_visible()
        self.assertIn("application/xml", self.app.locator("input").evaluate_all("els => els.map(el => el.value)"))
        for name in ("Run", "Save", "Copy Python"):
            expect(self.button(name)).to_be_disabled()
        self.assertEqual(len(self.calls), 2)

    def no_sentinel(self):
        values = self.page.evaluate("""() => [
          JSON.stringify([localStorage, sessionStorage, history.state]), location.href,
          document.body.innerText,
          ...Array.from(document.querySelectorAll('input:not([type=password]),textarea'), el=>el.value)
        ]""")
        for value in values:
            self.assertNotIn(SENTINEL, value)

    def test_auth_scope_and_exports(self):
        self.open()
        self.button("Clear").click()
        self.field("origin").fill(ECHO)
        self.field("path").fill("/echo")
        self.field("auth").select_option("bearer")
        self.field("secret").fill(SENTINEL)
        self.field("secret").press("Tab")
        for language in EXPORTS:
            code = self.copy(language)
            self.assertNotIn(SENTINEL, code)
            self.assertIn("REPLACE_SECRET", code)
        first = self.send(ECHO + "/echo", reply={"json": {"message": SENTINEL}})
        self.assertEqual(first.headers["authorization"], "Bearer " + SENTINEL)
        expect(self.result).to_contain_text("REPLACE_SECRET")
        self.button("Save").click()
        stored = self.page.evaluate("key => JSON.parse(localStorage.getItem(key))", STORAGE)
        self.assertEqual(len(stored["saved"]), 1)
        self.assertEqual(len(stored["history"]), 1)
        self.no_sentinel()
        self.field("origin").fill(OTHER)
        expect(self.button("Run")).to_be_disabled()
        expect(self.field("secret")).to_have_value("")
        self.field("auth").select_option("none")
        second = self.send(OTHER + "/echo", reply={"json": {"message": "Second origin"}})
        self.assertNotIn("authorization", second.headers)
        self.button("Undo").click()
        expect(self.field("secret")).to_have_value("")
        self.no_sentinel()
        self.page.reload()
        self.ready()
        self.no_sentinel()
        self.assertEqual(len(self.calls), 2)

    def test_imported_secrets_masked(self):
        self.open()
        self.import_curl(f"curl '{ECHO}/echo?api_key={SENTINEL}' -H 'X-Token: {SENTINEL}'")
        self.button("JSON").click()
        expect(self.field("json")).to_have_value(re.compile("REPLACE_SECRET"))
        self.no_sentinel()
        self.button("Form").click()
        self.button("Clear").click()
        self.button("Undo").click()
        self.no_sentinel()
        expect(self.button("Run")).to_be_disabled()
        self.assertEqual(self.calls, [])

    def test_explicit_errors(self):
        self.open()
        for status, reason in ((400, "Invalid query"), (404, "Unknown record"), (503, "Service unavailable")):
            self.send(reply={"status": status, "json": {"error": reason}})
            expect(self.result.get_by_role("status")).to_contain_text(str(status))
            expect(self.result).to_contain_text(reason)
            self.status_icon()
            expect(self.result).not_to_contain_text(re.compile("no matches|0 results", re.I))
        self.send(reply={"status": 200, "body": "{", "content_type": "application/json"})
        expect(self.result).to_contain_text(re.compile("invalid|malformed|parse|JSON", re.I))
        self.send(reply={"status": 204})
        expect(self.result).to_contain_text("204")

    def test_rate_limit_waits_for_user(self):
        self.open()
        self.page.clock.install()
        self.send(reply="limited")
        expect(self.result).to_contain_text("429")
        expect(self.button("Run")).to_be_disabled()
        self.button("Headers").click()
        expect(self.result).to_contain_text(re.compile("retry-after", re.I))
        expect(self.result).to_contain_text("60")
        self.page.clock.fast_forward(61000)
        expect(self.button("Run")).to_be_enabled()
        self.assertEqual(len(self.calls), 1)
        self.send()
        expect(self.result.get_by_role("status")).to_contain_text("200")

    def test_rate_limit_shared_between_url_import_and_run(self):
        spec = ECHO + "/openapi.json"
        limited = {"status": 429, "json": {"error": "Please wait"},
                   "headers": {"Retry-After": "120", "Access-Control-Expose-Headers": "Retry-After"}}
        for import_first in (False, True):
            with self.subTest(import_first=import_first):
                self.open()
                self.page.clock.install()
                self.import_curl(f"curl '{ECHO}/fruit'")
                if not import_first:
                    self.send(ECHO + "/fruit", reply=limited)
                    expect(self.result).to_contain_text("429")
                self.begin_import("URL").fill(spec)
                load = self.button("Load OpenAPI")
                if import_first:
                    self.send(spec, action=load.click, reply=limited)
                else:
                    load.click()
                expect(self.field("panel").get_by_role("alert")).to_contain_text("Wait for the retry timer")
                self.page.keyboard.press("Escape")
                self.page.clock.fast_forward(61000)
                expect(self.button("Run")).to_be_disabled()
                self.page.keyboard.press("Control+Enter")
                self.settle()
                self.assertEqual(len(self.calls), 1)
                self.field("origin").fill(OTHER)
                self.send(OTHER + "/fruit", reply={"json": {"ok": True}})
                self.field("origin").fill(ECHO)
                expect(self.button("Run")).to_be_disabled()
                self.page.clock.fast_forward(61000)
                expect(self.button("Run")).to_be_enabled()
                self.assertEqual(len(self.calls), 2)
                if import_first:
                    self.send(ECHO + "/fruit", reply={"json": {"ok": True}})
                else:
                    self.begin_import("URL").fill(spec)
                    self.send(spec, action=load.click, reply={"json": json.loads(SPEC_JSON)})
                    expect(self.field("body-type")).to_have_value("json")
                self.assertEqual(len(self.calls), 3)

    def test_offline_and_cors(self):
        self.open()
        self.send(reply="offline")
        expect(self.result).to_contain_text(re.compile("network|offline|CORS", re.I))
        self.send(reply={"headers": {"Access-Control-Allow-Origin": OTHER},
                         "json": {"message": "Unreachable response"}})
        expect(self.result).to_contain_text(re.compile("CORS", re.I))
        expect(self.result).not_to_contain_text("Unreachable response")
        self.send()
        expect(self.result).to_contain_text("Harvest Network")

    def test_cancel_and_late_result(self):
        self.open()
        self.status_icon()
        self.send(reply="hold")
        self.status_icon()
        self.button("Cancel").click()
        expect(self.result).to_contain_text(re.compile("cancel", re.I))
        self.status_icon()
        self.send()
        expect(self.result).to_contain_text("Harvest Network")
        self.status_icon()
        self.pending.pop().fulfill(status=503, json={"error": "Late reply"})
        self.settle()
        expect(self.result).to_contain_text("Harvest Network")
        expect(self.result).not_to_contain_text("Late reply")

    def test_edit_during_run(self):
        self.open()
        self.send(reply="hold")
        self.field("q").fill("apples")
        expect(self.button("Run")).to_be_enabled()
        self.pending.pop().fulfill(**self.worker(SEARCH))
        self.settle()
        expect(self.field("q")).to_be_focused()
        expect(self.field("q")).to_have_value("apples")
        expect(self.result).not_to_contain_text("Harvest Network")
        self.assertEqual(len(self.calls), 1)

    def test_timeout(self):
        self.open()
        self.page.clock.install()
        self.send(reply="hold")
        self.page.clock.fast_forward(16000)
        expect(self.result).to_contain_text(re.compile("timeout|timed out", re.I))
        expect(self.button("Run")).to_be_enabled()
        self.assertEqual(len(self.calls), 1)

    def test_text_and_bounded_response(self):
        self.open()
        markdown = "# Notes\n\n[Apples](https://one.example.test/fruit)\n\n<strong>Pears</strong>"
        self.send(reply={"body": markdown, "content_type": "text/markdown"})
        expect(self.result).to_contain_text(markdown)
        expect(self.result.locator("a, strong")).to_have_count(0)
        self.send(reply={"body": "x" * (1024 * 1024 + 1), "content_type": "text/plain"})
        expect(self.result).to_contain_text(re.compile("truncat|too large|limit|MiB", re.I))
        self.assertLess(len(self.result.inner_text()), 26000)
        expect(self.button("Copy response")).to_have_count(0)

    def test_keyboard_focus_and_accessibility_tree(self):
        self.open()
        self.field("q").focus()
        for name in ("kind", "limit", "offset"):
            self.page.keyboard.press("Tab")
            expect(self.field(name)).to_be_focused()
            self.assertTrue(self.field(name).evaluate(
                "el => el.matches(':focus-visible') && getComputedStyle(el).outlineStyle !== 'none'"))
        self.send(action=lambda: self.page.keyboard.press("Control+Enter"), reply="hold")
        expect(self.button("Cancel")).to_be_visible()
        self.field("q").focus()
        self.pending.pop().fulfill(**self.worker(SEARCH))
        expect(self.result).to_contain_text("Harvest Network")
        expect(self.field("q")).to_be_focused()
        session = self.context.new_cdp_session(self.page)
        nodes = session.send("Accessibility.getFullAXTree")["nodes"]
        roles = [n for n in nodes if not n.get("ignored")]
        labels = [(n["role"]["value"], n.get("name", {}).get("value")) for n in roles]
        self.assertIn(("button", "Run"), labels)
        self.assertIn(("region", "Response"), labels)
        self.assertTrue(any(r == "textbox" and name for r, name in labels))
        self.assertTrue(any(n["role"]["value"] == "status" and
                            any(p["name"] == "live" and p["value"]["value"] == "polite"
                                for p in n["properties"]) for n in roles))
        self.send(action=lambda: self.page.keyboard.press("Meta+Enter"))
        expect(self.result).to_contain_text("Harvest Network")

    def test_axe_desktop_mobile(self):
        for device, width in (("desktop", 1440), ("mobile", 390)):
            colors = set()
            for theme in ("light", "dark"):
                with self.subTest(device=device, theme=theme):
                    self.open(width=width, theme=theme)
                    colors.add(self.app.evaluate("el => getComputedStyle(el).color"))

                    def capture(state):
                        with self.subTest(state=state):
                            self.audit(f"{device} {theme} {state}")
                            if theme == "light":
                                self.screenshot(device + "-" + state)

                    capture("idle")
                    self.send(action=self.button("Run").tap if width < 600 else self.button("Run").click)
                    expect(self.result).to_contain_text("Harvest Network")
                    capture("success")
                    if device == "mobile":
                        self.app.locator(".pg-jump").tap()
                        expect(self.field("response-title")).to_be_focused()
                    self.send(reply="limited")
                    expect(self.result).to_contain_text("429")
                    capture("error")
            self.assertEqual(len(colors), 2, "Verify both color schemes actually rendered")

    def test_zoom_reflow_and_motion(self):
        # Reproduce a 1280 x 1000 desktop at 200% and 400% with equivalent CSS
        # dimensions + pixel ratios. Pinch zoom alone would not exercise reflow.
        for zoom in (2, 4):
            self.open(width=1280 // zoom, zoom=zoom)
            self.fits()
            self.send(action=lambda: self.button("Run").press("Enter"))
            expect(self.result).to_contain_text("Harvest Network")
            self.fits()
            self.button("Raw").click()
            self.fits()
            self.assertTrue(self.page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"))
            self.assertFalse(self.app.locator("*").evaluate_all("""nodes => nodes.some(el => {
                const style = getComputedStyle(el)
                return parseFloat(style.animationDuration) > 0.01 || parseFloat(style.transitionDuration) > 0.01
            })"""))

    def test_locales_at_320(self):
        for prefix, lang in (("/ru", "ru"), ("/zh-hans", "zh-Hans"), ("/hi", "hi")):
            with self.subTest(lang=lang):
                self.open(width=320)
                self.page.locator(f'[data-pg-locale="{lang}"]').click()
                expect(self.page).to_have_url(SITE + prefix + "/playground")
                self.ready()
                self.assertEqual(self.page.evaluate("localStorage.getItem('yople.language')"), lang)
                expect(self.page.locator("html")).to_have_attribute("lang", lang)
                self.fits()
                self.send(action=lambda: self.field("q").press("Control+Enter"))
                expect(self.app).to_contain_text("Harvest Network")
                self.fits()

    def test_display_preferences(self):
        self.open(width=320)
        self.button("Display").click()
        for field, value in (("theme", "dark"), ("size", "large"), ("density", "compact")):
            self.field(field).select_option(value)
        self.fits()
        self.page.reload()
        self.ready()
        expect(self.app).to_have_attribute("data-theme", "dark")
        expect(self.app).to_have_attribute("data-size", "large")
        expect(self.app).to_have_attribute("data-density", "compact")
        self.button("Import").click()
        self.audit("320px large text, compact, dark, import open")
        self.page.keyboard.press("Escape")
        expect(self.button("Import")).to_be_focused()
        self.assertEqual(self.calls, [])

    def test_local_feedback_budget(self):
        # Click dispatch through the frame after the UI change. Keep the
        # transport pending until well after local feedback was measured.
        self.open()
        self.page.evaluate("""() => {
          window.samples = []
          document.addEventListener('click', e => {
            if (!e.target.closest('button')) return
            const start = performance.now()
            requestAnimationFrame(() => requestAnimationFrame(() => {
              window.samples.push({start, ms:performance.now()-start})
            }))
          }, true)
        }""")
        for index in range(20):
            self.button("Form" if index % 2 else "JSON").click()
            expect(self.field("q" if index % 2 else "json")).to_be_visible()
            self.settle()
        self.send(reply="hold")
        expect(self.button("Cancel")).to_be_visible()
        self.page.evaluate("new Promise(resolve => setTimeout(resolve, 180))")
        self.pending.pop().fulfill(**self.worker(SEARCH))
        expect(self.result).to_contain_text("Harvest Network")
        samples = self.page.evaluate("window.samples.map(s => s.ms)")
        self.assertEqual(len(samples), 21)
        loading = samples.pop()
        p95 = sorted(samples)[18]
        elapsed = int(re.search(r"(\d+)\s*ms", self.result.get_by_role("status").inner_text())[1])
        print(f"1440×1000, unthrottled, 20 editor clicks p95 {p95:.1f} ms, "
              f"Run feedback {loading:.1f} ms, simulated request {elapsed} ms", flush=True)
        self.assertLess(max(p95, loading), 100)
        self.assertGreater(elapsed, loading)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Playground)
    planned = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped or result.testsRun != planned or planned < 20:
        raise SystemExit(1)
