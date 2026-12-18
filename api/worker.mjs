import { keywords } from "../shared/fields.mjs";
import { createSearch } from "../shared/search.mjs";
import { Router } from "itty-router";
import catalog from "../build/catalog.json";
import { collections, maxOffset, spec } from "./schema.mjs";
import { playground } from "./playground.mjs";
import { usageRequest, nativeUsage } from "../edge/usage.mjs";
import { portableEnvelope, portableMime, renderPortable } from "../shared/portable.mjs";

const { rows, snapshot } = catalog;
const index = new Map(rows.map(row => [row.kind + "/" + row.id, row]));
const searchCatalog = createSearch(rows.map(({data, ...meta}) => meta),
  rows.filter(r => r.kind === "workflow").map(r => ({id:r.id,sha256:r.sha256,scenarios:r.data.scenarios,keywords:keywords(r.data)})));
const service = { name:"Yople", snapshot, collections:Object.keys(collections),
  docs:"https://docs.yople.org/api/", openapi:"https://api.yople.org/openapi.json",
  search:"https://api.yople.org/v1/search?q=harvest&kind=graph", mcp:"https://yople.org/mcp",
  archive:"https://yople.org/yople.zip", read_only:true, requests_per_minute_per_ip_per_location:60 };
const allow = "GET, HEAD, OPTIONS";
const json = "application/json";
const html = "text/html";
const markdown = "text/markdown";
function prefers(req, type) {
  const accepted = (req.headers.get("Accept") ?? "").toLowerCase().split(",");
  const quality = mime => Math.max(0,...accepted.map(entry => {
    const [key,...params] = entry.trim().split(/\s*;\s*/);
    const q = Number(params.find(p => p.startsWith("q="))?.slice(2) ?? 1);
    return key === mime && q > 0 && q <= 1 ? q : 0;
  }));
  return quality(type) > quality(json);
}
function send(req, data, status=200, mime=json, extra={}, raw=false) {
  const headers = new Headers({
    "Content-Type": mime + "; charset=utf-8", "Vary":"Accept",
    "X-Content-Type-Options":"nosniff", "Referrer-Policy":"no-referrer",
    "Content-Security-Policy":"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
    "Access-Control-Allow-Origin":"*", "Access-Control-Allow-Methods":allow,
    "Access-Control-Allow-Headers":"Accept, If-None-Match",
    "Access-Control-Expose-Headers":"ETag, Retry-After, Link, X-Yople-Snapshot, X-Yople-Schema-Version, X-Yople-Record-SHA256, Content-Disposition",
    "X-Yople-Snapshot":snapshot, "Cache-Control":"no-store",
    "Link":'<https://api.yople.org/openapi.json>; rel="service-desc", <https://docs.yople.org/api/>; rel="service-doc"',
    ...extra
  });
  if(status === 200 && !headers.has("ETag") && !req.search && req.path !== "/v1/health") {
    const version = req.path === "/openapi.json" || mime === markdown ? "v2" : "v1";
    const tag = `W/"${snapshot}-${req.path}-${mime}-${version}"`;
    headers.set("ETag",tag);
    headers.set("Cache-Control","public, max-age=120, no-transform");
  }
  const tag=headers.get("ETag");
  if(status===200 && tag && (req.headers.get("If-None-Match") ?? "").split(/\s*,\s*/).some(t=>t===tag || t==="W/"+tag || t==="*")) status=304;
  const empty = req.head || status === 304 || status === 204;
  return new Response(empty ? null : mime === json && !raw ? JSON.stringify(data) : data, {status,headers});
}
const fail = (req,status,error,extra) => send(req,{error},status,json,extra);
const missing = req => fail(req,404,"Unknown route or record. Check the ID and collection in /v1/search.");
function exportFormat(req) {
  if(req.query.format!==undefined) return Object.hasOwn(portableMime,req.query.format) ? req.query.format : null;
  const entries=(req.headers.get("Accept") || "*/*").toLowerCase().split(",").map(entry=>{
    const [mime,...parameters]=entry.trim().split(/\s*;\s*/);
    const quality=Number(parameters.find(p=>p.startsWith("q="))?.slice(2) ?? 1);
    return {mime,quality:Number.isFinite(quality) && quality>=0 && quality<=1 ? quality : 0};
  });
  let chosen=null, best=0;
  for(const [format,mime] of Object.entries(portableMime)) {
    const ranges=[mime,mime.split("/")[0]+"/*","*/*"];
    const match=ranges.map(range=>entries.filter(e=>e.mime===range)).find(list=>list.length);
    const quality=match ? Math.max(...match.map(e=>e.quality)) : 0;
    if(quality>best) {best=quality; chosen=format;}
  }
  return chosen;
}
function page(req, fixedKind) {
  const {q="", kind=fixedKind, limit="10", offset="0"} = req.query;
  if ((kind !== undefined && !Object.values(collections).includes(kind)) ||
      q.length > 120 || !/^[1-9]\d?$/.test(limit) || +limit>25 ||
      !/^(0|[1-9]\d{0,3})$/.test(offset) || +offset>maxOffset)
    return fail(req,400,`Use a singular kind, q up to 120 characters, limit 1–25 and offset 0–${maxOffset}.`);
  const {rows:result, fallback} = searchCatalog(q, row => !kind || row.kind === kind);
  const end = +offset + +limit;
  return send(req,{items:result.slice(+offset,end),total:result.length,fallback,
    limit:+limit,offset:+offset,next_offset:end<result.length ? end : null,snapshot});
}
function record({kind,id,url,sha256,data}) {
  return {kind,id,url,sha256,data};
}
function related(row) {
  const found = new Set();
  function add(kind,id) {
    const entry = index.get(kind + "/" + id);
    if(entry && entry !== row) found.add(entry);
  }
  const {data} = row;
  for (const item of [...(data.nodes ?? []),...(data.stages ?? []),...(data.scenarios ?? [])]) {
    add("workflow",item.workflow);
    add("role",item.role);
    add("sop",item.sop);
  }
  for (const company of data.members ?? []) add("company",company);
  for (const role of data.participants ?? []) add("role",role);
  add("role",data.owner_role);
  add("role",data.reports_to);
  add("workflow",data.workflow);
  return Array.from(found,record);
}
function asMarkdown(row) {
  const {data,title,url} = row;
  const lines = ["# "+title,"[Source]("+url+")","Snapshot: `"+snapshot+"`"];
  if (data.body) lines.push(data.body);
  if(data.brief) lines.push("## Inputs",data.brief.inputs,"## Deliverable",data.brief.deliverable,
    "## Stop if",data.brief.blocked_if);
  if(data.case) lines.push("## Fictional case",data.case);
  if(data.mission) lines.push(data.mission,data.trigger,...(data.inputs ?? []),data.deliverable);
  for(const step of data.stages ?? data.nodes ?? []) {
    lines.push("## "+step.id+" · "+step.role,step.title,step.mode,step.instruction,
      "Depends on: "+(step.depends_on?.join(", ") || "no previous step"),
      step.output,step.acceptance,step.stop_if && "Stop if: "+step.stop_if,
      step.approval_gates?.length && "Review: "+step.approval_gates.join(", "));
  }
  for (const link of data.handoffs ?? []) lines.push(link.from+" → "+link.to,link.artifact,link.acceptance);
  return lines.filter(Boolean).join("\n\n")+"\n";
}
const router = Router();
router.get("/",r=>send(r,service))
  .get("/openapi.json",r=>send(r,spec))
  .get("/v1",r=>send(r,service))
  .get("/v1/health",r=>send(r,{status:"ok",snapshot,records:rows.length}))
  .get("/v1/search",r=>page(r))
  .get("/v1/export/:kind/:id",async r=>{
    const format=exportFormat(r);
    if(!format) return fail(r,r.query.format!==undefined ? 400 : 406,"Use format=json, yaml or md, or accept a supported media type.");
    const row=index.get(r.params.kind+"/"+r.params.id);
    if(!row) return missing(r);
    try {
      const body=renderPortable(portableEnvelope(row,row.data,catalog.portable),format);
      const bytes=new TextEncoder().encode(body);
      const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),b=>b.toString(16).padStart(2,"0")).join("");
      return send(r,body,200,portableMime[format],{
        "ETag":'"'+hash+'"',"Cache-Control":"public, max-age=120, no-transform",
        "X-Yople-Schema-Version":"1","X-Yople-Record-SHA256":row.sha256,
        "Content-Disposition":'attachment; filename="'+row.id+'.'+format+'"'
      },true);
    } catch {return fail(r,503,"Portable representation unavailable.");}
  })
  .get("/v1/graphs/:id/plan",r=>{
    const row = index.get("graph/"+r.params.id);
    if(!row) return missing(r);
    const {id,inputs,nodes,schedule} = row.data;
    return send(r,{id,inputs,nodes,...schedule,snapshot,url:row.url});
  });
