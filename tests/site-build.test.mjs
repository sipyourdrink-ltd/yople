import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { translationsByLanguage } from "../src/i18n/text.js";
import { siteBuild } from "../src/lib/site-build.js";

const {version} = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
const repo = "sipyourdrink-ltd/yople";
const github = "https://github.com/" + repo;
const read = path => readFileSync(new URL("../" + path, import.meta.url), "utf8");

test("site build pins both links to the SHA supplied by Actions", () => {
  const sha = "abc123de".repeat(5);
  const env = { GITHUB_REPOSITORY:repo, GITHUB_SHA:sha };
  assert.deepEqual(siteBuild(env), {
    short: "abc123de",
    commit: github + "/commit/" + sha,
    notes: github + "/blob/" + sha + "/CHANGELOG.md",
  });
  const notes = read("CHANGELOG.md");
  assert.match(notes, /^# .+\n\n(?:## |\*\*Since v)/);
  assert(notes.includes("\n## v" + version + " · "));
  assert.equal(siteBuild({}), null);
  assert.equal(siteBuild({...env,GITHUB_REPOSITORY:"other/yople"}), null);
  for (const bad of [undefined, "", "main", "0".repeat(40), sha.slice(0,8), sha + "/main", "g".repeat(40)])
    assert.equal(siteBuild({...env,GITHUB_SHA:bad}), null);
});

test("localized footers match the current site build, including the offline fallback", () => {
  const build = siteBuild(process.env);
  for (const [locale, prefix] of Object.entries({en:"",ru:"ru/","zh-Hans":"zh-hans/",hi:"hi/"})) {
    const {nav} = translationsByLanguage[locale];
    assert(nav.build && nav.changes, locale);
    for (const name of ["index", "agents"]) {
      const html = read("dist/" + prefix + name + ".html");
      const footer = html.match(/<footer\b[^>]*>([\s\S]*?)<\/footer>/)?.[1];
      assert(footer, locale);
      if (!build) {
        assert(!footer.includes('class="site-build"'));
        continue;
      }
      const block = footer.match(/<div class="site-build">([\s\S]*?)<\/div>/)?.[1];
      assert(block, locale);
      const links = [...block.matchAll(/<a href="([^"]+)" hreflang="en">([\s\S]*?)<\/a>/g)];
      assert.deepEqual(links.map(m=>m[1]),[build.commit,build.notes]);
      assert.equal(links[0][2].replace(/<[^>]+>/g,"").trim(), nav.build + " v" + version + " · " + build.short);
      assert.equal(links[1][2], nav.changes);
    }
  }
});
