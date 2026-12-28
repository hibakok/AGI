# -*- coding: utf-8 -*-
"""Кузница: форма языка «знание» — отбор слов по классу из ЖИВОЙ
таблицы знания (этап 462).

КОРЕННАЯ РАНА (фронт «единая петля роста», коррекция курса
сессии 254; замер ДО кода — tools/probe462_before.py, все три
сцены КРАСНЫЕ; случайный монтаж суррогата — разведка tools/
explore462_surrogate.py): кузница — единственный орган, где
программа пишет программы (требование 8), — писала ТОЛЬКО чистые
функции над строкой/числом/списком. Знание системы (факты
«X это Y») для её собственных программ было НЕДОСТИЖИМО В
ПРИНЦИПЕ: ни один шаг языка не мог спросить «какой класс у
слова». Из этого росли ТРИ раны одного материала: СЛЕПОТА
(способность «выбор по классу» невыразима никакой композицией),
ФАНТОМ (строковый суррогат монтировался из пар, где случайность
совпала с классовой правдой, — все четыре гейта честности
зелёные, гейты судят по примерам, а строковая и классовая правды
НА ПРИМЕРАХ РАВНЫ; смонтированный суррогат уверенно лгал на
свежем материале при живом знании), НЕМОТА (когда суррогат не
сходился — язык честно молчал при живом знании).

ЛЕЧЕНИЕ — ПЯТАЯ форма языка (равная цепочке, развилке, «каждому»
и «фильтру»): программа-декларация

    ("знание", ("класс", "класс"))

— «оставить слова материала, чей класс — искомый». Класс читается из
ЖИВОЙ таблицы знания (факты памяти), поиск ищет ПАРАМЕТР (какой
класс), операция — структурная (как у «фильтра»: фильтр всегда
фильтрует, поиск ищет признак). Знание — ВТОРОЙ АРГУМЕНТ функций
модуля (render/forge_apply): без таблицы — честное молчание (None),
с таблицей — живой отбор. Таблица НЕ хранится: вычисляется при
каждом вызове — новый факт виден способности сразу.

Честность формы (одна валюта с «фильтром» этапа 441):

- материал: пар не меньше двух, входы разные, ответы разные,
  ответ — подсписок слов входа (порядок сохранён), в батарее
  есть и оставленные, и выброшенные слова (всё берёт либо всё
  рвёт — не работа);
- кандидаты: классы ЖИВОЙ таблицы, чей отбор воспроизводит ВСЕ
  примеры (точность на материале, не на догадке);
- несколько кандидатов — «пара» (спор классов, различительную
  пару даст человек — валюта гейта 399); ни одного — None
  (молчание: прежние дороги строк работают как были);
- ПРИОРИТЕТ В ПОИСКЕ: форма зовётся ПЕРВОЙ, до строкового поиска —
  правда знания главнее строкового совпадения (тот же принцип,
  что «точное главнее угаданного» в порядке мышления): лечит
  рану фантома у корня — суррогату больше не дают смонтироваться
  раньше знания;
- форма — НЕ опора перебора (граница «развилка/каждый/фильтр —
  не цепочка»: её работа — чтение таблицы, перебор строк её
  не меряет).

Кирпичики модуля (по методике: вход, выход, функция):

- table(state) -> {слово: класс} — живая таблица знания (факты
  памяти: ключ и значение — одно слово; READ-ONLY);
- is_knowledge(program) -> bool — форма программы: «знание»?;
- apply_knowledge(program, material, table) -> str / None —
  исполнение (живой отбор);
- find(subject, examples, state) -> («ок», программа) /
  («пара», (N, имена)) / None — поиск класса по примерам;
- uses_knowledge(subject, examples, state) -> bool — шов синтеза
  ДО гейта 399 (468): правда батареи — знание-композиция;
  (шов деклараций 469 — declares_knowledge — живёт в своём
  модуле agi/core/forge_declare.py: гигиена потолка 500 строк,
  прецедент gapnote 463);
- name(program) -> str — имя для человека («знание: класс «класс»»);
- to_json(program) / from_json(data) — сериализация реестра;
- build_knowledge(subject, program, examples) -> Blueprint —
  сборка модуля способности (протокол мастер-копии: ask по
  предмету, render со знанием-аргументом).

Модуль — форма языка над знанием: знает память (через state —
READ-ONLY) и чертёж; ни про фразу, ни про консоль, ни про
хранение путей он не знает.
"""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

