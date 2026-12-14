import { parseDocument } from "yaml";
import { catalog } from "./catalog.mjs";
import { blankRequest, check, httpsUrl, InputError, isJson, LIMITS, size, string } from "./shared.mjs";

export function parseSpec(text, base) {
  check(string(text) && size(text) <= LIMITS.specBytes, "Use an OpenAPI file up to 512 KiB.");
  let document;
  try {
    try { document = JSON.parse(text); }
    catch {
      const parsed = parseDocument(text,{prettyErrors:false, strict:true, uniqueKeys:true});
      if (parsed.errors.length || parsed.warnings.length) throw new Error();
      document = parsed.toJS({maxAliasCount:0});
    }
  } catch {
    throw new InputError("Check your JSON or YAML. Use one document with no YAML aliases or custom tags.");
  }
  return catalog(document,"imported",base);
}

// Literal POSIX-style words only. No interpolation, operators, environment
// lookups, shell, cURL process, filesystem reads or network calls.
function words(input) {
  const tokens = [];
  let word = "", quote = "", started = false;
  function finish() {
    if (started) tokens.push(word);
    check(tokens.length <= 256, "Use a shorter cURL command.");
    word = ""; started = false;
  }
  const message = "Paste one cURL command. Quote the URL and remove shell operators or expansions.";
  const source = input.trim().replaceAll("\r\n","\n");
  for (let i = 0; i < source.length; i++) {
    const ch = source[i];
    if (quote && ch === quote) { quote = ""; continue; }
    if (quote === "'") { word += ch; continue; }
    if (ch === "\\") {
      const next = source[++i];
      check(next !== undefined,message);
      if (next === "\n") continue;
      if (quote === '"' && !['"',"$", "`", "\\"].includes(next)) word += "\\";
      word += next; started = true; continue;
    }
    check(ch !== "$" && ch !== "`",message);
    if (quote === '"') { word += ch; continue; }
    if (ch === " " || ch === "\t") { finish(); continue; }
    check(!/[\n\r;&|<>()]/.test(ch),message);
    started = true;
    if (ch === "'" || ch === '"') quote = ch;
    else word += ch;
  }
  check(!quote, "Close the quotes in the cURL command.");
  finish();
  check(tokens.shift() === "curl", "Start the command with curl.");
  return tokens;
}

const options = new Map([
  ["--request","-X"],["--header","-H"],["--data","-d"],["--data-ascii","-d"],["--user","-u"],
  ["--get","-G"],["--head","-I"],["--disable","-q"],["--globoff","-g"]
]);

export function parseCurl(text) {
  check(string(text) && size(text) <= LIMITS.curlBytes && !text.includes("\0"),
    "Use a cURL command up to 64 KiB without null characters.");
  const tokens = words(text);
  const request = blankRequest();
  const data = [];
  let endpoint, method, secret, get = false, json = false;
  function setTarget(value) {
    check(!endpoint, "Use one URL per cURL command.");
    endpoint = httpsUrl(value);
  }
  for (let i = 0; i < tokens.length; i++) {
    const word = tokens[i];
    if (!word.startsWith("-")) { setTarget(word); continue; }
    const short = /^-[XHdu].+/.test(word);
    const equals = word.startsWith("--") ? word.indexOf("=") : -1;
    const flag = short ? word.slice(0,2) : equals > 0 ? word.slice(0,equals) : word;
    const option = options.get(flag) ?? flag;
    if (["-g","-q","-I","-G"].includes(option)) {
      check(equals < 0, "Remove the value after a cURL switch.");
      if (option === "-G") get = true;
      if (option === "-I") method = "HEAD";
      continue;
    }
    check(["-H","-X","-d","-u","--url","--data-raw","--data-binary","--json"].includes(option),
      "Unsupported cURL option. Use -X, -H, -u, -G, -I, --url, -d, --data-raw, --data-binary or --json.");
    const value = short ? word.slice(2) : equals > 0 ? word.slice(equals+1) : tokens[++i];
    check(value !== undefined, "Supply a value after each cURL option.");
    check(option === "--data-raw" || !value.startsWith("@"), "Paste literal values instead of file references.");
    if (option === "--url") setTarget(value);
    else if (option === "-X") method = value.toUpperCase();
    else if (option === "-H") {
      const pos = value.indexOf(":");
      check(pos > 0, "Use cURL headers in name and value pairs separated by a colon.");
      const name = value.slice(0,pos).trim(), header = value.slice(pos+1).trim();
      if (name.toLowerCase() === "authorization" && /^bearer\s+/i.test(header)) {
        check(secret === undefined, "Choose one authorization method.");
        request.auth.type = "bearer";
        secret = header.replace(/^bearer\s+/i,"");
      } else request.headers.push({name,value:header});
    } else if (option === "-u") {
      check(secret === undefined && value.indexOf(":") > 0, "Supply one user and password pair.");
      request.auth.type = "basic";
      request.auth.username = value.slice(0,value.indexOf(":"));
      secret = value.slice(value.indexOf(":")+1);
    } else {
      if (option === "--json") json = true;
      data.push(value);
    }
  }
  check(endpoint, "Include a public HTTPS URL.");
  request.origin = endpoint.origin;
  request.path = endpoint.pathname;
  const query = [...endpoint.searchParams];
  if (get) query.push(...new URLSearchParams(data.join("&")));
  request.query = query.map(([name,value]) => ({name,value}));
  const body = data.length && !get;
  request.method = method ?? (body ? "POST" : "GET");
  if (body) {
    request.body = data.join(json ? "" : "&");
    const find = key => request.headers.find(h => h.name.toLowerCase() === key);
    if (!find("content-type")) request.headers.push({name:"Content-Type",
      value:json ? "application/json" : "application/x-www-form-urlencoded"});
    if (json && !find("accept")) request.headers.push({name:"Accept",value:"application/json"});
    request.bodyType = isJson(find("content-type").value) ? "json" : "raw";
  }
  return {request,secret};
}
