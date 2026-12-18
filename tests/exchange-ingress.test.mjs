import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import ingress from "../exchange/ingress/worker.mjs";

const config = JSON.parse(readFileSync("exchange/ingress/wrangler.jsonc"));
const base = "https://yople.org/exchange";
const key = "ab".repeat(32), ip = "192.0.2.3";
const marker = "synthetic-private-sentinel";
const card = {kind:"proposal",track:"product",title:marker,trigger:"Kit returned",
  outcome:"Compare the parts",stop:"Disputed custody",rights:true};
const headers = {"Content-Type":"application/json","Idempotency-Key":key,
  "CF-Connecting-IP":ip,"Cookie":"session="+marker,"X-Forwarded-For":"192.0.2.200"};
const post = (body=card,extra={}) => new Request(base+"/cards",{
  method:"POST",body:JSON.stringify(body),headers:{...headers,...extra}
});
const enabled = fetch => ({WRITE_ENABLED:"on",INTAKE_SERVICE:{fetch}});
const get = (suffix,extra={}) => new Request(base+suffix,{headers:extra});
async function sanitized(response,status,data) {
  assert.equal(response.status,status);
  assert.match(response.headers.get("cache-control"),/no-store/);
  assert(!response.headers.has("access-control-allow-origin"));
  const body = await response.text();
  const output = JSON.stringify([...response.headers])+body;
  for (const privateValue of [ip,marker,key]) assert(!output.includes(privateValue));
  assert.deepEqual(JSON.parse(body),data);
}

test("detached with only a private default binding, off before reading a body",async () => {
  assert.deepEqual(config.routes,[]);
  assert.deepEqual(config.services,[{binding:"INTAKE_SERVICE",service:"yople-exchange-private"}]);
  assert.deepEqual([config.workers_dev,config.preview_urls,config.observability.enabled],[false,false,false]);
  assert.equal(config.vars.WRITE_ENABLED,"off");
  let calls=0;
  for (const value of [undefined,"true",true,"ON",config.vars.WRITE_ENABLED]) {
    const env = {...enabled(()=>{calls++;}),WRITE_ENABLED:value};
    const request = post();
    await sanitized(await ingress.fetch(request,env),503,{});
    assert.equal(request.bodyUsed,false);
    const spec = await (await ingress.fetch(get(".json"),env)).json();
    assert.equal(spec.writeEnabled,false);
    assert.equal(spec.submissionUrl,null);
  }
  await sanitized(await ingress.fetch(post(),{WRITE_ENABLED:"on"}),503,{});
  assert.equal(calls,0);
});

test("cross-site, oversized, malformed and privileged requests never reach storage",async () => {
  let calls=0;
  const env=enabled(()=>{calls++;});
  for(const [req,code] of [
    [post(card,{Origin:"https://example.invalid"}),403],
    [post(card,{"Sec-Fetch-Site":"cross-site"}),403],
    [post(card,{"CF-Worker":"example.invalid"}),403],
    [post(card,{"Content-Type":"text/plain"}),415],
    [post(card,{"CF-Connecting-IP":""}),400],
    [post(card,{Authorization:"Bearer "+key}),400],
    [post({...card,title:"é".repeat(1025)}),413],
    [post({...card,rights:false}),422],[post({...card,chat:marker}),422],
    [post({...card,kind:"recommendation"}),422],[post({...card,title:"<script>"}),422],
    [get("/pending"),404],[get("/review"),404],[get("/status?receipt="+key),404],
    [get("/status"),404],[get("/events?secret="+marker),404]
  ]) await sanitized(await ingress.fetch(req,env),code,{});
  assert.equal(calls,0);
});

test("private upstream bodies, errors, cookies, redirects and receipts never escape",async t => {
  const outbound=t.mock.method(globalThis,"fetch",()=>{throw Error(marker)});
  const logging=["log","error","warn","info","debug"].map(k=>t.mock.method(console,k,()=>{}));
  const calls=[];
  const env=enabled(async (url,init)=>{
    calls.push({url,init});
    return Response.json({marker,key,ip},{status:202,headers:{"Set-Cookie":marker,Location:"https://example.invalid/"+key}});
  });
  const spec=await (await ingress.fetch(get(".json"),env)).json();
  assert.equal(spec.writeEnabled,true);
  assert.deepEqual(spec.card.properties.kind.enum,["proposal"]);
  await sanitized(await ingress.fetch(post({...card,stop:"https://example.invalid/"+marker}),env),202,{});
  assert.equal(calls.length,1);
  assert.equal(calls[0].url,"https://private.invalid/exchange/cards");
  assert.equal(calls[0].init.redirect,"manual");
  assert.deepEqual(calls[0].init.headers,{"Content-Type":"application/json","Idempotency-Key":key,"CF-Connecting-IP":ip});
  for(const fn of [()=>{throw Error(marker)},()=>Response.redirect("https://example.invalid/"+key)])
    await sanitized(await ingress.fetch(post(),enabled(fn)),503,{});
  assert.equal(outbound.mock.callCount(),0);
  assert(logging.every(m=>m.mock.callCount()===0));
});

test("freeze preserves closed receipt lookup and projects only admitted event types",async () => {
  const calls=[];
  const env={WRITE_ENABLED:"off",INTAKE_SERVICE:{fetch:async (url,init)=>{
    calls.push(init.headers);
    return Response.json(url.endsWith("/status")?{state:"rejected",marker,key,ip}:[{type:"admitted",marker,key,ip}]);
  }}};
  const client={Authorization:"Bearer "+key,Cookie:marker};
  await sanitized(await ingress.fetch(get("/status",client),env),200,{state:"rejected"});
  await sanitized(await ingress.fetch(get("/events",client),env),200,[{type:"admitted"}]);
  assert.deepEqual(calls,[{Authorization:"Bearer "+key},undefined]);
  await sanitized(await ingress.fetch(get("/events"),enabled(()=>Response.json([{type:"rejected",marker}]))),503,{});
  await sanitized(await ingress.fetch(get("/status",client),enabled(()=>Response.json({state:marker}))),503,{});
});
