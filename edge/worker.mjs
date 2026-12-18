import { createSearch } from "../shared/search.mjs";
import { portableEnvelope, portableMime, renderPortable } from "../shared/portable.mjs";
// Stateless JSON responses on /mcp. Bundle with test.mjs to avoid all upstream I/O.
const SNAPSHOT = /* YOPLE_SNAPSHOT */ null;
const SOURCE = "https://sipyourdrink-ltd.github.io/yople/";
const LEGACY = "2025-11-25";
const MODERN = "2026-07-28";
const supported = [MODERN, LEGACY, "2025-06-18", "2025-03-26"];
const meta = "io.modelcontextprotocol/";
const serverInfo = { name: "yople", version: "1.2.0" };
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
    name: "search_library", description: "Find a public company, enterprise, graph, SOP, role or workflow. Omit query to browse a kind. Returns canonical citations, IDs and snapshot. A without-ai fallback omits the AI qualifier. A partial fallback matches some words only. Try English keywords or an exact ID if empty. Public keywords only.",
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
  }, {
    name: "export_record", description: "Export one digest-checked public record as JSON, YAML or Markdown. Returns schema version, snapshot, provenance and text. Read-only; no workflow execution or publication.",
    annotations,
    inputSchema: { type: "object", required: ["kind", "id", "format"], additionalProperties: false, properties: {
      kind: kindSchema, id: { type: "string", pattern: "^[a-zA-Z0-9]+(-[a-zA-Z0-9]+)*$", maxLength: 128 },
      format: { type: "string", enum: ["json", "yaml", "md"] }
    }},
    outputSchema: { type: "object", additionalProperties: true,
      required: ["schema_version", "kind", "id", "format", "media_type", "snapshot", "sha256", "url", "content"],
      properties: {
        schema_version: { type: "integer", const: 1 }, kind: kindSchema,
        id: { type: "string" }, format: { type: "string", enum: ["json", "yaml", "md"] },
        media_type: { type: "string", enum: Object.values(portableMime) },
        snapshot: { type: "string", pattern: "^[a-f0-9]{64}$" },
        sha256: { type: "string", pattern: "^[a-f0-9]{64}$" },
        url: { type: "string", format: "uri" }, content: { type: "string" }
      }
    }
  }
];
const record = x => x !== null && typeof x === "object" && !Array.isArray(x);
const validID = id => typeof id === "string" && id.length <= 128 && /^[a-z0-9]+(-[a-z0-9]+)*$/.test(id);
const encode = new TextEncoder();
const decode = new TextDecoder("utf-8", { fatal: true });

// MCP mirrors names in HTTP headers, using a Base64 sentinel for UTF-8 or
// otherwise non-header-safe values. Compare the decoded value with the body.
function headerName(value) {
  if (typeof value !== "string" || !value || !/^[\x20-\x7e]+$/.test(value) || value !== value.trim()) return null;
  if (!value.startsWith("=?base64?") || !value.endsWith("?=")) return value;
  try {
    return decode.decode(Uint8Array.from(atob(value.slice(9, -2)), c => c.charCodeAt(0)));
  } catch {
    return null;
  }
}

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

function workflowSearch(rows) {
  const lookup = createSearch(rows.map(row => ({
    id:row.id, kind:"workflow", title:row.scenarios[0].title,
    topics:row.scenarios.map(s => s.department), source:row, sha256:row.sha256
  })), rows);
  return (query, limit = 3) => {
    if (!query.trim()) return {rows:[]};
    const {rows, fallback} = lookup(query);
    return {rows:rows.slice(0,limit).map(({source}) => {
      const scenarios = source.scenarios.map(s => ({...s,id:source.id,kind:"workflow",topics:[s.department]}));
      const match = scenarios.length > 1 && createSearch(scenarios)(query).rows[0];
      const {title, department} = match || scenarios[0];
      return {id:source.id, kind:source.kind, title, department};
    }), fallback};
  };
}
const frozen = SNAPSHOT && workflowSearch(validate(SNAPSHOT.workflows));
const frozenLibrary = SNAPSHOT && createSearch(SNAPSHOT.records, SNAPSHOT.workflows);
// The search summary contains both indexes and their search terms.
function catalogLimit(path) {
  if (path === "summaries/catalog.search.json") return 1572864;
  return path === "index.json" ? 1048576 : 524288;
}
async function libraryRequest(base, name, args) {
  const path = name === "search_library" ? "summaries/catalog.search.json" : "library.json";
  const {records, snapshot, workflows} = SNAPSHOT ?? JSON.parse(decode.decode(await asset(base, path, catalogLimit(path))));
  if (name === "search_library") {
    const lookup = frozenLibrary || createSearch(records, validate(workflows));
    const {rows, fallback} = lookup(args.query ?? "", row => !args.kind || row.kind === args.kind);
    return {rows:rows.slice(0, args.limit ?? 5), snapshot, fallback};
  }
  const row = records.find(r => r.kind === args.kind && r.id.toLowerCase() === args.id.toLowerCase());
  if (!row) return null;
  if (row.path !== folders.get(args.kind) + "/" + row.id + ".json") throw Error("Unexpected path");
  const raw = SNAPSHOT && (args.kind === "workflow" ? SNAPSHOT.cards[row.id] : SNAPSHOT.assets[row.path]);
  const data = await checked(base, row, raw);
  if (name === "export_record") {
    const context = SNAPSHOT?.context ?? JSON.parse(decode.decode(await asset(base, "exports/v1/context.json", 16384)));
    if (context.snapshot !== snapshot) throw Error("Export context snapshot mismatch");
    const doc = portableEnvelope(row, data, context);
    return { schema_version: 1, kind: row.kind, id: row.id, format: args.format,
      media_type: portableMime[args.format], snapshot, sha256: row.sha256, url: row.url,
      content: renderPortable(doc, args.format) };
  }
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
  if (["search_library", "get_record", "export_record"].includes(name)) return libraryRequest(base, name, args);
  const path = name === "search_workflows" ? "summaries/catalog.search.json" : "index.json";
  const payload = SNAPSHOT ?? JSON.parse(decode.decode(await asset(base, path, catalogLimit(path))));
  const rows = SNAPSHOT ? payload.workflows : validate(payload.workflows);
  if (name === "search_workflows") {
    const matches = (frozen || workflowSearch(rows))(args.query, args.limit);
    return {...matches, snapshot:payload.snapshot};
  }
  const row = rows.find(r => r.id === args.id);
  return row ? loadCard(base, row) : null;
}