_Example = Tuple[str, str]

if TYPE_CHECKING:  # только для аннотаций (цикл импортов с state)
    from .state import AppState
    from .blueprint import Blueprint


def table(state: "AppState") -> Dict[str, str]:
    """Живая таблица знания: {слово: класс}.

    Источник — тройки памяти «X это Y» (triples.items — один
    читатель троек на всю программу), где ОБЕ стороны — одно
    слово («пример» -> «класс»). Граница честно названа: многословные
    классы («столица это главный город») классом не становятся;
    связи-глаголы («акула дышит жабрами») пишутся другими складами
    и сюда не входят. Таблица НЕ хранится — вычисляется при каждом
    вызове: новый факт виден способности сразу (знание живое,
    не снимок).
    """
    from . import triples  # один читатель троек на всю программу

    result: Dict[str, str] = {}
    for x, y, _value, _kind in triples.items(state.memory):
        if not x or not y or " " in x or " " in y:
            continue  # класс — одно слово с обеих сторон
        result[x] = y
    return result


def uses_knowledge(subject: str, examples: List[_Example],
                   state: "AppState") -> bool:
    """Правда батареи живёт в ЗНАНИИ? (шов синтеза ДО гейта 399).

    ЭТАП 468 (знание как тип в переборе): перебор цепочек с живой
    таблицей находит программу с шагом «отбор_класса» — значит,
    правда батареи ЗНАНИЕВАЯ, и строковые кандидаты гейта
    разнообразия — совпадения, не смысл (рана сцены Б замера
    probe468_before: ложный спор «сколько букв а» при живой правде
    «отбор класса + счёт»). Формы-декларации обязаны молчать
    (их правда — подсписок входа; здесь — «не их материал»),
    перебор с таблицей нашёл — True. Знание пусто/молчит — False:
    путь синтеза побитово прежний (гейт, двери, отказ).

    ГРАНИЦА ЧЕСТНОСТИ (рана окна 468, сцена З): правды ПОДПИСОК
    («кто летает быстро из …» — связь) шву НЕ принадлежат — их
    монтирует форма 466 СВОИМ порядком (ниже по конвейеру); шов
    пускает в кузницу только батареи, чей ответ — НЕ подсписок
    входа (числа, перевороты, длины), иначе жадный перехват ронял
    живую дорогу форм знания в суррогат синтеза.
    """
    if not knowledge_alive(examples, state):
        return False
    if _sublist_of(examples):
        return False  # правда подсписков — территория форм 462/466
    from . import forge_search

    know_table = table(state)
    status, _payload = forge_search.find(
        subject, examples, knowledge=know_table or None)
    return status == "ок"


def knowledge_alive(examples: List[_Example],
                    state: "AppState") -> bool:
    """Материал батареи вообще касается живого знания?

    Грубый честный фильтр шва (дёшево — до перебора): хотя бы одно
    слово примеров живёт в таблице знания. Ни одного знакомого
    слова — перебор с таблицей побитово прежний (шаг «отбор_класса»
    вернёт None на каждом входе), шов не нужен вовсе.
    """
    knowledge = table(state)
    if not knowledge:
        return False
    for given, _expected in examples:
        if any(word in knowledge for word in given.split()):
            return True
    return False


def is_knowledge(program) -> bool:
    """Программа — форма «знание»? (маркер + запрос класса)."""
    return (isinstance(program, tuple) and len(program) == 2
            and program[0] == "знание"
            and isinstance(program[1], tuple) and len(program[1]) == 2
            and program[1][0] == "класс"
            and isinstance(program[1][1], str) and program[1][1])


