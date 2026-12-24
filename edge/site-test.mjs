import assert from "node:assert/strict";
import service from "./site.mjs";

const host = "https://yople.org";
const mirror = "https://sipyourdrink-ltd.github.io/yople/";
const calls = [];
globalThis.fetch = async (url, options) => {
  calls.push([url, options]);
  assert.equal(options.redirect, "manual");
  assert.equal(options.headers, undefined);
  return new Response("test", { headers: { "set-cookie": "unused", etag: '"abc"' } });
};
const visit = (path, options) => service.fetch(new Request(host + path, options));
async function expectAsset(path, file, options) {
  const before = calls.length;
  const response = await visit(path, options);
  assert.equal(response.status, 200, path);
  assert.equal(calls.length, before + 1, path);
  assert.equal(calls.at(-1)[0], mirror + file, path);
  assert.equal(response.headers.get("location"), null);
  assert.match(response.headers.get("cache-control"), /no-transform/);
  return response;
}

await expectAsset("/automations/receive/n8n.json", "automations/receive/n8n.json");
await expectAsset("/automations/receive.zip", "automations/receive.zip");

const routes = [
  ["/procedures", "procedures.html", ["/procedures.html", "/procedures/"]],
  ["/automations", "automations.html", ["/automations.html", "/automations/"]],
  ["/", "index.html", ["/index.html"]],
  ["/departments", "departments/index.html", ["/departments/", "/departments/index.html"]],
  ["/departments/privacy", "departments/privacy.html", ["/departments/privacy.html", "/departments/privacy/"]],
  ["/workflows/seed-to-news-draft", "workflows/seed-to-news-draft.html", ["/workflows/seed-to-news-draft.html", "/workflows/seed-to-news-draft/"]],
  ["/agents", "agents.html", ["/agents.html", "/agents/"]],
  ["/playground", "playground.html", ["/playground.html", "/playground/"]],
  ...["ru", "zh-hans", "hi"].map(lang=>["/"+lang+"/playground",lang+"/playground.html",["/"+lang+"/playground.html","/"+lang+"/playground/"]]),
  ["/press/", "press/index.html", ["/press", "/press.html", "/press/index.html"]],
  ["/about", "about.html", ["/about.html", "/about/"]],
  ["/legal", "legal/index.html", ["/legal/", "/legal/index.html", "/legal.html"]],
  ...["privacy", "terms", "attribution"].map(id => [
    "/" + id, "legal/" + id + "/index.html",
    ["/legal/" + id, "/legal/" + id + "/", "/legal/" + id + "/index.html", "/" + id + "/", "/" + id + ".html"]
  ])
];
for (const [clean, file, aliases] of routes) {
  const page = await expectAsset(clean + "?view=public", file);
  assert.match(page.headers.get("content-type"), /^text\/html/);
  const before = calls.length;
  for (const origin of [host, "https://www.yople.org", "http://www.yople.org", "http://yople.org"]) {
    for (const route of origin === host ? aliases : [...aliases, clean]) {
      const response = await service.fetch(new Request(origin + route + "?q=one%20two"));
      assert.equal(response.status, 308, route);
      assert.equal(response.headers.get("location"), host + clean + "?q=one%20two", route);
    }
  }
  assert.equal(calls.length, before);
}

assert.match((await visit("/playground")).headers.get("Content-Security-Policy"), /connect-src https:/);
assert.equal((await visit("/playground")).headers.get("Link"),
  '<https://yople.org/.well-known/api-catalog>; rel="api-catalog", <https://api.yople.org/openapi.json>; rel="service-desc"; type="application/json"');
assert(!((await visit("/")).headers.get("Content-Security-Policy").includes("connect-src https:")));

for (const route of ["/RU/AGENTS", "/RU/PLAYGROUND"]) {
  const response = await visit(route);
  assert.equal(response.status,308);
  assert.equal(response.headers.get("Location"),host+route.toLowerCase());
}
const detail = "/workflows/seed-to-news-draft";
for (const [accept, format] of [
  ["text/markdown", "md"],
  ["*/*, text/markdown; charset=utf-8", "md"],
  ["text/html, text/markdown;q=0.5", "html"],
  ["text/markdown;q=0", "html"],
  ["*/*", "html"],
]) {
  const page = await expectAsset(detail, detail.slice(1) + "." + format, { headers: { accept } });
  assert.equal(page.headers.get("vary"), "Accept");
  assert.match(page.headers.get("link"), /rel="api-catalog"/);
  assert.match(page.headers.get("link"), /rel="alternate"/);
  assert.equal(page.headers.get("content-type"), format === "md" ? "text/markdown; charset=utf-8" : "text/html; charset=utf-8");
  assert(page.headers.get("link").includes(host + detail + (format === "md" ? ">" : ".md>")));
}
const direct = await expectAsset(detail + ".md", detail.slice(1) + ".md");
assert.match(direct.headers.get("content-type"), /text\/markdown/);
assert.equal(direct.headers.get("vary"), null);
const api = await expectAsset(detail + ".json", detail.slice(1) + ".json", { headers: { accept: "text/markdown" } });
assert.match(api.headers.get("content-type"), /application\/json/);
for (const file of ["legal/legal.css", "discovery.css", "index.json", "departments.json", "departments/privacy.json", "openapi.json", "sitemap.xml"])
  await expectAsset("/" + file, file);
