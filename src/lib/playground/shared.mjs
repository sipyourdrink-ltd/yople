export const LIMITS = Object.freeze({
  specBytes: 512 * 1024, curlBytes: 64 * 1024, bodyBytes: 64 * 1024,
  responseBytes: 1024 * 1024, storageBytes: 1024 * 1024,
  operations: 128, fields: 64, saved: 25, history: 30, undo: 30, timeoutMs: 15_000
});
export const METHODS = Object.freeze(["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]);
export const MASK = "REPLACE_SECRET";
export const encoder = new TextEncoder();
export const size = value => encoder.encode(value).length;
export const object = value => value !== null && typeof value === "object" && !Array.isArray(value);
export const string = value => typeof value === "string";
export const isJson = mime => /^(?:application\/json|[^;/]+\/[^;]+\+json)(?:\s*;|$)/i.test(mime);

export class InputError extends Error {}
export function check(condition, message) {
  if (!condition) throw new InputError(message);
}

// Targets are public HTTPS origins. The browser still controls DNS, CORS and network access.
export function httpsUrl(input) {
  const message = "Use a public HTTPS URL without credentials or a fragment.";
  check(string(input) && /^https:\/\//i.test(input) && !/[\s\\#]/.test(input), message);
  let url;
  try { url = new URL(input); } catch { throw new InputError(message); }
  const host = url.hostname;
  check(!url.username && !url.password && !input.split("/")[2].includes("@") &&
    /^[a-z\d.-]+\.[a-z][a-z\d-]*$/i.test(host) &&
    !/(?:^|\.)(?:localhost|local|internal|home|lan|arpa)$/i.test(host), message);
  check(url.pathname !== "/__usage" || !["yople.org","docs.yople.org","api.yople.org"].includes(host), message);
  return url;
}

export function isSecretName(name) {
  const key = String(name).toLowerCase().replace(/[^a-z0-9]/g, "");
  return /(?:token|secret|password|passwd|passphrase|apikey|accesskey|privatekey|signature|credential|credentials|authorization|auth|cookie|session|sessionid|clientkey|authkey|securitykey|secretkey|subscriptionkey|apikeyid|passwordhash|passwordconfirmation|authorizationcode)$/.test(key)
    || ["key","pwd","sig","jwt","bearer","xkey","setcookie","codeverifier","apikeyheader"].includes(key);
}

export function boundedTree(value, visit = () => {}) {
  let count = 0;
  function walk(node, depth) {
    check(++count <= 50_000 && depth <= 48, "This document is too large or deeply nested.");
    if (node === null || typeof node !== "object") return;
    for (const [name, child] of Object.entries(node)) {
      visit(name, child);
      walk(child, depth + 1);
    }
  }
  walk(value, 0);
}

export const noAuth = () => ({type:"none", name:"X-API-Key", in:"header", username:""});
export function blankRequest() {
  return {source:"custom", operationId:"", method:"GET", origin:"", path:"/", pathParams:{},
    query:[], headers:[], body:"", bodyType:"none", auth:noAuth()};
}

const fields = Object.keys(blankRequest());
const authFields = Object.keys(noAuth());
const exactFields = (value, keys) => object(value) && Object.keys(value).length === keys.length &&
  keys.every(name => Object.hasOwn(value, name));
function pairs(list) {
  return Array.isArray(list) && list.length <= LIMITS.fields && list.every(entry =>
    exactFields(entry, ["name", "value"]) && string(entry.name) && string(entry.value));
}
export function isRequest(value) {
  return exactFields(value, fields) && ["custom", "yople", "imported"].includes(value.source) &&
    ["operationId","method","origin","path","body"].every(name => string(value[name])) &&
    ["none","json","raw"].includes(value.bodyType) && object(value.pathParams) &&
    Object.keys(value.pathParams).length <= LIMITS.fields && Object.values(value.pathParams).every(string) &&
    pairs(value.query) && pairs(value.headers) && exactFields(value.auth, authFields) &&
    ["none","bearer","basic","apiKey"].includes(value.auth.type) &&
    ["header","query"].includes(value.auth.in) && string(value.auth.name) && string(value.auth.username);
}
