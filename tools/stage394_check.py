# -*- coding: utf-8 -*-
r"""Проверки этапа 394 — «ГРАНИЦА 358 В РЕДАКЦИИ ХВОСТА СЛОВА:
ПРАВДА ХВОСТА ИЗВЕСТНА С ПЕРВОЙ ВСТРЕЧИ» (0.384.0; шаг 5 задачи
«рекуррентный субстрат» — измерение ПОСЛЕДНЕЙ границы шага 5
«хвост слова 358»; замер — tools/probe394_before.py, сцены А–Г).

Граница 358 (ревизия 152 разбора: «остаточная граница голоса»):
связка neurovoice.speak на хвосте «дельфин дышит » впервые
порождает правду «лёгкими» лишь на N=15 повторов урока (сцена В
пробы 365, мир А) — хвост слова требует СХОДИМОСТИ голоса.
Замер пробы 394 на субстрате (этапы 387–393):

- ПРАВДА ХВОСТА — ТОП-1 С ПЕРВОЙ ВСТРЕЧИ (одиночная правда
  «акула дышит жабрами»: N=1 → foresee(['акула','дышит']) ==
  ['жабрами'] — индекс продолжений, точная таблица, как находка
  пробы 358 у словесной двери);
- ПАРИТЕТ: правда в топ-3 у ВСЕХ предметов с первой встречи
  (6/6 при N=1; hit@1 растёт к полной сходимости: 6/6 на N=300);
- СИМВОЛЬНАЯ ДВЕРЬ МОЛЧИТ ДО N=10 (0/6 при N<10, 3/6 к N=30) —
  у субстрата хвост жив ДО сходимости: граница снята СЛОВЕСНО
  (оригинал — обрезок основы «акул», уровень символов — материал
  монтажа шага 7 вместе с 308, как вердикт 391);
- СУБСТРАТ ЧЕСТНЕЕ СЕМЕНИ СЛОВЕСНОЙ ДВЕРИ: чужой субъект
  («дельфин дышит» после «акула дышит жабрами») — молчание
  (слова нет в словаре) против ложь-кандидата «жабрами» семени
  (сцена Б пробы 358).

Этап измерительный: программа не тронута (прецедент 361/391/392).

Проверки:

1. ОДИНОЧНАЯ ПРАВДА: N=1 — хвостовое слово сразу топ-1
   (точная таблица продолжений);
2. ПРАВДА В ТОП-3 У ВСЕХ: паритет 2х2 — с первой встречи
   (нежнее паритета: hit@1 честно делит топ-1 между правдами);
3. ХВОСТ ЖИВ ДО СХОДИМОСТИ: субстрат hit@1 > 0 на N=1,
   символьная связка 0/6 на N=1 (граница 358 жива у символьной
   двери — замер той же сценой А пробы);
4. РОСТ С ОПЫТОМ: hit@1 на N=300 выше N=1 (мера зрелости,
   как вердикт 392);
5. ЧУЖОЙ СУБЪЕКТ: честное молчание (слова нет в словаре) —
   честнее ложь-кандидата семени (рана 358, сцена Б);
6. ОБРЕЗОК ОСНОВЫ: «акул дышит» — молчание (оригинал границы —
   уровень символов, материал монтажа);
7. КОНТРОЛЬ ЖИВОГО ПОВЕДЕНИЯ: символьное порождение НЕ
   перевернуто (speak на N=1 — тишина); детерминизм foresee;
   статус субстрата жив.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import neurovoice  # noqa: E402
from agi.core.recurrent import Recurrent  # noqa: E402
from probe394_before import (  # noqa: E402
    TRIPLETS, _feed, _hit1, _in3, _teach_state, _truth)


def single_truth_first_meeting() -> None:
    """1: одиночная правда — топ-1 с первой встречи."""
    model = Recurrent()
    model.hear("акула дышит жабрами")
    guess = model.foresee(["акула", "дышит"], limit=3)
    expect_394(
        "одиночная правда: foresee(['акула','дышит']) == ['жабрами']",
        guess and guess[0] == "жабрами",
        "прогноз: {!r}".format(guess))


def truth_in_top3_all_first() -> None:
    """2: паритет — правда в топ-3 у всех с первой встречи."""
    model = _feed(1)
    expect_394("правда в топ-3 у всех при N=1: {}/6".format(
        _in3(model)),
        _in3(model) == 6,
        "топ-3: {}/6 — таблица продолжений сломана".format(_in3(model)))
    expect_394("hit@1 при N=1 честно выше нуля: {}/6".format(
        _hit1(model)),
        _hit1(model) >= 2,
        "hit@1 {} — хвост мёртв на первой встрече".format(_hit1(model)))


def tail_before_convergence() -> None:
    """3: хвост субстрата жив ДО сходимости, символьная — нет."""
    model = _feed(1)
    state = _teach_state(1)
    spoken = []
    for subject, verb, tail in TRIPLETS:
        made = neurovoice.speak("{} {} ".format(subject, verb), state)
        if made and _truth(tail) in made:
            spoken.append(subject)
    expect_394("субстрат hit@1 на N=1 >= 2: {}/6".format(_hit1(model)),
               _hit1(model) >= 2,
               "hit@1: {}".format(_hit1(model)))
    expect_394("символьная связка на N=1 молчит (0/6 правд)",
               not spoken,
               "правда в связке у: {} — граница 358 перевернулась "
               "без монтажа".format(spoken))


def growth_with_experience() -> None:
    """4: hit@1 растёт с опытом (мера зрелости, вердикт 392)."""
    young = _hit1(_feed(1))
    grown = _hit1(_feed(300))
    expect_394("рост: hit@1 N=1 {} < N=300 {}".format(young, grown),
               young < grown,
               "hit@1 не растёт — замер крив")


def stranger_subject_silent() -> None:
    """5: чужой субъект — честное молчание (слова нет в словаре)."""
    model = Recurrent()
    model.hear("акула дышит жабрами")
    guess = model.foresee(["дельфин", "дышит"], limit=3)
    expect_394("чужой субъект «дельфин дышит» молчит (рана 358 "
               "закрыта честнее семени)",
               not guess,
               "прогноз: {!r} — ложь-кандидат чужому субъекту, как "
               "семя пробы 358".format(guess))


def cut_stem_silent() -> None:
    """6: обрезок основы — молчание (оригинал 358, материал монтажа)."""
    model = Recurrent()
    model.hear("акула дышит жабрами")
    guess = model.foresee(["акул", "дышит"], limit=3)
    expect_394("обрезок «акул дышит» молчит (уровень символов — "
               "материал монтажа шага 7)",
               not guess,
               "прогноз: {!r} — обрезок не должен звучать словами "
               "субстрата".format(guess))


def live_behavior_unchanged() -> None:
    """7: символьная дверь не перевернута; детерминизм; статус."""
    state = _teach_state(1)
    made = neurovoice.speak("акула дышит ", state)
    expect_394("speak('акула дышит ') на N=1 — тишина (переворот "
               "принадлежит монтажу)",
               made is None,
               "связка: {!r} — граница 358 перевернута замером".format(
                   made))
    first = _feed(30)
    second = _feed(30)
    probe = ["дельфин", "дышит"]
    expect_394("детерминизм: две модели — один прогноз",
               first.foresee(probe) == second.foresee(probe),
               "{!r} против {!r}".format(first.foresee(probe),
                                         second.foresee(probe)))
    line = first.status_line()
    expect_394("статус субстрата жив ({})".format(line),
               "позиций" in line and "слов" in line,
               "статус субстрата сломан")


def expect_394(name: str, ok: bool, problem: str) -> None:
    """Кирпичик проверки этапа 394 (обёртка checklib.expect)."""
    from tools.checklib import expect

    expect("394-" + name, ok, problem)


def main() -> int:
    print("= Проверки этапа 394: правда хвоста — с первой встречи =")
    single_truth_first_meeting()
    truth_in_top3_all_first()
    tail_before_convergence()
    growth_with_experience()
    stranger_subject_silent()
    cut_stem_silent()
    live_behavior_unchanged()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 394 (машина ярусов зовёт без выхода)."""
    single_truth_first_meeting()
    truth_in_top3_all_first()
    tail_before_convergence()
    growth_with_experience()
    stranger_subject_silent()
    cut_stem_silent()
    live_behavior_unchanged()


if __name__ == "__main__":
    sys.exit(main())
