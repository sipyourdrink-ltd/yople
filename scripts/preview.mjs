// Local static preview using the same path mapping and content negotiation as production.
import http from "node:http";
import {readFile} from "node:fs/promises";
import {extname} from "node:path";
import worker from "../edge/site.mjs";
const base = new URL("../dist/",import.meta.url);
const origin = "https://sipyourdrink-ltd.github.io/yople/";
const mime = {".css":"text/css",".js":"text/javascript",".svg":"image/svg+xml",".woff2":"font/woff2",".png":"image/png",".html":"text/html;charset=utf-8",".json":"application/json",".jsonld":"application/ld+json",".txt":"text/plain",".xml":"application/xml"};
globalThis.fetch=async request=>{
  const source=String(request);
  if(!source.startsWith(origin)) throw Error("Unexpected origin");
  const file=new URL(source.slice(origin.length), base);
  if(!file.href.startsWith(base.href)) return new Response(null,{status:404});
  try { return new Response(await readFile(file),{headers:{"Content-Type":mime[extname(file.pathname)]||"application/octet-stream"}}); }
  catch {return new Response(null,{status:404});}
};
const preview = http.createServer(async(req,res)=>{
  try{
    const data=[];
    for await (const chunk of req) data.push(chunk);
    const r=await worker.fetch(new Request("https://yople.org"+req.url,{method:req.method,headers:req.headers,body:data.length?Buffer.concat(data):undefined}));
    const headers=Object.fromEntries(r.headers);
    if(headers.location) headers.location=headers.location.replace("https://yople.org/","/");
    res.writeHead(r.status,{...headers,"cache-control":"no-store"});
    res.end(Buffer.from(await r.arrayBuffer()));
  } catch {res.writeHead(400);res.end();}
});
preview.listen(Number(process.env.PORT || 4321),"127.0.0.1",()=>console.log("Preview http://127.0.0.1:" + preview.address().port));
