// Exercise the shipped HTML through the public-site Worker. No external requests.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import site from "../edge/site.mjs";
import api from "../build/api.mjs";
import { translationsByLanguage } from "../src/i18n/text.js";

const host = "https://yople.org";
const roots = {en:"/", ru:"/ru/", "zh-Hans":"/zh-hans/", hi:"/hi/"};
const read = name => readFileSync(new URL("../dist/" + name, import.meta.url), "utf8");
const get = (path, method = "GET") => site.fetch(new Request(host + path, {
  method, headers: {"Accept-Language":"fr, he, ar", Accept:"text/html"}
}));
const commands = html => [...html.matchAll(/<pre>([\s\S]*?)<\/pre>/g)]
  .filter((_, n) => n !== 1).map(m => m[1]); // The second block is a natural language example.
const hrefs = html => [...html.match(/<article class="prose">([\s\S]*?)<\/article>/)[1]
  .matchAll(/href="(.*?)"/g)].map(m => m[1]).sort();

test("Each home links to the public workflow form without passing search data", () => {
  const template = "suggest-workflow.yml";
  const form = readFileSync(new URL("../.github/ISSUE_TEMPLATE/" + template, import.meta.url), "utf8");
  assert.match(form, /This issue will be public/);
  const url = "https://github.com/sipyourdrink-ltd/yople/issues/new?template=" + template;
  for (const [lang, base] of Object.entries(roots)) {
    const html = read(base.slice(1) + "index.html");
    const {home, search} = translationsByLanguage[lang];
    const links = [...html.matchAll(/<a\b[^>]*href="([^"]*\/issues\/new[^"]*)"[^>]*>/g)];
    assert.deepEqual(links.map(link => link[1]), [url], lang);
    assert.match(links[0][0], /aria-describedby="suggest-note"/);
    const header = html.slice(html.indexOf('class="library-heading"'), html.indexOf('id="search-scope"'));
    for (const text of [search.directory, home.suggest, home.suggestNote, 'id="suggest-note"', url])
      assert(header.includes(text), lang + " missing " + text);
  }
});

