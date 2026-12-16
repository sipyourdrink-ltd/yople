import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import test from "node:test";
import { spec } from "../api/schema.mjs";
import { blankRequest, createPlayground, example, isRequest, LIMITS, makeRequest, operations } from "../src/lib/playground/core.mjs";

const api = "https://api.yople.org";
const search = api + "/v1/search?q=harvest&kind=graph&limit=5&offset=0";
const origin = "https://demo.example.test";
const operation = id => operations.find(op => op.id === id);
const get = pg => pg.getSnapshot();
const sample = overrides => ({items:[],total:0,limit:5,offset:0,next_offset:null,snapshot:"first",...overrides});
const json = data => Response.json(data);
const synthetic = overrides => ({...blankRequest(),origin,...overrides});
const pair = (name,value) => ({name,value});
function storage(initial = null) {
  return {value:initial,getItem() { return this.value; },setItem(key,value) {
    assert.equal(key,"yople.playground.v1");
    this.value = value;
  }};
}
function harness(reply = () => json(sample()), options = {}) {
  const calls = [];
  const pg = createPlayground({...options,fetchImpl(url,init) {
    calls.push({url,...init,headers:new Headers(init.headers)});
    return reply(calls.length);
  }});
  return {pg,calls};
}

test("the catalog matches each API operation, parameter and success representation",() => {
  assert.equal(operations.length,23);
  for (const [path,{get:route}] of Object.entries(spec.paths)) {
    const op = operation(route.operationId);
    assert.equal(op.path,path);
    assert.equal(op.origin,api);
    assert.equal(op.method,"GET");
    assert.deepEqual(op.mediaTypes,Object.keys(route.responses[200].content));
    assert.deepEqual(op.parameters.map(p => [p.in,p.name,p.required,p.schema]),
      route.parameters.map(p => [p.in,p.name,!!p.required,p.schema]));
  }
  const {pg,calls} = harness();
  assert.equal(get(pg).url,search);
  for (const name of ["plan","bundle"]) {
    pg.replace(example(name));
    assert.equal(get(pg).url,api + "/v1/graphs/harvest-network/" + name);
  }
  pg.replace(makeRequest(operation("listSops")));
  assert.equal(get(pg).url,api + "/v1/sops?limit=10&offset=0");
  pg.replace(makeRequest(operation("getSop")));
  assert.ok(get(pg).errors.length);
  pg.patch({pathParams:{id:"SOP-OPS-02"}});
  assert.equal(get(pg).url,api + "/v1/sops/SOP-OPS-02");
  assert.deepEqual(calls,[]);
});

test("editing or selecting never sends; one explicit public GET omits all credentials",async () => {
  const {pg,calls} = harness(undefined,{yopleUrl:(op,r) => {
    assert.equal(op.id,"searchCatalog");
    assert.equal(r.method,"GET");
    return search.slice(api.length);
  }});
  pg.replace(example("plan"));
  pg.undo();
  assert.equal(calls.length,0);
  assert.ok(await pg.run());
  assert.equal(calls.length,1);
  assert.equal(calls[0].url,search);
  assert.equal(calls[0].headers.get("accept"),"application/json");
  assert.equal(calls[0].headers.has("authorization"),false);
  assert.equal(calls[0].credentials,"omit");
  assert.equal(calls[0].redirect,"error");
  assert.equal(calls[0].referrerPolicy,"no-referrer");
  assert.equal(calls[0].cache,"no-store");
  assert.equal(calls[0].mode,"cors");
  assert.equal(get(pg).response.json.total,0);
  assert.ok(get(pg).response.durationMs >= 0);
  const drift = harness(undefined,{yopleUrl:() => "/v1/health"});
  assert.equal(await drift.pg.run(),false);
  assert.equal(drift.calls.length,0);
});

