"""Compare the live site with the build that was published. Uses only the standard library.

Run as python -B -m scripts.check_live. Add --site http://127.0.0.1:4321 for the local preview.
"""
import argparse
from functools import partial
import hashlib
import json
from pathlib import PurePosixPath
import sys
import time
import urllib.error
import urllib.request

from .release_assets import require

SITE = "https://yople.org"
DOCS = "https://docs.yople.org"
API = "https://api.yople.org"
PAUSE = 10
GRAPH = "graphs/harvest-network"
WORKFLOW = "workflows/seed-to-news-draft"
PARTS = "summaries/parts.json"
# Public path and the file behind it, for every named page in edge/site.mjs and the main downloads.
# The exchange Worker answers /exchange.json itself, so that file is not compared.
PAGES = {
    "/": "index.html",
    **{f"/{name}": f"{name}.html" for name in ("about", "agents", "automations", "playground", "procedures", WORKFLOW)},
    **{f"/{name}": f"{name}/index.html"
       for name in ("companies", "departments", "enterprises", "graphs", "legal", "roles", "sops")},
    **{f"/{name}": f"legal/{name}/index.html" for name in ("attribution", "privacy", "terms")},
    **{f"/{name}/": f"{name}/index.html" for name in ("exchange", "press", "hi", "ru", "zh-hans")},
    **{f"/{name}": f"{name}.html" for name in ("ru/agents", "ru/playground")},
    **{f"/{name}": name for name in (
        "SKILL.md", "index.json", "library.json", "llms.txt", "openapi.json", "robots.txt", "sitemap.xml", "yople.zip",
        PARTS, GRAPH + ".json", WORKFLOW + ".json", WORKFLOW + ".md")},
    "/.well-known/api-catalog": "api-catalog.json",
}
MANUAL = {"/": "manual/index.html", "/api/": "manual/api/index.html"}
TYPES = {".html": "text/html", ".json": "application/json", ".md": "text/markdown", ".txt": "text/plain",
         ".xml": "application/xml"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


opener = urllib.request.build_opener(NoRedirect)


def get(url, message=None):
    """Read one address. An error status or a redirect raises. The header keeps the check out of usage counts."""
    headers = {"User-Agent": "yople-live-check", "X-Yople-Probe": "1", "Content-Type": "application/json"}
    data = message and json.dumps(message).encode()
    with opener.open(urllib.request.Request(url, data, headers), timeout=60) as response:
        return response.headers.get_content_type(), response.read()


def check_manifest(files, build, url):
    body = get(url)[1]
    served = hashlib.sha256(body).hexdigest()
    require(build in (None, served), f"serves build {served}, expected {build}")
    files.update(line.split("  ", 1)[::-1] for line in body.decode().splitlines())


def check_file(files, name, url):
    require(name in files, f"{name} is not in the published build")
    kind, body = get(url)
    expected = "application/linkset+json" if name == "api-catalog.json" else TYPES.get(PurePosixPath(name).suffix, kind)
    require(kind == expected, f"has type {kind}, expected {expected}")
    require(hashlib.sha256(body).hexdigest() == files[name], f"differs from {name} in the published build")
    return body


def check_snapshot(site_parts, url):
    """Compare with a catalog that matches the build. A cached one could agree with an old API."""
    expected = json.loads(site_parts())["snapshot"]
    found = json.loads(get(url)[1]).get("snapshot")
    require(found == expected, f"has catalog snapshot {found}, the site has {expected}")


def check_mcp(files, url):
    kind, name = GRAPH.split("/")
    call = {"name": "get_record", "arguments": {"kind": kind.removesuffix("s"), "id": name}}
    answer = json.loads(get(url, {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": call})[1])
    found = answer.get("result", {}).get("structuredContent", {}).get("sha256")
    require(found == files.get(GRAPH + ".json"), f"get_record does not return {GRAPH} from the published build")


def failures(checks, deadline):
    """Repeat the failing checks until the deadline. Return what is still wrong at each address.

    A new reason is logged at once, so the log names the address even if the job is stopped before the end.
    """
    logged = {}
    while True:
        wrong = {}
        for url, check in checks.items():
            try:
                check(url)
            except Exception as error:  # an answer of any other shape is a failure of this address too
                wrong[url] = str(error) or repr(error)
                if logged.get(url) != wrong[url]:
                    logged[url] = wrong[url]
                    print(f"not yet: {url} {wrong[url]}", file=sys.stderr, flush=True)
        if not wrong or time.monotonic() >= deadline:
            return wrong
        time.sleep(PAUSE)
        checks = {url: checks[url] for url in wrong}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--build", help="digest that verify_dist.py printed for the published build")
    parser.add_argument("--site", help="check only this address, without the manual and the API")
    parser.add_argument("--wait", type=int, default=0, metavar="SECONDS", help="how long caches may serve the old build")
    options = parser.parse_args(argv)
    site = options.site or SITE
    deadline = time.monotonic() + options.wait
    files = {}
    checks = {site + path: partial(check_file, files, name) for path, name in PAGES.items()}
    checks[site + "/mcp"] = partial(check_mcp, files)
    if not options.site:
        checks |= {DOCS + path: partial(check_file, files, name) for path, name in MANUAL.items()}
        site_parts = partial(check_file, files, PARTS, f"{site}/{PARTS}")
        checks |= {API + path: partial(check_snapshot, site_parts) for path in ("/v1/health", "/v1/" + GRAPH)}
    wrong = failures({site + "/SHA256SUMS": partial(check_manifest, files, options.build)}, deadline)
    wrong = wrong or failures(checks, deadline)
    for url, reason in wrong.items():
        print(f"FAIL {url} {reason}")
    if wrong:
        sys.exit(1)
    print(f"PASS {len(checks)} addresses match the published build")


if __name__ == "__main__":
    main()
