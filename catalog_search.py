"""Stdlib counterpart of shared/search.mjs for the existing offline catalog.

Keep the public-metadata search contract aligned with the JavaScript engine.
Cross-runtime behavior tests exercise both implementations; no Node runtime,
network request or second catalog is needed by the offline reader.
"""

import math
import re
import unicodedata
from collections import Counter


_ALIASES = {}
for _group in (
    "ai ии एआई 人工智能 בינה מלאכותית",
    "news समाचार 新闻 новости новость חדשות", "article articles статья статью статьи כתבה",
    "agent agents agentic multiagent multiagents агент агенты агентов мультиагенты סוכן סוכנים",
    "governance oversight управление надзор ממשל פיקוח", "draft черновик טיוטה",
    "review reviews проверка проверить בדיקה", "legal law право юристы юридический משפטי משפט",
    "contract contracts договор договора договоры контракт חוזה חוזים", "privacy приватность פרטיות",
    "finance финансы כספים", "invoice invoices счёт счет счета חשבונית", "audit аудит ביקורת",
    "research исследование исследования מחקר", "accessibility accessible доступность נגישות",
    "localization translation перевод תרגום", "mobility авто транспорт רכב", "physics физика פיזיקה",
    "mathematics математика מתמטיקה", "stellar stars звёзды звезды כוכבים", "astronomy space астрономия космос חלל",
    "medtech medical medicine health healthcare медицина רפואה", "education образование обучение חינוך",
    "security безопасность אבטחה", "mismatch mismatches differs discrepancy discrepancies",
    "company companies organization organizations virtual компания компании",
    "graph graphs граф графы", "enterprise enterprises объединение", "workflow workflows",
    "sop sops procedure procedures регламент регламенты", "role roles роли",
    "nonprofit charity некоммерческая", "agriculture farming farm урожай",
):
    _words = _group.split(" ")
    _ALIASES.update((word, _words[0]) for word in _words)

_NOISE = set(
    "a an the of for and on with to in is how do i does can my our this that before after what when using from needs".split()
)
_CUES = [line.split(" ") for line in """ticket task задач заявк тикет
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
reuse duplicate повтор использов дублир дубликат занят выдан""".split("\n")]
_COMPARISON = (
    "reversed", "wrong", "duplicate", "inherit", "compare", "verify", "conflict",
    "different", "clash", "overlap", "independent", "review",
    "провер", "свери", "сверь", "замкн", "зацикл", "сравн", "противореч", "конфликт", "различ",
    "отлич", "обратн", "расходится", "расходятся", "расхожд", "совпадут", "блокир", "одновремен",
    "пересека", "пересеч", "впервые", "независим", "первоисточник", "заново", "устарев", "пропал",
    "добавить", "наруш", "неверн", "перепут", "неправил", "сбит", "инверс", "унаслед", "наследу",
    "досталс", "повтор", "дублир", "дубликат", "использов", "занят", "выдан",
)
_CONNECTIVE = set((
    "are did was were there which whose first each other together between again these "
    "both into across already last new old missing merge combine same name names "
    "как какой каком какая какие каких какую который которые которых что чем кто это этот эти после "
    "для при между если когда уже все оба нам надо нужно снова друг друга чтобы вместе "
    "ещё или под над без сейчас самом сама сами себя всю первой одинаково разных тому верно jira "
    "один одну два две двум двух двумя три четырех четыре пяти шести семи "
    "этом этой этого весь всё каждый свою другу они чего другим меня "
    "сколько штук сразу внутри дальше где которому кому какому той которой которую "
    "найди найти покажи хочу нужный него неё такое она его рядом своей своих других "
    "another next adjacent proposed right draft have find objects"
).split(" "))
_CONTEXT = (
    "имен", "имён", "объедин", "регистр", "копи", "исходник", "автор", "текст",
    "перв", "стар", "новый", "новую", "новые", "новое", "появи", "цепоч", "издан", "источник",
    "значени", "словар", "отрыв", "якор", "тетрад", "брошюр", "типограф",
    "собира", "макет", "полос", "групп", "секци", "нужен", "понадоб", "доклад", "времен",
    "параллель", "последн", "причин", "ведут", "помеч", "зависи", "план",
    "редактор", "облож", "вёрстк", "верстк", "семинар", "разошл",
    "конференц", "пике", "пиков", "переда", "максим", "учёт", "учет", "сложить",
    "канал", "содержим", "родител", "стоят", "месте", "собрат", "требу",
    "соседн", "местами", "расстанов", "библиотеч", "экземпляр", "экспонат", "предмет",
    "коллекци", "предложен", "предлага", "совпада", "присво", "назначен", "вышестоящ",
    "вложенн", "собственн",
)
_OPERATIONS = {
    "blocker", "cycle", "failure", "sign", "edit", "collision", "independent", "reprint",
    "move", "proof", "localization", "blank", "overlap", "obsolete", "revision", "break",
    "inherit", "reuse",
}
# ECMAScript trim differs from str.strip for BOM and several control characters.
_WHITESPACE = " \t\n\r\v\f\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"