test("strict Worker constraints reject invalid values and preserve explicit zero and URL encoding",async () => {
  const {pg,calls} = harness();
  for (const query of [
    [pair("q","a".repeat(121))], [pair("q","🌾".repeat(61))], [pair("kind","graphs")],
    ...["0","01","26","-0","1.2"].map(v => [pair("limit",v)]),
    ...["-0","+2","00","10000"].map(v => [pair("offset",v)]),
    [pair("q",""),pair("q","duplicate")],[pair("unknown","x")]
  ]) {
    pg.replace({...example(),query});
    assert.ok(get(pg).errors.length,JSON.stringify(query));
    assert.equal(await pg.run(),false);
  }
  assert.equal(calls.length,0);
  pg.replace({...example(),query:[pair("q","a&b / אור"),pair("limit","25"),pair("offset","0")]});
  assert.equal(get(pg).url,api + "/v1/search?q=a%26b+%2F+%D7%90%D7%95%D7%A8&limit=25&offset=0");
  pg.replace({...example(),query:[pair("q","🌾".repeat(60)),pair("limit","1"),pair("offset","9999")]});
  assert.deepEqual(get(pg).errors,[]);
  pg.patch({query:[pair("q","orchard"),pair("limit","5"),pair("offset","9999")]});
  assert.ok(get(pg).url.endsWith("&offset=0"));
});

test("a changed snapshot resets pagination without automatically requesting a third page",async () => {
  const {pg,calls} = harness(n => json(sample(n === 1 ? {offset:0,total:9,next_offset:5,fallback:"partial"} :
    {offset:5,total:7,snapshot:"second"})));
  await pg.run();
  assert.equal(get(pg).response.json.fallback,"partial");
  await pg.nextPage();
  assert.deepEqual(calls.map(c => c.url),[search,search.slice(0,-1)+"5"]);
  assert.equal(get(pg).url,search);
  assert.equal(get(pg).response,null);
  assert.match(get(pg).error,/catalog changed/i);
  assert.equal(get(pg).history.length,2);
});

test("responses distinguish an empty page, malformed success, markdown, bodyless status and HTTP error",async () => {
  const fixtures = [
    json(sample({offset:10,total:7})), json({items:[],total:0}),
    new Response("invalid",{headers:{"Content-Type":"application/json"}}),
    new Response("# A public record",{headers:{"Content-Type":"text/markdown; charset=utf-8",ETag:"sample"}}),
    new Response(null,{status:304}), new Response(null,{status:204}),
    new Response('{"error":"unavailable"}',{status:503,headers:{"Content-Type":"application/problem+json"}})
  ];
  const {pg} = harness(() => fixtures.shift());
  await pg.run();
  assert.equal(get(pg).response.json.total,7);
  for (let i=0; i<2; i++) {
    await pg.run();
    assert.equal(get(pg).response.status,200);
    assert.equal(get(pg).response.json,null);
    assert.ok(get(pg).response.parseError);
  }
  pg.replace(makeRequest(operation("getGraph"),{pathParams:{id:"harvest-network"},headers:[pair("Accept","text/markdown")]}));
  await pg.run();
  assert.equal(get(pg).response.text,"# A public record");
  assert.deepEqual(get(pg).response.headers.find(h => h.name === "etag"),pair("etag","sample"));
  for (const status of [304,204]) {
    await pg.run();
    assert.equal(get(pg).response.status,status);
    assert.equal(get(pg).response.parseError,"");
  }
  await pg.run();
  assert.equal(get(pg).response.ok,false);
  assert.equal(get(pg).response.json.error,"unavailable");
});

test("Retry-After blocks only the affected origin and never schedules a retry",async t => {
  const now = Date.UTC(2026,0,1);
  t.mock.timers.enable({apis:["Date"],now});
  const {pg,calls} = harness(n => n === 1 ? new Response("wait",{status:429,headers:{"Retry-After":"2"}}) : json(sample()));
  await pg.run();
  assert.equal(get(pg).retryAt,now + 2000);
  assert.equal(get(pg).response.status,429);
  pg.replace(example("plan"));
  assert.equal(await pg.run(),false);
  pg.replace(synthetic());
  assert.equal(get(pg).retryAt,0);
  pg.replace(example());
  t.mock.timers.tick(2001);
  assert.equal(calls.length,1);
  await pg.run();
  assert.equal(calls.length,2);
  const date = harness(() => new Response(null,{status:503,headers:{"Retry-After":new Date(now+9000).toUTCString()}}));
  await date.pg.run();
  assert.equal(get(date.pg).retryAt,now+9000);
  const fallback = harness(() => new Response(null,{status:429}));
  await fallback.pg.run();
  assert.equal(get(fallback.pg).retryAt,Date.now()+60_000);
});

