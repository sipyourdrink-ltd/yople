// Serve only the published MkDocs pages and assets from the project's Pages mirror.
import { usageRequest } from "./usage.mjs";
const site = "https://docs.yople.org";
const mirror = "https://sipyourdrink-ltd.github.io/yople/manual/";
const pages = new Set(["index", "start", "agents", "offline", "compose", "readiness", "api", "records", "formats", "standards", "verification"]);
const files = new Set(["robots.txt", "llms.txt", "llms-full.txt", "sitemap.xml", "search/search_index.json", "404.html"]);
const mime = new Map([
  ["html", "text/html"], ["md", "text/markdown"], ["txt", "text/plain"],
  ["json", "application/json"], ["xml", "application/xml"], ["css", "text/css"],
  ["js", "text/javascript"], ["map", "application/json"], ["svg", "image/svg+xml"], ["png", "image/png"]
]);

function markdownPreferred(accept) {
  let html = 0, md = 0;
  for (const value of (accept || "").toLowerCase().split(",")) {
    const [type, ...params] = value.trim().split(/\s*;\s*/);
    const q = Number(params.find(s => s.startsWith("q="))?.slice(2) ?? 1);
    if (!(q > 0 && q <= 1)) continue;
    if (type === "text/html") html = Math.max(html, q);
    if (type === "text/markdown") md = Math.max(md, q);
  }
  return md > 0 && md >= html;
}

function locate(path) {
  if (path.length > 200 || !/^\/[\w.\/-]*$/.test(path) || path.includes("//") || path.includes("..")) return;
  const key = path.replace(/^\/en\/latest(?=\/|$)/, "").replace(/^\//, "");
  if (files.has(key) ||
      /^assets\/(?:[a-z0-9_-]+\/)*[a-z0-9_-]+(?:\.[a-z0-9_-]+)*\.(?:css|js|map|png|svg)$/.test(key))
    return { path: "/" + key, file: key };
  const name = key === "" ? "index" : /^([a-z-]+)(?:\/|\/index\.html|\.html|\.md)?$/.exec(key)?.[1];
  if (!pages.has(name)) return;
  const html = name === "index" ? "/" : "/" + name + "/";
  const md = "/" + name + ".md";
  const canonical = key.endsWith(".md") ? md : html;
  return { path: canonical, file: canonical === md ? name + ".md" : html.slice(1) + "index.html", md, html };
}

function fail(code, message, headers = {}) {
  return new Response(message, { status: code, headers: { "Cache-Control": "no-store", ...headers } });
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === "/__usage") return usageRequest(request,env,ctx,site);
    const head = request.method === "HEAD";
    if (!head && request.method !== "GET") return fail(405, null, { Allow: "GET, HEAD" });
    const route = locate(url.pathname);
    if (!route) return fail(404, head ? null : "Page not found. See " + site + "/");
    if (url.origin !== site || url.pathname !== route.path)
      return Response.redirect(site + route.path + url.search, 308);

    const vary = route.html === route.path;
    const md = vary && markdownPreferred(request.headers.get("Accept"));
    const file = md ? route.md.slice(1) : route.file;
    let upstream;
    try {
      upstream = await fetch(mirror + file, {
        method: request.method, redirect: "manual", signal: AbortSignal.timeout(10000),
        cf: { cacheTtlByStatus: { "200": 120, "400-599": -1 } }
      });
    } catch {
      return fail(503, head ? null : "Try again later", { "Retry-After": "60" });
    }
    if (upstream.status === 404) return fail(404, head ? null : "Page not found. See " + site + "/");
    if (upstream.status !== 200) return fail(502, head ? null : "Documentation unavailable");

    const ext = file.split(".").pop();
    const headers = new Headers({
      "Content-Type": mime.get(ext) + (ext === "png" ? "" : "; charset=utf-8"),
      "Cache-Control": /\.[a-f0-9]{8}\.min\./.test(file) ? "public, max-age=31536000, immutable" : "public, max-age=120, no-transform",
      "X-Content-Type-Options": "nosniff",
      "Referrer-Policy": "no-referrer",
      "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Expose-Headers": "Link, ETag, Content-Location",
      "Link": '<' + site + '/llms.txt>; rel="index"; type="text/plain", <https://api.yople.org/openapi.json>; rel="service-desc"; type="application/json"'
    });
    if (vary) headers.set("Vary", "Accept");
    if (md) headers.set("Content-Location", site + route.md);
    if (route.html) {
      const alternate = ext === "html" ? route.md : route.html;
      const type = ext === "html" ? "text/markdown" : "text/html";
      headers.append("Link", '<' + site + alternate + '>; rel="alternate"; type="' + type + '"');
      headers.append("Link", '<' + site + route.html + '>; rel="canonical"');
    }
    if (ext !== "html" || file === "404.html") headers.set("X-Robots-Tag", "noindex");
    const etag = upstream.headers.get("ETag");
    if (etag) headers.set("ETag", etag);
    const tags = request.headers.get("If-None-Match");
    const weak = tag => tag.trim().replace(/^W\//, "");
    if (tags && (tags.trim() === "*" || (etag && tags.split(",").some(t => weak(t) === weak(etag)))))
      return new Response(null, { status: 304, headers });
    return new Response(head ? null : upstream.body, { headers });
  }
};
