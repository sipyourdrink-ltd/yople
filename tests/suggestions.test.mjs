// Synthetic miniature catalogs keep the ranking contract independent of live content.
import assert from "node:assert/strict";
import test from "node:test";
import { createSearch } from "../shared/search.mjs";

const entry = (id, title, kind = "workflow") => ({ id, title, kind });
const blue = entry("tulip", "Together");
const red = entry("iris", "Names");
const green = entry("fern", "Between");
const suggestion = entry("delta", "Folder collision");
const ask = "Compare between names together папки совпадение";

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
  const strong = entry("sun","Together folder collision");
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
    "Как подготовить редакционный календарь для рассылки",
    "Which venue has a free проектор for twenty минут",
    "Как поменять название папки при совпадении имен",
    "Где искать проектор на несколько минут",
    "Сколько стоит сравнить две папки на совпадение имен",
    "Сравнить две папки на совпадение расцветки при наличии товара",
    "Сравнить две папки на совпадение рисунка и проверить скидки",
    "Compare nearby suppliers for папки with совпадающими labels"
  ]) assert.deepEqual(find(question).rows, [], question);
});

test("object overlap needs a comparison and transaction cues veto additional suggestions", () => {
  const find = createSearch([suggestion]);
  assert.deepEqual(find("У папки есть совпадение в журнале").rows, []);
  assert.deepEqual(find("Сравнить две папки на совпадение имен").rows, [suggestion]);
  assert.deepEqual(find("Сколько стоит сравнить две папки на совпадение имен").rows, []);
});

test("a generic comparison of related objects does not imply a procedure", () => {
  const find = createSearch([entry("storage","File folder")]);
  assert.deepEqual(find("Сравнить файлы и папки по размеру").rows, []);
});

test("an unknown requested output precludes an added hint", () => {
  const find = createSearch([suggestion]);
  for (const output of ["телефоны", "адреса", "тарифы", "zzyyxx"]) {
    const question = "Сравнить две папки на совпадение имен " + output;
    assert.deepEqual(find(question).rows, []);
  }
});

test("a quantity question with an ambiguous price verb stays unresolved", () => {
  const find = createSearch([entry("sample", "Shelf order break")]);
  assert.deepEqual(find("Проверить неверный порядок книг на полке").rows.map(row => row.id), ["sample"]);
  assert.deepEqual(find("Сколько стоят книги на полке в неверном порядке").rows, []);
});
