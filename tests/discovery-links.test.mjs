// Check the built footers and the hosted llms.txt. Run after npm run build.
import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {readFileSync} from "node:fs";
import test from "node:test";
import {translationsByLanguage} from "../src/i18n/text.js";

const read = path => readFileSync(new URL("../" + path, import.meta.url), "utf8");
const targets = {"/procedures":"Step-by-step procedures", "/automations":"Calculation kits"};

test("English and translated footers link to procedures and calculation kits", () => {
  for (const [lang, pages] of Object.entries({en:["index", "about", "sops/index"], ru:["ru/index", "ru/agents"],
    "zh-Hans":["zh-hans/index", "zh-hans/agents"], hi:["hi/index", "hi/agents"]})) {
    const {resources, sops} = translationsByLanguage[lang].nav;
    for (const page of pages) {
      const footer = read("dist/" + page + ".html").match(/<footer\b[^>]*>([\s\S]*?)<\/footer>/)?.[1];
      assert(footer, page);
      const nav = [...footer.matchAll(/<nav\b([^>]*)>([\s\S]*?)<\/nav>/g)]
        .find(match => match[1].includes('aria-label="' + resources + '"'))?.[2];
      assert(nav, "Missing resources footer on " + page);
      const links = [...nav.matchAll(/<a\b([^>]*)>([^<]*)/g)];
      const find = href => links.filter(link => link[1].includes('href="' + href + '"'));
      assert.deepEqual(find("/sops").map(link => link[2]), [sops], page);
      for (const [href, label] of Object.entries(targets)) {
        const found = find(href);
        assert.deepEqual(found.map(link => link[2]), [label], page + " " + href);
        if (lang === "en") continue;
        assert.match(found[0][1], / hreflang="en"/, page + " " + href);
        assert.match(found[0][1], / lang="en"/, page + " " + href);
      }
    }
  }
});

test("Hosted llms.txt lists both pages with source totals; the offline copy is unchanged", () => {
  const guide = read("dist/llms.txt");
  const procedures = JSON.parse(read("src/lib/procedures.json")).length;
  const kits = Object.keys(JSON.parse(read("src/lib/automations.json")).items).length;
  for (const [href, total] of [["/procedures", procedures], ["/automations", kits]]) {
    const entries = guide.split("\n").filter(line => line.includes("(https://yople.org" + href + ")"));
    assert.equal(entries.length, 1, href);
    assert(entries[0].startsWith("- [" + targets[href] + "]("), href);
    assert(entries[0].includes(" " + total + " available"), href);
  }
  const offline = execFileSync("python3", ["-c",
    "import sys, zipfile; sys.stdout.buffer.write(zipfile.ZipFile('dist/yople.zip').read('Yople/llms.txt'))"],
    {encoding:"utf8", maxBuffer:8*2**20});
  for (const href of Object.keys(targets)) assert(!offline.includes("(https://yople.org" + href + ")"), href);
});
