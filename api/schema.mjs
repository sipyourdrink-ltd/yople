import portableRecordSchema from "../static/schemas/record-v1.json" with {type:"json"};

export const collections = Object.freeze({
  workflows:"workflow", companies:"company", graphs:"graph", enterprises:"enterprise", roles:"role", sops:"sop"
});
const string = {type:"string"};
const number = {type:"integer"};
const kind = {enum:Object.values(collections), type:"string"};
const array = items => ({type:"array", items});
const object = properties => ({type:"object", required:Object.keys(properties), properties});
const ref = name => ({$ref:"#/components/schemas/"+name});
const param = (name,schema) => ({name,in:"query",schema});
export const maxOffset = 9999;
const filters = [param("q",{type:"string",maxLength:120}),param("limit",{type:"integer",default:10,minimum:1,maximum:25}),
  param("offset",{type:"integer",default:0,minimum:0,maximum:maxOffset})];
const id = [{name:"id",required:true,in:"path",description:"Exact catalog ID, including SOP capitalization",schema:string}];
const core = {id:string,kind,url:{type:"string",format:"uri"},sha256:string};
const record = {...core,data:{type:"object"}};
const schemas = {
  Summary:object({...core,title:string}),
  Record:object({...record,snapshot:string}),
  PortableRecord:portableRecordSchema,
  Bundle:object({...record,snapshot:string,related:array(object(record))}),
  List:object({items:array(ref("Summary")),total:number,limit:number,offset:number,
    next_offset:{type:["integer","null"]},snapshot:string}),
  Plan:object({id:string,inputs:array(string),local_draft_waves:array(array(string)),
    requires_review_or_waits:array(string),nodes:array({type:"object"}),snapshot:string}),
  Health:object({status:string,snapshot:string,records:number}),
  Service:object({name:string,snapshot:string,collections:array(string),docs:string,openapi:string}),
  Error:object({error:string})
};
function get(operationId,summary,parameters,type) {
  const content = {"application/json":{schema:ref(type)}};
  if(type === "Record") content["text/markdown"] = {schema:string};
  const problem = description => ({description,content:{"application/json":{schema:ref("Error")}}});
  return {get:{operationId,summary,parameters,responses:{
    200:{description:"Public catalog response",content},
    304:{description:"Validator matched a cacheable representation"},
    400:problem("Invalid query"),404:problem("Unknown record or route"),
    429:{...problem("Wait before retrying"),headers:{"Retry-After":{schema:string}}},
    503:problem("Temporarily unavailable")
  }}};
}
schemas.List.properties.fallback = {type:"string",enum:["without-ai","partial"]};
const paths = {
  "/v1":get("describeService","Read the service directory",[],"Service"),
  "/v1/health":get("checkHealth","Check the loaded snapshot",[],"Health"),
  "/v1/search":get("searchCatalog","Search public labels by all terms, then prefixes of 3+ characters. An unmatched AI qualifier can be omitted with fallback=without-ai. Long questions may return fallback=partial.",[...filters,param("kind",kind)],"List"),
  "/v1/graphs/{id}/plan":get("getGraphPlan","Inspect parallel drafts and required review stops",id,"Plan")
};
paths["/v1/export/{kind}/{id}"]=get("exportRecord","Download the complete portable Record v1. JSON, YAML and Markdown share the same snapshot and data. No execution.",
  [{name:"kind",required:true,in:"path",schema:kind},...id,
   {...param("format",{type:"string",enum:["json","yaml","md"]}),description:"Explicit format takes precedence over Accept. Otherwise negotiate Accept; default JSON."}],"PortableRecord");
paths["/v1/export/{kind}/{id}"].get.responses[200].content["application/yaml"]={schema:string};
paths["/v1/export/{kind}/{id}"].get.responses[200].content["text/markdown"]={schema:string};
paths["/v1/export/{kind}/{id}"].get.responses[406]={description:"No supported representation accepted",content:{"application/json":{schema:ref("Error")}}};
for(const [plural,singular] of Object.entries(collections)) {
  const name = singular[0].toUpperCase() + singular.slice(1);
  paths["/v1/"+plural] = get("list"+plural[0].toUpperCase()+plural.slice(1),"Browse "+plural,filters,"List");
  paths["/v1/"+plural+"/{id}"] = get("get"+name,"Read one "+singular,id,"Record");
  paths["/v1/"+plural+"/{id}/bundle"] = get("bundle"+name,"Read one "+singular+" with directly linked records",id,"Bundle");
}
export const spec = {
  openapi:"3.1.0",info:{title:"Yople public catalog",version:"1.1.0",
    description:"Free read-only reference data. No execution. Use only public keywords. Back off on HTTP 429."},
  servers:[{url:"https://api.yople.org"}],security:[],externalDocs:{url:"https://docs.yople.org/"},paths,components:{schemas}
};
