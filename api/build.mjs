// Package the public allowlist only. No executable source from the catalog.
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { rolldown } from "rolldown";
import { collections, maxOffset } from "./schema.mjs";

const read = path => readFileSync(path, "utf8");
const { records, snapshot } = JSON.parse(read("dist/library.json"));
if (records.length > maxOffset + 1) throw Error("Catalog exceeds the public pagination range");
const portable = JSON.parse(read("dist/exports/v1/context.json"));
if (portable.schema_version !== 1 || portable.snapshot !== snapshot) throw Error("Portable context differs from catalog");
const seen = new Set();
const rows = records.map(({ path, ...meta }) => {
  const { kind, id, sha256 } = meta;
  const resource = Object.keys(collections).find(plural => collections[plural] === kind);
  if (!resource || !/^[a-z0-9-]+$/i.test(id) || path !== resource + "/" + id + ".json" || seen.has(path))
    throw Error("Unexpected public record " + path);
  seen.add(path);
  const bytes = read("dist/" + path);
  if (createHash("sha256").update(bytes).digest("hex") !== sha256) throw Error("Digest mismatch " + path);
  const data = JSON.parse(bytes);
  if ((data.id ?? data.role) !== id) throw Error("ID mismatch " + path);
  return { ...meta, data };
});
mkdirSync("build", {recursive:true});
writeFileSync("build/catalog.json", JSON.stringify({snapshot, rows, portable}));
const bundle = await rolldown({ input: "api/worker.mjs" });
try {
  const license = read("node_modules/itty-router/LICENSE");
  const output = await bundle.write({ file: "build/api.mjs", format: "esm",
    banner: "/*! itty-router\n" + license + "*/", minify: true });
  if (output.output.length !== 1 || output.output[0].imports.length) throw Error("Worker must be self-contained");
} finally {
  await bundle.close();
}
console.log("Bundled " + rows.length + " verified records at " + snapshot);
