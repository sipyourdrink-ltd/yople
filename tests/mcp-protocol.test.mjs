import assert from "node:assert/strict";
import test from "node:test";
import worker from "../edge/worker.mjs";

const version = "2026-07-28";
const ns = "io.modelcontextprotocol/";
const metadata = { [ns + "protocolVersion"]: version, [ns + "clientCapabilities"]: {} };

async function send(method, params = {}, headers = {}) {
  const response = await worker.fetch(new Request("https://yople.org/mcp", {
    method: "POST",
    headers: {
      "Content-Type": "application/json", Accept: "application/json, text/event-stream",
      "MCP-Protocol-Version": version, "Mcp-Method": method, ...headers
    },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params: { _meta: metadata, ...params } })
  }));
  return { status: response.status, body: await response.json() };
}

test("modern discovery and inline listing require no shared session", async () => {
  const listing = await send("tools/list");
  assert.equal(listing.status, 200);
  assert.equal(listing.body.result.resultType, "complete");
  assert.equal(listing.body.result.cacheScope, "public");
  const discovery = await send("server/discover");
  assert.equal(discovery.body.result.supportedVersions[0], version);
  assert.equal(discovery.body.result._meta[ns + "serverInfo"].name, "yople");
});

test("modern clients declare capabilities and valid optional identity on each request", async () => {
  for (const value of [
    { [ns + "protocolVersion"]: version },
    { ...metadata, [ns + "clientCapabilities"]: null },
    { ...metadata, [ns + "clientInfo"]: { name: "client" } },
    []
  ]) {
    const reply = await send("tools/list", { _meta: value });
    assert.equal(reply.status, 400);
    assert.equal(reply.body.error.code, -32602);
  }
});

test("legacy revisions use initialization rather than modern metadata", async () => {
  const reply = await send("tools/list", {
    _meta: { ...metadata, [ns + "protocolVersion"]: "2025-11-25" }
  }, { "MCP-Protocol-Version": "2025-11-25" });
  assert.equal(reply.status, 400);
  assert.equal(reply.body.error.code, -32022);
  assert.deepEqual(reply.body.error.data.supported, [version]);
});

test("encoded names are decoded before comparison, including unsupported methods", async () => {
  const uri = "resource://пример";
  const reply = await send("resources/read", { uri }, {
    "Mcp-Name": "=?base64?" + Buffer.from(uri).toString("base64") + "?="
  });
  assert.equal(reply.status, 404);
  assert.equal(reply.body.error.code, -32601);
  const missing = await send("resources/read", { uri });
  assert.equal(missing.status, 400);
  assert.equal(missing.body.error.code, -32020);
  const call = await send("tools/call", { name: "get_workflow", arguments: {} }, {
    "Mcp-Name": "=?base64?" + Buffer.from("get_workflow").toString("base64") + "?="
  });
  assert.equal(call.status, 200);
  assert.equal(call.body.result.resultType, "complete");
  assert.equal(call.body.result.isError, true); // The name matched; the required argument is absent.
});

test("known tool validation is a result, while malformed calls remain protocol errors", async () => {
  for (const arguments_ of [{}, { id: 1 }]) {
    const reply = await send("tools/call", { name: "get_workflow", arguments: arguments_ }, {
      "Mcp-Name": "get_workflow"
    });
    assert.equal(reply.status, 200);
    assert.equal(reply.body.result.isError, true);
    assert.equal(reply.body.result.resultType, "complete");
  }
  for (const params of [{ name: "other", arguments: {} }, { name: "get_workflow", arguments: [] }]) {
    const reply = await send("tools/call", params, { "Mcp-Name": params.name });
    assert.equal(reply.status, 400);
    assert.equal(reply.body.error.code, -32602);
  }
});

test("modern ping is not a core RPC and this single-page catalog rejects unknown cursors", async () => {
  const ping = await send("ping");
  assert.equal(ping.status, 404);
  assert.equal(ping.body.error.code, -32601);
  const listing = await send("tools/list", { cursor: "next" });
  assert.equal(listing.status, 400);
  assert.equal(listing.body.error.code, -32602);
});
