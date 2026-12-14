// The browser application is built by this repository and delivered by its
// existing Pages origin. Only these fixed files are mirrored; this is not an
// API proxy and never forwards caller headers, parameters or credentials.
const mirror = "https://sipyourdrink-ltd.github.io/yople/";
export const playgroundPolicy = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src https:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'";
const pages = new Map([
  ["/", "playground.html"],
  ...["ru", "zh-hans", "hi"].flatMap(lang => [["/" + lang, lang + "/playground.html"], ["/" + lang + "/", lang + "/playground.html"]]),
]);
function acceptsHTML(accept) {
  const quality = type => Math.max(0, ...(accept ?? "").toLowerCase().split(",").map(part => {
    const [mime, ...params] = part.trim().split(/\s*;\s*/);
    const q = Number(params.find(p => p.startsWith("q="))?.slice(2) ?? 1);
    return mime === type && q > 0 && q <= 1 ? q : 0;
  }));
  return quality("text/html") > quality("application/json");
}
export async function playground(request) {
  const url = new URL(request.url);
  if (!["GET", "HEAD"].includes(request.method) || url.protocol !== "https:") return null;
  const path = url.pathname;
  if (!url.search && ["/robots.txt", "/sitemap.xml"].includes(path)) {
    const xml = path === "/sitemap.xml";
    const body = xml ? '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
      ["", "ru/", "zh-hans/", "hi/"].map(lang=>"<url><loc>https://api.yople.org/"+lang+"</loc></url>").join("") + "</urlset>" :
      "User-agent: *\nAllow: /\nDisallow: /v1/\nSitemap: https://api.yople.org/sitemap.xml\n";
    return new Response(request.method === "HEAD" ? null : body, {headers:{"Content-Type":xml?"application/xml; charset=utf-8":"text/plain; charset=utf-8", "X-Content-Type-Options":"nosniff", "Cache-Control":"public, max-age=120, no-transform"}});
  }
  const alias = /^\/(ru\/|zh-hans\/|hi\/)?playground\/?$/.exec(path);
  if (alias && !url.search) return Response.redirect("https://api.yople.org/" + (alias[1] || ""), 308);
  const html = pages.has(path) && !url.search && acceptsHTML(request.headers.get("Accept"));
  const asset = /^\/_astro\/[A-Za-z0-9_-][A-Za-z0-9._-]{0,200}\.(js|css|woff2)$/.test(path) && !path.includes("..");
  const extra = ["/favicon.svg", "/THIRD-PARTY.txt"].includes(path);
  if (!html && !asset && !extra) return null;
  const file = html ? pages.get(path) : path.slice(1);
  const headers = new Headers({
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": playgroundPolicy,
    "Cache-Control": asset ? "public, max-age=31536000, immutable, no-transform" : "public, max-age=120, no-transform",
    "Vary": html ? "Accept" : "Accept-Encoding",
    "Link": '<https://api.yople.org/openapi.json>; rel="service-desc", <https://docs.yople.org/api/>; rel="service-doc"',
  });
  let upstream;
  try {
    upstream = await fetch(mirror + file, {method: request.method, redirect: "manual", signal: AbortSignal.timeout(12000), cf: {cacheTtlByStatus: {"200": 120, "400-599": -1}}});
  } catch { return new Response("Playground is temporarily unavailable. The public API remains at /v1.", {status: 503, headers: {...Object.fromEntries(headers), "content-type": "text/plain; charset=utf-8", "cache-control": "no-store", "retry-after": "60"}}); }
  if (!upstream.ok) return new Response("Playground is temporarily unavailable. The public API remains at /v1.", {status: upstream.status === 404 ? 503 : 502, headers: {...Object.fromEntries(headers), "content-type": "text/plain; charset=utf-8", "cache-control": "no-store", "retry-after": "60"}});
  const types = {js: "text/javascript", css: "text/css", woff2: "font/woff2", svg: "image/svg+xml", txt: "text/plain"};
  headers.set("Content-Type", html ? "text/html; charset=utf-8" : types[file.split(".").pop()] + (file.endsWith(".woff2") ? "" : "; charset=utf-8"));
  const etag = upstream.headers.get("ETag");
  if (etag) headers.set("ETag", etag);
  const weak = tag => tag.trim().replace(/^W\//, "");
  const tags = request.headers.get("If-None-Match");
  if (tags && (tags.trim() === "*" || (etag && tags.split(",").some(t => weak(t) === weak(etag))))) return new Response(null, {status: 304, headers});
  return new Response(request.method === "HEAD" ? null : upstream.body, {headers});
}
