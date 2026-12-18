// Synthetic, single-process model only. No listener, persistent storage or outbound I/O.
import { createHash } from "node:crypto";
import spec from "../../src/data/exchange.json" with {type:"json"};

const hash = text => createHash("sha256").update(text).digest("hex");
const hour = 3600000, day = 24 * hour;
const reply = (status, data = {}) => Response.json(data, {
  status, headers: {"cache-control":"no-store"}
});
const validKey = key => /^[a-f0-9]{64}$/.test(key ?? "");

function validate(card) {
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

export function model({now = Date.now, operators, catalog}) {
  const receipts = new Map(), events = [];
  let enabled = false;
  function expire(t) {
    for (const [key, row] of receipts) {
      if (t - row.at >= 7 * day) receipts.delete(key);
      else if (t - row.at >= hour) delete row.source;
    }
  }
  return {
    setEnabled(value) { enabled = value === true; },
    feed() { return structuredClone(events); },
    review(actor, key, decision) {
      expire(now());
      const row = receipts.get(hash(key));
      if (!operators.has(actor) || !row?.card || row.state !== "pending") return false;
      if (decision.reject === true) {
        row.state = "rejected";
        return true;
      }
      if (![decision.rights, decision.safe, decision.unique].every(v => v === true)) return false;
      const match = row.card.kind === "recommendation";
      if (match && !catalog.has(decision.id)) return false;
      events.push(match ? {type:"matched", id:decision.id} : {type:"admitted"});
      row.state = "admitted";
      return true;
    },
    async handle(request, source) {
      const {pathname, search} = new URL(request.url);
      if (search) return reply(400);
      if (pathname === "/exchange/status" && request.method === "GET") {
        expire(now());
        const key = /^Bearer ([a-f0-9]{64})$/.exec(request.headers.get("authorization"))?.[1];
        const row = key && receipts.get(hash(key));
        return row ? reply(200, {state:row.state}) : reply(404);
      }
      if (pathname !== "/exchange/cards" || request.method !== "POST") return reply(405);
      if (!enabled) return reply(503);
      if (request.headers.get("content-type") !== "application/json") return reply(415);
      const key = request.headers.get("idempotency-key");
      if (!validKey(key) || !validKey(source) || !request.body) return reply(400);
      let bytes = 0, card;
      const chunks = [];
      try {
        for await (const chunk of request.body) {
          bytes += chunk.length;
          if (bytes > spec.maxBytes) return reply(413);
          chunks.push(chunk);
        }
        card = JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(Buffer.concat(chunks)));
      } catch { return reply(400); }
      if (!validate(card)) return reply(422);
      // No suspension inside this admission section.
      if (!enabled) return reply(503);
      const t = now();
      expire(t);
      const token = hash(key);
      const fingerprint = hash(JSON.stringify(["title","trigger","outcome","stop"].map(
        field => card[field].normalize("NFKC").trim().toLowerCase().replace(/\s+/gu," "))));
      const digest = hash(JSON.stringify(spec.card.required.map(field => card[field])));
      const original = receipts.get(token);
      if (original) return reply(original.digest === digest ? 202 : 409);
      const rows = [...receipts.values()];
      if (rows.length >= 250 || rows.filter(r => t-r.at < day).length >= 100 ||
          rows.filter(r => r.source === source).length >= 5) return reply(429);
      const duplicate = rows.some(row => row.fingerprint === fingerprint && row.card);
      receipts.set(token, {at:t, source, fingerprint, digest,
        state:"pending", card:duplicate ? undefined : card});
      return reply(202);
    }
  };
}
