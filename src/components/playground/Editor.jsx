import { Search, Trash2 } from "lucide-react";
import { isRequest, isSecretName, LIMITS, METHODS } from "../../lib/playground/core.mjs";
import { httpsUrl, isJson, size } from "../../lib/playground/shared.mjs";
import { Button, Field, Input, useLabels } from "./controls.jsx";

export function upsert(list, name, value, ignoreCase = false) {
  const index = list.findIndex(p => ignoreCase ? p.name.toLowerCase() === name.toLowerCase() : p.name === name);
  if (index === -1) return value ? [...list, { name, value }] : list;
  if (!value) return list.filter((_, i) => i !== index);
  return list.map((p, i) => i === index ? { ...p, value } : p);
}

const contentType = request => request.headers.find(h => h.name.toLowerCase() === "content-type")?.value.trim();

export function mismatchedBodyType(request) {
  const type = contentType(request);
  return request.bodyType !== "none" && type !== undefined && (!type || isJson(type) !== (request.bodyType === "json"));
}

// Only adapt the two standard defaults. Preserve the user's explicit media
// types, including vendor +json types, and let them correct any conflict.
function syncBodyType(previous, next) {
  const type = contentType(previous);
  if (next.bodyType === previous.bodyType || type !== contentType(next) ||
      !/^(?:application\/json|text\/plain)(?:\s*;|$)/i.test(type ?? "")) return next;
  const target = { json: "application/json", raw: "text/plain", none: "" }[next.bodyType];
  const value = target && type.replace(/^[^;]+/, target);
  return { ...next, headers: upsert(next.headers, "Content-Type", value, true) };
}

export function commitBody(pg, request, value, setDraft) {
  const ok = pg.patch({ body: value });
  setDraft(ok ? null : { request, mode: "body", text: value, valid: false, reason: pg.getSnapshot().error });
  return ok;
}

function Secret({ id, set, onChange, ...props }) {
  const t = useLabels();
  // The text a user types lives only in the masked DOM input and the
  // origin-bound vault. Never feed a secret back to React as a value prop.
  return <Input id={id} type="password" autoComplete="new-password" {...props}
    placeholder={set ? t.secretSet : ""} onBlur={e => { e.currentTarget.value = ""; }}
    onChange={e => onChange(e.currentTarget.value)} />;
}

function Parameter({ pg, state, param, id }) {
  const t = useLabels();
  const { request, errors } = state;
  const { name, schema, required } = param;
  const path = param.in === "path";
  const header = param.in === "header";
  const list = header ? "headers" : "query";
  const row = request[list].find(p => header ? p.name.toLowerCase() === name.toLowerCase() : p.name === name);
  const value = path ? (Object.hasOwn(request.pathParams, name) ? request.pathParams[name] : "") : row?.value ?? "";
  const options = schema.enum ?? (schema.type === "boolean" ? ["true", "false"] : null);
  const error = errors.find(msg => msg.startsWith(name + " · "));
  const builtin = request.source === "yople";
  const numeric = ["integer", "number"].includes(schema.type);
  const limits = [
    schema.minimum != null && "≥ " + schema.minimum, schema.maximum != null && "≤ " + schema.maximum,
    schema.minLength != null && "≥ " + schema.minLength, schema.maxLength != null && "≤ " + schema.maxLength
  ].filter(Boolean);
  const hint = builtin ? name === "id" ? t.idHelp : "" :
    [param.in, schema.type, required && t.required, ...limits, param.description].filter(Boolean).join(" · ");
  const help = error ? [error, ...limits].join(" · ") : hint;
  function change(next) {
    if (path) pg.patch({ pathParams: { ...request.pathParams, [name]: next } });
    else pg.patch({ [list]: upsert(request[list], name, next, header) });
  }
  const attrs = { id, name, value, required: !!required,
    "aria-invalid": !!error, "aria-describedby": hint || error ? id + "-hint" : undefined,
    onChange: e => change(e.currentTarget.value) };
  const label = builtin ? name === "q" ? t.query : t[name] : name;
  return <Field id={id} label={label} hint={help} wide={path && builtin}>
    {isSecretName(name) ?
      <Secret id={id} set={state.hasSecrets && !!value} onChange={change} required={!!required} /> :
      options ? <select {...attrs}>
        <option value="" disabled={!!required}>{builtin && name === "kind" ? t.any : required ? "—" : t.omit}</option>
        {options.map((option, i) => <option key={i} value={String(option)}>{String(option)}</option>)}
      </select> :
      <div className="pg-control">
        {builtin && name === "q" && <Search size={17} />}
        <Input {...attrs} inputMode={numeric ? schema.type === "integer" ? "numeric" : "decimal" : "text"}
          placeholder={schema.default == null ? "" : String(schema.default)}
          min={schema.minimum} max={schema.maximum} />
      </div>}
  </Field>;
}