def _klass_of(program) -> str:
    """Класс формы: («знание», («класс», «класс»)) -> «класс»."""
    return program[1][1]


def apply_knowledge(program, material: str,
                    knowledge: Optional[Dict[str, str]]) -> Optional[str]:
    """Исполнение формы: отбор слов материала по классу / None.

    Слова материала, чей класс в таблице — искомый, остаются
    (порядок материала сохранён); пустой отбор — None (ничего
    не прошло — честная неприменимость, не пустой список).
    Без таблицы (None) — None: без знания способность честно
    молчит, не выдумывает результат.
    """
    if not is_knowledge(program) or not isinstance(material, str):
        return None
    if not isinstance(knowledge, dict):
        return None
    klass = _klass_of(program)
    out = [w for w in material.split() if knowledge.get(w) == klass]
    return " ".join(out) if out else None


def _sublist_of(examples: List[_Example]) -> bool:
    """Материал формы: ответ — подсписок входа, и работа есть.

    Ответ — подсписок слов входа (порядок сохранён); в батарее
    есть и оставленные, и выброшенные слова — «всё берёт» либо
    «всё рвёт» не работа (та же валюта, что вердикты «фильтра»).
    """
    kept = False
    dropped = False
    for given, expected in examples:
        words = given.split()
        parts = expected.split()
        if not words or not parts or len(parts) > len(words):
            return False
        rest = iter(words)
        if not all(w in rest for w in parts):
            return False  # ответ не подсписок входа — не форма
        if len(parts) < len(words):
            dropped = True
        if parts:
            kept = True
    return kept and dropped


def find(subject: str, examples: List[_Example],
         state: "AppState") -> Optional[Tuple[str, object]]:
    """Поиск формы: («ок», программа) / («пара», (N, имена)) / None.

    Кандидаты — ВСЕ классы живой таблицы, чей отбор воспроизводит
    ВСЕ примеры (гипотеза берётся из знания, точность проверяется
    материалом). Один кандидат — правда; несколько — спор (пару
    даст человек); ни одного — None (молчание: строковые поиски
    работают как были). Материал: разные входы, разные ответы,
    ответ — подсписок входа, есть и оставленные, и выброшенные.
    """
    if len(examples) < 2:
        return None
    if len(set(given for given, _ in examples)) < 2:
        return None
    if len(set(answer for _, answer in examples)) < 2:
        return None
    if not _sublist_of(examples):
        return None
    knowledge = table(state)
    if not knowledge:
        return None  # знание пусто — форма честно молчит
    candidates = []
    for klass in sorted(set(knowledge.values())):
        program = ("знание", ("класс", klass))
        if all(apply_knowledge(program, given, knowledge) == expected
               for given, expected in examples):
            candidates.append(klass)
    if not candidates:
        return None
    if len(candidates) > 1:
        names = ["знание: класс «{}»".format(k) for k in candidates]
        return "пара", (len(names), names)
    return "ок", ("знание", ("класс", candidates[0]))


def name(program) -> str:
    """Имя формы для человека: «знание: класс «класс»»."""
    return "знание: класс «{}»".format(_klass_of(program))


def to_json(program) -> list:
    """Форма списками для JSON: [«знание», [«класс», «класс»]]."""
    return ["знание", [_klass_query(program)[0], _klass_of(program)]]


def _klass_query(program):
    """Запрос формы: («класс», «класс»)."""
    return program[1]


def from_json(data) -> Optional[tuple]:
    """Форма из JSON: кортеж / None (битая либо устаревшая)."""
    if not isinstance(data, list) or len(data) != 2 or data[0] != "знание":
        return None
    query = data[1]
    if not isinstance(query, list) or len(query) != 2:
        return None
    kind, klass = query
    if kind != "класс" or not isinstance(klass, str) or not klass:
        return None
    return ("знание", ("класс", klass))


