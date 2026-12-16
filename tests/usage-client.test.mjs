import assert from "node:assert/strict";
import test from "node:test";
import { createUsage } from "../shared/usage-client.js";
import { createPlayground, example, makeRequest, operations } from "../src/lib/playground/core.mjs";

const all = ["website","downloads","playground","docs"];
const site = "https://yople.org", docs = "https://docs.yople.org", api = "https://api.yople.org";
const key = "yople.usage.v1";
const opens = "yople-record-open";
function fixture(origin = site, slotName = "record", surfaces = all) {
  const calls = [], values = new Map(), listeners = {};
  const slot = {dataset:{usageChoice:slotName},hidden:true,append() {}};
  const input = {addEventListener(name,fn) { listeners[name] = fn; }};
  const view = {
    location:{origin,pathname:"/workflows/private",search:"?secret=x",hash:"#private"},
    navigator:{userAgent:"Local interactive test"},
    localStorage:{getItem:k => values.get(k) ?? null, setItem:(k,v) => values.set(k,v), removeItem:k => values.delete(k)},
    document:{
      querySelector:() => slot,
      createElement:tag => tag === "input" ? input : {append() {},setAttribute() {}},
      addEventListener(name,fn) { listeners[name] = fn; }
    },
    addEventListener(name,fn) { listeners[name] = fn; },
    fetch(url,init) { calls.push({url,init}); return Promise.resolve(new Response(null,{status:204})); }
  };
  return {view,slot,input,listeners,calls,values,usage:createUsage(view,surfaces)};
}

test("shipped browser is off even for old preferences, without reading storage", async () => {
  const f = fixture();
  let reads = 0;
  Object.defineProperty(f.view,"localStorage",{get() { reads++; throw Error(); }});
  const client = createUsage(f.view);
  client.mount();
  assert.equal(await client.report(opens),false);
  assert.equal(client.choose(true),false);
  assert.equal(f.slot.hidden,true);
  assert.equal(reads,0);
  assert.deepEqual(f.calls,[]);
});

test("one explicit choice per origin, no retrospective report and no exported state", async () => {
  const f = fixture();
  f.usage.mount();
  assert.equal(f.input.checked,false);
  f.input.checked = true;
  f.listeners.change({isTrusted:false});
  assert.equal(f.input.checked,false);
  assert.deepEqual([...f.values],[]);
  f.input.checked = true;
  f.listeners.change({isTrusted:true});
  assert.deepEqual([...f.values],[[key,"yes"]]);
  assert.deepEqual(f.calls,[]);
  assert.equal(await f.usage.report(opens),true);
  assert.deepEqual(f.calls,[{url:"/__usage",init:{
    method:"POST",mode:"same-origin",credentials:"omit",referrerPolicy:"no-referrer",
    redirect:"error",cache:"no-store",keepalive:true,headers:{"Content-Type":"application/json"},
    body:'{"version":1,"event":"yople-record-open"}'
  }}]);
  assert.equal(await fixture(docs,"docs").usage.report("yople-docs-open"),false);
  f.values.set(key,"no");
  assert.equal(await f.usage.report(opens),false);
  f.listeners.storage({key});
  assert.equal(f.input.checked,false);
  f.usage.choose(true);
  f.usage.choose(false);
  assert.equal(f.values.get(key),"no");
  assert.equal(await f.usage.report(opens),false);
  assert.equal(f.calls.length,1);
});

test("browser sends only events allowed for the exact site and surface", async () => {
  for (const [origin,valid] of [
    [site,[opens,"yople-download-click","yople-playground-run"]],
    [docs,["yople-docs-open"]], [api,["yople-playground-run"]],
    [site + ".invalid",[]], ["http://yople.org",[]], ["null",[]]
  ]) {
    const f = fixture(origin);
    f.values.set(key,"yes");
    for (const event of [opens,"yople-download-click","yople-docs-open","yople-playground-run",
      "yople-archive-response","yople-api-success","yople-mcp-get-record","unknown",{},null])
      assert.equal(await f.usage.report(event),valid.includes(event));
    assert.equal(f.calls.length,valid.length);
  }
  const onlyDocs = fixture(site,"record",["docs"]);
  onlyDocs.values.set(key,"yes");
  onlyDocs.usage.mount();
  assert.deepEqual(onlyDocs.calls,[]);
});

test("page opens happen once, ZIP clicks require the library target and a trusted action", () => {
  for (const [origin,slot,expected] of [[site,"record",opens],[docs,"docs","yople-docs-open"],[site,"site",null]]) {
    const f = fixture(origin,slot);
    f.values.set(key,"yes");
    f.usage.mount();
    f.usage.mount();
    assert.deepEqual(f.calls.map(c => JSON.parse(c.init.body).event),expected ? [expected] : []);
  }
  const f = fixture(site,"site");
  f.usage.mount();
  f.usage.choose(true);
  const zip = site + "/yople.zip";
  const click = (href, isTrusted=true, defaultPrevented=false) =>
    f.listeners.click({target:{closest:()=>({href})},isTrusted,defaultPrevented});
  click(zip,false);
  click(zip,true,true);
  click(site + "/yople-skill.zip");
  click(site + "/exports/v1/example.json");
  click(zip + "?secret=x");
  click("https://example.invalid/yople.zip");
  assert.equal(f.calls.length,0);
  click(zip);
  assert.deepEqual(f.calls.map(c => JSON.parse(c.init.body)),[{version:1,event:"yople-download-click"}]);
});

