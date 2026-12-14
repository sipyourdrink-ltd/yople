import { ArrowUpRight, Braces, CheckCircle2, Circle, CircleAlert, CircleSlash2, Copy, Download, Hourglass, Inbox, Network } from "lucide-react";
import { Button, Switches, useLabels } from "./controls.jsx";

// Bound both DOM size and output length. Keep the received text intact for
// download and copy. Never interpret response markup, even for Markdown.
const MAX_PREVIEW = 24_000;
const MAX_ROWS = 40;
const MAX_CELL = 640;
const string = value => typeof value === "string" ? value : "";
const array = value => Array.isArray(value) ? value : [];
const object = value => value !== null && typeof value === "object" && !Array.isArray(value);

function encode(value, indent = 0) {
  try { return JSON.stringify(value, null, indent) ?? ""; }
  catch { return ""; }
}

function cell(value) {
  const text = typeof value === "string" ? value : encode(value);
  return text.length > MAX_CELL ? text.slice(0, MAX_CELL) + "…" : text;
}

function Preview({ text }) {
  const t = useLabels();
  return <>
    <pre><code>{text.slice(0, MAX_PREVIEW)}</code></pre>
    {text.length > MAX_PREVIEW && <p className="pg-note">{t.notice}</p>}
  </>;
}

function Fields({ data }) {
  const t = useLabels();
  const entries = Object.entries(object(data) ? data : {});
  return <>
    <dl className="pg-pairs">{entries.slice(0, MAX_ROWS).map(([name, value]) =>
      <div key={name}><dt>{cell(name)}</dt><dd>{cell(value)}</dd></div>)}</dl>
    {(entries.length > MAX_ROWS || entries.slice(0, MAX_ROWS).some(([, value]) => cell(value).endsWith("…"))) &&
      <p className="pg-note">{t.notice}</p>}
  </>;
}

function Title({ url, children }) {
  // Keep catalog links restricted to the public Yople site. Links from
  // arbitrary imported APIs are text only, even when their shape is familiar.
  return <h3>{/^https:\/\/yople\.org\/[a-z0-9/-]+$/i.test(string(url))
    ? <a href={url} target="_blank" rel="noreferrer noopener">{children} <ArrowUpRight size={20} /></a>
    : children}</h3>;
}

function Record({ item, detail = false, onSelect }) {
  const t = useLabels();
  const data = object(item.data) ? item.data : {};
  const name = string(item.title) || string(data.title) || string(data.name) || string(item.id);
  const description = string(item.description) || string(data.description) || string(data.mission);
  return <article className="pg-card">
    <div className="pg-caption">{item.kind === "graph" && <Network size={17} />}{cell(item.kind)}</div>
    <Title url={item.url}>{cell(name)}</Title>
    {description && <p>{cell(description)}</p>}
    <div className="pg-record-id"><span>ID</span> <code>{cell(item.id)}</code></div>
    {detail && <details><summary>{t.fields}</summary>
      <Fields data={data} />
      <p className="pg-note">SHA-256 <code>{cell(item.sha256)}</code></p>
    </details>}
    {!detail && <div className="pg-row">
      <Button size="small" onClick={() => onSelect(item, "record")}>{t.record}</Button>
      {item.kind === "graph" && <Button size="small" onClick={() => onSelect(item, "plan")}>{t.plan}</Button>}
      <Button size="small" onClick={() => onSelect(item, "bundle")}>{t.bundle}</Button>
    </div>}
  </article>;
}

function List({ data, onSelect, onNext, onFirst }) {
  const t = useLabels();
  return <>
    <div className="pg-row pg-meta">
      <span>{t.total} <b>{data.total}</b></span>
      <span>{t.offset} <b>{data.offset}</b></span>
      {data.fallback && <strong className="pg-flag">
        {data.fallback === "partial" ? t.partial : t.relaxed} · {cell(data.fallback)}
      </strong>}
    </div>
    {!data.items.length && <div className="pg-card">
      <h3>{data.total === 0 ? t.empty : t.emptyPage}</h3>
      {data.total === 0 && <p>{t.emptyHelp}</p>}
    </div>}
    {data.items.slice(0, MAX_ROWS).map((item, i) => object(item)
      ? <Record key={i} item={item} onSelect={onSelect} /> : null)}
    <div className="pg-row">
      {data.offset > 0 && <Button onClick={onFirst}>{t.first}</Button>}
      {Number.isInteger(data.next_offset) && data.next_offset > data.offset &&
        <Button variant="outline" onClick={onNext}>{t.next}</Button>}
    </div>
  </>;
}