function Pairs({ pg, request, group, declared, title, hasSecrets }) {
  const t = useLabels();
  const rows = request[group];
  const header = group === "headers";
  const normalized = value => header ? value.toLowerCase() : value;
  const names = new Set(declared.map(p => normalized(p.name)));
  function edit(index, part) {
    pg.patch({ [group]: rows.map((p, i) => i === index ? { ...p, ...part } : p) });
  }
  return <fieldset className="pg-pairs-editor">
    <legend>{title}</legend>
    {rows.map(({ name, value }, i) => {
      if (names.has(normalized(name))) return null;
      const secret = isSecretName(name) || (request.auth.type === "apiKey" &&
        request.auth.in === (header ? "header" : "query") && normalized(name) === normalized(request.auth.name));
      const valueLabel = `${title} · ${t.value} ${i + 1}`;
      return <div className="pg-pair" key={i}>
        <Input aria-label={`${title} · ${t.name} ${i + 1}`} value={name} placeholder={t.name}
          onChange={e => edit(i, { name: e.currentTarget.value })} />
        {secret ? <Secret aria-label={valueLabel} set={hasSecrets && !!value}
            onChange={next => edit(i, { value: next })} />
          : <Input aria-label={valueLabel} value={value} placeholder={t.value}
            onChange={e => edit(i, { value: e.currentTarget.value })} />}
        <Button size="small" aria-label={`${t.remove} ${title} ${i + 1}`}
          onClick={() => pg.patch({ [group]: rows.filter((_, index) => i !== index) })}>
          <Trash2 size={16} />
        </Button>
      </div>;
    })}
    <Button size="small" variant="outline" disabled={rows.length >= LIMITS.fields}
      onClick={() => pg.patch({ [group]: [...rows, { name: "", value: "" }] })}>+ {t.add} · {title}</Button>
  </fieldset>;
}

function Auth({ pg, state }) {
  const t = useLabels();
  const { request, hasSecret } = state;
  const { auth } = request;
  const set = patch => pg.patch({ auth: { ...auth, ...patch } });
  return <>
    <div className="pg-fields">
      <Field id="pg-auth" label={t.auth}>
        <select id="pg-auth" value={auth.type} onChange={e => set({ type: e.currentTarget.value })}>
          <option value="none">{t.none}</option><option value="bearer">Bearer</option>
          <option value="basic">Basic</option><option value="apiKey">{t.apiKey}</option>
        </select>
      </Field>
      {auth.type === "basic" && <Field id="pg-user" label={t.username}>
        <Input id="pg-user" value={auth.username} onChange={e => set({ username: e.currentTarget.value })} />
      </Field>}
      {auth.type === "apiKey" && <>
        <Field id="pg-auth-name" label={t.name}>
          <Input id="pg-auth-name" value={auth.name} onChange={e => set({ name: e.currentTarget.value })} />
        </Field>
        <Field id="pg-auth-in" label={t.sendIn}>
          <select id="pg-auth-in" value={auth.in} onChange={e => set({ in: e.currentTarget.value })}>
            <option value="header">{t.header}</option><option value="query">{t.query}</option>
          </select>
        </Field>
      </>}
      {auth.type !== "none" && <Field id="pg-secret" label={t.secret}>
        <Secret id="pg-secret" key={[request.origin, auth.type, auth.name, auth.in, auth.username].join("/")}
          set={hasSecret} onChange={value => pg.setSecret(value)} />
      </Field>}
    </div>
    <p className="pg-note">{t.secrets}</p>
  </>;
}

