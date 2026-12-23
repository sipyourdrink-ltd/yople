// Exercise the actual shipped bundles. The mocked Pages source serves public JSON only.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import test from "node:test";
import { gzipSync } from "node:zlib";
import api from "../build/api.mjs";
import { createSearch } from "../shared/search.mjs";
import { items, snapshot } from "../src/lib/catalog.js";

const library = JSON.parse(readFileSync("dist/library.json"));
test("the compact search projection preserves every title, department and lookup digest", () => {
  const full = JSON.parse(readFileSync("dist/index.json"));
  const search = JSON.parse(readFileSync("dist/summaries/catalog.search.json"));
  assert.deepEqual(search.records, library.records);
  assert.equal(search.snapshot, library.snapshot);
  assert.equal(search.workflows.length, full.workflows.length);
  for (const [i, row] of full.workflows.entries()) {
    const {keywords, scenarios, ...fields} = search.workflows[i];
    const {scenarios:original, ...indexFields} = row;
    assert.deepEqual(fields, indexFields);
    assert.equal(keywords, items[i].keywords);
    assert.deepEqual(scenarios, original.map(({title, department}) => ({title, department})));
  }
});

const workflow = row => row.kind === "workflow";
const ids = rows => rows.map(row => row.id);
const keys = rows => rows.map(row => row.kind + "/" + row.id);
const seed = "seed-to-news-draft";
const backup = "alternate-source-readiness";
const examples = [
  ["manual rerun", "scheduled-run-recovery"],
  ["radio listener disconnect", "radio-listener-disconnects"],
  ["track quality", "radio-listener-disconnects"],
  ["invented causes", "ai-lesson-evidence-studio"],
  ["paper festival", "ai-paper-festival-circuit"],
  ["AI editorial mandate", "ai-delegated-edition-partition"],
  ["AI event detector", "ai-event-detector-matching"],
  ["folded sheet", "ai-folded-issue-production"],
  ["changing handbook", "ai-reference-desk-reconstruction"],
  ["ranked choice", "ai-panel-transfer-round"],
  ["envy-free split", "ai-allocation-own-valuation"],
  ["balance a pickup", "ai-notation-pickup-pair"],
  ["animation keys", "ai-motion-key-intervals"],
  ["AI taxonomy", "ai-class-instance-level"],
  ["simulated instant", "ai-sim-release-tie"],
  ["changing toolbar", "ai-toolbar-entry-anchor"],
  ["bubbles by area", "ai-chart-bubble-area"],
  ["reversed coordinate", "ai-map-axis-order"],
  ["loose components", "ai-museum-object-level"],
  ["separate incidents", "ai-service-incident-threading"],
  ["first increment", "ai-project-vertical-slice"],
  ["rate calculation", "ai-sheet-fill-anchors"],
  ["shifted argument", "ai-positional-slot-insertion"],
  ["menu letters", "ai-locale-menu-mnemonics"],
  ["recall lessons", "ai-spaced-recall-calendar"],
  ["uneven observation intervals", "ai-observation-step-mean"],
  ["print jobs", "ai-print-run-changeovers"],
  ["back", backup], ["backup supplier", backup], ["BACKUP SUPP", backup], [backup, backup],
  ["news draft", seed], [seed.toUpperCase(), seed], ["AI news", seed], ["новости ИИ", seed],
  ["人工智能新闻", seed], ["एआई समाचार", seed], ["supplier zzznomatch", null],
  ["Contract clause needs counsel review", "legal-adversarial-review"],
  ["invoice mismatch", "procure-to-pay-3way"],
  ["disputed crate", "disputed-crate-commit"], ["AI tile box", "ai-tile-box-merge"],
  ["judge tie credit", "ai-judge-tie-credit"], ["TRACE transcript", "trace-transcript-review"], ["журнал вызовов TRACE", "trace-transcript-review"],
  ["TRACE historical freshness", "trace-historical-window"], ["архивная проверка TRACE", "trace-historical-window"],
  ["Проверить готовность возвращённого набора", "kit-return-readiness"],
  ["核对共享套件的实际交接", "kit-handoff-review"],
  ["核对美术课的打包清单", "reusable-session-packing"],
  ["Рассчитать день напоминания о проверке описи", "reminder-anchor-review"],
  ["Сравнить время выпуска записи TRACE с архивными отметками", "trace-historical-window"],
  ["TRACE appraisal", "trace-outcome-brief"], ["заключение TRACE", "trace-outcome-brief"],
  ["журнал вызовов TRACE договор", null],
  ["edback", null], ["zzznomatch", null], ["...", null]
];
async function rest(query, extra = "") {
  const req = new Request("https://api.yople.org/v1/search?q=" + encodeURIComponent(query) + extra,
    {headers:{"CF-Connecting-IP":"192.0.2.42"}});
  const r = await api.fetch(req, {RATE:{limit:async () => ({success:true})}});
  assert.equal(r.status, 200);
  assert.equal(r.headers.get("X-Yople-Snapshot"), snapshot);
  const result = await r.json();
  assert.equal(result.snapshot, snapshot);
  return result;
}
async function call(server, name, args) {
  const r = await server.fetch(new Request("https://yople.org/mcp", {
    method:"POST", headers:{"Content-Type":"application/json", Accept:"application/json, text/event-stream",
      "MCP-Protocol-Version":"2025-11-25"},
    body:JSON.stringify({jsonrpc:"2.0", id:1, method:"tools/call", params:{name, arguments:args}})
  }));
  assert.equal(r.status, 200);
  const result = (await r.json()).result;
  assert(!result.isError);
  return result.structuredContent;
}

