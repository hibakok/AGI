# -*- coding: utf-8 -*-
"""Кузница: ранжирование поиска — зоркий луч и опоры (этапы 427, 433).

Гигиена потолка 500 строк (методика «файл растёт — делим»,
прецедент — syndoors из synthesis.py): поиск forge_search вырос
над потолком с кругом опор бутстрапа — сюда выехал ВЕСЬ ранг
состояний (очки сверки с ответом, круг опор с взглядом вперёд,
отбор кругами по родам) и цены шагов (развёрнутая цена опоры).

ЭТАП 427 (бутстрап): принятые умения — составные шаги поиска
(forge_lang.COMPOSITE); их продолжения живут в СВОЁМ круге отбора
луча (PILLAR_BEAM мест): «слова -> длиннее 2» и опора-умение дают
одинаковые значения (наблюдательная эквивалентность), но их
ПРОДОЛЖЕНИЯ различны — без своего круга луч 120 топит опорные
состояния примитивным шумом (рана живого замера пробы 427).

ЭТАП 433 (ЗОРКИЙ ЛУЧ — коренная рана слепоты, замер ДО кода —
tools/explore433_beam.py): взгляд вперёд был привилегией ТОЛЬКО
круга опор (и только беспараметрных шагов), все остальные
состояния луча ранжировались СЛЕПО — род значения даёт лишь
«правильный род», а список-кандидат «3 6» перед «суммой» не
видел ответа «9» за шагом. Замер разведки ДО кода: правда
«сумма двух самых больших длин слов» — ПЯТЬ шагов из существующих
примитивов (слова -> длины -> сортировка -> с_конца 2 -> сумма)
— тонет в примитивном шуме, луч 120 её не держит; ночная смена
глубиной 5 с прежним рангом тоже её не находит. «deep»-молчания
этапа 432 назывались «доказанным пределом языка» — разведка
опровергла это КОДОМ: это СЛЕПОТА РАНГА, не предел языка.
ЛЕЧЕНИЕ: (1) reach_texts раскрывает константные шаги радиуса-1
(взгляд «с_конца 2» видит хвост «3 6», «сумма» — «9» за шаг),
(2) lookahead открыт ВСЕМ срезаемым состояниям луча (не только
кругу опор) с общим кэшем reach (дорогая развёртка — один раз
на уникальное значение; слова-списки равных длин кэш склеивает).
Правда по-прежнему решается примерами и различителем; ранг
лишь выбирает продолжения — теперь не слепой.

Кирпичики модуля (по методике: вход, выход, функция):

- score(state, expected, steps) -> int — очки состояния:
  сверки с ответом (100), род значения (10), опорный шаг (бонус);
- reach_texts(value, consts) -> set — тексты, достижимые за 1–2
  шага (радиус-1 с константами, радиус-2 беспараметрный);
- lookahead(state, expected, reach) -> int — бонус близости
  к правде для ЛЮБОГО состояния (кэш reach);
- step_cost(name) -> int — развёрнутая цена шага (опора = её длина);
- cost(steps) -> int — развёрнутая цена программы;
- beam(grown, expected) -> dict — луч уровня (круг опор + роды,
  все ранжируются очками + взглядом вперёд).

Модуль — чистый ранг: ни про фразу, ни про состояние он не знает;
живой словарь опор читает через forge_lang.COMPOSITE ( bind/unbind
делает поиск, ранг лишь смотрит).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from .forge_lang import PRIMITIVES, apply_step, to_text
from .forge_search import (ARITY, BEAM, PILLAR_BEAM, PILLAR_BONUS,
                           LOOKAHEAD_BONUS)

# Ранг — модуль поиска импортируется циклично? Нет: forge_search
# импортирует ранг (вниз), ранг НЕ импортирует forge_search вверх
# (константы — из forge_search допустимы циклом импортов Python:
# модуль грузится частично; безопаснее продублировать потолки тут
# нельзя — единый источник. Решение: ранг зовёт forge_search ЛЕНИВО
# внутри функций (import в теле), константы — параметры вызова).


def _composite_names() -> tuple:
    """Живые составные шаги поиска (имена привязанных умений)."""
    from . import forge_lang

    return tuple(forge_lang.COMPOSITE)


def _kind_of_state(state: tuple) -> str:
    """Род значений состояния: «строка»/«список»/«число»/«любой»."""
    from .forge_search import _kind_of_state as kind

    return kind(state)


def score(state: tuple, expected: List[str], steps=None) -> int:
    """Очки состояния луча: сверки с ответом + род значения.

    Род меряется ПО ОТВЕТУ (не глобально): «3 3» — список, «20» —
    число, «мод» — строка; состояние того же рода — ближе к правде
    (ранжирование честно при смешанных ответах батареи). Пробные
    позиции состояния в ранге не участвуют — пробы не примеры.

    ЭТАП 427: опорная цепочка (шаги содержат принятые умения) —
    опыт программы: равное примитивному шуму значение честнее
    продолжать ОПОРОЙ (бонус PILLAR_BONUS за каждый опорный шаг —
    иначе 94 равноранговых опорных кандидата на 30 мест круга
    решал порядок появления, а не путь к правде).
    """
    value_score = 0
    for value, answer in zip(state, expected):
        if to_text(value) == answer:
            value_score += 100
        elif " " in answer and isinstance(value, list):
            value_score += 10
        elif " " not in answer and answer.isdigit() \
                and isinstance(value, int):
            value_score += 10
        elif " " not in answer and not answer.isdigit() \
                and isinstance(value, str):
            value_score += 10
    if steps:
        for name, _consts in steps:
            if name in _composite_names():
                value_score += PILLAR_BONUS
    return value_score


def step_cost(name: str) -> int:
    """Развёрнутая цена шага: примитив — 1, опора — её длина.

    Программа с опорой честно длиннее — цена меряется развёрнутыми
    базовыми шагами (опора из 2 шагов стоит 2): «короче — честнее»
    не даёт длинным опорным цепочкам ложного преимущества.
    """
    from . import forge_lang

    if name in forge_lang.COMPOSITE:
        return len(forge_lang.COMPOSITE[name])
    return 1


def cost(steps) -> int:
    """Развёрнутая цена программы: сумма цен шагов."""
    return sum(step_cost(name) for name, _consts in steps)


def reach_texts(value, consts=(1, 2, 3)) -> set:
    """Тексты, достижимые из значения за 1–2 шага (зоркий луч, 433).

    Радиус-1: беспараметрные И константные шаги (константы 1–3 —
    всегда присутствующие константы поиска, детерминизм от батареи
    не зависит). Радиус-2: только ЧЕСТНАЯ узкая весть — свёртки и
    текстовые хвосты (сумма/минимум/максимум/произведение/длина/
    первая/последняя/к_строке/склей/слитно) после любого первого
    шага: список «3 6 1» видит «9» за «сумму», хвост «3 6» — за
    «с_конца 2» радиусом-1. Цена развёртки — сотые секунды
    (замер: ~76 первых значений × ~12 хвостов против 40×30
    полного перебора). Правда решается примерами и различителем;
    ранг лишь выбирает продолжения.
    """
    texts = set()
    firsts = {}
    for name in sorted(PRIMITIVES):
        arity = ARITY[name]
        variants = [()] if arity == 0 else (
            [(one,) for one in consts] if arity == 1 else [])
        for const in variants:
            one = apply_step(name, const, value)
            if one is not None:
                firsts[(name, const)] = one
                text = to_text(one)
                if text is not None:
                    texts.add(text)
    # Радиус-2: узкая весть хвостов (свёртки и текстовые хвосты).
    for mid in firsts.values():
        for name in sorted(PRIMITIVES):
            if name not in _TAILS:
                continue
            two = apply_step(name, (), mid)
            if two is not None:
                text = to_text(two)
                if text is not None:
                    texts.add(text)
    return texts


# Хвосты радиуса-2: свёртки и текстовые хвосты (узкая весть —
# цена развёртки без потери зоркости на списках, где правды тонут).
_TAILS = {
    "сумма", "минимум", "максимум", "произведение", "длина",
    "первая", "последняя", "к_строке", "склей", "слитно", "обрат",
}


def lookahead(state: tuple, expected: List[str],
              reach: Optional[dict] = None) -> int:
    """Бонус «шаг-два до правды» для состояния (зоркий луч, 433).

    Прежде бонус жил только в круге опор (рана слепоты луча —
    замер tools/explore433_beam.py: правда «сумма двух самых
    больших длин слов» — 5 существующих шагов — тонула в шуме,
    список «3 6» не видел ответа «9» за «суммой»). ЭТАП 433:
    взгляд вперёд открыт ВСЕМ срезаемым состояниям — ранг знает,
    что состояние за шаг-два до правды, и держит его в луче.
    reach — кэш {замороженное значение: достижимые тексты} от
    beam: дорогая развёртка считается один раз на уникальное
    значение (списки-слова равны — кэш их склеивает).
    """
    first = state[0]
    answer = expected[0]
    if reach is not None:
        key = first if not isinstance(first, list) \
            else tuple(first)
        if key not in reach:
            reach[key] = reach_texts(first)
        return LOOKAHEAD_BONUS if answer in reach[key] else 0
    return LOOKAHEAD_BONUS if answer in reach_texts(first) else 0


def beam(grown: List[Tuple[tuple, tuple, tuple]],
         expected: List[str], width: Optional[int] = None,
         reach: Optional[dict] = None) -> dict:
    """Луч уровня: круг опор + круговой отбор по родам (детерминизм).

    Ранг внутри круга — очки (score) + взгляд вперёд (lookahead —
    ЭТАП 433: ВСЕМ срезаемым состояниям, не только кругу опор);
    отбор — кругами: сначала PILLAR_BEAM мест опорным состояниям
    (опыт программы честнее равного шума), потом круговой по родам
    до BEAM (каждый род держит представительство — промежуточный
    список не топится числами, урок живого замера этапа 426).
    Опор нет — круг пуст, луч побитово прежний (этап 426: бутстрап
    не случился — поведение не меняется).

    ЭТАП 432 (ночная смена): width — ширина луча вызова (живой
    потолок BEAM — по умолчанию; ночной возврат к молчаниям ищет
    шире). Ранг и круги те же — растёт объём, не честность.

    ЭТАП 433: reach — кэш {замороженное значение: достижимые
    тексты} на ВЕСЬ поиск (передаётся _enumerate): развёртка
    считается один раз на уникальное значение за все уровни
    (замер: 1655 уникальных значений на батарее окна 427 — кэш
    уровня считал бы их до 7 раз).
    """
    if reach is None:
        reach = {}
    cap = BEAM if width is None else width
    by_kind: dict = {}
    by_pillar: List[Tuple[int, tuple, tuple, tuple]] = []
    reach: dict = {}  # кэш lookahead: значение -> достижимые тексты
    for state_key, state, steps in grown:
        if any(name in _composite_names() for name, _c in steps):
            rank = -(score(state, expected, steps)
                     + lookahead(state, expected, reach))
            by_pillar.append((rank, state_key, state, steps))
            continue
        # ЗОРКИЙ ЛУЧ (433): взгляд вперёд — всем состояниям
        # (рана слепоты: правда списочной батареи тонула в шуме,
        # замер explore433_beam). Ранг = очки + близость к правде.
        by_kind.setdefault(_kind_of_state(state), []).append(
            (-(score(state, expected)
               + lookahead(state, expected, reach)),
             state_key, state, steps))
    for pool in by_kind.values():
        pool.sort(key=lambda one: (one[0],))
    picked: List[Tuple[tuple, tuple, tuple]] = []
    by_pillar.sort(key=lambda one: (one[0],))
    while by_pillar and len(picked) < PILLAR_BEAM:
        _rank, state_key, state, steps = by_pillar.pop(0)
        picked.append((state_key, state, steps))
    while len(picked) < cap:
        took = False
        for kind in sorted(by_kind):
            pool = by_kind[kind]
            if not pool:
                continue
            rank, state_key, state, steps = pool.pop(0)
            picked.append((state_key, state, steps))
            took = True
            if len(picked) >= cap:
                break
        if not took:
            break
    return {one[0]: (one[1], one[2]) for one in picked}
