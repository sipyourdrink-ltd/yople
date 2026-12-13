// Stateless JSON responses on /mcp. Bundle with test.mjs to avoid all upstream I/O.
const SNAPSHOT = /* YOPLE_SNAPSHOT */ null;
const SOURCE = "https://sipyourdrink-ltd.github.io/yople/";
const LEGACY = "2025-11-25";
const MODERN = "2026-07-28";
const supported = [MODERN, LEGACY, "2025-06-18", "2025-03-26"];
const meta = "io.modelcontextprotocol/";
const serverInfo = { name: "yople", version: "1.1.0" };
const capabilities = { tools: { listChanged: false } };
const annotations = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false };
const folders = new Map([["company", "companies"], ["graph", "graphs"], ["enterprise", "enterprises"],
  ["sop", "sops"], ["role", "roles"], ["workflow", "workflows"]]);
const kindSchema = { type: "string", enum: [...folders.keys()] };
const tools = [
  {
    name: "search_workflows", description: "Find up to three workflow drafts by topic or ID. Use public keywords only.",
    annotations,
    inputSchema: { type: "object", required: ["query"], additionalProperties: false, properties: {
      query: { type: "string", maxLength: 400 },
      limit: { type: "integer", minimum: 1, maximum: 3, default: 3 }
    }}
  }, {
    name: "get_workflow", description: "Read one digest-checked workflow by exact ID. Reference only. No answers, execution or authorization.",
    annotations,
    inputSchema: { type: "object", required: ["id"], additionalProperties: false, properties: {
      id: { type: "string", pattern: "^[a-z0-9]+(-[a-z0-9]+)*$", maxLength: 128 }
    }}
  }, {
    name: "search_library", description: "Find a public company, enterprise, graph, SOP, role or workflow. Omit query to browse a kind. Returns canonical citations and IDs. Public keywords only.",
    annotations,
    inputSchema: { type: "object", additionalProperties: false, properties: {
      kind: kindSchema, query: { type: "string", maxLength: 400 },
      limit: { type: "integer", minimum: 1, maximum: 10, default: 5 }
    }}
  }, {
    name: "get_record", description: "Read a digest-checked record by kind and ID. For local planning use kind graph with the company or enterprise ID. Read schedule and stop_if. No execution or authorization.",
    annotations,
    inputSchema: { type: "object", required: ["kind", "id"], additionalProperties: false, properties: {
      kind: kindSchema, id: { type: "string", pattern: "^[a-zA-Z0-9]+(-[a-zA-Z0-9]+)*$", maxLength: 128 }
    }}
  }
];
const record = x => x !== null && typeof x === "object" && !Array.isArray(x);
const validID = id => typeof id === "string" && id.length <= 128 && /^[a-z0-9]+(-[a-z0-9]+)*$/.test(id);
const encode = new TextEncoder();
const decode = new TextDecoder("utf-8", { fatal: true });

async function boundedBody(message, max) {
  if (!message.body) return new Uint8Array();
  const chunks = [];
  let size = 0;
  for await (const chunk of message.body) {
    size += chunk.length;
    if (size > max) throw new RangeError("Too large");
    chunks.push(chunk);
  }
  const bytes = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.length;
  }
  return bytes;
}

// URLs are determined by catalog metadata, never by request URLs or free text.
async function asset(base, path, max) {
  const url = new URL(path, base);
  if (url.protocol !== "https:" || url.username || url.password) throw Error("Bad source");
  // This Workers compatibility date supports manual redirects. Reject any 3xx below.
  const response = await fetch(url.href, { redirect: "manual", signal: AbortSignal.timeout(6000), cf: { cacheTtlByStatus: { "200": 120, "400-599": -1 } } });
  if (!response.ok) throw Error("Unavailable");
  return boundedBody(response, max);
}

function validate(rows) {
  const seen = new Set();
  for (const r of rows) {
    if (!validID(r.id) || seen.has(r.id) || r.path !== "workflows/" + r.id + ".json" ||
        !/^[a-f0-9]{64}$/.test(r.sha256) || !Array.isArray(r.scenarios)) throw Error("Bad catalog");
    seen.add(r.id);
  }
  return rows;
}

async function loadCard(base, row) {
  const card = await checked(base, row, SNAPSHOT?.cards[row.id]);
  const fields = ["id","kind","mode","source","scenarios","brief","stages","completion_nodes","case","plan_hash","references","nearest_id","delta"];
  return Object.fromEntries(fields.filter(k => Object.hasOwn(card, k)).map(k => [k, card[k]]));
}

async function checked(base, row, frozenText) {
  const raw = SNAPSHOT ? encode.encode(frozenText) : await asset(base, row.path, 131072);
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", raw));
  if (Array.from(digest, b => b.toString(16).padStart(2, "0")).join("") !== row.sha256)
    throw Error("Changed card");
  const card = JSON.parse(decode.decode(raw), (key, value) =>
    ["gap", "check", "answer", "answers", "answer_key", "solution"].includes(key) ? undefined : value);
  if ((row.kind === "role" ? card.role : card.id) !== row.id) throw Error("Wrong card");
  return card;
}