for (const status of [429,503]) {
  for (const importFirst of [false,true]) {
    const direction = importFirst ? "OpenAPI import to Run" : "Run to OpenAPI import";
    test(status + " shares Retry-After from " + direction + " for that origin only",async t => {
      const now = Date.UTC(2026,0,1);
      t.mock.timers.enable({apis:["Date"],now});
      const until = now + 120_000;
      const retry = status === 429 ? "120" : new Date(until).toUTCString();
      const {pg,calls} = harness(n => n === 1
        ? new Response(null,{status,headers:{"Retry-After":retry}})
        : json({openapi:"3.1.0",paths:{"/ready":{get:{}}}}));
      const load = () => pg.importUrl("https://API.YOPLE.ORG:443/openapi.json");
      if (importFirst) {
        assert.equal(await load(),false);
        assert.match(get(pg).error,/retry timer/);
        assert.equal(get(pg).history.length,0);
      } else {
        assert.ok(await pg.run());
        assert.equal(get(pg).response.status,status);
      }
      assert.equal(get(pg).retryAt,until);
      assert.equal(await (importFirst ? pg.run() : load()),false);
      assert.equal(calls.length,1);
      assert.match(get(pg).error,/retry timer/);
      if (!importFirst) assert.equal(get(pg).response.status,status);
      pg.replace(synthetic());
      assert.equal(get(pg).retryAt,0);
      assert.ok(await pg.run());
      assert.equal(calls[1].url,origin + "/");
      assert.equal(await load(),false);
      pg.replace(example());
      assert.equal(get(pg).retryAt,until);
      t.mock.timers.tick(120_001);
      assert.equal(calls.length,2);
      assert.ok(await (importFirst ? pg.run() : load()));
      assert.equal(calls.length,3);
      assert.equal(get(pg).retryAt,0);
    });
  }
}

test("a late cancelled OpenAPI response cannot start a new cooldown",async () => {
  const late = Promise.withResolvers();
  const {pg,calls} = harness(n => n === 1 ? late.promise : json(sample()));
  const pending = pg.importUrl(api + "/openapi.json");
  pg.cancel();
  assert.ok(calls[0].signal.aborted);
  late.resolve(new Response(null,{status:429,headers:{"Retry-After":"120"}}));
  assert.equal(await pending,false);
  assert.equal(get(pg).retryAt,0);
  assert.ok(await pg.run());
  assert.equal(calls.length,2);
});

test("edits, cancellation, timeout and a failed transport leave no stale completion",async () => {
  for (const edit of [false,true]) {
    const delayed = Promise.withResolvers();
    const {pg,calls} = harness(n => n === 1 ? delayed.promise : json(sample({snapshot:"new"})));
    const pending = pg.run();
    assert.ok(get(pg).running);
    if (edit) pg.replace(example());
    else {
      pg.cancel();
      assert.match(get(pg).error,/cancel/i);
    }
    assert.ok(calls[0].signal.aborted);
    await pg.run();
    delayed.resolve(json(sample({snapshot:"late"})));
    await pending;
    assert.equal(get(pg).response.json.snapshot,"new");
    assert.equal(get(pg).history.length,1);
  }
  const timeout = harness(() => new Promise(() => {}),{timeoutMs:10});
  await timeout.pg.run();
  assert.match(get(timeout.pg).error,/timed out/i);
  assert.ok(timeout.calls[0].signal.aborted);
  const failed = harness(() => { throw Error("fixture error details"); });
  await failed.pg.run();
  assert.match(get(failed.pg).error,/CORS/);
  assert.doesNotMatch(get(failed.pg).error,/fixture error/);
  assert.equal(get(failed.pg).response,null);
});

test("a streaming response stops at the decoded byte limit even without a content length",async () => {
  let cancelled = false;
  const {pg} = harness(() => new Response(new ReadableStream({
    pull(controller) { controller.enqueue(new Uint8Array(65535).fill(65)); },
    cancel() { cancelled = true; }
  })));
  await pg.run();
  const {response} = get(pg);
  assert.equal(response.bytes,LIMITS.responseBytes);
  assert.equal(response.text.length,LIMITS.responseBytes);
  assert.ok(response.truncated && cancelled);
  assert.equal(response.json,null);
});

