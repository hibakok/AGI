# -*- coding: utf-8 -*-
"""Кузница: мета-поиск — якорь конца (этап 435).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe435_before.py, 15/15 сцен;
фронт «генеральный синтез», Наработки/ЗАДАЧА_генеральный_синтез.md,
шаг 5, остаток (б)). Две стены, измеренные разведками сессии 233
(tools/diag435*.py, живые пробы поиска на батарее шестишаговой
правды «сумма цифр чётного произведения»):

1. ПОТОЛОК ГЛУБИНЫ: правда ШЕСТЬЮ шагами живых примитивов (числа
   -> больше 2 -> чётные -> произведение -> к_строке ->
   сумма_цифр) не выразима ни живому потолку (4), ни ночному (5):
   молчание живо, правда выразима и минимальна, 6 > 5.
2. СЛЕПОТА ЛУЧА НА ОБМАНЧИВОМ МАТЕРИАЛЕ: ответ «6» совпадает
   с последней цифрой входа — СОТНИ дешёвых состояний совпадают
   с ответом напрямую (+100) на каждом уровне, честный путь
   (24 -> '6' за сумма_цифр) тонет: плоская глубина 6–7 с лучом
   ×64 (7680) правду НЕ находит. Ширина не лечит — ранг слеп
   к шагу РАЗМЫКАЮЩЕМУ совпадение (24 не равно 6, но сумма_цифр
   от 24 — уже 6).

ЛЕЧЕНИЕ КОРНЯ — ЯКОРЬ КОНЦА: сверка с ответом идёт СКВОЗЬ якорный
шаг (замер разведки-9: ранг «сумма_цифр(значение) == ответ» даёт
честному пути +100 на уровне 4 — флот якорных кандидатов мал,
правда выживает; прямой ранг там же давал ноль):

    программа = ПРЕФИКС (до 3) + ДЫРА (до 4) + ЯКОРЬ (1)

- ПРЕФИКС — цепочка от входов примеров (уровень 1 — все шаги,
  рост из зоркого луча): кандидаты — ЧИСЛОВОЙ материал (списки
  чисел и числа), чьи значения не совпадают текстом с ответами
  (совпавшие — работа конца, её ищет плоский поиск);
- ДЫРА — перебор от значений префикса, где СВЕРКА И РАНГ якорные:
  состояние ценится не за прямое совпадение с ответом (обманчивый
  флот), а за совпадение СКВОЗЬ якорный шаг (сумма_цифр,
  прибавить k, умножить k — шаги, чей конец размывает совпадение);
- ЯКОРЬ — сам шаг в хвосте программы: найденная дыра + якорь
  составляют целую правду (до 3 + 4 + 1 = 8 шагов).

Гейты ТЕ ЖЕ четыре (точность всех примеров, свежая пара при 4+,
тождество — не работа, различитель на автоматических пробах);
канон прежний (развёрнутая цена, короче — честнее, константы из
слов просьбы). Правило этапа 405 исполнено системой: собрать
правду из имеющихся ДО добавления нового — прежде исполнял
человек, теперь ночь.

Живая дорога НЕ зовётся вовсе (побитово прежняя — ночь не ждёт
ответа, прецедент этапа 432). Потолки названы числами: префиксы —
PREFIX_MAX (ранг зоркого луча + фильтр материала), дыра —
HOLE_BEAM/HOLE_DEPTH, якоря — ANCHORS.

Кирпичики модуля (по методике: вход, выход, функция):

- find(subject, examples, skills) -> (статус, данное):
  («ок», шаги) / («пара», (N, имена)) / («не нашлось», None) —
  те же валюты статусов, что у плоского поиска, развилки, «каждый»;
- _prefixes(givens, consts, answers) -> ((шаги, значения), ...) —
  кандидаты префикса (числовой материал, уровни 1–3);
- _anchor_hole(inputs, answers, consts) -> ((дыра, хвост), ...) —
  дырные программы с якорным рангом и якорным хвостом;
- _survivors / _decide — целые правды и их гейты.

Модуль — мета-поиск кузницы: знает язык, поиск и ранг; ни про
фразу, ни про состояние, ни про консоль не знает. Зовётся forge.
try_subject ТОЛЬКО ночным бюджетом (этап 435: живая дорога
прежняя — ночной бюджет открывает дорогу якорю).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from .forge_lang import PRIMITIVES, apply_step, apply_steps, to_text

_Example = Tuple[str, str]

# Потолки мета-поиска (та же валюта, что BEAM/MAX_DEPTH поиска).
SEED_BEAM = 32     # зоркий луч над уровнем (семена роста префиксов)
FORWARD_EXHAUST = 360  # состояний уровня роста префиксов (вставка)
PREFIX_MAX = 48    # префикс-кандидатов на батарею
HOLE_DEPTH = 4     # шагов дыры (после префикса)
HOLE_BEAM = 240    # ширина якорного луча дыры (замер разведки-9)
HOLE_CONSTS = (1, 2, 3)  # константы дыры (узкие — замер разведки)

# Якоря конца: шаги, размывающие прямое совпадение с ответом.
# Порядок детерминирован; каждый якорь — честный кандидат хвоста.
ANCHORS = (
    ("сумма_цифр", ()),
    ("прибавить", (1,)),
    ("прибавить", (2,)),
    ("прибавить", (3,)),
    ("умножить", (2,)),
    ("умножить", (3,)),
)


def find(subject: str, examples: List[_Example],
         skills: Optional[Tuple[Tuple[str, tuple], ...]] = None
         ) -> Tuple[str, Optional[tuple]]:
    """Мета-поиск: («ок», шаги) / («пара», (N, имена)) /
    («не нашлось», None).

    skills — принятые умения ((предмет, шаги), ...): на время
    поиска привязываются шагами языка (bind), после — снимаются
    (unbind) — та же честность, что у forge_search.find.
    """
    from .forge_composite import bind, unbind

    bound: List[str] = []
    try:
        for name, steps in (skills or ()):
            if name == subject:
                continue  # сам искомый — не опора себе
            if bind(name, steps):
                bound.append(" ".join(name.split()))
        return _find_locked(subject, examples)
    finally:
        for name in bound:
            unbind(name)


def _find_locked(subject: str,
                examples: List[_Example]) -> Tuple[str, Optional[tuple]]:
    """Сам мета-поиск (живой словарь опор уже привязан)."""
    from . import forge_search

    if len(examples) < forge_search.MIN_EXAMPLES:
        return "не нашлось", None
    if len(set(one for one, _ in examples)) \
            < forge_search.MIN_EXAMPLES:
        return "не нашлось", None
    if len(set(one for _, one in examples)) \
            < forge_search.MIN_EXAMPLES:
        return "не нашлось", None
    train = examples[:-1] if len(examples) >= 4 else examples
    consts = forge_search.consts_of(subject, examples)
    answers = [answer for _, answer in train]
    prefixes = _prefixes([given for given, _ in train], consts,
                         answers)
    if not prefixes:
        return "не нашлось", None
    survivors = _survivors(prefixes, answers, examples)
    if not survivors:
        return "не нашлось", None
    return _decide(subject, examples, train, survivors)


def _freeze(value):
    """Значение в ключ: список -> кортеж (хешируемый)."""
    if isinstance(value, list):
        return tuple(value)
    return value


def _key(values) -> tuple:
    """Ключ значений: наблюдательная эквивалентность по значениям."""
    return tuple(_freeze(one) for one in values)


def _kind_of(values) -> str:
    """Род значений: «строка»/«список»/«число»/«любой»."""
    kinds = set()
    for value in values:
        if isinstance(value, str):
            kinds.add("строка")
        elif isinstance(value, list):
            kinds.add("список")
        elif isinstance(value, int):
            kinds.add("число")
    if len(kinds) == 1:
        return kinds.pop()
    return "любой"


def _is_number(value) -> bool:
    """Значение — числовой материал: число ИЛИ список чисел."""
    if isinstance(value, int) and not isinstance(value, bool):
        return True
    return (isinstance(value, list) and bool(value)
            and all(isinstance(one, int) and not isinstance(one, bool)
                    for one in value))


def _grow(states, consts, seen: set) -> list:
    """Один уровень перебора: ((значения, шаги), ...) -> кандидаты.

    Неприменимый шаг на любом входе — состояние не растёт (None
    рвёт программу — та же честность, что у поиска). Дедупликация
    по значениям — сквозная (seen), порядок — детерминизм.
    """
    from . import forge_search

    grown = []
    for state, steps in states:
        kind = _kind_of(state)
        for name, const in forge_search._variants(kind, consts):
            new = tuple(apply_step(name, const, value)
                        for value in state)
            if any(value is None for value in new):
                continue
            key = _key(new)
            if key in seen:
                continue
            seen.add(key)
            grown.append((new, steps + ((name, const),)))
    return grown


def _keep(states, answers: List[str]) -> list:
    """Числовой материал без совпадений с ответами: ((шаги,
    значения), ...).

    Граница этапа 435 названа: куски собираются над числами и
    списками чисел (строковые глубины — плоский поиск и «каждый»,
    расширение — следующий этап). Совпадение значения с ответом —
    работа КОНЦА программы: плоский поиск таких находил всегда
    (у него ответ — финал), префикс с таким значением — двойная
    работа, не работа.
    """
    out = []
    for state, steps in states:
        if _kind_of(state) == "любой":
            continue  # смешанные роды — шаги дыры не применить
        if not all(_is_number(value) for value in state):
            continue  # не числовой материал — граница этапа
        if any(to_text(value) in answers for value in state):
            continue  # значение уже ответ — это конец, не начало
        out.append((tuple(steps), state))
    return out


def _prefixes(givens: List[str], consts: Tuple[int, ...],
              answers: List[str]) -> tuple:
    """Кандидаты префикса: ((шаги, значения на входах), ...).

    Уровень 1 — все применимые шаги; рост уровней 2–3 — из зоркого
    луча (SEED_BEAM) над прошлым уровнем: луч выбирает ПРОДОЛЖЕНИЯ
    (его ранг силён у середин списочных батарей — замер зоркого
    луча этапа 433), потолок вставки FORWARD_EXHAUST держит
    перебор. Кандидаты — числовой материал (_keep) рангом зоркого
    луча (детерминизм: ранг, потом вставка), потолок PREFIX_MAX.
    """
    from . import forge_rank

    start = (tuple(givens), ())
    seen = {_key(start[0])}
    level = _grow([start], consts, seen)[:FORWARD_EXHAUST]
    kept = _keep(level, answers)
    for _depth in (2, 3):
        seeds = [(state, steps)
                 for state, steps in forge_rank.beam(
                     [(_key(state), state, steps)
                      for state, steps in level],
                     answers, SEED_BEAM).values()]
        level = _grow(seeds, consts, seen)[:FORWARD_EXHAUST]
        if not level:
            break
        kept = kept + _keep(level, answers)
    ranked = sorted(
        kept, key=lambda one: (
            -(forge_rank.score(one[1], answers)
              + forge_rank.lookahead(one[1], answers, {})),
            one[0]))
    out = []
    keys = set()
    for steps, state in ranked[:PREFIX_MAX]:
        key = _key(state)
        if key in keys:
            continue  # одна правда — один кандидат (первый дешевле)
        keys.add(key)
        out.append((steps, state))
    return tuple(out)


def _anchor_text(value, anchor: Tuple[str, tuple]) -> Optional[str]:
    """Текст значения СКВОЗЬ якорный шаг (к_строке -> якорь) / None.

    Якорь применяется к тексту значения (состав целой программы:
    дыра -> к_строке -> якорь; для строк к_строке — тождество,
    шаг бесплатный).
    """
    text = to_text(value)
    if text is None:
        return None
    name, const = anchor
    return to_text(apply_step(name, const, text))


def _anchor_hits(state, answers: List[str]) -> int:
    """Сколько якорей сводят ВСЕ дорожки состояния к ответам."""
    hits = 0
    for anchor in ANCHORS:
        if all(_anchor_text(value, anchor) == answer
               for value, answer in zip(state, answers)):
            hits += 1
    return hits


def _anchor_partial(state, answers: List[str]) -> int:
    """Лучший частичный якорный матч (дорожек из всех якорей)."""
    best = 0
    for anchor in ANCHORS:
        hits = sum(1 for value, answer in zip(state, answers)
                   if _anchor_text(value, anchor) == answer)
        best = max(best, hits)
    return best


def _anchor_hole(inputs, answers: List[str],
                 consts: Tuple[int, ...]) -> List[tuple]:
    """Дырные программы с якорным рангом: ((шаги, якорь), ...).

    Перебор как у поиска (применимость на всех входах, сквозная
    дедупликация), но РАНГ И СВЕРКА — ЯКОРНЫЕ: полный якорный матч
    (+100) ценится выше прямого совпадения (обманчивый флот —
    замер раны 2), частичный (+10) — слабый сигнал продолжения.
    Круговой отбор по родам (круг не топится чужим родом — урок
    живого замера этапа 426). Найденная дыра + якорь = хвост.
    """
    from . import forge_search

    start = (tuple(inputs), ())
    seen = {_key(start[0])}
    level = [start]
    found: List[tuple] = []
    for _depth in range(HOLE_DEPTH):
        grown = _grow(level, consts, seen)
        if not grown:
            break
        # круговой отбор по родам: ранг якорный, детерминизм вставки
        by_kind: dict = {}
        for state, steps in grown:
            hits = _anchor_hits(state, answers)
            rank = -(hits * 100 if hits else
                     _anchor_partial(state, answers) * 10)
            by_kind.setdefault(_kind_of(state), []).append(
                (rank, state, steps))
        for pool in by_kind.values():
            pool.sort(key=lambda one: one[0])
        picked = []
        while len(picked) < HOLE_BEAM:
            took = False
            for kind in sorted(by_kind):
                pool = by_kind[kind]
                if pool:
                    _rank, state, steps = pool.pop(0)
                    picked.append((state, steps))
                    took = True
                    if len(picked) >= HOLE_BEAM:
                        break
            if not took:
                break
        level = picked
        for state, steps in grown:
            for anchor in ANCHORS:
                if all(_anchor_text(value, anchor) == answer
                       for value, answer in zip(state, answers)):
                    # хвост: якорь требует строку — числовой финал
                    # дыры идёт через к_строке (для строки он
                    # тождество, шаг бесплатный)
                    if all(isinstance(value, str) for value in state):
                        tail = (anchor,)
                    else:
                        tail = (("к_строке", ()), anchor)
                    found.append((tuple(steps), tail))
    return found


def _survivors(prefixes: tuple, answers: List[str],
               examples: List[_Example]) -> list:
    """Целые правды: префикс + дыра + якорь, верные на ВСЕХ
    примерах батареи (включая свежую пару — held-out)."""
    survivors = []
    seen = set()
    for prefix, inputs in prefixes:
        for hole, tail in _anchor_hole(inputs, answers, HOLE_CONSTS):
            full = tuple(prefix) + tuple(hole) + tuple(tail)
            if full in seen:
                continue
            seen.add(full)
            if all(to_text(apply_steps(full, given)) == expected
                   for given, expected in examples):
                survivors.append(full)
    return survivors


def _decide(subject: str, examples: List[_Example],
            train: List[_Example], survivors: list
            ) -> Tuple[str, Optional[tuple]]:
    """Гейты целой правды: тождество, различитель, канон.

    Те же четыре гейта, что у плоского поиска (различитель судит
    ВСЕ выжившие ДО гейта цены — урок 431), канон прежний:
    развёрнутая цена, число шагов, алфавит; константы из слов
    просьбы честнее выдуманных (_prefer_subject).
    """
    from . import forge_composite, forge_describe, forge_rank, \
        forge_search

    survivors = [one for one in survivors
                 if not forge_search._is_identity(one, examples)]
    if not survivors:
        return "не нашлось", None
    probes = forge_search._probes(train)
    groups: dict = {}
    for steps in survivors:
        groups.setdefault(
            forge_search._behavior(steps, probes), []).append(steps)
    if len(groups) > 1:
        pools = sorted(
            groups.values(),
            key=lambda pool: (min(forge_rank.cost(one)
                                  for one in pool), repr(pool[0])))
        names = [forge_describe.describe(
            min(pool, key=lambda one: (forge_rank.cost(one),
                                        repr(one))))
            for pool in pools]
        return "пара", (len(groups), names[:3])
    subject_numbers = forge_search._subject_numbers(subject)
    pool = [tuple((name, tuple(const)) for name, const in one)
            for one in groups[next(iter(groups))]]
    flattened = []
    for one in pool:
        flat = forge_composite.flatten(one)
        if flat is not None and all(name in PRIMITIVES
                                    for name, _const in flat):
            flattened.append(flat)
    candidates = flattened or pool
    canonical = min(candidates,
                    key=lambda one: (forge_rank.cost(one), len(one),
                                     repr(one)))
    canonical = forge_search._prefer_subject(
        canonical, subject_numbers, examples, probes)
    return "ок", canonical
