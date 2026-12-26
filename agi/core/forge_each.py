# -*- coding: utf-8 -*-
"""Кузница: поэлементная форма языка — «каждый» (этап 434).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe434_before.py, живой
оборот): язык кузницы — 41 рукописный примитив + опоры + развилка,
ПОЭЛЕМЕНТНОГО применения шага к списку в нём НЕТ. Каждый «map»-
примитив (длины, первые_буквы, перевёрнутые) человек вписывал
руками — целые классы естественных способностей НЕВЫРАЗИМЫ
комозицией в принципе (не бюджетом): «вторые буквы слов»,
«последние буквы слов», «гласные каждого слова», «заглавные
буквы каждого слова» — замер ДО: отказ «перебрала композиции»
либо монтаж через ЗАМОРОЖЕННЫЙ синтез (чужой словарь, опорой
кузницы не становящийся). Лечить пятью новыми рукописными
примитивами — та же спираль ран синтеза (закрытый словарь),
вылеченная кузницей в этапе 426.

ЛЕЧЕНИЕ КОРНЯ — ТРЕТЬЯ форма языка, равная цепочке и развилке:

    ("каждый", (разбить,), (внутренние шаги,), (собрать,))

«разбить» — примитив строка -> список (обычно «слова»),
внутренние шаги — цепочка над ЭЛЕМЕНТОМ (та же честность: None
элемента глушит элемент, не программу), «собрать» — примитив
список -> строка (обычно «склей»). Внутренние шаги НАХОДИТ САМ
ПОИСК (рекурсивный вызов forge_search._find_locked) — по парам
«элемент = ответ-кусок», выведенным из МАТЕРИАЛА примеров
(«кот дом = т м» -> («кот», «т»), («дом», «м»)): система сама
сводит каждый элемент к его части ответа и ищет внутреннюю
программу тем же механизмом, что и внешнюю — НИ ОДНОГО нового
предметного словаря, честность та же (точность, свежая пара,
тождество, различитель проб).

Честность формы:

- НЕ идентичность: «каждый» обязан вернуть ответ, отличный от
  входа (внутренние шаги — не тождество хотя бы на одном
  элементе материала; фильтр Идентичности нет — элементы
  обязаны МЕНЯТЬСЯ: «кот» -> «К», не «кот» -> «кот»);
- ФИЛЬТР ПРИМЕНИМОСТИ (расширение одного лишь случая развилки
  из этапа 428 «опора не ветвится»): «каждый» НЕ опора, НЕ
  судья развилки, НЕ вложенный «каждый» — композиция с ними
  не монтируется (нет двойной работы и лжи о структуре);
- внутренние шаги идут по базовым примитивам языка (как любая
  программа кузницы — самодостаточность записи, инвариант
  этапа 158).

Кирпичики модуля (по методике: вход, выход, функция):

- is_each(program) -> bool — форма программы: «каждый»?;
- split_prim(program) -> (разбить, внутренние, собрать) — части;
- parse_pairs(subject, examples) -> (батарея элемента, собрать,
  разбить) / None — элементные пары из материала примеров;
- find(subject, examples, skills, budget) -> (статус, данное):
  («ок», программа) / («пара», (N, имена)) / («мало», None) /
  («не нашлось», None) — те же валюты статусов, что у плоского
  поиска и развилки;
- apply_each(program, value) -> значение / None — исполнение;
- name(program) -> «каждый: слова -> последняя -> склей»;
- to_json(program) / from_json(data) — сериализация реестра.

Модуль — чистая форма языка: знает язык кузницы и её поиск;
ни про фразу, ни про состояние, ни про файлы он не знает.
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

_Example = Tuple[str, str]

# Пул примитивов-разделителей (строка -> список) и сборщиков
# (список -> строка). Рукописные ПОЗИЦИИ языка, не предметный
# словарь: поиск выбирает пару сам по материалу (как константы).
_SPLITTERS = ("слова",)
_JOINERS = ("склей", "слитно")


def is_each(program) -> bool:
    """Программа — поэлементная форма? (кортеж из четырёх,
    голова — маркер «каждый»)."""
    return (isinstance(program, tuple) and len(program) == 4
            and program[0] == "каждый"
            and isinstance(program[1], tuple)
            and isinstance(program[2], tuple)
            and isinstance(program[3], tuple))


def split_prim(program):
    """Части формы: (разбить, внутренние шаги, собрать)."""
    _marker, splitter, inner, joiner = program
    return splitter, inner, joiner


def apply_each(program, value):
    """Исполнение формы: значение / None.

    Разбить -> к каждому элементу внутренние шаги (None элемента
    глушит ВСЮ программу — как None примера у плоского поиска:
    программа неприменима, не выдумываем) -> собрать в ответ.
    Пустой список после разбития — неприменимость (та же
    честность, что у примитивов: пустой результат — None).
    """
    from .forge_lang import apply_step, apply_steps

    splitter, inner, joiner = split_prim(program)
    items = apply_step(splitter[0], tuple(splitter[1]), value)
    if not isinstance(items, list) or not items:
        return None
    out = []
    for item in items:
        one = apply_steps(inner, item)
        if one is None:
            return None
        out.append(one)
    if not all(isinstance(one, (str, int)) for one in out):
        return None
    return apply_step(joiner[0], tuple(joiner[1]), out)


# ---- РАЗБОР МАТЕРИАЛА: элементные пары из примеров ----

_HEAD = re.compile(r"\bкажд\w*\b")


def _pair_of(parts: List[str], expected: str) -> Optional[str]:
    """Сборщик по стороне материала: «склей» (части через пробел)
    либо «слитно» (части без пробела); ни один — None."""
    from .forge_lang import apply_step

    for one in _JOINERS:
        if apply_step(one, (), parts) == expected:
            return one
    return None


def parse_pairs(examples: List[_Example]) -> Optional[Tuple[
        List[_Example], str, str]]:
    """Элементные пары из материала: (батарея, собрать, разбить).

    Честное сопоставление (без ключевых слов — та же честность,
    что весь проект): элементы входа и ЧАСТИ ответа сверяются
    ЧИСЛОМ и ПОРЯДКОМ. Вход обязан разбиваться на столько слов,
    сколько их в ответе (не так — материал не поэлементный,
    None). Ответ без пробелов (одна часть) — не «каждый»:
    сверять нечем, честный None (свёртки — работа плоского
    поиска). Разбить/собрать — из пула позиций языка: пара
    выбирается та, что воспроизводит стороны материала.

    ЭТАП 434-Б (граница честности, замер пробы ДО): сборщик
    обязан собирать ЧАСТИ ответа В ТОЧНОСТИ («т м» — «склей»,
    «тм» — «слитно»); несовпадение — материал не поэлементный.
    """
    battery: List[_Example] = []
    splitter = "слова"       # единственный разделитель пула
    joiner = ""
    for given, expected in examples:
        items = given.split()
        parts = expected.split()
        if not items or len(parts) != len(items) or len(parts) < 2:
            return None
        this_joiner = _pair_of(parts, expected)
        if this_joiner is None:
            return None  # части не собираются в ответ никакой позицией
        if joiner and joiner != this_joiner:
            return None   # материал собран разными валютами — не форма
        joiner = this_joiner
        battery.extend((item, part)
                       for item, part in zip(items, parts))
    return battery, joiner, splitter


def name(program) -> str:
    """Имя формы для человека: «каждый: слова -> [внутренние] ->
    склей» (внутренние — цепочкой forge_search.describe)."""
    from . import forge_search

    splitter, inner, joiner = split_prim(program)
    inner_text = forge_search.describe(inner) if inner else ""
    return "каждый: {} -> [{}] -> {}".format(
        splitter[0], inner_text, joiner[0])


def verify(program, examples: List[_Example]) -> bool:
    """Форма воспроизводит ВСЕ примеры (текстом, валюта модулей)."""
    from .forge_lang import to_text

    return all(to_text(apply_each(program, given)) == expected
               for given, expected in examples)


def identity(program, examples: List[_Example]) -> bool:
    """Форма — тождество: ответ каждого примера равен входу
    (внутренние шаги не делают работы — не способность)."""
    return all(apply_each(program, given) == given
               for given, _ in examples)


def behavior(program, probes: List[str]) -> tuple:
    """Поведение формы на пробах (различитель try_subject)."""
    from .forge_lang import to_text

    return tuple(to_text(apply_each(program, probe))
                 for probe in probes)


# ---- ПОИСК ФОРМЫ ----

# Потолки формы (та же валюта, что потолки forge_search).
MAX_INNER = 3          # шагов внутренних цепочек
MIN_ELEMENTS = 3       # элементов в батарее внутреннего поиска


def _inner_applicable(step_name: str) -> bool:
    """Внутренние шаги — базовые примитивы, не формы и не опоры:
    «каждый» не ветвится, не собирается из опор и не вкладывается
    (фильтр применимости — расширение «опора не ветвится» 428)."""
    from . import forge_lang

    if step_name in forge_lang.COMPOSITE:
        return False  # опора — не внутренность (двойной работы нет)
    if step_name not in forge_lang.PRIMITIVES:
        return False
    return True


def find(subject: str, examples: List[_Example],
         skills=None, budget: Optional[Tuple[int, int]] = None
         ) -> Tuple[str, Optional[object]]:
    """Поиск поэлементной формы: («ок», программа) / («пара»,
    (N, имена)) / («мало», None) / («не нашлось», None).

    Гейты те же, что у плоского поиска и развилки (одна валюта
    честности): материал (пар достаточно, входы/ответы различны),
    train/held-out (4+ примеров — последний не участвует),
    точность ВСЕХ примеров, тождество — не работа (форма обязана
    МЕНЯТЬ элементы: внутренние шаги не тождество на батарее),
    различитель проб, канон — кратчайшая внутренняя цепочка.

    Внутренности ищет forge_search._find_locked по элементной
    батарее (рекурсия ОДНА: элементы — строки, их правды — цепочки
    над базовыми примитивами; «каждый» внутри «каждого» не ищется
    — фильтр применимости). skills/budget передаются вниз (опоры
    языка честно работают и внутри элемента; ночь ищет глубже).
    """
    if len(examples) < 2:
        return "мало", None
    if len(set(given for given, _ in examples)) < 2:
        return "мало", None
    if len(set(answer for _, answer in examples)) < 2:
        return "мало", None
    train = examples[:-1] if len(examples) >= 4 else examples
    parsed = parse_pairs(train)
    if parsed is None:
        return "не нашлось", None  # материал не поэлементный
    battery, joiner, splitter = parsed
    if len(set(given for given, _ in battery)) < MIN_ELEMENTS:
        return "мало", None  # элементов мало — правда одна (399)
    if len(set(answer for _, answer in battery)) < MIN_ELEMENTS:
        return "мало", None
    from . import forge_search

    status, payload = forge_search._find_locked(
        "элемент", battery, budget)
    if status == "мало":
        return "мало", None
    if status == "пара":
        count, names = payload
        return "пара", (count, ["каждый: {}".format(one)
                                for one in names])
    if status != "ок":
        return "не нашлось", None
    inner = payload
    if not all(_inner_applicable(name) for name, _c in inner):
        return "не нашлось", None  # внутренность — не форма (фильтр)
    program = ("каждый", (splitter, ()), tuple(inner), (joiner, ()))
    # Гейты формы: точность всех примеров + тождество — не работа.
    if not all(apply_each(program, given) is not None
               and forge_search.to_text(
                   apply_each(program, given)) == expected
               for given, expected in examples):
        return "не нашлось", None
    if all(apply_each(program, given) == given
           for given, _ in examples):
        return "не нашлось", None  # форма возвращает вход — не работа
    # Различитель формы: поведение на пробах плоского материала.
    probes = forge_search._probes(train)
    behavior = tuple(forge_search.to_text(apply_each(program, probe))
                     for probe in probes)
    return "ок", (program, behavior)


def from_flat(steps) -> Optional[tuple]:
    """Плоская программа -> форма «каждый» / None.

    Мост симметрии (канон: плоская правда, если выразима, честнее
    длинной формы — короткая программа остаётся находкой плоского
    поиска): плоская цепочка вида (разбить, ..., собрать) может
    быть перезаписана формой, только если внутренние шаги над
    СПИСКОМ невыразимы поэлементно — иначе форма — лишний слой.
    Здесь НЕ конвертирует (гейт канона в try_subject выбирает
    короче); сохранён для честности различителя форм.
    """
    return None


def find_with_behavior(subject: str, examples: List[_Example],
                       skills=None,
                       budget: Optional[Tuple[int, int]] = None
                       ) -> Tuple[str, Optional[object]]:
    """Поиск формы с поведением на пробах (для различителя
    try_subject: спор «форма против плоской правды» меряется
    на ПРОБАХ, не по имени — та же валюта, что гейт 431)."""
    status, payload = find(subject, examples, skills, budget)
    if status != "ок":
        return status, payload
    return status, payload  # (программа, behavior) уже в payload

def to_json(program) -> list:
    """Форма списками для JSON: [«каждый», разбить, внутренние,
    собрать] (шаги — [имя, [константы]], как у плоской записи)."""
    _marker, splitter, inner, joiner = program
    return ["каждый",
            [splitter[0], list(splitter[1])],
            [[step, list(consts)] for step, consts in inner],
            [joiner[0], list(joiner[1])]]


def from_json(data) -> Optional[tuple]:
    """Форма из JSON: кортеж / None (битая либо устаревшая)."""
    if not isinstance(data, list) or len(data) != 4 \
            or data[0] != "каждый":
        return None
    try:
        splitter = (data[1][0], tuple(data[1][1]))
        inner = tuple((step, tuple(consts))
                      for step, consts in data[2])
        joiner = (data[3][0], tuple(data[3][1]))
    except Exception:
        return None
    if not splitter[0] or not joiner[0]:
        return None
    return ("каждый", splitter, inner, joiner)
