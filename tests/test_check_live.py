"""Run the live check against a small site on this machine."""

import contextlib
import hashlib
import http.server
import io
import json
import re
import threading
import unittest
from pathlib import Path
from unittest import mock

from scripts import check_live

GRAPH = check_live.GRAPH
FILES = {
    "index.html": b"<p>Library</p>",
    "manual/index.html": b"<p>Manual</p>",
    GRAPH + ".json": b'{"id": "harvest-network"}',
    check_live.PARTS: b'{"snapshot": "new"}',
}


def digest(body):
    return hashlib.sha256(body).hexdigest()


SUMS = "".join(f"{digest(body)}  {name}\n" for name, body in FILES.items()).encode()


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        self.server.requested.append(self.path)
        status, kind, body = self.server.answers.get(self.path, (404, "text/plain", b""))
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Location", "/")
        self.end_headers()
        self.wfile.write(body)

    do_POST = do_GET

    def log_message(self, *_):
        pass


class LiveCheckTests(unittest.TestCase):
    def setUp(self):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.site = f"http://127.0.0.1:{server.server_port}"
        api = json.dumps({"snapshot": "new"}).encode()
        record = json.dumps({"result": {"structuredContent": {"sha256": digest(FILES[GRAPH + ".json"])}}}).encode()
        self.good = {
            "/SHA256SUMS": (200, "text/plain", SUMS),
            "/": (200, "text/html", FILES["index.html"]),
            f"/{GRAPH}.json": (200, "application/json", FILES[GRAPH + ".json"]),
            f"/{check_live.PARTS}": (200, "application/json", FILES[check_live.PARTS]),
            "/docs/": (200, "text/html", FILES["manual/index.html"]),
            "/api/v1/health": (200, "application/json", api),
            f"/api/v1/{GRAPH}": (200, "application/json", api),
            "/mcp": (200, "application/json", record),
        }
        self.answers = server.answers = dict(self.good)
        self.requested = server.requested = []
        pages = {"/": "index.html", f"/{GRAPH}.json": GRAPH + ".json", f"/{check_live.PARTS}": check_live.PARTS}
        settings = dict(SITE=self.site, DOCS=self.site + "/docs", API=self.site + "/api", PAGES=pages,
                        MANUAL={"/": "manual/index.html"})
        patch = mock.patch.multiple(check_live, **settings)
        patch.start()
        self.addCleanup(patch.stop)

    def check(self, *arguments):
        """Return the exit code and what was printed. Failures that are still retried go to self.log."""
        output, self.log, code = io.StringIO(), io.StringIO(), 0
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(self.log):
            try:
                check_live.main(arguments)
            except SystemExit as stop:
                code = stop.code
        return code, output.getvalue()

    def test_matching_site_passes(self):
        self.assertEqual(self.check("--build", digest(SUMS)), (0, "PASS 7 addresses match the published build\n"))

    def test_each_problem_is_reported_with_its_address(self):
        page = FILES["index.html"]
        cases = {
            "changed": ("/", (200, "text/html", b"<p>Other</p>"), "differs from index.html"),
            "missing": ("/", (404, "text/html", page), "404"),
            "redirected": ("/", (302, "text/html", page), "302"),
            "error page": (f"/{GRAPH}.json", (200, "text/html", page), "has type text/html, expected application/json"),
            "manual": ("/docs/", (200, "text/html", page), "differs from manual/index.html"),
            "broken API": ("/api/v1/health", (200, "application/json", b"{"), "Expecting property name"),
            "empty API": ("/api/v1/health", (200, "application/json", b"null"), "NoneType"),
            "old API": (f"/api/v1/{GRAPH}", (200, "application/json", b'{"snapshot": "old"}'),
                        "has catalog snapshot old, the site has new"),
            "old MCP": ("/mcp", (200, "application/json", b'{"result": {}}'), f"get_record does not return {GRAPH}"),
        }
        for name, (path, answer, reason) in cases.items():
            with self.subTest(name):
                self.answers |= self.good | {path: answer}
                code, output = self.check()
                self.assertEqual(code, 1)
                self.assertEqual(output.count("\n"), 1, output)
                self.assertTrue(output.startswith(f"FAIL {self.site}{path} "), output)
                self.assertIn(reason, output)

    def test_previous_build_is_reported_once(self):
        code, output = self.check("--build", "0" * 64)
        self.assertEqual(code, 1)
        self.assertEqual(output, f"FAIL {self.site}/SHA256SUMS serves build {digest(SUMS)}, expected {'0' * 64}\n")
        self.assertEqual(self.requested, ["/SHA256SUMS"])

    def test_waits_for_caches_and_repeats_only_what_failed(self):
        self.answers["/"] = (200, "text/html", b"<p>Cached</p>")
        with mock.patch.object(check_live.time, "sleep", side_effect=lambda _: self.answers.update(self.good)):
            code, output = self.check("--wait", "60")
        self.assertEqual((code, output[:4]), (0, "PASS"))
        self.assertEqual([self.requested.count(path) for path in ("/", "/docs/", "/mcp")], [2, 1, 1])

    def test_a_failure_is_logged_once_while_the_check_still_waits(self):
        self.answers["/"] = (200, "text/html", b"<p>Cached</p>")
        logs = []

        def wait(_):
            logs.append(self.log.getvalue())
            if len(logs) == 2:
                self.answers.update(self.good)

        with mock.patch.object(check_live.time, "sleep", side_effect=wait):
            self.assertEqual(self.check("--wait", "60")[0], 0)
        self.assertEqual(logs, [f"not yet: {self.site}/ differs from index.html in the published build\n"] * 2)

    def test_other_address_is_checked_without_manual_and_api(self):
        self.answers["/docs/"] = self.answers["/api/v1/health"] = (500, "text/plain", b"")
        self.assertEqual(self.check("--site", self.site), (0, "PASS 4 addresses match the published build\n"))


class PageListTests(unittest.TestCase):
    def test_every_page_the_worker_names_is_checked(self):
        source = (Path(__file__).resolve().parents[1] / "edge/site.mjs").read_text(encoding="utf-8")
        pages = dict(re.findall(r'\["(/[a-z]*)", "([a-z/]+\.html)"\]', source))
        self.assertGreater(len(pages), 10)
        self.assertLessEqual(pages.items(), check_live.PAGES.items())


if __name__ == "__main__":
    unittest.main()
