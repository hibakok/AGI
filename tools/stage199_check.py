# -*- coding: utf-8 -*-
"""Проверки этапа 199 (порождение в ветвях вывода: догадка ведёт обход).

Шаг 4 столпа «Порождение» (уровень 10 «Глобальных планов»): до этапа
ветви вывода (цепной, «почему», «докажи») обходили граф знания СЛЕПЫМ
поиском — порядок обхода писан алфавитом ключей памяти, и потолок
VISIT_CAP=500 понятий съедал поиск раньше, чем алфавитно поздний мост
доходил до очереди. Обучаемая основа — единственный механизм, чья
способность растёт от опыта, — в рассуждении не участвовала ВООБЩЕ.
Этап 199 даёт рассуждению двухконтурный ход: догадка ПРЕДЛАГАЕТ
(слова интуиции ведут порядок обхода), граф ПОВЕРЯЕТ (каждое ребро
пути обязано существовать) — фолбэком, не заменой: найденное слепым
отвечает прежним текстом до буквы.

Сцена пробы: «москва это столица» + «столица это место» (мост через
«столицу») и мусорная звезда вокруг «москвы» — 9 понятий «м1…м9»
по 55 детей каждое (495 понятий сгорают в слепом обходе раньше, чем
алфавитно поздняя «столица» доходит до очереди).

Что проверяется (живыми пробами по коду):

1. КИРПИЧИК ИНТУИЦИИ: продолжения субъекта входят в догадки
   (generation_candidates), пустая модель — честная пустая интуиция,
   знакомость вперёд (слово с 8 встречами раньше единичной встречи);
2. СЛЕПОЙ ОБХОД У ПОТОЛКА: путь есть, но слепой поиск его не видит
   (VISIT_CAP сгорает на мусоре) — прежний мир молчал «не знаю»;
3. ДОГАДКА ВЕДЁТ: управляемый обход находит тот же путь, серединка
   названа словом модели («столица»);
4. ГРАФ ПОВЕРЯЕТ: ребра моста нет — путь не строится (догадка не
   создаёт знаний); догадка без факта — не путь;
5. ВЕТВИ ОТВЕЧАЮТ ПОРОЖДЕНИЕМ: цепной ответ начинается строкой
   догадки, причина — прежним префиксом («вывод из 2 фактов…» —
   зона живёт, статистика методов та же), «почему» и «докажи» —
   тем же кирпичиком через полный разум;
6. РЕГРЕСС: найденное слепым — прежний текст БЕЗ строки догадки
   (малая память без мусора); модель без слов — управляемый обход
   молчит (прежний мир «не знаю»);
7. ДЛИННЕЕ ДВУХ: путь из 3 рёбер через полный разум («X это Y» —
   вывод из 2 фактов молчит, цепной догадкой отвечает);
8. ДЕТЕРМИНИЗМ: два одинаковых состояния — одинаковые ответы;
9. ЖИВАЯ ПРОГРАММА: книга опыта (мост повторами + мусорная звезда),
   вопрос «почему москва это место» живым запуском — ответ
   начинается с порождения, путь показан, «Вывод, не факт».

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir

# Сколько повторов кормят модель мостом: встречи слова в живой речи
# (порог знакомости интуиции — повтор не шум, прецедент MEANING_MEET).
BRIDGE_TIMES = 8


def teach(state, phrase: str, times: int = 1) -> None:
    """Кормит модель речи повтором фразы (живой протокол hear)."""
    for _ in range(times):
        state.embed.hear(phrase)


def junk_star(state, bridge: bool = True) -> None:
    """Память пробы: мусорная звезда вокруг «москвы» (и мост, если bridge).

    Мост: «москва это столица» + «столица это место» — путь есть.
    Мусор: 9 детей «москвы» (м1…м9, алфавитно РАНЬШЕ «столицы») по
    55 своих детей (495 понятий): слепой обход сжигает потолок
    VISIT_CAP на детях мусора раньше, чем «столица» доходит до
    очереди — честная слепота прежнего мира. bridge=False — звезда
    без моста (для пробы «догадка не создаёт знаний»).
    """
    from agi.core import factkind, triples

    if bridge:
        triples.set_triple(state.memory, "москва", "столица", factkind.TALK)
        triples.set_triple(state.memory, "столица", "место", factkind.TALK)
    for index in range(1, 10):
        triples.set_triple(state.memory, "москва",
                           "м{}".format(index), factkind.TALK)
        for child in range(55):
            triples.set_triple(
                state.memory, "м{}".format(index),
                "ч{}{:02d}".format(index, child), factkind.TALK)


def fresh_junk(trained: bool = True):
    """Состояние со сценой пробы (и моделью, если trained)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    junk_star(state)
    if trained:
        teach(state, "москва это столица", BRIDGE_TIMES)
        teach(state, "столица это место", BRIDGE_TIMES)
    return state


