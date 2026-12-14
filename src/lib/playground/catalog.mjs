import { spec } from "../../../api/schema.mjs";
import { blankRequest, boundedTree, check, httpsUrl, isJson, isSecretName, LIMITS,
  METHODS, noAuth, object, string } from "./shared.mjs";

// Follow JSON Pointers only where a field is actually needed. Never expand a document
// into a dereferenced graph, follow a URI or use inherited object properties.
function resolver(document) {
  function point(ref) {
    check(string(ref) && ref.startsWith("#/") && ref.length <= 1024,
      "Only local OpenAPI references are supported.");
    let node = document;
    for (const part of ref.slice(2).split("/")) {
      const key = part.replaceAll("~1", "/").replaceAll("~0", "~");
      check(node != null && Object.hasOwn(node, key), "An OpenAPI reference could not be resolved.");
      node = node[key];
    }
    return node;
  }
  function resolve(value) {
    for (let depth = 0; object(value) && Object.hasOwn(value, "$ref"); depth++) {
      check(depth < 12, "An OpenAPI reference is circular or too deep.");
      value = point(value.$ref);
    }
    return value;
  }
  boundedTree(document, (name, value) => {
    if (name === "$ref") resolve({$ref:value});
    check(name !== "$dynamicRef" && name !== "$recursiveRef", "Use ordinary local OpenAPI references.");
  });
  return resolve;
}

function parameter(input, resolve, auth) {
  const p = resolve(input);
  check(object(p) && string(p.name) && p.name.length > 0 && p.name.length <= 128 &&
    ["path","query","header"].includes(p.in), "Use named path, query or header parameters.");
  const schema = resolve(p.schema);
  check(object(schema) && ["string","integer","number","boolean"].includes(schema.type ?? "string")
    && !["oneOf","allOf","anyOf","items","properties"].some(key => Object.hasOwn(schema,key)) &&
    (!p.style || p.style === (p.in === "query" ? "form" : "simple")) && !p.allowReserved && !p.content,
  "Use scalar parameters with simple path/header or form query serialization.");
  check(p.in !== "path" || p.required === true, "OpenAPI path parameters must be required.");
  // Never adopt credentials from imported examples or defaults.
  const clean = {type:schema.type ?? "string"};
  for (const name of ["maxLength","minLength","minimum","maximum"]) {
    if (Number.isFinite(schema[name])) clean[name] = schema[name];
  }
  const credential = auth.type === "apiKey" && auth.in === p.in && auth.name.toLowerCase() === p.name.toLowerCase();
  if (!credential && !isSecretName(p.name)) {
    const scalar = item => ["string","number","boolean"].includes(typeof item) && String(item).length <= 2048;
    if (scalar(schema.default)) clean.default = schema.default;
    if (schema.enum) {
      check(Array.isArray(schema.enum) && schema.enum.length <= 128 && schema.enum.every(scalar),
        "Use a short list of scalar choices.");
      clean.enum = schema.enum;
    }
  }
  return {name:p.name, in:p.in, required:!!p.required, schema:clean,
    description:string(p.description) ? p.description.slice(0,512) : ""};
}

function security(schemes, requirements, resolve) {
  const auth = noAuth();
  if (!requirements?.length || requirements.some(item => object(item) && !Object.keys(item).length)) return auth;
  check(requirements.length === 1 && object(requirements[0]) && Object.keys(requirements[0]).length === 1,
    "Choose one authentication scheme in this specification.");
  const key = Object.keys(requirements[0])[0];
  const scheme = schemes && Object.hasOwn(schemes, key) && resolve(schemes[key]);
  if (scheme?.type === "apiKey" && ["header","query"].includes(scheme.in) && string(scheme.name))
    return {...auth,type:"apiKey",name:scheme.name,in:scheme.in};
  const type = String(scheme?.scheme).toLowerCase();
  check(scheme?.type === "http" && ["bearer","basic"].includes(type),
    "Supported authentication is HTTP bearer, basic or a header/query API key.");
  return {...auth,type};
}

function bodySettings(input, resolve) {
  if (!input) return {bodyType:"none", bodyRequired:false};
  const body = resolve(input);
  const types = Object.keys(body?.content ?? {});
  const contentType = types.find(isJson) ?? types.find(type => type.startsWith("text/") ||
    type === "application/x-www-form-urlencoded");
  check(contentType, "Use a JSON, text or URL-encoded request body.");
  return {bodyType:isJson(contentType) ? "json" : "raw", bodyRequired:!!body.required, contentType};
}

