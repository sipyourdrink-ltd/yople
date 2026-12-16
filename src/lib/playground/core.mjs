import { example, makeRequest, operations } from "./catalog.mjs";
import { emptyVault, protect, reveal, scrub } from "./credentials.mjs";
import { parseCurl, parseSpec } from "./imports.mjs";
import { compile } from "./request.mjs";
import { blankRequest, check, httpsUrl, InputError, LIMITS } from "./shared.mjs";
import { snippet } from "./snippets.mjs";
import { persist, readStorage, standalone, storageWarning } from "./storage.mjs";
import { download, receive, retryTime, transportOptions } from "./transport.mjs";

export { example, makeRequest, operations } from "./catalog.mjs";
export { blankRequest, isRequest, isSecretName, LIMITS, METHODS } from "./shared.mjs";

const page = (request, offset) => [...request.query.filter(p => p.name !== "offset"),{name:"offset",value:String(offset)}];
const field = (request, name) => request.query.find(p => p.name === name)?.value;
const unchanged = (a,b) => JSON.stringify(a) === JSON.stringify(b);

export function createPlayground({
  storage, fetchImpl = (...args) => fetch(...args), timeoutMs = LIMITS.timeoutMs,
  translate = s => s, yopleUrl
} = {}) {
  const listeners = new Set(), cooldowns = new Map(), undo = [], redo = [];
  const t = translate;
  let active, preview, id = 0, backend;
  let {request, vault, missing} = protect(example());
  let state = {request, saved:[], history:[], imported:[], running:false, importing:false,
    error:"", warning:"", response:null};

  const currentOperation = r => r.source === "custom" ? undefined :
    (r.source === "yople" ? operations : state.imported).find(op => op.id === r.operationId);
  const currentFrame = () => ({request:state.request, saved:state.saved, imported:state.imported});
  const waitMessage = "Wait for the retry timer before trying again.";
  function retryAt(origin) {
    const until = cooldowns.get(origin);
    return until > Date.now() ? until : 0;
  }

  function publish(changes, write = false) {
    state = {...state,...changes};
    if (write && backend) {
      try { state.history = persist(backend,state); }
      catch { state.warning = t(storageWarning); backend = null; }
    }
    const r = state.request;
    preview = compile(r,currentOperation(r),undefined,t);
    const errors = preview.errors.slice();
    const hasSecret = vault.values.has("auth");
    if (r.auth.type !== "none" && !hasSecret) errors.push(t("Enter the credential for this origin."));
    if (missing) errors.push(t("Replace the masked secret or remove that field."));
    Object.assign(state,{url:preview.url, errors, hasSecret, hasSecrets:vault.values.size > 0,
      retryAt:retryAt(preview.url ? new URL(preview.url).origin : r.origin),
      canUndo:!!undo.length, canRedo:!!redo.length});
    for (const listener of listeners) listener();
    return true;
  }

  function fail(message) {
    publish({error:t(message)});
    return false;
  }
  function attempt(action) {
    try { return action(); }
    catch (error) { return fail(error instanceof InputError ? error.message : "Check the request or imported document."); }
  }
  function invalidate() {
    active?.abort();
    active = undefined;
  }
  function remember() {
    undo.push(currentFrame());
    if (undo.length > LIMITS.undo) undo.shift();
    redo.length = 0;
  }
  function change(input, {previous, secret, imported, record = true} = {}) {
    const next = protect(input,previous,secret);
    if (record && (imported || !unchanged(state.request,next.request))) remember();
    invalidate();
    vault = next.vault;
    missing = next.missing;
    return publish({request:next.request, imported:imported ?? state.imported, response:null,
      error:"", running:false, importing:false},true);
  }
  function patch(changes) {
    const before = state.request;
    const next = {...before,...changes};
    if (next.source === "yople" && next.operationId === before.operationId &&
      ["kind","limit","q"].some(name => field(next,name) !== field(before,name)) &&
      field(next,"offset") === field(before,"offset") && field(next,"offset") !== undefined)
      next.query = page(next,0);
    return change(next,{previous:vault});
  }
  function rewind(from,to) {
    if (!from.length) return false;
    to.push(currentFrame());
    const frame = from.pop();
    invalidate();
    ({vault,missing} = protect(frame.request));
    return publish({...frame, response:null, error:"", running:false, importing:false},true);
  }

  function hydrate(target) {
    try { backend = target ?? globalThis.window?.localStorage; }
    catch { return publish({warning:t(storageWarning)}); }
    if (!backend) return false;
    invalidate();
    undo.length = redo.length = 0;
    try {
      const loaded = readStorage(backend);
      if (!loaded) return publish({});
      ({vault,missing} = protect(loaded.request));
      return publish({...loaded, imported:[], response:null,error:"",running:false,importing:false},true);
    } catch {
      const initial = protect(example());
      vault = initial.vault; missing = false;
      return publish({request:initial.request, saved:[], history:[], imported:[], response:null,
        running:false, importing:false, error:"", warning:t("Saved data could not be read. Starting with an example.")});
    }
  }

  function entry(r,name,status = null,durationMs = null) {
    const at = Date.now();
    return {id:at + "-" + (++id),name:name.slice(0,128),request:r,at,status,durationMs};
  }
  function save(name) {
    check(typeof name === "string" && name.trim(), "Enter a name for the saved request.");
    remember();
    const saved = [entry(state.request,scrub(name.trim(),vault)),...state.saved].slice(0,LIMITS.saved);
    return publish({saved,error:""},true);
  }
  function remove(id) {
    if (state.saved.some(item => item.id === id)) {
      remember();
      return publish({saved:state.saved.filter(item => item.id !== id),error:""},true);
    }
    return publish({history:state.history.filter(item => item.id !== id),error:""},true);
  }
  function restore(id) {
    const item = [...state.saved,...state.history].find(item => item.id === id);
    check(item, "This request is no longer available.");
    return change(standalone(item.request,state.imported));
  }

  function importSpec(text,base) {
    const imported = parseSpec(text,base);
    return change(makeRequest(imported[0]),{imported});
  }
  function importCurl(text) {
    const {request,secret} = parseCurl(text);
    const [problem] = compile(request).errors;
    check(!problem,problem);
    return change(request,{secret});
  }

  // Only the two explicit user actions below can reach fetch. The identity
  // check also covers custom transports which resolve after aborting.
  async function network(target, importing, work, apply) {
    const {origin} = new URL(target);
    if (retryAt(origin)) return fail(waitMessage);
    invalidate();
    const controller = new AbortController();
    active = controller;
    const {signal} = controller;
    const timeout = setTimeout(() => controller.abort(),timeoutMs);
    const aborted = new Promise((_,reject) => {
      signal.addEventListener("abort",() => reject(signal.reason),{once:true});
    });
    // Observe the headers before either consumer reads (or rejects) the body.
    async function send(url, options) {
      const response = await fetchImpl(url,options);
      signal.throwIfAborted();
      const now = Date.now();
      for (const [key,expiry] of cooldowns) if (expiry <= now) cooldowns.delete(key);
      const until = response.redirected ? 0 : retryTime(response,now);
      if (until > now) {
        cooldowns.set(origin,until);
        if (importing) {
          response.body?.cancel().catch(() => {});
          throw new InputError(waitMessage);
        }
      }
      return response;
    }
    publish({running:!importing, importing, error:"", response:importing ? state.response : null});
    try {
      const result = await Promise.race([work(signal,send),aborted]);
      if (active !== controller || signal.aborted) return false;
      return apply(result);
    } catch (error) {
      if (active !== controller) return false;
      const message = signal.aborted ? "Request timed out. Try again when ready." :
        error instanceof InputError ? error.message : importing
          ? "The OpenAPI document could not be downloaded. Check the URL and CORS permissions."
          : "Request failed. Check the network, CORS permissions and redirects.";
      publish({error:t(message),running:false,importing:false});
      return false;
    } finally {
      clearTimeout(timeout);
      if (active === controller) active = undefined;
    }
  }

  function run(expectedSnapshot, onPublicRun) {
    const {request:r,errors,url} = state;
    if (errors.length) { publish({error:errors[0]}); return false; }
    const op = currentOperation(r);
    const credentials = {binding:vault.binding,values:new Map(vault.values)};
    const wire = compile(reveal(r,credentials),op,credentials.values.get("auth"));
    check(!wire.errors.length,wire.errors[0]);
    if (r.source === "yople" && yopleUrl) {
      const generated = new URL(yopleUrl(op,r),r.origin);
      check(generated.href === wire.url,"The URL generator disagrees with this request. Check the fields.");
      wire.url = generated.href;
    }
    const start = performance.now();
    return network(wire.url,false,async (signal,send) => {
      const response = await send(wire.url,{...transportOptions,method:r.method,signal,
        headers:wire.headers.map(({name,value}) => [name,value]),body:wire.body});
      check(!response.redirected, "Request failed. Check the network, CORS permissions and redirects.");
      const data = await receive(response,r,url,credentials,signal,t);
      return {...data,durationMs:Math.round(performance.now()-start)};
    },response => {
      const item = entry(r,r.method + " " + r.path,response.status,response.durationMs);
      const history = [item,...state.history].slice(0,LIMITS.history);
      if (expectedSnapshot && response.ok && response.json && response.json.snapshot !== expectedSnapshot) {
        patch({query:page(r,0)});
        return publish({history,error:t("The catalog changed. Restart at the first page.")},true);
      }
      const done = publish({running:false,response,history},true);
      // Only a direct Run supplies the callback. It receives no request or result data.
      if (onPublicRun && r.source === "yople" && op?.origin === "https://api.yople.org" &&
          !["/v1","/v1/health"].includes(op.path) && response.status === 200 && !response.parseError)
        void Promise.resolve().then(() => onPublicRun()).catch(() => {});
      return done;
    });
  }

  function nextPage() {
    const {request:r,response} = state;
    const next = response?.json?.next_offset;
    if (r.source !== "yople" || !response?.ok || !Number.isInteger(next) || next <= response.json.offset) return false;
    patch({query:page(r,next)});
    return run(response.json.snapshot);
  }

  publish({});
  if (storage) hydrate(storage);
  return {
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
    getSnapshot:() => state, hydrate,
    replace:r => attempt(() => change(r)),
    patch:values => attempt(() => patch(values)),
    setSecret:value => attempt(() => change(state.request,{previous:vault,secret:value,record:false})),
    clearSecrets:() => change(state.request,{record:false}),
    clear:() => change(blankRequest()),
    clearError:() => publish({error:""}),
    undo:() => rewind(undo,redo),
    redo:() => rewind(redo,undo),
    save:name => attempt(() => save(name)),
    remove, restore:id => attempt(() => restore(id)),
    clearHistory:() => publish({history:[]},true),
    run:async onPublicRun => attempt(() => run(undefined,onPublicRun)),
    nextPage:async () => attempt(nextPage),
    cancel() {
      if (!active) return false;
      invalidate();
      return publish({running:false,importing:false,error:t("Request cancelled.")});
    },
    importCurl:text => attempt(() => importCurl(text)),
    importSpec:text => attempt(() => importSpec(text)),
    importUrl:async input => attempt(() => {
      const url = httpsUrl(input);
      return network(url,true,(signal,send) => download(url,send,signal),text => importSpec(text,url.origin));
    }),
    code:language => preview.errors.length ? "" : snippet(language,preview)
  };
}
