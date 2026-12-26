# -*- coding: utf-8 -*-
"""Кузница: поиск развилки — условное исполнение (этап 428).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe428_before.py): язык
кузницы — только ПЛОСКИЕ конвейеры (цепочка шагов над одним
значением). Работа, зависящая от СВОЙСТВА входа («одно слово —
переверни, несколько — слей»: кот = ток, дом кот = модток),
невыразима НИКАКОЙ композицией примитивов — честный отказ при
живом, различённом материале. Это потолок ВЫРАЗИМОСТИ: сколько
примитивов ни добавляй, условного потока в цепочке нет (прецедент
— этап 164 синтеза: линейный конвейер не умеет «если равны — так,
иначе — иначе»).

ЛЕЧЕНИЕ — РАЗВИЛКА языка (forge_lang.apply_branch): программа
("если", (предикат, константы), да-шаги, нет-шаги). Поиск:
перебор УСЛОВИЙ (цепочек, отвечающих «да»/«нет» на входах —
по ПОВЕДЕНИЮ, не по имени: принцип synbranch), стороны ищутся
ПЛОСКИМ поиском (forge_search.find), развилка собирается и
сверяется на всех примерах и пробах.

ЧЕСТНОСТЬ (гейты, прецеденты живы):

1. ГЕЙТ ОДИНОЧНОЙ СТОРОНЫ (прецедент 413, обязан с первого дня):
   каждая сторона — НЕ МЕНЕЕ MIN_SIDE train-примеров; сторона
   из одного примера — не доказанная развилка, а подгонка.
2. ТОЧНОСТЬ: вся развилка воспроизводит ВСЕ примеры.
3. СВЕЖАЯ ПАРА: при 4+ примерах последний — held-out (та же
   валюта, что плоский поиск).
4. ТОЖДЕСТВО — НЕ РАБОТА: развилка, возвращающая вход на всех
   примерах, способностью не считается (правило 412); НО пустая
   ВЕТВЬ честна, когда работает другая (тождественная сторона
   «5 = 5» — ветвь без шагов, развилка в целом — не тождество).
5. РАЗЛИЧИТЕЛЬ НА ПРОБАХ: развилки, сходящиеся на примерах,
   но расходящиеся на автоматических пробах (forge_search._probes),
   — разные правды: честная просьба пары (валюта гейта 399).
   Одинаковое поведение — канон: кратчайшая развёрнутая цена
   (условие + ветви; опоры в ветвях — своей длиной, forge_rank).

ГРАНИЦЫ ЭТАПА (названы честно): условие — цепочка до
CONDITION_DEPTH шагов над БАЗОВЫМИ примитивами (опора как ветвь
жива, опора как условие — нет: перебор взрывается, живых просьб
замер не показал); сторона — плоская программа (вложенная
развилка — материал следующего этапа по замеру); сторона с
одинаковыми ответами не ищется (константная ветвь «всегда да» —
не выражима без строковых констант; истинные предикатные батареи
уже решает плоский поиск примитивами-вопросами).

Кирпичики модуля (по методике: вход, выход, функция):

- conditions(inputs, consts) -> ((условие, вердикты), ...) —
  условия-кандидаты с разбиением входов (да/нет);
- side_steps(subject, side, skills) -> (ветвь, причина) — ветвь
  стороны: тождественная () / плоская программа / None-причина;
- find(subject, examples, skills) -> («ок», развилка) /
  («пара», (N, имена)) / («мало», None) / («не нашлось», None).

Модуль — чистый поиск развилок: ни про фразу, ни про состояние,
ни про файлы он не знает. Зовётся ПОСЛЕ провала плоского поиска
(шов forge.try_subject: развилка — вторая попытка, не первая).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from .forge_lang import (PRIMITIVES, apply_program, apply_step,
                         is_branch, to_text)
from .forge_search import (MIN_EXAMPLES, _kind_of_state, _probes,
                           _variants, describe)

CONDITION_DEPTH = 2   # шагов в условии (последний отвечает да/нет)
MIN_SIDE = 2          # гейт одиночной стороны: примеров на сторону

_Example = Tuple[str, str]
_Branch = tuple  # ("если", (имя, константы), да-шаги, нет-шаги)

# Причины тупика стороны (для честной диагностики вызова).
SIDE_THIN = "тонко"     # ответы стороны неразличимы (одна правда)
SIDE_PAIR = "пара"      # сторона спорна: две правды на её пробах
SIDE_NONE = "не нашлось"  # плоский поиск стороны не нашёл


def _yes_no(value) -> Optional[bool]:
    """Вердикт значения: «да» -> True, «нет» -> False, иначе None."""
    if value == "да":
        return True
    if value == "нет":
        return False
    return None


def _tail_conditions(values) -> List[Tuple[str, Tuple[int, ...]]]:
    """Предикатные хвосты к промежуточным значениям: шаги, чей ответ
    на ВСЕХ значениях — «да»/«нет» (распознавание по ПОВЕДЕНИЮ,
    не по имени — принцип synbranch этапа 164)."""
    tails = []
    for name in sorted(PRIMITIVES):
        for name_const in _const_variants(name):
            verdicts = tuple(_yes_no(apply_step(name, name_const, one))
                             for one in values)
            if all(v is not None for v in verdicts):
                tails.append((name, name_const))
    return tails


def _const_variants(name: str) -> List[Tuple[int, ...]]:
    """Варианты констант шага для условий: только беспараметрные
    и единичные 1–3 (условие с константой — материал гейтов
    следующего этапа; потолок назван)."""
    from .forge_lang import ARITY

    arity = ARITY.get(name, 0)
    if arity == 0:
        return [()]
    if arity == 1:
        return [(1,), (2,), (3,)]
    return [()]  # двухконстантный шаг условием не судит


def conditions(inputs: List[str]) -> tuple:
    """Условия-кандидаты: ((шаги условия, вердикты по входам), ...).

    Цепочка до CONDITION_DEPTH шагов, чей ответ на ВСЕХ входах —
    «да»/«нет»; вердикты ОБЯЗАНЫ разби́вать входы (есть обе стороны).
    Порядок детерминирован (имена по алфавиту): та же валюта, что
    перебор плоского поиска. Промежуточные значения (шаг до
    предиката) — честный материал: «обрат -> одно_слово» судит
    перевёрнутый вход, не сам."""
    out = []
    seen = set()
    firsts: List[Tuple[tuple, list]] = []
    for name in sorted(PRIMITIVES):
        for const in _const_variants(name):
            values = [apply_step(name, const, one) for one in inputs]
            verdicts = tuple(_yes_no(one) for one in values)
            if all(v is not None for v in verdicts):
                if len(set(verdicts)) == 2:  # разбиение живо
                    steps = ((name, const),)
                    if steps not in seen:
                        seen.add(steps)
                        out.append((steps, verdicts))
                continue
            if CONDITION_DEPTH > 1 and any(v is not None for v in values):
                alive = [one for one in values if one is not None]
                firsts.append((((name, const),), values, alive))
    for head, values, alive in firsts:
        for tail_name, tail_const in _tail_conditions(alive):
            steps = head + ((tail_name, tail_const),)
            verdicts = tuple(
                _yes_no(apply_step(tail_name, tail_const, one))
                if one is not None else None for one in values)
            if all(v is not None for v in verdicts) \
                    and len(set(verdicts)) == 2 and steps not in seen:
                seen.add(steps)
                out.append((steps, verdicts))
    return tuple(out)


def _branch_of(condition, yes, no) -> _Branch:
    """Сборка развилки: условие-голова + ветви."""
    head = condition[0]
    return ("если", (head[0], tuple(head[1])),
            tuple((n, tuple(c)) for n, c in yes),
            tuple((n, tuple(c)) for n, c in no))


def side_steps(subject: str, side: List[_Example], skills,
               budget=None) -> Tuple[
        Optional[tuple], Optional[str]]:
    """Ветвь стороны: (шаги, None) / (None, причина).

    Тождественная сторона (ответ каждого примера равен входу) —
    честная ПУСТАЯ ветвь: работу делает другая сторона, развилка
    в целом — не тождество (гейт целого решает её судьбу). Иначе —
    плоский поиск forge_search.find на примерах стороны (со своими
    гейтами: свежая пары стороны, различитель на её пробах,
    константы из слов просьбы). Причина — для диагностики: сторона
    тонка / спорна / не нашлась."""
    if side and all(given == answer for given, answer in side):
        return (), None
    from . import forge_search

    status, payload = forge_search.find(subject, side, skills=skills,
                                         budget=budget)
    if status == "ок":
        return payload, None
    return None, (SIDE_PAIR if status == "пара" else
                  SIDE_THIN if status == "мало" else SIDE_NONE)


def _verify(branch: _Branch, examples: List[_Example]) -> bool:
    """Развилка воспроизводит ВСЕ примеры (включая свежую пару)."""
    return all(to_text(apply_program(branch, given)) == answer
               for given, answer in examples)


def _is_identity(branch: _Branch, examples: List[_Example]) -> bool:
    """Развилка — тождество: ответ каждого примера равен входу
    (правило этапа 412 — работа не сделана)."""
    return all(to_text(apply_program(branch, given)) == given
               for given, _answer in examples)


def _behavior(branch: _Branch, probes: List[str]) -> tuple:
    """Поведение развилки на пробах: значения ответов кортежем."""
    return tuple(to_text(apply_program(branch, probe))
                 for probe in probes)


def _total_cost(branch: _Branch) -> int:
    """Развёрнутая цена развилки: условие + ветви (опоры — длиной)."""
    from . import forge_rank

    _marker, (name, _consts), yes, no = branch
    return (forge_rank.step_cost(name)
            + forge_rank.cost(yes) + forge_rank.cost(no))


def _condition_name(condition) -> str:
    """Условие глазами человека: «обрат -> одно_слово» (цепочка
    describe, последний шаг — судья)."""
    return describe(condition)


# ---- СЕРИАЛИЗАЦИЯ РАЗВИЛКИ (реестр data/forge.json — JSON не
# умеет кортежи; форма записи — та же четвёрка списками) ----

def to_json(branch: _Branch) -> list:
    """Развилка списком для JSON: ["если", [имя, [константы]],
    [[имя, [константы]], ...], [...]]."""
    _marker, (name, consts), yes, no = branch
    return ["если", [name, list(consts)],
            [[n, list(c)] for n, c in yes],
            [[n, list(c)] for n, c in no]]


def from_json(data) -> Optional[_Branch]:
    """Развилка из записи JSON: кортеж формы / None (битая запись).

    Имена шагов обязаны жить в словаре языка (самодостаточность
    записи — та же валюта, что restore плоских программ)."""
    from .forge_lang import PRIMITIVES

    if not isinstance(data, list) or len(data) != 4 or data[0] != "если":
        return None
    try:
        name, consts = data[1]
        head = (str(name), tuple(int(one) for one in consts))
        if head[0] not in PRIMITIVES:
            return None
        sides = []
        for part in (data[2], data[3]):
            steps = []
            for step_name, step_consts in part:
                if str(step_name) not in PRIMITIVES:
                    return None
                steps.append((str(step_name),
                              tuple(int(one) for one in step_consts)))
            sides.append(tuple(steps))
        return ("если", head, sides[0], sides[1])
    except Exception:  # битая запись не роняет восстановление
        return None


def branch_name(branch: _Branch) -> str:
    """Развилка глазами человека: «если одно_слово: обрат, иначе:
    перевёрнутые -> слитно» (для имён догадок гейта пары)."""
    _marker, (name, consts), yes, no = branch
    head = name if not consts else \
        "{} {}".format(name, " ".join(str(c) for c in consts))
    return "если {}: {}, иначе: {}".format(
        head, describe(yes) or "сам вход", describe(no) or "сам вход")


def find(subject: str, examples: List[_Example],
         skills: Optional[Tuple[Tuple[str, tuple], ...]] = None,
         budget: Optional[Tuple[int, int]] = None
         ) -> Tuple[str, Optional[object]]:
    """Поиск развилки: («ок», развилка) / («пара», (N, имена)) /
    («мало», None) / («не нашлось», None).

    Гейты по порядку: материал (пар достаточно, входы и ответы
    различны — та же валюта, что плоский поиск); train/held-out
    (4+ — последний пример в поиске не участвует); условия по
    ПОВЕДЕНИЮ; гейт одиночной стороны (MIN_SIDE на каждую);
    стороны — плоским поиском; точность всех примеров; тождество —
    не работа; различитель на пробах; канон — кратчайшая цена.
    Спор стороны (две правды на её пробах) при живом разбиении —
    честная «пара» (материал не различает правды стороны)."""
    if len(examples) < MIN_EXAMPLES:
        return "мало", None
    if len(set(given for given, _ in examples)) < MIN_EXAMPLES:
        return "мало", None
    if len(set(answer for _, answer in examples)) < MIN_EXAMPLES:
        return "мало", None
    train = examples[:-1] if len(examples) >= 4 else examples
    inputs = [given for given, _ in train]
    probes = _probes(train)
    candidates = conditions(inputs)
    pairs: List[str] = []
    survivors: List[Tuple[_Branch, tuple]] = []
    seen = set()
    for condition, verdicts in candidates:
        yes_side = [train[i] for i, v in enumerate(verdicts) if v]
        no_side = [train[i] for i, v in enumerate(verdicts) if not v]
        if len(yes_side) < MIN_SIDE or len(no_side) < MIN_SIDE:
            continue  # гейт одиночной стороны (прецедент 413)
        yes, yes_fail = side_steps(subject, yes_side, skills, budget)
        if yes is None:
            if yes_fail == SIDE_PAIR and len(pairs) < 3:
                pairs.append("ветка-да «{}»".format(
                    _condition_name(condition)))
            continue
        no, no_fail = side_steps(subject, no_side, skills, budget)
        if no is None:
            if no_fail == SIDE_PAIR and len(pairs) < 3:
                pairs.append("ветка-нет «{}»".format(
                    _condition_name(condition)))
            continue
        branch = _branch_of(condition, yes, no)
        if not _verify(branch, examples):
            continue
        if _is_identity(branch, examples):
            continue
        key = (verdicts, branch[2], branch[3])
        if key in seen:
            continue
        seen.add(key)
        survivors.append((branch, _behavior(branch, probes)))
    if not survivors:
        if pairs:
            return "пара", (len(pairs) + 1, pairs[:3])
        return "не нашлось", None
    groups: dict = {}
    for branch, behavior in survivors:
        groups.setdefault(behavior, []).append(branch)
    if len(groups) > 1:
        names = [branch_name(min(pool, key=_total_cost))
                 for pool in groups.values()]
        return "пара", (len(groups), names[:3])
    pool = groups[next(iter(groups))]
    canonical = min(pool, key=lambda one: (_total_cost(one), repr(one)))
    return "ок", canonical