test("Eight self-canonical entry points with reciprocal language links and explicit URLs", async t => {
  const upstream = "https://sipyourdrink-ltd.github.io/yople/";
  t.mock.method(globalThis, "fetch", async url => {
    assert(url.startsWith(upstream));
    return new Response(read(url.slice(upstream.length)));
  });
  const sitemap = read("sitemap.xml");
  const en = read("agents.html");
  assert.equal(commands(en).length, 5);
  for (const [lang, base] of Object.entries(roots)) {
    for (const suffix of ["", "agents"]) {
      const route = base + suffix;
      const file = base.slice(1) + (suffix || "index") + ".html";
      const response = await get(route);
      assert.equal(response.status, 200, route);
      assert(!response.headers.has("Location"));
      assert(!response.headers.has("X-Robots-Tag"));
      const head = await get(route, "HEAD");
      assert.equal(head.status, 200);
      assert.equal(await head.text(), "");
      const html = await response.text();
      assert.equal(html, read(file));
      assert(html.includes('<html lang="' + lang + '"'));
      assert.equal(sitemap.split("<loc>" + host + route + "</loc>").length, 2);
      assert.equal(html.match(/rel="canonical"/g)?.length, 1);
      assert(html.includes('rel="canonical" href="' + host + route + '"'));
      assert(html.includes('property="og:url" content="' + host + route + '"'));
      assert.doesNotMatch(html, /<meta[^>]+noindex|\{(?:workflows|departments)\}/i);
      const alternates = [...html.matchAll(/<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"/g)];
      assert.equal(alternates.length, 5);
      for (const [code,prefix] of Object.entries({...roots,"x-default":"/"})) {
        assert(alternates.some(([,key,url]) => key === code && url === host + prefix + suffix));
        if (code !== "x-default") assert(html.includes('href="' + prefix + suffix + '" data-language="' + code + '"'));
      }
      const metadata = JSON.parse(html.match(/<script type="application\/ld\+json">(.+?)<\/script>/)[1])["@graph"][1];
      assert.equal(metadata.inLanguage, lang);
      assert.equal(metadata.url, host + route);
      if (lang !== "en") assert.match(html, /<span lang="en">English<\/span>/);
      if (suffix) {
        assert(html.includes(translationsByLanguage[lang].search.agentHelp));
        assert.deepEqual(commands(html), commands(en), route);
        assert.deepEqual(hrefs(html), hrefs(en), route);
      } else {
        assert(html.includes('href="' + base + 'agents"'));
        assert(html.includes('class="dir-title" lang="en"'));
        assert(html.includes('href="/workflows/seed-to-news-draft"'));
      }
      for (const alias of new Set(["/" + file, suffix ? route + "/" : base.slice(0,-1)])) {
        if (!alias) continue;
        const redirect = await get(alias + "?view=full");
        assert.equal(redirect.status, 308, alias);
        assert.equal(redirect.headers.get("Location"), host + route + "?view=full");
      }
    }
  }
});

test("UI coverage follows the English labels, departments and MCP identifiers", () => {
  const departments = JSON.parse(read("index.json")).departments.map(d => d.id).sort();
  function check(source, target, path) {
    if (typeof source === "string") {
      assert.equal(typeof target, "string", path);
      assert(target.trim(), path);
      for (const variable of source.match(/\{\w+\}/g) || []) assert(target.includes(variable), path);
    } else {
      if (Array.isArray(source)) assert.equal(target.length, source.length, path);
      for (const [key, value] of Object.entries(source)) {
        if (key === "one" && path.startsWith("zh-Hans.")) continue;
        check(value, target[key], path + "." + key);
      }
    }
  }
  for (const [lang, labels] of Object.entries(translationsByLanguage)) {
    if (lang === "en") continue;
    check(translationsByLanguage.en, labels, lang);
    assert.deepEqual(Object.keys(labels.departments).sort(), departments);
    for (const token of ["search_library","get_record","https://yople.org/library.json"]) {
      assert(labels.quick.prompt.includes(token), lang + " prompt lacks " + token);
    }
    assert(labels.search.help.includes("news draft"));
    assert(labels.search.agentHelp.includes("news draft"));
  }
});

test("The English search example resolves to the same workflow over REST and MCP", async t => {
  const requests = [];
  t.mock.method(globalThis, "fetch", async url => {
    requests.push(url);
    const path = new URL(url).pathname.slice("/yople/".length);
    assert.match(path, /^summaries\/parts(?:\/[a-f0-9]{64})?\.json$/);
    return new Response(read(path));
  });
  const query = "news draft";
  const id = "seed-to-news-draft";
  const rest = await api.fetch(new Request("https://api.yople.org/v1/search?q=" + encodeURIComponent(query),
    {headers: {"CF-Connecting-IP":"192.0.2.42"}}), {RATE:{limit:async () => ({success:true})}});
  assert.equal(rest.status, 200);
  const {items, snapshot} = await rest.json();
  assert.equal(snapshot, JSON.parse(read("library.json")).snapshot);
  assert.equal(items[0].id, id);
  const mcp = await site.fetch(new Request(host + "/mcp", {
    method:"POST", headers:{"Content-Type":"application/json", Accept:"application/json, text/event-stream",
      "MCP-Protocol-Version":"2025-11-25"},
    body:JSON.stringify({jsonrpc:"2.0", id:1, method:"tools/call",
      params:{name:"search_library", arguments:{query}}})
  }));
  assert.equal(mcp.status, 200);
  const root = "https://sipyourdrink-ltd.github.io/yople/summaries/parts";
  const manifest = JSON.parse(read("summaries/parts.json"));
  assert.deepEqual(requests,[root+".json", ...[...manifest.records.parts, ...manifest.workflows.parts].map(p => root+"/"+p.sha256+".json")]);
  assert.equal((await mcp.json()).result.structuredContent.rows[0].id, id);
});
