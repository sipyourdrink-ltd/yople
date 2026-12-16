// Compare the shipped Python adapter with the unchanged browser/Worker search.
// Python test discovery stays independent of Node; npm test runs this after build.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { before, test } from "node:test";
import { createSearch } from "../shared/search.mjs";
import { keywords } from "../shared/fields.mjs";
import { cards, items } from "../src/lib/catalog.js";

const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const python = process.env.YOPLE_PYTHON || "python";
const library = JSON.parse(readFileSync(new URL("../dist/library.json", import.meta.url)));
const find = createSearch(library.records, items);
const kinds = [...new Set(library.records.map(row => row.kind))].sort();
const ids = rows => rows.map(row => row.id);
const queries = [];
const add = (query, kind = "", limit = 10) => {
  const index = queries.length;
  queries.push({query, kind, limit});
  return index;
};
const harvest = add("harvest", "graph", 5);
const exact = library.records.map(row => ({row, index:add(" " + row.id.toUpperCase() + " ", row.kind)}));
const sops = library.records.filter(row => row.kind === "sop")
  .map(row => ({row, index:add(row.id.toLowerCase(), "sop")}));
const filters = [];
for (const kind of ["", ...kinds]) {
  for (const query of ["", "  ", "harvest", "harvest-network", "news", "finance", "companies"])
    for (const limit of [1, 5, 10]) filters.push(add(query, kind, limit));
}
const bounded = [
  "ba", "back", "BACKUP SUPP", "edback", "backup supplier", "supplier zzznomatch",
  "backup unrecognizedword", "news draft", "invoice mismatch", "AI", "claims",
  "SOP-OPS-02", "harvest-network", "...", "zzznomatch", "123456789",
].flatMap(query => [add(query), add(query, "workflow")]);
const languages = [
  "AI news", "news AI", "новости ИИ", "НовоСТИ", "договор", "урожай",
  "בינה מלאכותית חדשות", "חדשות", "חשבונית", "משפטי", "एआई समाचार", "समाचार",
  "人工智能新闻", "新闻", "ＡＩ　ｎｅｗｓ", "ＳＯＰ－ＯＰＳ－０２", "non-profit", "non profit",
].flatMap(query => [add(query), add(query, "workflow")]);
const community = [
  ["недостающие детали", "kit-return-readiness"],
  ["借用时段", "kit-loan-window"],
  ["见证领取", "kit-handoff-review"],
  ["美术课的打包清单", "reusable-session-packing"],
  ["reusable session packing", "reusable-session-packing"],
  ["packing list", "reusable-session-packing"],
  ["reminder lead time", "reminder-anchor-review"],
  ["TRACE transcript", "trace-transcript-review"],
  ["журнал вызовов TRACE", "trace-transcript-review"],
  ["TRACE historical freshness", "trace-historical-window"],
  ["архивная проверка TRACE", "trace-historical-window"],
  ["TRACE appraisal", "trace-outcome-brief"],
  ["заключение TRACE", "trace-outcome-brief"],
  ["журнал вызовов TRACE договор", null],
  ["недостающие детали договора", null],
  ["借用时段 会议室", null],
  ["见证领取 奖金", null],
  ["美术课的打包清单 采购订单", null],
].flatMap(([query, id]) => ["", "workflow"].map(kind => ({index:add(query, kind), id})));
const fallbacks = [
  "AI news", "news AI", "AI zzznomatch", "ai backup supplier", "backup AI supplier",
  "I need help checking a backup supplier", "I need help checking zzznomatch qqqnomatch",
  "Contract clause needs counsel review", "I need a supplier review before signing",
  "Нужно проверить папки и совпадающие имена файлов", "Проверь две редакции и перенос разделов",
].flatMap(query => [add(query), add(query, "workflow")]);
const secondary = items.flatMap(card => card.scenarios.slice(1).map(scenario => ({
  card, title:scenario.title, index:add(scenario.title, "workflow"),
})));

function runPython(program, input) {
  const text = execFileSync(python, ["-B", "-c", program, dist], {
    input:JSON.stringify(input), encoding:"utf8", maxBuffer:32 * 1024 * 1024, timeout:120000,
  });
  return JSON.parse(text);
}

let actual;
before(() => {
  actual = runPython(`
import json, sys
sys.path.insert(0, sys.argv[1])
import catalog_mcp
requests = json.load(sys.stdin)
results = [catalog_mcp.search_library(**request) for request in requests]
print(json.dumps(results, ensure_ascii=False))
`, queries);
  assert.equal(actual.length, queries.length);
});

function expected(index) {
  const {query, kind, limit} = queries[index];
  const result = find(query, row => !kind || row.kind === kind);
  return {...result, rows:result.rows.slice(0, limit), snapshot:library.snapshot};
}

function parity(index) {
  assert.deepEqual(actual[index], expected(index), JSON.stringify(queries[index]));
  for (const row of actual[index].rows) {
    const canonical = library.records.find(record => record.kind === row.kind && record.id === row.id);
    assert(canonical, "Unknown returned record: " + row.kind + "/" + row.id);
    assert.equal(row.url, canonical.url);
    assert.equal(row.sha256, canonical.sha256);
  }
}

test("stdio harvest graph search returns only harvest-network, with the catalog snapshot", () => {
  assert.deepEqual(ids(actual[harvest].rows), ["harvest-network"]);
  parity(harvest);
});

