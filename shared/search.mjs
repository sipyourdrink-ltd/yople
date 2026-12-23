// Index the same public metadata in the browser and both hosted Workers.
const aliases = new Map();
for (const group of [
  "ai ии एआई 人工智能 בינה מלאכותית", "news समाचार 新闻 новости новость חדשות", "article articles статья статью статьи כתבה",
  "agent agents agentic multiagent multiagents агент агенты агентов мультиагенты סוכן סוכנים",
  "governance oversight управление надзор ממשל פיקוח", "draft черновик טיוטה",
  "review reviews проверка проверить בדיקה", "legal law право юристы юридический משפטי משפט",
  "contract contracts договор договора договоры контракт חוזה חוזים", "privacy приватность פרטיות",
  "finance финансы כספים", "invoice invoices счёт счет счета חשבונית", "audit аудит ביקורת",
  "research исследование исследования מחקר", "accessibility accessible доступность נגישות",
  "localization translation перевод תרגום", "mobility авто транспорт רכב", "physics физика פיזיקה",
  "mathematics математика מתמטיקה", "stellar stars звёзды звезды כוכבים", "astronomy space астрономия космос חלל",
  "medtech medical medicine health healthcare медицина רפואה", "education образование обучение חינוך", "security безопасность אבטחה",
  "mismatch mismatches differs discrepancy discrepancies",
  "company companies organization organizations virtual компания компании",
  "graph graphs граф графы", "enterprise enterprises объединение", "workflow workflows",
  "sop sops procedure procedures регламент регламенты", "role roles роли",
  "nonprofit charity некоммерческая", "agriculture farming farm урожай",
]) {
  const words = group.split(" ");
  for (const word of words) aliases.set(word, words[0]);
}

function tokens(value) {
  const raw = value.normalize("NFKC").toLowerCase().replace(/non[- ]profit/gu, "nonprofit")
    .replace(/(人工智能|新闻)/gu, " $1 ").match(/[\p{L}\p{M}\p{N}]+/gu) || [];
  return [...new Set(raw.map(word => aliases.get(word) ?? word))];
}

function fieldScore(words, token) {
  if (words.includes(token)) return 2;
  if (token.length >= 3 && words.some(word => word.startsWith(token))) return 1;
  return 0;
}

const compare = (a,b) => a < b ? -1 : a > b ? 1 : 0;

// Index once per snapshot. Filtering runs before exact-ID or fallback selection.
// No substring search: "ai" does not occur in "claims" and "back" cannot hit "feedback".
const noise = new Set("a an the of for and on with to in is how do i does can my our this that before after what when using from needs".split(" "));

// Expand long questions only. These groups never affect document frequencies or ranking.
// The first prefix in each group identifies the concept in English catalog metadata.
const cues = `ticket task задач заявк тикет
blocker блокир
cycle loop круг цикл кольц замкн зацикл
build сборк
failure bug ошиб сбой баг
section раздел глав
sign approval согласов утвержд
paragraph абзац
edit правк правок прави
reply ответ
question вопрос
enclosure attach вложен
file файл
folder subfolder папк папок подпап каталог директорий
collision clash совпад конфликт коллиз одинаков
news новост
reprint перепечат
independent независим
version edition верси
citation цитир
link ссылк
move перенос перенес
proof коррект
word слов
localization translat перев
page страниц
blank пуст чистых незаполн
print печат
projector проектор
overlap одновремен пересека пересеч
revision редакция редакцию редакции редакций редакцие
send рассыл разосла отправ
obsolete outdated устар
shelf shelves полк полок стеллаж полочн
order поряд
break reversed wrong обратн наруш неверн перепут неправил сбит инверс
book книг томов
archive архив
inherit наслед унаслед досталс
code код шифр
museum музе
label tag метк этикет маркиров номер ярлык инвентарн
register ledger реестр регистрац журнал
reuse duplicate повтор использов дублир дубликат занят выдан`.split("\n").map(line => line.split(" "));

