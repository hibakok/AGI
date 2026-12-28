# -*- coding: utf-8 -*-
"""Кузница: форма языка «связь» — отбор слов по связи из ЖИВОЙ
таблицы связей (этап 466).

Фронт «ЕДИНАЯ ПЕТЛЯ РОСТА» (часть 15 «Глобальных планов», шаг 3 —
«программы над глагольными связями»; замер раны ДО кода — tools/
probe466_before.py, сцены Б/В КРАСНЫЕ живым оборотом repl_turn).

КОРНЕВАЯ РАНА: после этапов 462–465 таблица знания кормит орган
роста классом («класс-примета»), но вторая половина живого знания —
связи-глаголы («акула дышит жабрами»: склад relationstore +
факты «X R Y» памяти) — для кузницы НЕДОСТИЖИМА: ни одна форма
языка не умеет спросить «кто дышит жабрами» у своей таблицы.
Правда обратного вопроса по связи ВЫЧИСЛИМА перебором фактов
(субъекты, чья связь R сходится со значением Y), но входа нет:
вопрос умирает отказом, пары нет, способность не монтируется.
Дорога отсутствует ДЛЯ ЧЕЛОВЕКА ТОЖЕ (сцена В пробы: правки
«акула» ×2 не монтируют тему — классов-фактов у героев нет,
форма «знание» 462 молчит, строковая правда не сходится: даже
учитель не может закрыть эту тему).

ЛЕЧЕНИЕ — ШЕСТАЯ форма языка, родная сестра «знания» (462):

    ("связь", ("дышит", "жабрами"))

— «оставить слова материала, чей субъект дышит жабрами».
Таблица связей читается из ЖИВОЙ памяти (факты «X R Y» —
relationlisten.parse_known по выученным связям склада; READ-ONLY,
не хранится: новый факт виден способности сразу). Знание —
ВТОРОЙ АРГУМЕНТ функций (render/forge_apply): без таблицы —
честное молчание (None), с таблицей — живой отбор.

Честность формы (одна валюта с «знанием» 462 и «фильтром» 441):

- материал: пар не меньше двух, входы разные, ответы разные,
  ответ — подсписок слов входа (порядок сохранён), в батарее
  есть и оставленные, и выброшенные слова;
- кандидаты: (связь, значение) ЖИВОЙ таблицы, чей отбор
  воспроизводит ВСЕ примеры (гипотеза из знания, точность —
  материалом);
- несколько кандидатов — «пара» (спор правд, различительную
  пару даст человек — валюта гейта 399); ни одного — None
  (молчание: прежние дороги работают как были);
- ПРИОРИТЕТ В ПОИСКЕ: форма зовётся СРАЗУ после «знания», до
  строкового поиска — правда связей и классов главнее строковой
  (тот же принцип, что приоритет знания 462);
- значения с формами слов не угадываются: таблица хранит
  УСЛЫШАННЫЕ значения («лёгкими»), отбор спрашивает точное
  слово; морфология хвостов — задача relforms, не кузницы.

Кирпичики модуля (по методике: вход, выход, функция):

- table(state) -> {(связь): {значение: {субъекты}} — живая таблица
  связей (факты «X R Y», READ-ONLY);
- is_relation(program) -> bool — форма программы: «связь»?;
- apply_relation(program, material, relations) -> str / None —
  исполнение (живой отбор слов материала);
- find(subject, examples, state) -> («ок», программа) /
  («пара», (N, имена)) / None — поиск (связь, значение) по
  примерам;
- name(program) -> str — имя для человека;
- to_json(program) / from_json(data) — сериализация реестра;
- build_relation(subject, program, examples, relations) ->
  Blueprint — сборка модуля способности.

Модуль — форма языка над связями: знает память (через state —
READ-ONLY) и чертёж; ни про фразу, ни про консоль, ни про
хранение путей он не знает.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

_Example = Tuple[str, str]

if TYPE_CHECKING:  # только для аннотаций (цикл импортов с state)
    from .state import AppState
    from .blueprint import Blueprint


def table(state: "AppState") -> Dict[Tuple[str, ...], Dict[str, List[str]]]:
    """Живая таблица связей: {(связь): {значение: [субъекты]}}.

    Источник — факты памяти «X R Y» (relationlisten.parse_known
    по выученным связям склада relationstore): один проход
    по ключам памяти, каждый разбор пишется в таблицу. READ-ONLY:
    таблица НЕ хранится — вычисляется при каждом вызове, новый
    факт виден способности сразу (знание живое, не снимок).
    Тройки «это» сюда не входят: их отбор — форма «знание» 462
    (одна таблица — одна форма, границы честны).
    """
    from . import relationlisten

    found: Dict[Tuple[str, ...], Dict[str, List[str]]] = {}
    for key, _value in state.memory.items():
        known = relationlisten.parse_known(key.split(), state.relations)
        if known is None:
            continue
        subject, relation, value = known
        by_value = found.setdefault(relation, {})
        by_value.setdefault(value, []).append(subject)
    return found


def is_relation(program) -> bool:
    """Программа — форма «связь»? (маркер + слова связи и значения)."""
    if (not isinstance(program, tuple) or len(program) != 2
            or program[0] != "связь"
            or not isinstance(program[1], tuple) or not program[1]):
        return False
    return all(isinstance(word, str) and word for word in program[1])


def _query_of(program) -> Tuple[str, ...]:
    """Запрос формы: («связь», («дышит», «жабрами»)) -> слова."""
    return program[1]


def apply_relation(program, material: str,
                   relations: Optional[Dict[Tuple[str, ...],
                                           Dict[str, List[str]]]
                   ]) -> Optional[str]:
    """Исполнение формы: отбор слов материала по связи / None.

    Слова материала, чей субъект имеет связь со значением запроса,
    остаются (порядок материала сохранён); пустой отбор — None
    (ничего не прошло — честная неприменимость, не пустой список).
    Без таблицы (None) — None: без знания связей способность
    честно молчит, не выдумывает результат.
    """
    if not is_relation(program) or not isinstance(material, str):
        return None
    if not isinstance(relations, dict):
        return None
    query = _query_of(program)
    relation = query[:-1]
    value = query[-1]
    by_value = relations.get(relation)
    if not by_value:
        return None
    members = by_value.get(value)
    if not members:
        return None
    out = [word for word in material.split() if word in members]
    return " ".join(out) if out else None


def _sublist_of(examples: List[_Example]) -> bool:
    """Материал формы: ответ — подсписок входа, и работа есть.

    Та же валюта, что у «знания» 462 и «фильтра» 441: ответ —
    подсписок слов входа (порядок сохранён); в батарее есть
    и оставленные, и выброшенные слова — «всё берёт» либо «всё
    рвёт» не работа.
    """
    kept = False
    dropped = False
    for given, expected in examples:
        words = given.split()
        parts = expected.split()
        if not words or not parts or len(parts) > len(words):
            return False
        rest = iter(words)
        if not all(word in rest for word in parts):
            return False  # ответ не подсписок входа — не форма
        if len(parts) < len(words):
            dropped = True
        if parts:
            kept = True
    return kept and dropped


def find(subject: str, examples: List[_Example],
         state: "AppState") -> Optional[Tuple[str, object]]:
    """Поиск формы: («ок», программа) / («пара», (N, имена)) / None.

    Кандидаты — ВСЕ пары (связь, значение) живой таблицы, чей
    отбор воспроизводит ВСЕ примеры (гипотеза из знания связей,
    точность проверяется материалом). Один кандидат — правда;
    несколько — спор (пару даст человек); ни одного — None
    (молчание: строковые поиски работают как были). Материал:
    разные входы, разные ответы, ответ — подсписок входа, есть
    и оставленные, и выброшенные.
    """
    if len(examples) < 2:
        return None
    if len(set(given for given, _ in examples)) < 2:
        return None
    if len(set(answer for _, answer in examples)) < 2:
        return None
    if not _sublist_of(examples):
        return None
    relations = table(state)
    if not relations:
        return None  # связи пусты — форма честно молчит
    candidates = []
    for relation in sorted(relations):
        for value in sorted(relations[relation]):
            program = ("связь", tuple(relation) + (value,))
            if all(apply_relation(program, given, relations) == expected
                   for given, expected in examples):
                candidates.append((relation, value))
    if not candidates:
        return None
    names = [name(("связь", tuple(relation) + (value,)))
             for relation, value in candidates]
    if len(candidates) > 1:
        return "пара", (len(names), names)
    return "ок", ("связь", tuple(candidates[0][0])
                  + (candidates[0][1],))


def name(program) -> str:
    """Имя формы для человека: «связь: дышит жабрами»."""
    return "связь: {}".format(" ".join(_query_of(program)))


def to_json(program) -> list:
    """Форма списками для JSON: [«связь», [слова]]."""
    return ["связь", list(_query_of(program))]


def from_json(data) -> Optional[tuple]:
    """Форма из JSON: кортеж / None (битая либо устаревшая)."""
    if not isinstance(data, list) or len(data) != 2 or data[0] != "связь":
        return None
    query = data[1]
    if not isinstance(query, list) or not query:
        return None
    if not all(isinstance(word, str) and word for word in query):
        return None
    return ("связь", tuple(query))


# Шаблон модуля способности: протокол ask — мастер-копия форм
# (предмет до двоеточия, голая форма, чистка входа валютой
# примеров); solve/render/forge_apply принимают ТАБЛИЦУ СВЯЗЕЙ
# вторым аргументом (без неё — честное молчание).
_TEMPLATE = '''# мой кирпичик: @subject@ (кузница — форма «связь», найденная поиском на общем языке, этап 466)
"""@subject@: способность кузницы — форма языка «связь».

