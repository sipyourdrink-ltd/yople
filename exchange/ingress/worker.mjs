// Detached from the reader. Only the default private entrypoint is reachable.
import spec from "../../src/data/exchange.json" with {type:"json"};

const origin = "https://yople.org";
const reply = (status, data = {}) => Response.json(data, {
  status, headers: {
    "Cache-Control":"private, no-store",
    "Referrer-Policy":"no-referrer",
    "X-Content-Type-Options":"nosniff",
    "X-Robots-Tag":"noindex, nofollow"
  }
});

async function readProposal(request) {
  if (request.headers.get("content-type") !== "application/json" ||
      request.headers.has("content-encoding")) return reply(415);
  if (!request.body) return reply(400);
  const bytes = new Uint8Array(spec.maxBytes);
  let offset = 0;
  try {
    for await (const chunk of request.body) {
      if (chunk.length > bytes.length-offset) return reply(413);
      bytes.set(chunk,offset);
      offset += chunk.length;
    }
    const data = JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes.subarray(0,offset)));
    if (data?.kind !== "proposal" || data.rights !== true ||
        !spec.card.properties.track.enum.includes(data.track) ||
        Object.keys(data).length !== spec.card.required.length) return reply(422);
    for (const key of ["title","trigger","outcome","stop"]) {
      const rule = spec.card.properties[key], value = data[key];
      if (typeof value !== "string" || !value.trim() || [...value].length > rule.maxLength ||
          !new RegExp(rule.pattern).test(value)) return reply(422);
    }
    return data;
  } catch { return reply(400); }
}

export default {
  async fetch(request, env) {
    try {
      const url = new URL(request.url);
      if (url.origin !== origin || url.search || url.hash || url.username || url.password) return reply(404);
      const headers = request.headers;
      if ((headers.has("origin") && headers.get("origin") !== origin) ||
          (headers.has("sec-fetch-site") && headers.get("sec-fetch-site") !== "same-origin") ||
          headers.has("cf-worker")) return reply(403);
      const route = request.method + " " + url.pathname;
      const service = env?.INTAKE_SERVICE;
      const enabled = env?.WRITE_ENABLED === "on" && typeof service?.fetch === "function";
      if (route === "GET /exchange.json") {
        if (!enabled) return reply(200,spec);
        const card = structuredClone(spec.card);
        card.properties.kind.enum = ["proposal"];
        return reply(200,{...spec,card,writeEnabled:true,submissionUrl:origin+"/exchange/cards",
          statusUrl:origin+"/exchange/status",eventsUrl:origin+"/exchange/events",
          receipt:"Generate 32 random bytes as lowercase hex before sending. Reuse Idempotency-Key on retry. Send the same key as Bearer only to status."});
      }
      if (route === "POST /exchange/cards") {
        // Fail before touching the request stream, credentials or service.
        if (!enabled) return reply(503);
        const source = headers.get("cf-connecting-ip");
        const key = headers.get("idempotency-key");
        if (!source || !/^[a-fA-F0-9:.]{2,45}$/.test(source) ||
            !/^[a-f0-9]{64}$/.test(key || "") || headers.has("authorization")) return reply(400);
        const proposal = await readProposal(request);
        if (proposal instanceof Response) return proposal;
        const result = await service.fetch("https://private.invalid/exchange/cards", {
          method:"POST", redirect:"manual", headers:{
            "Content-Type":"application/json","Idempotency-Key":key,"CF-Connecting-IP":source
          },body:JSON.stringify(proposal)
        });
        return reply([202,400,409,413,415,422,429,503].includes(result.status)?result.status:503);
      }
      if (route === "GET /exchange/status") {
        const auth = headers.get("authorization");
        if (!/^Bearer [a-f0-9]{64}$/.test(auth || "")) return reply(404);
        const result = await service.fetch("https://private.invalid/exchange/status", {
          redirect:"manual",headers:{Authorization:auth}
        });
        if (result.status !== 200) return reply(result.status===404?404:503);
        const {state} = await result.json();
        return ["pending","admitted","rejected"].includes(state)?reply(200,{state}):reply(503);
      }
      if (route === "GET /exchange/events") {
        const result = await service.fetch("https://private.invalid/exchange/events",{redirect:"manual"});
        if (result.status !== 200) return reply(503);
        const events = await result.json();
        if (!Array.isArray(events) || events.length>100 ||
            events.some(event=>event?.type!=="admitted")) return reply(503);
        return reply(200,events.map(()=>({type:"admitted"})));
      }
      return reply(404);
    } catch { return reply(503); }
  }
};