// Closed vocabulary for additional hints only. Do not guess the requested output
// if any substantive word is unknown, even when a provider describes a familiar task.
const comparison = [
  "reversed", "wrong", "duplicate", "inherit", "compare", "verify", "conflict",
  "different", "clash", "overlap", "independent", "review",
  "провер", "свери", "сверь", "замкн", "зацикл", "сравн", "противореч", "конфликт", "различ",
  "отлич", "обратн", "расходится", "расходятся", "расхожд", "совпадут", "блокир", "одновремен", "пересека", "пересеч", "впервые",
  "независим", "первоисточник", "заново", "устарев", "пропал", "добавить", "наруш", "неверн",
  "перепут", "неправил", "сбит", "инверс", "унаслед", "наследу", "досталс", "повтор", "дублир",
  "дубликат", "использов", "занят", "выдан"
];
const connective = new Set((
  "are did was were there which whose first each other together between again these " +
  "both into across already last new old missing merge combine same name names " +
  "как какой каком какая какие каких какую который которые которых что чем кто это этот эти после " +
  "для при между если когда уже все оба нам надо нужно снова друг друга чтобы вместе " +
  "ещё или под над без сейчас самом сама сами себя всю первой одинаково разных тому верно jira " +
  "один одну два две двум двух двумя три четырех четыре пяти шести семи " +
  "этом этой этого весь всё каждый свою другу они чего другим меня " +
  "сколько штук сразу внутри дальше где которому кому какому той которой которую " +
  "найди найти покажи хочу нужный него неё такое она его рядом своей своих других " +
  "another next adjacent proposed right draft have find objects"
).split(" "));
const context = [
  "имен", "имён", "объедин", "регистр", "копи", "исходник", "автор", "текст",
  "перв", "стар", "новый", "новую", "новые", "новое", "появи", "цепоч", "издан", "источник",
  "значени", "словар", "отрыв", "якор", "тетрад", "брошюр", "типограф",
  "собира", "макет", "полос", "групп", "секци", "нужен", "понадоб", "доклад", "времен",
  "параллель", "последн", "причин", "ведут", "помеч", "зависи", "план",
  "редактор", "облож", "вёрстк", "верстк", "семинар", "разошл",
  "конференц", "пике", "пиков", "переда", "максим", "учёт", "учет", "сложить",
  "канал", "содержим", "родител", "стоят", "месте", "собрат", "требу",
  "соседн", "местами", "расстанов", "библиотеч", "экземпляр", "экспонат", "предмет",
  "коллекци", "предложен", "предлага", "совпада", "присво", "назначен", "вышестоящ", "вложенн", "собственн"
];
const operations = new Set([
  "blocker", "cycle", "failure", "sign", "edit", "collision", "independent", "reprint",
  "move", "proof", "localization", "blank", "overlap", "obsolete", "revision", "break", "inherit", "reuse"
]);
const starts = (word, prefixes) => prefixes.some(prefix => word.startsWith(prefix));
function supplement(partial, terms, pool) {
  if (partial.length >= 3 || !terms.some(word => starts(word, comparison))) return;
  // The same verb expresses physical position and price in Russian.
  if (terms.includes("сколько") && terms.includes("стоят")) return;
  const groups = cues.filter(group => terms.some(word => starts(word, group)));
  if (groups.length < 2 || !terms.every(word =>
    connective.has(word) || /^\d+$/.test(word) || starts(word, comparison) ||
    starts(word, context) || groups.some(group => starts(word, group)))) return;
  let best, high = 1;
  for (const doc of pool) {
    const matches = ([prefix]) => doc.heading.some(w => w.startsWith(prefix)) ||
      doc.description.some(w => w.startsWith(prefix));
    const shared = groups.filter(matches);
    if (!shared.some(([key]) => operations.has(key))) continue;
    const count = shared.length;
    if (count > high) {
      high = count;
      best = doc;
    } else if (count === high) {
      best = undefined;
    }
  }
  if (best && !partial.some(({doc}) => doc.row.kind === best.row.kind && doc.row.id === best.row.id))
    partial.push({doc:best});
}