const yaml = `openapi: 3.0.3
servers: [{url: https://demo.example.test/api}]
paths:
  /orchards/{name}:
    parameters:
      - {name: name, in: path, required: true, schema: {type: string}}
    get:
      parameters:
        - {$ref: '#/components/parameters/zone'}
    post:
      security: [{access: []}]
      requestBody:
        required: true
        content:
          application/json: {}
components:
  parameters:
    zone:
      name: zone
      in: query
      schema: {type: string, enum: [north, south], default: south}
  securitySchemes:
    access: {type: apiKey, in: header, name: X-Orchard}
`;

test("OpenAPI JSON and YAML import resolve local parameters and authenticate only on Run",async () => {
  const {pg,calls} = harness();
  assert.ok(pg.importSpec(JSON.stringify(spec)),get(pg).error);
  assert.equal(get(pg).imported.length,23);
  assert.ok(pg.importSpec(yaml),get(pg).error);
  assert.equal(get(pg).imported.length,2);
  pg.patch({pathParams:{name:"figs / pears"}});
  assert.equal(get(pg).url,origin + "/api/orchards/figs%20%2F%20pears?zone=south");
  const post = get(pg).imported[1];
  pg.replace(makeRequest(post,{pathParams:{name:"test"}}));
  assert.ok(get(pg).errors.some(error => error.includes("body")));
  assert.ok(get(pg).errors.some(error => error.includes("credential")));
  pg.patch({body:'{"tree":"apple"}'});
  pg.setSecret("orchard-example");
  assert.equal(calls.length,0);
  assert.ok(await pg.run(),get(pg).error);
  assert.equal(calls[0].headers.get("X-Orchard"),"orchard-example");
  assert.equal(calls[0].headers.get("Content-Type"),"application/json");
  assert.equal(calls[0].body,'{"tree":"apple"}');
  assert.equal(calls[0].method,"POST");
});

const headerParameter = (name,value) => ({name,in:"header",required:true,schema:{type:"string",default:value}});
function importHeaders(pg,parameters,contentType) {
  const operation = {parameters,responses:{200:{content:{"application/json":{}}}}};
  if (contentType) operation.requestBody = {content:{[contentType]:{}}};
  const paths = {"/fruit":{[contentType ? "post" : "get"]:operation}};
  assert.ok(pg.importSpec(JSON.stringify({openapi:"3.1.0",servers:[{url:origin}],paths})),get(pg).error);
  return get(pg).request.headers;
}

test("OpenAPI media defaults fill missing headers once and preserve explicit values regardless of case",async () => {
  for (const type of ["application/vnd.fruit+json",undefined]) {
    const {pg,calls} = harness();
    const headers = importHeaders(pg,[headerParameter("content-TYPE",type),
      headerParameter("aCCePt","text/plain")],"application/json");
    assert.equal(headers.length,2);
    pg.patch({body:'{"fruit":"plum"}'});
    assert.ok(await pg.run(),get(pg).errors.join(" "));
    assert.equal(calls[0].headers.get("Content-Type"),type ?? "application/json");
    assert.equal(calls[0].headers.get("Accept"),"text/plain");
  }
});

test("all 64 header slots remain usable and a single spare slot prioritizes the request MIME type",async () => {
  const parameters = Array.from({length:64},(_,i) => headerParameter("X-Field-" + i,String(i)));
  const {pg,calls} = harness();
  const headers = importHeaders(pg,parameters);
  assert.equal(headers.length,64);
  assert.ok(await pg.run());
  assert.equal(calls[0].headers.get("X-Field-63"),"63");
  assert.equal(calls[0].headers.has("Accept"),false);
  const mime = "application/vnd.fruit+json";
  assert.equal(importHeaders(pg,parameters.slice(0,-1),mime).length,64);
  pg.patch({body:"{}"});
  assert.ok(await pg.run());
  assert.equal(calls[1].headers.get("Content-Type"),mime);
  assert.equal(calls[1].headers.has("Accept"),false);
  const optional = parameters.map(({name}) => ({name,in:"header",schema:{type:"string"}}));
  const draft = importHeaders(pg,optional);
  assert.ok(pg.patch({headers:[...draft,...headers]}));
  assert.ok(await pg.run());
  assert.equal(calls[2].headers.get("X-Field-63"),"63");
});