const aliases = new Map();
for (const group of [
  "ai ии בינה", "agent agents agentic multiagent multiagents агент агенты агентов סוכן סוכנים",
  "news article новости новость статья статью חדשות", "invoice invoices счет счёт счета חשבונית",
  "governance управление надзор ממשל", "privacy приватность פרטיות", "contract contracts договор контракт חוזה",
]) {
  const words = group.split(" ");
  for (const w of words) aliases.set(w, words[0]);
}
const stop = new Set("a an the of for and on with to in is how do i workflow workflows".split(" "));
function terms(text) {
  return new Set((text.toLowerCase().match(/[\p{L}\p{N}]+/gu) || []).filter(w => !stop.has(w)).map(w => aliases.get(w) || w));
}
function corpus(rows) {
  const counts = new Map();
  const docs = rows.map(({ id, kind, scenarios }) => {
    const keys = terms(id);
    const items = scenarios.map(({ title, department }) => ({
      row: { id, kind, title, department }, words: terms(title + " " + department)
    }));
    for (const term of new Set([...keys, ...items.flatMap(x => [...x.words])]))
      counts.set(term, (counts.get(term) || 0) + 1);
    return { id, keys, items };
  });
  return { counts, docs };
}
const frozen = SNAPSHOT && corpus(validate(SNAPSHOT.workflows));
function search({ counts, docs }, query, limit = 3) {
  const words = [...terms(query)];
  const ranked = [];
  for (const doc of docs) {
    let best = 0, hit;
    for (const { words: title, row } of doc.items) {
      let score = query.trim().toLowerCase() === doc.id ? 10000 : 0;
      for (const w of words) {
        if (doc.keys.has(w) || title.has(w)) score += (doc.keys.has(w) ? 1.2 : 1) * Math.log((docs.length + 1) / counts.get(w));
      }
      if (score > best) { best = score; hit = row; }
    }
    if (hit) ranked.push({ score: best, row: hit });
  }
  ranked.sort((a, b) => b.score - a.score || a.row.id.localeCompare(b.row.id));
  return { rows: ranked.slice(0, limit).map(d => d.row) };
}

const libraryAliases = new Map(aliases);
for (const group of [
  "company companies organization organizations virtual компания компании",
  "graph graphs граф графы", "enterprise enterprises объединение",
  "sop sops procedure procedures регламент регламенты", "role roles роли",
  "medical medicine health healthcare медицина", "nonprofit charity некоммерческая",
  "agriculture farming farm урожай", "space astronomy космос", "workflow workflows"
]) {
  const words = group.split(" ");
  for (const w of words) libraryAliases.set(w, words[0]);
}
function libraryTerms(text) {
  const words = text.toLowerCase().replace(/non[- ]profit/g, "nonprofit").match(/[\p{L}\p{N}]+/gu) || [];
  return new Set(words.filter(w => !["the","a","in","of","and","for"].includes(w)).map(w => libraryAliases.get(w) || w));
}
async function libraryRequest(base, name, args) {
  const records = SNAPSHOT ? SNAPSHOT.records :
    JSON.parse(decode.decode(await asset(base, "library.json", 524288))).records;
  const rows = records.filter(r => !args.kind || r.kind === args.kind);
  if (name === "search_library") {
    const query = (args.query ?? "").trim().toLowerCase();
    const words = libraryTerms(query);
    const hits = [];
    for (const row of rows) {
      const keys = libraryTerms([row.id, row.title, row.description, row.kind, ...(row.topics || [])].join(" "));
      const domain = libraryTerms(row.domain ?? "");
      const score = query === row.id.toLowerCase() ? 1000 : !query ? 1 :
        [...words].reduce((total, w) => total + (domain.has(w) ? 1.5 : keys.has(w) ? 1 : 0), 0);
      if (score) hits.push({ row, score });
    }
    hits.sort((a, b) => b.score - a.score || a.row.id.localeCompare(b.row.id));
    return { rows: hits.slice(0, args.limit ?? 5).map(x => x.row) };
  }
  const row = rows.find(r => r.id.toLowerCase() === args.id.toLowerCase());
  if (!row) return null;
  if (row.path !== folders.get(args.kind) + "/" + row.id + ".json") throw Error("Unexpected path");
  const raw = SNAPSHOT && (args.kind === "workflow" ? SNAPSHOT.cards[row.id] : SNAPSHOT.assets[row.path]);
  const data = await checked(base, row, raw);
  return { kind: row.kind, id: row.id, sha256: row.sha256, url: row.url, data };
}

