# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 365 ДО КОДА — «ПОРОГ УВЕРЕННОСТИ НА СЧЁТАХ,
ВИДЕВШИХ ПРОМАХ» (сто восемьдесят шестая сессия; остаток (2)
ревизии 159: «проба порога уверенности на счётах, видевших промах
(энергия 358 против модели с негативной учёбой)»; назван и хвостом
ревизии 154, и планами части 11 как СЛЕДУЮЩИЙ материал столпа).

КОНТЕКСТ ПО КОДУ (не по документации). Дуга порога уверенности:

- 357 (ревизия 152): сэмплирование ЧЕСТНО ОТКЛОНЕНО — счёт правды
  НЕ различим до сходимости (30 повторов: мусор-лидер 1.20/маржа
  0.31, правда «ж» 0.136 на ранге 4; сходимость 41 повтор,
  с потолком пар 19);
- 358 (ревизия 153): разведка ЭНЕРГИИ (explore358_energy) — отрыв
  лидера (счёт1 - счёт2) тоже НЕ разделяет мусор и правду ДО
  сходимости: жадный мусор имеет ОГРОМНЫЙ отрыв, правда ползёт
  по рангам с малым счётом;
- 359 (ревизия 154): круг разомкнут — приговор сверки ПРОМАХ шагает
  счёты опровергнутых кандидатов ВНИЗ (neurotrain.unlearn, провод
  embedguess.fail); счёт мусора падает 5.15 -> 1.92 живым оборотом;
  «ПЕРВОЕ явление ошибки в математике модели — фундамент порога
  уверенности: его проба теперь имеет материал (счёты, видевшие
  промах)».

ВОПРОС ПРОБЫ (дословно из планов): различима ли правда СЧЁТОМ
ДО сходимости у модели, чьи счёты ВИДЕЛИ ПРОМАХ? Измерение —
та же энергия, что у разведки 358 (топ счётов, ранг правды,
отрыв лидера), против ДВУХ миров живого оборота:

- МИР А (контроль, промахов нет): источник мусора «акула дышит
  жабрами» ×15, затем N повторов урока правды «дельфин дышит
  лёгкими» (без вопросных оборотов);
- МИР Б (промахи живые): тот же источник мусора ×15, затем N
  ЦИКЛОВ «вопрос -> догадка -> урок» (пока дверь ошибается,
  приговор промаха шагает её кандидатов вниз; перестала
  ошибаться — приговор стал попаданием, негатив честно спит).

Честная оговорка замера: мир Б слышит вопрос оборотами (hear
по ask_chain «дельфин дышит» — обвязка «чем» срезана), мир А
этих пар не получает; это НЕ стерильная изоляция, а живой
оборот — материал негативного шага приходит именно вопросом,
отделять его от вопроса значило бы мерять не тот мир. Огворка
названа в выводе пробы.

СЦЕНЫ (живой оборот repl.turn, ОЗУ ram=True; вывод ДОСЛОВНО):

- А: ЭНЕРГИЯ КОНТРОЛЯ — топ-4 счётов, ранг/счёт правды «л»
  и мусора «ж» на хвосте «дельфин дышит » по N повторов урока
  (5/10/15/20) в мире А;
- Б: ЭНЕРГИЯ ПРОМАХОВ — то же по N циклов «вопрос -> урок»
  в мире Б;
- В: КОГДА ДВЕРЬ ГОВОРИТ ПРАВДУ — на каких N связка
  neurovoice.speak('дельфин дышит ') впервые порождает правду
  «лёгкими» в мире А против мира Б (сходимость голоса, не счёта);
- Г: МАРЖА ЛИДЕРА — отрыв (счёт1 - счёт2) и «правда ли лидер»
  по N в обоих мирах: есть ли сигнал, который держит правду
  и убивает мусор (кандидат порога уверенности).

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/probe365_before.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core import neurovoice  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Материал миров: источник мусора (правда акулы — «жабрами»),
# правда новичка (дельфин дышит лёгкими), вопросная форма.
POISON = "акула дышит жабрами"
POISON_TIMES = 15
LESSON = "дельфин дышит лёгкими"
QUESTION = "дельфин дышит чем"
TAIL = "дельфин дышит "
TRUTH = "л"
GARBAGE = "ж"
TRUTH_WORD = "лёгкими"


