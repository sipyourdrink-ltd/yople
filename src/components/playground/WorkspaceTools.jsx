import { useRef, useState } from "react";
import { ArrowUpRight, ChevronDown, Search, SlidersHorizontal, X } from "lucide-react";
import { LIMITS, makeRequest, operations } from "../../lib/playground/core.mjs";
import { Button, Field, Input, Switches, useLabels } from "./controls.jsx";

function ImportPanel({ pg, state, finish }) {
  const t = useLabels();
  const [format, setFormat] = useState("curl");
  const [fileError, setFileError] = useState("");
  const [reading, setReading] = useState(false);
  const source = useRef(null);
  const id = "pg-import-" + format;
  const busy = state.importing || reading;
  const formats = [["curl", "cURL"], ["paste", t.paste], ["file", t.file], ["url", "URL"]];
  async function apply() {
    const input = source.current;
    setFileError("");
    let ok;
    if (format === "file") {
      const message = t.fileError + " " + LIMITS.specBytes / 1024 + " KiB";
      const file = input.files[0];
      if (!file || file.size > LIMITS.specBytes) return setFileError(message);
      setReading(true);
      try {
        const text = await file.text();
        if (source.current !== input) return;
        ok = pg.importSpec(text);
      } catch { setFileError(message); }
      finally { setReading(false); }
    } else if (format === "url") ok = await pg.importUrl(input.value.trim());
    else if (format === "curl") ok = pg.importCurl(input.value);
    else ok = pg.importSpec(input.value);
    if (ok && source.current === input) finish(true);
  }
  return <div className="pg-stack">
    <Switches label={t.import} value={format} items={formats}
      onChange={next => { if (!busy) { setFormat(next); pg.clearError(); setFileError(""); } }} />
    <p className="pg-note">{t.importNote} {format === "url" && t.external}</p>
    <Field key={format} id={id} label={{ curl: t.importCurl, paste: t.importText, url: t.importUrl, file: t.importFile }[format]}>
      {format === "file" ?
        <Input id={id} ref={source} type="file" accept=".json,.yaml,.yml" disabled={busy} /> :
        format === "url" ? <Input id={id} ref={source} type="url" placeholder="https://api.example.org/openapi.json" disabled={busy} /> :
        <textarea id={id} ref={source} rows={5} spellCheck={false} autoComplete="off" />}
    </Field>
    {(fileError || state.error) && <p className="pg-error" role="alert">{fileError || state.error}</p>}
    <div className="pg-row">
      <Button variant="outline" disabled={busy} onClick={apply}>
        {busy ? t.running : format === "url" ? t.load : t.apply}
      </Button>
      {state.importing && <Button onClick={() => pg.cancel()}>{t.cancel}</Button>}
    </div>
  </div>;
}

function Preferences({ prefs, update }) {
  const t = useLabels();
  return <div className="pg-fields pg-prefs">
    {[["theme", ["system", "light", "dark"]], ["density", ["regular", "compact"]],
      ["size", ["medium", "large"]]].map(([key, values]) => (
      <Field key={key} id={"pg-" + key} label={t[key]}>
        <select id={"pg-" + key} value={prefs[key]} onChange={e => update({[key]: e.currentTarget.value})}>
          {values.map(value => <option key={value} value={value}>{t[value]}</option>)}
        </select>
      </Field>))}
  </div>;
}

function archiveTarget(request) {
  const path = request.path.replace(/\{([^{}]+)\}/g, (token, key) => Object.hasOwn(request.pathParams, key) ? request.pathParams[key] || token : token);
  const query = request.source === "yople" ?
    new URLSearchParams(request.query.map(p => [p.name, p.value])).toString() : "";
  return (request.origin + path + (query ? "?" + query : "")).slice(0, 220);
}

function Archive({ pg, state, lang, panel, restore }) {
  const t = useLabels();
  const entries = state[panel];
  if (!entries.length) return <p>{panel === "history" ? t.emptyHistory : t.emptySaved}</p>;
  return <>
    <ul className="pg-entries">
      {entries.map(({ id, request, status, at, durationMs, name }) => <li key={id}>
        <div>
          <strong>{name || request.method + " " + request.path}</strong>
          <div><code>{archiveTarget(request)}</code></div>
          {!["GET", "HEAD", "OPTIONS"].includes(request.method) && <p className="pg-flag">{t.risk}</p>}
          <small>{new Date(at).toLocaleString(lang)}
            {status != null && " · " + status}
            {durationMs != null && " · " + Math.round(durationMs) + " ms"}
          </small>
        </div>
        <div className="pg-row">
          <Button onClick={() => restore(id, false)}>{t.edit}</Button>
          <Button variant="outline" disabled={state.running || state.importing}
            onClick={() => restore(id, true)}>{t.replay}</Button>
          <Button onClick={() => pg.remove(id)}>{t.remove}</Button>
        </div>
      </li>)}
    </ul>
    {panel === "history" && <Button onClick={() => pg.clearHistory()}>{t.clearHistory}</Button>}
  </>;
}