Этот модуль написан самой системой (Агни): человек дал примеры
«вход = ответ», кузница нашла правду СВЯЗЕЙ — отбор слов по
связи «@relation@ @value@» из своей живой таблицы связей (факты
«X R Y» памяти). Файл — артефакт научения: переживает перезапуск
(реестр data/forge.json), править руками его не нужно.

Формат просьбы: «@subject@: вход» — теми же словами, какими учили.
Программа: solve = отбор слов по связи «@relation@ @value@».
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

SUBJECT = "@subject@"

# Кузница: у способности есть программа общего языка (своя форма,
# свой реестр).
FORGE = True

# Форма «связь» (этап 466): отбор слов по связи из ЖИВОЙ таблицы
# связей (факты «X R Y»). Таблица передаётся вторым аргументом
# (render/forge_apply): без неё способность честно молчит, с ней —
# живой отбор: новый факт виден способности сразу.
RELATION = True
QUERY = @query@
STEPS = @steps@

СВЯЗЬ = @relation_literal@
ЗНАЧЕНИЕ = @value_literal@


def solve(x, связи):
    """Программа способности: отбор слов материала по связи."""
    if not isinstance(x, str) or not isinstance(связи, dict):
        return None
    by_value = связи.get(СВЯЗЬ)
    if not by_value:
        return None
    members = by_value.get(ЗНАЧЕНИЕ)
    if not members:
        return None
    out = [w for w in x.split() if w in members]
    return " ".join(out) if out else None


