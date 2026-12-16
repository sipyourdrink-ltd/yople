import { compareTitles } from "./catalog-order.js";
import { readFileSync, readdirSync } from "node:fs";
import { index, label } from "./catalog.js";

const read = path => JSON.parse(readFileSync("dist/" + path, "utf8"));
function records(folder) {
  return readdirSync("dist/" + folder).filter(name => name.endsWith(".json"))
    .sort().map(name => read(folder + "/" + name));
}

export const companies = records("companies");
export const enterprises = records("enterprises");
export const graphs = records("graphs");
export const sops = index.sops.map(row => read(row.path));
export const company = id => companies.find(row => row.id === id);
export const usesWorkflow = id => companies.filter(c => c.nodes.some(n => n.workflow === id));
export const usesSop = id => companies.filter(c => c.nodes.some(n => n.sop === id));

export const collections = {
  companies: {
    title: "Virtual companies",
    description: "Pick a team to see what starts its work, which roles it needs and what it hands over.",
    rows: companies.slice().sort(compareTitles),
    detail: c => c.domain,
    summary: c => c.mission,
  },
  enterprises: {
    title: "Enterprises",
    description: "Connect companies through their work. Each team supplies a result that another team needs.",
    rows: enterprises.slice().sort(compareTitles),
    detail: e => e.members.length + " companies",
    summary: e => e.members.map(id => company(id).title).join(" → "),
  },
  graphs: {
    title: "Dependency graphs",
    description: "See which tasks can run in parallel, what each step needs and where an agent must pause for a person.",
    rows: graphs.slice().sort(compareTitles),
    detail: g => g.kind === "enterprise" ? "Enterprise" : "Company",
    summary: g => g.nodes.length + " steps · " + g.nodes.filter(n => n.mode === "human-review").length + " human reviews",
  },
  sops: {
    title: "Standard operating procedures",
    description: "Find the person responsible, the steps to follow and the evidence to keep for review.",
    rows: sops.slice().sort(compareTitles),
    detail: s => s.id,
    summary: s => "Owner · " + label(s.owner_role),
  },
};

export function paths(section) {
  return collections[section].rows.map(record => ({
    params: {id: record.id.toLowerCase()}, props: {record},
  }));
}