def _length(value):
    """Match JavaScript string length for the prefix and rare-term thresholds."""
    return len(value.encode("utf-16-le", errors="surrogatepass")) // 2


def _order(value):
    return value.encode("utf-16-be", errors="surrogatepass")


def _join(values):
    return " ".join("" if value is None else str(value) for value in values)


def keywords(card):
    """Match shared/fields.mjs using only public brief, subjects and roles."""
    brief = card.get("brief") or {}
    roles = dict.fromkeys(stage.get("role") for stage in card["stages"])
    return _join((brief.get("inputs"), brief.get("deliverable"),
                  *(card.get("search_topics") or []), *roles))


def tokens(value):
    """NFKC, lowercase and Unicode letter/mark/number tokens in first-seen order."""
    value = unicodedata.normalize("NFKC", value).lower()
    value = re.sub(r"non[- ]profit", "nonprofit", value)
    value = re.sub(r"(人工智能|新闻)", r" \1 ", value)
    raw, word = [], []
    for character in value:
        if unicodedata.category(character)[0] in "LMN":
            word.append(character)
        elif word:
            raw.append("".join(word))
            word = []
    if word:
        raw.append("".join(word))
    return tuple(dict.fromkeys(_ALIASES.get(word, word) for word in raw))


def _field_score(words, token):
    if token in words:
        return 2
    if _length(token) >= 3 and any(word.startswith(token) for word in words):
        return 1
    return 0


def _starts(word, prefixes):
    return any(word.startswith(prefix) for prefix in prefixes)


def _supplement(partial, terms, pool):
    if len(partial) >= 3 or not any(_starts(word, _COMPARISON) for word in terms):
        return
    if "сколько" in terms and "стоят" in terms:
        return
    groups = [group for group in _CUES if any(_starts(word, group) for word in terms)]
    if len(groups) < 2 or not all(
        word in _CONNECTIVE or re.fullmatch(r"[0-9]+", word)
        or _starts(word, _COMPARISON) or _starts(word, _CONTEXT)
        or any(_starts(word, group) for group in groups)
        for word in terms
    ):
        return
    best, high = None, 1
    for doc in pool:
        shared = [group for group in groups if any(
            word.startswith(group[0]) for word in (*doc["heading"], *doc["description"])
        )]
        if not any(group[0] in _OPERATIONS for group in shared):
            continue
        count = len(shared)
        if count > high:
            high, best = count, doc
        elif count == high:
            best = None
    if best is not None and not any(
        item["doc"]["row"]["kind"] == best["row"]["kind"]
        and item["doc"]["row"]["id"] == best["row"]["id"] for item in partial
    ):
        partial.append({"doc": best})


