// Exercise the two existing read-only interfaces against one local distribution.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import api from "../build/api.mjs";
import mcp from "../edge/worker.mjs";

const read = path => JSON.parse(readFileSync(path));
const { snapshot, records } = read("dist/library.json");
const byId = new Map(records.filter(r => r.kind === "workflow").map(r => [r.id, r]));
const source = read("fieldwork/references.json");
const rate = { RATE: { limit: async () => ({ success: true }) } };

async function rest(path) {
  const request = new Request("https://api.yople.org/v1/" + path,
    { headers: { "CF-Connecting-IP": "192.0.2.42" } });
  const response = await api.fetch(request, rate);
  assert.equal(response.status, 200);
  const result = await response.json();
  assert.equal(result.snapshot, snapshot);
  return result;
}

async function tool(name, args) {
  const response = await mcp.fetch(new Request("https://yople.org/mcp", {
    method: "POST",
    headers: { "Content-Type": "application/json", "MCP-Protocol-Version": "2025-11-25",
      Accept: "application/json, text/event-stream" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name, arguments: args } })
  }));
  assert.equal(response.status, 200);
  return (await response.json()).result.structuredContent;
}

test("Fieldwork search returns catalog records only. Evidence stays in the detail view", async t => {
  const origin = "https://sipyourdrink-ltd.github.io/yople/";
  t.mock.method(globalThis, "fetch", async url => {
    assert(url.startsWith(origin));
    const path = url.slice(origin.length);
    assert(/^summaries\/parts(?:\/[a-f0-9]{64})?\.json$/.test(path) || Array.from(byId.values(), r => r.path).includes(path));
    return new Response(readFileSync("dist/" + path), {headers: {"Content-Type": "application/json"}});
  });
  const search = read("dist/summaries/catalog.search.json");
  assert.equal(search.snapshot, snapshot);
  assert.deepEqual(search.records, records);
  const indexText = JSON.stringify(search);
  for (const [id, item] of Object.entries(source)) {
    for (const ref of item.references) assert(!indexText.includes(ref.url), id);
    const card = byId.get(id);
    assert(card);
    assert.equal(card.url, "https://yople.org/workflows/" + id);
    const list = await rest("search?kind=workflow&q=" + encodeURIComponent(id));
    const matches = await tool("search_library", { kind: "workflow", query: id });
    assert.equal(matches?.snapshot, snapshot, id);
    for (const rows of [list.items, matches.rows]) {
      assert.equal(rows[0].id, id);
      for (const row of rows) {
        assert.equal(row.kind, "workflow");
        const { path, ...metadata } = byId.get(row.id);
        assert.deepEqual(row, rows === list.items ? metadata : { ...metadata, path });
        assert(!Object.hasOwn(row, "references"));
      }
    }
    const doc = read("dist/" + card.path);
    for (const located of [await rest("workflows/" + id), await tool("get_record", { kind: "workflow", id })]) {
      assert.equal(located.sha256, card.sha256);
      assert.equal(located.url, card.url);
      assert.deepEqual(located.data, doc);
      assert.deepEqual(located.data.references, item.references.map(r => r.url));
      assert(!Object.hasOwn(located.data, "answer"));
    }
  }
  const absent = "xyznotacatalogitem83041";
  assert.deepEqual((await rest("search?q=" + absent)).items, []);
  assert.deepEqual((await tool("search_library", { query: absent })).rows, []);
});

test("Agent exercise keywords reach REST and both MCP tools while topics remain departments", async t => {
  t.mock.method(globalThis, "fetch", async url => {
    const path = new URL(url).pathname.slice("/yople/".length);
    assert.equal(url, "https://sipyourdrink-ltd.github.io/yople/" + path);
    assert.match(path, /^summaries\/parts(?:\/[a-f0-9]{64})?\.json$/);
    return new Response(readFileSync("dist/" + path));
  });
  for (const [id, terms] of [
    ["review-export-field-boundary", ["undeclared fields", "лишние поля"]],
    ["inventory-root-overlap", ["overlapping directories", "двойной учёт"]]
  ]) {
    const record = byId.get(id);
    assert.deepEqual(record.topics, ["agent-operations"]);
    for (const query of [id, ...terms]) {
      const response = await rest("search?kind=workflow&limit=3&q=" + encodeURIComponent(query));
      const library = await tool("search_library", {kind:"workflow", query, limit:3});
      const workflows = await tool("search_workflows", {query, limit:3});
      const ids = response.items.map(row => row.id);
      assert.equal(ids[0], id);
      const {path: recordPath, ...metadata} = record;
      assert.equal(recordPath, "workflows/" + id + ".json");
      assert.deepEqual(response.items[0], metadata);
      assert.deepEqual(library.rows[0], record);
      for (const result of [library, workflows]) {
        assert.equal(result.snapshot, snapshot);
        assert.deepEqual(result.rows.map(row => row.id), ids);
        assert.equal(result.fallback, response.fallback);
      }
    }
  }
});
