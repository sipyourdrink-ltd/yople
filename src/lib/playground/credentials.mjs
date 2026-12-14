import { boundedTree, check, encoder, isRequest, isSecretName, LIMITS, MASK, object, size } from "./shared.mjs";

// The vault belongs to one controller, one origin and one authentication binding.
// Values never enter a snapshot. Undo, restoration and origin changes discard it.
export const emptyVault = () => ({binding:"", values:new Map()});
const binding = r => JSON.stringify([r.origin,r.auth.type,r.auth.name,r.auth.in,r.auth.username]);
const absent = value => /^(?:REPLACE_SECRET|YOUR_[A-Z_]+|\{\{[^}]+\}\}|\$\{[^}]+\})$/.test(value);

function mapKeys(node, transform, path = []) {
  if (!object(node) && !Array.isArray(node)) return node;
  for (const [name,value] of Object.entries(node)) {
    const location = [...path,name];
    node[name] = isSecretName(name)
      ? transform(JSON.stringify(location),value)
      : mapKeys(value,transform,location);
  }
  return node;
}

function mapBody(body, transform) {
  if (!body) return "";
  let json;
  try { json = JSON.parse(body); } catch { /* Raw text, form data or an unfinished edit. */ }
  if (json !== undefined) {
    boundedTree(json);
    let changed = false;
    const mapped = mapKeys(json, (path,value) => {
      const result = transform("json:" + path, value);
      if (result !== value) changed = true;
      return result;
    });
    return changed ? JSON.stringify(mapped) : body;
  }
  if (body.includes("=") && !/^[\s]*[\[{]/.test(body)) {
    const form = new URLSearchParams(body);
    let changed = false;
    const output = new URLSearchParams();
    let index = 0;
    for (const [name,value] of form) {
      if (isSecretName(name)) {
        changed = true;
        output.append(name,transform("form:" + index + ":" + name,value));
      } else output.append(name,value);
      index++;
    }
    if (changed) return output.toString();
  }
  // Unknown free text cannot reliably be classified. Withhold obvious assignments as a whole.
  if (body === MASK || /(?:token|key|auth(?:orization)?|secret|password|passwd|signature|cookie|credential|session)["'\s]*[:=]/i.test(body))
    return transform("raw",body);
  return body;
}

function mapRequest(r, transform) {
  const occurrences = new Map();
  const pairs = (group, list) => list.map(({name,value}) => {
    const normalized = group === "header" ? name.toLowerCase() : name;
    const apiKey = r.auth.type === "apiKey" && r.auth.in === group &&
      (group === "header" ? r.auth.name.toLowerCase() : r.auth.name) === normalized;
    if (isSecretName(name) || apiKey) {
      const prefix = group === "header" && normalized === "authorization"
        ? value.match(/^(?:Basic|Bearer)\s+/i)?.[0] ?? "" : "";
      const key = JSON.stringify([group,normalized,prefix]);
      const index = occurrences.get(key) ?? 0;
      occurrences.set(key,index + 1);
      value = prefix + transform(key + index,value.slice(prefix.length));
    }
    return {name,value};
  });
  return {...r,auth:{...r.auth}, query:pairs("query",r.query), headers:pairs("header",r.headers),
    pathParams:mapKeys({...r.pathParams},transform), body:mapBody(r.body,transform)};
}

export function protect(input, previous = emptyVault(), authValue) {
  check(isRequest(input), "Use the displayed request structure and up to 64 fields per section.");
  check(size(input.body) <= LIMITS.bodyBytes && size(JSON.stringify(input)) <= 256 * 1024,
    "Use a request body up to 64 KiB and a request up to 256 KiB.");
  check(!/[?#@]/.test(input.origin) && !/[?#]/.test(input.path),
    "Use separate fields for the origin, path, query and authentication.");
  const vault = {binding:binding(input), values:new Map()};
  const old = previous.binding === vault.binding ? previous.values : new Map();
  const secret = authValue ?? old.get("auth");
  if (input.auth.type !== "none" && secret && !absent(secret)) {
    check(typeof secret === "string" && size(secret) <= LIMITS.bodyBytes, "Use a shorter credential.");
    vault.values.set("auth", secret);
  }
  let missing = false;
  const request = mapRequest(input,(slot,value) => {
    if (value === MASK) value = old.get(slot);
    if (value === undefined || value === "" || value === null ||
      (typeof value === "string" && absent(value))) missing = true;
    else vault.values.set(slot,value);
    check(vault.values.size <= LIMITS.fields, "Use at most 64 secret fields.");
    return MASK;
  });
  return {request, vault, missing};
}

export function reveal(request, vault) {
  check(vault.binding === binding(request), "Enter the credential for this origin.");
  return mapRequest(request,(slot,value) => {
    check(value === MASK && vault.values.has(slot), "Replace the masked secret or remove that field.");
    return vault.values.get(slot);
  });
}

export function basic(username,password) {
  const bytes = encoder.encode(username + ":" + password);
  let text = "";
  for (const byte of bytes) text += String.fromCharCode(byte);
  return btoa(text);
}

// Mask literal credential echoes in visible response data as well. Encoded,
// transformed and arbitrary free text still require review by the user.
export function scrub(value, vault) {
  if (!value) return value;
  for (const secret of vault.values.values()) {
    if (typeof secret !== "string" || !secret) continue;
    const encoded = new URLSearchParams([["",secret]]).toString().slice(1);
    for (const token of new Set([secret,encoded,encoded.replaceAll("+","%20"),JSON.stringify(secret).slice(1,-1)])) {
      if (!value.includes(token)) continue;
      if (value.length > LIMITS.responseBytes) return MASK;
      value = value.split(MASK).map(part => part.replaceAll(token,() => MASK)).join(MASK);
      if (value.length > LIMITS.responseBytes) return MASK;
    }
  }
  return value;
}

export function maskJson(json) {
  boundedTree(json);
  let changed = false;
  mapKeys(json,() => { changed = true; return MASK; });
  return changed;
}