function Node({ id, nodes }) {
  const t = useLabels();
  const node = nodes.get(id) ?? {};
  return <li>
    <details>
      <summary>
        {string(node.title) && <b>{cell(node.title)} </b>}
        <code>{cell(id)}</code> · {cell(node.mode)}
      </summary>
      <dl className="pg-pairs">{[
        [t.depends, node.depends_on], [t.inputs, node.inputs], ["workflow", node.workflow],
        ["role", node.role], ["SOP", node.sop], ["output", node.output],
        [t.acceptance, node.acceptance], [t.stop, node.stop_if]
      ].map(([key, value]) => value != null && <div key={key}>
        <dt>{key}</dt><dd>{Array.isArray(value) ? value.slice(0, MAX_ROWS).map(cell).join(", ") || "—" : cell(value)}</dd>
      </div>)}</dl>
    </details>
  </li>;
}

function Plan({ data }) {
  const t = useLabels();
  const nodes = new Map(array(data.nodes).slice(0, MAX_ROWS + 1).filter(object).map(node => [node.id, node]));
  const waves = array(data.local_draft_waves);
  const inputs = array(data.inputs);
  const waiting = array(data.requires_review_or_waits);
  let remaining = MAX_ROWS;
  return <article className="pg-card pg-plan">
    <div className="pg-caption"><Network size={17} />{t.plan} · {nodes.size}</div>
    <Title url={data.url}>{cell(data.id)}</Title>
    <p className="pg-note">{t.planNote}</p>
    <details><summary>{t.inputs} ({inputs.length})</summary>
      <ol>{inputs.slice(0, MAX_ROWS).map((item, i) => <li key={i}>{cell(item)}</li>)}</ol>
    </details>
    <h4>{t.waves} ({waves.length})</h4>
    {waves.slice(0, MAX_ROWS).map((wave, i) => {
      const group = array(wave).slice(0, remaining);
      remaining -= group.length;
      return <section key={i}>
        <div className="pg-caption">{t.wave} {i + 1} · {array(wave).length}</div>
        <ul>{group.map((id, j) => <Node key={j} id={id} nodes={nodes} />)}</ul>
      </section>;
    })}
    <h4>{t.waits} ({waiting.length})</h4>
    <ul>{waiting.slice(0, MAX_ROWS).map((id, i) => <Node key={i} id={id} nodes={nodes} />)}</ul>
    {(nodes.size > MAX_ROWS || inputs.length > MAX_ROWS || waiting.length > MAX_ROWS) &&
      <p className="pg-note">{t.notice}</p>}
  </article>;
}

function Bundle({ data, onSelect }) {
  const t = useLabels();
  return <>
    <Record item={data} detail />
    {Array.isArray(data.related) && <>
      <h3>{t.links} ({data.related.length})</h3>
      {data.related.slice(0, MAX_ROWS).map((item, i) => object(item) &&
        <details key={i}>
          <summary><b>{cell(item.kind)}</b> · <code>{cell(item.id)}</code></summary>
          <Button onClick={() => onSelect(item, "record")}>{t.record}</Button>
          <Fields data={item.data} />
        </details>)}
      {data.related.length > MAX_ROWS && <p className="pg-note">{t.notice}</p>}
    </>}
  </>;
}

