import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import test from "node:test";
import api from "../build/api.mjs";
import docs from "../edge/docs.mjs";
import site from "../edge/site.mjs";

const web = "https://yople.org", manual = "https://docs.yople.org", service = "https://api.yople.org";
const receiver = "https://receiver.invalid/api/send";
const mirror = "https://sipyourdrink-ltd.github.io/yople/";
const website = "00000000-0000-4000-8000-000000000000";
const opens = "yople-record-open", apiEvent = "yople-api-success";
const agent = "Local interactive fixture";
const headers = {"User-Agent":agent,"CF-Connecting-IP":"192.0.2.90","Yople-Usage":"opt-in"};
const webHeaders = {"Sec-Fetch-Site":"same-origin","Sec-Fetch-Mode":"same-origin","Content-Type":"application/json"};
const env = {
  RATE:{limit:async () => ({success:true})},
  YOPLE_USAGE_RECEIVER:receiver, YOPLE_USAGE_WEBSITE:website,
  YOPLE_USAGE_SURFACES:["website","docs","downloads","playground","api","mcp"]
};
const binding = (request,event) => ({request,event,expires:Date.now()+30_000});
const post = (origin,event,extra={},body=JSON.stringify({version:1,event})) => new Request(origin + "/__usage", {
  method:"POST",headers:{...webHeaders,Origin:origin,"User-Agent":agent,...extra},body
});
const get = (path,extra={},method="GET") => new Request(service + path,{headers:{...headers,...extra},method});
const rpc = (method,params={},extra={}) => new Request(web + "/mcp",{
  method:"POST",headers:{...headers,"Content-Type":"application/json",...extra},
  body:JSON.stringify({jsonrpc:"2.0",id:"private-request-id",method,params})
});
const call = (name,args,extra) => rpc("tools/call",{name,arguments:args},extra);

// All outgoing fetches terminate here. The only data read are built public fixtures.
function capture(t, respond = () => new Response("unused",{headers:{"Set-Cookie":"ignored"}})) {
  const calls = [];
  t.mock.method(globalThis,"fetch",async (url,options) => {
    if (url.startsWith(mirror)) return new Response(readFileSync("dist/" + url.slice(mirror.length)));
    calls.push({url,options});
    return respond();
  });
  return calls;
}
async function exercise(worker, request, event, overrides={}) {
  const tasks = [];
  const response = await worker.fetch(request,{
    ...env, ...(event ? {YOPLE_USAGE_VERIFICATION:binding(request,event)} : {}), ...overrides
  },{waitUntil:task=>tasks.push(task)});
  await Promise.all(tasks);
  return response;
}
function envelope(call,event) {
  assert.equal(call.url,receiver);
  const {method,redirect,headers,body,signal,...rest} = call.options;
  assert.deepEqual(rest,{});
  assert.equal(method,"POST");
  assert.equal(redirect,"error");
  assert(signal instanceof AbortSignal);
  const userAgent = "Yople-Usage-Producer/1.0 (+https://yople.org/privacy)";
  const ip = "192.0.2.1";
  assert.deepEqual(headers,{"Content-Type":"application/json","User-Agent":userAgent,
    "CF-Connecting-IP":ip,"X-Real-IP":ip,"X-Forwarded-For":ip});
  assert.deepEqual(JSON.parse(body),{type:"event",payload:{
    website,hostname:"yople.org",url:"/usage",name:event,tag:"yople-verify-v1",ip,userAgent
  }});
}

test("shipping defaults forbid ordinary dispatch even with receiver and surface settings",async t => {
  const calls = capture(t);
  for (const [worker,req] of [
    [site,post(web,opens)], [docs,post(manual,"yople-docs-open")], [api,post(service,"yople-playground-run")],
    [api,get("/v1/search?q=private")], [site,call("search_library",{query:"private"})]
  ]) {
    assert((await exercise(worker,req)).ok);
  }
  const supplied = post(web,opens,{"X-Usage-Verification":"true"});
  await exercise(site,supplied,undefined,{YOPLE_USAGE_VERIFICATION:true});
  assert.deepEqual(calls,[]);
});

