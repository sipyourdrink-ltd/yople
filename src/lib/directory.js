import { createSearch } from "../../shared/search.mjs";
import { compareTitles } from "./catalog-order.js";

const featured = ["agent-delegation-boundaries", "seed-to-news-draft"];
const rank = id => featured.includes(id) ? featured.indexOf(id) : featured.length;
const sorts = {
  "title-asc": compareTitles,
  "title-desc": (a, b) => compareTitles(b, a),
  "steps-asc": (a, b) => a.stages - b.stages || compareTitles(a, b),
  "steps-desc": (a, b) => b.stages - a.stages || compareTitles(a, b),
};

export const defaults = {department:"", steps:"", sort:""};

export function indexDirectory(items) {
  const ordered = items.slice().sort((a, b) => rank(a.id) - rank(b.id) || compareTitles(a, b));
  const search = createSearch(ordered, items);
  return {
    departments: [...new Set(items.flatMap(item => item.departments))],
    steps: [...new Set(items.map(item => item.stages))].sort((a, b) => a - b).map(String),
    find(query, {department, steps, sort}) {
      // Restrict the search pool before exact-ID and fallback decisions. Sort all hits before paging.
      const hits = search(query, item => (!department || item.departments.includes(department))
        && (!steps || item.stages === Number(steps)));
      if (Object.hasOwn(sorts, sort)) hits.rows.sort(sorts[sort]);
      return hits;
    }
  };
}

// Only public catalog choices go in the URL. Free text stays in the mounted search field.
export function readFilters(params, index) {
  const department = params.get("department");
  const steps = params.get("steps");
  const sort = params.get("sort");
  return {
    department: index.departments.includes(department) ? department : "",
    steps: index.steps.includes(steps) ? steps : "",
    sort: Object.hasOwn(sorts, sort) ? sort : "",
  };
}

export function filterURL(href, filters) {
  const url = new URL(href);
  for (const key of Object.keys(defaults)) {
    url.searchParams.delete(key);
    if (filters[key]) url.searchParams.set(key, filters[key]);
  }
  return url;
}