def _scores(state: AppState):
    """(топ-4 [(символ, счёт)], ранг/счёт правды, ранг/счёт мусора)."""
    model = state.neurogen
    trainer = model._trainer
    if any(char not in model._codes for char in TAIL):
        return None, None, None
    window = trainer._input(model, TAIL)
    hidden = trainer._hidden(model, window)
    scores = trainer._scores(model, hidden)
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    top = [(model._chars[i], round(scores[i], 3))
           for i in order[:4]]

    def place(char):
        if char not in model._codes:
            return None
        index = order.index(model._codes[char])
        return index + 1, round(scores[model._codes[char]], 3)

    return top, place(TRUTH), place(GARBAGE)


def _margin(state: AppState):
    """Отрыв лидера (счёт1 - счёт2) и «правда ли лидер» / None."""
    model = state.neurogen
    trainer = model._trainer
    if any(char not in model._codes for char in TAIL):
        return None
    window = trainer._input(model, TAIL)
    hidden = trainer._hidden(model, window)
    scores = trainer._scores(model, hidden)
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    first, second = scores[order[0]], scores[order[1]]
    leader_is_truth = model._chars[order[0]] == TRUTH
    return round(first - second, 3), leader_is_truth


def _world_a(reps: int) -> AppState:
    """Мир А: источник мусора ×15 + N повторов урока (промахов нет)."""
    state = AppState(ram=True)
    for _ in range(POISON_TIMES):
        repl_turn(POISON, state)
    for _ in range(reps):
        repl_turn(LESSON, state)
    return state


def _world_b(cycles: int) -> AppState:
    """Мир Б: источник мусора ×15 + N циклов «вопрос -> урок»."""
    state = AppState(ram=True)
    for _ in range(POISON_TIMES):
        repl_turn(POISON, state)
    for _ in range(cycles):
        repl_turn(QUESTION, state)
        repl_turn(LESSON, state)
    return state


def scene_a() -> None:
    """А: энергия контроля — счёты мира без промахов."""
    print("Сцена А: ЭНЕРГИЯ КОНТРОЛЯ (мир А, промахов нет)")
    for reps in (5, 10, 15, 20):
        top, truth, garbage = _scores(_world_a(reps))
        print("  N={} топ-4: {}".format(reps, top))
        print("      правда «{}»: {}; мусор «{}»: {}".format(
            TRUTH, truth, GARBAGE, garbage))


def scene_b() -> None:
    """Б: энергия промахов — счёты мира с живыми приговорами."""
    print("Сцена Б: ЭНЕРГИЯ ПРОМАХОВ (мир Б, циклы вопрос-урок)")
    for cycles in (5, 10, 15, 20):
        state = _world_b(cycles)
        top, truth, garbage = _scores(state)
        print("  N={} топ-4: {}".format(cycles, top))
        print("      правда «{}»: {}; мусор «{}»: {}".format(
            TRUTH, truth, GARBAGE, garbage))
        print("      мера сверки: tried {}, hits {}".format(
            state.guess.tried(), state.guess.hits()))


def scene_c() -> None:
    """В: когда дверь говорит правду — сходимость голоса, не счёта."""
    print("Сцена В: КОГДА ДВЕРЬ ГОВОРИТ ПРАВДУ")
    for reps in (5, 10, 15, 20):
        state = _world_a(reps)
        spoken = neurovoice.speak("дельфин дышит", state)
        print("  мир А N={}: speak -> {}".format(reps, spoken))
    for cycles in (5, 10, 15, 20):
        state = _world_b(cycles)
        spoken = neurovoice.speak("дельфин дышит", state)
        print("  мир Б N={}: speak -> {}".format(cycles, spoken))


def scene_d() -> None:
    """Г: маржа лидера — кандидат порога уверенности."""
    print("Сцена Г: МАРЖА ЛИДЕРА (отрыв счёт1-счёт2, правда ли лидер)")
    for reps in (5, 10, 15, 20):
        pair = _margin(_world_a(reps))
        print("  мир А N={}: маржа {}, лидер-правда {}".format(
            reps, pair[0], pair[1]))
    for cycles in (5, 10, 15, 20):
        pair = _margin(_world_b(cycles))
        print("  мир Б N={}: маржа {}, лидер-правда {}".format(
            cycles, pair[0], pair[1]))


def main() -> int:
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    print()
    scene_d()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
