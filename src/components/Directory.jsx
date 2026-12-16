import React, { useEffect, useMemo, useRef, useState } from "react";
import { ArrowDown, ArrowUpRight, ChevronDown, Search, X } from "lucide-react";
import { defaults, filterURL, indexDirectory, readFilters } from "../lib/directory.js";
import "./Directory.css";

const pageSize = 12;
function label(id) {
  const words = id.replaceAll("-", " ").replace(/\b(ai|bci)\b/g, s => s.toUpperCase());
  return words[0].toUpperCase() + words.slice(1);
}

function Choice({id, label, value, onChange, children}) {
  return <div className="dir-select">
    <select id={id} aria-label={label} aria-controls="results" value={value} onChange={onChange}>
      {children}
    </select>
    <ChevronDown size={16} strokeWidth={1.7} aria-hidden="true" />
  </div>;
}

export default function Directory({ items, snapshot, labels, lang, departments }) {
  const plural = useMemo(() => new Intl.PluralRules(lang), [lang]);
  const phrase = (forms, n) => (forms[plural.select(n)] || forms.other).replace("{n}", String(n));
  const departmentName = id => departments[id] || label(id);
  const input = useRef(null);
  const list = useRef(null);
  const pendingFocus = useRef(null);
  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState(defaults);
  const {department, steps, sort} = filters;
  const [limit, setLimit] = useState(pageSize);
  const index = useMemo(() => indexDirectory(items), [items]);
  const options = useMemo(() => {
    const collator = new Intl.Collator(lang);
    return index.departments.map(id => ({id, name:departments[id] || label(id)}))
      .sort((a, b) => collator.compare(a.name, b.name));
  }, [index, lang, departments]);
  const {rows:results, fallback} = useMemo(() => index.find(query, filters), [index, query, filters]);

  useEffect(() => {
    function restore() {
      pendingFocus.current = null;
      setFilters(readFilters(new URLSearchParams(location.search), index));
      const saved = history.state?.directoryLimit;
      setLimit(Number.isInteger(saved) && saved >= pageSize && saved % pageSize === 0
        ? Math.min(saved, Math.ceil(items.length / pageSize) * pageSize) : pageSize);
    }
    restore();
    window.addEventListener("popstate", restore);
    return () => window.removeEventListener("popstate", restore);
  }, [index, items.length]);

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

  function changeFilters(next) {
    setFilters(next);
    setLimit(pageSize);
    const url = filterURL(location.href, next);
    if (url.href !== location.href) {
      history.pushState({...history.state, directoryLimit:pageSize}, "", url);
    }
  }

  function select(event) {
    changeFilters({...filters, [event.target.id]:event.target.value});
  }

  function changeQuery(value) {
    setQuery(value);
    if (limit !== pageSize) {
      setLimit(pageSize);
      history.replaceState({...history.state, directoryLimit:pageSize}, "");
    }
  }

  function showMore(event) {
    // Keyboard and assistive clicks have no click count. Pointer users keep their scroll position.
    pendingFocus.current = event.detail === 0 ? limit : null;
    setLimit(limit + pageSize);
    history.replaceState({...history.state, directoryLimit:limit + pageSize}, "");
  }

  function clear() {
    changeQuery("");
    input.current.focus();
  }

  function reset() {
    changeFilters(defaults);
    clear();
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
        {lang !== "en" && <> {labels.help}</>}
      </p>
      <form className="dir-filters" role="search" onSubmit={submit}>
        <div className="dir-search">
          <button type="submit" aria-label={labels.submit} disabled={!results.length}>
            <Search size={21} strokeWidth={1.6} aria-hidden="true" />
          </button>
          <input id="query" type="search" dir="auto" aria-label={labels.label} aria-describedby="search-scope"
            autoComplete="off" aria-keyshortcuts="/" aria-controls="results"
            placeholder={labels.placeholder} value={query}
            onChange={event => changeQuery(event.target.value)}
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
        <Choice id="department" label={labels.filter} value={department} onChange={select}>
          <option value="">{labels.all}</option>
          {options.map(({id, name}) => <option key={id} value={id}>{name}</option>)}
        </Choice>
        <Choice id="steps" label={labels.filterSteps} value={steps} onChange={select}>
          <option value="">{labels.allSteps}</option>
          {index.steps.map(n => <option key={n} value={n}>{phrase(labels.stepCount, Number(n))}</option>)}
        </Choice>
        <Choice id="sort" label={labels.sort} value={sort} onChange={select}>
          <option value="">{query.trim() ? labels.relevance : labels.featured}</option>
          <option value="title-asc">{labels.titleAsc}</option>
          <option value="title-desc">{labels.titleDesc}</option>
          <option value="steps-asc">{labels.fewest}</option>
          <option value="steps-desc">{labels.most}</option>
        </Choice>
      </form>

      {fallback && <p className="search-hint" role="status">{fallback === "partial" ? labels.partial : labels.fallback}</p>}
      <div className="dir-head">
        <div className="dir-tally">
          <span role="status" aria-live="polite">{phrase(labels.count, results.length)}</span>
          {results.length > 0 && (query || department || steps || sort) &&
            <button type="button" onClick={reset}>{labels.reset}</button>}
        </div>
        <span>{labels.department}</span><span>{labels.steps}</span>
      </div>
      <ol id="results" className="dir-list" ref={list}>
        {results.slice(0, limit).map((item, i) => (
          <li key={item.id}>
            <a href={"/workflows/" + item.id} hrefLang={item.locale}>
              <span className="dir-num" aria-hidden="true">{String(i + 1).padStart(2, "0")}</span>
              <span className="dir-title" lang={item.locale}>{item.title}</span>
              <span className="dir-area">{departmentName(department || item.departments[0])}</span>
              <span className="dir-count"><b aria-hidden="true">{item.stages}</b><span>{phrase(labels.stepCount,item.stages)}</span></span>
              <ArrowUpRight size={17} strokeWidth={1.6} aria-hidden="true" />
            </a>
          </li>
        ))}
      </ol>
      {!results.length && <div className="dir-empty">
        {labels.empty} {labels.help}{" "}
        <button type="button" onClick={reset}>{labels.reset}</button>
      </div>}
      {limit < results.length && <button type="button" className="dir-more" aria-controls="results"
        onClick={showMore}>
        {labels.more} <ArrowDown size={15} aria-hidden="true" />
      </button>}
    </section>
  );
}
