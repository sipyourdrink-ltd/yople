import { usage } from "../../shared/usage-client.js";
import { yopleUrl } from "../lib/playground/yople-url.mjs";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { Bookmark, Play, Redo2, Square, Undo2 } from "lucide-react";
import { createPlayground, example, makeRequest, operations } from "../lib/playground/core.mjs";
import { playgroundText, translatePlayground } from "../i18n/playground.js";
import { Button, Labels, Switches, useLabels } from "./playground/controls.jsx";
import { commitBody, FormEditor, mismatchedBodyType, RawEditor, upsert } from "./playground/Editor.jsx";
import { Response } from "./playground/Response.jsx";
import { WorkspaceTools } from "./playground/WorkspaceTools.jsx";
import "./Playground.css";

const preferenceKey = "yople.playground.display.v1";
const defaults = { theme: "system", density: "regular", size: "medium" };
const languages = [["curl", "cURL"], ["python", "Python"], ["javascript", "JavaScript"], ["rust", "Rust"]];
const paths = { workflow: "workflows", graph: "graphs", enterprise: "enterprises", company: "companies", role: "roles", sop: "sops" };

function usePreferences() {
  const [prefs, setPrefs] = useState(defaults);
  const [unavailable, setUnavailable] = useState(false);
  useEffect(() => {
    try {
      const data = JSON.parse(localStorage.getItem(preferenceKey) || "{}");
      setPrefs({
        theme: ["light", "dark"].includes(data.theme) ? data.theme : "system",
        density: data.density === "compact" ? "compact" : "regular",
        size: data.size === "large" ? "large" : "medium"
      });
    } catch { setUnavailable(true); }
  }, []);
  function update(change) {
    const next = { ...prefs, ...change };
    setPrefs(next);
    try { localStorage.setItem(preferenceKey, JSON.stringify(next)); setUnavailable(false); }
    catch { setUnavailable(true); }
  }
  return { prefs, update, unavailable };
}

function useRetryTimer(retryAt) {
  const [now, setNow] = useState(0);
  useEffect(() => {
    if (!retryAt) return;
    setNow(Date.now());
    const timer = setInterval(() => {
      const current = Date.now();
      setNow(current);
      if (current >= retryAt) clearInterval(timer);
    }, 1000);
    return () => clearInterval(timer);
  }, [retryAt]);
  return retryAt && now ? Math.max(0, Math.ceil((retryAt - now) / 1000)) : 0;
}

function Exports({ pg, copy, blocked }) {
  const t = useLabels();
  const [language, setLanguage] = useState("curl");
  const code = blocked ? "" : pg.code(language);
  return <div className="pg-exports">
    <div className="pg-row" role="group" aria-label={t.code}>
      <span>{t.code}</span>
      {languages.map(([key, label]) =>
        <Button size="small" key={key} aria-label={t.copy + " " + label} disabled={!code}
          onClick={() => { setLanguage(key); copy(pg.code(key), label); }}>{label}</Button>)}
    </div>
    {code && <details>
      <summary>{t.inspect}</summary>
      <Switches label={t.lang} value={language} items={languages} onChange={setLanguage} />
      <pre><code>{code}</code></pre>
    </details>}
  </div>;
}