function validArguments(tool, args) {
  if (!tool || !record(args)) return false;
  const schema = tool.inputSchema;
  if ((schema.required || []).some(k => !Object.hasOwn(args, k))) return false;
  for (const [key, value] of Object.entries(args)) {
    if (!Object.hasOwn(schema.properties, key)) return false;
    const spec = schema.properties[key];
    if (spec.type === "integer") {
      if (!Number.isInteger(value) || value < spec.minimum || value > spec.maximum) return false;
    } else if (typeof value !== "string" || value.length > spec.maxLength ||
      (spec.enum && !spec.enum.includes(value)) || (spec.pattern && !new RegExp(spec.pattern).test(value))) return false;
  }
  return true;
}

async function invoke(base, name, args) {
  if (name === "search_library" || name === "get_record") return libraryRequest(base, name, args);
  const rows = SNAPSHOT?.workflows ?? validate(JSON.parse(decode.decode(await asset(base, "index.json", 524288))).workflows);
  if (name === "search_workflows") return search(frozen || corpus(rows), args.query, args.limit);
  const row = rows.find(r => r.id === args.id);
  return row ? loadCard(base, row) : null;
}

export default {
  async fetch(request, env = {}) {
    const url = new URL(request.url);
    const h = request.headers;
    const origin = h.get("origin");
    const headers = new Headers({ "Cache-Control": "no-store", "Vary": "Origin" });
    const reply = (status, body) => body === undefined
      ? new Response(null, { status, headers }) : Response.json(body, { status, headers });
    if (url.pathname !== "/mcp") return reply(404);
    if (origin !== null && ![url.origin, new URL(SOURCE).origin, "https://yople.org", "https://www.yople.org"].includes(origin))
      return reply(403);
    if (origin) headers.set("Access-Control-Allow-Origin", origin);
    headers.set("Allow", "POST, OPTIONS");
    if (request.method === "OPTIONS") {
      headers.set("Access-Control-Allow-Methods", "POST, OPTIONS");
      headers.set("Access-Control-Allow-Headers", "Content-Type, Accept, MCP-Protocol-Version, Mcp-Method, Mcp-Name");
      return reply(204);
    }
    if (request.method !== "POST") return reply(405);
    if (h.get("content-type")?.split(";")[0].trim().toLowerCase() !== "application/json") return reply(415);
    let id, rpc;
    const error = (code, message, status = 400, data) => reply(status, { jsonrpc: "2.0", id, error: { code, message, data } });
    try {
      rpc = JSON.parse(decode.decode(await boundedBody(request, 32768)));
    } catch (e) {
      return e instanceof RangeError ? reply(413) : error(-32700, "Parse error");
    }
    if (!record(rpc) || rpc.jsonrpc !== "2.0" || typeof rpc.method !== "string" ||
        ("id" in rpc && typeof rpc.id !== "string" && !Number.isSafeInteger(rpc.id)) ||
        ("params" in rpc && !record(rpc.params))) return error(-32600, "Invalid request");
    id = rpc.id;
    const { method, params = {} } = rpc;
    const header = h.get("MCP-Protocol-Version");
    const version = params._meta?.[meta + "protocolVersion"];
    const modern = header === MODERN || version !== undefined || method === "server/discover";
    if (header && !supported.includes(header))
      return error(-32022, "Unsupported protocol version", 400, { supported, requested: header });
    if (modern && (!header || header !== version || h.get("Mcp-Method") !== method ||
        (method === "tools/call" && h.get("Mcp-Name") !== params.name)))
      return error(-32020, "Header mismatch");
    if (id === undefined) return method.startsWith("notifications/") ? reply(202) : error(-32600, "Missing ID");
    const success = result => reply(200, { jsonrpc: "2.0", id, result: modern
      ? { ...result, resultType: "complete", _meta: { [meta + "serverInfo"]: serverInfo } } : result });
    if (method === "initialize" && !modern) {
      const protocolVersion = supported.slice(1).includes(params.protocolVersion) ? params.protocolVersion : LEGACY;
      return success({ protocolVersion, serverInfo, capabilities });
    }
    const cache = modern ? { cacheScope: "public", ttlMs: 60000 } : {};
    if (method === "server/discover" && modern) return success({ supportedVersions: supported, capabilities, ...cache });
    if (method === "ping") return success({});
    if (method === "tools/list") return success({ tools, ...cache });
    if (method !== "tools/call") return error(-32601, "Method not found", modern ? 404 : 200);
    const { name, arguments: args } = params;
    const tool = tools.find(t => t.name === name);
    if (!validArguments(tool, args))
      return error(-32602, "Invalid tool or arguments", modern ? 400 : 200);
    const failed = text => success({ isError: true, content: [{ type: "text", text }] });
    try {
      const value = await invoke(env.YOPLE_SOURCE || SOURCE, name, args);
      return value ? success({ structuredContent: value, content: [{ type: "text", text: JSON.stringify(value) }] })
        : failed("Unknown catalog ID");
    } catch {
      return failed("Catalog unavailable or content integrity check failed.");
    }
  }
};
