import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";

const root = new URL("../", import.meta.url);
const expected = [
  ["yople", "https://yople.org/"],
  ["bernstein", "https://bernstein.run/"],
  ["roplu", "https://www.roplu.com/infrastructure/"],
];

export function validateLinks(links) {
  assert(Array.isArray(links), "Ecosystem data must be an array");
  assert.deepEqual(links.map(({id, href}) => [id, href]), expected, "Unexpected ecosystem order or destinations");
  for (const item of links) {
    assert.deepEqual(Object.keys(item).sort(), ["href", "id", "label"], "Unexpected ecosystem fields");
    assert(typeof item.label === "string" && item.label.trim(), "Missing ecosystem label");
  }
  return links;
}

export function checkDesign(base = root) {
  const lock = JSON.parse(readFileSync(new URL("docs/design.lock.json", base), "utf8"));
  assert.equal(lock.repository, "https://github.com/sipyourdrink-ltd/design");
  assert.match(lock.revision, /^[a-f0-9]{40}$/);
  assert.equal(lock.license, "Apache-2.0");
  assert.equal(lock.asset.source, "v1/blocks/ecosystem.json");
  assert.equal(lock.asset.local, "src/data/ecosystem.json");
  const bytes = readFileSync(new URL(lock.asset.local, base));
  assert.equal(createHash("sha256").update(bytes).digest("hex"), lock.asset.sha256, "Ecosystem source hash mismatch");
  return validateLinks(JSON.parse(bytes));
}

if (import.meta.main) {
  checkDesign();
  console.log("Verified pinned ecosystem links");
}