for(const [plural,kind] of Object.entries(collections)) {
  const path = "/v1/"+plural;
  router.get(path,r=>page(r,kind))
    .get(path+"/:id",r=>{
      const row = index.get(kind+"/"+r.params.id);
      if(!row) return missing(r);
      return prefers(r,markdown) ? send(r,asMarkdown(row),200,markdown) : send(r,{...record(row),snapshot});
    })
    .get(path+"/:id/bundle",r=>{
      const row = index.get(kind+"/"+r.params.id);
      return row ? send(r,{...record(row),snapshot,related:related(row)}) : missing(r);
    });
}
router.all("*",missing);

export default {
  async fetch(request,env,ctx) {
    const url = new URL(request.url);
    if (url.pathname === "/__usage") return usageRequest(request,env,ctx,"https://api.yople.org");
    const path = url.pathname.replace(/\/$/,"") || "/";
    const r = {url:request.url,headers:request.headers,head:request.method==="HEAD",
      method:"GET",path,search:url.search};
    if(url.protocol !== "https:") return Response.redirect("https://api.yople.org"+url.pathname+url.search,308);
    if(!["GET","HEAD","OPTIONS"].includes(request.method)) return fail(r,405,"Read only.",{Allow:allow});
    const browser = await playground(request);
    if (browser) return browser;
    try {
      const key = request.headers.get("CF-Connecting-IP");
      if (!key) return fail(r,503,"Service unavailable.");
      if (!(await env.RATE.limit({key})).success) return fail(r,429,"Slow down.",{"Retry-After":"60"});
    } catch {
      return fail(r,503,"Service unavailable.",{"Retry-After":"60"});
    }
    if(request.method==="OPTIONS") return send(r,null,204,json,{Allow:allow,"Access-Control-Max-Age":"3600"});
    if(path.length>180 || url.search.length>1600) return fail(r,414,"Request too long.");
    if(!/^\/[A-Za-z0-9./-]*$/.test(path) || url.pathname.includes("//")) return missing(r);
    const parts = path.split("/");
    const allowed = path==="/v1/search" ? ["kind","q","limit","offset"] :
      parts.length===5 && parts[1]==="v1" && parts[2]==="export" ? ["format"] :
      parts.length===3 && parts[1]==="v1" && Object.hasOwn(collections,parts[2]) ? ["q","limit","offset"] : [];
    const seen = new Set();
    for(const key of url.searchParams.keys()) {
      if(!allowed.includes(key) || seen.has(key)) return fail(r,400,"Unknown or duplicate query parameter.");
      seen.add(key);
    }
    const response = await router.fetch(r);
    if (response.status === 200 && parts[1] === "v1" &&
        (["search","export"].includes(parts[2]) || Object.hasOwn(collections,parts[2])))
      nativeUsage(request,env,ctx);
    return response;
  }
};
