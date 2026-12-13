import assert from "node:assert/strict";
import service from "./site.mjs";
const calls = [];
globalThis.fetch = async (url, options) => {
  calls.push([url, options]);
  return new Response("test", { headers: { "set-cookie": "unused" } });
};
const visit = (path, options) => service.fetch(new Request("https://yople.org" + path, options));
const directory = await visit("/.well-known/api-catalog?q=fiction", {headers: {cookie: "unused"}});
assert.equal(directory.headers.get("content-type"), "application/linkset+json");
assert.equal(directory.headers.get("set-cookie"), null);
assert.equal(directory.headers.get("access-control-allow-origin"), "*");
assert.equal(calls[0][0], "https://sipyourdrink-ltd.github.io/yople/api-catalog.json");
assert.equal(calls[0][1].headers, undefined);
assert.equal((await visit("/legal")).headers.get("location"), "https://yople.org/legal/");
assert.equal((await visit("//other.example/")).status, 404);
assert.equal((await visit("/", {method: "POST"})).status, 405);
assert.equal((await visit("/mcp")).status, 405);
assert.equal((await visit("/index.json", {method: "OPTIONS"})).status, 204);
assert.equal((await service.fetch(new Request("https://www.yople.org/agents.html"))).headers.get("location"),
  "https://yople.org/agents.html");
assert.equal(calls.length, 1);
assert.equal((await visit("/yople.zip", {method:"HEAD"})).body, null);
assert.match((await visit("/llms.txt")).headers.get("x-robots-tag"), /noindex/);
globalThis.fetch = async () => new Response(null, { status: 404 });
assert.equal((await visit("/missing")).status, 404);
console.log("PASS site routing");
