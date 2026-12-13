import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import docs from "../edge/docs.mjs";

const base = "https://docs.yople.org";
const mirror = "https://sipyourdrink-ltd.github.io/yople/manual/";
const get = (path, options) => docs.fetch(new Request(base + path, options));
const upstream = () => new Response("docs", { headers: {
  "Set-Cookie": "not-public", "ETag": '"docs-v1"', "Content-Type": "text/plain"
} });

test("all Markdown files have a canonical page and an alternate representation", async t => {
  const mock = t.mock.method(globalThis, "fetch", upstream);
  for (const file of readdirSync(new URL("../docs-site/content/", import.meta.url)).filter(p => p.endsWith(".md"))) {
    const path = file === "index.md" ? "/" : "/" + file.slice(0, -3) + "/";
    const page = await get(path);
    assert.equal(page.status, 200);
    assert.equal(mock.mock.calls.at(-1).arguments[0], mirror + path.slice(1) + "index.html");
    assert.equal(page.headers.get("Vary"), "Accept");
    assert.ok(page.headers.get("Link").includes(base + "/" + file));
    for (const url of [path, "/" + file]) {
      const md = await get(url, { headers: { Accept: "text/markdown" } });
      assert.equal(md.status, 200);
      assert.match(md.headers.get("Content-Type"), /^text\/markdown/);
      assert.equal(mock.mock.calls.at(-1).arguments[0], mirror + file);
    }
  }
});

test("redirects stay canonical and invalid paths or methods never reach Pages", async t => {
  const mock = t.mock.method(globalThis, "fetch", upstream);
  for (const [path, target] of [["/en/latest/", "/"], ["/en/latest/start/", "/start/"], ["/api?x=1", "/api/?x=1"], ["/offline/index.html", "/offline/"]]) {
    const page = await get(path);
    assert.equal(page.status, 308);
    assert.equal(page.headers.get("Location"), base + target);
  }
  for (const path of ["//example.com", "/unknown/", "/assets/.git/config", "/assets/a%2fsecret.css", "/index.json", "/assets/a..b.js"])
    assert.equal((await get(path)).status, 404);
  assert.equal((await get("/", { method: "POST" })).status, 405);
  assert.equal(mock.mock.callCount(), 0);
});

test("upstream request is fixed, omits all client headers, and supports HEAD and ETags", async t => {
  const mock = t.mock.method(globalThis, "fetch", upstream);
  const page = await get("/api/?private=example", { method: "HEAD", headers: {
    Cookie: "test", Authorization: "test", Accept: "text/markdown;q=0.3,text/html"
  } });
  const [url, options] = mock.mock.calls[0].arguments;
  assert.equal(url, mirror + "api/index.html");
  assert.equal(options.method, "HEAD");
  assert.equal(options.redirect, "manual");
  assert.equal(options.headers, undefined);
  assert.equal(page.body, null);
  assert.equal(page.headers.get("Set-Cookie"), null);
  assert.equal((await get("/", { headers: { "If-None-Match": 'W/"docs-v1"' } })).status, 304);
});

test("search and assets use explicit media types and fixed paths", async t => {
  const mock = t.mock.method(globalThis, "fetch", upstream);
  for (const [file, type] of [
    ["assets/guide.css", "text/css"], ["assets/yople.svg", "image/svg+xml"],
    ["assets/javascripts/workers/search.a7633da7.min.js", "text/javascript"],
    ["search/search_index.json", "application/json"], ["llms.txt", "text/plain"], ["sitemap.xml", "application/xml"]
  ]) {
    const page = await get("/" + file);
    assert.ok(page.headers.get("Content-Type").startsWith(type));
    assert.equal(mock.mock.calls.at(-1).arguments[0], mirror + file);
  }
});

test("upstream redirects and error bodies never propagate", async t => {
  const mock = t.mock.method(globalThis, "fetch", () => Response.redirect("https://example.com"));
  assert.equal((await get("/")).status, 502);
  mock.mock.mockImplementation(() => new Response("details", { status: 404 }));
  assert.equal((await get("/")).status, 404);
  mock.mock.mockImplementation(() => { throw new Error("test"); });
  assert.equal((await get("/")).status, 503);
});
