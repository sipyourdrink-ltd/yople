import { DurableObject, WorkerEntrypoint } from "cloudflare:workers";
import spec from "../src/data/exchange.json";

const hour = 3600000, day = 24 * hour;
const hex = bytes => Array.from(new Uint8Array(bytes), x => x.toString(16).padStart(2,"0")).join("");
const encode = text => new TextEncoder().encode(text);
const hash = async text => hex(await crypto.subtle.digest("SHA-256",encode(text)));
const keyOK = key => typeof key === "string" && /^[a-f0-9]{64}$/.test(key);
const reply = (status, data = {}) => Response.json(data, {
  status, headers: {"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff"}
});
const bearer = request => /^Bearer ([a-f0-9]{64})$/.exec(request.headers.get("Authorization"))?.[1];

function valid(card) {
  if (!card || typeof card !== "object" || Array.isArray(card) ||
      Object.keys(card).length !== spec.card.required.length) return false;
  return Object.entries(spec.card.properties).every(([field, rule]) => {
    const value = card[field];
    if (rule.enum) return rule.enum.includes(value);
    if ("const" in rule) return value === rule.const;
    return typeof value === "string" && value.trim() &&
      [...value].length <= rule.maxLength && new RegExp(rule.pattern).test(value);
  });
}

async function parse(request) {
  if (request.headers.get("content-type") !== "application/json") return reply(415);
  if (!request.body) return reply(400);
  const buffer = new Uint8Array(spec.maxBytes);
  let offset = 0;
  try {
    for await (const chunk of request.body) {
      if (chunk.length > buffer.length - offset) return reply(413);
      buffer.set(chunk,offset);
      offset += chunk.length;
    }
    return JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(buffer.subarray(0,offset)));
  } catch { return reply(400); }
}

// No public route. Only a trusted ingress may supply the Cloudflare source header.
// Moderation is deliberately unreachable through the HTTP adapter.
export default class Exchange extends WorkerEntrypoint {
  async fetch(request) {
    try {
      const {pathname,search} = new URL(request.url);
      if (search) return reply(400);
      const route = request.method + " " + pathname;
      const queue = this.env.QUEUE.getByName("v1");
      if (route === "GET /exchange/events") return reply(200,await queue.feed());
      if (route === "GET /exchange/status") {
        const key = bearer(request);
        const state = key && await queue.status(await hash(key));
        return state ? reply(200,{state}) : reply(404);
      }
      if (route !== "POST /exchange/cards") return reply(405);
      if (this.env.INTAKE !== "on") return reply(503);
      const source = request.headers.get("CF-Connecting-IP");
      const key = request.headers.get("Idempotency-Key");
      if (!source || !keyOK(key)) return reply(400);
      const card = await parse(request);
      if (card instanceof Response) return card;
      if (!valid(card)) return reply(422);
      const normalized = ["title","trigger","outcome","stop"].map(
        k => card[k].normalize("NFKC").trim().toLowerCase().replace(/\s+/gu," "));
      const [receipt,digest,fingerprint] = await Promise.all([
        hash(key),hash(JSON.stringify(spec.card.required.map(k=>card[k]))),
        hash(JSON.stringify(normalized))
      ]);
      const {salt,epoch} = await queue.hourKey();
      const hmac = await crypto.subtle.importKey("raw",encode(salt),
        {name:"HMAC",hash:"SHA-256"},false,["sign"]);
      const pseudonym = hex(await crypto.subtle.sign("HMAC",hmac,encode(source)));
      return reply(await queue.admit({receipt,digest,fingerprint,card,pseudonym,epoch}));
    } catch { return reply(503); }
  }
}

// Bind this entrypoint only to a private operator client. The issuer retains
// the random per-operator bearer. Removing its digest revokes the next call.
export class Moderation extends WorkerEntrypoint {
  async fetch(request) {
    try {
      const url = new URL(request.url);
      const token = bearer(request);
      if (!token || url.search) return reply(404);
      const actor = await hash(token);
      const queue = this.env.QUEUE.getByName("v1");
      if (request.method === "GET" && url.pathname === "/pending") {
        const rows = await queue.pending(actor);
        return rows ? reply(200,rows) : reply(404);
      }
      if (request.method !== "POST" || url.pathname !== "/review") return reply(404);
      const decision = await parse(request);
      if (decision instanceof Response) return decision;
      return reply(await queue.review(actor,decision));
    } catch { return reply(503); }
  }
}

