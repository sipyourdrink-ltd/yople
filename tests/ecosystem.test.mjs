import assert from "node:assert/strict";
import {mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {pathToFileURL} from "node:url";
import test from "node:test";
import {checkDesign, validateLinks} from "../scripts/check-design.mjs";
import {translationsByLanguage} from "../src/i18n/text.js";

const destinations = ["https://bernstein.run/", "https://www.roplu.com/infrastructure/"];
const read = path => readFileSync(new URL("../" + path, import.meta.url), "utf8");

test("all localized catalog and Playground footers link to both sibling tools in order", () => {
  for (const [lang, prefix] of Object.entries({en:"", ru:"ru/", "zh-Hans":"zh-hans/", hi:"hi/"})) {
    const labels = translationsByLanguage[lang].ecosystem;
    for (const name of ["index", "agents", "playground"]) {
      const path = "dist/" + prefix + name + ".html";
      const footer = read(path).match(/<footer\b[^>]*>([\s\S]*?)<\/footer>/)?.[1];
      assert(footer, path);
      const nav = footer.match(/<nav\b[^>]*class="ecosystem"[^>]*>([\s\S]*?)<\/nav>/)?.[1];
      assert(nav, "Missing ecosystem footer on " + path);
      const targets = [...nav.matchAll(/href="([^"]+)"/g)].map(match => match[1]);
      assert.equal(new Set(targets).size, 2, path);
      assert.deepEqual(targets, destinations, path);
      assert(!targets.includes("https://yople.org/"), path);
      const texts = [...nav.matchAll(/<a\b[^>]*>([^<]+)<\/a>/g)].map(match => match[1]);
      assert.deepEqual(texts, [labels.bernstein, labels.roplu], path);
      assert(footer.includes('aria-label="' + labels.name + '"'), path);
      assert(!nav.includes("target=") && !nav.includes("onclick="), path);
    }
  }
});

test("pinned source and notices identify the exact shared data", () => {
  const links = checkDesign();
  assert.deepEqual(links.map(item => item.id), ["yople", "bernstein", "roplu"]);
  assert.deepEqual(links.slice(1).map(item => item.label),
    [translationsByLanguage.en.ecosystem.bernstein, translationsByLanguage.en.ecosystem.roplu]);
  const lock = JSON.parse(read("docs/design.lock.json"));
  const notice = read("dist/THIRD-PARTY.txt");
  for (const value of [lock.repository, lock.revision, lock.asset.source, lock.asset.sha256, lock.copyright])
    assert(notice.includes(value), value);
});

test("unknown, repeated, reordered and untrusted data fails closed", () => {
  const links = checkDesign();
  for (const bad of [links.slice(1), [...links, links[0]], links.toReversed(),
    links.map(item => ({...item, id:"unknown"}))]) assert.throws(() => validateLinks(bad));
  for (const href of ["https://untrusted.example/", "http://bernstein.run/", "https://bernstein.run/?utm_source=yople",
    "https://bernstein.run/other", "https://user@bernstein.run/", "//bernstein.run/"]) {
    assert.throws(() => validateLinks(links.map(item => item.id === "bernstein" ? {...item, href} : item)));
  }
});

test("a source hash mismatch prevents consumption", () => {
  const temp = mkdtempSync(join(tmpdir(), "yople-design-"));
  try {
    mkdirSync(join(temp, "docs"));
    mkdirSync(join(temp, "src/data"), {recursive:true});
    writeFileSync(join(temp, "docs/design.lock.json"), read("docs/design.lock.json"));
    const path = join(temp, "src/data/ecosystem.json");
    writeFileSync(path, read("src/data/ecosystem.json"));
    const base = pathToFileURL(temp + "/");
    assert.equal(checkDesign(base).length, 3);
    writeFileSync(path, readFileSync(path, "utf8") + "\n");
    assert.throws(() => checkDesign(base), /source hash mismatch/);
  } finally {
    rmSync(temp, {recursive:true, force:true});
  }
});
