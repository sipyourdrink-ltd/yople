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
    assert(["index.json", "library.json", ...Array.from(byId.values(), r => r.path)].includes(path));
    return new Response(readFileSync("dist/" + path), {headers: {"Content-Type": "application/json"}});
  });
  for (const [id, item] of Object.entries(source)) {
    const card = byId.get(id);
    assert(card);
    assert.equal(card.url, "https://yople.org/workflows/" + id);
    const list = await rest("search?kind=workflow&q=" + encodeURIComponent(id));
    const matches = await tool("search_library", { kind: "workflow", query: id });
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