test("verification requires the exact request and action, with one short-lived use",async t => {
  const calls = capture(t);
  const req = get("/v1/search?q=private");
  const one = binding(req,apiEvent);
  for (const invalid of [
    {...one,request:req.clone()}, {...one,event:opens}, {...one,expires:Date.now()-1},
    {...one,expires:Date.now()+120_000}, {...one,expires:"never"}, {}, null, "on"
  ]) await exercise(api,req,apiEvent,{YOPLE_USAGE_VERIFICATION:invalid});
  assert.equal(calls.length,0);
  for (let i=0; i<2; i++) await exercise(api,req,apiEvent,{YOPLE_USAGE_VERIFICATION:one});
  await exercise(api,req,apiEvent);
  assert.equal(calls.length,1);
  envelope(calls[0],apiEvent);
});

test("valid browser actions are classified by worker and never copy caller metadata",async t => {
  const calls = capture(t);
  for (const [worker,origin,event] of [
    [site,web,opens], [site,web,"yople-download-click"], [site,web,"yople-playground-run"],
    [api,service,"yople-playground-run"], [docs,manual,"yople-docs-open"]
  ]) {
    const req = post(origin,event,{"CF-Connecting-IP":"192.0.2.90","X-Forwarded-For":"192.0.2.91",
      "X-Real-IP":"192.0.2.92","X-Umami-Cache":"private","X-Request-ID":"private"},
      JSON.stringify({event,version:1},null,2));
    const response = await exercise(worker,req,event);
    assert.equal(response.status,204);
    assert.equal(response.body,null);
    assert.deepEqual([...response.headers],[["cache-control","no-store"]]);
    assert.equal(calls.length,1);
    envelope(calls.pop(),event);
  }
});

test("unexpected fields, oversized streams, wrong origin, method or surface never dispatch",async t => {
  const calls = capture(t);
  const path = web + "/__usage";
  const valid = JSON.stringify({version:1,event:opens});
  const cases = [
    ...["GET","HEAD","OPTIONS","PATCH","PUT"].map(method=>[new Request(path,{method}),405]),
    ...[{"Origin":"null"},{"Origin":service},{"Origin":web+".invalid"},{"Sec-Fetch-Site":"same-site"},
      {"Sec-Fetch-Mode":"cors"},{Referer:web+"/private"},{Authorization:"private"},{Cookie:"private"}]
      .map(h=>[post(web,opens,h),403]),
    [new Request(path,{method:"POST",body:valid}),403],
    [new Request(path+"?event=private",post(web,opens)),403],
    [post(web,opens,{"Content-Type":"text/plain"}),415],
    [post(web,opens,{"Content-Encoding":"gzip"}),415],
    [post(web,opens,{"Content-Length":"200"}),413],
    [post(web,opens,{"Content-Length":"5"},valid + " ".repeat(129)),413],
    [post(web,opens,{},new Uint8Array([255,254])),400],
    ...["", "null","[]","{}","{",JSON.stringify([{version:1,event:opens}]),
      '{"version":1,"version":1,"event":"yople-record-open"}',
      '{"version":1,"event":"yople-docs-open","event":"yople-record-open"}',
      JSON.stringify({version:1,event:opens,extra:"secret"}), JSON.stringify({version:1,event:opens,surface:"website"}),
      JSON.stringify({version:"1",event:opens}), JSON.stringify({version:2,event:opens})]
      .map(body=>[post(web,opens,{},body),400]),
    ...["unknown","__proto__","yople-docs-open","yople-api-success","yople-mcp-get-record",
      "yople-archive-response",12,{},[opens]].map(evt=>[post(web,evt),400])
  ];
  for (const [req,status] of cases) {
    const r = await exercise(site,req,opens);
    assert.equal(r.status,status);
    assert.equal(r.headers.get("Cache-Control"),"no-store");
    assert(!r.headers.has("Access-Control-Allow-Origin"));
  }
  assert.equal((await exercise(docs,post(web,opens),opens)).status,403);
  assert.equal((await exercise(api,post(service,opens),opens)).status,400);
  assert.equal((await exercise(docs,post(manual,opens),opens)).status,400);
  assert.deepEqual(calls,[]);
});