function CustomTarget({ pg, request, draft, setDraft }) {
  const t = useLabels();
  const fields = draft?.fields ?? { origin: request.origin, path: request.path };
  function edit(key, value) {
    // Keep both parts local until the complete destination is valid. A
    // rejected edit must never silently leave the previous host runnable.
    const next = { ...fields, [key]: value };
    const issues = {};
    try {
      const url = httpsUrl(next.origin);
      if (url.pathname !== "/" || next.origin.includes("?")) issues.origin = t.originIssue;
    } catch { issues.origin = t.originIssue; }
    if (!/^\/(?!\/)/.test(next.path) || /[\\?#\s]/.test(next.path) || next.path.length > 4096) {
      issues.path = t.pathIssue;
    }
    if (!issues.origin && !issues.path) {
      if (pg.patch(next)) return setDraft(null);
      issues[key] = pg.getSnapshot().error;
    }
    setDraft({ mode: "target", fields: next, request, issues, valid: false, reason: t.targetPending });
  }
  const issue = key => ({
    "aria-invalid": !!draft?.issues[key],
    "aria-describedby": draft?.issues[key] ? "pg-" + key + "-hint" : undefined
  });
  return <div className="pg-fields">
    <Field id="pg-method" label={t.method}>
      <select id="pg-method" value={request.method} onChange={e => {
        const method = e.currentTarget.value;
        pg.patch(["GET", "HEAD"].includes(method) ? { method, bodyType: "none", body: "" } : { method });
      }}>
        {METHODS.map(method => <option key={method}>{method}</option>)}
      </select>
    </Field>
    <Field id="pg-origin" label={t.origin} hint={draft?.issues.origin}>
      <Input id="pg-origin" type="url" placeholder="https://api.example.org" value={fields.origin}
        {...issue("origin")} onChange={e => edit("origin", e.currentTarget.value)} />
    </Field>
    <Field id="pg-path" label={t.path} hint={draft?.issues.path} wide>
      <Input id="pg-path" value={fields.path} {...issue("path")} onChange={e => edit("path", e.currentTarget.value)} />
    </Field>
  </div>;
}

function Body({ pg, request, required, draft, setDraft, disabled }) {
  const t = useLabels();
  function edit(value) {
    // Keep an incomplete document out of the vault and storage until it
    // can be classified and redacted as a whole. Raw text commits on blur.
    if (value.length > LIMITS.bodyBytes || size(value) > LIMITS.bodyBytes) {
      setDraft({ request, mode: "body", text: value, valid: false, reason: t.bodyTooLarge });
      return;
    }
    let valid = value === "";
    if (request.bodyType === "json" && !valid) {
      try { JSON.parse(value); valid = true; } catch { /* An unfinished edit. */ }
    }
    if (valid) commitBody(pg, request, value, setDraft);
    else setDraft({ request, mode: "body", text: value, valid: false });
  }
  return <>
    <Field id="pg-body-type" label={t.bodyType}>
      <select id="pg-body-type" disabled={disabled} value={request.bodyType} onChange={e => {
        const bodyType = e.currentTarget.value;
        const body = bodyType === "none" ? "" : draft?.text ?? request.body;
        pg.patch(syncBodyType(request, { ...request, bodyType, body }));
      }}>
        <option value="none" disabled={required}>{t.none}</option>
        <option value="json">JSON</option><option value="raw">{t.raw}</option>
      </select>
    </Field>
    {request.bodyType !== "none" && <Field id="pg-body" label={t.body}>
      <textarea id="pg-body" disabled={disabled} rows={6} value={draft?.text ?? request.body} spellCheck={false} autoComplete="off"
        required={required} aria-invalid={!!draft && (request.bodyType === "json" || !!draft.reason)}
        onChange={e => edit(e.currentTarget.value)}
        onBlur={e => {
          if (draft && !draft.reason && request.bodyType === "raw") {
            commitBody(pg, request, e.currentTarget.value, setDraft);
          }
        }} />
    </Field>}
  </>;
}

export function FormEditor({ pg, state, operation, draft, setDraft, locked }) {
  const t = useLabels();
  const { request } = state;
  const yople = request.source === "yople";
  const targetDraft = draft?.mode === "target" ? draft : null;
  const parameters = [...(operation?.parameters ?? [])];
  if (request.source === "custom") {
    // A restored import can outlive its OpenAPI document. Its path fields
    // must remain editable even after a language change or reload.
    const names = new Set([...request.path.matchAll(/\{([^{}]+)\}/g)].map(match => match[1]));
    for (const name of names) {
      if (parameters.length >= LIMITS.fields) break;
      parameters.push({ name, in: "path", required: true, schema: { type: "string" } });
    }
  }
  if (yople) {
    const order = ["id", "q", "kind", "limit", "offset"];
    parameters.sort((a, b) => order.indexOf(a.name) - order.indexOf(b.name));
  }
  const media = operation?.mediaTypes ?? [];
  const header = name => request.headers.find(row => row.name.toLowerCase() === name)?.value ?? "";
  const setHeader = (name, value) => pg.patch({ headers: upsert(request.headers, name, value, true) });
  const additional = { pg, request, hasSecrets: state.hasSecrets };
  const isAuth = p => request.auth.type === "apiKey" && request.auth.in === p.in && request.auth.name === p.name;
  return <>
    {request.source === "custom" &&
      <fieldset className="pg-guard" disabled={locked && !targetDraft}>
        <CustomTarget {...{pg, request, setDraft}} draft={targetDraft} />
      </fieldset>}
    <fieldset className="pg-guard" disabled={locked}>
      {parameters.length > 0 && <div className="pg-fields">
        {parameters.map((param, i) => !isAuth(param) &&
          <Parameter key={i} id={yople ? "pg-" + param.name : "pg-param-" + i} {...{pg, state, param}} />)}
      </div>}
      {yople && !parameters.length && <p className="pg-note">{t.noFields}</p>}
      {yople && media.length > 1 && <Field id="pg-accept" label={t.accept}>
        <select id="pg-accept" value={header("accept")} onChange={e => setHeader("Accept", e.currentTarget.value)}>
          {media.map(type => <option key={type}>{type}</option>)}
        </select>
      </Field>}
      {yople && !parameters.some(p => p.in === "query") && <details>
        <summary>{t.headers}</summary>
        <Field id="pg-etag" label="If-None-Match">
          <Input id="pg-etag" value={header("if-none-match")}
            onChange={e => setHeader("If-None-Match", e.currentTarget.value)} />
        </Field>
      </details>}
      {!yople && <>
        {request.source === "custom" && <Pairs {...additional} group="query" declared={[]} title={t.params} />}
        <Pairs {...additional} group="headers" declared={parameters.filter(p => p.in === "header")} title={t.headers} />
      </>}
    </fieldset>
    {!yople && <>
      {!["GET", "HEAD"].includes(request.method) && (request.source === "custom" || request.bodyType !== "none" ||
          operation?.bodyType !== "none") && <Body {...{pg, request, setDraft}}
          draft={draft?.mode === "body" ? draft : null} disabled={locked && draft?.mode !== "body"}
          required={!!operation?.bodyRequired} />}
      <fieldset className="pg-guard" disabled={locked}><Auth {...{pg, state}} /></fieldset>
    </>}
  </>;
}

// The raw editors share the same masked request as the form. Invalid JSON
// belongs only to the editing buffer. No partial document reaches the model.
export function RawEditor({ pg, request, mode, draft, setDraft }) {
  const t = useLabels();
  const json = mode === "json";
  const id = "pg-" + mode;
  const fallback = json ? JSON.stringify(request, null, 2) : pg.code("curl");
  const text = draft?.text ?? fallback;
  function edit(value) {
    if (value === fallback) return setDraft(null);
    if (json) {
      let parsed;
      try { parsed = JSON.parse(value); } catch { /* Temporary syntax error while typing. */ }
      if (isRequest(parsed) && pg.patch(syncBodyType(request, parsed))) {
        const current = pg.getSnapshot();
        // Drop the raw buffer after masking or normalization.
        const same = JSON.stringify(current.request) === JSON.stringify(parsed);
        return setDraft(same ? { request: current.request, mode, text: value, valid: true } : null);
      }
    }
    setDraft({ request, mode, text: value, valid: false });
  }
  return <>
    <Field id={id} label={json ? t.jsonEditor : t.importCurl}>
      <textarea id={id} rows={json ? 13 : 6} autoComplete="off" spellCheck={false}
        aria-invalid={json && draft?.valid === false} value={text} onChange={e => edit(e.currentTarget.value)} />
    </Field>
    {!json && <Button variant="outline" onClick={() => {
      if (text === fallback || pg.importCurl(text)) setDraft(null);
    }}>{t.applyCurl}</Button>}
  </>;
}
