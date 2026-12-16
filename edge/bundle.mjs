// Write the tested Worker module to stdout. Use --origin to read live data from Pages.
import { standalone } from "./standalone.mjs";
import { playgroundPolicy } from "../api/playground.mjs";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
const file = name => readFileSync(new URL(name, import.meta.url), "utf8");
// Keep both published Workers self-contained, including the same gate as
// Wrangler and the API bundle. Stop on import drift.
function withUsage(source, names) {
  const marker = 'import { ' + names + ' } from "./usage.mjs";';
  const policy = 'import { approvedUsage, browserUsage, excludedAgent } from "../shared/usage-policy.js";';
  const gate = file("usage.mjs");
  const shared = gate.replace(policy, () => file("../shared/usage-policy.js"))
    .replace(/^export (?=(?:async )?(?:function|const) )/gm,"");
  if (source.split(marker).length !== 2 || gate.split(policy).length !== 2 || /^(?:import|export) /m.test(shared))
    throw Error("Review Worker usage imports");
  return source.replace(marker, () => shared);
}

if (process.argv.includes("--docs")) {
  process.stdout.write(withUsage(file("docs.mjs"), "usageRequest"));
} else {
  process.stdout.write(siteBundle());
}

function siteBundle() {
  const fromOrigin = process.argv.includes("--origin");
  const worker = fromOrigin ? standalone :
    execFileSync(process.execPath, ["edge/test.mjs", "--bundle", "dist"], {
      encoding: "utf8", maxBuffer: 2 ** 21, stdio: ["ignore","pipe","inherit"]
    });
  const site = file("site.mjs").replace('import mcp from "./worker.mjs";', "")
    .replace('import { playgroundPolicy } from "../api/playground.mjs";', "const playgroundPolicy = " + JSON.stringify(playgroundPolicy) + ";");
  return worker.replace("export default {", "const mcp = {") + "\n" + withUsage(site, "usageRequest, nativeUsage");
}
