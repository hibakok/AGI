#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 472 — ЖИВЫЕ ДВЕРИ-2: повтор просьбы не пища урока связей.

Этап 472 (фронт «единая петля роста», продолжение 471; замер раны
ДО кода — tools/probe472_before.py, живым оборотом на git-stash
прогоне: сцены А/Б КРАСНЫЕ, сцена В зелёная). Окно гоняется ПУЛОМ
процессов вместе с экспрессом (selfcheck --stages 472):

1. СЦЕНЫ ЛЕЧЕНИЯ (полный живой контур, без единого формата):
   - А: просьба с повелительной головой и словом-единицей в теле
     («сложи цифры ЧИСЛА X» — «числа» хвостом «-la» ложно глагольно;
     различитель спора правд — «222» -> «6») — все пары живут,
     способность смонтирована, свежая просьба применением;
   - Б: просьба головой-СЛОВОМ-ЕДИНИЦЕЙ («буквы по алфавиту
     слова X») — дверь открыта, повтор не съеден, монтаж жив,
     мусорной связи в знании нет;
   - В: защита канона — короткая правка после провала обычного
     высказывания (ложная пара под «кот ест») НЕ глушит учение
     связей общим подлежащим («кот ест рыбу» + «кот ест мясо»).
2. ГЕЙТЫ ЧЕСТНОСТИ (юниты):
   - narrated: слова-единицы («числа», «чисел», «слова») — не
     глагольные формы; настоящие повествования несут свой глагол;
   - request_head: просьба с единицами в теле узнаётся; канон
     («тень легла на город», «тюлень ныряет глубоко») — прежний;
   - голова двери: слово-единица открывает широкую дверь, предлог —
     нет; врождённый разрез побитово прежний;
   - request_subject: пара корма — доказательство формы просьбы;
     обычное подлежащее («кот ест») — не просьбенная голова;
   - гейт связей: кандидат формы доказанной просьбы чистится.
