import mcp from "./worker.mjs";

const mirror = "https://sipyourdrink-ltd.github.io/yople/";
const canonical = "https://yople.org";
const allow = "GET, HEAD, OPTIONS";
const short = (status, message, headers = {}) =>
  new Response(message, { status, headers: { "Cache-Control": "no-store", ...headers } });

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;
    if (url.hostname === "www.yople.org" || url.protocol !== "https:") {
      return Response.redirect(canonical + path, 308);
    }
    if (path === "/mcp") return mcp.fetch(request, env);
    if (request.method === "OPTIONS") {
      return short(204, null, { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": allow });
    }
    if (!["HEAD", "GET"].includes(request.method)) return short(405, null, { Allow: allow });
    if (path.length > 240 || !/^\/[a-zA-Z0-9._/-]*$/.test(path) || path.includes("//") ||
        path.includes("..")) return short(404, "Unknown path");
    if (/^\/(departments|legal(?:\/(privacy|terms|attribution))?)$/.test(path))
      return Response.redirect(url.origin + path + "/", 308);

    const catalog = path === "/.well-known/api-catalog";
    const key = catalog ? "api-catalog.json" : path.slice(1);
    const target = mirror + key;
    let upstream;
    try {
      upstream = await fetch(target, { method: request.method, redirect: "manual",
        signal: AbortSignal.timeout(12000), cf: { cacheTtlByStatus: { "200": 120, "400-599": -1 } } });
    } catch {
      return short(503, "Library temporarily unavailable", { "Retry-After": "60" });
    }
    if (upstream.status === 404) return short(404, "No such record");
    if (!upstream.ok) return short(502, "Origin unavailable");
    const headers = new Headers({
      "Access-Control-Allow-Origin": "*", "X-Content-Type-Options": "nosniff",
      "Cache-Control": "public, max-age=120", "Referrer-Policy": "no-referrer",
      "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
      "Content-Type": catalog ? "application/linkset+json" :
        upstream.headers.get("content-type") || "application/octet-stream",
      "Link": '<https://yople.org/.well-known/api-catalog>; rel="api-catalog"'
    });
    if (key.endsWith(".json") && !catalog) headers.set("content-type", "application/json; charset=utf-8");
    if (key.endsWith(".zip")) headers.set("Content-Disposition", 'attachment; filename="yople.zip"');
    if (url.hostname !== "yople.org" || path.startsWith("/answers/") ||
        ["/ai.txt","/llms.txt","/llms-full.txt"].includes(path)) headers.set("X-Robots-Tag", "noindex, nofollow");
    return new Response(request.method === "HEAD" ? null : upstream.body, { headers });
  }
};