export default function Playground({ lang = "en" }) {
  const t = playgroundText[lang];
  const [pg] = useState(() => createPlayground({ yopleUrl, translate: msg => translatePlayground(lang, msg) }));
  const state = useSyncExternalStore(pg.subscribe, pg.getSnapshot, pg.getSnapshot);
  const { request, running, response, importing, error, errors, warning, url } = state;
  const { prefs, update, unavailable } = usePreferences();
  const [panel, setPanel] = useState("");
  const [mode, setMode] = useState("form");
  const [tab, setTab] = useState("pretty");
  const [buffer, setBuffer] = useState(null);
  const [editorKey, setEditorKey] = useState(0);
  const [notice, setNotice] = useState("");
  const [manualCopy, setManualCopy] = useState("");
  const noticeTimer = useRef(null);
  const retry = useRetryTimer(state.retryAt);
  // The controller can publish new request objects while an editor is
  // incomplete. A pending buffer ends only on correction or explicit discard.
  const pending = buffer?.valid === false;
  const active = pending || buffer?.request === request ? buffer : null;
  const rawBody = pending && active.mode === "body" && request.bodyType === "raw";
  const locked = pending && (!rawBody || !!active.reason);
  const conflict = mismatchedBodyType(request);
  const blocked = pending || conflict;
  const yople = request.source === "yople";
  const operation = (yople ? operations : state.imported).find(op => op.id === request.operationId);
  const mutates = !["GET", "HEAD", "OPTIONS"].includes(request.method);
  const cancelled = !!error && error === translatePlayground(lang, "Request cancelled.");

  useEffect(() => {
    pg.hydrate();
    return () => { pg.cancel(); clearTimeout(noticeTimer.current); };
  }, [pg]);
  useEffect(() => {
    if (buffer && !active) setBuffer(null);
  }, [buffer, active]);
  useEffect(() => { setManualCopy(""); }, [request, response]);

  function announce(text) {
    clearTimeout(noticeTimer.current);
    setNotice(text);
    noticeTimer.current = setTimeout(() => setNotice(""), 3200);
  }

  async function copy(text, label) {
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      setManualCopy("");
      announce(t.copied + " · " + label);
    } catch { setManualCopy(text); }
  }

  function finish(applied) {
    if (applied === true) {
      setMode("form");
      setTab("pretty");
      setBuffer(null);
    }
    setPanel("");
    document.getElementById("pg-toggle-" + panel)?.focus({ preventScroll: true });
  }

  function clear() {
    pg.clear();
    finish(true);
  }

  function forget() {
    // Remount inputs so native editor undo cannot recover discarded text.
    setBuffer(null);
    setManualCopy("");
    setEditorKey(key => key + 1);
    if (panel === "import") finish();
    pg.clearSecrets();
  }

  function save() {
    if (blocked) return;
    pg.save(request.method + " " + request.path);
    if (!pg.getSnapshot().error) announce(t.savedOk);
  }

  function select(next) {
    if (importing) return;
    pg.replace(next);
    finish(true);
  }

  function selectItem(item, action) {
    if (!Object.hasOwn(paths, item.kind) || typeof item.id !== "string") return;
    const suffix = action === "record" ? "" : "/" + action;
    const op = operations.find(op => op.path === "/v1/" + paths[item.kind] + "/{id}" + suffix);
    if (!op) return;
    select(makeRequest(op, { pathParams: { id: item.id } }));
    requestAnimationFrame(() => document.getElementById("pg-id")?.focus());
  }

  function restore(id, replay) {
    if (running || importing) return;
    pg.restore(id);
    finish(true);
    const restored = pg.getSnapshot();
    if (replay && !restored.error && !mismatchedBodyType(restored.request)) pg.run();
  }

  function run() {
    if (running) return pg.cancel();
    if (importing || retry > 0 || conflict || active?.reason) return;
    // Ctrl/Cmd+Enter can run before the textarea loses focus. Never fall
    // through to the previous request if this draft cannot be committed.
    if (pending && (!rawBody || !commitBody(pg, request, active.text, setBuffer))) return;
    if (pg.getSnapshot().errors.length) return;
    if (panel) finish();
    pg.run(() => usage?.report("yople-playground-run"));
  }

  function paginate(first) {
    if (running || importing || retry || blocked) return;
    // The paging button disappears while the next response loads.
    document.getElementById("pg-response-title")?.focus();
    if (!first) return pg.nextPage();
    pg.patch({ query: upsert(request.query, "offset", "0") });
    pg.run();
  }

  function undo() {
    if (pending) { setBuffer(null); return; }
    pg.undo();
  }

  useEffect(() => {
    function shortcut(e) {
      if (e.repeat || e.isComposing || e.altKey || e.defaultPrevented ||
          document.querySelector('[role="dialog"][aria-modal="true"], dialog[open]')) return;
      if (e.key === "Escape" && panel && !importing) { e.preventDefault(); finish(); return; }
      if (!(e.ctrlKey || e.metaKey) || importing) return;
      const key = e.key.toLowerCase();
      if (key === "k" && !e.shiftKey) {
        e.preventDefault();
        setPanel("operations");
        document.getElementById("pg-operations")?.select();
      } else if (key === "enter" && !e.shiftKey && panel !== "import") {
        e.preventDefault();
        if (!running) run();
      } else if (!e.target.closest?.('input,textarea,select,[contenteditable="true"]') && (key === "z" || key === "y")) {
        e.preventDefault();
        if (key === "y" || e.shiftKey) {
          if (!pending) pg.redo();
        } else undo();
      }
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  });

  const runDisabled = !running && (blocked || errors.length > 0 || importing || retry > 0);
  return <Labels.Provider value={t}>
    <div className="playground" data-theme={prefs.theme} data-density={prefs.density} data-size={prefs.size}>
      <noscript><p>{t.noScript}</p></noscript>
      <WorkspaceTools {...{pg, state, lang, panel, setPanel, prefs, update, select, finish, restore}}
        actions={{ run, save, clear, blocked, runDisabled, retry }}
        chooseExample={key => select(example(key))} />
      {(warning || unavailable) && <p className="pg-warning" role="alert">{warning || t.storage}</p>}
      <div className="pg-workspace">
        <section className="pg-request" aria-labelledby="pg-request-title">
          <div className="pg-pane-heading">
            <h2 id="pg-request-title">{t.request}</h2>
            <div className="pg-method"><strong>{request.method}</strong>
              <code>{request.source === "custom" ? t.custom : request.path}</code>
            </div>
          </div>
          <div className="pg-editor">
            <div className="pg-row pg-between">
              <Switches label={t.request} items={[["form", t.form], ["json", "JSON"], ["curl", "cURL"]]}
                value={mode} onChange={setMode} />
              <div className="pg-row">
                <Button size="small" disabled={!state.canUndo && !pending} aria-label={t.undo} title={t.undo}
                  onClick={undo}><Undo2 size={16} /></Button>
                <Button size="small" disabled={!state.canRedo || pending} aria-label={t.redo} title={t.redo}
                  onClick={() => pg.redo()}><Redo2 size={16} /></Button>
                <Button size="small" onClick={clear}>{t.clear}</Button>
              </div>
            </div>
            {mode === "form" ? <FormEditor key={editorKey} {...{pg, state, operation, locked}}
                draft={active} setDraft={setBuffer} /> :
              <fieldset key={editorKey} className="pg-guard" disabled={locked && active.mode !== mode}>
                <RawEditor {...{pg, request, mode}} draft={active?.mode === mode ? active : null} setDraft={setBuffer} />
              </fieldset>}
            {(state.hasSecrets || state.hasSecret || locked) &&
              <Button size="small" onClick={forget}>{t.forget}</Button>}
            {conflict && <p className="pg-error" role="alert">{t.bodyConflict}</p>}
            {locked && <div className="pg-error" role="alert">
              <p>{active.reason || (active.mode === "curl" ? t.pending : t.invalid)}</p>
              <p>{t.finishEdit}</p>
              <Button onClick={() => setBuffer(null)}>{t.restore}</Button>
            </div>}
            <div className="pg-preview">
              <div>{t.url}</div>
              <code>{active?.mode === "target" ? "—" : url || "—"}</code>
            </div>
            {!yople && <p className="pg-note">{t.external}</p>}
            {mutates && <p className="pg-flag">{t.risk}</p>}
            {errors.length > 0 && <ul className="pg-error" aria-live="polite">
              {errors.map((message, i) => <li key={i}>{message}</li>)}
            </ul>}
            {retry > 0 && <p className="pg-flag">{t.retry} {retry} {t.seconds}</p>}
            <div className="pg-actions">
              <Button variant="default" id="pg-run" aria-keyshortcuts="Control+Enter Meta+Enter"
                aria-disabled={runDisabled}
                onClick={run}>
                {running ? <Square size={15} fill="currentColor" /> : <Play size={15} fill="currentColor" />}
                {running ? t.cancel : t.run}
              </Button>
              <span className="pg-shortcut" aria-hidden="true"><kbd>Ctrl</kbd> / <kbd>⌘</kbd> + <kbd>Enter</kbd></span>
              {(response || error) && <a className="pg-jump" href="#pg-response-title">{t.response} ↓</a>}
              <Button disabled={blocked} onClick={save}><Bookmark size={16} />{t.save}</Button>
            </div>
            <Exports {...{pg, copy, blocked}} />
          </div>
        </section>
        <Response {...{response, running, cancelled, error, blocked, tab, setTab, copy}}
          onSelect={selectItem} onNext={() => paginate(false)} onFirst={() => paginate(true)} />
      </div>
      <div role="status" className="pg-notice">{notice}</div>
      {manualCopy && <div className="pg-manual-copy">
        <label htmlFor="pg-copy">{t.copyError}</label>
        <textarea id="pg-copy" readOnly rows={6} value={manualCopy} onFocus={e => e.target.select()} />
        <Button onClick={() => setManualCopy("")}>{t.close}</Button>
      </div>}
    </div>
  </Labels.Provider>;
}