export function createSearch(records, workflows = []) {
  const vocabulary = new Map(workflows.map(w => [w.id,w]));
  function heading(row) {
    const extra = row.kind === "workflow" && vocabulary.get(row.id);
    if (extra && extra.sha256 !== row.sha256) throw Error("Inconsistent workflow search snapshot");
    return tokens([row.id, row.title, ...(extra ? extra.scenarios.slice(1).map(s => s.title) : [])].join(" "));
  }
  const index = records.map(row => ({
    row, id:row.id.toLowerCase(),
    heading:heading(row),
    topics:tokens([row.domain, row.kind, ...(row.topics || [])].join(" ")),
    domain:tokens(row.domain || ""),
    description:tokens((row.kind === "workflow" ? vocabulary.get(row.id)?.keywords : row.description) || "")
  }));
  return (raw, include = () => true) => {
    const query = raw.trim().toLowerCase();
    const pool = index.filter(doc => include(doc.row));
    if (!query) return {rows:pool.map(doc => doc.row)};
    const exact = pool.filter(doc => doc.id === query);
    if (exact.length) return {rows:exact.map(doc => doc.row).sort((a,b)=>compare(a.kind,b.kind))};
    const words = tokens(query);
    function rank(required) {
      if (!required.length) return [];
      const hits = [];
      for (const doc of pool) {
        let score = 0, tier = 2, suffix = 0;
        for (const word of required) {
          const heading = fieldScore(doc.heading, word);
          const topic = fieldScore(doc.topics, word);
          tier = Math.min(tier, Math.max(heading,topic));
          // Break prefix ties by the shortest completion before sorting by ID.
          if (Math.max(heading, topic) === 1) {
            const labels = [...doc.heading, ...doc.topics];
            suffix += Math.min(...labels.filter(w => w.startsWith(word)).map(w => w.length)) - word.length;
          }
          const weight = Math.max(heading * 5, topic * 3, fieldScore(doc.domain, word) * 5,
            doc.description.includes(word) ? 2 : 0);
          if (!weight) { score = 0; break; }
          score += weight;
        }
        if (score) hits.push({score, tier, suffix, doc});
      }
      // Prefer whole words, then prefixes. Consult prose only if public labels miss.
      // A type-only query such as "virtual companies" should list that kind
      // before incidental title matches. Keep the remaining results and filters.
      const kindMatch = hit => Number(required.length === 1 && hit.doc.row.kind === required[0]);
      hits.sort((a,b) => b.tier - a.tier || kindMatch(b) - kindMatch(a) ||
        b.score - a.score || a.suffix - b.suffix || compare(a.doc.id,b.doc.id) ||
        compare(a.doc.row.kind,b.doc.row.kind));
      return hits.filter(hit => hit.tier === hits[0].tier).map(hit => hit.doc.row);
    }
    const rows = rank(words);
    // Only relax a leading or trailing AI qualifier. Never silently drop unknown keywords.
    if (!rows.length && words.length > 1 && (words[0] === "ai" || words.at(-1) === "ai")) {
      const related = rank(words.filter(word => word !== "ai"));
      if (related.length) return {rows:related, fallback:"without-ai"};
    }
    // A long question may contain filler. Offer only explicitly labelled suggestions
    // supported by two content words or a single rare, specific term.
    if (!rows.length && words.length >= 5) {
      const terms = words.filter(word => word.length >= 3 && !noise.has(word));
      const frequency = new Map();
      for (const doc of pool) {
        for (const word of new Set([...doc.heading, ...doc.topics, ...doc.description]))
          frequency.set(word, (frequency.get(word) ?? 0) + 1);
      }
      const partial = [];
      for (const doc of pool) {
        const matched = terms.filter(word => doc.heading.includes(word) || doc.topics.includes(word) || doc.description.includes(word));
        if (matched.length < 2 && !matched.some(w => w.length >= 5 && frequency.get(w) <= 3)) continue;
        const score = matched.reduce((sum,w) =>
          sum + (doc.heading.includes(w) || doc.topics.includes(w) ? 3 : 1) * Math.log((pool.length + 1) / frequency.get(w)), 0);
        partial.push({doc, score});
      }
      partial.sort((a,b) => b.score - a.score || compare(a.doc.id,b.doc.id) ||
        compare(a.doc.row.kind,b.doc.row.kind));
      supplement(partial, terms, pool);
      if (partial.length) return {rows:partial.map(hit => hit.doc.row), fallback:"partial"};
    }
    return {rows};
  };
}
