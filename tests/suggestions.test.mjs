// Synthetic miniature catalogs keep the ranking contract independent of live content.
import assert from "node:assert/strict";
import test from "node:test";
import { createSearch } from "../shared/search.mjs";

const entry = (id, title, kind = "workflow") => ({ id, title, kind });
const blue = entry("tulip", "Azure");
const red = entry("iris", "Coral");
const green = entry("fern", "Green");
const suggestion = entry("file-review", "Folder collision");
const ask = "Azure coral green папки совпадение";

test("partial additions preserve original order, stop at three and abstain on ties", () => {
  const find = records => createSearch(records)(ask);
  assert.deepEqual(find([suggestion]), { rows:[suggestion], fallback:"partial" });
  assert.deepEqual(find([blue,suggestion]).rows, [blue,suggestion]);
  assert.deepEqual(find([blue,red,suggestion]).rows, [red,blue,suggestion]);
  assert.deepEqual(find([blue,red,green,suggestion]).rows, [green,red,blue]);
  assert.deepEqual(find([blue,suggestion,entry("peer","Folder collision")]).rows, [blue]);
  assert.deepEqual(createSearch([suggestion])("Папки папку папок папке папка").rows, []);
  assert.deepEqual(createSearch([suggestion])("папки совпадение").rows, []);
});

test("deduplicate by type and ID, respect filters and leave exact lookup alone", () => {
  const peer = entry(blue.id, "Folder collision", "graph");
  const find = createSearch([blue,peer]);
  assert.deepEqual(find(ask).rows, [blue,peer]);
  assert.deepEqual(find(ask, row => row.kind === "workflow").rows, [blue]);
  assert.deepEqual(find(blue.id), {rows:[peer,blue]});
  const strong = entry("sun","Azure folder collision");
  assert.deepEqual(createSearch([strong])(ask).rows, [strong]);
  assert.deepEqual(createSearch([suggestion])("folder collision"), {rows:[suggestion]});
});

test("do not expand shopping, rentals or editorial adjectives into unrelated procedures", () => {
  const find = createSearch([suggestion,entry("timer","Projector minutes"),entry("correction","Revision sends")]);
  for (const question of [
    "Сколько стоит прокат нескольких проекторов на минуту",
    "Хочу купить папки чтобы цвета совпадали",
    "Can I rent проекторы for several минут",
    "Where can we buy folders with matching labels and avoid clashes",
    "Как подготовить редакционный календарь для рассылки"
  ]) assert.deepEqual(find(question).rows, [], question);
});
