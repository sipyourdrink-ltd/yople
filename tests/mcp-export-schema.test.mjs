import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import test from "node:test";
import worker from "../edge/worker.mjs";
import { portableEnvelope, portableMime, renderPortable } from "../shared/portable.mjs";

const version = "2026-07-28", ns = "io.modelcontextprotocol/";
const snapshot = "b".repeat(64);
const source = "https://github.com/example/fixtures/tree/" + "a".repeat(40);
const context = { snapshot, source, original_source: source, source_verified: false,
  license: "Apache-2.0", notices: [] };
const folders = { company: "companies", graph: "graphs", enterprise: "enterprises",
  sop: "sops", role: "roles", workflow: "workflows" };
const fixtures = Object.entries(folders).map(([kind, folder]) => {
  const id = "sample-" + kind;
  const data = { [kind === "role" ? "role" : "id"]: id, title: "Synthetic example", nodes: [] };
  const raw = JSON.stringify(data);
  const row = { kind, id, path: folder + "/" + id + ".json",
    sha256: createHash("sha256").update(raw).digest("hex"), url: "https://yople.org/" + folder + "/" + id };
  return { row, data, raw };
});

async function send(method, params, modern) {
  const headers = { "Content-Type": "application/json", Accept: "application/json, text/event-stream" };
  if (modern) {
    headers["MCP-Protocol-Version"] = version;
    headers["Mcp-Method"] = method;
    if (params.name) headers["Mcp-Name"] = params.name;
    params = { ...params, _meta: { [ns + "protocolVersion"]: version, [ns + "clientCapabilities"]: {} } };
  }
  const response = await worker.fetch(new Request("https://yople.org/mcp", {
    method: "POST", headers, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params })
  }), { YOPLE_SOURCE: "https://fixtures.invalid/" });
  assert.equal(response.status, 200);
  return (await response.json()).result;
}

function assertSchemaMatches(schema, value) {
  assert.equal(schema.type, "object");
  for (const name of schema.required) assert(Object.hasOwn(value, name), name);
  for (const [name, spec] of Object.entries(schema.properties)) {
    assert.equal(spec.type === "integer" ? Number.isInteger(value[name]) : typeof value[name] === spec.type, true, name);
    if (spec.const !== undefined) assert.equal(value[name], spec.const, name);
    if (spec.enum) assert(spec.enum.includes(value[name]), name);
    if (spec.pattern) assert.match(value[name], new RegExp(spec.pattern), name);
    if (spec.format === "uri") assert.equal(new URL(value[name]).href, value[name]);
  }
}

test("hosted export schema covers every existing kind and format on both MCP wire paths", async t => {
  const files = new Map(fixtures.map(({ row, raw }) => [row.path, raw]));
  files.set("library.json", JSON.stringify({ snapshot, records: fixtures.map(f => f.row) }));
  files.set("exports/v1/context.json", JSON.stringify(context));
  const fetches = [];
  t.mock.method(globalThis, "fetch", async address => {
    const url = new URL(address);
    assert.equal(url.origin, "https://fixtures.invalid");
    const path = url.pathname.slice(1);
    if (path === "summaries/parts.json") return new Response(null,{status:404});
    assert(files.has(path), path);
    fetches.push(path);
    return new Response(files.get(path));
  });
  let firstSchema;
  for (const modern of [false, true]) {
    const beforeList = fetches.length;
    const listing = await send("tools/list", {}, modern);
    assert.equal(fetches.length, beforeList);
    const schema = listing.tools.find(tool => tool.name === "export_record").outputSchema;
    assert.deepEqual(schema.required.toSorted(), ["schema_version", "kind", "id", "format", "media_type", "snapshot", "sha256", "url", "content"].toSorted());
    assert.equal(schema.additionalProperties, true);
    assert.equal(schema.properties.content.type, "string");
    assert.deepEqual(schema.properties.kind.enum.toSorted(), Object.keys(folders).toSorted());
    if (firstSchema) assert.deepEqual(schema, firstSchema);
    firstSchema = schema;
    for (const { row, data } of fixtures) for (const format of ["json", "yaml", "md"]) {
      const result = await send("tools/call", { name: "export_record", arguments: { kind: row.kind, id: row.id, format } }, modern);
      assert(!result.isError);
      const value = result.structuredContent;
      assertSchemaMatches(schema, value);
      assert.deepEqual(JSON.parse(result.content[0].text), value);
      assert.deepEqual(value, { schema_version: 1, kind: row.kind, id: row.id, format,
        media_type: portableMime[format], snapshot, sha256: row.sha256, url: row.url,
        content: renderPortable(portableEnvelope(row, data, context), format) });
    }
    const absent = await send("tools/call", { name: "export_record", arguments: { kind: "graph", id: "missing", format: "json" } }, modern);
    assert.equal(absent.isError, true);
    assert.equal(absent.structuredContent, undefined);
    assert.equal(absent.content[0].text, "Unknown catalog ID");
  }
});