test("browser and native privacy and synthetic negatives precede receiver I/O",async t => {
  const calls = capture(t);
  for (const h of [
    {"DNT":"1"},{"Sec-GPC":"1"},{"DNT":"0,1"},{"X-Yople-Synthetic":"1"},{"X-Synthetic":"test"},
    {"X-Yople-Probe":"one"},{"Purpose":"prefetch"},{"Sec-Purpose":"prefetch;prerender"},
    ...["","HeadlessChrome","SyntheticProbe","ExampleCrawler","Googlebot"].map(ua=>({"User-Agent":ua}))
  ]) {
    await exercise(site,post(web,opens,h),opens);
    await exercise(api,get("/v1/graphs",h),apiEvent);
    await exercise(site,call("search_library",{},h),"yople-mcp-search-library");
  }
  for (const h of [{"Yople-Usage":""},{"Yople-Usage":"opt-out"},{Origin:web},{"Sec-Fetch-Site":"same-origin"},{Cookie:"private"}]) {
    await exercise(api,get("/v1/graphs",h),apiEvent);
    await exercise(site,call("search_library",{},h),"yople-mcp-search-library");
  }
  const bot = post(web,opens);
  Object.defineProperty(bot,"cf",{value:{botManagement:{verifiedBot:true}}});
  await exercise(site,bot,opens);
  assert.deepEqual(calls,[]);
});

test("bad bindings fail closed and receiver errors do not interrupt the app or leak responses",async t => {
  const calls = capture(t,()=>{throw Error("unavailable");});
  for (const setting of [
    {YOPLE_USAGE_WEBSITE:undefined}, {YOPLE_USAGE_WEBSITE:"invalid"},
    ...[undefined,"http://example.invalid/api/send",receiver+"?private",receiver+"#secret",
      "https://secret@example.invalid/api/send","https://example.invalid/other"]
      .map(value=>({YOPLE_USAGE_RECEIVER:value}))
  ]) assert.equal((await exercise(site,post(web,opens),opens,setting)).status,204);
  assert.deepEqual(calls,[]);
  assert.equal((await exercise(site,post(web,opens),opens)).status,204);
  const response = await exercise(api,get("/v1/search"),apiEvent);
  assert.equal(response.status,200);
  assert(Array.isArray((await response.json()).items));
  assert.equal(calls.length,2);
});

test("public API success excludes discovery, health, errors, HEAD, OPTIONS, 304 and limits",async t => {
  const calls = capture(t);
  for (const [path,method,extra] of [
    ["/"],["/openapi.json"],["/v1"],["/v1/health"],["/v1/unknown"],["/v1/search?limit=0"],
    ["/v1/graphs","HEAD"],["/v1/graphs","OPTIONS"],["/v1/graphs","POST"],
    ["/v1/graphs","GET",{"If-None-Match":"*"}],["/v1/export/graph/private?format=json"]
  ]) await exercise(api,get(path,extra,method),apiEvent);
  await exercise(api,get("/v1/search"),apiEvent,{RATE:{limit:async()=>({success:false})}});
  assert.deepEqual(calls,[]);
  for (const path of ["/v1/search?q=private","/v1/graphs","/v1/graphs/harvest-network",
    "/v1/graphs/harvest-network/plan","/v1/export/graph/harvest-network?format=json"]) {
    const r = await exercise(api,get(path),apiEvent);
    assert.equal(r.status,200);
    assert.equal(calls.length,1);
    envelope(calls.pop(),apiEvent);
  }
});

