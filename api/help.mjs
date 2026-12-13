export const help = count => `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Public API · Yople</title><meta name="description" content="Search Yople with a public, read-only API. Try a graph, get its plan or download the supporting procedures.">
<link rel="canonical" href="https://api.yople.org/"><link rel="service-desc" type="application/json" href="/openapi.json">
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:0 5% 3em;max-width:1020px;background:#fffdf8;color:#28231f;font:17px/1.55 system-ui,sans-serif}header,nav,form,article{display:flex;gap:1em;align-items:center;flex-wrap:wrap}header{justify-content:space-between;padding:1.1em 0;border-bottom:1px solid #d8d1c6}a{color:#8d4326;text-underline-offset:.2em}header>a{font: bold 2em Georgia;text-decoration:none;color:inherit}span{color:#944022}h1,h2{font:normal clamp(2.4em,7vw,4.6em)/1.05 Georgia;letter-spacing:-.04em;margin:.25em 0}h2{font-size:1.8em;margin:1.2em 0 .45em}p{max-width:65ch}small{display:block;text-transform:uppercase;letter-spacing:.12em;color:#805135;font-size:.78em;margin-top:3em}form{gap:.5em;margin:1em 0 .5em}input,button{font:inherit;border:1px solid #b5ada4;border-radius:.35em;padding:.6em 1em}input{flex:1;min-width:9em}button{background:#8e4327;border-color:#8e4327;color:white;cursor:pointer}article{border-top:1px solid #d8d1c6;padding:.9em 0;justify-content:space-between;gap:.3em}code{font-size:.93em;overflow-wrap:anywhere}footer{border-top:1px solid #d8d1c6;margin-top:1.5em;font-size:.92em}nav{font-size:.94em}a:hover{text-decoration-thickness:2px}
</style></head>
<body><header><a href="https://yople.org/">Yople<span>.</span></a><nav><a href="https://docs.yople.org/api/">API guide</a><a href="/openapi.json">OpenAPI</a><a href="/v1">JSON index</a></nav></header>
<main><small>Public API · v1 · ${count} records</small>
<h1>Give your agent a plan<span>.</span></h1>
<p>Find a workflow, read the handoffs and see where a person needs to step in. Anyone can read the catalog without a key. Your agent runs the work locally.</p>
<form action="/v1/search" method="get"><label for="q">Search</label><input id="q" name="q" type="search" value="harvest" maxlength="120"><button>Get JSON →</button></form>
<p>Use public keywords only. <a href="https://yople.org/privacy">Privacy</a></p>
<h2>Follow a food donation</h2>
<article>Find the team <a href="/v1/search?q=harvest&amp;kind=graph"><code>/v1/search?q=harvest&amp;kind=graph</code></a></article>
<article>See what can run in parallel <a href="/v1/graphs/harvest-network/plan"><code>/v1/graphs/harvest-network/plan</code></a></article>
<article>Get roles, workflows and procedures <a href="/v1/graphs/harvest-network/bundle"><code>/v1/graphs/harvest-network/bundle</code></a></article>
<h2>Browse the library</h2>
<nav>${["workflows","roles","sops","graphs","companies","enterprises"].map(s=>'<a href="/v1/'+s+'">'+s+'</a>').join(" ")}</nav>
<p>Request <code>text/markdown</code> for a single record. Use <code>limit</code> up to 25 and follow <code>next_offset</code>. For the full set, <a href="https://yople.org/yople.zip">download the archive</a>.</p>
</main><footer><p>GET, HEAD and OPTIONS · About 60 requests per minute per IP at each edge location. On 429, wait for <code>Retry-After</code>. <a href="/v1/health">Check service</a> · <a href="https://yople.org/agents">Connect via MCP</a></p></footer></body></html>`;
