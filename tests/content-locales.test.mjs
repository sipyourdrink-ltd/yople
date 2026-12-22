// Check the delivered articles and render a mixed-language directory without changing ranking.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import test from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { transformSync } from "rolldown/utils";
import { translationsByLanguage } from "../src/i18n/text.js";
import { cards, items, label } from "../src/lib/catalog.js";

const canonicalIds = ["kit-return-readiness", "kit-handoff-review", "trace-historical-window",
  "reminder-anchor-review", "reusable-session-packing"];
const translated = canonicalIds.map(id => cards.find(card => card.id === id));
const read = path => readFileSync("dist/" + path, "utf8");

test("The English catalog keeps instructions, questions, answers and titles in English", () => {
  for (const card of cards) {
    assert.equal(card.locale ?? "en", "en", card.id);
    const answer = JSON.parse(read(`answers/${card.id}.json`));
    // Search vocabulary can include multilingual aliases. Check the prose seen by readers.
    const prose = [card.scenarios.map(x => x.title), card.brief, card.stages.map(x => x.instruction),
      card.case, card.delta, answer.check, answer.gap];
    // These are sample input and expected output for the numbering and ruby exercises.
    const literals = {
      "cldr-numbering-system-model-transfer": ["十二", "一二"],
      "ruby-group-annotation-transfer": ["明日"],
    };
    const english = (literals[card.id] ?? []).reduce((text, token) => text.replaceAll(token, ""), JSON.stringify(prose));
    assert.doesNotMatch(english, /[\p{Script=Cyrillic}\p{Script=Han}]{2,}/u, card.id);
  }
});

test("English workflow pages, role links and department entries agree", () => {
  assert.equal(translated.filter(Boolean).length, canonicalIds.length);
  for (const {id, locale, scenarios, stages, brief, case:example} of translated) {
    const {department, title} = scenarios[0];
    const html = read(`workflows/${id}.html`);
    const schema = JSON.parse(html.match(/<script type="application\/ld\+json">(.+?)<\/script>/)[1]);
    const article = schema["@graph"][1];
    assert.equal(article.inLanguage, locale);
    assert.equal(article.headline, label(id));
    assert.match(html, /<html lang="en"/);
    assert.match(html, /<dt(?![^>]*lang=)[^>]*>Deliverable<\/dt>/);
    assert.match(html, /<h2(?![^>]*lang=)[^>]*>Try a fictional case<\/h2>/);
    const content = [...html.matchAll(/<(h1|dd|p)\b[^>]* lang="([^"]+)"[^>]*>([^<]*)<\/\1>/g)]
      .filter(([, , lang]) => lang === locale).map(([, , , text]) =>
        text.replaceAll("&#39;", "'").replaceAll("&#x27;", "'").replaceAll("&amp;", "&"));
    for (const text of [title, ...Object.values(brief), ...stages.map(s => s.instruction), example])
      assert(content.includes(text), id + " missing localized text: " + text);
    const answers = JSON.parse(read(`answers/${id}.json`));
    assert(!html.includes(answers.gap) && !html.includes(answers.check));
    assert(read(`departments/${department}.html`).includes(`<span lang="${locale}">${title}</span>`));
    for (const role of new Set(stages.map(stage => stage.role))) {
      const roleHtml = read(`roles/${role}.html`);
      assert.match(roleHtml, /<html lang="en"/);
      const link = [...roleHtml.matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/g)]
        .find(([, attributes]) => attributes.includes(`href="/workflows/${id}"`));
      assert(link, `${role}: missing ${id}`);
      assert(link[1].includes(`hreflang="${locale}"`));
      assert([...link[2].matchAll(/<span\b([^>]*)>([^<]*)<\/span>/g)]
        .some(([, attributes, text]) => attributes.includes(`lang="${locale}"`) && text === title));
      assert.match(link[2], new RegExp(`<small(?![^>]*lang=)[^>]*>${stages.length} stages</small>`));
    }
  }
});

test("The directory renders translated and legacy titles in every interface language", async () => {
  // Localized titles normally fall beyond page one. Give the real component a short selection.
  const hooks = registerHooks({load(url, context, next) {
    if (url.endsWith(".css")) return {format:"module", source:"", shortCircuit:true};
    if (!url.endsWith(".jsx")) return next(url, context);
    const {code} = transformSync(url, readFileSync(new URL(url), "utf8"));
    return {format:"module", source:code, shortCircuit:true};
  }});
  const {default:Directory} = await import("../src/components/Directory.jsx").finally(() => hooks.deregister());
  const selection = [cards.find(c => c.id === "seed-to-news-draft"),
    ...translated];
  const rows = selection.map(c => items.find(row => row.id === c.id));
  for (const [lang, {search:labels, departments}] of Object.entries(translationsByLanguage)) {
    const html = renderToStaticMarkup(createElement(Directory, {items:rows, lang, labels, departments}));
    assert(html.includes(`aria-label="${labels.submit}"`));
    for (const {id, locale = "en", scenarios} of selection) {
      assert(html.includes(`href="/workflows/${id}" hrefLang="${locale}"`));
      assert(html.includes(`class="dir-title" lang="${locale}">${scenarios[0].title}</span>`));
      const department = scenarios[0].department;
      assert(html.includes(`class="dir-area">${departments[department] ?? label(department)}</span>`));
    }
  }
});
