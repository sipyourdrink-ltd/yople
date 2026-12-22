// node edge/test.mjs [dist]                  test without any network calls
// node edge/test.mjs --bundle dist > bundle.mjs    freeze validated public data
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { gzipSync } from "node:zlib";
import worker from "./worker.mjs";
import {keywords} from "../shared/fields.mjs";
import { standalone as moduleText } from "./standalone.mjs";

const digest = raw => createHash("sha256").update(raw).digest("hex");
const marker = "/* YOPLE_SNAPSHOT */ null";
const endpoint = "https://yople.org/mcp";
const legacy = "2025-11-25", current = "2026-07-28";
const ns = "io.modelcontextprotocol/";
const headers = { "Content-Type": "application/json", Accept: "application/json, text/event-stream" };

// Node compresses the validated JSON at build time. The mirror needs only Web APIs.
// Z85 (https://rfc.zeromq.org/spec/32/) packs four compressed bytes into
// five string-safe ASCII characters. A separate digit records zero padding.
const alphabet = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-:+=^!/*?&<>()[]{}@%$#";
function encodeBlocks(bytes) {
  assert.equal(bytes.length % 4, 0);
  const output = Buffer.alloc(bytes.length / 4 * 5);
  for (let i = 0, at = 0; i < bytes.length; i += 4, at += 5) {
    let word = bytes.readUInt32BE(i);
    for (let j = 4; j >= 0; --j) {
      output[at + j] = alphabet.charCodeAt(word % 85);
      word = Math.floor(word / 85);
    }
  }
  return output.toString("ascii");
}

function decodeBlocks(text) {
  if (text.length % 5) throw Error("Truncated snapshot");
  const digits = new Map(Array.from(alphabet, (letter, i) => [letter, i]));
  const view = new DataView(new ArrayBuffer(text.length / 5 * 4));
  for (let i = 0, at = 0; i < text.length; i += 5, at += 4) {
    let word = 0;
    for (let j = 0; j < 5; j++) word = word * 85 + digits.get(text[i + j]);
    if (!Number.isInteger(word) || word > 0xffffffff) throw Error("Invalid snapshot block");
    view.setUint32(at, word);
  }
  return new Uint8Array(view.buffer);
}

function pack(text) {
  const raw = gzipSync(text, {level:9});
  const pad = (4 - raw.length % 4) % 4;
  return String(pad) + encodeBlocks(Buffer.concat([raw, Buffer.alloc(pad)]));
}

async function unpack(encoded) {
  if (!/^[0-3]/.test(encoded)) throw Error("Invalid snapshot header");
  const pad = Number(encoded[0]);
  const padded = decodeBlocks(encoded.slice(1));
  const end = padded.length - pad;
  if (end <= 0 || padded.subarray(end).some(Boolean)) throw Error("Invalid snapshot padding");
  const bytes = padded.subarray(0, end);
  const stream = new Response(bytes).body.pipeThrough(new DecompressionStream("gzip"));
  return new Response(stream).text();
}

// Store the original card bytes once. Rebuild the search fields from the same
// public inputs as the origin worker, retaining the published order and digests.
function restoreSnapshot({ entries, digests, records, ...rest }) {
  const cards = Object.create(null);
  entries.sort((a,b) => a[0] - b[0]);
  const workflows = entries.map(([index, kind, raw]) => {
    const sha256 = digests[index];
    const card = JSON.parse(raw);
    const { id, scenarios } = card;
    cards[id] = raw;
    return { id, kind, sha256, path: "workflows/" + id + ".json", scenarios, keywords: keywords(card) };
  });
  // Workflow entries already carry the bytes, identity and digest. The record
  // list needs only their positions. Preserve all other record kinds verbatim.
  const library = records.map(value => {
    if (!Number.isInteger(value)) return value;
    const {id, path, sha256, scenarios} = workflows[value];
    const topics = [...new Set(scenarios.map(s => s.department))].sort();
    return {id, kind:"workflow", path, sha256, title:scenarios[0].title,
      topics, url:"https://yople.org/workflows/" + id};
  });
  return { workflows, cards, records:library, ...rest };
}

// Keep one export for bundle.mjs. Initialize the original module and both search
// indexes on first use, sharing only the local decode across concurrent calls.
function mirror(encoded) {
  const entry = "export default {";
  assert.equal(moduleText.split(entry).length, 2);
  assert.equal(moduleText.split(marker).length, 2);
  const body = moduleText.replace(marker, "snapshot").replace(entry, "return {");
  return `const alphabet = ${JSON.stringify(alphabet)};
${decodeBlocks}
${unpack}
${keywords}
${restoreSnapshot}
function createMirror(snapshot) {
  if (!snapshot) throw Error("Missing frozen snapshot");
${body}
}
let ready;
export default {
  async fetch(request, env, context) {
    ready ??= unpack("${encoded}").then(text => createMirror(restoreSnapshot(JSON.parse(text)))).catch(error => {
      ready = undefined;
      throw error;
    });
    return (await ready).fetch(request, env, context);
  }
};
`;
}

async function bundle(read) {
  const index = JSON.parse(read("index.json"));
  assert.equal(index.version, 1);
  const cards = Object.create(null);
  const groups = new Map();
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
    groups.set(id, JSON.stringify([card.source, scenarios[0]?.department]));
    return { id, kind, sha256, path, scenarios, keywords:keywords(card) };
  });
  assert(workflows.length);
  const {records, snapshot} = index.roles ? JSON.parse(read("library.json")) : {records:[]};
  const assets = Object.create(null);
  for (const r of records) {
    assert.match(r.path, /^(workflows|companies|enterprises|graphs|roles|sops)\/[a-zA-Z0-9-]+\.json$/);
    const contents = read(r.path);
    assert.equal(digest(contents), r.sha256);
    if (r.kind !== "workflow") assets[r.path] = contents;
  }
  const context = index.roles ? JSON.parse(read("exports/v1/context.json")) : undefined;
  if (context) assert.equal(context.snapshot, snapshot);
  const json = JSON.stringify({ workflows, cards, records, snapshot, assets, context });
  assert(!json.includes("NEVER_EXPOSE"));
  // Keep related cards within the gzip window. Retain the original index so
  // decoding restores search order and record references byte for byte.
  // Keep high-entropy digests together, outside the compression window of
  // related card text. The original position still binds each card to its hash.
  const digests = workflows.map(row => row.sha256);
  const entries = workflows.map((row, i) => [i, row.kind, cards[row.id]]);
  entries.sort(([a], [b]) => {
    const left = groups.get(workflows[a].id), right = groups.get(workflows[b].id);
    return left < right ? -1 : left > right ? 1 : a - b;
  });
  const positions = new Map(workflows.map(({id}, i) => [id, i]));
  const refs = records.map(r => r.kind === "workflow" ? positions.get(r.id) : r);
  const encoded = pack(JSON.stringify({ entries, digests, records:refs, snapshot, assets, context }));
  const source = mirror(encoded);
  assert(Buffer.byteLength(source) < 2 ** 21, "Review mirror source size");
  assert(gzipSync(source).length < 1200000, "Review compressed mirror size");
  const restored = restoreSnapshot(JSON.parse(await unpack(encoded)));
  assert.equal(JSON.stringify(restored), json, "Frozen snapshot must round-trip byte for byte");
  return { source, workflows, records };
}

const vector = Buffer.from("864fd26fb559f75b", "hex");
assert.equal(encodeBlocks(vector), "HelloWorld");
assert.deepEqual(decodeBlocks("HelloWorld"), new Uint8Array(vector));
for (const bad of ["HelloWorl", "ab cd", "#####"]) assert.throws(() => decodeBlocks(bad));
const padding = new Set();
for (let i = 0; i < 16; i++) {
  const value = "short sample".slice(0, i);
  const encoded = pack(value);
  padding.add(encoded[0]);
  assert.equal(await unpack(encoded), value);
}
assert.equal(padding.size, 4);
await assert.rejects(unpack("4HelloWorld"));
await assert.rejects(unpack("1HelloWorld"));

const sample = { label: 'שלום, мир 🌱 ~0;~~ ~1;0 \\ "quoted" \n $& export default {', raw: '{"id":"same","ref":"same"}\n' };
const packed = pack(JSON.stringify(sample));
assert(!packed.includes("export default {"));
assert.equal(pack(JSON.stringify(sample)), packed);
assert.deepEqual(JSON.parse(await unpack(packed)), sample);
await assert.rejects(unpack(packed.slice(0, -8)));

const bundling = process.argv[2] === "--bundle";
const dir = process.argv[bundling ? 3 : 2];
const id = "seed-to-news-draft";
const scenarios = [{ title: "Draft news", department: "editorial" }];
const raw = JSON.stringify({ id, scenarios, stages: [], case: "Demo" });
const row = { id, kind: "brief", path: "workflows/" + id + ".json", sha256: digest(raw), scenarios };
const index = { version: 1, workflows: [row], answers: ["NEVER_EXPOSE"] };
const files = { "summaries/catalog.search.json": JSON.stringify(index), "index.json": JSON.stringify(index), [row.path]: raw };
if (bundling) assert(dir, "Pass a dist directory");
const { source, workflows, records } = await bundle(path => dir ? readFileSync(join(dir, path), "utf8") : files[path]);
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
  if (path === "summaries/parts.json" && !files[path]) return new Response(null,{status:404});
  return new Response(files[path]);
};

async function send(server, method, params = {}, options = {}) {
  const h = { ...headers, "MCP-Protocol-Version": legacy };
  if (options.modern) {
    h["MCP-Protocol-Version"] = current;
    h["Mcp-Method"] = method;
    if (method === "tools/call") h["Mcp-Name"] = params.name;
    params = { ...params, _meta: { [ns + "protocolVersion"]: current, [ns + "clientCapabilities"]: {}, [ns + "clientInfo"]: { name: "test", version: "1" } } };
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
assert.deepEqual((await send(worker, "tools/list")).result.tools.map(t => t.name), ["search_workflows", "get_workflow", "search_library", "get_record", "export_record"]);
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
assert.equal(calls.length, 9);
assert(!calls.some(url => url.includes("xqxz") || url.includes("unknown")));
// Reject a redirect even with a valid JSON body and never follow its Location.
for (const [path, expectedCalls] of [["summaries/parts.json",1], ["index.json", 2], [row.path, 3]]) {
  redirectPath = path;
  calls.length = 0;
  assert.equal((await get(worker, id)).result.isError, true);
  assert.equal(calls.length, expectedCalls);
}
redirectPath = undefined;
assert.equal((await get(worker, id)).result.structuredContent.id, id);
files[row.path] += " ";
assert.equal((await get(worker, id)).result.isError, true);
await assert.rejects(bundle(path => files[path]), { code: "ERR_ASSERTION" });
calls.length = 0;
const frozen = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
const first = workflows[0].id;
const [found, loaded] = await Promise.all([search(frozen.default, first), get(frozen.default, first, modern)]);
assert.equal(found[0].id, first);
assert.equal(loaded.result.structuredContent.id, first);
for (const row of workflows) {
  assert.equal((await search(frozen.default, row.id))[0].id, row.id);
  const result = (await get(frozen.default, row.id, modern)).result;
  assert.equal(result.structuredContent.id, row.id);
  assert.deepEqual(JSON.parse(result.content[0].text), result.structuredContent);
}
for (const { kind, id } of records) {
  const out = await call(frozen.default, "get_record", { kind, id }, modern);
  assert.equal(out.result.structuredContent?.id, id);
  assert.equal(out.result.structuredContent.data[kind === "role" ? "role" : "id"], id);
  for (const format of ["json", "yaml", "md"]) {
    const exported = await call(frozen.default, "export_record", { kind, id, format }, modern);
    assert(!exported.result.isError, `${kind}/${id}/${format}`);
    const result = exported.result.structuredContent;
    assert.equal(result.snapshot, JSON.parse(readFileSync(join(dir, "library.json"), "utf8")).snapshot);
    const row = records.find(r => r.kind === kind && r.id === id);
    assert.equal(result.content, readFileSync(join(dir, "exports/v1", row.path.replace(/\.json$/, "." + format)), "utf8"));
  }
}
assert.equal(calls.length, 0);
if (dir) {
  for (const path of ["library.json", "summaries/catalog.search.json", "graphs/harvest-network.json", "exports/v1/context.json"])
    files[path] = readFileSync(join(dir, path), "utf8");
  const manifest = JSON.parse(readFileSync(join(dir,"summaries/parts.json")));
  files["summaries/parts.json"] = JSON.stringify(manifest);
  for (const part of [...manifest.records.parts, ...manifest.workflows.parts]) {
    const path = "summaries/parts/"+part.sha256+".json";
    files[path] = readFileSync(join(dir,path),"utf8");
  }
  const hit = await call(worker, "search_library", { query: "harvest", kind: "graph" });
  assert.equal(hit.result.structuredContent.rows[0].kind, "graph");
  for (const [query, kind] of [["virtual companies","company"], ["graphs","graph"], ["non-profit","company"]]) {
    const hits = (await call(worker, "search_library", { query })).result.structuredContent.rows;
    assert.equal(hits[0].kind, kind);
  }
  const args = { kind: "graph", id: "harvest-network" };
  const graph = await call(worker, "get_record", args);
  assert(graph.result.structuredContent.data.schedule.local_draft_waves.length);
  const exported = await call(worker, "export_record", {...args, format:"yaml"});
  assert.equal(exported.result.structuredContent.content, readFileSync(join(dir, "exports/v1/graphs/harvest-network.yaml"), "utf8"));
  assert.equal((await call(worker, "export_record", {...args, format:"js"})).error.code, -32602);
  files["exports/v1/context.json"] = files["exports/v1/context.json"].replace(JSON.parse(files["library.json"]).snapshot, "0".repeat(64));
  assert((await call(worker, "export_record", {...args, format:"json"})).result.isError);
  assert(!(await call(worker, "get_record", args)).result.isError);
  files["graphs/harvest-network.json"] += " ";
  assert((await call(worker, "get_record", args)).result.isError);
  for (const bad of [{kind:"answer", id}, {...args, id:"../index"}, {kind:"company"}, {...args,extra:1}])
    assert.equal((await call(worker, "get_record", bad)).error.code, -32602);
  assert(!calls.some(c => c.includes("?") || c.includes("answers/")));
}
console.error("PASS: MCP HTTP fixtures,", workflows.length, "frozen cards,", Buffer.byteLength(source), "bytes, zero frozen fetches.");
if (bundling) process.stdout.write(source);