test("URL import fetches only the description and verifies inclusive document limits",async () => {
  const source = JSON.stringify({openapi:"3.1.0",paths:{"/ok":{get:{}}}});
  const {pg,calls} = harness(n => new Response(source.padEnd(LIMITS.specBytes + n-1," ")));
  assert.ok(await pg.importUrl(origin + "/openapi.json"),get(pg).error);
  assert.equal(calls.length,1);
  assert.equal(calls[0].credentials,"omit");
  assert.equal(get(pg).url,origin + "/ok");
  assert.equal(await pg.importUrl(origin + "/second.json"),false);
  assert.match(get(pg).error,/512 KiB/);
  assert.equal(get(pg).url,origin + "/ok");
  assert.equal(calls.length,2);
});

test("unsupported specifications are rejected explicitly without changing or running the request",() => {
  const {pg,calls} = harness();
  for (const bad of [
    yaml.replace("3.0.3","2.0.0"), yaml.replace("#/components/parameters/zone","https://spec.example.test/zone"),
    yaml.replace("in: query","in: cookie"),yaml.replace("in: query","in: query\n      style: deepObject"),
    yaml.replace("type: string","type: array"),yaml.replace("https://","http://"),"openapi: [",
    "x".repeat(LIMITS.specBytes+1),
    JSON.stringify({openapi:"3.1.0",paths:{"/one":{$ref:"#/paths/~1one"}}})
  ]) {
    assert.equal(pg.importSpec(bad),false);
    assert.ok(get(pg).error);
    assert.equal(get(pg).url,search);
  }
  assert.equal(calls.length,0);
});

test("literal cURL import preserves repeated parameters and explicitly rejects ambiguous inputs",async () => {
  const {pg,calls} = harness();
  const command = "curl --url '" + origin + "/fruit?tag=pear&tag=apple' -H 'Accept: text/plain' " +
    "--data-raw 'title=red%20apple' -X PATCH";
  assert.ok(pg.importCurl(command),get(pg).error);
  assert.equal(get(pg).url,origin + "/fruit?tag=pear&tag=apple");
  assert.deepEqual(get(pg).request.query,[pair("tag","pear"),pair("tag","apple")]);
  assert.equal(get(pg).request.bodyType,"raw");
  assert.equal(get(pg).request.method,"PATCH");
  pg.undo();
  assert.equal(get(pg).url,search);
  pg.redo();
  assert.equal(get(pg).request.body,"title=red%20apple");
  for (const text of [
    "curl --location " + origin,"curl " + origin + " " + origin,"curl '" + origin,
    "curl " + origin + "\ncurl " + origin,"curl " + origin + " -d @example.txt",
    "curl " + origin + " -X TRACE","curl " + origin + " -H 'Cookie: sample'",
    "curl --unknown " + origin,"curl " + origin + " -H", "curl " + "a".repeat(LIMITS.curlBytes)
  ]) {
    assert.equal(pg.importCurl(text),false);
    assert.ok(get(pg).error);
    assert.equal(get(pg).request.method,"PATCH");
  }
  assert.equal(calls.length,0);
  await pg.run();
  assert.equal(calls[0].body,"title=red%20apple");
  assert.equal(calls[0].headers.get("Accept"),"text/plain");
});

test("invalid custom origins, fragments, paths and browser-controlled headers cannot reach the transport",async () => {
  const {pg,calls} = harness();
  for (const bad of ["http://demo.example.test","http://localhost:8080","https://127.0.0.1","file:///example",
    "https://user@demo.example.test","https://demo.example.test/#page"]) {
    assert.equal(await pg.importUrl(bad),false);
    assert.equal(pg.importCurl("curl '" + bad + "'"),false);
  }
  for (const fields of [{origin:"http://demo.example.test"},{path:"//another.example.test"},{path:"abc"},
    {headers:[pair("Cookie","fixture")]},{headers:[pair("Content-Length","2")]},
    {method:"GET",body:"{}",bodyType:"json"}]) {
    pg.replace(synthetic(fields));
    assert.ok(get(pg).errors.length);
    assert.equal(await pg.run(),false);
  }
  assert.equal(isRequest({...example(),additional:true}),false);
  assert.equal(pg.patch({auth:{...blankRequest().auth,secret:"example"}}),false);
  assert.equal(calls.length,0);
});

