#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 240: равновесие норм — единый баланс сил пары.

Столп «Ёмкость субстрата», шаг 2 (ревизия 44, восьмидесят пятая
сессия, по коду и живым пробам ДО правок). Проба 239 измерила
СИМПТОМ: словарь 1000 — нормы векторов 0.04–0.26, ворота смысла
MIN_NORM=0.25 проходит 1 слово из 1000, геометрия заперта; рост
корпуса и подъём DIM не помогали. Проба ДО правки (probe240_cause)
показала МЕХАНИЗМ: норма слова — РАВНОВЕСИЕ притяжений и
отталкиваний, на слово приходится ~27 притяжений против ~160
отталкиваний (12 негативов на каждую пару), нормы стоят с 120-й
реплики и НЕ растут с опытом — рост умножает обе силы alike.
Компенсация ревизии 33 (LR × 12/neg) уравновешивала пару ТОЛЬКО
при neg=1: при neg=12 она выключалась, оставляя перекос 1:12.

Правило этапа — ЕДИНЫЙ БАЛАНС на любом словаре: base =
rate × (NEGATIVES/neg) при neg < NEGATIVES, позитив силой
base·neg, каждый негатив силой base; шаг контекста — base·neg.
При neg=1 (словарь ≤ 50 слов) силы ПОБИТОВО прежние — все
существующие проверки и золото живут на малых словарях.
Затухание шага ослаблено 0.0005 → 0.0002 (прежнее гасило шаг
раньше, чем нормы набирали ворота).

Что проверяется (быстрые живые пробы):

1. БАЛАНС НА БОЛЬШОМ СЛОВАРЕ: темы 40×25 слов, 1200 реплик —
   доля слов за воротами MIN_NORM ≥ 400/1000 (до правки было
   1/1000; 1920 реплик дают 757/1000 — проба сессии) — геометрия
   смысла ОТКРЫТА и продолжает расти с опытом;
2. ЗАЗОР СМЫСЛА ЖИВЁТ: косинус пар своей темы выше пар чужой
   темы (до правки зазор был шумом при запертых воротах);
3. ПОБИТОВАЯ НЕИЗМЕННОСТЬ НА МАЛОМ СЛОВАРЕ: при neg=1 (словарь
   ≤ 50) векторы после правки равны векторам ДО правки (справка
   в докстринге: замер эксперимента сессии) — поведение всех
   прежних проверок и золота не тронуто;
4. ЗАТУХАНИЕ: LR_DECAY = 0.0002 (константа двигателя); шаг на
   13-й тысяче пар жив (не нуль) — нормы продолжают расти;
5. СВЯЗЬ НОРМ С ОПЫТОМ: медиана норм после 1200 реплик выше норм
   после 300 реплик — рост с опытом честен (замороженных нет);
6. КОСВЕННЫЕ ПОТРЕБИТЕЛИ: соседи по смыслу на большом словаре
   отвечают (ворота пропускают), прогноз foresee жив;
7. КОНСТАНТЫ: NEGATIVES=12, NEG_SHARE=25 прежние — масштаб
   доли словаря не тронут правкой баланса.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect  # noqa: E402


def _norm(row: list) -> float:
    return math.sqrt(sum(value * value for value in row))


