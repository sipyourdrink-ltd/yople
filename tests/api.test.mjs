import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import test from "node:test";
import worker from "../build/api.mjs";

const {snapshot, records} = JSON.parse(readFileSync("dist/library.json"));
const ip = "192.0.2.42";
const rate = { RATE:{ limit: async ({key}) => ({success:key===ip}) } };
const get = (path, headers={}, method="GET", env=rate) => worker.fetch(
  new Request("https://api.yople.org"+path, {method,headers:{"CF-Connecting-IP":ip,...headers}}),env);
const json = async path => {
  const response = await get(path);
  assert.equal(response.status,200,path);
  return response.json();
};
globalThis.fetch = () => { throw Error("Public API made an unexpected network request"); };

test("JSON service index, API description and schema-backed examples",async()=>{
  assert.deepEqual(await json("/"),await json("/v1"));
  assert.equal((await json("/v1/health")).records,records.length);
  const spec = await json("/openapi.json");
  assert.equal(spec.openapi,"3.1.0");
  const ids = new Set();
  for(const [path,ops] of Object.entries(spec.paths)) {
    assert.deepEqual(Object.keys(ops),["get"]);
    assert(!ids.has(ops.get.operationId));
    ids.add(ops.get.operationId);
    const sample = records.find(r=>path.startsWith("/v1/"+r.path.split("/")[0]+"/"));
    const response = await json(path.replace("{kind}","workflow").replace("{id}",sample?.id ?? "seed-to-news-draft"));
    const schema = ops.get.responses[200].content["application/json"].schema.$ref.split("/").pop();
    for (const key of spec.components.schemas[schema].required) assert(Object.hasOwn(response,key),path+" "+key);
  }
});

test("all six collections, details, bundles, and Markdown mirror only the public records",async()=>{
  const keys = new Map(records.map(r=>[r.kind+"/"+r.id,r]));
  for(const item of records) {
    const path = "/v1/"+item.path.slice(0,-5);
    const detail = await json(path);
    const {kind,id,url,sha256} = item;
    assert.deepEqual(detail,{kind,id,url,sha256,snapshot,data:JSON.parse(readFileSync("dist/"+item.path))});
    const md = await get(path,{Accept:"text/markdown"});
    assert.match(md.headers.get("Content-Type"),/^text\/markdown/);
    const text = await md.text();
    assert(text.includes(item.url));
    if (detail.data.case) assert(text.includes("## Fictional case\n\n"+detail.data.case), path);
    const {related,...base} = await json(path+"/bundle");
    assert.deepEqual(base,detail);
    const refs = new Set();
    for (const ref of related) {
      const key = ref.kind+"/"+ref.id;
      assert(!refs.has(key));
      refs.add(key);
      assert.equal(keys.get(key).sha256,ref.sha256);
    }
  }
  assert.equal((await get("/v1/answers")).status,404);
  assert.equal((await get("/v1/workflows/missing")).status,404);
});

test("workflow Markdown invalidates cached responses that omitted the case",async()=>{
  const path = "/v1/workflows/disaster-recovery-drill";
  const oldTag = `W/"${snapshot}-${path}-text/markdown-v1"`;
  const headers = {Accept:"text/markdown","If-None-Match":oldTag};
  const md = await get(path,headers);
  assert.equal(md.status,200);
  const tag = md.headers.get("ETag");
  assert(tag && tag !== oldTag);
  assert.equal((await get(path,{...headers,"If-None-Match":tag})).status,304);
});

test("plan and bundle respect review boundaries and unique direct references",async()=>{
  const base = "/v1/graphs/harvest-network";
  const plan = await json(base+"/plan");
  const {related,data} = await json(base+"/bundle");
  assert.deepEqual(plan.local_draft_waves,data.schedule.local_draft_waves);
  assert.deepEqual(plan.requires_review_or_waits,data.schedule.requires_review_or_waits);
  assert(plan.requires_review_or_waits.length>0);
  for(const node of plan.nodes)
    for(const kind of ["workflow","role","sop"])
      assert(related.some(r=>r.kind===kind && r.id===node[kind]));
});

test("bounded search and stable pagination",async()=>{
  const found = await json("/v1/search?q=Harvest&kind=graph&limit=5&offset=0");
  assert(found.items.some(r=>r.id==="harvest-network"));
  assert(found.items.every(r=>r.kind==="graph" && !r.data));
  const all = [];
  let offset = 0;
  do {
    const page = await json("/v1/search?limit=25&offset="+offset);
    assert.equal(page.snapshot,snapshot);
    all.push(...page.items);
    offset = page.next_offset;
  } while(offset!==null && all.length<=records.length);
  assert.deepEqual(all,records.map(({path,...meta})=>meta));
  const crossing = await json("/v1/search?limit=2&offset=999");
  assert.equal(crossing.next_offset,1001);
  const next = await json("/v1/search?limit=1&offset="+crossing.next_offset);
  assert.equal(next.items[0].id,records[1001].id);
  const last = await json("/v1/search?limit=1&offset=9999");
  assert.deepEqual(last.items,[]);
  assert.equal(last.next_offset,null);
  for (const query of ["limit=0","limit=26","offset=10000","limit=1.2","kind=bogus","q="+"x".repeat(121),
    "q=a&q=b","q=&q=harvest","kind=role&kind=sop","unexpected=foo"])
    assert.equal((await get("/v1/search?"+query)).status,400,query);
  assert.equal((await get("/v1/roles?kind=workflow")).status,400);
});

test("rate binding, read-only methods, CORS, conditional reads and fail closed",async()=>{
  const path = "/v1/sops/SOP-OPS-02";
  const ok = await get(path);
  assert.equal(ok.headers.get("Access-Control-Allow-Origin"),"*");
  const etag = ok.headers.get("ETag");
  assert(etag.includes(snapshot));
  assert.equal((await get(path,{"If-None-Match":etag})).status,304);
  assert.equal((await get(path,{"If-None-Match":etag,Accept:"text/markdown"})).status,200);
  assert.equal((await get(path,{},"HEAD")).body,null);
  assert.equal((await get(path,{},"OPTIONS")).status,204);
  assert.equal((await get(path,{},"POST")).status,405);
  assert.equal((await get(path,{},"GET",{})).status,503);
  const limited = await get(path,{"CF-Connecting-IP":"192.0.2.43"});
  assert.equal(limited.status,429);
  assert.equal(limited.headers.get("Retry-After"),"60");
  assert.equal(limited.headers.get("Cache-Control"),"no-store");
});