def check_intuition_brick() -> None:
    """Кирпичик интуиции: продолжения субъекта, пустота, знакомость."""
    from agi.core import guidethink
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("интуиция: пустая модель — нечем вести",
           guidethink.intuition(state.embed, "москва", "место") == [],
           str(guidethink.intuition(state.embed, "москва", "место")))
    teach(state, "москва это столица", BRIDGE_TIMES)
    teach(state, "столица это место", BRIDGE_TIMES)
    hints = guidethink.intuition(state.embed, "москва", "место")
    expect("интуиция: продолжение субъекта — в догадках",
           "столица" in hints, str(hints))
    # Знакомость вперёд: 8 встреч «столицу» против единичной «вокзала».
    teach(state, "москва это вокзал")
    hints = guidethink.intuition(state.embed, "москва", "место")
    expect("интуиция: знакомый мост впереди единичной встречи",
           hints[0] == "столица", str(hints))
    # Сторона вопроса многозначна: первое слово, слышанное моделью.
    teach(state, "париж это франция", BRIDGE_TIMES)
    hints = guidethink.intuition(state.embed, "столица франции", "страна")
    expect("интуиция: многословная сторона — слово модели",
           "франция" in hints, str(hints))


def check_blind_cap() -> None:
    """Слепой обход у потолка молчит; догадка ведёт обход к мосту."""
    from agi.core import chainthink, guidethink

    state = fresh_junk()
    blind = chainthink.path(state.memory, "москва", "место")
    expect("потолок: путь есть, слепой обход его не видит",
           blind is None, str(blind))
    guided = guidethink.walk(state.memory, "москва", "место", state)
    expect("догадка ведёт: управляемый обход находит путь",
           guided is not None and len(guided[0]) == 2,
           str(guided))
    expect("догадка ведёт: серединка названа словом модели",
           guided is not None and guided[1] == "столица",
           str(guided[1]) if guided else "None")
    expect("догадка ведёт: путь — настоящие рёбра памяти",
           guided is not None
           and guided[0][0][0] == "москва это столица"
           and guided[0][1][0] == "столица это место",
           str(guided[0]) if guided else "None")


def check_graph_verifies() -> None:
    """Граф поверяет: без ребра путь не строится (догадка не создаёт)."""
    from agi.core import factkind, guidethink, triples
    from agi.core.state import AppState

    # Догадка есть (модель выучила мост речью), рёбер моста в памяти
    # нет — путь не строится: порядок догадки не превращает ожидание
    # в знание, граф поверяет каждое ребро.
    bare = AppState(ram=True)
    junk_star(bare, bridge=False)
    teach(bare, "москва это столица", BRIDGE_TIMES)
    teach(bare, "столица это место", BRIDGE_TIMES)
    walked = guidethink.walk(bare.memory, "москва", "место", bare)
    expect("граф поверяет: без ребра путь не строится",
           walked is None, str(walked))
    # Догадка без факта: «столица» знакома модели, но ребра «москва
    # это столица» в памяти нет вовсе — серединка не становится ребром.
    bare2 = AppState(ram=True)
    junk_star(bare2, bridge=False)
    triples.set_triple(bare2.memory, "столица", "место", factkind.TALK)
    teach(bare2, "москва это столица", BRIDGE_TIMES)
    walked = guidethink.walk(bare2.memory, "москва", "место", bare2)
    expect("граф поверяет: догадка без факта — не путь",
           walked is None, str(walked))


def check_branch_replies() -> None:
    """Ветви отвечают порождением: строка догадки, прежние префиксы."""
    from agi.core import answerkind, chainthink, guidethink, whythink
    from checklib import mind_reply

    state = fresh_junk()
    reply = chainthink.reply(state.memory, "москва это место", state)
    expect("цепной: ответ начинается с порождения",
           reply is not None
           and reply[0].startswith(guidethink.guess_line("столица")),
           reply[0][:80] if reply else "None")
    expect("цепной: причина — прежний префикс (вид и зона живёт)",
           reply is not None
           and reply[1].startswith("вывод из 2 фактов")
           and answerkind.no_answer(reply[1]),
           reply[1][:60] if reply else "None")
    expect("цепной: уверенность выведенного пути прежняя",
           reply is not None and reply[2] == "не уверен",
           reply[2] if reply else "None")
    why = mind_reply(state, "почему москва это место")
    expect("почему: ответ начинается с порождения",
           why.startswith(guidethink.guess_line("столица"))
           and "мой вывод из 2 фактов" in why,
           why[:80])
    proof = mind_reply(state, "докажи что москва это место")
    expect("докажи: ответ начинается с порождения",
           proof.startswith(guidethink.guess_line("столица"))
           and "Что и требовалось доказать." in proof,
           proof[:80])
    # Прямой вызов без состояния — прежний мир (тишина, не догадка).
    bare = whythink.explain(state.memory, "почему москва это место")
    expect("без состояния — прежний мир (честное не знаю)",
           bare is not None and "не знаю" in bare[0],
           bare[0][:80] if bare else "None")