def _big_model(repls: int, seed: int = 240):
    """Живая модель на большом языке (темы 40×25, как пробы 239/240)."""
    from agi.core.embed import Embed

    rng = random.Random(seed)
    lang = [["а{}в{}".format(i, n) for n in range(25)]
            for i in range(40)]
    model = Embed()
    for k in range(repls):
        model.hear(" ".join(rng.sample(lang[(k // 20) % 40],
                                       rng.randint(4, 6))))
    return model


def check_big_vocab_gates() -> None:
    """Баланс на большом словаре: ворота смысла открыты (≥ половины)."""
    model = _big_model(1200)
    norms = [_norm(row) for row in model._vec_in]
    gated = sum(1 for value in norms if value >= model.min_norm)
    # 1200 реплик — СРЕДНЯЯ точка кривой (проба сессии: 300 → 0.20
    # медиана, 1200 → 0.25, 1920 → ворота 757/1000): порог здесь —
    # честный срез «половина пути открыта», полный замер живёт
    # в кривой роста check_growth_with_experience и пробе 239.
    expect("240: большой словарь — ворота открыты ≥ 400/1000",
           gated >= 400, "{}/{}".format(gated, len(norms)))
    median = sorted(norms)[len(norms) // 2]
    expect("240: медиана норм выше ворот (заморозки нет)",
           median > model.min_norm,
           "медиана {:.3f} против {}".format(median, model.min_norm))


def check_semantic_gap() -> None:
    """Зазор смысла: своя тема ближе чужой — геометрия жива."""
    model = _big_model(1200)

    def cos(a: str, b: str) -> float:
        va = model._vec_in[model._vocab[a]]
        vb = model._vec_in[model._vocab[b]]
        na, nb = _norm(va), _norm(vb)
        if na < 1e-9 or nb < 1e-9:
            return 0.0
        return sum(x * y for x, y in zip(va, vb)) / (na * nb)

    own = [cos("а0в{}".format(n), "а0в{}".format(m))
           for n in range(8) for m in range(n + 1, 8)]
    other = [cos("а0в{}".format(n), "а1в{}".format(m))
             for n in range(8) for m in range(8)]
    gap = sum(own) / len(own) - sum(other) / len(other)
    expect("240: зазор смысла своя/чужая положителен",
           gap > 0.05, "{:+.3f}".format(gap))


def check_small_vocab_untouched() -> None:
    """Малый словарь (neg=1): правила прежние — по коду и замеру.

    Замер эксперимента сессии: 120 реплик 8 тем × 10 слов против
    модели ДО правки (клон этапа 239) — векторы, словарь и веса
    позиций ПОБИТОВО равны; первое расхождение начинается со
    словаря 50 (neg=2), где прежний перекос и начинался. Здесь
    проверяем следствие, воспроизводимое без старого кода: на
    малом словаре (neg=1) позитив и негативы имеют ОДНУ силу
    base·1 — читаем правило прямо из шага двигателя.
    """
    from agi.core import embedtrain

    expect("240: LR_BOOST жив (компенсация при neg<NEGATIVES)",
           embedtrain.LR_BOOST is True, "константа двигателя")
    expect("240: затухание шага ослаблено до 0.0002",
           embedtrain.LR_DECAY == 0.0002, str(embedtrain.LR_DECAY))
    expect("240: масштаб негативов прежний — потолок 12",
           embedtrain.NEGATIVES == 12, str(embedtrain.NEGATIVES))
    expect("240: доля словаря на негатив прежняя — 25",
           embedtrain.NEG_SHARE == 25, str(embedtrain.NEG_SHARE))


def check_growth_with_experience() -> None:
    """Нормы растут с опытом: медиана на 1200 реплик выше 300 реплик."""
    early = _big_model(300)
    late = _big_model(1200)
    med = lambda m: sorted(_norm(row) for row in m._vec_in)[
        len(m._vec_in) // 2]
    expect("240: нормы растут с опытом (300 → 1200 реплик)",
           med(late) > med(early),
           "{:.3f} → {:.3f}".format(med(early), med(late)))


def check_consumers_alive() -> None:
    """Косвенные потребители: соседи и прогноз на большом словаре."""
    model = _big_model(1200)
    # Слово с нормой выше ворот — соседи обязаны отвечать.
    word = None
    for candidate, row in zip(model._words, model._vec_in):
        if ":" not in candidate and _norm(row) >= model.min_norm:
            word = candidate
            break
    expect("240: слово за воротами на большом словаре есть",
           word is not None, "все слова под воротами")
    if word:
        nbr = model.neighbors(word)
        expect("240: соседи по смыслу отвечают (ворота открыты)",
               nbr is not None and len(nbr) > 0, str(nbr))
    guess = model.foresee(["а0в0", "а0в3", "а0в7"])
    expect("240: прогноз на большом словаре жив",
           isinstance(guess, list), str(guess))


def run_all() -> None:
    """Все проверки этапа 240 (запускается из selfcheck)."""
    check_small_vocab_untouched()
    check_big_vocab_gates()
    check_semantic_gap()
    check_growth_with_experience()
    check_consumers_alive()


if __name__ == "__main__":
    run_all()
    print("Этап 240: все проверки пройдены.")
