import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const read = path => JSON.parse(readFileSync(resolve("data", path), "utf8"));
export const index = read("index.json");
export const cards = index.workflows.map(row => ({...read(row.path), sha256: row.sha256}));
const names = {ai: "AI", api: "API", qa: "QA", hr: "HR", bci: "BCI", ux: "UX", cfo: "CFO", ops: "Ops", aiops: "AIOps", finops: "FinOps", medtech: "MedTech", devops: "DevOps", it: "IT", sla: "SLA", mcp: "MCP"};
export function label(id) {
  const text = id.split("-").map(word => names[word] ?? word).join(" ");
  return text[0].toUpperCase() + text.slice(1);
}
export const items = cards.map(c => ({
  id: c.id, title: c.scenarios[0].title,
  departments: [...new Set(c.scenarios.map(s => s.department))],
  roles: [...new Set(c.stages.map(s => s.role))], stages: c.stages.length,
  keywords: [c.brief?.inputs, c.brief?.deliverable, ...c.scenarios.slice(1).map(s => s.title)].join(" ")
}));
export const departments = index.departments.map(({id}) => ({
  id, title: label(id), rows: items.filter(item => item.departments.includes(id))
}));
export const documents = {
  legal: "legal/index.html", terms: "legal/terms/index.html",
  privacy: "legal/privacy/index.html", attribution: "legal/attribution/index.html",
  about: "about.html", agents: "agents.html"
};
// Only maintainer-authored HTML files. Catalog entries are rendered as escaped Astro text.
export function documentFor(id) {
  const file = documents[id];
  const raw = readFileSync(resolve("static",file), "utf8");
  const main = raw.match(/<main[^>]*>([\s\S]*?)<\/main>/)[1]
    .replace(/<nav[^>]*>[\s\S]*?<\/nav>/g, "")
    .replace(/href="([^"]+)"/g, (original, href) => {
      if (/^(https?:|mailto:|#)/.test(href)) return original;
      const url = new URL(href, "https://yople.org/" + file);
      const slug = Object.keys(documents).find(key => "/" + documents[key] === url.pathname);
      const path = slug ? "/" + slug : url.pathname.replace(/\/index\.html$/, "").replace(/\.html$/, "") || "/";
      return 'href="' + path + url.hash + '"';
    });
  const title = main.match(/<h1[^>]*>([^<]+)<\/h1>/)[1];
  const desc = raw.match(/<meta name="description" content="([^"]+)"/)?.[1] ||
    main.match(/<p class="lead">([\s\S]*?)<\/p>/)?.[1]?.replace(/<[^>]+>/g, "") || title;
  return { main, title, desc };
}
