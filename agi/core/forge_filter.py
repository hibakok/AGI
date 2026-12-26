# -*- coding: utf-8 -*-
"""Кузница: форма языка «фильтр» — отбор элементов по вычисленному признаку (этап 441).

КОРЕННАЯ РАНА (экзамен ума, предмет «программирование» — база
0.424.0, 0/1; замер ДО кода — tools/probe439_before.py сцена В
и tools/explore439_truth.py): язык кузницы умеет фильтровать список
по ПРЯМОМУ свойству элемента — «короче(x, n)» режет слова по длине,
«меньше(x, n)» — числа по величине. Но целый класс честных правд
НЕВЫРАЗИМ В ПРИНЦИПЕ: «сколько слов с малым числом согласных:
дом сыр а банк = дом сыр а» — фильтр должен вычислить ПРИЗНАК
каждого слова (согласные -> длина) и СРАВНИТЬ его с порогом;
существующие фильтры сравнивают сам элемент. Правда материала
экзамена — «согласных < 3» (разведка explore439_truth.py:
единственная, согласующаяся со всеми парами и финалом) —
монтируется только этой формой. Диагноз прошлой сессии («нет
примитива „длина меньше k"») был ЛОЖЕН вдвойне: примитив есть,
а правда — не про длину слова.

ЛЕЧЕНИЕ КОРНЯ — ЧЕТВЁРТАЯ форма языка, равная цепочке, развилке
и «каждому»:

    ("фильтр", (разбить,), (внутренние шаги,), (оператор, конст), (собрать,))

Разбить вход (обычно «слова») -> к каждому элементу внутренняя
цепочка ЧИСЛА (согласные -> длина) -> элемент проходит, если число
(оператор) константы («меньше», 3) -> собрать оставшиеся (обычно
«склей»). Поэлементные пары да/нет ВЫВОДИТСЯ ИЗ МАТЕРИАЛА САМА:
элемент входа входит в ответ (да) или не входит (нет) — разбор
тот же, что у «каждого» (число и порядок), но с публичной
частью-«островком»: ответ — подсписок входа в порядке (собранный
из элементов входа).

Честность формы (одна валюта с «каждым» этапа 434):

- НЕ идентичность: фильтр обязан ЧТО-ТО ОТБРОСИТЬ и ЧТО-ТО
  ОСТАВИТЬ (на материале всех примеров: и отброшенные, и
  оставленные слова есть — «сон тень -> сон тень» с внутренним
  признаком, отличным от тождества; фильтр всё оставляющий или
  всё рвущий — не работа);
- ПОЭЛЕМЕНТНЫЕ ПАРЫ — не тождество: внутренняя цепочка обязана
  различать элементы материала (например «согласные» дом/банк:
  2 против 3 — если все числа равны, порог не может выбрать,
  правда не вычисляется);
- внутренние шаги — базовые примитивы языка (никаких опор,
  форм и вложенного «фильтра» — самодостаточность записи,
  инвариант этапа 158);
- РАЗЛИЧИТЕЛЬ ПРОБ: поведение на пробах (форge_search._probes)
  обязано отличать форму от плоской правды, если та существует —
  спор решает ПРОБА, не имя (гейт этапа 431).

Кирпичики модуля (по методике: вход, выход, функция):

- is_filter(program) -> bool — форма программы: «фильтр»?;
- split_prim(program) -> (разбить, внутренние, оператор, собрать);
- apply_filter(program, value) -> значение / None — исполнение;
- parse_pairs(examples) -> (батарея да/нет, собрать, разбить) /
  None — материал в элементные пары «проходит/не проходит»;
- find(subject, examples, skills, budget) -> («ок», (программа,
  behavior)) / («пара», (N, имена)) / («мало», None) /
  («не нашлось», None) — поиск с гейтами честности;
- name(program) -> «фильтр: слова -> [согласные, длина] -> меньше 3
  -> склей» — имя для человека;
- to_json(program) / from_json(data) — сериализация реестра.

Модуль — чистая форма языка: знает язык кузницы и её поиск;
ни про фразу, ни про состояние, ни про файлы он не знает.
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

_Example = Tuple[str, str]

# Пул позиций формы (рукописные ПОЗИЦИИ языка, не предметный
# словарь): разбить (строка -> список), собрать (список -> строка),
# оператор сравнения (число, число -> да/нет) — поиск выбирает
# по материалу, как константы и разделители «каждого».
_SPLITTERS = ("слова",)
_JOINERS = ("склей",)
_OPS = ("меньше", "больше", "не_больше", "не_меньше")

# Числовая цепочка признака — потолок шагов (как MAX_INNER у «каждого»).
MAX_INNER = 2
# Констант порога: диапазон 1..4 (правда «согласных < 3» = k=3).
_MAX_CONST = 4


def is_filter(program) -> bool:
    """Программа — форма «фильтр»? (кортеж из пяти, голова — маркер)."""
    return (isinstance(program, tuple) and len(program) == 5
            and program[0] == "фильтр"
            and isinstance(program[1], tuple)
            and isinstance(program[2], tuple)
            and isinstance(program[3], tuple)
            and isinstance(program[4], tuple))


def split_prim(program):
    """Части формы: (разбить, внутренние шаги, оператор+конст, собрать)."""
    _marker, splitter, inner, op, joiner = program
    return splitter, inner, op, joiner


def apply_filter(program, value):
    """Исполнение формы: значение / None.

    Разбить -> к каждому элементу вычислить ЧИСЛО внутренней
    цепочкой -> оставить элементы, где число проходит оператор ->
    собрать. None элемента или нечисло глушит программу (та же
    честность, что у «каждого»: неприменимость — не выдумка).
    Пустой результат — None (как у примитивов-фильтров: «ничего
    не прошло» — честная неприменимость, не пустой список).
    """
    from .forge_lang import apply_step, apply_steps

    splitter, inner, (op, consts), joiner = split_prim(program)
    items = apply_step(splitter[0], tuple(splitter[1]), value)
    if not isinstance(items, list) or not items:
        return None
    out = []
    for item in items:
        number = apply_steps(inner, item)
        if not isinstance(number, int) or isinstance(number, bool):
            return None
        if not _passes(op, tuple(consts), number):
            continue
        out.append(item)
    if not out:
        return None
    return apply_step(joiner[0], tuple(joiner[1]), out)


def _passes(op: str, consts: Tuple[int, ...], number: int) -> bool:
    """Сравнение порога: число оператор константы («меньше», (3,))."""
    k = consts[0] if consts else 0
    if op == "меньше":
        return number < k
    if op == "больше":
        return number > k
    if op == "не_больше":
        return number <= k
    return number >= k  # «не_меньше»


# ---- РАЗБОР МАТЕРИАЛА: элементные пары да/нет ----

_HEAD = re.compile(r"\b(сколько|какие|перечисли|отбери)\b")


def _items_of(given: str) -> Optional[List[str]]:
    """Слова входа одной валютой с «каждым» (split по пробелам)."""
    words = given.split()
    return words or None


def parse_pairs(examples: List[_Example]) -> Optional[Tuple[
        List[Tuple[str, int]], str, str]]:
    """Материал в элементные пары: (батарея (элемент, 0/1), собрать, разбить) / None.

    Ответ обязан быть ПОДСПИСКОМ входа в порядке (взят из его слов):
    «дом сыр а банк» -> «дом сыр а» — дом/сыр/а проходят (1), банк
    нет (0). Число и порядок, как у «каждого»: ответ собирается из
    элементов входа целиком, иначе материал не фильтровый. Один
    элемент во входах — не материал (фильтр выбирать не из чего).
    """
    battery: List[Tuple[str, int]] = []
    splitter = "слова"
    joiner = ""
    for given, expected in examples:
        items = _items_of(given)
        if not items or len(items) < 2:
            return None
        parts = expected.split()
        if not parts:
            return None
        # Ответ — подсписок входа (поэлементно, в порядке).
        kept: List[str] = []
        verdicts: List[int] = []
        for word in items:
            if word in parts and word not in kept \
                    and parts.count(word) == items.count(word):
                kept.append(word)
                verdicts.append(1)
            else:
                verdicts.append(0)
        if kept != parts:
            return None  # ответ не подсписок входа — не фильтр
        this_joiner = _pair_of(parts)
        if this_joiner is None:
            return None
        if joiner and joiner != this_joiner:
            return None
        joiner = this_joiner
        battery.extend(zip(items, verdicts))
    if not battery:
        return None
    return battery, joiner, splitter


def _pair_of(parts: List[str]) -> Optional[str]:
    """Сборщик по стороне ответа: «склей» (пробел) — единственный
    честный для списков-подписей; слова ответа собираются пробелом."""
    from .forge_lang import apply_step

    for one in _JOINERS:
        if apply_step(one, (), parts) == " ".join(parts):
            return one
    return None


def name(program) -> str:
    """Имя формы для человека: «фильтр: слова -> [согласные, длина] ->
    меньше 3 -> склей» (внутренние — цепочкой forge_describe)."""
    from . import forge_describe

    splitter, inner, (op, consts), joiner = split_prim(program)
    inner_text = forge_describe.describe(inner) if inner else ""
    k = consts[0] if consts else 0
    return "фильтр: {} -> [{}] -> {} {} -> {}".format(
        splitter[0], inner_text, op, k, joiner[0])


def verify(program, examples: List[_Example]) -> bool:
    """Форма воспроизводит ВСЕ примеры (текстом, валюта модулей)."""
    from .forge_lang import to_text

    return all(to_text(apply_filter(program, given)) == expected
               for given, expected in examples)


def _op_variants() -> List[Tuple[str, Tuple[int, ...]]]:
    """Варианты порога: операторы × константы 1.._MAX_CONST."""
    return [(op, (k,)) for op in _OPS for k in range(1, _MAX_CONST + 1)]


def _inner_variants() -> List[tuple]:
    """Варианты внутренней цепочки числа: до MAX_INNER шагов над
    базовыми примитивами языка, дающими ЧИСЛО от строки-элемента.

    Перебор с кэшем развёрток (прецедент forge_search._enumerate):
    шаги применимы к строке (KIND «строка»/«любой»), цепочка
    обязана давать int (не bool) на каждом элементе материала —
    иначе вариант отпадает ДО порога (гейт применимости).
    """
    from . import forge_lang

    prims = []
    for one in forge_lang.PRIMITIVES:
        if one in forge_lang.COMPOSITE:
            continue  # опоры — не внутренность (как у «каждого»)
        kind = forge_lang.KIND.get(one)
        if kind not in ("строка", "любой"):
            continue  # внутренность ест строку-элемент
        prims.append(one)
    variants: List[tuple] = []
    # Глубина 1: один примитив строка -> число.
    for one in prims:
        variants.append(((one, ()),))
    # Глубина 2: примитив строка -> строка/список, затем число.
    for one in prims:
        for two in prims:
            variants.append(((one, ()), (two, ())))
    return variants


def _numbers_ok(inner, battery) -> Optional[List[int]]:
    """Числа признака для элементов батареи / None (цепочка не
    применима или даёт не-число хоть на одном элементе)."""
    from .forge_lang import apply_steps

    numbers = []
    for item, _verdict in battery:
        number = apply_steps(inner, item)
        if not isinstance(number, int) or isinstance(number, bool):
            return None
        numbers.append(number)
    return numbers


def find(subject: str, examples: List[_Example],
         skills=None, budget: Optional[Tuple[int, int]] = None
         ) -> Tuple[str, Optional[object]]:
    """Поиск формы «фильтр»: («ок», (программа, behavior)) / …
    («пара», (N, имена)) / («мало», None) / («не нашлось», None).

    Гейты (одна валюта с «каждым»):

    - материал: пар достаточно, входы/ответы различны, ответ —
      подсписок входа (parse_pairs), у батареи есть и «да», и «нет»
      (иначе фильтр не выбирает);
    - правды-кандидаты: внутренняя цепочка × оператор × константа;
      берутся ТОЛЬКО те, чьи числа на элементах СОВМЕЩАЮТ вердикты
      материала (каждый элемент: число оператор k == вердикт);
    - НЕ идентичность: вердикты материала содержат и 1, и 0
      (проверено до перебора), порог выбирает честно;
    - различитель: правд несколько — спор (пара), одна — гейт
      проб у LIVE-потребителя (try_subject меряет на пробах
      плоского материала; фильтр без плоской правды проходит
      монтированным поведением);
    - канон: кратчайшая внутренность, меньшая константа, «меньше»
      главнее «не_больше» (порядок _OPS).
    """
    if len(examples) < 2:
        return "мало", None
    if len(set(given for given, _ in examples)) < 2:
        return "мало", None
    if len(set(answer for _, answer in examples)) < 2:
        return "мало", None
    parsed = parse_pairs(examples)
    if parsed is None:
        return "не нашлось", None
    battery, joiner, splitter = parsed
    verdicts = [verdict for _item, verdict in battery]
    if 1 not in verdicts or 0 not in verdicts:
        return "не нашлось", None  # фильтр всё берёт либо всё рвёт
    # Поиск правд: внутренность × оператор × константа.
    truths: List[Tuple[tuple, str, int]] = []
    for inner in _inner_variants():
        numbers = _numbers_ok(inner, battery)
        if numbers is None:
            continue
        for op, consts in _op_variants():
            k = consts[0]
            if all((n < k if op == "меньше" else
                    n > k if op == "больше" else
                    n <= k if op == "не_больше" else
                    n >= k) == bool(v)
                   for n, v in zip(numbers, verdicts)):
                truths.append((inner, op, k))
    if not truths:
        return "не нашлось", None
    if len(truths) > 1:
        # Канон: кратчайшая внутренность, «меньше» раньше, меньшее k.
        truths.sort(key=lambda one: (
            len(one[0]), _OPS.index(one[1]), one[2]))
        # Спор правд: различитель проб решает (гейт 431).
        return _choose_truth(subject, examples, truths, joiner)
    inner, op, k = truths[0]
    program = ("фильтр", ("слова", ()), tuple(inner),
               (op, (k,)), (joiner, ()))
    from . import forge_search

    probes = forge_search._probes(examples)
    behavior_tuple = tuple(
        forge_search.to_text(apply_filter(program, probe))
        for probe in probes)
    if not verify(program, examples):
        return "не нашлось", None
    return "ок", (program, behavior_tuple)


def _choose_truth(subject: str, examples: List[_Example],
                  truths: List[Tuple[tuple, str, int]], joiner: str
                  ) -> Tuple[str, Optional[object]]:
    """Спор правд: различитель проб (гейт 431).

    Правды с ОДИНАКОВЫМ поведением на пробах — одна правда (канон
    берёт первую по порядку: кратчайшая внутренность, «меньше»
    главнее); правды с РАЗНЫМ поведением — спор: человек даёт
    различительную пару (возвращается «пара» с именами правд).
    """
    from . import forge_search

    probes = forge_search._probes(examples)
    groups: List[Tuple[tuple, tuple, str, int]] = []
    for inner, op, k in truths:
        candidate = ("фильтр", ("слова", ()), tuple(inner),
                     (op, (k,)), (joiner, ()))
        signature = tuple(
            forge_search.to_text(apply_filter(candidate, probe))
            for probe in probes)
        if not any(signature == seen for _c, seen, _i, _o, _k in groups):
            groups.append((candidate, signature, inner, op, k))
    if len(groups) == 1:
        candidate = groups[0][0]
        signature = groups[1 - 1][1]
        return "ок", (candidate, signature)
    names = [name(candidate) for candidate, _s, _i, _o, _k in groups]
    return "пара", (len(names), names)


def from_flat(steps) -> Optional[tuple]:
    """Плоская программа -> форма «фильтр» / None.

    Мост симметрии с «каждым» (канон: плоская правда честнее —
    «короче(x,3)» уже умеет фильтр по прямой длине; форма нужна
    только невыразимому плоско признаку). Здесь НЕ конвертирует —
    гейт канона в try_subject выбирает короче.
    """
    return None


def find_with_behavior(subject: str, examples: List[_Example],
                       skills=None,
                       budget: Optional[Tuple[int, int]] = None
                       ) -> Tuple[str, Optional[object]]:
    """Поиск формы с поведением на пробах (для различителя)."""
    status, payload = find(subject, examples, skills, budget)
    return status, payload


def to_json(program) -> list:
    """Форма списками для JSON: [«фильтр», разбить, внутренние,
    оператор, собрать] (шаги — [имя, [константы]])."""
    _marker, splitter, inner, op, joiner = program
    return ["фильтр",
            [splitter[0], list(splitter[1])],
            [[step, list(consts)] for step, consts in inner],
            [op[0], list(op[1])],
            [joiner[0], list(joiner[1])]]


def from_json(data) -> Optional[tuple]:
    """Форма из JSON: кортеж / None (битая либо устаревшая)."""
    if not isinstance(data, list) or len(data) != 5 \
            or data[0] != "фильтр":
        return None
    try:
        splitter = (data[1][0], tuple(data[1][1]))
        inner = tuple((step, tuple(consts))
                      for step, consts in data[2])
        op = (data[3][0], tuple(data[3][1]))
        joiner = (data[4][0], tuple(data[4][1]))
    except Exception:
        return None
    if not splitter[0] or not joiner[0]:
        return None
    return ("фильтр", splitter, inner, op, joiner)