test("stdio exact IDs cover every catalog record and retain canonical SOP case", t => {
  assert(exact.length > 0 && sops.length > 0);
  for (const {row, index} of [...exact, ...sops]) {
    assert.deepEqual(actual[index].rows, [row], row.kind + "/" + row.id);
    parity(index);
  }
  t.diagnostic(`${exact.length} exact catalog IDs and ${sops.length} lowercase SOP requests checked`);
});

test("stdio kind filters, limit and browse order match the canonical catalog search", () => {
  for (const index of filters) parity(index);
});

test("stdio whole-word, bounded prefix, missing-word and unknown-query behavior matches JS", () => {
  assert.deepEqual(find("edback").rows, []);
  assert.deepEqual(find("backup unrecognizedword").rows, []);
  assert.equal(find("ba", row => row.kind === "workflow").rows.some(row => row.id === "alternate-source-readiness"), false);
  for (const index of bounded) parity(index);
});

test("stdio EN, RU, HE, HI, Chinese and NFKC queries preserve canonical results", () => {
  for (const index of languages) parity(index);
});

test("community searches find the intended workflow and respect unrelated qualifiers", () => {
  for (const {index, id} of community) {
    parity(index);
    const {rows, fallback} = actual[index];
    const {query} = queries[index];
    assert.equal(fallback, undefined, query);
    if (id === null) assert.deepEqual(rows, [], query);
    else {
      assert.equal(rows[0]?.kind, "workflow", query);
      assert.equal(rows[0].id, id, query);
    }
  }
});

test("stdio AI and long-question fallback labels match without silently dropping unknown words", () => {
  assert.equal(find("AI news").fallback, "without-ai");
  assert.equal(find("I need help checking a backup supplier").fallback, "partial");
  assert.deepEqual(find("AI zzznomatch"), {rows:[]});
  for (const index of fallbacks) parity(index);
});

test("stdio indexes secondary scenario titles and the same generated workflow vocabulary", t => {
  assert(secondary.length > 0);
  for (const {card, title, index} of secondary) {
    assert.equal(actual[index].rows[0]?.id, card.id, title);
    parity(index);
  }
  t.diagnostic(`${secondary.length} secondary scenario title queries checked`);
});

test("Python search core matches generated Unicode, tie, prose and workflow fixtures", () => {
  const row = (id, title, extra = {}) => ({
    id, title, kind:"graph", domain:"", topics:[], description:"",
    url:"https://example.invalid/graphs/" + id,
    sha256:createHash("sha256").update(id).digest("hex"), ...extra,
  });
  const fixtureCards = [
    {id:"secondary-workflow", brief:{inputs:"public invoice", deliverable:"reviewed summary"},
      stages:[{role:"reviewer"},{role:"reviewer"},{role:"editor"}],
      search_topics:["reference only"], scenarios:[{title:"First label"},{title:"Secondary café"}]},
  ];
  const records = [
    row("zeta", "Shared label"), row("alpha", "Shared label"),
    row("alpha", "Shared label", {kind:"role"}),
    row("feedback", "Feedback records"), row("reserve", "Backup supplier"),
    row("german", "Straße"), row("accent", "Café"), row("ligature", "Office"),
    row("hindi", "नमस्ते"), row("astral", "𐐀𐐁𐐂𐐃"), row("turkish", "İstanbul"),
    row("prose", "Unrelated heading", {description:"backup supplier"}),
    row("secondary-workflow", "Primary title", {kind:"workflow", description:"ignoredrecordprose"}),
    row("uninformed-workflow", "Another workflow", {kind:"workflow", description:"ignoredmissingvocabulary"}),
  ];
  const workflows = fixtureCards.map(card => ({...card,
    sha256:records.find(record => record.id === card.id).sha256, keywords:keywords(card),
  }));
  const cases = [
    "", "  ", "ALPHA", "shared label", "back", "ba", "edback", "backup supplier",
    "backup missingword", "straße", "STRASSE", "cafe\u0301", "oﬃce", "नमस्ते",
    "𐐀𐐁", "İSTANBUL", "istanbul", "Secondary café", "reviewed summary", "reviewer",
    "ignoredrecordprose", "ignoredmissingvocabulary", "AI backup supplier", "backup AI supplier",
    "I need help checking a backup supplier", "I need a 𐐀𐐁𐐂𐐃 for planning",
    "nothing entirely unfamiliar qqqnomatch zzznomatch", "...",
  ].flatMap(query => ["", "graph", "workflow", "role"].map(kind => ({query, kind})));
  const actualCore = runPython(`
import json, sys
sys.path.insert(0, sys.argv[1])
from catalog_search import create_search, keywords
fixture = json.load(sys.stdin)
find = create_search(fixture["records"], fixture["workflows"])
results = [find(case["query"], lambda row, kind=case["kind"]: not kind or row["kind"] == kind)
           for case in fixture["cases"]]
print(json.dumps({"results":results, "keywords":[keywords(card) for card in fixture["cards"]]}, ensure_ascii=False))
`, {records, workflows, cases, cards:[...cards, ...fixtureCards]});
  const search = createSearch(records, workflows);
  assert.equal(actualCore.results.length, cases.length);
  for (const [index, {query, kind}] of cases.entries())
    assert.deepEqual(actualCore.results[index], search(query, row => !kind || row.kind === kind), JSON.stringify(cases[index]));
  assert.deepEqual(actualCore.keywords, [...cards, ...fixtureCards].map(keywords));
});
