# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 396 — «ПЕРЕВОРОТ 308/358 ДЛЯ ОБРЕЗКОВ: ГОЛОС СУБСТРАТА
ДОСТАЁТ НЕДОСКАЗАННОЕ СЛОВО» (хвост шага 7 задачи «рекуррентный
субстрат» — Наработки/AGI_этапы_387-388_рекуррентный_субстрат/
Наработки/ЗАДАЧА_рекуррентный_субстрат.md; фронт планов части 11).

КОНТЕКСТ ПО ЗАМЕРАМ (все — живые пробы, заперты проверками):

- 391 (граница 308, словесная редакция): класс субъекта живёт
  в состоянии ЧЕРЕЗ МОСТ — оба класса 20/20 на дистанциях 2 и 5;
  оригинал границы (незнакомые основы, уровень символов) — материал
  монтажа шага 7;
- 394 (граница 358, хвостовая редакция): одиночная правда хвоста
  ТОП-1 С ПЕРВОЙ ВСТРЕЧИ (foresee(['акула','дышит']) == ['жабрами']);
  ОБРЕЗОК основы «акул» — честное молчание (слова нет в словаре:
  «довольн»/«доволен» и «акул»/«акула» — морфология корня/ствола
  их НЕ сводит... кроме пары «акул»/«акула» — корень ОДИН);
- 395 (монтаж, третья дверь): вопрос «акула дышит чем» звучит
  «жабрами» доказанной мерой — НО связка требует ВСЕ слова хвоста
  в словаре субстрата (foresee молчит на незнакомом слове),
  и ПОРОГ — чужая мера словесной двери (speak_floor общий):
  вердикт 392 требует СВОЮ меру сверки субстрата.

РЕДАКЦИЯ ПРОБЫ (хвост шага 7, два остатка задачи):

- (а) ПЕРЕВОРОТ: обрезок в хвосте («акул дышит чем» — основа
  «акул»; «осётр сегодня очень довольн» — обрезок формы) убивает
  foresee ТРЕБОВАНИЕМ «все слова в словаре» — одно незнакомое
  слово глушит весь голос субстрата при живой правде. Замерить:
  (1) правда жива без обрезка; (2) корень сводит обрезок
  с живым словом («акул»/«акула» — ОДИН корень; «довольн»/
  «довольна» — ОДИН корень: feminine-форма держит корень
  обрезка); (3) живой оборот сегодня молчит (рана);
- (б) МЕРА: пол субстрата сегодня — ЧУЖАЯ мера (общий speak_floor):
  одиночка «жабрами» звучит на доказанности СЛОВЕСНОЙ двери.
  Замерить: доказать меру ЧУЖИМИ (без субстрата) догадками —
  одиночка субстрата звучит (порог не свой — рана вердикта 392).

СЦЕНЫ (ОЗУ, чистый замер — правило 388; корпус 391/394):

- А: обрезок основы — «акул дышит чем» после урока «акула дышит
  жабрами»: foresee без обрезка жив, корень сводит, оборот молчит;
- Б: обрезок формы — «осётр сегодня очень довольн» после корпуса
  «сущ сегодня очень доволен/довольна» (20+20): класс живёт
  в состоянии (замер 391), обрезок «довольн» сводится корнем
  с «довольна» — ВОРОТА СОСТОЯНИЯ: продолжение за обрезком
  предсказывает состояние (эхо-срез _rank оставляет форму
  класса единственным кандидатом) — измерить ЧИСТЫМ foresee;
- В: незнакомые основы («белуга дышит чем», «сазан сегодня очень
  довольн») — честное молчание (переворот НЕ крадёт чужое);
- Г: мера субстрата — пол/потолок чужие (общий speak_floor),
  одиночка звучит на чужой доказанности — рана вердикта 392;
- Д: контроль — детерминизм, живой запасной ответ на мусоре,
  время замера.

Запуск: python tools/probe396_before.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "tools"))

from agi.core import morph, recurspeak  # noqa: E402
from agi.core.recurrent import Recurrent  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from stage308_check import RICH_FEM, RICH_MASC  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Урок хвоста (валюта проб 394/395).
LESSON = "акула дышит жабрами"
QUESTION = "акула дышит чем"
TRUTH = "жабрами"
CUT_QUESTION = "акул дышит чем"

# Мост класса (валюта пробы 391): «сущ сегодня очень форма».
BRIDGE = ["сегодня", "очень"]
FEM_FORM = "довольна"
MASC_FORM = "доволен"
CUT_FORM = "довольн"  # обрезок формы: корень женской, класс — в состоянии


def _teach_tail(cycles: int) -> AppState:
    """Живое состояние, выученное уроком хвоста (repl_turn)."""
    state = AppState(ram=True)
    for _ in range(cycles):
        repl_turn(LESSON, state)
    return state


def _teach_class(cycles: int) -> AppState:
    """Живое состояние, выученное корпусом класса (repl_turn)."""
    state = AppState(ram=True)
    for _ in range(cycles):
        for noun in RICH_FEM:
            repl_turn(" ".join([noun] + BRIDGE + [FEM_FORM]), state)
        for noun in RICH_MASC:
            repl_turn(" ".join([noun] + BRIDGE + [MASC_FORM]), state)
    return state


