import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {hash} from "node:crypto";
import {readFileSync} from "node:fs";
import test from "node:test";
import {parse} from "yaml";
import {readRecord} from "../examples/portable/read.mjs";
import {renderPortable} from "../shared/portable.mjs";

const download = path => readFileSync("dist/exports/v1/" + path);
const sample = "workflows/kit-handoff-review";
const json = download(sample + ".json");

test("Node JSON and yaml open the same catalog records with original source identity", () => {
  const library = JSON.parse(readFileSync("dist/library.json"));
  const locales = new Set();
  const kinds = new Set();
  for (const stem of [sample, "workflows/kit-return-readiness", "workflows/access-request-coverage",
                      "roles/accounting-analyst", "sops/SOP-ENG-01", "companies/orchard-union",
                      "graphs/orchard-union", "enterprises/harvest-network"]) {
    const record = readRecord(download(stem + ".json"), "dist");
    const yaml = parse(download(stem + ".yaml").toString("utf8"), {version: "1.2", maxAliasCount: 0});
    assert.deepEqual(yaml, record);
    const row = library.records.find(r => r.path === stem + ".json");
    const source = readFileSync("dist/" + row.path);
    assert.deepEqual([record.kind, record.id], [row.kind, row.id]);
    assert.equal(record.snapshot, library.snapshot);
    assert.equal(record.provenance.record_path, row.path);
    assert.equal(record.provenance.hash_basis, "raw-file");
    assert.equal(record.sha256, hash("sha256", source));
    assert.deepEqual(record.data, JSON.parse(source));
    assert.equal(record.locale, record.data.locale ?? "en");
    locales.add(record.locale);
    kinds.add(record.kind);
  }
  assert.deepEqual(locales, new Set(["en"]));
  assert.deepEqual(kinds, new Set(["workflow", "role", "sop", "company", "graph", "enterprise"]));
});

test("Reject truncated, ambiguous, malformed and wrong-format downloads", () => {
  const duplicate = Buffer.from('{"id":"kit-handoff-review",' + json.toString().slice(1));
  const bad = [json.subarray(0, -3), duplicate, Buffer.from([255]), Buffer.alloc(1_048_577),
               download(sample + ".yaml"), download(sample + ".md")];
  for (const bytes of bad) assert.throws(() => readRecord(bytes, "dist"));

  for (const change of [{snapshot: "0".repeat(64)}, {locale: "ru"}, {provenance: {}},
                        {id: "kit-return-readiness"}, {data: []}, {sha256: "0".repeat(64)}]) {
    const bytes = Buffer.from(renderPortable({...JSON.parse(json), ...change}, "json"));
    assert.throws(() => readRecord(bytes, "dist"));
  }
});

test("Source code and URLs stay data even when the record has been changed", t => {
  const fetch = t.mock.method(globalThis, "fetch", () => assert.fail("Unexpected network request"));
  const changed = JSON.parse(json);
  changed.data.url = "https://example.invalid/reference";
  changed.data.script = 'fetch("https://example.invalid/reference")';
  const bytes = Buffer.from(renderPortable(changed, "json"));
  assert.throws(() => readRecord(bytes, "dist"), /Unexpected download/);
  assert.deepEqual(parse(renderPortable(changed, "yaml")), changed);
  assert.equal(fetch.mock.callCount(), 0);
});

test("The Node CLI prints the identity only after verification", () => {
  const run = input => spawnSync(process.execPath, ["examples/portable/read.mjs", "dist"], {input});
  const result = run(json);
  assert.equal(result.status, 0);
  const {kind, id, locale, snapshot, sha256} = JSON.parse(json);
  assert.deepEqual(JSON.parse(result.stdout), {kind, id, locale, snapshot, sha256});
  const bad = run(download(sample + ".yaml"));
  assert.equal(bad.status, 2);
  assert.equal(bad.stdout.length, 0);
});
