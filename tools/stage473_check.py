#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 473 — ПРОГРАММЫ, ПИШУЩИЕ ЗНАНИЕ: пачка и гипотеза.

Этап 473 (фронт «единая петля роста», шаг 5 части 15; замер раны
ДО кода — tools/probe473_before.py, сцены А–Г КРАСНЫЕ; лечение —
tools/probe473_after.py 8/8 ЗЕЛЁНЫХ; разведка — tools/
explore473_knowledge.py + Наработки/ЭТАП_473_дизайн.md). Окно
гоняется ПУЛОМ процессов вместе с экспрессом (selfcheck --stages 473):

1. СЦЕНЫ ЛЕЧЕНИЯ (полный живой контур, без единого формата):
   - А: ПАЧКА КЛАССА с тире («зурпа, кылт и хлюм — блямжы») —
     тройка НА ЧЛЕНА, класс в единственном числе, выбор по классу
     жив;
   - Б: пачка со связью «это» — два члена, мусорной многословной
     тройки НЕТ (прежде — одна нерабочая);
   - В: пачка ИЗВЕСТНОГО класса («зурпа и кылт это сныпы» после
     «хлюм это снып») — приведение по таблице (префикс), класс один;
   - Г: ГИПОТЕЗА ИЗ МАТЕРИАЛА — просьба-выборка живым контуром
     (просьба любой головой -> правка -> пара -> монтаж): знание
     выросло видом «вывод», способность смонтирована, свежая
     просьба отвечает применением;
   - Д: КОНТРОЛЬ КАНОНА 462 — одиночное учение и выбор живы.

2. ГРАНИЦЫ ЧЕСТНОСТИ:
   - пачка без связи мусора не пишет (дорога смысла не тронута);
   - член с чужим классом — гипотеза честно молчит, чужой факт цел;
   - строковая правда главнее гипотезы (батарея реверса монтируется
     строкой, знание не пишется вовсе);
   - порядок гейтов: без знания — «пара»/«не нашлось» прежние.

3. ЮНИТЫ (кирпичики):
   - classword.reduce_class — порядок честности: точный класс,
     класс-префикс, усечение ы/и, как сказано;
   - classhear.pack_members — запятые и «и» — границы членов,
     многословный член — один член, значение из двух слов — не пачка;
   - forge_hypo.class_word — форма выбора: [класс, из], [ASK,
     класс, из], [повеление, класс, из]; чужие («кто летает
     быстро из») — None;
   - forge_doors.split — широкий разрез списка (из + голый список)
     канонично: врождённый разрез побитово прежний;
   - sanstext: ASK-голова формы «знание» — дом двери применения.

4. ЭКОСИСТЕМА:
   - каноническое учение связей живо при живом корме выбора;
   - посадка гипотезы переживает перезапуск (AGI_DATA).
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры яруса 473 (стена новизны, греп в обе стороны — слова
# не встречаются ни в чьих батареях, ни в программе; окно 473 —
# владелец легально).
MARKERS = ("блямж", "зурпа", "кылт", "хлюм", "жимса", "снып", "ловди",
           "мелда", "пилва")


def _table(state):
    from agi.core import forge_knowledge

    return forge_knowledge.table(state)


def scene_pack_dash() -> None:
    """А: пачка с тире — тройка на члена, класс единственный."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = repl_turn("зурпа, кылт и хлюм — блямжы", state)
    table = _table(state)
    expect("473-А: тройка на каждого члена",
           table.get("зурпа") == "блямж" and table.get("кылт") == "блямж"
           and table.get("хлюм") == "блямж",
           "таблица: {}".format(table))
    expect("473-А: ответ подтверждает всех",
           "зурпа" in answer and "хлюм" in answer, answer[:80])
    fresh = repl_turn("какие блямжы из кылт зурпа жимса", state)
    expect("473-А: выбор по классу жив",
           "кылт" in fresh and "зурпа" in fresh and "жимса" not in
           fresh.split(), fresh[:80])


def scene_pack_link() -> None:
    """Б: пачка со связью «это» — члены по одному, мусора нет."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зурпа и кылт это блямжы", state)
    table = _table(state)
    subjects = [key for key, _ in state.memory.items()]
    expect("473-Б: два члена одним высказыванием",
           table.get("зурпа") == "блямж" and table.get("кылт") == "блямж",
           "таблица: {}".format(table))
    expect("473-Б: мусорной многословной записи нет",
           not any(key.startswith("зурпа и кылт") for key in subjects),
           "мусорный субъект пачки остался: {}".format(subjects))