export function catalog(document, source = "imported", base) {
  check(object(document) && /^3\.[01]\.\d+$/.test(document.openapi) && object(document.paths),
    "Provide an OpenAPI 3.0 or 3.1 document with paths.");
  const resolve = resolver(document);
  const result = [];
  for (const [route, item] of Object.entries(document.paths)) {
    if (route.startsWith("x-")) continue;
    const pathItem = resolve(item);
    check(object(pathItem) && /^\/(?!\/)/.test(route) && !/[?#\\\s]/.test(route),
      "OpenAPI paths must begin with a single slash and have no query or fragment.");
    check(!pathItem.trace, "TRACE is unavailable in the browser.");
    for (const method of METHODS) {
      const op = pathItem[method.toLowerCase()];
      if (!op) continue;
      check(object(op) && result.length < LIMITS.operations, "Import up to 128 operations at a time.");
      const server = (op.servers ?? pathItem.servers ?? document.servers)?.[0]?.url ?? "/";
      check(string(server) && !/[{}?#]/.test(server), "Use a fixed server URL with no query or fragment.");
      const url = httpsUrl(base && server.startsWith("/") && !server.startsWith("//") ? base + server : server);
      const path = url.pathname.replace(/\/$/,"") + route;
      const auth = security(document.components?.securitySchemes, op.security ?? document.security, resolve);
      const params = new Map();
      for (const group of [pathItem.parameters ?? [], op.parameters ?? []]) {
        check(Array.isArray(group) && group.length <= LIMITS.fields, "Use at most 64 parameters per operation.");
        const seen = new Set();
        for (const input of group) {
          const p = parameter(input, resolve, auth);
          const label = p.in + ":" + (p.in === "header" ? p.name.toLowerCase() : p.name);
          check(!seen.has(label), "Remove duplicate OpenAPI parameters.");
          seen.add(label);
          params.set(label,p);
        }
      }
      const parameters = [...params.values()];
      check(parameters.length <= LIMITS.fields, "Use at most 64 parameters per operation.");
      const tokens = [...path.matchAll(/\{([^{}]+)\}/g)].map(match => match[1]);
      const names = parameters.filter(p => p.in === "path").map(p => p.name);
      check(tokens.every(name => names.includes(name)) && names.every(name => tokens.includes(name)),
        "Declare every path placeholder as a path parameter.");
      const success = Object.keys(op.responses ?? {}).find(status => /^2\d\d$/.test(status));
      const mediaTypes = Object.keys(resolve(op.responses?.[success])?.content ?? {}).slice(0,32);
      const id = source === "yople" ? op.operationId : "imported:" + method + ":" + url.origin + path;
      result.push({id, method, origin:url.origin, path, source, parameters, mediaTypes, auth,
        summary:String(op.summary ?? op.operationId ?? method + " " + route).slice(0,512),
        ...bodySettings(op.requestBody, resolve)});
    }
  }
  check(result.length, "Include at least one supported HTTP operation.");
  return result;
}

export const operations = catalog(spec,"yople");

export function makeRequest(op, overrides = {}) {
  const request = {...blankRequest(), source:op.source, operationId:op.id, method:op.method,
    origin:op.origin, path:op.path, bodyType:op.bodyType, auth:{...op.auth}};
  // Prefer the request MIME type if only one slot is free. A declared header
  // owns its slot even when optional and currently blank in the editor.
  const defaults = new Map();
  if (op.contentType) defaults.set("content-type",{name:"Content-Type",value:op.contentType});
  if (op.mediaTypes.includes("application/json")) defaults.set("accept",{name:"Accept",value:"application/json"});
  let headerCount = 0;
  for (const p of op.parameters) {
    const header = p.in === "header";
    const name = header ? p.name.toLowerCase() : p.name;
    const fallback = header ? defaults.get(name)?.value : undefined;
    if (header) {
      headerCount++;
      defaults.delete(name);
    }
    const value = String(p.schema.default ?? fallback ?? "");
    const isKey = op.auth.type === "apiKey" && p.in === op.auth.in &&
      name === (header ? op.auth.name.toLowerCase() : op.auth.name);
    if (p.in === "path") {
      request.pathParams = {...request.pathParams,[p.name]:value};
    } else if ((p.required || value) && !isKey) {
      request[p.in === "header" ? "headers" : "query"].push({name:p.name,value});
    }
  }
  for (const entry of defaults.values()) {
    if (headerCount >= LIMITS.fields) break;
    request.headers.push(entry);
    headerCount++;
  }
  return {...request,...overrides};
}

export function example(name = "search") {
  const id = {search:"searchCatalog", plan:"getGraphPlan", bundle:"bundleGraph"}[name];
  const op = operations.find(item => item.id === id);
  check(op, "Select search, plan or bundle.");
  if (name !== "search") return makeRequest(op,{pathParams:{id:"harvest-network"}});
  const values = {q:"harvest",kind:"graph",limit:"5",offset:"0"};
  return makeRequest(op,{query:Object.entries(values).map(([name,value]) => ({name,value}))});
}
