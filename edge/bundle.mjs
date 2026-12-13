// Write the tested Worker module to stdout. Use --origin to read live data from Pages.
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
const file = name => readFileSync(new URL(name, import.meta.url), "utf8");
const fromOrigin = process.argv.includes("--origin");
const worker = fromOrigin ? file("worker.mjs") :
  execFileSync(process.execPath, ["edge/test.mjs", "--bundle", "dist"], {
    encoding: "utf8", maxBuffer: 2 ** 21, stdio: ["ignore","pipe","inherit"]
  });
const site = file("site.mjs").replace('import mcp from "./worker.mjs";', "");
process.stdout.write(worker.replace("export default {", "const mcp = {") + "\n" + site);