function Pretty({ response, onSelect, onNext, onFirst }) {
  const t = useLabels();
  const data = response.json;
  if (!response.text) return <p>{t.noBody}</p>;
  if (!response.ok || response.parseError || !object(data) || response.request.source !== "yople") {
    const pretty = data === null || response.text.length > MAX_PREVIEW ? "" : encode(data, 2);
    return <Preview text={pretty || response.text} />;
  }
  return <>
    {Array.isArray(data.items) ? <List {...{data, onSelect, onNext, onFirst}} />
      : Array.isArray(data.local_draft_waves) ? <Plan data={data} />
      : object(data.data) ? <Bundle data={data} onSelect={onSelect} />
      : <Fields data={data} />}
    {string(data.snapshot) && <small>{t.snapshot} <code>{cell(data.snapshot)}</code></small>}
  </>;
}

function download(response) {
  const file = new Blob([response.text], { type: "text/plain;charset=utf-8" });
  const anchor = document.createElement("a");
  anchor.href = URL.createObjectURL(file);
  anchor.download = response.json !== null ? "response.json" : "response.txt";
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
}

export function Response({ response, running, cancelled, error, blocked, tab, setTab, copy, onSelect, onNext, onFirst }) {
  const t = useLabels();
  const list = response?.request.source === "yople" && Array.isArray(response.json?.items);
  const failed = !!(error || response?.parseError || (response && !response.ok && response.status !== 304));
  const status = running ? t.running : cancelled ? t.cancelled : failed ? t.error :
    !response ? t.ready : response.status === 304 ? t.noBody : list && !response.json.items.length
      ? response.json.total === 0 ? t.empty : t.emptyPage : t.success;
  const empty = response && (!response.text || (list && !response.json.items.length));
  const StatusIcon = running ? Hourglass : cancelled ? CircleSlash2 : failed ? CircleAlert :
    !response ? Circle : empty ? Inbox : CheckCircle2;
  return <section className="pg-response" aria-labelledby="pg-response-title">
    <div className="pg-pane-heading">
      <h2 id="pg-response-title" tabIndex={-1}>{t.response}</h2>
      <div role="status" aria-atomic="true" className="pg-status"
        data-state={failed && !cancelled ? "error" : response?.ok ? "success" : "neutral"}>
        <StatusIcon size={16} aria-hidden="true" />
        {response && <b>{response.status} {response.statusText}</b>}
        <span>{status}</span>
        {response && <span>{Math.round(response.durationMs)} ms</span>}
      </div>
    </div>
    {!response ? <div className="pg-placeholder">
      <Braces size={36} strokeWidth={1.4} />
      <h3>{running || error || cancelled ? status : t.idle}</h3>
      <p>{error || (!running && t.idleHelp)}</p>
    </div> :
    <div className="pg-result">
      <div className="pg-row pg-between">
        <Switches label={t.response} value={tab} onChange={setTab}
          items={["pretty", "raw", "headers", "timing"].map(key => [key, t[key]])} />
        {!response.truncated && response.text && <div className="pg-row">
          <Button size="small" onClick={() => copy(response.text, t.response)}>
            <Copy size={15} />{t.copyResponse}
          </Button>
          <Button size="small" aria-label={t.download} title={t.download} onClick={() => download(response)}>
            <Download size={16} />
          </Button>
        </div>}
      </div>
      <div className="pg-result-body" tabIndex={0} role="region" aria-label={t[tab]}>
        {blocked && <p className="pg-flag">{t.changed}</p>}
        {(error || response.parseError) && <p className="pg-error">{error || response.parseError}</p>}
        {response.truncated && !response.parseError && <p className="pg-error">{t.truncated}</p>}
        {tab === "pretty" && <Pretty {...{response, onSelect, onNext, onFirst}} />}
        {tab === "raw" && <Preview text={response.text || t.noBody} />}
        {tab === "headers" && <>
          <p className="pg-note">{t.visibleHeaders}</p>
          <Fields data={Object.fromEntries(response.headers.map(h => [h.name, h.value]))} />
        </>}
        {tab === "timing" && <dl className="pg-pairs">
          <div><dt>{t.duration}</dt><dd>{Math.round(response.durationMs)} ms</dd></div>
          <div><dt>{t.bytes}</dt><dd>{response.bytes}</dd></div>
          <div><dt>{t.url}</dt><dd><code>{response.url}</code></dd></div>
        </dl>}
      </div>
    </div>}
  </section>;
}
