#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 459 (петля мысли — первый кирпень итеративного мышления).

КОРНЕВАЯ ЛОГИКА ЭТАПА (АКТ 1 критического анализа сессии 252 —
Наработки/СЕССИЯ_252/РАЗМЫШЛЕНИЯ_АКТ1.md): мышление — ОДИН проход
по конвейеру ветвей; ни одна ветвь не держит КАНДИДАТОВ в рабочей
памяти и не проверяет каждого отдельной мыслью. Живая проба ДО
кода — tools/probe459_before.py: сцены А/А2 КРАСНЫЕ («кот или
акула дышит жабрами» при живом знании отвечал фантомом выслушивания
«кот или акула — дышит — жабрами», вопрос становился ЛОЖНЫМ
знанием в памяти).

ЛЕЧЕНИЕ — два шва одного корня:
- ПЕТЛЯ: agi/core/thinkloop.py — вопрос выбора «X или Y хвост»:
  рабочая память кандидатов (ОЗУ оборота) + READ-ONLY шаг проверки
  (relationlisten.parse_known + facts.fact_lookup, БЕЗ записи —
  неподтверждённая гипотеза никого не учит) + ответ с показом
  самой проверки. Ветвь реестра «петля мысли» (43-я), ярус 0.
- ФАНТОМ: relationlisten.parse_known — субъект со словом «или»
  (roleparse.OR) не разбирается (прецедент «X не» этапа 252).

МАРКЕРЫ ОКНА — выдуманные герои (урок 453, грепом проверены):
мурза, клема, тровит.

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. НОВИЗНА: маркеры окна не в чужих проверках и не в коде.
2. РАЗБОР ФОРМЫ: узнавание вопроса выбора и честные границы
   («или» не второе слово — чужой оборот; однословные стороны;
   пустой хвост; X == Y).
3. ПЕТЛЯ ОДИН: знание одной стороны — ответ «акула» с показом
   проверки обеих.
4. ПЕТЛЯ ОБА: обе стороны подтверждены — ответ честно называет
   обоих.
5. ПЕТЛЯ НОЛЬ: знания нет — ветвь молчит, запасной ответ + зона.
6. READ-ONLY: неподтверждённая гипотеза не пишет факт в память
   (ключ «клема ест рыбу» отсутствует после петли).
7. ФАНТОМ: вопрос выбора не пишет тройку «X или Y …» в память.
8. ПРЯМОЙ ФАКТ: знание фактом («мурза это рыба») — петля тоже
   достаёт (fact_lookup).
9. СОСЕДИ ЖИВЫ: хвостовой вопрос («акула дышит чем») и выслушивание
   («жомб дышит жабрами» — запись) не тронуты.
10. ДЕТЕРМИНИЗМ: два прогона одной памяти — дословно равный ответ.
11. ВИД ОТВЕТА: причина «петля мысли: …» — вид «петля мысли»
    (методстат копит работу петли отдельно).
12. ПОТОЛКИ: изменённые модули ≤ 500 строк; живой оборот петли
    < 0.5 с.

Запускается:  python tools/selfcheck.py --stages 459
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры окна — выдуманные герои (урок 453; чистота — сцена 1).
MARKERS = ("мурза", "клема", "тровит")


def _state():
    """Свежая ОЗУ-память (петля — ветвь мышления, файлов не пишет)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state) -> None:
    """Живое учение обеих связей (реплики человека)."""
    repl_turn("мурза ест рыбу", state)
    repl_turn("клема ест траву", state)


def check_markers_new() -> None:
    """Сцена 1: стена маркеров (правило 449)."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage459_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def check_form() -> None:
    """Сцена 2: разбор формы и честные границы."""
    from agi.core import thinkloop

    ok = thinkloop.question("кот или акула дышит жабрами")
    expect("форма: выбор узнаётся",
           ok == ("кот", "акула", "дышит жабрами"), repr(ok))
    expect("форма: заполнители срезаются",
           thinkloop.question("а вот кот или акула дышит жабрами")
           == ("кот", "акула", "дышит жабрами"), "")
    expect("форма: «или» не второе слово — None",
           thinkloop.question("акула дышит жабрами или лёгкими") is None,
           "")
    expect("форма: три слова — None",
           thinkloop.question("кот или акула") is None, "")
    expect("форма: однословный хвост — узнаётся",
           thinkloop.question("кот или акула спит")
           == ("кот", "акула", "спит"), "")
    expect("форма: X == Y — None",
           thinkloop.question("кот или кот дышит жабрами") is None, "")