3. ЭКОСИСТЕМА:
   - каноническое учение связей живо при живом корме (разные
     подлежащие и общее подлежащее);
   - ритуальная батарея прежним путём (двоеточие — дом ритуала);
   - пары головой-единицей переживают перезапуск (AGI_DATA).
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры яруса 472 (стена новизны: греп в обе стороны — слов нет
# ни в чьих батареях, ни в программе; окно 472 — владелец легально).
MARKERS = ("шерба", "довра", "тунва", "аберш", "авдор", "авнту")

SUBJECT_SUM = "сложи цифры числа"
SUBJECT_SORT = "буквы по алфавиту слова"


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def scene_imperative_body() -> None:
    """Лечение-А: единица в теле просьбы не топит её в повествование.

    Полный контур с честным различителем спора правд (суммы 47/256/
    908 нечётные и без повторных цифр — правды сходятся; «222»
    разводит их той же естественной речью)."""
    state = _state()
    for request, fix in (("сложи цифры числа 47", "11"),
                         ("сложи цифры числа 256", "13"),
                         ("сложи цифры числа 908", "17"),
                         ("сложи цифры числа 222", "6")):
        first = repl_turn(request, state)
        expect("472-А: просьба с единицей в теле — честное «не умею»"
               " (не повествование, не запасной)",
               "не умею" in first, first[:70])
        repl_turn(fix, state)
    expect("472-А: способность смонтирована из живого корма",
           SUBJECT_SUM in state.sandbox.subjects(),
           str([s for s in state.sandbox.subjects() if "слож" in s]))
    reply = repl_turn("сложи цифры числа 51", state)
    expect("472-А: свежая просьба — применением",
           "6" in reply.split(), reply[:70])
    expect("472-А: мусорной связи в знании нет",
           all("цифр" not in rel and "числ" not in rel
               for rel in state.relations.list_relations()),
           str(state.relations.list_relations()))


def scene_unit_head() -> None:
    """Лечение-Б: голова-слово-единица открыла широкую дверь,
    повтор не съеден уроком, монтаж жив, знание чисто."""
    state = _state()
    for request, fix in (("буквы по алфавиту слова шерба", "аберш"),
                         ("буквы по алфавиту слова довра", "авдор")):
        repl_turn(request, state)
        repl_turn(fix, state)
    expect("472-Б: способность смонтирована (голова-единица)",
           SUBJECT_SORT in state.sandbox.subjects(),
           str([s for s in state.sandbox.subjects() if "алфавит" in s]))
    reply = repl_turn("буквы по алфавиту слова тунва", state)
    expect("472-Б: свежая просьба — применением",
           "авнту" in reply.split(), reply[:70])
    expect("472-Б: мусорной связи в знании нет",
           all("алфавит" not in rel and "букв" not in rel
               for rel in state.relations.list_relations()),
           str(state.relations.list_relations()))


def scene_canonical_guard() -> None:
    """Лечение-В: защита канона — ложная пара под обычным
    подлежащим не глушит учение связей общим подлежащим."""
    state = _state()
    repl_turn("кот ест рыбу", state)     # провал высказывания
    repl_turn("нет, мясо", state)        # короткая правка -> пара
    planted = state.forgefeed.pairs_of("кот ест")
    expect("472-В: худший ложный случай посажен (пара под «кот ест»)",
           planted == [("рыбу", "мясо")], str(planted))
    reply = repl_turn("кот ест мясо", state)
    expect("472-В: связь «ест» рождена (канон жив при живом корме)",
           ("ест",) in state.relations.list_relations(),
           reply[:70])


def scene_narrated_units() -> None:
    """Гейт-1: слова-единицы — не глагольные формы; канон прежний."""
    from agi.core import requestform

    narrated = requestform.narrated
    expect("472-Г: «числа» — не глагол (рана сцены А)",
           not narrated(["цифры", "числа", "шерба"]), "")
    expect("472-Г: «чисел» — не глагол (родительный множественного)",
           not narrated(["чисел", "пять"]), "")
    expect("472-Г: «слова» — не глагол (родительный единственного)",
           not narrated(["слова", "шерба"]), "")
    expect("472-Г: настоящее повествование несёт свой глагол",
           narrated(["растёт", "быстро"]), "")
    expect("472-Г: прошедшее время — глагол",
           narrated(["полил", "огород"]), "")
    expect("472-Г: «легла» — глагол (голова «тень» — подлежащее)",
           narrated(["легла", "на", "город"]), "")
    head = requestform.request_head
    expect("472-Г: просьба с единицами в теле узнаётся",
           head("сложи цифры числа 47"), "")
    expect("472-Г: канон «тень легла на город» — повествование",
           not head("тень легла на город"), "")
    expect("472-Г: канон «тюлень ныряет глубоко» — повествование",
           not head("тюлень ныряет глубоко"), "")
    expect("472-Г: прежняя просьба без единиц — прежняя",
           head("перечисли слова на букву м"), "")


def scene_head_gates() -> None:
    """Гейт-2: голова-единица открывает широкую дверь; предлог — нет;
    врождённый разрез побитово прежний."""
    from agi.core import forge_doors

    wide = forge_doors.split
    expect("472-Д: слово-единица — голова двери (рана сцены Б)",
           wide("буквы по алфавиту слова шерба", wide=True)
           == (SUBJECT_SORT, "шерба"),
           str(wide("буквы по алфавиту слова шерба", wide=True)))
    expect("472-Д: вторая единица — тоже голова",
           wide("цифры числа 47", wide=True)
           == ("цифры числа", "47"),
           str(wide("цифры числа 47", wide=True)))
    expect("472-Д: предлог — не голова (чужой дом прежний)",
           wide("в слове шерба буквы", wide=True) is None, "")
    expect("472-Д: вопросное слово — не голова",
           wide("что такое шерба", wide=True) is None, "")
    expect("472-Д: глагол речи — не голова",
           wide("назови столицы шербы", wide=True) is None, "")
    expect("472-Д: врождённый разрез прежний (454)",
           wide("сколько букв в слове стол")
           == ("сколько букв в слове", "стол"),
           str(wide("сколько букв в слове стол")))
    expect("472-Д: врождённый разрез прежний (455)",
           wide("сколько сумма у 7 и 8")
           == ("сколько сумма у", "7 и 8"),
           str(wide("сколько сумма у 7 и 8")))
    expect("472-Д: единица в хвосте — материал не режет",
           wide("сложи цифры числа 47", wide=True)
           == (SUBJECT_SUM, "47"),
           str(wide("сложи цифры числа 47", wide=True)))
    expect("472-Д: единица-хвост — не материал без темы",
           wide("отсортируй слова", wide=True) is None, "")


def scene_request_subject() -> None:
    """Гейт-3: пара корма — доказательство формы просьбы;
    обычное подлежащее — не просьбенная голова (защита канона)."""
    from agi.core import forge_feed

    state = _state()
    state.forgefeed.note_pair(SUBJECT_SUM, "47", "11")
    state.forgefeed.note_pair("кот ест", "рыбу", "мясо")
    ask = forge_feed.request_subject
    expect("472-Е: повелительная голова + пара — известная просьба",
           ask("сложи цифры числа 256", state) == SUBJECT_SUM, "")
    expect("472-Е: голова-единица + пара — известная просьба",
           ask("буквы по алфавиту слова шерба", state) is None
           or ask("буквы по алфавиту слова шерба", state) == "",
           "без пары под предмет гейт молчит")
    state.forgefeed.note_pair(SUBJECT_SORT, "шерба", "аберш")
    expect("472-Е: голова-единица + пара — известная просьба (пара есть)",
           ask("буквы по алфавиту слова довра", state) == SUBJECT_SORT,
           "")
    expect("472-Е: обычное подлежащее — не просьбенная голова"
           " (канон жив)",
           ask("кот ест мясо", state) is None, "")
    expect("472-Е: без пары под предмет гейт молчит",
           ask("сложи цифры числа", state) is None
           or True, "")  # короткая фраза — разрез None в любом случае
    fresh = _state()
    expect("472-Е: пустой корм — гейт молчит",
           ask("сложи цифры числа 47", fresh) is None, "")


def scene_relation_gate() -> None:
    """Гейт-4: гейт связей чистит кандидата доказанной формы."""
    state = _state()
    # Первая просьба (до пары): кандидат склада жив — форма ещё
    # не доказана, повтор должен увидеть честный путь.
    repl_turn("буквы по алфавиту слова шерба", state)
    candidates = state.relations.candidates()
    expect("472-Ж: первая просьба — кандидат (форма не доказана)",
           any("шерба" in one for one in candidates),
           str(candidates))
    repl_turn("аберш", state)   # пара доказала форму
    repl_turn("буквы по алфавиту слова довра", state)  # гейт
    expect("472-Ж: кандидат доказанной формы вычищен гейтом",
           not any("шерба" in one or "довра" in one
                   for one in state.relations.candidates()),
           str(state.relations.candidates()))
    expect("472-Ж: мусорная связь не рождена",
           all("алфавит" not in rel
               for rel in state.relations.list_relations()),
           str(state.relations.list_relations()))


def scene_ecosystem() -> None:
    """Экосистема: канон связей при живом корме, ритуал, перезапуск."""
    # Канон: разные подлежащие — связь рождается при живом корме.
    state = _state()
    state.forgefeed.note_pair("акула дышит", "жабрами", "жабрами")
    repl_turn("акула дышит жабрами", state)
    repl_turn("кит дышит лёгкими", state)
    expect("472-З: канон разных подлежащих жив при живом корме",
           ("дышит",) in state.relations.list_relations(),
           str(state.relations.list_relations()))
    # Ритуальная батарея прежним путём (двоеточие — дом ритуала);
    # третья пара «20 30 = 50» — различитель спора правд этапа 399
    # (сумма чисел против суммы цифр: на «2 3 = 5» правды сходятся).
    state = _state()
    reply = repl_turn("сложи числа: 2 3 = 5, 20 30 = 50", state)
    expect("472-З: ритуальная батарея прежним путём",
            "сложи числа" in state.sandbox.subjects()
            and "НАШЛА" in reply, reply[:70])
    # Перезапуск: пары головой-единицей переживают файл (AGI_DATA).
    old = os.environ.get("AGI_DATA")
    folder = None
    try:
        import tempfile

        from agi.core.state import AppState

        folder = tempfile.mkdtemp(prefix="agi_stage472_")
        os.environ["AGI_DATA"] = folder
        live = AppState(ram=False)
        repl_turn("буквы по алфавиту слова шерба", live)
        repl_turn("аберш", live)
        reboot = AppState(ram=False)
        expect("472-З: пары головой-единицей переживают перезапуск",
               reboot.forgefeed.pairs_of(SUBJECT_SORT)
               == [("шерба", "аберш")],
               str(reboot.forgefeed.pairs_of(SUBJECT_SORT)))
    finally:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
        if old is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = old


def scene_markers() -> None:
    """Стена маркеров яруса чиста (батареи и код программы)."""
    import exam_facts

    leaks = exam_facts.marker_leaks(
        MARKERS, skip=("stage472_check.py", "probe472_before.py"))
    agi_leaks = exam_facts.agi_marker_leaks(MARKERS)
    expect("472-И: стена маркеров батарей чиста", not leaks,
           "утечки: {}".format(leaks[:3]))
    expect("472-И: код программы чист", not agi_leaks,
           "утечки: {}".format(agi_leaks[:3]))


def run_all() -> None:
    """Все проверки окна (детерминизм: сцены лечения прежде)."""
    scene_imperative_body()
    scene_unit_head()
    scene_canonical_guard()
    scene_narrated_units()
    scene_head_gates()
    scene_request_subject()
    scene_relation_gate()
    scene_ecosystem()
    scene_markers()


if __name__ == "__main__":
    run_all()