def scene_pack_known() -> None:
    """В: пачка известного класса — приведение по таблице."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("хлюм это снып", state)
    repl_turn("зурпа и кылт это сныпы", state)
    table = _table(state)
    expect("473-В: множественное приведено к живому классу",
           table.get("зурпа") == "снып" and table.get("кылт") == "снып"
           and table.get("хлюм") == "снып",
           "таблица: {}".format(table))


def scene_hypothesis() -> None:
    """Г: гипотеза из материала — знание растёт из примеров."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for request, fix in (
            ("блямжы из зурпа кылт хлюм", "зурпа кылт"),
            ("блямжы из кылт хлюм зурпа жимса", "кылт зурпа")):
        repl_turn(request, state)
        repl_turn(fix, state)
    table = _table(state)
    expect("473-Г: знание выросло из материала",
           table.get("зурпа") == "блямж" and table.get("кылт") == "блямж",
           "таблица: {}".format(table))
    expect("473-Г: способность смонтирована",
           "блямжы из" in state.sandbox.subjects(),
           "монтаж не произошёл")
    fresh = repl_turn("блямжы из хлюм зурпа кылт жимса", state)
    expect("473-Г: свежая просьба — применением",
           "зурпа кылт" in fresh, fresh[:80])


def scene_canon() -> None:
    """Д: канон 462 жив (одиночное учение и выбор)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зола это пёстр", state)
    repl_turn("крап это пёстр", state)
    fresh = repl_turn("какие пёстры из зола крап галька", state)
    expect("473-Д: канон выбора по классу жив",
           "зола" in fresh and "крап" in fresh and "галька" not in
           fresh.split(), fresh[:80])


def scene_borders() -> None:
    """Границы: без связи чисто; чужой класс молчит; строка главнее."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зурпа и кылт блямжы", state)
    expect("473-Е: пачка без связи — мусора нет",
           not _table(state), "таблица: {}".format(_table(state)))

    state = AppState(ram=True)
    repl_turn("хлюм это снып", state)
    for request, fix in (
            ("блямжы из хлюм зурпа кылт", "хлюм кылт"),
            ("блямжы из зурпа хлюм кылт жимса", "хлюм кылт")):
        repl_turn(request, state)
        repl_turn(fix, state)
    expect("473-Ж: чужой класс цел, гипотеза молчит",
           _table(state).get("хлюм") == "снып"
           and "блямжы из" not in state.sandbox.subjects()
           and _table(state).get("зурпа") != "блямж",
           "таблица: {} смонтировано: {}".format(
               _table(state), state.sandbox.subjects()))

    state = AppState(ram=True)
    for request, fix in (
            ("ловди из кылт зурпа", "зурпа кылт"),
            ("ловди из зурпа хлюм", "хлюм зурпа")):
        repl_turn(request, state)
        repl_turn(fix, state)
    expect("473-З: строковая правда главнее гипотезы",
           "ловди из" in state.sandbox.subjects() and not _table(state),
           "таблица: {} смонтировано: {}".format(
               _table(state), state.sandbox.subjects()))


