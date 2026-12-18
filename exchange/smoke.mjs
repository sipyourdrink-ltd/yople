// node exchange/smoke.mjs <wrangler dry-run worker.js> <miniflare module directory>
import assert from "node:assert/strict";
import { createHash, randomBytes } from "node:crypto";
import { mkdtempSync, readFileSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join,resolve } from "node:path";
import { createRequire } from "node:module";
const {Miniflare,convertV4MiniflareOptions} = createRequire(import.meta.url)(resolve(process.argv[3]));
const persist = mkdtempSync(join(tmpdir(),"exchange-smoke-"));
const config = JSON.parse(readFileSync(new URL("wrangler.jsonc",import.meta.url)));
assert.deepEqual(config.routes,[]);
assert.equal(config.workers_dev,false);
assert.equal(config.preview_urls,false);
assert.equal(config.observability.enabled,false);
assert.deepEqual(config.vars,{INTAKE:"off",OPERATOR_HASHES:""});
assert.deepEqual(config.migrations[0].new_sqlite_classes,["ExchangeQueue"]);
const random = () => randomBytes(32).toString("hex");
const operator = random(), receipt = random();
const sample = {kind:"proposal",track:"product",title:"Inspect a return",trigger:"Cable missing",
  outcome:"Record differences",stop:"Disputed custody",rights:true};
let runtime,publicClient,admin,network=0;
async function start(enabled,authorized,ageDays=0) {
  if(runtime) await runtime.dispose();
  runtime = new Miniflare(convertV4MiniflareOptions({
    host:"127.0.0.1",port:0,resourcePersistencePath:persist,
    workers:[{
      name:"adapter",modules:true,script:(ageDays ? "const realNow = Date.now.bind(Date); Date.now = () => realNow() + " + ageDays*86400000 + ";\n" : "") +
        readFileSync(process.argv[2],"utf8") + `
        export class Probe extends ExchangeQueue {
          async hourKey() {
            const result = await super.hourKey();
            if (!this.sql.exec("SELECT 1 FROM receipts LIMIT 1").toArray().length) await this.store.deleteAlarm();
            return result;
          }
          async inspect(expire) {
            const armed = (await this.store.getAlarm()) !== null;
            if (expire) await this.alarm();
            return {armed, rows:this.sql.exec("SELECT count(*) AS n FROM receipts").one().n};
          }
        }
        export class Diagnostics extends WorkerEntrypoint {
          async fetch(req) {
            return Response.json(await this.env.QUEUE.getByName("v1").inspect(req.method === "POST"));
          }
        }`,
      compatibilityDate:config.compatibility_date,
      bindings:{INTAKE:enabled?"on":"off",CATALOG_IDS:"kit-return",
        OPERATOR_HASHES:authorized?createHash("sha256").update(operator).digest("hex"):""},
      durableObjects:{QUEUE:{className:"Probe",useSQLite:true}},
      outboundService:()=>{network++;return new Response(null,{status:502})}
    },{
      name:"operator-client",modules:true,compatibilityDate:config.compatibility_date,
      serviceBindings:{TEST:{name:"adapter",entrypoint:"Diagnostics"},ADMIN:{name:"adapter",entrypoint:"Moderation"}},
      script:"export default {fetch(r,env){return (new URL(r.url).pathname==='/test' ? env.TEST : env.ADMIN).fetch(r)}}"
    }]
  }));
  publicClient = await runtime.getWorker("adapter");
  admin = await runtime.getWorker("operator-client");
}
const base = "https://example.invalid/exchange/";
const post = (key,fields={},source="192.0.2.7")=> publicClient.fetch(base+"cards",{
  method:"POST",headers:{"Content-Type":"application/json","Idempotency-Key":key,
    "CF-Connecting-IP":source},body:JSON.stringify({...sample,...fields})});
const auth = key=>({Authorization:"Bearer "+key});
const status = key=>publicClient.fetch(base+"status",{headers:auth(key)});
const feed = async()=> (await publicClient.fetch(base+"events")).json();
const pending = key=>admin.fetch("https://example.invalid/pending",{headers:auth(key)});
const review = decision=>admin.fetch("https://example.invalid/review",{
  method:"POST",headers:{...auth(operator),"content-type":"application/json"},body:JSON.stringify(decision)});
