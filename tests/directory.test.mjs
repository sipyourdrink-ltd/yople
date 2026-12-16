import assert from "node:assert/strict";
import test from "node:test";
import { compareTitles } from "../src/lib/catalog-order.js";
import { defaults, filterURL, indexDirectory, readFilters } from "../src/lib/directory.js";

function workflow(id, title, stages, departments) {
  return Object.freeze({kind:"workflow", id, title, stages, departments, scenarios:[], locale:"en"});
}

const items = Object.freeze([
  workflow("seed-to-news-draft", "The Zebra report", 10, ["editorial"]),
  workflow("banana", "A Banana report", 2, ["editorial"]),
  workflow("apple", "An Apple report", 2, ["data", "editorial"]),
  workflow("report", "A separate review", 2, ["data"]),
]);
const ids = rows => rows.map(row => row.id);

test("English title order ignores just one whole initial article and retains the original title", () => {
  const rows = [
    {id:"a", title:"  tHE   Report 10"},
    {id:"b", title:"An apple"},
    {id:"c", title:"Theatre"},
    {id:"d", title:"A Report 2"},
    {id:"e", title:"Anvil"},
    {id:"f", title:"The"},
    {id:"g", title:"A-Team"},
    {id:"h", title:"A title", locale:"ru"},
    {id:"i", title:"The Theorem", locale:"en-GB"},
    {id:"j", title:"The Apple"},
  ];
  assert.deepEqual(ids(rows.sort(compareTitles)), ["h","g","e","b","j","d","a","f","c","i"]);
  assert.equal(rows.find(row => row.id === "a").title, "  tHE   Report 10");
});

test("Explicit ordering overrides pins and relevance without changing the index", () => {
  const index = indexDirectory(items);
  const results = (sort, query = "") => ids(index.find(query, {...defaults, sort}).rows);
  const featured = ["seed-to-news-draft","apple","banana","report"];
  assert.deepEqual(results(""), featured);
  assert.deepEqual(results("title-asc"), ["apple","banana","report","seed-to-news-draft"]);
  assert.deepEqual(results("title-desc"), ["seed-to-news-draft","report","banana","apple"]);
  assert.deepEqual(results("steps-asc"), ["apple","banana","report","seed-to-news-draft"]);
  assert.deepEqual(results("steps-desc"), featured);
  assert.deepEqual(results("title-desc", "workflow"), ["seed-to-news-draft","report","banana","apple"]);
  assert.deepEqual(results("", "workflow"), ["apple","banana","report","seed-to-news-draft"]);
  assert.deepEqual(results(""), featured);
  assert.deepEqual(ids(items), ["seed-to-news-draft","banana","apple","report"]);
});

test("Department and step filters limit the pool before exact ID lookup and fallback", () => {
  const index = indexDirectory(items);
  const filters = {department:"editorial", steps:"2", sort:"title-desc"};
  assert.deepEqual(index.steps, ["2","10"]);
  assert.deepEqual(ids(index.find("report", defaults).rows), ["report"]);
  assert.deepEqual(ids(index.find("report", filters).rows), ["banana","apple"]);
  assert.deepEqual(ids(index.find("seed-to-news-draft", filters).rows), []);
  const fallback = index.find("AI report", filters);
  assert.equal(fallback.fallback, "without-ai");
  assert.deepEqual(ids(fallback.rows), ["banana","apple"]);
  assert.equal(index.find("an apple", filters).rows[0].title, "An Apple report");
});

test("Only valid catalog choices round-trip alongside unrelated parameters and fragments", () => {
  const index = indexDirectory(items);
  const base = "https://yople.org/hi/?view=full#query";
  const filters = {department:"editorial", steps:"2", sort:"steps-desc"};
  const url = filterURL(base, {...filters, query:"private"});
  assert.equal(url.href, "https://yople.org/hi/?view=full&department=editorial&steps=2&sort=steps-desc#query");
  assert.deepEqual(readFilters(url.searchParams, index), filters);
  assert.equal(filterURL(filterURL(base, {...defaults, sort:filters.sort}), filters).href, url.href);
  assert.equal(filterURL(url, defaults).href, base);
  assert.deepEqual(readFilters(new URLSearchParams("department=x&steps=2.5&sort=constructor"), index), defaults);
  assert.deepEqual(readFilters(new URLSearchParams("steps=10&sort=__proto__"), index), {...defaults, steps:"10"});
});
