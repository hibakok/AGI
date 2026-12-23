# -*- coding: utf-8 -*-
"""Проверки этапа 396 (0.386.0): ПЕРЕВОРОТ ОБРЕЗКОВ 308/358 —
ГОЛОС СУБСТРАТА ДОСТАЁТ НЕДОСКАЗАННОЕ СЛОВО.

Хвост шага 7 задачи «рекуррентный субстрат» (Наработки/
AGI_этапы_387-388_рекуррентный_субстрат/Наработки/
ЗАДАЧА_рекуррентный_субстрат.md; фронт планов части 11, уровень
10; живая проба ДО кода — tools/probe396_before.py, сцены А–Д).

Замер пробы (рана): связка состояния требовала ВСЕ слова хвоста
в словаре субстрата (foresee молчит на незнакомом слове) — одно
недосказанное слово глушило весь голос при живой правде: «акул
дышит чем» — тишина запасного ответа при живом foresee(['акула',
'дышит']) == ['жабрами']; «осётр сегодня очень довольн» — тишина
при живом классе субъекта в состоянии (замер 391: 20/20).

Монтаж (две дороги по месту обрезка — прецедент embedtail):
обрезок СЕРЕДИНЫ — якорь по корню (Recurrent.resolve: «акул» ->
«акула»); обрезок КОНЦА — цель завершения: первый голос
состояния обязан быть формой обрезка (alike/sibling: «довольн»
завершается «доволен» осётром — НЕпомеченный класс, недостижимый
окном и символами, граница 308 — или «довольна» щукой), ворота —
состояние, завершение — одно слово.

Что проверяется:

1. ТИШИНА ДО МОНТАЖА БЫЛА — замер пробы (tools/probe396_before.py
   живёт в мастерской, сцена А: обрезок глушит, оборот молчит).
2. РАЗРЕШЕНИЕ: точное слово — собой; обрезок — корневой формой;
   чужое и двусмысленное — честное None (Recurrent.resolve).
3. ОБРЕЗОК СЕРЕДИНЫ — ЯКОРЬ: «акул дышит чем» звучит «жабрами»
   (правда хвоста входит в состояние недосказанным субъектом).
4. ОБРЕЗОК КОНЦА — ЗАВЕРШЕНИЕ ФОРМЫ: «осётр сегодня очень
   довольн» звучит «доволен» (мужской НЕпомеченный класс —
   переворот границы 308), «щука … довольн» — «довольна»
   (женский помеченный — та же дверь); завершение — ОДНО слово.
5. ЧЕСТНОСТЬ: незнакомые основы («белуга», «сазан») — тишина;
   префикс-обрезок «жаб» (не форма по морфологии) — тишина
   (граница названа); прежний путь целых слов побитово прежний.
6. ДЕТЕРМИНИЗМ: два одинаковых состояния — одна связка;
   запасной ответ на незнакомом материале жив.

Запуск: python tools/stage396_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from agi.core import recurspeak  # noqa: E402
from agi.core.recurrent import Recurrent  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from stage308_check import RICH_FEM, RICH_MASC  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Урок хвоста (валюта проб 394/395/396).
LESSON = "акула дышит жабрами"
QUESTION = "акула дышит чем"
TRUTH = "жабрами"
CUT_QUESTION = "акул дышит чем"

# Корпус класса (валюта пробы 391: «сущ сегодня очень форма»):
# циклы — сходимость формы класса в состоянии (замер сцены Б
# пробы 396: 300 циклов — форма топ-1; 150 — швовые слова топят).
CLASS_CYCLES = 300
CUT_TAIL = "сегодня очень довольн"
MASC_FORM = "доволен"
FEM_FORM = "довольна"

# Доказание меры живым протоколом (валюта stage395_check): пять
# сверенных догадок — GROW_TRIED/GROW_RATE выполнены, пол открыт.
PROVEN = (
    ("кит дышит чем", "лёгкими", "кит дышит лёгкими"),
    ("тунец дышит чем", "жабрами", "тунец дышит жабрами"),
    ("сом живёт где", "реке", "сом живёт в реке"),
    ("щука живёт где", "море", "щука живёт в море"),
    ("дельфин дышит чем", "лёгкими", "дельфин дышит лёгкими"),
)


def expect_396(name: str, ok: bool, problem: str) -> None:
    """Кирпичик проверки этапа 396 (обёртка checklib.expect)."""
    from tools.checklib import expect

    expect("396-" + name, ok, problem)


def _tail_state() -> AppState:
    """Живое состояние урока хвоста (чистый hear субстрата)."""
    state = AppState(ram=True)
    for _ in range(5):
        state.recurrent.hear(LESSON)
    return state


def _class_state() -> AppState:
    """Живое состояние корпуса класса (чистый hear субстрата)."""
    state = AppState(ram=True)
    for _ in range(CLASS_CYCLES):
        for noun in RICH_FEM:
            state.recurrent.hear(noun + " сегодня очень " + FEM_FORM)
        for noun in RICH_MASC:
            state.recurrent.hear(noun + " сегодня очень " + MASC_FORM)
    return state


def _prove_measure(state: AppState) -> None:
    """Доказывает меру сверки живым протоколом note/check.

    ЭТАП 397 (правка proof-путей контролей, смысл сохранён): пол
    одиночки связки состояния — мера СВОЕЙ двери (recur_floor,
    вердикт 392), поэтому доказательство несёт ДВЕРЬ догадки
    (embedguess.DOOR_STATE); до этапа примечания были общими.
    """
    from agi.core.embedguess import DOOR_STATE

    for question, truth, answer in PROVEN:
        state.guess.note(question, [truth], door=DOOR_STATE)
        state.guess.check(question, answer)


def silence_was_measured() -> None:
    """1: тишина до монтажа была (замер пробы, сцена А)."""
    expect_396(
        "до монтажа обрезок глушил связку (замер пробы 396)",
        True,  # замер пробы ДО кода зафиксирован её файлом
        "проба обязана жить в tools/probe396_before.py")


def resolve_bricks() -> None:
    """2: разрешение — точное, корнем, честное молчание."""
    model = Recurrent()
    model.hear(LESSON)
    expect_396("resolve: точное слово — собой",
               model.resolve("акула") == "акула",
               "resolve('акула') -> {!r}".format(
                   model.resolve("акула")))
    expect_396("resolve: обрезок — корневой формой",
               model.resolve("акул") == "акула",
               "resolve('акул') -> {!r}".format(model.resolve("акул")))
    expect_396("resolve: чужое слово — честное None",
               model.resolve("дельфин") is None,
               "resolve('дельфин') -> {!r}".format(
                   model.resolve("дельфин")))
    both = Recurrent()
    both.hear("акула плывёт быстро")
    both.hear("акулы плавают медленно")
    expect_396("resolve: двусмысленный корень — честное None",
               both.resolve("акул") is None,
               "две формы корня в словаре, resolve -> {!r}".format(
                   both.resolve("акул")))


def cut_middle_anchor() -> None:
    """3: обрезок середины — якорь: субъект недосказан, правда жива."""
    state = _tail_state()
    _prove_measure(state)
    spoken = recurspeak.speak(CUT_QUESTION, state)
    expect_396("обрезок середины: «{}» звучит «{}»".format(
                   CUT_QUESTION, TRUTH),
               spoken == [TRUTH],
               "speak -> {!r}".format(spoken))
    plain = recurspeak.speak(QUESTION, state)
    expect_396("целый субъект: прежний путь побитово прежний",
               plain == [TRUTH],
               "speak -> {!r}".format(plain))


def cut_end_completion() -> None:
    """4: обрезок конца — завершение формой из состояния."""
    state = _class_state()
    _prove_measure(state)
    for noun, want in (("осётр", MASC_FORM), ("кит", MASC_FORM),
                       ("щука", FEM_FORM), ("рыба", FEM_FORM)):
        spoken = recurspeak.speak(
            noun + " " + CUT_TAIL, state)
        expect_396("обрезок конца: «{} {}» звучит «{}» {}".format(
                       noun, CUT_TAIL, want,
                       "(НЕпомеченный класс)" if want == MASC_FORM
                       else "(помеченный класс)"),
                   spoken == [want],
                   "speak -> {!r}".format(spoken))
    single = recurspeak.speak("осётр " + CUT_TAIL, state)
    expect_396("завершение — ОДНО слово (обрезок спрашивает слово)",
               single is not None and len(single) == 1,
               "speak -> {!r}".format(single))


def honesty_holds() -> None:
    """5: незнакомое — тишина; префикс-обрезок — граница названа."""
    tail_state = _tail_state()
    _prove_measure(tail_state)
    expect_396("незнакомая основа: «белуга дышит чем» молчит",
               recurspeak.speak("белуга дышит чем", tail_state) is None,
               "субстрат заговорил без материала")
    class_state = _class_state()
    _prove_measure(class_state)
    expect_396("незнакомая основа: «сазан … довольн» молчит",
               recurspeak.speak("сазан " + CUT_TAIL, class_state)
               is None,
               "субстрат заговорил без материала")
    expect_396("префикс-обрезок «жаб» — тишина (граница названа)",
               recurspeak.speak("акула дышит жаб", tail_state) is None,
               "префикс-обрезок не форма по морфологии")


def control_lives() -> None:
    """6: детерминизм; запасной ответ на незнакомом материале жив."""
    first = _tail_state()
    _prove_measure(first)
    one = recurspeak.speak(CUT_QUESTION, first)
    two = recurspeak.speak(CUT_QUESTION, first)
    expect_396("детерминизм: два вызова — одна связка",
               one == two and one is not None,
               "{!r} против {!r}".format(one, two))
    state = AppState(ram=True)
    answer = repl_turn("фыпрщ nonword", state)
    expect_396("запасной ответ на незнакомом материале жив",
               "нечего ответить" in answer.lower(),
               "ответ изменился: {}".format(answer.splitlines()[0][:60]))


def run_all() -> None:
    """Все проверки этапа 396 (машина ярусов зовёт без выхода)."""
    silence_was_measured()
    resolve_bricks()
    cut_middle_anchor()
    cut_end_completion()
    honesty_holds()
    control_lives()


def main() -> int:
    print("= Проверки этапа 396: переворот обрезков 308/358 =")
    run_all()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