test("credential fields survive the exact-origin send but never the preview, storage, undo, history or code",async () => {
  const disk = storage();
  const command = "curl '" + origin + "/demo?token=query-sample&tag=pear' -H 'Authorization: Bearer auth-sample' " +
    "-H 'X-API-Key: header-sample' --json '{\"data\":[{\"password\":\"body-sample\"}],\"fruit\":\"pear\"}'";
  const {pg,calls} = harness(() => new Response('{"echo":"auth-sample","token":"response-sample","value":"pear"}',
    {headers:{"Content-Type":"application/json","X-API-Key":"header-sample"}}),{storage:disk});
  const secrets = /(?:auth|query|header|body|response)-sample/;
  function verify() {
    assert.doesNotMatch(JSON.stringify(get(pg)),secrets);
    assert.doesNotMatch(disk.value,secrets);
    for (const lang of ["curl","javascript","python","rust"]) assert.doesNotMatch(pg.code(lang),secrets);
  }
  assert.ok(pg.importCurl(command),get(pg).error);
  assert.ok(get(pg).hasSecret && get(pg).hasSecrets);
  assert.match(get(pg).url,/token=REPLACE_SECRET/);
  assert.match(pg.code("curl"),/Bearer REPLACE_SECRET/);
  pg.save("Fruit auth-sample");
  verify();
  assert.ok(await pg.run(),get(pg).error);
  assert.equal(calls[0].headers.get("authorization"),"Bearer auth-sample");
  assert.equal(calls[0].headers.get("x-api-key"),"header-sample");
  assert.equal(new URL(calls[0].url).searchParams.get("token"),"query-sample");
  assert.equal(JSON.parse(calls[0].body).data[0].password,"body-sample");
  assert.equal(get(pg).response.json.value,"pear");
  assert.doesNotMatch(disk.value,/echo/);
  verify();
  const saved = get(pg).saved[0].id;
  pg.remove(saved);
  assert.equal(get(pg).saved.length,0);
  pg.undo();
  assert.equal(get(pg).saved.length,1);
  assert.equal(get(pg).hasSecrets,false);
  assert.ok(get(pg).errors.length);
  pg.redo();
  verify();
  const history = get(pg).history[0];
  pg.restore(history.id);
  assert.equal(get(pg).response,null);
  assert.equal(await pg.run(),false);
  assert.equal(calls.length,1);
  const restored = harness(undefined,{storage:disk});
  assert.equal(get(restored.pg).hasSecrets,false);
  assert.equal(await restored.pg.run(),false);
  assert.equal(restored.calls.length,0);
});

test("credential binding does not follow port, origin, auth location or auth type changes",async () => {
  const {pg,calls} = harness();
  const auth = {...blankRequest().auth,type:"apiKey",in:"query",name:"identity"};
  pg.replace(synthetic({auth}));
  pg.setSecret("first-sample");
  pg.patch({path:"/tree"});
  assert.ok(get(pg).hasSecret);
  assert.match(get(pg).url,/identity=REPLACE_SECRET/);
  await pg.run();
  assert.equal(calls[0].url,origin + "/tree?identity=first-sample");
  for (const changes of [{origin:origin + ":444"},{origin:"https://orchard.example.test"},
    {auth:{...auth,in:"header"}},{auth:{...auth,type:"bearer"}}]) {
    pg.setSecret("second-sample");
    assert.ok(get(pg).hasSecret);
    pg.patch(changes);
    assert.equal(get(pg).hasSecret,false);
    assert.equal(await pg.run(),false);
  }
  pg.undo();
  assert.equal(get(pg).hasSecrets,false);
  pg.setSecret("third-sample");
  pg.clearSecrets();
  assert.equal(get(pg).hasSecrets,false);
  assert.equal(await pg.run(),false);
  assert.equal(calls.length,1);
  assert.ok(pg.importCurl("curl -u 'reader:basic-sample' " + origin));
  await pg.run();
  assert.equal(calls[1].headers.get("authorization"),"Basic " + btoa("reader:basic-sample"));
  assert.equal(calls[1].redirect,"error");
  assert.doesNotMatch(pg.code("curl"),/basic-sample/);
});