export default {
  async fetch(request, env = {}, context) {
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
    if ("_meta" in params && !record(params._meta)) return error(-32602, "Invalid request metadata");
    const metadata = params._meta || {};
    const header = h.get("MCP-Protocol-Version");
    const version = metadata[meta + "protocolVersion"];
    const modern = header === MODERN || method === "server/discover" ||
      ["protocolVersion", "clientCapabilities", "clientInfo"].some(key => Object.hasOwn(metadata, meta + key));
    if (header && !supported.includes(header))
      return error(-32022, "Unsupported protocol version", 400, { supported, requested: header });
    if (modern && typeof version === "string" && version !== MODERN)
      return error(-32022, "Unsupported per-request protocol version", 400, { supported: [MODERN], requested: version });
    const nameKey = { "tools/call": "name", "resources/read": "uri", "prompts/get": "name" }[method];
    if (modern && (!header || header !== version || h.get("Mcp-Method") !== method ||
        (nameKey && (typeof params[nameKey] !== "string" || headerName(h.get("Mcp-Name")) !== params[nameKey]))))
      return error(-32020, "Header mismatch");
    if (modern && (!record(metadata[meta + "clientCapabilities"]) ||
        (Object.hasOwn(metadata, meta + "clientInfo") && (!record(metadata[meta + "clientInfo"]) ||
          !["name", "version"].every(key => typeof metadata[meta + "clientInfo"][key] === "string")))))
      return error(-32602, "Missing or invalid client metadata");
    if (id === undefined) return method.startsWith("notifications/") ? reply(202) : error(-32600, "Missing ID");
    const success = result => reply(200, { jsonrpc: "2.0", id, result: modern
      ? { ...result, resultType: "complete", _meta: { [meta + "serverInfo"]: serverInfo } } : result });
    if (method === "initialize" && !modern) {
      const protocolVersion = supported.slice(1).includes(params.protocolVersion) ? params.protocolVersion : LEGACY;
      return success({ protocolVersion, serverInfo, capabilities });
    }
    const cache = modern ? { cacheScope: "public", ttlMs: 60000 } : {};
    if (method === "server/discover" && modern) return success({ supportedVersions: supported, capabilities, ...cache });
    if (method === "ping" && !modern) return success({});
    if (method === "tools/list") {
      if ("cursor" in params) return error(-32602, "Invalid cursor", modern ? 400 : 200);
      return success({ tools, ...cache });
    }
    if (method !== "tools/call") return error(-32601, "Method not found", modern ? 404 : 200);
    const { name, arguments: args = {} } = params;
    const tool = tools.find(t => t.name === name);
    if (!tool || !record(args))
      return error(-32602, "Unknown tool or malformed arguments", modern ? 400 : 200);
    const failed = text => success({ isError: true, content: [{ type: "text", text }] });
    if (!validArguments(tool, args))
      return modern ? failed("Invalid arguments: follow the tool's inputSchema from tools/list.")
        : error(-32602, "Invalid tool or arguments", 200);
    try {
      const value = await invoke(env.YOPLE_SOURCE || SOURCE, name, args);
      if (!value) return failed("Unknown catalog ID");
      const result = success({ structuredContent: value, content: [{ type: "text", text: JSON.stringify(value) }] });
      // Report only the tool name, after a complete successful result exists.
      try { context?.toolCompleted?.(name); } catch {}
      return result;
    } catch {
      return failed("Catalog unavailable or content integrity check failed.");
    }
  }
};
