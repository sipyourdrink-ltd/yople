/** Run after the Astro build and the final Pages filename mapping. No network access. */
import assert from "node:assert/strict";
import { readFileSync, readdirSync, statSync } from "node:fs";
import test from "node:test";
import site from "../edge/site.mjs";

const host = "https://yople.org";
const mirror = "https://sipyourdrink-ltd.github.io/yople/";
const dist = new URL("../dist/", import.meta.url);
const bytes = name => readFileSync(new URL(name, dist));
const json = name => JSON.parse(bytes(name));
const get = (path, accept = "text/html") =>
  site.fetch(new Request(new URL(path, host), { headers: { accept } }));

// Match tags and quoted or unquoted attributes in the generated Astro markup.
function tags(html, names) {
  const opening = new RegExp("<(?:" + names + ")(?=\\s|>)([^>]*)>", "gi");
  return [...html.matchAll(opening)].map(([, attrs]) => {
    const pairs = attrs.matchAll(/\s([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/g);
    return Object.fromEntries(Array.from(pairs, ([, key, a, b, c]) => [key, a ?? b ?? c]));
  });
}

// Catalog strings are literal text. Only strip tags from rendered HTML.
const literal = s => s.replace(/[^\p{L}\p{N}]+/gu, "").toLowerCase();
function plain(s) {
  return s.replace(/<[^>]*>/g, " ").replace(/&(?:amp|apos|quot|lt|gt|nbsp|#\d+|#x[\da-f]+);/gi, " ")
    .replace(/[^\p{L}\p{N}]+/gu, "").toLowerCase();
}

test("Hosted pages, legacy URLs and referenced files via the production Worker", async t => {
  t.mock.method(globalThis, "fetch", async (url, options) => {
    assert(url.startsWith(mirror));
    assert.equal(options.redirect, "manual");
    const file = new URL(url.slice(mirror.length), dist);
    assert(file.href.startsWith(dist.href));
    if (!statSync(file, { throwIfNoEntry: false })?.isFile()) return new Response(null, { status: 404 });
    return new Response(readFileSync(file));
  });
  const index = json("index.json");
  const pages = new Map([
    ["/automations", "automations.html"], ["/procedures", "procedures.html"],
    ["/", "index.html"], ["/about", "about.html"], ["/agents", "agents.html"],
    ["/exchange/", "exchange/index.html"],
    ["/press/", "press/index.html"], ["/playground", "playground.html"],
    ["/roles","roles/index.html"], ["/departments", "departments/index.html"], ["/legal", "legal/index.html"],
    ...["terms", "privacy", "attribution"].map(id => ["/" + id, "legal/" + id + "/index.html"]),
  ]);
  for (const type of ["departments", "workflows", "roles"]) {
    for (const { id } of index[type]) pages.set("/" + type + "/" + id, type + "/" + id + ".html");
  }

  for (const kind of ["companies", "enterprises", "graphs", "sops"]) {
    pages.set("/" + kind, kind + "/index.html");
    for (const row of json(kind + ".json")[kind]) {
      const slug = kind + "/" + row.id.toLowerCase();
      pages.set("/" + slug, slug + ".html");
    }
  }
  const translated = new Map();
  for (const prefix of ["ru","zh-hans","hi"]) {
    translated.set("/"+prefix+"/",prefix+"/index.html");
    translated.set("/"+prefix+"/agents",prefix+"/agents.html");
    translated.set("/"+prefix+"/playground",prefix+"/playground.html");
  }
  // Keep the English page inventory separate from its translated entry points.
  const all = await (await get("/sitemap.xml")).text();
  const sitemap = all.replace(/<loc>([^<]+)<\/loc>/g, (tag, url) =>
    translated.has(new URL(url).pathname) ? "" : tag);
  const urls = Array.from(sitemap.matchAll(/<loc>([^<]+)<\/loc>/g), m => m[1]);
  assert.equal(urls.length, index.workflows.length + 176);
  assert.deepEqual(urls.sort(), [...pages.keys()].filter(path=>path!=="/playground").map(path => host + path).sort());
  for (const route of translated.keys()) if (!route.endsWith("/playground")) assert(all.includes("<loc>" + host + route + "</loc>"));
  const links = new Map();
  const assets = new Set();
  const ids = new Map();
  const fragments = [];
  const answers = index.answers.flatMap(({ path }) => {
    const { gap, check } = json(path);
    return [plain(gap), plain(check)];
  });

  await t.test(`${pages.size} HTML responses, canonical targets, static headings and clean local links`, async () => {
    for (const [path, file] of pages) {
      const response = await get(path);
      assert.equal(response.status, 200, path);
      assert.match(response.headers.get("Content-Type"), /^text\/html/);
      assert.match(response.headers.get("Cache-Control"), /no-transform/);
      const raw = await response.text();
      assert.equal(raw, bytes(file).toString(), path + " resolves to the wrong origin file");
      const html = raw.replace(/<(script|style)\b([^>]*)>[\s\S]*?<\/\1>/gi, "<$1$2></$1>");
      const canonical = tags(html, "link").filter(a => a.rel === "canonical");
      assert.deepEqual(canonical.map(a => a.href), [path === "/playground" ? "https://api.yople.org/" : host + path], path);
      const headings = [...html.matchAll(/<h1\b[^>]*>([\s\S]*?)<\/h1>/gi)];
      assert.equal(headings.length, 1, path + " needs exactly one h1");
      assert(plain(headings[0][1]), path + " has an empty heading");
      ids.set(path, new Set(tags(html, "[a-z][\\w-]*").map(tag => tag.id).filter(Boolean)));
      const local = new Set();
      for (const tag of tags(html, "a|link|img|script|astro-island|source|video")) {
        for (const attr of ["href", "src", "component-url", "renderer-url", "poster"]) {
          if (!tag[attr]) continue;
          const url = new URL(tag[attr], host + path);
          assert.notEqual(url.hostname, "www.yople.org", path);
          if (url.hostname !== "yople.org") continue;
          assert.equal(url.origin, host, path);
          const dest = url.pathname;
          assert(!dest.endsWith(".html"), path + " links to " + dest);
          if (translated.has(dest)) continue; // Validated separately by languages.test.mjs
          if (pages.has(dest)) {
            local.add(dest);
            if (url.hash) fragments.push([dest, url.hash.slice(1)]);
          } else if (dest !== "/mcp") assets.add(dest);
        }
      }
      links.set(path, local);
    }
    for (const [path, id] of fragments) assert(ids.get(path).has(id), path + "#" + id);
    for (const { id } of index.departments) {
      const dept = "/departments/" + id;
      assert(links.get("/departments").has(dept), dept);
      for (const { workflow } of json(dept.slice(1) + ".json").scenarios) {
        assert(links.get(dept).has("/workflows/" + workflow), dept + " missing " + workflow);
      }
    }
  });

  await t.test("every physical HTML and legacy directory URL redirects in one hop", async () => {
    for (const [path, file] of pages) {
      const aliases = new Set(["/" + file]);
      if (!path.endsWith("/")) aliases.add(path + "/");
      if (file.endsWith("/index.html")) {
        aliases.add("/" + file.slice(0, -10));
        aliases.add("/" + file.slice(0, -11));
      }
      aliases.delete(path);
      for (const origin of [host, "http://www.yople.org"]) {
        for (const old of origin === host ? aliases : [...aliases, path]) {
          const res = await get(origin + old + "?view=full");
          assert.equal(res.status, 308, old);
          assert.equal(res.headers.get("Location"), host + path + "?view=full", old);
        }
      }
    }
  });

  await t.test("all stages and fictional cases render without disclosing practice answers", async () => {
    assert(pages.has("/workflows/seed-to-news-draft"));
    assert.equal(index.answers.length, index.workflows.length);
    for (const { id, path } of index.workflows) {
      const url = "/workflows/" + id;
      const card = json(path);
      const html = bytes(pages.get(url)).toString();
      const text = plain(html);
      const md = await get(url, "text/markdown");
      assert.equal(md.status, 200, url);
      assert.match(md.headers.get("Content-Type"), /^text\/markdown/);
      assert.equal(md.headers.get("Vary"), "Accept");
      const markdown = await md.text();
      assert.equal(markdown, bytes(url.slice(1) + ".md").toString(), id);
      assert(markdown.includes(host + url + ")"), id);
      assert(markdown.includes(card.case) && text.includes(literal(card.case)), id + " missing case");
      const rows = [...html.matchAll(/<li\b([^>]*)>([\s\S]*?)<\/li>/gi)]
        .filter(m => /\bid=["']?stage-/.test(m[1]));
      assert.equal(rows.length, card.stages.length, id);
      for (const [i, stage] of card.stages.entries()) {
        const row = rows[i][0];
        assert.equal(tags(row, "li")[0].id, "stage-" + stage.id, id);
        const refs = tags(row, "a").map(a => a.href);
        assert(refs.includes("/roles/" + stage.role), id);
        assert.deepEqual(refs.filter(a => a.startsWith("#stage-")), stage.depends_on.map(d => "#stage-" + d), id);
        if (stage.instruction) assert(plain(row).includes(literal(stage.instruction)), id + "/" + stage.id);
        assert(markdown.includes((i + 1) + ". " + stage.id + " · [" + stage.role + "]"), id);
      }
      const payload = plain(html.replaceAll("&quot;", '"')) + plain(markdown);
      assert(!answers.some(answer => payload.includes(answer)), "Answer text exposed by " + id);
    }
  });

  await t.test("local data, scripts, styles, fonts and images are routable", async () => {
    const chunks = readdirSync(new URL("_astro/", dist));
    assert(chunks.some(f => f.endsWith(".js")) && chunks.some(f => f.endsWith(".css")));
    for (const f of chunks) {
      const path = "/_astro/" + f;
      assets.add(path);
      if (f.endsWith(".css")) {
        const css = bytes(path.slice(1)).toString();
        for (const [, ref] of css.matchAll(/url\(["']?([^'")]+)["']?\)/g)) {
          const target = new URL(ref, host + path);
          if (target.origin === host) assets.add(target.pathname);
        }
      }
    }
    for (const path of assets) {
      const res = await get(path);
      assert.equal(res.status, 200, "Missing asset or noncanonical page " + path);
      assert((await res.arrayBuffer()).byteLength, path + " is empty");
    }
    t.diagnostic(assets.size + " distinct local assets checked");
  });
});

test("Quick start and contextual prompts reference the correct published JSON", () => {
  const home = bytes("index.html").toString();
  for (const expected of ["Quick start", "Agent prompt", "Claude Code", "MCP URL", "Copy prompt", "View prompt", host + "/library.json"])
    assert(home.includes(expected), expected);
  for (const {url, path} of json("library.json").records) {
    const html = bytes(url.slice(host.length + 1) + ".html").toString();
    assert(html.includes("Copy prompt"), url);
    assert(html.includes(host + "/" + path), path);
  }
});
