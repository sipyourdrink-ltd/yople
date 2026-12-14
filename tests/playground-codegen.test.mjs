import test from 'node:test';
import assert from 'node:assert/strict';
import {operations,makeRequest,example,createPlayground} from '../src/lib/playground/core.mjs';
import {yopleUrl} from '../src/lib/playground/yople-url.mjs';
import {compile} from '../src/lib/playground/request.mjs';
test('Orval URL helpers agree with the validated request model for every public operation',()=>{
 for(const op of operations){
  for(const id of ['harvest-network','SOP-OPS-02']){
   const request=makeRequest(op,{pathParams:{id}});
   const compiled=compile(request,op);assert.deepEqual(compiled.errors,[]);
   assert.equal(new URL(yopleUrl(op,request),request.origin).href,compiled.url,op.id);
  }
 }
 const op=operations.find(o=>o.id==='searchCatalog');
 const request=example('search');request.query=[{name:'q',value:'a+b & 中文'},{name:'kind',value:'graph'},{name:'limit',value:'5'},{name:'offset',value:'0'}];
 assert.equal(new URL(yopleUrl(op,request),request.origin).href,compile(request,op).url);
});
test('the selected UI request uses the generated helper and does not auto-send',async()=>{
 let generatedCalls=0,fetches=0;
 const pg=createPlayground({yopleUrl:(...args)=>{generatedCalls++;return yopleUrl(...args);},fetchImpl:async()=>{fetches++;return new Response(JSON.stringify({items:[],total:0,limit:5,offset:0,next_offset:null,snapshot:'fixture'}),{headers:{'content-type':'application/json'}});}});
 assert.equal(fetches,0);await pg.run();assert.equal(fetches,1);assert.equal(generatedCalls,1);assert.equal(pg.getSnapshot().response.status,200);
});