# Шаблон модуля способности: протокол ask — мастер-копия форм
# (предмет до двоеточия, голая форма, чистка входа валютой
# примеров); solve/render/forge_apply принимают ЗНАНИЕ вторым
# аргументом (без него — честное молчание).
_TEMPLATE = '''# мой кирпичик: @subject@ (кузница — форма «знание», найденная поиском на общем языке, этап 462)
"""@subject@: способность кузницы — форма языка «знание».

Этот модуль написан самой системой (Агни): человек дал примеры
«вход = ответ», кузница нашла правду ЗНАНИЯ — отбор слов по
классу «@klass@» из своей живой таблицы знания (факты «X это Y»).
Файл — артефакт научения: переживает перезапуск (реестр
data/forge.json), править руками его не нужно.

Формат просьбы: «@subject@: вход» — теми же словами, какими учили.
Программа: solve = @solve@
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

SUBJECT = "@subject@"

# Кузница: у способности есть программа общего языка (своя форма,
# свой реестр).
FORGE = True

# Форма знания (этап 462): отбор слов по классу из ЖИВОЙ таблицы
# знания. Знание передаётся вторым аргументом (render/forge_apply):
# без таблицы способность честно молчит, с таблицей — живой отбор:
# новый факт виден способности сразу.
KNOWLEDGE = True
QUERY = @query@
STEPS = @steps@

КЛАСС = @klass_literal@


def solve(x, знание):
    """Программа способности: отбор слов материала по классу."""
    if not isinstance(x, str) or not isinstance(знание, dict):
        return None
    out = [w for w in x.split() if знание.get(w) == КЛАСС]
    return " ".join(out) if out else None


def render(given, знание=None):
    """Ответ способности: программа, применённая к входу.

    Знание не передано — честное молчание (None): способность
    не выдумывает результат и не возвращает вход эхом (граница
    формы — живая таблица, а не строка).
    """
    return solve(given, знание)


def forge_apply(material, знание=None):
    """Программа к материалу: ответ / None (вход неприменим).

    Дверь свободного применения (synapply) передаёт ЖИВУЮ таблицу
    знания; без таблицы — честное молчание, без выдумок.
    """
    return solve(material, знание)


def ask(phrase: str) -> Optional[Tuple[str]]:
    """Узнаёт просьбу своего предмета: (вход,) / None.

    Протокол синтезированных способностей (этапы 156/311/326/350),
    переиспользован дословно: предмет — до двоеточия (в любой записи,
    стволом повеления), вход — после (регистр честно хранится, знаки
    чистятся валютой примеров); голая форма «предмет вход» — та же
    просьба; учёба («предмет: пример = ответ») фразой с « = »
    просьбой не считается.
    """
    parts = re.split(r"[:：]", phrase, maxsplit=1)
    if len(parts) == 2:
        if " = " in parts[1]:
            return None
        left = " ".join(re.sub(r"[^\\w\\s]", " ", parts[0].lower()).split())
        if not _same_request(left, SUBJECT):
            return None
        given = " ".join(parts[1].split())
        return (given,) if given else None
    flat = " ".join(re.sub(r"[^\\w\\s]", " ", phrase).split())
    words = flat.split()
    take = len(SUBJECT.split())
    if len(words) <= take:
        return None
    head = " ".join(words[:take]).lower()
    if not _same_request(head, SUBJECT):
        return None
    raw_words = phrase.split()
    cut = None
    seen = 0
    for index, word in enumerate(raw_words):
        seen += len(re.sub(r"[^\\w\\s]", " ", word).split())
        if seen == take:
            cut = index + 1
            break
        if seen > take:
            break  # граница внутри слова — прежняя чистка
    tail = " ".join(raw_words[cut:]) if cut is not None \\
        else " ".join(words[take:])
    given = _clean_input(tail)
    return (given,) if given else None


# Повелительные хвосты — омонимы одного ствола (этап 326).
_IMPER_TAILS = ("й", "и", "ь")


def _clean_input(tail: str) -> str:
    """Чистка входа голой формы ВАЛЮТОЙ ПРИМЕРОВ (этап 350)."""
    tail = re.sub(r"(?<!\\w)\\.|\\.(?!\\w)", " ", tail)
    out = []
    index = 0
    while index < len(tail):
        ch = tail[index]
        if ch.isspace() or ch in "-+." or ch.isalnum() or ch == "_":
            out.append(ch)
            index += 1
            continue
        end = index
        while end < len(tail) and not (
                tail[end].isspace() or tail[end] in "-+."
                or tail[end].isalnum() or tail[end] == "_"):
            end += 1
        inner = index > 0 and end < len(tail) \\
            and (tail[index - 1].isalnum() or tail[index - 1] == "_") \\
            and (tail[end].isalnum() or tail[end] == "_")
        out.append(tail[index:end] if inner else " ")
        index = end
    return " ".join("".join(out).split())


def _stem(text: str) -> str:
    """Предмет со стволом головы-повеления («вырежи» -> «выреж»)."""
    words = text.split()
    if not words:
        return ""
    head = words[0]
    if len(head) > 3 and head.endswith(_IMPER_TAILS):
        head = head[:-1]
    return " ".join([head] + words[1:])


def _same_request(left: str, right: str) -> bool:
    """Один предмет просьбы: головы-повеления — стволами."""
    return _stem(left) == _stem(right)
'''