function Catalog({ state, filter, select }) {
  const t = useLabels();
  const query = filter.toLowerCase().trim();
  const matches = [...state.imported, ...operations].filter(op =>
    [op.id, op.method, op.origin, op.path, op.summary].join(" ").toLowerCase().includes(query));
  return <>
    {!matches.length && <p role="status">{t.noMatch}</p>}
    <ul className="pg-catalog">
      {matches.map(op => (
        <li key={op.id}>
          <Button aria-current={state.request.operationId === op.id || undefined} onClick={() => select(makeRequest(op))}>
            <span><b>{op.method}</b> <code>{op.path}</code></span>
            <small>{op.source === "imported" ? t.imported + " · " + op.origin + " · " + op.summary : op.id}</small>
          </Button>
        </li>
      ))}
    </ul>
  </>;
}

export function WorkspaceTools({ pg, state, lang, panel, setPanel, prefs, update, select, chooseExample, finish, restore }) {
  const t = useLabels();
  const [filter, setFilter] = useState("");
  const count = operations.length + state.imported.length;
  function toggle(key) {
    if (state.importing) return;
    const next = panel === key ? "" : key;
    if (next === "import") pg.clearError();
    setPanel(next);
  }
  function disclosure(key) {
    return { id: "pg-toggle-" + key, "aria-expanded": panel === key,
      "aria-controls": panel === key ? "pg-panel" : undefined, onClick: () => toggle(key) };
  }
  return <>
    <div className="pg-heading">
      <div>
        <h1>{t.title}<span>.</span></h1>
        <p className="pg-note">{state.request.source === "yople" ? t.public : state.request.origin || t.custom}</p>
      </div>
      <div className="pg-row pg-resources">
        <a href="https://api.yople.org/openapi.json" target="_blank" rel="noreferrer">OpenAPI<ArrowUpRight size={15} /></a>
        <Button size="small" {...disclosure("settings")}><SlidersHorizontal size={15} />{t.settings}</Button>
      </div>
    </div>
    <div className="pg-toolbar">
      <div className="pg-search">
        <div className="pg-control">
          <Search size={16} />
          <Input id="pg-operations" type="search" aria-label={t.find} placeholder={t.find}
            aria-keyshortcuts="Control+k Meta+k" value={filter}
            onChange={e => { setFilter(e.currentTarget.value); if (!state.importing) setPanel("operations"); }}
            onKeyDown={e => { if (e.key === "Enter" && !state.importing) { e.preventDefault(); setPanel("operations"); } }} />
        </div>
        <Button size="small" aria-label={t.operations + " " + count} {...disclosure("operations")}>
          {count} <ChevronDown size={15} />
        </Button>
      </div>
      <div className="pg-row pg-examples" role="group" aria-label={t.examples}>
        <span>{t.examples}</span>
        {["search", "plan", "bundle"].map(key =>
          <Button size="small" key={key} onClick={() => { setFilter(""); chooseExample(key); }}>{t[key]}</Button>)}
      </div>
      <div className="pg-row pg-tools">
        {["import", "history", "saved"].map(key =>
          <Button size="small" key={key} {...disclosure(key)}>{t[key]}</Button>)}
      </div>
    </div>
    {panel && <section className="pg-panel" id="pg-panel" aria-labelledby="pg-panel-title">
      <div className="pg-row pg-between">
        <h2 id="pg-panel-title">{t[panel]}</h2>
        <Button aria-label={t.close} onClick={finish} disabled={state.importing}><X size={17} /></Button>
      </div>
      {panel === "operations" && <Catalog {...{state, filter}} select={request => { setFilter(""); select(request); }} />}
      {panel === "settings" && <Preferences {...{prefs, update}} />}
      {panel === "import" && <ImportPanel {...{pg, state, finish}} />}
      {["saved", "history"].includes(panel) && <Archive {...{pg, state, lang, panel, restore}} />}
    </section>}
  </>;
}