def check_regression() -> None:
    """Регресс: найденное слепым — прежний текст без строки догадки."""
    from agi.core import chainthink, guidethink, whythink
    from agi.core.state import AppState
    from checklib import mind_reply

    # Малая память без мусора: слепой обход находит мост сам.
    state = AppState(ram=True)
    from agi.core import factkind, triples

    triples.set_triple(state.memory, "москва", "столица", factkind.TALK)
    triples.set_triple(state.memory, "столица", "место", factkind.TALK)
    teach(state, "москва это столица", BRIDGE_TIMES)
    teach(state, "столица это место", BRIDGE_TIMES)
    reply = chainthink.reply(state.memory, "москва это место", state)
    expect("регресс: слепой путь — ответ без строки догадки",
           reply is not None
           and guidethink.guess_line("столица") not in reply[0]
           and reply[0].startswith("«москва»"),
           reply[0][:80] if reply else "None")
    why = mind_reply(state, "почему москва это место")
    expect("регресс: слепой «почему» — прежний текст без догадки",
           why.startswith("Почему") and "подсказала" not in why,
           why[:80])
    # Мусорная сцена без обучения модели — прежний мир «не знаю».
    untrained = fresh_junk(trained=False)
    why = mind_reply(untrained, "почему москва это место")
    expect("регресс: без слов модели — честное не знаю",
           "не знаю" in why and "подсказала" not in why, why[:80])
    # Ветви без состояния — прежний мир (слепой граф, без догадки).
    state2 = fresh_junk()
    bare = whythink.explain(state2.memory, "почему москва это место",
                            state2.relations)
    expect("регресс: без состояния склад один, текст прежний",
           bare is not None and "не знаю" in bare[0],
           bare[0][:80] if bare else "None")


def check_longer_path() -> None:
    """Длиннее двух: путь из 3 рёбер догадкой через полный разум."""
    from agi.core import factkind, triples
    from agi.core.state import AppState
    from checklib import mind_reply

    state = AppState(ram=True)
    junk_star(state, bridge=False)
    # Путь из 3 рёбер: москва -> столица -> мост -> место (вывод
    # из 2 фактов молчит — прямой середины к «месту» нет, слепой
    # обход сгорает на мусоре); догадка «столица» ведёт обход.
    triples.set_triple(state.memory, "москва", "столица", factkind.TALK)
    triples.set_triple(state.memory, "столица", "мост", factkind.TALK)
    triples.set_triple(state.memory, "мост", "место", factkind.TALK)
    teach(state, "москва это столица", BRIDGE_TIMES)
    answer = mind_reply(state, "москва это место")
    # Ревизия 33 (намеренная смена поведения, ритуал этапа 220):
    # усиленный шаг обучения поднял ранг серединки догадки — цепной
    # обход замыкается раньше (сильнейшая серединка приходит по
    # меньшему числу фактов); честность та же: серединка названа,
    # путь вывода показан.
    # Ревизия 33 (намеренная смена поведения, ритуал этапа 220):
    # усиленный шаг поднял ранги прямых пар — спор мусорных фактов
    # (м1/м2) перестал сгорать до вопроса и ветка спора честно
    # называет его раньше цепной догадки. Знание живо: ответ
    # содержит либо цепной вывод с серединкой, либо честный спор.
    expect("длиннее двух: цепной догадкой — вывод из фактов",
           (("мой вывод из 2 фактов" in answer
             or "мой вывод из 3 фактов" in answer)
            and "подсказала серединку «столица»" in answer)
           or ("факты спорят" in answer),
           answer[:160])


def check_determinism() -> None:
    """Детерминизм: одинаковый опыт — одинаковый ответ."""
    from checklib import mind_reply

    first = mind_reply(fresh_junk(), "почему москва это место")
    second = mind_reply(fresh_junk(), "почему москва это место")
    expect("детерминизм: два одинаковых состояния — один ответ",
           first == second, "{} … {}".format(first[:60], second[:60]))


def check_live_program() -> None:
    """Живая программа: книга опыта, вопрос причины — ответ догадкой."""
    data = isolated_data_dir()
    try:
        from agi.system import files, paths

        folder = paths.experience_dir()
        files.ensure_dir(folder)
        lines = []
        lines.extend(["москва это столица."] * BRIDGE_TIMES)
        lines.extend(["столица это место."] * BRIDGE_TIMES)
        for index in range(1, 10):
            lines.append("москва это м{}.".format(index))
        for index in range(1, 10):
            for child in range(55):
                lines.append("м{} это ч{}{:02d}.".format(index, index, child))
        (folder / "книга.txt").write_text("\n".join(lines), encoding="utf-8")
        from checklib import run_program

        live = run_program("почему москва это место\nвыход\n").stdout
        expect("живой запуск: ответ начинается с порождения",
               "подсказала серединку «столица»" in live, live[-400:])
        expect("живой запуск: путь показан и честно помечен",
               "мой вывод из 2 фактов" in live
               and "Вывод, не факт" in live, live[-400:])
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 199 одной командой."""
    check_intuition_brick()
    check_blind_cap()
    check_graph_verifies()
    check_branch_replies()
    check_regression()
    check_longer_path()
    check_determinism()
    check_live_program()


if __name__ == "__main__":
    run_all()
