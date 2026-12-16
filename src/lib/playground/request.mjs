import { basic } from "./credentials.mjs";
import { check, httpsUrl, InputError, LIMITS, MASK, METHODS, size } from "./shared.mjs";

const headerName = /^[!#$%&'*+.^_`|~\w-]+$/;
const blocked = /^(?:proxy-|sec-|(?:accept-charset|accept-encoding|access-control-request-headers|access-control-request-method|connection|content-length|cookie2?|date|dnt|expect|host|keep-alive|origin|referer|set-cookie|te|trailer|transfer-encoding|upgrade|user-agent|via|x-http-method|x-http-method-override|x-method-override)$)/i;
const hasBody = request => request.bodyType !== "none" && request.body !== "";

function parameterError(p,value) {
  const {schema:s} = p;
  if (value === undefined || value === "") return p.required ? "Fill in all required parameters." : "";
  if (s.enum && !s.enum.some(choice => String(choice) === value)) return "Choose one of the listed values.";
  if (s.type === "integer" && !/^(?:0|-?[1-9]\d*)$/.test(value)) return "Use a whole number without leading zeros.";
  if (s.type === "number" && (!/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?$/.test(value) || !Number.isFinite(+value)))
    return "Enter a valid number.";
  if (s.type === "boolean" && !["true","false"].includes(value)) return "Use true or false.";
  if (+value < s.minimum || +value > s.maximum) return "Enter a value within the specified range.";
  if (value.length > s.maxLength || value.length < s.minLength) return "Check the specified text length.";
  return "";
}

function authorize(request, query, headers, secret) {
  const {auth:a} = request;
  if (a.type === "none") return;
  if (a.type === "apiKey") {
    check(a.name.trim(), "Enter an API key name.");
    const list = a.in === "query" ? query : headers;
    check(!list.some(p => p.name.toLowerCase() === a.name.toLowerCase()), "Define this API key only once.");
    list.push({name:a.name,value:secret});
    return;
  }
  check(a.type !== "basic" || (a.username && !a.username.includes(":")), "Enter a basic auth username without a colon.");
  const value = a.type === "basic" ? "Basic " + (secret === MASK ? MASK : basic(a.username,secret)) : "Bearer " + secret;
  headers.push({name:"Authorization",value});
}

// Build the same URL, headers and body for preview, export and transport.
// Only the transport receives a resolved request and an actual credential.
export function compile(request, op, secret = MASK, t = s => s) {
  const {origin,path,method,body,source} = request;
  const errors = [];
  const result = {method, errors, url:"", headers:[], body:hasBody(request) ? body : undefined};
  const named = (name, message) => errors.push(name + " · " + t(message));
  try {
    check(METHODS.includes(method), "Select a supported HTTP method.");
    if (source !== "custom") {
      check(op && op.method === method && op.path === path && op.origin === origin,
        "Choose the matching operation or switch to a custom request.");
      if (source === "yople") check(request.auth.type === "none", "Yople uses public requests without authentication.");
    }
    const target = httpsUrl(origin);
    check(target.pathname === "/" && !target.search, "Enter the host in Origin and move the route to Path.");
    check(/^\/(?!\/)/.test(path) && !/[\\?#\s]/.test(path) && path.length <= 4096,
      "Use a path starting with a single slash and no query, spaces or fragment.");
    const query = request.query.slice();
    const headers = request.headers.slice();
    authorize(request,query,headers,secret);
    for (const p of op?.parameters ?? []) {
      const value = p.in === "path" ? request.pathParams[p.name] :
        p.in === "query" ? query.find(item => item.name === p.name)?.value :
        headers.find(item => item.name.toLowerCase() === p.name.toLowerCase())?.value;
      const message = parameterError(p,value);
      if (message) named(p.name,message);
    }
    const route = path.replace(/\{([^{}]+)\}/g, (_,name) => {
      const value = Object.hasOwn(request.pathParams,name) && request.pathParams[name];
      check(value, "Fill in all path parameters.");
      check(source !== "yople" || /^[a-z\d-]+$/i.test(value), "Use the exact catalog ID with letters, digits and hyphens.");
      return encodeURIComponent(value);
    });
    check(!/[{}]/.test(route) && !route.split("/").some(segment => /^\.{1,2}$/.test(segment.replace(/%2e/ig,"."))),
      "Use valid path placeholders and remove dot segments.");
    const url = httpsUrl(target.origin + route);
    for (const {name,value} of query) {
      check(name.trim(), "Enter a query parameter name.");
      if (source === "yople") {
        check(op.parameters.some(p => p.in === "query" && p.name === name), "Remove unknown Yople query parameters.");
        check(!url.searchParams.has(name), "Use each Yople query parameter only once.");
        if (!value && name !== "q") continue;
      }
      url.searchParams.append(name,value);
    }
    if (source === "yople") check(url.pathname.length <= 180 && url.search.length <= 1600, "Shorten this Yople path or query.");
    check(url.href.length <= 16_384, "Shorten the URL to 16 KiB or less.");
    result.url = url.href;
    const seen = new Set();
    for (const {name,value} of headers) {
      const lower = name.toLowerCase();
      check(headerName.test(name) && !blocked.test(name), "Remove invalid or browser-controlled headers.");
      check(!seen.has(lower), "Use each request header only once.");
      check(!/[^\t\x20-\x7e\x80-\xff]/.test(value), "Use single-line HTTP header values.");
      if (source === "yople") check(["accept","if-none-match"].includes(lower), "Yople accepts only Accept and If-None-Match headers.");
      seen.add(lower);
      result.headers.push({name,value:value.trim()});
    }
    check(!body || request.bodyType !== "none", "Select JSON or raw text for this body.");
    check(!hasBody(request) || !["GET","HEAD"].includes(method), "Remove the body from GET or HEAD requests.");
    check(!op?.bodyRequired || hasBody(request), "Enter the required request body.");
    check(size(body) <= LIMITS.bodyBytes, "Use a body up to 64 KiB.");
    if (hasBody(request)) {
      if (!seen.has("content-type")) result.headers.push({name:"Content-Type",value:request.bodyType === "json" ? "application/json" : "text/plain"});
      if (request.bodyType === "json") {
        try { JSON.parse(body); } catch { throw new InputError("Fix the JSON body or choose raw text."); }
      }
    }
  } catch (error) { errors.push(t(error instanceof InputError ? error.message : "Check the request URL and field values.")); }
  return result;
}
