// Exercise the actual Worker, including negotiation, HTML + assets, CORS
// and the rate-binding path. Read one request per line. No sockets.
import { strict as assert } from "node:assert";
import { readFile } from "node:fs/promises";
import { createInterface } from "node:readline";
import api from "../build/api.mjs";

const mirror = "https://sipyourdrink-ltd.github.io/yople/";
const root = new URL("../dist/", import.meta.url);
globalThis.fetch = async (url, options) => {
  assert.ok(url.startsWith(mirror));
  assert.equal(options.method, "GET");
  assert.equal(options.redirect, "manual");
  assert.equal(options.headers, undefined);
  const file = new URL(url.slice(mirror.length), root);
  assert.ok(file.href.startsWith(root.href) && !file.search);
  return new Response(await readFile(file));
};

for await (const line of createInterface({ input: process.stdin })) {
  const { url, accept, limited } = JSON.parse(line);
  assert.equal(new URL(url).origin, "https://api.yople.org");
  const request = new Request(url, { headers: { Accept: accept, "CF-Connecting-IP": "192.0.2.1" } });
  const RATE = { limit: async () => ({ success: !limited }) };
  const response = await api.fetch(request, { RATE });
  const bytes = Buffer.from(await response.arrayBuffer());
  console.log(JSON.stringify({ status: response.status, headers: Object.fromEntries(response.headers),
    body: bytes.toString("base64") }));
}