def _snapshot(examples: List[_Example],
              knowledge: Dict[str, str]) -> Dict[str, str]:
    """Снимок знания для проверок: классы слов примеров.

    В проверку модуля вшивается только словарь слов ПРИМЕРОВ
    (модуль проверяется на СВОЕЙ логике, а не на всём знании —
    файл способности не растёт вместе с памятью фактов). Живое
    применение (synapply) передаёт полную таблицу — снимок нужен
    только проверкам чертежа.
    """
    words = set()
    for given, _expected in examples:
        words.update(given.split())
    return {w: knowledge[w] for w in sorted(words) if w in knowledge}


def build_knowledge(subject: str, program, examples: List[_Example],
                    knowledge: Dict[str, str]) -> "Blueprint":
    """Собирает чертёж формы «знание»: Blueprint.

    Программа — форма языка («знание», («класс», Y)). Знание —
    ВТОРОЙ АРГУМЕНТ render/forge_apply (модуль самодостаточен:
    правило 158 — знание приходит ДАННЫМИ, не импортом). Проверки
    — примеры со снимком слов примеров: render(вход, снимок)
    обязан воспроизводить каждый пример (модуль проверяется на
    своей логике); протокол ask — мастер-копия форм (предмет до
    двоеточия, голая форма — та же просьба). Живое применение
    (synapply, экран иммунитета) передаёт полную живую таблицу.
    """
    from . import cantdo  # лениво: ворота темы, цикл порвать нельзя
    from .blueprint import Blueprint

    if not is_knowledge(program):
        return None  # чужая программа — не материал формы
    if not knowledge:
        return None  # без знания форма не собирается (честно)
    klass = _klass_of(program)
    code = _TEMPLATE
    code = code.replace("@subject@", subject)
    code = code.replace("@klass@", klass)
    code = code.replace("@klass_literal@", repr(klass))
    code = code.replace("@query@", repr(("класс", klass)))
    code = code.replace("@steps@", repr(to_json(program)))
    code = code.replace("@solve@",
                        "отбор слов по классу «{}» из знания".format(klass))
    snapshot = _snapshot(examples, knowledge)
    checks = [("render", (given, snapshot), expected)
              for given, expected in examples]
    checks.append(("ask", ('{}: {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    checks.append(("ask", ('{} {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    theme = cantdo.ask_subject(subject)
    aliases = () if not theme or theme == subject else (theme,)
    return Blueprint(subject, aliases, code, tuple(checks),
                     example=examples[0][0])