test("sensitive form entries are isolated while editable fields remain visible",async () => {
  const disk = storage();
  const {pg,calls} = harness(undefined,{storage:disk});
  assert.ok(pg.importCurl("curl -d 'fruit=pear&client_secret=form-sample' " + origin));
  assert.equal(get(pg).request.body,"fruit=pear&client_secret=REPLACE_SECRET");
  assert.ok(await pg.run());
  assert.equal(calls[0].body,"fruit=pear&client_secret=form-sample");
  pg.patch({bodyType:"json",body:'{"password":"incomplete-sample'});
  assert.ok(get(pg).errors.length);
  assert.doesNotMatch(disk.value,/form-sample|incomplete-sample/);
  pg.clear();
  pg.undo();
  assert.equal(get(pg).hasSecrets,false);
});

test("saved and history entries are bounded; restore, clear, undo, redo and reload are all network free",async () => {
  const disk = storage();
  const {pg,calls} = harness(undefined,{storage:disk});
  for (let i=0; i<LIMITS.saved+2; i++) pg.save("Example " + i);
  assert.equal(get(pg).saved.length,LIMITS.saved);
  for (let i=0; i<LIMITS.history+2; i++) await pg.run();
  assert.equal(get(pg).history.length,LIMITS.history);
  const {id} = get(pg).history[0];
  pg.clear();
  assert.equal(get(pg).request.origin,"");
  pg.undo();
  assert.equal(get(pg).url,search);
  pg.redo();
  pg.restore(id);
  assert.equal(get(pg).url,search);
  assert.equal(get(pg).response,null);
  assert.equal(calls.length,LIMITS.history+2);
  assert.equal(JSON.stringify(disk.value).includes("first"),false);
  const restored = harness(undefined,{storage:disk});
  assert.equal(get(restored.pg).url,search);
  assert.equal(get(restored.pg).history.length,LIMITS.history);
  assert.equal(get(restored.pg).saved.length,LIMITS.saved);
  restored.pg.clearHistory();
  assert.equal(get(restored.pg).history.length,0);
  assert.equal(restored.calls.length,0);
  assert.ok(Buffer.byteLength(disk.value) <= LIMITS.storageBytes);
});

test("corrupt, unavailable and full storage preserve an editable session",() => {
  for (const data of ["not JSON",'{"version":1,"request":{}}']) {
    const {pg} = harness(undefined,{storage:storage(data)});
    assert.ok(get(pg).warning);
    assert.equal(get(pg).url,search);
  }
  const broken = {getItem() { throw Error(); },setItem() { throw Error(); }};
  for (const backend of [broken,{...storage(),setItem:broken.setItem}]) {
    const {pg} = harness(undefined,{storage:backend});
    pg.replace(example("bundle"));
    pg.save("Fruit");
    assert.ok(get(pg).warning);
    assert.equal(get(pg).saved.length,1);
    assert.ok(get(pg).url.endsWith("/bundle"));
  }
});

test("exports preserve quotes, newlines, Unicode and request semantics without running any generated code",() => {
  const {pg,calls} = harness();
  const body = "Grower's notes\nאור · \\ \"quoted\" $price";
  pg.replace(synthetic({method:"POST",query:[pair("tag","first"),pair("tag","שני")],
    headers:[pair("X-Note","Grower's pick"),pair("Content-Type","text/plain")],bodyType:"raw",body}));
  const preview = get(pg).url;
  const code = Object.fromEntries(["curl","python","javascript","rust"].map(language => [language,pg.code(language)]));
  for (const sample of Object.values(code)) assert.ok(sample.includes(preview));
  assert.match(code.rust,/reqwest::Method::POST/);
  assert.match(code.rust,/\\u\{a\}/);
  assert.match(code.rust,/redirect::Policy::none/);
  assert.match(code.python,/allow_redirects=False/);
  assert.match(code.javascript,/"redirect": "error"/);
  assert.ok(pg.importCurl(code.curl),get(pg).error);
  assert.equal(get(pg).request.body,body);
  assert.equal(get(pg).request.headers[0].value,"Grower's pick");
  assert.equal(get(pg).url,preview);
  for (const [bin,args,input] of [
    [process.execPath,["--input-type=module","--check"],code.javascript],
    ["python3",["-c","import ast, sys; ast.parse(sys.stdin.read())"],code.python]
  ]) {
    const result = spawnSync(bin,args,{input,encoding:"utf8"});
    assert.equal(result.status,0,result.stderr);
  }
  assert.equal(calls.length,0);
});
