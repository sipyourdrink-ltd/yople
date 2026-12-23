import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import test from "node:test";
import worker from "../edge/worker.mjs";

const origin = "https://sipyourdrink-ltd.github.io/yople/";
const masterPath = "summaries/parts.json";
const read = path => readFileSync("dist/" + path);
const master = JSON.parse(read(masterPath));
const path = meta => "summaries/parts/" + meta.sha256 + ".json";
const request = async (name, args) => {
  const message = {jsonrpc:"2.0", id:1, method:"tools/call", params:{name, arguments:args}};
  const response = await worker.fetch(new Request("https://yople.org/mcp", {
    method:"POST", body:JSON.stringify(message),
    headers:{"Content-Type":"application/json",Accept:"application/json, text/event-stream",
             "MCP-Protocol-Version":"2025-11-25"}
  }));
  return (await response.json()).result;
};

test("one workflow page and one card suffice even at partition boundaries",async t=>{
  const seen = [];
  t.mock.method(globalThis, "fetch", async url => {
    assert(url.startsWith(origin));
    const file = url.slice(origin.length);
    seen.push(file);
    return new Response(read(file));
  });
  assert(master.workflows.parts.length > 1);
  for (const part of master.workflows.parts) {
    for (const id of [part.lo,part.hi]) {
      seen.length = 0;
      const result = await request("get_workflow",{id});
      assert.equal(result.structuredContent.id,id);
      assert.deepEqual(seen, [masterPath,path(part),"workflows/"+id+".json"]);
    }
  }
});

test("missing, reordered, corrupt, oversize and mixed pages never produce partial results", async t=>{
  const allowed = new Set([masterPath,...master.workflows.parts.map(path), ...master.records.parts.map(path)]);
  let altered = new Map();
  const seen = [];
  t.mock.method(globalThis,"fetch",async url=>{
    assert(url.startsWith(origin));
    const file = url.slice(origin.length);
    seen.push(file);
    if (!allowed.has(file)) return new Response(null,{status:400});
    if (altered.get(file) === null) return new Response(null,{status:404});
    return new Response(altered.get(file) ?? read(file));
  });
  const head = master.workflows.parts[0], filename = path(head);
  const changed = JSON.parse(read(filename));
  changed.snapshot = "0".repeat(64);
  const bytes = JSON.stringify(changed);
  const switched = structuredClone(master);
  const fresh = switched.workflows.parts[0];
  fresh.sha256 = createHash("sha256").update(bytes).digest("hex");
  fresh.bytes = Buffer.byteLength(bytes);
  allowed.add(path(fresh));
  for (const defect of [
    [[filename,null]], [[filename,Buffer.alloc(head.bytes)]], [[filename,Buffer.alloc(head.bytes+1)]],
    [[masterPath,JSON.stringify(switched)],[path(fresh),bytes]],
    ...[m=>m.workflows.count-=m.workflows.parts.pop().count,
        m=>m.records.count-=m.records.parts.pop().count,
        m=>delete m.directory_sha256,
        m=>m.workflows.parts.pop(),m=>m.workflows.parts.reverse(),
        m=>m.workflows.parts[0].sha256="../private",m=>m.workflows.parts[0].bytes=262145,
        m=>m.workflows.parts.push(...Array(33).fill(head))].map(change=>{
          const data=structuredClone(master);change(data);return [[masterPath,JSON.stringify(data)]];
        })
  ]) {
    altered=new Map(defect);
    seen.length=0;
    const result=await request("search_library",{query:"fictional-private-query"});
    assert.equal(result.isError,true);
    assert.equal(result.structuredContent,undefined);
    assert(seen.every(file => allowed.has(file)));
  }
});