test("hosted MCP observes only complete semantic tool results, including empty searches",async t => {
  const calls = capture(t);
  const event = "yople-mcp-get-record";
  const modern = "2026-07-28";
  const meta = {"io.modelcontextprotocol/protocolVersion":modern,"io.modelcontextprotocol/clientCapabilities":{}};
  for (const request of [
    rpc("initialize"),rpc("ping"),rpc("tools/list"),rpc("unknown"),
    rpc("server/discover",{_meta:meta},{"MCP-Protocol-Version":modern,"Mcp-Method":"server/discover"}),
    call("get_record",{kind:"graph"}),call("unknown",{}),
    new Request(web+"/mcp",{method:"POST",headers:{...headers,"Content-Type":"application/json"},body:"{"})
  ]) await exercise(site,request,event);
  for (const [name,args,expected] of [
    ["get_record",{kind:"graph",id:"missing"},event],
    ["get_workflow",{id:"missing"},"yople-mcp-get-workflow"],
    ["export_record",{kind:"graph",id:"missing",format:"md"},"yople-mcp-export-record"]
  ]) {
    const result = await exercise(site,call(name,args),expected);
    assert.equal(result.status,200);
    assert.equal((await result.json()).result.isError,true);
  }
  const error = await exercise(site,call("get_record",{}),event);
  assert.equal(error.status,200);
  assert((await error.json()).error);
  assert.deepEqual(calls,[]);
  const id = "access-request-coverage";
  for (const [name,args,expected] of [
    ["search_workflows",{query:"private"},"yople-mcp-search-workflows"],
    ["get_workflow",{id},"yople-mcp-get-workflow"],
    ["search_library",{query:"nonexistentprivateword"},"yople-mcp-search-library"],
    ["get_record",{kind:"workflow",id},event],
    ["export_record",{kind:"workflow",id,format:"yaml"},"yople-mcp-export-record"]
  ]) {
    const result = await exercise(site,call(name,args),expected);
    assert((await result.json()).result.structuredContent);
    assert.equal(calls.length,1);
    envelope(calls.pop(),expected);
  }
});

test("standalone Worker artifacts preserve the source gates and successful tool hook",async t => {
  const calls = capture(t);
  for (const flag of ["--docs","--origin",""]) {
    const code = execFileSync(process.execPath,["edge/bundle.mjs",...(flag?[flag]:[])],
      {maxBuffer:2**21,stdio:["ignore","pipe","pipe"]});
    assert.doesNotMatch(code.toString(),/^import /m);
    const worker = (await import("data:text/javascript;base64,"+code.toString("base64"))).default;
    const isDocs = flag === "--docs";
    const origin = isDocs ? manual : web;
    const event = isDocs ? "yople-docs-open" : opens;
    await exercise(worker,post(origin,event));
    assert.equal(calls.length,0);
    await exercise(worker,post(origin,event),event);
    assert.equal(calls.length,1);
    envelope(calls.pop(),event);
    if (isDocs) {
      assert.equal((await exercise(worker,new Request(manual+"/start/"))).status,200);
    } else {
      const tool = "yople-mcp-search-library";
      await exercise(worker,call("search_library",{}),tool);
      assert.equal(calls.length,1);
      envelope(calls.pop(),tool);
    }
  }
});

test("hosted pages serve the matching notice and docs module; offline ZIP has no client code", () => {
  for (const asset of ["usage-policy.js","usage-client.js"])
    assert.deepEqual(readFileSync("dist/manual/assets/"+asset),readFileSync("shared/"+asset));
  for (const [file,role] of [["graphs/harvest-network","record"],["index","site"],
    ["playground","playground"],["manual/start/index","docs"]])
    assert(readFileSync("dist/"+file+".html","utf8").includes('data-usage-choice="'+role+'"'));
  const notice = readFileSync("dist/legal/privacy/index.html","utf8");
  for (const text of ["off by default","Do Not Track","Global Privacy Control","yople.usage.v1","/__usage",
    "24 months","90 days","aggregate hosting request counts"]) assert(notice.includes(text),text);
  assert.doesNotMatch(notice,/uses no analytics/);
  for (const name of ["index.html","catalog_mcp.py","verify.py"])
    assert.doesNotMatch(execFileSync("python3",["-c",
      "import sys, zipfile; sys.stdout.buffer.write(zipfile.ZipFile('dist/yople.zip').read('Yople/' + sys.argv[1]))",
      name],{encoding:"utf8",maxBuffer:8*2**20}),/usage-client\.js|\/__usage|yople\.usage\.v1/);
});
