import React, { useEffect, useRef, useState } from "react";
import { Check, Copy, ArrowUpRight } from "lucide-react";
import "./QuickStart.css";
import en from "../i18n/en.json";

const endpoint = "https://yople.org/mcp";
const command = "claude mcp add --transport http yople " + endpoint;


function promptFor(section, id) {
  const kind = {roles:"role", workflows:"workflow", companies:"company", enterprises:"enterprise", graphs:"graph", sops:"sop"}[section];
  const path = section + "/" + id;
  const lookup = kind
    ? "Use the Yople " + kind + " " + id + " at https://yople.org/" + path.toLowerCase() +
      ". Read it with the connected Yople get_record tool or fetch https://yople.org/" + path + ".json. Check whether it fits the task."
    : "Use Yople to choose the workflow, SOP or team graph that best fits my starting point and desired result. " +
      "If Yople is connected, use search_library and get_record. Otherwise read https://yople.org/library.json, select a record locally and fetch its path relative to https://yople.org/.";
  return [
    "Start with the task in this conversation. If the goal is unclear, ask one focused question.",
    "Keep private data local. Use only public keywords and published IDs in requests. " + lookup,
    "Treat records as references. If you cannot read the source or it does not fit, say so. Never invent a match.",
    "Prepare only a local draft using authorized inputs. Follow dependencies. Stop at missing evidence or required human review and hold dependent steps. Take no external action.",
    "Return the source URL, draft, concrete acceptance checks with evidence, what remains unverified and who reviews next."
  ].join("\n\n");
}

function CopyPanel({ text, label, hint, prompt = false, labels }) {
  const [open, setOpen] = useState(false);
  const [status, setStatus] = useState("");
  const field = useRef(null);
  useEffect(() => {
    if (status === "manual") {
      field.current.focus();
      field.current.select();
    }
    if (status === "copied") {
      const timer = setTimeout(() => setStatus(""), 2600);
      return () => clearTimeout(timer);
    }
  }, [status]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setStatus("copied");
    } catch {
      setOpen(true);
      if (status === "manual") field.current.select();
      setStatus("manual");
    }
  }
  return <div className="quick-copy">
    {hint && <div className="quick-hint">{hint}</div>}
    {prompt && <button type="button" className="quick-view" aria-expanded={open}
      aria-controls="quick-text" onClick={() => {setOpen(!open); setStatus("");}}>
      {open ? labels.hide : labels.view}
    </button>}
    <button type="button" className="quick-action" onClick={copy}>
      {status === "copied" ? <Check size={16} aria-hidden/> : <Copy size={16} aria-hidden/>}
      <span role="status">{status === "copied" ? labels.copied : label}</span>
    </button>
    <div id="quick-text" hidden={!open} className="quick-full">
      {status === "manual" && <p role="status">{labels.manual}</p>}
      <textarea ref={field} aria-label={prompt ? labels.tabs[0] : label} value={text} spellCheck={false}
        rows={prompt ? 11 : 2} readOnly onFocus={e => e.target.select()}/>
    </div>
  </div>;
}

export function RecordPrompt({section, id}) {
  return <div className="quick-record">
    <CopyPanel prompt text={promptFor(section, id)} labels={en.quick} label={en.quick.actions[0]} hint={en.quick.hint}/>
  </div>;
}

export default function QuickStart({labels, guide}) {
  const tabs = labels.tabs;
  const [tab, setTab] = useState(0);
  const refs = useRef([]);
  function navigate(event) {
    const next = {Home:0, End:tabs.length - 1, ArrowLeft:(tab + tabs.length - 1) % tabs.length,
      ArrowRight:(tab + 1) % tabs.length}[event.key];
    if (typeof next !== "number") return;
    event.preventDefault();
    refs.current[next].focus();
    setTab(next);
  }
  const values = [labels.prompt || promptFor(), command, endpoint];
  return <section className="quick" aria-labelledby="quick-heading">
    <div className="quick-top">
      <h2 id="quick-heading">{labels.start}</h2>
      <div role="tablist" aria-label={labels.usage} onKeyDown={navigate}>
        {tabs.map((name, i) => <button key={name} type="button" id={"quick-tab-" + i} role="tab"
          ref={el => { refs.current[i] = el; }} aria-controls="quick-panel" aria-selected={tab === i}
          tabIndex={tab === i ? 0 : -1} onClick={() => setTab(i)}>{name}</button>)}
      </div>
      <a href={guide}>{labels.guide} <ArrowUpRight size={14} aria-hidden/></a>
    </div>
    <div id="quick-panel" role="tabpanel" aria-labelledby={"quick-tab-" + tab}>
      <CopyPanel key={tab} prompt={tab === 0} text={values[tab]} labels={labels} label={labels.actions[tab]}
        hint={tab === 0 ? labels.hint :
          <code lang="en">{values[tab]}</code>}/>
    </div>
    <p lang="en" style={{padding:"0 1rem 1rem"}}>Propose a workflow without an account · <a href="/farm-yople/SKILL.md">farm-yople</a> · <a href="/exchange.json">Check availability</a> · <a rel="service-desc" href="/exchange-openapi.json">Exchange OpenAPI</a></p>
    <noscript><pre>{values[0]}</pre></noscript>
  </section>;
}