def scene_units() -> None:
    """Юниты: кирпичи слова, разборы, ворота, разрез."""
    from agi.core import classhear, classword, forge_doors, forge_hypo
    from agi.core.state import AppState

    expect("473-И: точный класс таблицы — как есть",
           classword.reduce_class("блямж", {"зурпа": "блямж"}) == "блямж")
    expect("473-И: класс-префикс — множественное живого класса",
           classword.reduce_class("блямжы", {"зурпа": "блямж"}) == "блямж")
    expect("473-И: усечение ы/и нового класса",
           classword.reduce_class("пилвесы") == "пилвес")
    expect("473-И: без улики — как сказано",
           classword.reduce_class("мелда") == "мелда")
    pack = classhear.pack_members("зурпа, кылт и красный хлюм это блямжы",
                                  "блямжы")
    expect("473-И: члены по запятым и «и», многословный — один",
           pack == (["зурпа", "кылт", "красный хлюм"], "блямжы"),
           "разбор: {!r}".format(pack))
    expect("473-И: значение из двух слов — не пачка",
           classhear.pack_members("зурпа и кылт это два мира",
                                  "два мира") is None)
    expect("473-И: класс-слово формы выбора",
           forge_hypo.class_word("блямжы из") == "блямжы"
           and forge_hypo.class_word("какие мелды из") == "мелды"
           and forge_hypo.class_word("покажи мелдов из") == "мелдов",
           "класс-слова: {!r} {!r} {!r}".format(
               forge_hypo.class_word("блямжы из"),
               forge_hypo.class_word("какие мелды из"),
               forge_hypo.class_word("покажи мелдов из")))
    expect("473-И: чужая форма — честный None",
           forge_hypo.class_word("кто летает быстро из") is None
           and forge_hypo.class_word("сколько букв в слове") is None)
    expect("473-И: широкий разрез списка",
           forge_doors.split("блямжы из зурпа кылт хлюм", wide=True)
           == ("блямжы из", "зурпа кылт хлюм"))
    expect("473-И: канон широкого разреза побитово",
           forge_doors.split("буквы по алфавиту слова галька", wide=True)
           == ("буквы по алфавиту слова", "галька")
           and forge_doors.split("сколько сумма у 7 и 8", wide=False)
           == ("сколько сумма у", "7 и 8"),
           "разрезы: {!r} {!r}".format(
               forge_doors.split("буквы по алфавиту слова галька",
                                 wide=True),
               forge_doors.split("сколько сумма у 7 и 8", wide=False)))


def scene_restart() -> None:
    """Перезапуск: посадка гипотезы и способность переживают рестарт."""
    import tempfile

    from agi.core.state import AppState

    folder = tempfile.mkdtemp(prefix="agi_473_")
    old_data = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        state = AppState()
        for request, fix in (
                ("блямжы из зурпа кылт хлюм", "зурпа кылт"),
                ("блямжы из кылт хлюм зурпа жимса", "кылт зурпа")):
            repl_turn(request, state)
            repl_turn(fix, state)
        fresh = AppState()
        answer = repl_turn("блямжы из хлюм зурпа кылт жимса", fresh)
        expect("473-К: знание переживает перезапуск",
               _table(fresh).get("зурпа") == "блямж",
               "таблица: {}".format(_table(fresh)))
        expect("473-К: способность переживает перезапуск",
               "блямжы из" in fresh.sandbox.subjects()
               and "зурпа кылт" in answer,
               "смонтировано: {} ответ: {!r}".format(
                   fresh.sandbox.subjects(), answer[:70]))
    finally:
        if old_data is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = old_data
        shutil.rmtree(folder, ignore_errors=True)


def scene_relations_canon() -> None:
    """Экосистема: учение связей живо при живом корме выбора."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("пилва ест бусину", state)
    repl_turn("пилва ест крап", state)
    relations = [rel for rel in state.relations.list_relations()]
    expect("473-Л: каноническое учение связей живо",
           bool(relations), "связи: {}".format(relations or "-"))


def run_all() -> None:
    """Все проверки окна (детерминизм: стена новизны прежде сцен)."""
    print("ОКНО 473: программы, пишущие знание — стена новизны")
    import exam_facts

    leaks = exam_facts.marker_leaks(MARKERS, skip=("stage473_check.py",))
    expect("новизна: маркеры окна не в чужих проверках", not leaks,
           "утечки: {}".format(leaks))
    code_leaks = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not code_leaks, "утечки: {}".format(code_leaks))
    print("— сцены лечения")
    scene_pack_dash()
    scene_pack_link()
    scene_pack_known()
    scene_hypothesis()
    scene_canon()
    print("— границы честности")
    scene_borders()
    print("— юниты кирпичиков")
    scene_units()
    print("— экосистема и перезапуск")
    scene_relations_canon()
    scene_restart()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL, PASS

    print("Итог: {}/{} проверок пройдено.".format(len(PASS),
                                                  len(PASS) + len(FAIL)))
    sys.exit(1 if FAIL else 0)