test("IDs are unambiguous within a kind, prefix matching is bounded and pages are stable", async () => {
  const find = createSearch(library.records);
  for (const row of library.records) {
    const result = find(" " + row.id.toUpperCase() + " ", r => r.kind === row.kind);
    assert.deepEqual(keys(result.rows), keys([row]));
  }
  assert.deepEqual(keys((await rest("harvest-network")).items), ["enterprise/harvest-network","graph/harvest-network"]);
  assert.equal((await rest("sop-ops-02")).items[0].id, "SOP-OPS-02");
  assert.equal(find("ba", workflow).rows.some(r => r.id === backup), false);
  assert.equal(find("bAcK", workflow).rows[0].id, backup);
  assert.equal(find("backup supplier").rows[0].id, backup);
  assert.deepEqual(find("backup unrecognizedword").rows, []);
  const all = await rest("back", "&limit=25");
  const paged = [];
  let offset = 0;
  do {
    const page = await rest("back", "&limit=2&offset=" + offset);
    assert.equal(page.total, all.total);
    assert(page.items.length > 0 && page.items.length <= 2);
    paged.push(...page.items);
    offset = page.next_offset;
    if (offset !== null) assert.equal(offset, paged.length);
  } while (offset !== null);
  assert.equal(paged.length, all.total);
  assert.deepEqual(keys(paged), keys(all.items));
  assert(!all.items.some(row => row.id === "orchard-union"));
  assert.equal((await rest("news draft")).fallback, undefined);
  assert.equal((await rest("AI news")).fallback, "without-ai");
  assert.equal((await rest("AI zzznomatch")).fallback, undefined);
  assert.equal((await rest("I need help checking a backup supplier")).fallback, "partial");
  const spec = await api.fetch(new Request("https://api.yople.org/openapi.json", {
    headers:{"CF-Connecting-IP":"192.0.2.42","If-None-Match":'W/"'+snapshot+'-/openapi.json-application/json-v1"'}
  }), {RATE:{limit:async () => ({success:true})}});
  assert.equal(spec.status, 200);
  assert.match(spec.headers.get("ETag"), /-v2"$/);
});

for (const mode of ["--origin", "frozen"]) {
  test("Homepage, REST and hosted MCP search parity · " + mode, async t => {
    const bytes = execFileSync(process.execPath, ["edge/bundle.mjs", ...(mode === "frozen" ? [] : [mode])],
      {maxBuffer:2 ** 21, stdio:["ignore","pipe","pipe"]});
    assert(bytes.length < 2 ** 21);
    assert(gzipSync(bytes).length < 1800000);
    const server = (await import("data:text/javascript;base64," + bytes.toString("base64"))).default;
    const requests = [];
    const origin = "https://sipyourdrink-ltd.github.io/yople/";
    const master = JSON.parse(readFileSync("dist/summaries/parts.json"));
    const paths = list => list.parts.map(p => "summaries/parts/"+p.sha256+".json");
    const flow = ["summaries/parts.json", ...paths(master.workflows)];
    const both = ["summaries/parts.json", ...paths(master.records), ...paths(master.workflows)];
    t.mock.method(globalThis, "fetch", async url => {
      const file = url.slice(origin.length);
      requests.push(file);
      assert(url.startsWith(origin) && both.includes(file));
      return new Response(readFileSync("dist/" + file));
    });
    assert.equal(snapshot, library.snapshot);
    const ui = createSearch(items,items);
    for (const [query, expected] of examples) {
      const found = ui(query);
      assert.equal(found.rows[0]?.id ?? null, expected, query);
      const all = await rest(query);
      const filtered = await rest(query, "&kind=workflow");
      const mcp = await call(server, "search_library", {query, limit:10});
      const viaKind = await call(server, "search_library", {query, kind:"workflow", limit:10});
      const legacy = await call(server, "search_workflows", {query});
      assert.equal(mcp.snapshot, snapshot);
      assert.equal(viaKind.snapshot, snapshot);
      assert.equal(legacy.snapshot, snapshot);
      assert.equal(all.items[0]?.id ?? null, expected, query);
      assert.deepEqual(keys(all.items), keys(mcp.rows), query);
      assert.deepEqual(ids(filtered.items), ids(found.rows.slice(0,10)), query);
      assert.deepEqual(ids(viaKind.rows), ids(filtered.items), query);
      assert.deepEqual(ids(legacy.rows), ids(found.rows.slice(0,3)), query);
      assert.equal(found.fallback, viaKind.fallback);
      assert.equal(mcp.fallback, all.fallback);
    }
    let secondary = 0;
    for (const card of items) for (const scenario of card.scenarios.slice(1)) {
      const query = scenario.title;
      const direct = (await call(server, "search_workflows", {query})).rows[0];
      assert.equal(direct.id, card.id);
      assert.equal(direct.title, query);
      assert.equal(direct.department, scenario.department);
      assert.equal((await call(server, "search_library", {query,kind:"workflow"})).rows[0].id, card.id);
      assert.equal((await rest(query, "&kind=workflow")).items[0].id, card.id);
      assert.equal(ui(query).rows[0].id, card.id);
      secondary++;
    }
    assert(secondary > 0);
    const expected = [
      ...examples.flatMap(() => [...both,...both,...flow]),
      ...Array.from({length:secondary}, () => [...flow,...both]).flat(),
    ];
    assert.deepEqual(requests, mode === "frozen" ? [] : expected);
  });
}

test("A shorter label completion wins a prefix tie before alphabetical ID order", () => {
  const find = createSearch([
    {kind:"workflow", id:"a", title:"Backpressure"},
    {kind:"workflow", id:"z", title:"Backup"}
  ]);
  assert.deepEqual(ids(find("back").rows), ["z", "a"]);
  assert.deepEqual(ids(find("backp").rows), ["a"]);
});

test("A type query favors the requested kind without hiding title hits or overriding a filter", () => {
  const chooser = {id:"virtual-list", title:"Virtual list position", kind:"workflow"};
  const studio = {id:"rose-studio", title:"Rose studio", kind:"company"};
  const find = createSearch([chooser, studio]);
  assert.deepEqual(find("virtual companies").rows, [studio, chooser]);
  assert.deepEqual(find("companies", workflow).rows, [chooser]);
  assert.deepEqual(find("virtual-list").rows, [chooser]);
  assert.deepEqual(find("virtual position").rows, [chooser]);
});