def check_loop_one() -> None:
    """Сцена 3: знание одной стороны — ответ с показом проверки."""
    state = _state()
    _teach(state)
    started = time.monotonic()
    reply = repl_turn("мурза или клема ест рыбу", state)
    spent = time.monotonic() - started
    print("    ответ: {!r} ({:.3f} с)".format(reply, spent))
    expect("петля один: ответ называет мурза",
           "мурза" in reply and "клема или" not in reply.lower(), reply)
    expect("петля один: ответ показывает проверку обоих",
           "клема" in reply and "не нахожу" in reply, reply)
    expect("петля один: скорость < 0.5 с", spent < 0.5,
           "{:.3f} с".format(spent))


def check_loop_both() -> None:
    """Сцена 4: обе стороны подтверждены — честно оба."""
    state = _state()
    repl_turn("мурза ест рыбу", state)
    repl_turn("клема ест рыбу", state)
    reply = repl_turn("мурза или клема ест рыбу", state)
    print("    ответ: {!r}".format(reply))
    expect("петля оба: ответ называет обоих",
           "оба" in reply.lower(), reply)


def check_loop_none() -> None:
    """Сцена 5: знания нет — петля молчит (запасной + зона)."""
    state = _state()
    reply = repl_turn("мурза или клема ест рыбу", state)
    print("    ответ: {!r}".format(reply))
    lowered = reply.lower()
    expect("петля ноль: честное незнание (не выдумка)",
           "нечего" in lowered or "не знаю" in lowered
           or "научи" in lowered, reply)


def check_readonly() -> None:
    """Сцена 6: неподтверждённая гипотеза не пишет факт в память."""
    state = _state()
    _teach(state)  # знание: мурза — рыбу; клема — траву (НЕ рыбу)
    repl_turn("мурза или клема ест рыбу", state)
    phantom = state.memory.get_fact("клема ест рыбу")
    expect("read-only: гипотеза «клема ест рыбу» не записана",
           phantom is None, repr(phantom))


def check_no_phantom() -> None:
    """Сцена 7: вопрос выбора не пишет тройку «X или Y …»."""
    state = _state()
    _teach(state)
    repl_turn("мурза или клема ест рыбу", state)
    phantom = state.memory.get_fact("мурза или клема ест рыбу")
    expect("фантом: тройка «мурза или клема …» не записана",
           phantom is None, repr(phantom))


def check_fact_lookup() -> None:
    """Сцена 8: знание прямым фактом — петля достаёт и его."""
    state = _state()
    repl_turn("тровит это птица", state)
    repl_turn("мурза это рыба", state)
    reply = repl_turn("тровит или мурза это рыба", state)
    print("    ответ: {!r}".format(reply))
    expect("факт: ответ называет мурза",
           "мурза" in reply and "тровит или" not in reply.lower(), reply)


def check_neighbours() -> None:
    """Сцена 9: соседи петли не тронуты (хвостовой вопрос, выслушивание)."""
    state = _state()
    _teach(state)
    tail = repl_turn("мурза ест что", state)
    print("    хвостовой: {!r}".format(tail))
    expect("соседи: хвостовой вопрос жив (рыба)",
           "рыб" in tail, tail)
    again = repl_turn("клема ест траву", state)
    print("    повтор: {!r}".format(again))
    expect("соседи: повторное выслушивание живо",
           "помню" in again.lower() or "услышал" in again.lower(), again)


def check_determinism() -> None:
    """Сцена 10: два прогона одной памяти — дословно равный ответ."""
    first, second = _state(), _state()
    for state in (first, second):
        _teach(state)
    one = repl_turn("мурза или клема ест рыбу", first)
    two = repl_turn("мурза или клема ест рыбу", second)
    expect("детерминизм: повторы дословно равны", one == two,
           "{!r} != {!r}".format(one, two))


def check_kind() -> None:
    """Сцена 11: причина петли — вид «петля мысли» (методстат)."""
    from agi.core import answerkind

    kind = answerkind.kind("петля мысли: проверил мурза — нет, клема — да")
    expect("вид: причина петли — вид «петля мысли»",
           kind == "петля мысли", kind)


def check_ceilings() -> None:
    """Сцена 12: потолки строк изменённых модулей (гигиена 500)."""
    root = Path(__file__).resolve().parent.parent
    for name in ("agi/core/thinkloop.py", "agi/core/skillreg.py",
                 "agi/core/skillbranch.py", "agi/core/relationlisten.py",
                 "agi/core/roleparse.py", "agi/core/router.py",
                 "agi/core/answerkind.py"):
        path = root / name
        lines = len(path.read_text(encoding="utf-8").splitlines())
        expect("потолок: {} ≤ 500 строк".format(name),
               lines <= 500, str(lines))


def run_all() -> None:
    """Окно этапа 459: все сцены одним прогоном."""
    check_markers_new()
    check_form()
    check_loop_one()
    check_loop_both()
    check_loop_none()
    check_readonly()
    check_no_phantom()
    check_fact_lookup()
    check_neighbours()
    check_determinism()
    check_kind()
    check_ceilings()
    print("Окно этапа 459: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
