import test from 'node:test';
import assert from 'node:assert/strict';
import {playground,playgroundPolicy} from '../api/playground.mjs';
const req = (path='/',headers={Accept:'text/html'},method='GET') => new Request('https://api.yople.org'+path,{headers,method});
test('browser routes mirror only fixed Pages files, without caller data', async t=>{
 const calls=[];
 t.mock.method(globalThis,'fetch',async(url,init)=>{calls.push({url,init});return new Response('<!doctype html><title>API Playground</title>',{headers:{ETag:'"build-a"'}});});
 for(const [path,file] of [['/','playground.html'],['/ru/','ru/playground.html'],['/hi','hi/playground.html'],['/zh-hans/','zh-hans/playground.html'],['/_astro/Playground.a1.js','_astro/Playground.a1.js'],['/favicon.svg','favicon.svg']]){
  const r=await playground(req(path,{Accept:'text/html',Cookie:'private=never-forward',Authorization:'test-only',Referer:'https://example.test/private'}));
  assert.equal(r.status,200);assert.equal(calls.at(-1).url,'https://sipyourdrink-ltd.github.io/yople/'+file);
  assert.equal(calls.at(-1).init.headers,undefined);assert.equal(calls.at(-1).init.redirect,'manual');
  assert.equal(r.headers.get('Content-Security-Policy'),playgroundPolicy);
 }
 assert.match(playgroundPolicy,/connect-src https:/);
 assert.equal((await playground(req('/',{Accept:'text/html','If-None-Match':'W/"build-a"'}))).status,304);
 assert.equal((await playground(req('/',{Accept:'text/html'},'HEAD'))).body,null);
});
test('JSON API, unknown paths, imported URLs and mutating methods are never proxied',async t=>{
 let count=0;t.mock.method(globalThis,'fetch',async()=>{count++;throw Error('unexpected');});
 for(const r of [req('/',{Accept:'application/json'}),req('/v1/search'),req('/?url=https://example.test'),req('/https://example.test'),req('/_astro/a.json'),req('/_astro/x/secret.js'),req('/_astro/a..b.js'),req('/private.txt'),req('/',{Accept:'text/html'},'POST')]) assert.equal(await playground(r),null);
 assert.equal(count,0);
});
test('origin errors are bounded and do not produce cached success',async t=>{
 t.mock.method(globalThis,'fetch',async()=>new Response('',{status:404}));
 const missing=await playground(req());assert.equal(missing.status,503);assert.equal(missing.headers.get('Cache-Control'),'no-store');assert.equal(missing.headers.get('Retry-After'),'60');
 globalThis.fetch=async()=>{throw new Error('offline');};
 const offline=await playground(req());assert.equal(offline.status,503);assert.match(await offline.text(),/\/v1/);
});

test('API browser sitemap lists canonical locales without network calls',async t=>{
 t.mock.method(globalThis,'fetch',()=>{throw Error('No network for fixed sitemap');});
 const xml=await playground(req('/sitemap.xml'));assert.equal(xml.status,200);assert.match(xml.headers.get('Content-Type'),/application\/xml/);
 const text=await xml.text();
 assert.deepEqual([...text.matchAll(/<loc>([^<]*)<\/loc>/g)].map(match=>match[1]),[
  'https://api.yople.org/','https://api.yople.org/ru/','https://api.yople.org/zh-hans/','https://api.yople.org/hi/'
 ]);
 const robots=await playground(req('/robots.txt'));
 assert.equal(await robots.text(),'User-agent: *\nAllow: /\nDisallow: /v1/\nSitemap: https://api.yople.org/sitemap.xml\n');
});