def render(given, связи=None):
    """Ответ способности: программа, применённая к входу.

    Таблица связей не передана — честное молчание (None):
    способность не выдумывает результат и не возвращает вход
    эхом (граница формы — живая таблица, а не строка).
    """
    return solve(given, связи)


def forge_apply(material, связи=None):
    """Программа к материалу: ответ / None (вход неприменим).

    Дверь свободного применения (synapply) передаёт ЖИВУЮ таблицу
    связей; без таблицы — честное молчание, без выдумок.
    """
    return solve(material, связи)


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
              relations: Dict[Tuple[str, ...], Dict[str, List[str]]]
              ) -> Dict[Tuple[str, ...], Dict[str, List[str]]]:
    """Снимок таблицы связей для проверок: субъекты примеров.

    В проверку модуля вшивается только часть таблицы, накрывающая
    слова ПРИМЕРОВ (модуль проверяется на СВОЕЙ логике, а не на
    всём знании — файл способности не растёт вместе с памятью).
    Живое применение (synapply) передаёт полную таблицу — снимок
    нужен только проверкам чертежа.
    """
    words = set()
    for given, _expected in examples:
        words.update(given.split())
    snap: Dict[Tuple[str, ...], Dict[str, List[str]]] = {}
    for relation, by_value in relations.items():
        for value, members in by_value.items():
            keep = [one for one in members if one in words]
            if keep:
                snap.setdefault(relation, {})[value] = keep
    return snap


def build_relation(subject: str, program, examples: List[_Example],
                   relations: Dict[Tuple[str, ...], Dict[str, List[str]]]
                   ) -> "Blueprint":
    """Собирает чертёж формы «связь»: Blueprint.

    Программа — форма языка («связь», (слова связи + значение)).
    Таблица связей — ВТОРОЙ АРГУМЕНТ render/forge_apply (модуль
    самодостаточен: правило 158 — знание приходит ДАННЫМИ, не
    импортом). Проверки — примеры со снимком слов примеров:
    render(вход, снимок) обязан воспроизводить каждый пример
    (модуль проверяется на своей логике); протокол ask —
    мастер-копия форм (предмет до двоеточия, голая форма —
    та же просьба). Живое применение (synapply, экран иммунитета)
    передаёт полную живую таблицу.
    """
    from . import cantdo  # лениво: ворота темы, цикл порвать нельзя
    from .blueprint import Blueprint

    if not is_relation(program):
        return None  # чужая программа — не материал формы
    if not relations:
        return None  # без связей форма не собирается (честно)
    query = _query_of(program)
    relation = query[:-1]
    value = query[-1]
    code = _TEMPLATE
    code = code.replace("@subject@", subject)
    code = code.replace("@relation@", " ".join(relation))
    code = code.replace("@value@", value)
    code = code.replace("@relation_literal@", repr(relation))
    code = code.replace("@value_literal@", repr(value))
    code = code.replace("@query@", repr(query))
    code = code.replace("@steps@", repr(to_json(program)))
    snapshot = _snapshot(examples, relations)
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