def scene_a() -> None:
    """А: обрезок основы — правда жива, корень сводит, оборот молчит."""
    print("СЦЕНА А: ОБРЕЗОК ОСНОВЫ — «акул дышит чем» (рана 358)")
    model = Recurrent()
    model.hear(LESSON)
    print("  foresee(['акула','дышит']) -> {} (правда жива)".format(
        model.foresee(["акула", "дышит"], limit=3)))
    print("  foresee(['акул','дышит']) -> {} (обрезок глушит — "
          "слова нет в словаре)".format(
              model.foresee(["акул", "дышит"], limit=3)))
    print("  morph.alike('акул','акула') -> {} (корень ОДИН — "
          "обрезок сводится)".format(morph.alike("акул", "акула")))
    state = _teach_tail(30)
    answer = repl_turn(CUT_QUESTION, state)
    first = answer.splitlines()[0][:60] if answer else ""
    print("  живой оборот «{}» -> {} (тишина запасного — "
          "переворот принадлежит монтажу)".format(CUT_QUESTION, first))


def scene_b() -> None:
    """Б: обрезок формы — класс в состоянии, корень обрезка жив."""
    print("СЦЕНА Б: ОБРЕЗОК ФОРМЫ — «осётр сегодня очень довольн» "
          "(рана 308)")
    model = Recurrent()
    for _ in range(300):
        for noun in RICH_FEM:
            model.hear(" ".join([noun] + BRIDGE + [FEM_FORM]))
        for noun in RICH_MASC:
            model.hear(" ".join([noun] + BRIDGE + [MASC_FORM]))
    prefix = ["осётр"] + BRIDGE
    print("  foresee(['осётр','сегодня','очень']) -> {} (класс "
          "в состоянии — замер 391)".format(
              model.foresee(prefix, limit=3)))
    print("  foresee(['осётр','сегодня','очень','довольн']) -> {} "
          "(обрезок глушит)".format(
              model.foresee(prefix + [CUT_FORM], limit=3)))
    print("  morph.alike('довольн','довольна') -> {} (корень "
          "обрезка — в женской форме)".format(
              morph.alike(CUT_FORM, FEM_FORM)))
    anchored = model.foresee(prefix + [FEM_FORM], limit=3)
    print("  foresee(['осётр','сегодня','очень','довольна']) -> {} "
          "(якорь обрезка: продолжение за формой — ВОРОТА "
          "СОСТОЯНИЯ)".format(anchored))
    state = _teach_class(10)
    answer = repl_turn("осётр сегодня очень " + CUT_FORM, state)
    first = answer.splitlines()[0][:60] if answer else ""
    print("  живой оборот «осётр сегодня очень довольн» -> {} "
          "(тишина запасного — рана)".format(first))


def scene_c() -> None:
    """В: незнакомые основы — честное молчание (не своё не звучит)."""
    print("СЦЕНА В: НЕЗНАКОМЫЕ ОСНОВЫ — честность 394 жива")
    model = Recurrent()
    model.hear(LESSON)
    print("  foresee(['дельфин','дышит']) -> {} (чужой субъект — "
          "молчание)".format(model.foresee(["дельфин", "дышит"],
                                           limit=3)))
    state = _teach_tail(30)
    spoken = recurspeak.speak("белуга дышит чем", state)
    print("  speak('белуга дышит чем') -> {} (основы нет — "
          "молчание)".format(spoken))


def scene_d() -> None:
    """Г: мера субстрата — пол чужой (вердикт 392 — рана)."""
    print("СЦЕНА Г: МЕРА СУБСТРАТА — порог чужой мерой (рана 392)")
    young = _teach_tail(15)
    print("  молодая мера: speak_floor()={} (общий пол), "
          "speak('акула дышит чем') -> {} (тишина: пол 2 слова)".format(
              young.guess.speak_floor(),
              recurspeak.speak(QUESTION, young)))
    # Доказываем ОБЩУЮ меру догадками БЕЗ субстрата (сцена В пробы
    # 358: чужой субъект с известным глаголом — мусор одиночки
    # словесной двери; здесь — прямой протокол note/check).
    stranger = AppState(ram=True)
    for _ in range(30):
        repl_turn("кит дышит лёгкими", stranger)
    for question, truth, answer in (
            ("тунец дышит чем", "жабрами", "тунец дышит жабрами"),
            ("сом живёт где", "реке", "сом живёт в реке"),
            ("щука живёт где", "море", "щука живёт в море"),
            ("дельфин дышит чем", "лёгкими", "дельфин дышит лёгкими"),
            ("кит дышит чем", "лёгкими", "кит дышит лёгкими")):
        stranger.guess.note(question, [truth])
        stranger.guess.check(question, answer)
    print("  чужая мера доказана: speak_floor()={} при tried={}"
          .format(stranger.guess.speak_floor(),
                  stranger.guess.tried()))
    # Субстрат НЕ доказывал НИЧЕГО (его догадки не сверялись), но пол
    # общий — одиночка субстрата звучит на чужой доказанности.
    for _ in range(15):
        repl_turn(LESSON, stranger)
    spoken = recurspeak.speak(QUESTION, stranger)
    print("  speak('акула дышит чем') на ЧУЖОЙ мере -> {} (порог "
          "НЕ свой — вердикт 392 нарушен: рана)".format(spoken))


def scene_e() -> None:
    """Д: контроль — детерминизм, мусор, время."""
    print("СЦЕНА Д: КОНТРОЛЬ")
    first = _teach_tail(30)
    second = _teach_tail(30)
    same = (recurspeak.speak(QUESTION, first)
            == recurspeak.speak(QUESTION, second))
    print("  детерминизм speak (два состояния): {}".format(
        "жив" if same else "ЛОЖЬ — повтори замер"))
    state = AppState(ram=True)
    answer = repl_turn("фыпрщ nonword", state)
    print("  запасной ответ на мусоре жив: {}".format(
        "да" if "нечего ответить" in answer.lower() else "НЕТ"))
    started = time.monotonic()
    _teach_class(10)
    print("  корпус класса 10 циклов: {:.2f} с".format(
        time.monotonic() - started))


def main() -> int:
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    print()
    scene_d()
    print()
    scene_e()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
