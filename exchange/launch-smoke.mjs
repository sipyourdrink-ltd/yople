// node exchange/launch-smoke.mjs <private.js> <ingress.js> <miniflare directory>
// Synthetic receipts travel only over inherited pipes. No network listener for moderation.
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {createInterface} from "node:readline";
import {createHash, randomBytes} from "node:crypto";
import {readFileSync} from "node:fs";
import {createRequire} from "node:module";
import {resolve} from "node:path";

const {Miniflare,convertV4MiniflareOptions} = createRequire(import.meta.url)(resolve(process.argv[4]));
const key = ()=>randomBytes(32).toString("hex");
const operator = key(), receipt = key();
const origin = "https://yople.org";
const api = JSON.parse(readFileSync("dist/exchange-openapi.json"));
assert.equal(api.servers[0].url,origin);
const post = api.paths["/exchange/cards"].post;
const {example} = post.requestBody.content["application/json"];
let outbound = 0;
const common = {modules:true,compatibilityDate:"2026-03-01",
  outboundService:()=>{outbound++;return new Response(null,{status:502})}};
const runtime = new Miniflare(convertV4MiniflareOptions({host:"127.0.0.1",port:0,workers:[
  ...["on","off"].map(name=>({...common,name,script:readFileSync(process.argv[3],"utf8"),
    bindings:{WRITE_ENABLED:name},serviceBindings:{INTAKE_SERVICE:"private"}})),
  // Miniflare rejects foreign Origin on its own loopback control socket.
  // Restore the original browser header inside workerd, before the real ingress.
  {...common,name:"browser",serviceBindings:{EDGE:"on"},script:`export default {
    fetch(request,env) {
      const r = new Request(request);
      if (r.headers.has("X-Fixture-Origin")) {
        r.headers.set("Origin",r.headers.get("X-Fixture-Origin"));
        r.headers.delete("X-Fixture-Origin");
      }
      return env.EDGE.fetch(r);
    }
  }`},
  {...common,name:"private",script:readFileSync(process.argv[2],"utf8"),
    bindings:{INTAKE:"on",OPERATOR_HASHES:createHash("sha256").update(operator).digest("hex")},
    durableObjects:{QUEUE:{className:"ExchangeQueue",useSQLite:true}}},
  {...common,name:"review",serviceBindings:{MOD:{name:"private",entrypoint:"Moderation"}},
    script:"export default {fetch(r,e){return e.MOD.fetch(r)}}"}
]}));
try {
  const active = await runtime.getWorker("on"), paused = await runtime.getWorker("off");
  const mod = await runtime.getWorker("review");
  const caps = async client=>(await client.fetch(origin+"/exchange.json")).json();
  const info = await caps(active);
  assert.equal(info.writeEnabled,true);
  assert.equal(info.submissionUrl,origin+"/exchange/cards");
  const auth = secret=>({Authorization:"Bearer "+secret});
  const send = (client,token,card)=>client.fetch(info.submissionUrl,{method:"POST",
    headers:{"CF-Connecting-IP":"192.0.2.8","Idempotency-Key":token,"Content-Type":"application/json"},
    body:JSON.stringify(card)});
  const pending = async ()=>(await mod.fetch("https://private.invalid/pending",{headers:auth(operator)})).json();
  assert.equal((await send(active,key(),{...example,rights:false})).status,422);
  assert.equal((await send(active,receipt,example)).status,202);
  assert.equal((await send(active,receipt,example)).status,202);
  assert.equal((await send(active,key(),example)).status,202);
  assert.equal((await send(active,receipt,{...example,title:"Changed"})).status,409);
  assert.equal((await pending()).length,1);
  assert.equal((await active.fetch(info.statusUrl,{headers:auth(key())})).status,404);
  assert.deepEqual(await (await active.fetch(info.eventsUrl)).json(),[]);
  const browser = await runtime.getWorker("browser");
  const child = spawn("python3",["tests/browser_launch.py"],{stdio:["pipe","pipe","inherit"]});
  const done = new Promise(resolve=>child.once("exit",resolve));
  for await (const line of createInterface({input:child.stdout})) {
    const {path,method,headers,body} = JSON.parse(line);
    assert.ok(["/exchange.json","/exchange/cards","/exchange/events","/exchange/status"].includes(path));
    if (headers.origin) {
      headers["X-Fixture-Origin"] = headers.origin;
      delete headers.origin;
    }
    const response = await browser.fetch(origin+path,{method,body,headers:{...headers,"CF-Connecting-IP":"192.0.2.9"}});
    child.stdin.write(JSON.stringify({status:response.status,body:await response.text()})+"\n");
  }
  assert.equal(await done,0);
  const rows = await pending();
  assert.equal(rows.length,2);
  assert.equal((await caps(paused)).writeEnabled,false);
  assert.equal((await send(paused,key(),{...example,title:"Closed"})).status,503);
  assert.equal((await pending()).length,2);
  for (const row of rows) {
    const decision = row.card.title===example.title ? {reject:true} : {rights:true,unique:true,safe:true};
    assert.equal((await mod.fetch("https://private.invalid/review",{method:"POST",
      headers:{...auth(operator),"Content-Type":"application/json"},
      body:JSON.stringify({id:row.id,...decision})})).status,200);
  }
  assert.deepEqual(await (await paused.fetch(info.statusUrl,{headers:auth(receipt)})).json(),{state:"rejected"});
  assert.deepEqual(await (await paused.fetch(info.eventsUrl)).json(),[{type:"admitted"}]);
  assert.equal(outbound,0);
  console.log("PASS isolated HTTP and browser, one queue, retry, review, rollback and privacy");
} finally { await runtime.dispose(); }
