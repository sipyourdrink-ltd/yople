import { spec } from "../../../api/schema.mjs";
import { basic, maskJson, scrub } from "./credentials.mjs";
import { check, isJson, isSecretName, LIMITS, MASK, object } from "./shared.mjs";

export const transportOptions = {credentials:"omit",redirect:"error",referrerPolicy:"no-referrer",cache:"no-store",mode:"cors"};

// Enforce the cap on actual decoded stream bytes, even if Content-Length is
// absent, compressed or inaccurate. Never download a full oversized body first.
export async function readBounded(response, limit, signal) {
  let text = "", bytes = 0, truncated = false;
  if (!response.body) return {text, bytes, truncated};
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  const cancel = () => { reader.cancel().catch(() => {}); };
  signal.addEventListener("abort", cancel, {once:true});
  try {
    while (!signal.aborted) {
      const {value,done} = await reader.read();
      if (done) break;
      const chunk = value.subarray(0,limit - bytes);
      bytes += chunk.byteLength;
      text += decoder.decode(chunk,{stream:true});
      if (chunk.byteLength !== value.byteLength) {
        truncated = true;
        cancel();
        break;
      }
    }
    if (!truncated) text += decoder.decode();
    signal.throwIfAborted();
    return {text, bytes, truncated};
  } finally {
    signal.removeEventListener("abort",cancel);
    reader.releaseLock();
  }
}

export function retryTime(response, now) {
  if (![429,503].includes(response.status)) return 0;
  const value = response.headers.get("retry-after");
  if (value && /^\d+$/.test(value) && Number.isSafeInteger(now + Number(value) * 1000))
    return now + Number(value) * 1000;
  const date = value?.includes("GMT") ? Date.parse(value) : NaN;
  if (Number.isFinite(date)) return Math.max(date,now);
  return response.status === 429 ? now + 60_000 : 0;
}

// Check only the schema vocabulary used by the trusted public Yople service.
// A 200 with an unrelated or incomplete object must not be rendered as zero hits.
function matches(value, schema) {
  if (schema.$ref) return matches(value,spec.components.schemas[schema.$ref.split("/").pop()]);
  if (schema.enum && !schema.enum.includes(value)) return false;
  if (Array.isArray(schema.type)) return schema.type.some(type => matches(value,{type}));
  if (schema.type === "array") return Array.isArray(value) && value.every(item => matches(item,schema.items));
  if (schema.type === "object") return object(value) &&
    (schema.required ?? []).every(key => Object.hasOwn(value,key)) &&
    Object.entries(schema.properties ?? {}).every(([key,child]) => !Object.hasOwn(value,key) || matches(value[key],child));
  if (schema.type === "null") return value === null;
  if (schema.type === "integer") return Number.isSafeInteger(value);
  return typeof value === schema.type;
}

export async function receive(response, request, url, vault, signal, translate) {
  const contentType = response.headers.get("content-type") ?? "";
  const headers = [];
  if (request.auth.type === "basic") {
    vault.values.set("encoded", basic(request.auth.username,vault.values.get("auth")));
  }
  const clean = value => scrub(value,vault);
  response.headers.forEach((value,name) => {
    if (headers.length < LIMITS.fields) headers.push({name,value:isSecretName(name) ? MASK : clean(value.slice(0,8192))});
  });
  const body = await readBounded(response,LIMITS.responseBytes,signal);
  let text = clean(body.text), json = null, parseError = "";
  if (body.truncated) parseError = translate("This response is too large. Only the first 1 MiB is shown.");
  else if (request.method !== "HEAD" && ![204,205,304].includes(response.status)) {
    if (isJson(contentType)) {
      try {
        const value = JSON.parse(text);
        if (maskJson(value)) text = JSON.stringify(value);
        json = value;
      } catch { parseError = translate("The server returned invalid JSON."); }
    }
    if (request.source === "yople" && response.ok && !parseError) {
      const content = spec.paths[request.path].get.responses[200].content;
      const type = content[contentType.toLowerCase().split(";")[0].trim()];
      if (!type || !matches(isJson(contentType) ? json : text,type.schema)) {
        json = null;
        parseError = translate("The response does not match the expected Yople format.");
      }
    }
  }
  return {status:response.status,statusText:clean(response.statusText),ok:response.ok,headers,
    bytes:body.bytes,truncated:body.truncated,text,json,contentType:clean(contentType),parseError,url,request};
}

export async function download(url, fetchImpl, signal) {
  const message = "The OpenAPI document could not be downloaded. Check the URL and CORS permissions.";
  const response = await fetchImpl(url.href,{...transportOptions,signal});
  check(response.ok && !response.redirected,message);
  const {text,truncated} = await readBounded(response,LIMITS.specBytes,signal);
  check(!truncated, "Use an OpenAPI file up to 512 KiB.");
  return text;
}
