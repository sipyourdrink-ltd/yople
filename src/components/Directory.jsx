import React, { useEffect, useMemo, useRef, useState } from "react";
import { ArrowDown, ArrowUpRight, ChevronDown, Search, X } from "lucide-react";
import "./Directory.css";

const pageSize = 12;
const featured = ["agent-delegation-boundaries", "seed-to-news-draft"];
const aliases = new Map();
for (const group of [
  "ai ии एआई 人工智能 בינה מלאכותית", "news समाचार 新闻 article новости новость статья статью статьи חדשות כתבה",
  "agent agents agentic multiagent multiagents агент агенты агентов мультиагенты סוכן סוכנים",
  "governance oversight управление надзор ממשל פיקוח", "draft черновик טיוטה",
  "review reviews проверка проверить בדיקה", "legal law право юристы юридический משפטי משפט",
  "contract contracts договор договора договоры контракт חוזה חוזים", "privacy приватность פרטיות",
  "finance финансы כספים", "invoice invoices счёт счет счета חשבונית", "audit аудит ביקורת",
  "research исследование исследования מחקר", "accessibility accessible доступность נגישות",
  "localization translation перевод תרגום", "mobility авто транспорт רכב", "physics физика פיזיקה",
  "mathematics математика מתמטיקה", "stellar stars звёзды звезды כוכבים", "astronomy астрономия космос חלל",
  "medtech медицина רפואה", "education образование обучение חינוך", "security безопасность אבטחה",
]) {
  const words = group.split(" ");
  for (const word of words) aliases.set(word, words[0]);
}

function terms(text) {
  // Chinese keywords may have no spaces. Keep Devanagari vowel marks attached.
  const separated = text.toLowerCase().replace(/(人工智能|新闻)/gu, " $1 ");
  return new Set((separated.match(/[\p{L}\p{M}\p{N}]+/gu) || []).map(w => aliases.get(w) ?? w));
}

function label(id) {
  const words = id.replaceAll("-", " ").replace(/\b(ai|bci)\b/g, s => s.toUpperCase());
  return words[0].toUpperCase() + words.slice(1);
}

function indexItems(items) {
  const frequency = new Map();
  const rows = items.map(item => {
    const main = terms([item.id, item.title, ...item.departments].join(" "));
    const extra = terms([...item.roles, item.keywords].join(" "));
    for (const w of new Set([...main, ...extra])) frequency.set(w, (frequency.get(w) ?? 0) + 1);
    const rank = featured.indexOf(item.id);
    return { item, main, extra, rank: rank < 0 ? featured.length : rank, title: item.title.toLowerCase() };
  });
  // The same ordering on the server and client, independent of browser locale.
  rows.sort((a, b) => a.rank - b.rank || (a.title < b.title ? -1 : a.title > b.title ? 1 : 0));
  return { rows, frequency, departments: [...new Set(items.flatMap(i => i.departments))].sort() };
}

function matches(index, query, department) {
  const wanted = terms(query);
  const hits = [];
  for (const { item, main, extra } of index.rows) {
    if (department && !item.departments.includes(department)) continue;
    let score = item.id === query.toLowerCase().trim() ? 10000 : 0;
    for (const w of wanted) {
      const weight = main.has(w) ? 3 : extra.has(w) ? 1 : 0;
      if (weight) score += weight * Math.log((index.rows.length + 1) / index.frequency.get(w));
    }
    if (!wanted.size || score > 0) hits.push({ item, score });
  }
  return hits.sort((a, b) => b.score - a.score).map(hit => hit.item);
}

export default function Directory({ items, labels, lang, departments }) {
  const plural = useMemo(() => new Intl.PluralRules(lang), [lang]);
  const phrase = (forms, n) => (forms[plural.select(n)] || forms.other).replace("{n}", String(n));
  const departmentName = id => departments[id] || label(id);
  const input = useRef(null);
  const [query, setQuery] = useState("");
  const [department, setDepartment] = useState("");
  const [limit, setLimit] = useState(pageSize);
  const index = useMemo(() => indexItems(items), [items]);
  const results = useMemo(() => matches(index, query, department), [index, query, department]);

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

  function clear() {
    setQuery("");
    setLimit(pageSize);
    input.current.focus();
  }

  function submit(event) {
    event.preventDefault();
    if (results.length) window.location.assign("/workflows/" + results[0].id);
  }

  return (
    <section className="directory" aria-label={labels.directory}>
      {lang!=="en" && <p className="search-hint"><span lang="en">English</span> {labels.help}</p>}
      <form className="dir-filters" role="search" onSubmit={submit}>
        <div className="dir-search">
          <button type="submit" aria-label={labels.submit} disabled={!results.length}>
            <Search size={21} strokeWidth={1.6} aria-hidden="true" />
          </button>
          <input id="query" type="search" dir="auto" aria-label={labels.label}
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

      <div className="dir-head">
        <span role="status" aria-live="polite">{phrase(labels.count, results.length)}</span>
        <span>{labels.department}</span><span>{labels.steps}</span>
      </div>
      <ol id="results" className="dir-list">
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
        onClick={() => setLimit(limit + pageSize)}>
        {labels.more} <ArrowDown size={15} aria-hidden="true" />
      </button>}
    </section>
  );
}