const directory = await expectAsset("/.well-known/api-catalog?q=fiction", "api-catalog.json", {headers: {cookie: "unused"}});
assert.equal(directory.headers.get("content-type"), "application/linkset+json");
assert.equal(directory.headers.get("set-cookie"), null);
assert.equal(directory.headers.get("access-control-allow-origin"), "*");
for (const [path, key] of [["/", "llms.txt"], ["/agents", "SKILL.md"], ["/graphs/harvest-network", "graphs/harvest-network.md"], ["/sops/sop-fin-01", "sops/sop-fin-01.md"]]) {
  const md = await expectAsset(path, key, { headers: { accept: "text/markdown" } });
  assert.match(md.headers.get("Content-Type"), /^text\/markdown/);
  assert.equal(md.headers.get("Content-Location"), host + "/" + key);
  assert.equal(md.headers.get("Vary"), "Accept");
}
const cached = await visit("/library.json", {headers:{"If-None-Match":'W/"abc"'}});
assert.equal(cached.status, 304);
assert.equal(cached.body, null);
assert.equal(cached.headers.get("ETag"), '"abc"');
assert.match((await visit("/yople-skill.zip")).headers.get("content-disposition"), /yople-skill/);
const before = calls.length;
assert.equal((await visit("//other.example/")).status, 404);
assert.equal((await visit("/", {method: "POST"})).status, 405);
assert.equal((await visit("/mcp")).status, 405);
const rpc = await visit("/mcp", { method: "POST", headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/list" }) });
assert.deepEqual((await rpc.json()).result.tools.map(t => t.name),
  ["search_workflows", "get_workflow", "search_library", "get_record", "export_record"]);
assert.equal((await visit("/index.json", {method: "OPTIONS"})).status, 204);
assert.equal(calls.length, before);
assert.equal((await visit("/yople.zip", {method:"HEAD"})).body, null);
assert.match((await visit("/llms.txt")).headers.get("x-robots-tag"), /noindex/);
globalThis.fetch = async () => new Response(null, { status: 404 });
assert.equal((await visit("/missing")).status, 404);

// A missing address offers browsers a way back. Every other client keeps the text reply.
const browser = "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8";
const missing = (path, accept, method = "GET") => visit(path, { method, headers: accept ? { accept } : {} });
const bodies = new Set();
for (const path of ["/procedure", "/ru/agent", "/workflows/wcag-release-gat", "/gone.html", "/procedures.",
  "/%3Cscript%3Ealert(1)%3C/script%3E", "/workflows/" + "a".repeat(240)]) {
  const page = await missing(path, browser);
  assert.equal(page.status, 404, path);
  assert.equal(page.headers.get("content-type"), "text/html; charset=utf-8", path);
  assert.equal(page.headers.get("cache-control"), "no-store", path);
  assert.equal(page.headers.get("vary"), "Accept", path);
  assert.equal(page.headers.get("x-content-type-options"), "nosniff", path);
  assert.equal(page.headers.get("referrer-policy"), "no-referrer", path);
  assert.match(page.headers.get("content-security-policy"), /^default-src 'none'/, path);
  const body = await page.text();
  for (const href of ["/", "/departments", "/procedures"]) assert(body.includes('<li><a href="' + href + '">'), href);
  for (const href of ["/ru/", "/zh-hans/", "/hi/"]) {
    assert(body.includes('<a href="' + href + '" lang='), href);
    assert.equal((await visit(href)).status, 404, "The stub origin has no pages, so " + href + " must not redirect");
  }
  bodies.add(body);
  const head = await missing(path, browser, "HEAD");
  assert.equal(head.status, 404, path);
  assert.equal(head.body, null, path);
  assert.deepEqual([...head.headers], [...page.headers], path);
}
assert.equal(bodies.size, 1, "The page must not depend on the requested path");
async function expectText(path, accept, message, method) {
  const reply = await missing(path, accept, method);
  assert.equal(reply.status, 404, path);
  assert.match(reply.headers.get("content-type"), /^text\/plain/, path + " " + accept);
  assert.equal(reply.headers.get("cache-control"), "no-store", path);
  assert.equal(await reply.text(), message, path);
  return reply;
}
for (const accept of [undefined, "*/*", "text/*", "application/json", "text/markdown", "text/html;q=0",
  "text/markdown, text/html, */*", "application/json, text/html;q=0.5"]) {
  const reply = await expectText("/workflows/gone", accept, "No such record");
  assert.equal(reply.headers.get("vary"), "Accept", accept);
}
for (const path of ["/workflows/gone.json", "/workflows/gone.md", "/gone.txt", "/gone.zip", "/.well-known/gone"])
  assert.equal((await expectText(path, browser, "No such record")).headers.get("vary"), null, path);
await expectText("/a..b", "*/*", "Unknown path");
await expectText("/a//b", browser, "Unknown path", "POST");
console.log("PASS site routing, redirects, HTML and Markdown negotiation, missing pages, assets and MCP");
