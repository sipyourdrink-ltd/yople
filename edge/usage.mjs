import { approvedUsage, browserUsage, excludedAgent } from "../shared/usage-policy.js";

const usageTools = new Map([
  ["search_workflows", "yople-mcp-search-workflows"],
  ["get_workflow", "yople-mcp-get-workflow"],
  ["search_library", "yople-mcp-search-library"],
  ["get_record", "yople-mcp-get-record"],
  ["export_record", "yople-mcp-export-record"]
]);
const transportIP = "192.0.2.1";
const transportAgent = "Yople-Usage-Producer/1.0 (+https://yople.org/privacy)";
const consumed = new WeakSet();

function suppressUsage(request) {
  const h = request.headers;
  return ["DNT","Sec-GPC"].some(key => h.has(key) && h.get(key) !== "0") ||
    ["X-Yople-Synthetic","X-Synthetic","X-Yople-Probe","Purpose","Sec-Purpose"].some(key => h.has(key)) ||
    request.cf?.botManagement?.verifiedBot || request.cf?.verifiedBotCategory ||
    excludedAgent(h.get("User-Agent"));
}

function usageTag(request, env, event, surface) {
  // Only a trusted in-process caller can bind the exact Request object. A
  // verification request cannot enable or fall through to ordinary collection.
  const one = env.YOPLE_USAGE_VERIFICATION;
  if (one !== undefined) {
    const now = Date.now();
    if (one?.request !== request || one.event !== event || consumed.has(one) || consumed.has(request) ||
        !Number.isSafeInteger(one.expires) || one.expires <= now || one.expires > now + 60_000) return;
    consumed.add(one);
    consumed.add(request);
    return "yople-verify-v1";
  }
  if (approvedUsage.includes(surface) && Array.isArray(env.YOPLE_USAGE_SURFACES) &&
      env.YOPLE_USAGE_SURFACES.includes(surface)) return "yople-usage-v1";
}

async function sendUsage(endpoint, website, name, tag) {
  // Build the transport from constants. Never clone the original request.
  const payload = {website, hostname:"yople.org", url:"/usage", name, tag,
    ip:transportIP, userAgent:transportAgent};
  const result = await fetch(endpoint, {
    method:"POST", redirect:"error", signal:AbortSignal.timeout(3000),
    headers:{"Content-Type":"application/json", "User-Agent":transportAgent,
      "CF-Connecting-IP":transportIP, "X-Real-IP":transportIP, "X-Forwarded-For":transportIP},
    body:JSON.stringify({type:"event", payload})
  });
  await result.body?.cancel();
}

function queueUsage(request, env, ctx, event, surface) {
  try {
    if (!env || typeof ctx?.waitUntil !== "function" || suppressUsage(request)) return;
    const tag = usageTag(request, env, event, surface);
    if (!tag) return;
    const website = env.YOPLE_USAGE_WEBSITE;
    if (typeof website !== "string" ||
        !/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/i.test(website)) return;
    const endpoint = new URL(env.YOPLE_USAGE_RECEIVER);
    if (endpoint.protocol !== "https:" || endpoint.href !== endpoint.origin + "/api/send") return;
    ctx.waitUntil(sendUsage(endpoint.href, website, event, tag).catch(() => {}));
  } catch {
    // Invalid configuration and transport failures must not affect the application.
  }
}

// The browser never supplies a surface, API success or tool outcome.
export async function usageRequest(request, env, ctx, origin) {
  const reply = (status, extra) => new Response(null, {status, headers:{"Cache-Control":"no-store",...extra}});
  if (request.method !== "POST") return reply(405, {Allow:"POST"});
  const h = request.headers;
  if (request.url !== origin + "/__usage" || h.get("Origin") !== origin ||
      h.get("Sec-Fetch-Site") !== "same-origin" || h.get("Sec-Fetch-Mode") !== "same-origin" ||
      ["Referer","Cookie","Authorization"].some(key => h.has(key))) return reply(403);
  if (suppressUsage(request)) return reply(204);
  if (h.get("Content-Type")?.toLowerCase() !== "application/json" || h.has("Content-Encoding")) return reply(415);
  const limit = 128;
  if (h.has("Content-Length") && !/^\d+$/.test(h.get("Content-Length"))) return reply(400);
  if (Number(h.get("Content-Length")) > limit) return reply(413);
  try {
    const bytes = new Uint8Array(limit);
    let size = 0;
    if (!request.body) return reply(400);
    for await (const chunk of request.body) {
      if (size + chunk.byteLength > limit) return reply(413);
      bytes.set(chunk,size);
      size += chunk.byteLength;
    }
    const raw = new TextDecoder("utf-8",{fatal:true}).decode(bytes.subarray(0,size));
    const {version,event} = JSON.parse(raw);
    const rule = browserUsage.get(event);
    if (version !== 1 || !rule?.origins.includes(origin)) return reply(400);
    // Two fields, either order. Reject duplicates as well as unknown fields.
    const compact = raw.replace(/[ \r\n\t]/g,"");
    if (compact !== JSON.stringify({version,event}) && compact !== JSON.stringify({event,version}))
      return reply(400);
    queueUsage(request, env, ctx, event, rule.surface);
    return reply(204);
  } catch {
    return reply(400);
  }
}

// Native clients must make a separate choice on each request. This proposed
// path remains off pending review. Browser consent never becomes a header.
export function nativeUsage(request, env, ctx, tool) {
  const h = request.headers;
  if (h.get("Yople-Usage") !== "opt-in" || h.has("Origin") || h.has("Sec-Fetch-Site") || h.has("Cookie")) return;
  const url = new URL(request.url);
  if (tool === undefined) {
    if (request.method === "GET" && url.origin === "https://api.yople.org")
      queueUsage(request, env, ctx, "yople-api-success", "api");
  } else if (usageTools.has(tool) && request.method === "POST" && url.href === "https://yople.org/mcp") {
    queueUsage(request, env, ctx, usageTools.get(tool), "mcp");
  }
}
