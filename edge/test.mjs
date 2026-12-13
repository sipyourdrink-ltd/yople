// node edge/test.mjs [dist]                  test without any network calls
// node edge/test.mjs --bundle dist > bundle.mjs    freeze validated public data
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import worker from "./worker.mjs";

const digest = raw => createHash("sha256").update(raw).digest("hex");
const marker = "/* YOPLE_SNAPSHOT */ null";
const endpoint = "https://yople.org/mcp";
const legacy = "2025-11-25", current = "2026-07-28";
const ns = "io.modelcontextprotocol/";
const headers = { "Content-Type": "application/json", Accept: "application/json, text/event-stream" };
const moduleText = readFileSync(new URL("./worker.mjs", import.meta.url), "utf8");
function bundle(read) {
  const index = JSON.parse(read("index.json"));
  assert.equal(index.version, 1);
  const cards = Object.create(null);
  const workflows = index.workflows.map(({ id, kind, sha256, path, scenarios }) => {
    assert.match(id, /^[a-z0-9]+(-[a-z0-9]+)*$/);
    assert(!Object.hasOwn(cards, id));
    assert.equal(path, "workflows/" + id + ".json");
    const raw = read(path);
    assert.equal(digest(raw), sha256, id);
    const card = JSON.parse(raw, (key, value) => {
      assert(!["answers", "answer", "answer_key", "solution", "gap", "check"].includes(key));
      return value;
    });
    assert.equal(card.id, id);
    assert.deepEqual(card.scenarios, scenarios);
    cards[id] = raw;
    return { id, kind, sha256, path, scenarios };
  });
  assert(workflows.length && moduleText.includes(marker));
  const source = moduleText.replace(marker, () => JSON.stringify({ workflows, cards }));
  assert(Buffer.byteLength(source) < 700000, "Review bundle size");
  return { source, workflows };
}

const bundling = process.argv[2] === "--bundle";
const dir = process.argv[bundling ? 3 : 2];
const id = "seed-to-news-draft";
const scenarios = [{ title: "Draft news", department: "editorial" }];
const raw = JSON.stringify({ id, scenarios, stages: [], case: "Demo" });
const row = { id, kind: "brief", path: "workflows/" + id + ".json", sha256: digest(raw), scenarios };
const index = { version: 1, workflows: [row], answers: ["NEVER_EXPOSE"] };
const files = { "index.json": JSON.stringify(index), [row.path]: raw };
if (bundling) assert(dir, "Pass a dist directory");
const { source, workflows } = bundle(path => dir ? readFileSync(join(dir, path), "utf8") : files[path]);
assert(!source.includes("NEVER_EXPOSE"));
const frozen = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
const calls = [];
let redirectPath;
globalThis.fetch = async (url, init) => {
  calls.push(url);
  assert.equal(init.redirect, "manual");
  assert.equal(init.headers, undefined);
  const base = "https://sipyourdrink-ltd.github.io/yople/";
  assert(url.startsWith(base));
  const path = url.slice(base.length);
  if (path === redirectPath) return new Response(files[path], {
    status: 302, headers: { Location: "https://example.org/redirected" }
  });
  return new Response(files[path]);
};

async function send(server, method, params = {}, options = {}) {
  const h = { ...headers, "MCP-Protocol-Version": legacy };
  if (options.modern) {
    h["MCP-Protocol-Version"] = current;
    h["Mcp-Method"] = method;
    if (method === "tools/call") h["Mcp-Name"] = params.name;
    params = { ...params, _meta: { [ns + "protocolVersion"]: current, [ns + "clientInfo"]: { name: "test", version: "1" } } };
  }
  if (method === "initialize") delete h["MCP-Protocol-Version"];
  const body = options.raw ?? JSON.stringify({ jsonrpc: "2.0", id: options.notify ? undefined : 0, method, params });
  const response = await server.fetch(new Request(endpoint, { method: "POST", headers: { ...h, ...options.headers }, body }));
  assert.equal(response.status, options.status ?? 200);
  if (!response.body) return;
  const out = await response.json();
  assert.equal(out.jsonrpc, "2.0");
  if (out.result) {
    assert.equal(out.id, 0);
    if (options.modern) assert.equal(out.result.resultType, "complete");
  }
  return out;
}
const call = (s, name, args, opts) => send(s, "tools/call", { name, arguments: args }, opts);
const get = (s, id, opts) => call(s, "get_workflow", { id }, opts);
const search = async (s, query) => (await call(s, "search_workflows", { query })).result.structuredContent.rows;
const modern = { modern: true };
assert.equal((await send(worker, "initialize", { protocolVersion: legacy })).result.protocolVersion, legacy);
await send(worker, "notifications/initialized", {}, { notify: true, status: 202 });
assert.equal((await send(worker, "server/discover", {}, modern)).result.supportedVersions[0], current);
assert.equal((await send(worker, "tools/list", {}, modern)).result.cacheScope, "public");
assert.deepEqual((await send(worker, "tools/list")).result.tools.map(t => t.name), ["search_workflows", "get_workflow"]);
assert.equal((await send(worker, "missing", {}, { ...modern, status: 404 })).error.code, -32601);
assert.equal((await get(worker, id, { ...modern, headers: { "Mcp-Name": "wrong" }, status: 400 })).error.code, -32020);
assert.equal((await send(worker, "ping", {}, { headers: { "MCP-Protocol-Version": "1900-01-01" }, status: 400 })).error.code, -32022);
assert.equal((await send(worker, "ping", {}, { raw: "[1]", status: 400 })).error.code, -32600);
assert.equal((await send(worker, "ping", {}, { raw: "{", status: 400 })).error.code, -32700);
await send(worker, "ping", {}, { raw: "x".repeat(33000), status: 413 });
await send(worker, "ping", {}, { headers: { origin: "https://invalid.example" }, status: 403 });
assert.equal((await worker.fetch(new Request(endpoint))).status, 405);
assert.equal((await get(worker, "../answers")).error.code, -32602);
assert.equal((await call(worker, "search_workflows", { query: "news", limit: 10 })).error.code, -32602);
assert.equal(calls.length, 0);
assert.deepEqual(await search(worker, "xqxz"), []);
assert.equal((await search(worker, "новости"))[0].id, id);
assert.equal((await get(worker, "unknown")).result.isError, true);
assert.equal((await get(worker, id, modern)).result.structuredContent.id, id);
assert.equal(calls.length, 5);
assert(!calls.some(url => url.includes("xqxz") || url.includes("unknown")));
// Reject a redirect even with a valid JSON body and never follow its Location.
for (const [path, expectedCalls] of [["index.json", 1], [row.path, 2]]) {
  redirectPath = path;
  calls.length = 0;
  assert.equal((await get(worker, id)).result.isError, true);
  assert.equal(calls.length, expectedCalls);
}
redirectPath = undefined;
assert.equal((await get(worker, id)).result.structuredContent.id, id);
files[row.path] += " ";
assert.equal((await get(worker, id)).result.isError, true);
assert.throws(() => bundle(path => files[path]));
calls.length = 0;
for (const row of workflows) {
  assert.equal((await search(frozen.default, row.id))[0].id, row.id);
  const result = (await get(frozen.default, row.id, modern)).result;
  assert.equal(result.structuredContent.id, row.id);
  assert.deepEqual(JSON.parse(result.content[0].text), result.structuredContent);
}
assert.equal(calls.length, 0);
console.error("PASS: MCP HTTP fixtures,", workflows.length, "frozen cards,", Buffer.byteLength(source), "bytes, zero frozen fetches.");
if (bundling) process.stdout.write(source);
