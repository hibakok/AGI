# -*- coding: utf-8 -*-
r"""РАЗВЕДКА 358 (порог уверенности) — ЭНЕРГИЯ символа как честная
различимость правды и мусора ДО сходимости.

Вопрос ревизии 152 (остаток 1): «ПОРОГ УВЕРЕННОСТИ сэмплирования —
возврат луча к порождению, когда счёт правды различим ДО
сходимости (отрицательные примеры / sharper softmax)».

Замер 357 показал: вероятности (softmax от счётов) НЕ различают
правду до сходимости — на 30 повторах мусор «а» 0.206, правда «ж»
рядом (ранг 4). Гипотеза этой разведки: РАЗНИЦА СЧЁТОВ (энергия)
между соседними рангами различима раньше — жадный мусор имеет
ОГРОМНЫЙ отрыв от второго места (0.5 против 0.07), а правда ползёт
по рангам с малым счётом. Если да — «уверенность» надо мерить не
вероятностью одного символа, а ОТСУТСТВИЕМ КОНКУРЕНТА (отрыв
лидера), и дверь, где лидер — частотный мусор, честно молчит.

Вопросы:
(1) отрыв лидера (счёт1 - счёт2) на хвосте правды по числу
    повторов: 10/20/30/40/60 — как отличим лидер-мусор от
    честного лидера-правды;
(2) то же на смешанном корпусе (две правды одного субъекта);
(3) ранг правды «ж»/«б» против отрыва лидера: есть ли порог,
    который держит правду и убивает мусор.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402


def top_scores(model, context, width=3):
    """Топ-width (символ, счёт) распределения по СЧЁТАМ (не prob)."""
    trainer = model._trainer
    if any(char not in model._codes for char in context):
        return None
    window = trainer._input(model, context)
    hidden = trainer._hidden(model, window)
    scores = trainer._scores(model, hidden)
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    return [(model._chars[i], round(scores[i], 3))
            for i in order[:width]]


def main() -> int:
    # (1) отрыв лидера по числу повторов одной фразы
    for reps in (10, 20, 30, 40, 60):
        state = AppState(ram=True)
        for _ in range(reps):
            repl_turn("акула дышит жабрами", state)
        model = state.neurogen
        top = top_scores(model, " акула дышит ")
        print("повторов {}, топ-3 ' акула дышит ':".format(reps), top)
    # (2) смешанный корпус
    state2 = AppState(ram=True)
    for _ in range(30):
        repl_turn("акула дышит жабрами", state2)
        repl_turn("акула плывёт быстро", state2)
    top_a = top_scores(state2.neurogen, " акула дышит ")
    top_b = top_scores(state2.neurogen, " акула плывёт ")
    print("смешанный 30x2, топ-3 ' акула дышит ':", top_a)
    print("смешанный 30x2, топ-3 ' акула плывёт ':", top_b)
    # (3) первый шаг правды по повторам: где «ж» в счётах
    for reps in (20, 30, 40, 60):
        state3 = AppState(ram=True)
        for _ in range(reps):
            repl_turn("акула дышит жабрами", state3)
        model3 = state3.neurogen
        trainer = model3._trainer
        window = trainer._input(model3, " акула дышит ")
        hidden = trainer._hidden(model3, window)
        scores = trainer._scores(model3, hidden)
        code = model3._codes.get("ж")
        if code is not None:
            rank = sorted(range(len(scores)),
                          key=lambda i: -scores[i]).index(code) + 1
            print("повторов {}: счёт 'ж' = {}, ранг {}".format(
                reps, round(scores[code], 3), rank))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