def create_search(records, workflows=()):
    """Index public metadata once; return the canonical filtered search function."""
    vocabulary = {row["id"]: row for row in workflows}
    index = []
    for row in records:
        extra = vocabulary.get(row["id"]) if row["kind"] == "workflow" else None
        if extra is not None and extra.get("sha256") != row.get("sha256"):
            raise ValueError("Inconsistent workflow search snapshot")
        titles = [item.get("title") for item in extra["scenarios"][1:]] if extra is not None else []
        description = (extra.get("keywords") if extra is not None else "") if row["kind"] == "workflow" else row.get("description")
        index.append({
            "row": row, "id": row["id"].lower(),
            "heading": tokens(_join((row["id"], row["title"], *titles))),
            "topics": tokens(_join((row.get("domain"), row["kind"], *(row.get("topics") or [])))),
            "domain": tokens(row.get("domain") or ""),
            "description": tokens(description or ""),
        })

    def search(raw, include=None):
        query = raw.strip(_WHITESPACE).lower()
        pool = [doc for doc in index if include is None or include(doc["row"])]
        if not query:
            return {"rows": [doc["row"] for doc in pool]}
        exact = [doc["row"] for doc in pool if doc["id"] == query]
        if exact:
            return {"rows": sorted(exact, key=lambda row: _order(row["kind"]))}
        words = tokens(query)

        def rank(required):
            if not required:
                return []
            hits = []
            for doc in pool:
                score, tier, suffix = 0, 2, 0
                for word in required:
                    heading = _field_score(doc["heading"], word)
                    topic = _field_score(doc["topics"], word)
                    tier = min(tier, max(heading, topic))
                    if max(heading, topic) == 1:
                        suffix += min(_length(w) for w in (*doc["heading"], *doc["topics"])
                                      if w.startswith(word)) - _length(word)
                    weight = max(heading * 5, topic * 3, _field_score(doc["domain"], word) * 5,
                                 2 if word in doc["description"] else 0)
                    if not weight:
                        score = 0
                        break
                    score += weight
                if score:
                    hits.append({"score": score, "tier": tier, "suffix": suffix, "doc": doc})
            hits.sort(key=lambda item: (
                -item["tier"],
                -(len(required) == 1 and item["doc"]["row"]["kind"] == required[0]),
                -item["score"], item["suffix"], _order(item["doc"]["id"]),
                _order(item["doc"]["row"]["kind"]),
            ))
            return [item["doc"]["row"] for item in hits if item["tier"] == hits[0]["tier"]]

        rows = rank(words)
        if not rows and len(words) > 1 and (words[0] == "ai" or words[-1] == "ai"):
            related = rank([word for word in words if word != "ai"])
            if related:
                return {"rows": related, "fallback": "without-ai"}
        if not rows and len(words) >= 5:
            terms = [word for word in words if _length(word) >= 3 and word not in _NOISE]
            frequency = Counter(
                word for doc in pool
                for word in set((*doc["heading"], *doc["topics"], *doc["description"]))
            )
            partial = []
            for doc in pool:
                matched = [word for word in terms if
                           word in doc["heading"] or word in doc["topics"] or word in doc["description"]]
                if len(matched) < 2 and not any(_length(word) >= 5 and frequency[word] <= 3 for word in matched):
                    continue
                # Accumulate in query order, as JavaScript reduce does. Python's
                # newer sum() may compensate floats and change close rank ties.
                score = 0
                for word in matched:
                    score += (3 if word in doc["heading"] or word in doc["topics"] else 1) * math.log(
                        (len(pool) + 1) / frequency[word])
                partial.append({"doc": doc, "score": score})
            partial.sort(key=lambda item: (
                -item["score"], _order(item["doc"]["id"]), _order(item["doc"]["row"]["kind"]),
            ))
            _supplement(partial, terms, pool)
            if partial:
                return {"rows": [item["doc"]["row"] for item in partial], "fallback": "partial"}
        return {"rows": rows}

    return search