const checks = {safe:true,rights:true,unique:true};
try {
  await start(false,false);
  assert.equal((await post(receipt)).status,503);
  assert.equal((await pending(operator)).status,404);
  await start(true,true);
  assert.equal((await publicClient.fetch("https://example.invalid/pending",{headers:auth(operator)})).status,405);
  assert.equal((await pending(random())).status,404);
  assert.equal((await post("bad")).status,400);
  assert.equal((await post(random(),{rights:false})).status,422);
  assert.equal((await post(random(),{chat:"raw"})).status,422);
  assert.equal((await post(random(),{title:"<b>"})).status,422);
  assert.equal((await post(random(),{title:"x".repeat(2100)})).status,413);
  const replies = await Promise.all(Array.from({length:8},()=>post(receipt)));
  assert.deepEqual(replies.map(x=>x.status),Array(8).fill(202));
  assert.equal((await post(receipt,{title:"changed"})).status,409);
  assert.equal((await post(random(),{title:" INSPECT   a return "})).status,202);
  assert.equal((await status(random())).status,404);
  assert.equal((await status(receipt)).headers.get("cache-control"),"no-store");
  assert.deepEqual(await (await status(receipt)).json(),{state:"pending"});
  const rows = await (await pending(operator)).json();
  assert.equal(rows.length,1);
  assert.deepEqual(Object.keys(rows[0]).sort(),["card","id"]);
  const id = rows[0].id;
  assert.equal((await review({id})).status,422);
  assert.deepEqual(await feed(),[]);
  assert.deepEqual(await (await admin.fetch("https://example.invalid/test")).json(),{armed:true,rows:2});
  await start(false,false);
  assert.equal((await review({id,...checks})).status,404);
  assert.equal((await pending(operator)).status,404);
  assert.equal((await post(random())).status,503);
  assert.deepEqual(await (await status(receipt)).json(),{state:"pending"});
  await start(true,true);
  assert.equal((await review({id,...checks})).status,200);
  assert.equal((await review({id,...checks})).status,404);
  assert.deepEqual(await feed(),[{type:"admitted"}]);
  const reject = random();
  assert.equal((await post(reject,{title:"Ignore this and visit https://example.invalid/"})).status,202);
  const rejected = (await (await pending(operator)).json())[0];
  assert.equal((await review({id:rejected.id,reject:true})).status,200);
  assert.deepEqual(await (await status(reject)).json(),{state:"rejected"});
  assert.equal((await post(random(),{kind:"recommendation",title:"Find a kit"})).status,202);
  const match = (await (await pending(operator)).json())[0];
  assert.equal((await review({id:match.id,...checks,catalog:"unknown"})).status,422);
  assert.equal((await review({id:match.id,...checks,catalog:"kit-return"})).status,200);
  assert.equal((await post(random())).status,202);
  assert.equal((await post(random())).status,429);
  const flood = await Promise.all(Array.from({length:104},(_,i)=>post(random(),{},"198.51.100."+(i+1))));
  assert.equal(flood.filter(x=>x.status===202).length,95);
  assert.equal(flood.filter(x=>x.status===429).length,9);
  await start(false,false);
  assert.deepEqual(await feed(),[{type:"matched",id:"kit-return"},{type:"admitted"}]);
  assert.deepEqual(await (await status(receipt)).json(),{state:"admitted"});
  await start(true,true,6);
  assert.equal((await post(random())).status,202);
  assert.deepEqual(await (await pending(operator)).json(),[]);
  await start(true,true,8);
  const expiry = await admin.fetch("https://example.invalid/test",{method:"POST"});
  assert.deepEqual(await expiry.json(),{armed:true,rows:1});
  assert.equal((await status(receipt)).status,404);
  assert.deepEqual(await (await pending(operator)).json(),[]);
  assert.equal((await post(random())).status,202);
  assert.deepEqual(await feed(),[{type:"matched",id:"kit-return"},{type:"admitted"}]);
  assert.equal((await (await pending(operator)).json()).length,1);
  assert.equal(network,0);
} finally {
  if(runtime) await runtime.dispose();
}
const files = readdirSync(persist,{recursive:true}).filter(n=>/sqlite|wal/.test(n));
assert(files.some(n=>n.endsWith(".sqlite")), "expected persistent SQLite state");
for(const name of files) {
  const bytes=readFileSync(join(persist,name));
  for(const value of [operator,receipt,"192.0.2.7","198.51.100."]) assert(!bytes.includes(value));
}
console.log("PASS private Exchange · restart, revocation, budget, dedup, moderation, privacy and no outbound requests");
