import React, { useEffect, useMemo, useRef, useState } from "react";
import { ArrowDown, ArrowUpRight, ChevronDown, Search, X } from "lucide-react";
import { createSearch } from "../../shared/search.mjs";
import "./Directory.css";

const pageSize = 12;
const featured = ["agent-delegation-boundaries", "seed-to-news-draft"];
function label(id) {
  const words = id.replaceAll("-", " ").replace(/\b(ai|bci)\b/g, s => s.toUpperCase());
  return words[0].toUpperCase() + words.slice(1);
}

function indexItems(items) {
  const rank = id => featured.includes(id) ? featured.indexOf(id) : featured.length;
  const ordered = items.slice().sort((a,b) => rank(a.id) - rank(b.id) ||
    (a.title.toLowerCase() < b.title.toLowerCase() ? -1 : a.title.toLowerCase() > b.title.toLowerCase() ? 1 : 0));
  return {
    search:createSearch(ordered, items),
    departments:[...new Set(items.flatMap(item => item.departments))].sort()
  };
}

export default function Directory({ items, snapshot, labels, lang, departments }) {
  const plural = useMemo(() => new Intl.PluralRules(lang), [lang]);
  const phrase = (forms, n) => (forms[plural.select(n)] || forms.other).replace("{n}", String(n));
  const departmentName = id => departments[id] || label(id);
  const input = useRef(null);
  const list = useRef(null);
  const pendingFocus = useRef(null);
  const [query, setQuery] = useState("");
  const [department, setDepartment] = useState("");
  const [limit, setLimit] = useState(pageSize);
  const index = useMemo(() => indexItems(items), [items]);
  const {rows:results, fallback} = useMemo(() => index.search(query,
    item => !department || item.departments.includes(department)), [index, query, department]);

  useEffect(() => {
    function shortcut(event) {
      if (event.defaultPrevented || event.isComposing || event.ctrlKey || event.metaKey || event.altKey) return;
      if (event.key !== "/" || event.target.isContentEditable ||
          event.target.closest?.("input, textarea, select, [role=dialog]")) return;
      event.preventDefault();
      input.current.focus();
      input.current.select();
    }
    document.addEventListener("keydown", shortcut);
    return () => document.removeEventListener("keydown", shortcut);
  }, []);

  useEffect(() => {
    if (pendingFocus.current === null) return;
    list.current.children[pendingFocus.current]?.querySelector("a")?.focus();
    pendingFocus.current = null;
  }, [limit]);

  function showMore(event) {
    // Keyboard and assistive clicks have no click count. Pointer users keep their scroll position.
    pendingFocus.current = event.detail === 0 ? limit : null;
    setLimit(limit + pageSize);
  }

  function clear() {
    setQuery("");
    setLimit(pageSize);
    input.current.focus();
  }

  function submit(event) {
    event.preventDefault();
    // Explicit activation of a result link is the only navigation action.
    if (results.length) list.current.querySelector("a")?.focus();
    else input.current.focus();
  }

  return (
    <section className="directory" data-snapshot={snapshot} aria-label={labels.directory}>
      <p className="search-hint" id="search-scope">
        {labels.scope}
        {lang!=="en" && <> <span lang="en">English</span> {labels.help}</>}
      </p>
      <form className="dir-filters" role="search" onSubmit={submit}>
        <div className="dir-search">
          <button type="submit" aria-label={labels.submit} disabled={!results.length}>
            <Search size={21} strokeWidth={1.6} aria-hidden="true" />
          </button>
          <input id="query" type="search" dir="auto" aria-label={labels.label} aria-describedby="search-scope"
            autoComplete="off" aria-keyshortcuts="/" aria-controls="results"
            placeholder={labels.placeholder} value={query}
            onChange={event => { setQuery(event.target.value); setLimit(pageSize); }}
            onKeyDown={event => {
              if (event.key !== "Escape" || event.nativeEvent.isComposing) return;
              event.preventDefault();
              if (query) clear();
              else input.current.blur();
            }}
            ref={input} />
          {query ? <button type="button" aria-label={labels.clear} onClick={clear}>
            <X size={17} aria-hidden="true" />
          </button> : <kbd aria-hidden="true">/</kbd>}
        </div>
        <div className="dir-dept">
          <select id="department" aria-label={labels.filter} aria-controls="results" value={department}
            onChange={event => { setDepartment(event.target.value); setLimit(pageSize); }}>
            <option value="">{labels.all}</option>
            {index.departments.map(d => <option key={d} value={d}>{departmentName(d)}</option>)}
          </select>
          <ChevronDown size={16} strokeWidth={1.7} aria-hidden="true" />
        </div>
      </form>

      {fallback && <p className="search-hint" role="status">{fallback === "partial" ? labels.partial : labels.fallback}</p>}
      <div className="dir-head">
        <span role="status" aria-live="polite">{phrase(labels.count, results.length)}</span>
        <span>{labels.department}</span><span>{labels.steps}</span>
      </div>
      <ol id="results" className="dir-list" ref={list}>
        {results.slice(0, limit).map((item, i) => (
          <li key={item.id}>
            <a href={"/workflows/" + item.id} hrefLang="en">
              <span className="dir-num" aria-hidden="true">{String(i + 1).padStart(2, "0")}</span>
              <span className="dir-title" lang="en">{item.title}</span>
              <span className="dir-area">{departmentName(department || item.departments[0])}</span>
              <span className="dir-count"><b aria-hidden="true">{item.stages}</b><span>{phrase(labels.stepCount,item.stages)}</span></span>
              <ArrowUpRight size={17} strokeWidth={1.6} aria-hidden="true" />
            </a>
          </li>
        ))}
      </ol>
      {!results.length && <div className="dir-empty">
        {labels.empty} {labels.help}{" "}
        <button type="button" onClick={() => { setDepartment(""); clear(); }}>{labels.reset}</button>
      </div>}
      {limit < results.length && <button type="button" className="dir-more" aria-controls="results"
        onClick={showMore}>
        {labels.more} <ArrowDown size={15} aria-hidden="true" />
      </button>}
    </section>
  );
}
