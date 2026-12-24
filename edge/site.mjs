import mcp from "./worker.mjs";
import { usageRequest, nativeUsage } from "./usage.mjs";
import { playgroundPolicy } from "../api/playground.mjs";

const mirror = "https://sipyourdrink-ltd.github.io/yople/";
const canonical = "https://yople.org";
const allow = "GET, HEAD, OPTIONS";
const short = (status, message, headers = {}) =>
  new Response(message, { status, headers: { "Cache-Control": "no-store", ...headers } });

// Human URLs are extensionless. Keep Pages filenames out of public redirects.
const pages = new Map([
  ["/", "index.html"],
  ["/agents", "agents.html"],
  ["/playground", "playground.html"],
  ["/automations", "automations.html"],
  ["/procedures", "procedures.html"],
  ["/roles", "roles/index.html"],
  ...["companies","enterprises","graphs","sops"].map(k => ["/" + k, k + "/index.html"]),
  ["/about", "about.html"],
  ["/departments", "departments/index.html"],
  ["/legal", "legal/index.html"],
  ["/privacy", "legal/privacy/index.html"],
  ["/terms", "legal/terms/index.html"],
  ["/attribution", "legal/attribution/index.html"],
]);

function pageFor(path) {
  if (["/exchange", "/exchange/", "/exchange.html", "/exchange/index.html"].includes(path))
    return ["/exchange/", "exchange/index.html"];
  if (["/press", "/press/", "/press.html", "/press/index.html"].includes(path))
    return ["/press/", "press/index.html"];
  // Only normalize known page names. Dotted assets and JSON APIs stay literal.
  let clean = path.replace(/\/$/, "").replace(/\.html$/, "").replace(/\/index$/, "");
  clean = clean.replace(/^\/legal\/(privacy|terms|attribution)$/, "/$1") || "/";
  const localized = /^\/(ru|zh-hans|hi)(\/(?:agents|playground))?$/i.exec(clean);
  if (localized) {
    const prefix = localized[1].toLowerCase();
    const suffix = localized[2]?.toLowerCase();
    return suffix ? ["/" + prefix + suffix, prefix + suffix + ".html"] :
      ["/" + prefix + "/", prefix + "/index.html"];
  }
  if (pages.has(clean)) return [clean, pages.get(clean)];
  if (/^\/(departments|workflows|roles|graphs|sops|companies|enterprises)\/[a-z0-9]+(-[a-z0-9]+)*$/.test(clean))
    return [clean, clean.slice(1) + ".html"];
  return [path, path.slice(1)];
}

// Highest usable quality for each media type the client names.
function namedTypes(accept) {
  const types = new Map();
  for (const range of (accept || "").toLowerCase().split(",")) {
    const [mime, ...params] = range.trim().split(/\s*;\s*/);
    const q = Number(params.find(s => s.startsWith("q="))?.slice(2) ?? "1");
    if (q > 0 && q <= 1) types.set(mime, Math.max(types.get(mime) ?? 0, q));
  }
  return types;
}

// Wildcards retain the browser default. Markdown requires an explicit preference.
function prefersMarkdown(accept) {
  const types = namedTypes(accept);
  const markdown = types.get("text/markdown") ?? 0;
  return markdown > 0 && markdown >= (types.get("text/html") ?? 0);
}

// Wildcards keep the text reply here. A page requires text/html by name, with no
// other named type ranked above it.
function prefersPage(accept) {
  const types = namedTypes(accept);
  const html = types.get("text/html") ?? 0;
  return html > 0 && !prefersMarkdown(accept) &&
    [...types].every(([mime, q]) => mime.includes("*") || q <= html);
}

// Fixed markup: never add the requested path to it.
const missingPage = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page not found · Yople</title>
  <link rel="icon" type="image/svg+xml" href="/favicon.svg">
  <link rel="stylesheet" href="/legal/legal.css">
</head>
<body>
  <header><a class="brand" href="/" aria-label="Yople home">Yople<span aria-hidden="true">.</span></a>
    <nav aria-label="Other languages">
      <a href="/ru/" lang="ru" hreflang="ru">Русский</a>
      <a href="/zh-hans/" lang="zh-Hans" hreflang="zh-Hans">简体中文</a>
      <a href="/hi/" lang="hi" hreflang="hi">हिन्दी</a>
    </nav></header>
  <main>
    <h1>Page not found</h1>
    <p class="lead">There is no page at this address. Check it for a typing mistake, or start from one of these pages.</p>
    <ul>
      <li><a href="/">Home and search</a></li>
      <li><a href="/departments">Departments</a></li>
      <li><a href="/procedures">Procedures</a></li>
    </ul>
  </main>