export class ExchangeQueue extends DurableObject {
  constructor(ctx,env) {
    super(ctx,env);
    this.store = ctx.storage;
    this.sql = ctx.storage.sql;
    this.store.transactionSync(()=>{
      this.sql.exec(`CREATE TABLE IF NOT EXISTS receipts (
        receipt TEXT PRIMARY KEY, id TEXT UNIQUE NOT NULL, created INTEGER NOT NULL,
        digest TEXT NOT NULL, fingerprint TEXT NOT NULL, source TEXT, card TEXT,
        state TEXT NOT NULL DEFAULT 'pending')`);
      this.sql.exec("CREATE INDEX IF NOT EXISTS by_source ON receipts(source)");
      this.sql.exec("CREATE INDEX IF NOT EXISTS by_age ON receipts(created)");
      this.sql.exec("CREATE INDEX IF NOT EXISTS by_card ON receipts(fingerprint)");
      this.sql.exec("CREATE TABLE IF NOT EXISTS rotation (epoch INTEGER PRIMARY KEY, salt TEXT NOT NULL)");
      this.sql.exec("CREATE TABLE IF NOT EXISTS events (type TEXT NOT NULL, catalog TEXT)");
    });
  }
  allowed(actor) {
    return keyOK(actor) && (this.env.OPERATOR_HASHES || "").split(",").includes(actor);
  }
  cleanup(now) {
    this.sql.exec("DELETE FROM receipts WHERE created<=?",now-7*day);
    this.sql.exec("UPDATE receipts SET source=NULL WHERE created<=? AND source IS NOT NULL",now-hour);
    this.sql.exec("DELETE FROM rotation WHERE epoch<?",Math.floor(now/hour));
  }
  async alarm() {
    const now = Date.now();
    this.cleanup(now);
    if (this.sql.exec("SELECT 1 FROM receipts LIMIT 1").toArray().length)
      await this.store.setAlarm(now + hour);
  }
  async hourKey() {
    if (this.env.INTAKE !== "on") throw Error("Closed");
    const now = Date.now(), epoch = Math.floor(now/hour);
    if (await this.store.getAlarm() === null) await this.store.setAlarm((epoch+1)*hour);
    this.sql.exec("DELETE FROM rotation WHERE epoch<?",epoch);
    this.sql.exec("INSERT OR IGNORE INTO rotation VALUES (?,?)",epoch,hex(crypto.getRandomValues(new Uint8Array(32))));
    return this.sql.exec("SELECT epoch,salt FROM rotation WHERE epoch=?",epoch).one();
  }
  async admit({receipt,digest,fingerprint,card,pseudonym,epoch}) {
    const now = Date.now();
    if (this.env.INTAKE !== "on" || Math.floor(now/hour)!==epoch) return 503;
    const status = this.store.transactionSync(()=>{
      this.cleanup(now);
      const [previous] = this.sql.exec("SELECT digest FROM receipts WHERE receipt=?",receipt).toArray();
      if (previous) return previous.digest === digest ? 202 : 409;
      if (this.sql.exec("SELECT count(*) AS n FROM receipts WHERE source=?",pseudonym).one().n >= 5 ||
          this.sql.exec("SELECT count(*) AS n FROM receipts WHERE created>?",now-day).one().n >= 100 ||
          this.sql.exec("SELECT count(*) AS n FROM receipts").one().n >= 250) return 429;
      const duplicate = this.sql.exec("SELECT 1 FROM receipts WHERE fingerprint=? AND (card IS NOT NULL OR state<>'pending') LIMIT 1",fingerprint).toArray().length;
      this.sql.exec(`INSERT INTO receipts(receipt,id,created,digest,fingerprint,source,card)
        VALUES(?,?,?,?,?,?,?)`,receipt,crypto.randomUUID(),now,digest,fingerprint,pseudonym,
        duplicate ? null : JSON.stringify(card));
      return 202;
    });
    // The alarm seen by hourKey may have fired while the ingress computed
    // its HMAC. Queue this write in the same turn as the synchronous insert.
    if (status === 202) await this.store.setAlarm((epoch+1)*hour);
    return status;
  }
  status(receipt) {
    return this.sql.exec("SELECT state FROM receipts WHERE receipt=? AND created>?",receipt,Date.now()-7*day)
      .toArray()[0]?.state;
  }
  pending(actor) {
    if (!this.allowed(actor)) return null;
    return this.sql.exec("SELECT id,card FROM receipts WHERE state='pending' AND card IS NOT NULL AND created>? ORDER BY created LIMIT 20",Date.now()-7*day)
      .toArray().map(({id,card})=>({id,card:JSON.parse(card)}));
  }
  review(actor,d) {
    if (!this.allowed(actor)) return 404;
    if (typeof d?.id !== "string") return 400;
    return this.store.transactionSync(()=>{
      const [row] = this.sql.exec("SELECT card FROM receipts WHERE id=? AND state='pending' AND card IS NOT NULL AND created>?",d.id,Date.now()-7*day).toArray();
      if (!row) return 404;
      if (d.reject !== true) {
        if (![d.rights,d.safe,d.unique].every(v=>v===true)) return 422;
        const match = JSON.parse(row.card).kind === "recommendation";
        if (match && (typeof d.catalog !== "string" || !/^[a-z0-9-]{1,100}$/.test(d.catalog) ||
            !(this.env.CATALOG_IDS || "").split(",").includes(d.catalog))) return 422;
        this.sql.exec("INSERT INTO events VALUES(?,?)",match?"matched":"admitted",match?d.catalog:null);
        this.sql.exec("DELETE FROM events WHERE rowid NOT IN (SELECT rowid FROM events ORDER BY rowid DESC LIMIT 100)");
      }
      this.sql.exec("UPDATE receipts SET state=?,card=NULL WHERE id=?",d.reject===true?"rejected":"admitted",d.id);
      return 200;
    });
  }
  feed() {
    return this.sql.exec("SELECT type,catalog FROM events ORDER BY rowid DESC LIMIT 100")
      .toArray().map(({type,catalog})=>catalog?{type,id:catalog}:{type});
  }
}