test("DNT, GPC, local withdrawal, automated agents and storage failures suppress fetch", async () => {
  for (const change of [
    f => f.view.navigator.doNotTrack = "1",
    f => f.view.navigator.msDoNotTrack = "yes",
    f => f.view.doNotTrack = 1,
    f => f.view.navigator.globalPrivacyControl = true,
    f => f.view.navigator.webdriver = true,
    f => f.view.document.prerendering = true,
    f => f.values.delete(key),
    f => f.values.set(key,"no"),
    f => f.values.set(key,"true"),
    f => f.view.localStorage.getItem = () => { throw Error(); },
    f => f.view.localStorage.setItem = () => { throw Error(); },
    f => f.view.localStorage.removeItem = () => { throw Error(); },
    f => Object.defineProperty(f.view,"localStorage",{get() { throw Error(); }}),
    ...["Googlebot","Uptime Monitor","HeadlessChrome","SyntheticProbe","crawler","Lighthouse"]
      .map(agent => f => f.view.navigator.userAgent = agent)
  ]) {
    const f = fixture();
    assert(f.usage.choose(true));
    change(f);
    f.usage.mount();
    assert.equal(await f.usage.report(opens),false);
    assert.deepEqual(f.calls,[]);
  }
  for (const action of ["setItem","removeItem"]) {
    const f = fixture();
    f.values.set(key,"yes");
    f.view.localStorage[action] = () => { throw Error(); };
    f.usage.choose(false);
    assert.equal(await f.usage.report(opens),false);
    assert.deepEqual(f.calls,[]);
  }
});

test("privacy signals fail closed for unknown values and allow only documented off states", async () => {
  for (const [target,field,allowed,denied] of [
    ["navigator","doNotTrack",[undefined,null,"0"],["",0,false,"false","unspecified","2","1",true,{},[]]],
    ["navigator","msDoNotTrack",[undefined,null,"0"],["unknown","yes",false,0]],
    ["view","doNotTrack",[undefined,null,"0"],["unknown","true",false,0]],
    ["navigator","globalPrivacyControl",[undefined,null,false],["false","true","0",0,1,true,{},[]]]
  ]) {
    for (const [values,expected] of [[allowed,true],[denied,false]]) for (const value of values) {
      const f = fixture();
      f.values.set(key,"yes");
      (target === "view" ? f.view : f.view.navigator)[field] = value;
      assert.equal(await f.usage.report(opens),expected,`${field}=${String(value)}`);
      assert.equal(f.calls.length,expected ? 1 : 0);
    }
  }
});

test("silent or stale storage cannot revive a saved permission or defeat withdrawal", async () => {
  for (const action of ["setItem","removeItem"]) for (const staleProbe of [false,true]) {
    const f = fixture();
    f.values.set(key,"yes");
    if (staleProbe) f.values.set(key + ".check","1");
    f.view.localStorage[action] = () => {};
    assert.equal(await f.usage.report(opens),false);
    assert.deepEqual(f.calls,[]);
  }
  for (const actions of [["setItem"],["removeItem"],["setItem","removeItem"]]) {
    const f = fixture();
    f.values.set(key,"yes");
    for (const action of actions) f.view.localStorage[action] = () => {};
    f.usage.choose(false);
    assert.equal(await f.usage.report(opens),false);
    assert.deepEqual(f.calls,[]);
  }
});

test("unavailable receiver is isolated from the browser application", async () => {
  const f = fixture();
  f.usage.choose(true);
  for (const transport of [() => { throw Error(); }, async () => { throw Error(); }, async () => new Response(null,{status:503})]) {
    f.view.fetch = transport;
    assert.equal(await f.usage.report(opens),false);
  }
});

test("Playground only signals successful built-in catalog Runs and passes no arguments", async () => {
  const notifications = [], wire = [], storage = new Map();
  const success = {items:[],total:0,offset:0,limit:5,next_offset:null,snapshot:"example"};
  const notify = (...args) => notifications.push(args);
  let response = () => Response.json(success);
  const pg = createPlayground({
    storage:{getItem:k=>storage.get(k) ?? null,setItem:(k,v)=>storage.set(k,v)},
    fetchImpl:async (url,opts) => {wire.push([url,opts]); return response();}
  });
  pg.save("Example");
  await pg.run(notify);
  assert.deepEqual(notifications,[[]]);
  await pg.run();
  await pg.run(() => {throw Error("Preference unavailable");});
  assert.equal(pg.getSnapshot().response.status,200);
  for (const make of [() => Response.json({}), () => Response.json(success,{status:400}),
    () => new Response("bad",{headers:{"content-type":"application/json"}}), () => {throw Error();}]) {
    response = make;
    await pg.run(notify);
  }
  response = () => Response.json({status:"ok",snapshot:"sample",records:5});
  pg.replace(makeRequest(operations.find(op => op.path === "/v1/health")));
  await pg.run(notify);
  response = () => Response.json(success);
  pg.replace({...example(),source:"custom",operationId:""});
  await pg.run(notify);
  for (const url of [api,"https://example.invalid"]) {
    const spec = {openapi:"3.1.0",servers:[{url}],paths:{"/v1/search":{get:{responses:{200:{}}}}}};
    const before = wire.length;
    assert(pg.importSpec(JSON.stringify(spec)));
    assert.equal(wire.length,before);
    assert(await pg.run(notify));
    assert.equal(wire.at(-1)[0],url + "/v1/search");
  }
  assert.deepEqual(notifications,[[]]);
  assert.doesNotMatch(JSON.stringify([wire,[...storage],pg.code("curl")]),/yople[.-]usage|__usage/i);
  const before = wire.length;
  for (const origin of [site,docs,api]) {
    pg.replace({...example(),source:"custom",origin,path:"/__usage",operationId:""});
    assert.equal(await pg.run(notify),false);
    assert.equal(await pg.importUrl(origin + "/__usage"),false);
  }
  assert.equal(wire.length,before);
});