</body>
</html>
`;

function notFound(request, path, message) {
  // Data files, downloads and well-known addresses have no page to offer.
  if (/^\/\.|\.(?!html$)[a-z0-9]+$/i.test(path) || !["GET", "HEAD"].includes(request.method))
    return short(404, message);
  if (!prefersPage(request.headers.get("Accept"))) return short(404, message, { "Vary": "Accept" });
  return short(404, request.method === "HEAD" ? null : missingPage, {
    "Vary": "Accept", "Content-Type": "text/html; charset=utf-8",
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
  });
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const path = url.pathname;
    if (path === "/__usage") return usageRequest(request,env,ctx,canonical);
    if (path.length > 240 || !/^\/[a-zA-Z0-9._/-]*$/.test(path) || path.includes("//") ||
        path.includes("..")) return notFound(request, path, "Unknown path");
    const [clean, file] = pageFor(path);
    if (url.hostname === "www.yople.org" || url.protocol !== "https:" || clean !== path)
      return Response.redirect(canonical + clean + url.search, 308);
    if (path === "/mcp") return mcp.fetch(request, env, {
      toolCompleted: name => nativeUsage(request,env,ctx,name)
    });
    if (request.method === "OPTIONS") {
      return short(204, null, { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": allow, "Access-Control-Allow-Headers": "Accept, If-None-Match" });
    }
    if (!["HEAD", "GET"].includes(request.method)) return short(405, null, { Allow: allow });
    const catalog = path === "/.well-known/api-catalog";
    const detail = /^\/(workflows|roles|companies|enterprises|graphs|sops)\/[a-z0-9]+(-[a-z0-9]+)*$/.test(path);
    const markdown = (detail || path === "/" || path === "/agents") && prefersMarkdown(request.headers.get("Accept"));
    const key = catalog ? "api-catalog.json" : !markdown ? file :
      path === "/" ? "llms.txt" : path === "/agents" ? "SKILL.md" : path.slice(1) + ".md";
    const target = mirror + key;
    let upstream;
    try {
      upstream = await fetch(target, { method: request.method, redirect: "manual",
        signal: AbortSignal.timeout(12000), cf: { cacheTtlByStatus: { "200": 120, "400-599": -1 } } });
    } catch {
      return short(503, "Library temporarily unavailable", { "Retry-After": "60" });
    }
    if (upstream.status === 404) return notFound(request, path, "No such record");
    if (!upstream.ok) return short(502, "Origin unavailable");
    const headers = new Headers({
      "Access-Control-Allow-Origin": "*", "X-Content-Type-Options": "nosniff",
      "Cache-Control": "public, max-age=120, no-transform", "Referrer-Policy": "no-referrer",
      "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
      "Content-Type": catalog ? "application/linkset+json" :
        upstream.headers.get("content-type") || "application/octet-stream",
      "Link": '<https://yople.org/.well-known/api-catalog>; rel="api-catalog"'
    });
    const isPlayground = /^\/(?:ru\/|zh-hans\/|hi\/)?playground$/.test(path);
    if (isPlayground) headers.set("Content-Security-Policy", playgroundPolicy);
    if (detail || path === "/" || path === "/agents") headers.set("Vary", "Accept");
    headers.append("Link", '<' + (isPlayground ? "https://api.yople.org" : canonical) + '/openapi.json>; rel="service-desc"; type="application/json"');
    headers.set("Access-Control-Expose-Headers", "ETag, Link, Content-Location, Last-Modified");
    const metadata = upstream.headers.get("etag");
    const modified = upstream.headers.get("last-modified");
    if (metadata) headers.set("ETag", metadata);
    if (modified) headers.set("Last-Modified", modified);
    if (detail) {
      const jsonPath = path.replace(/^\/sops\/(.+)$/, (_, id) => "/sops/" + id.toUpperCase());
      headers.append("Link", '<' + canonical + jsonPath + '.json>; rel="alternate"; type="application/json"');
    }
    if (markdown) {
      headers.set("Content-Location", canonical + "/" + key);
      headers.set("Content-Type", "text/markdown; charset=utf-8");
    }
    if (path === "/" || path === "/agents") {
      headers.append("Link", '<https://yople.org/library.json>; rel="index"; type="application/json"');
      headers.append("Link", '<https://yople.org/llms.txt>; rel="alternate"; type="text/plain"');
    }
    if (detail && !markdown)
      headers.append("Link", '<' + canonical + path + '.md>; rel="alternate"; type="text/markdown"');
    if (key.endsWith(".md")) {
      headers.set("Content-Type", "text/markdown; charset=utf-8");
      if (key.includes("/") && !key.startsWith("press/") && !key.startsWith("exports/"))
        headers.append("Link", '<' + canonical + '/' + key.slice(0, -3) + '>; rel="alternate"; type="text/html"');
    }
    if (key.endsWith(".html")) headers.set("Content-Type", "text/html; charset=utf-8");
    if (key.endsWith(".json") && !catalog) headers.set("content-type", "application/json; charset=utf-8");
    if (key.endsWith(".jsonld")) headers.set("Content-Type", "application/ld+json; charset=utf-8");
    if (key.endsWith(".yaml")) headers.set("Content-Type", "application/yaml; charset=utf-8");
    if (key.startsWith("exports/v1/") && /\.(json|yaml|md)$/.test(key))
      headers.set("Content-Disposition", 'attachment; filename="' + key.split("/").pop() + '"');
    if (key.startsWith("press/")) {
      if (key.endsWith(".webp")) headers.set("Content-Type", "image/webp");
      if (key.endsWith(".svg")) headers.set("Content-Type", "image/svg+xml");
      if (key.endsWith(".png")) headers.set("Content-Type", "image/png");
      if (key.endsWith(".zip")) headers.set("Content-Type", "application/zip");
      if (key.endsWith(".sha256") || key.endsWith("SHA256SUMS")) headers.set("Content-Type", "text/plain; charset=utf-8");
    }
    if (key.endsWith(".zip")) headers.set("Content-Disposition", 'attachment; filename="' + key.split("/").pop() + '"');
    if (key.startsWith("_astro/")) headers.set("Cache-Control", "public, max-age=31536000, immutable, no-transform");
    if (url.hostname !== "yople.org" || path.startsWith("/answers/") ||
        ["/ai.txt","/llms.txt","/llms-full.txt"].includes(path)) headers.set("X-Robots-Tag", "noindex, nofollow");
    // Compare locally. Do not forward client headers or query strings to Pages.
    const tags = request.headers.get("If-None-Match");
    const weak = tag => tag.trim().replace(/^W\//, "");
    if (tags && (tags.trim() === "*" || (metadata && tags.split(",").some(t => weak(t) === weak(metadata)))))
      return new Response(null, { status: 304, headers });
    return new Response(request.method === "HEAD" ? null : upstream.body, { headers });
  }
};
