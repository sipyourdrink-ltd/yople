import { index, items, manifest } from "../../lib/catalog.js";

// The bulk download also feeds the content-addressed pages. Publish all search terms together,
// never a per-query URL or the fictional answer keys.
export function GET() {
  // Search uses the title and department of each scenario. The complete
  // scenario IDs, workflow links and SOPs remain in index.json and each card.
  const workflows = index.workflows.map((row, i) => ({
    ...row, keywords:items[i].keywords,
    scenarios:row.scenarios.map(({title, department}) => ({title, department})),
  }));
  return Response.json({snapshot:manifest.snapshot, records:manifest.records, workflows});
}
