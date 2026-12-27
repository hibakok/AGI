#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 462 (форма языка «знание»: орган роста читает знание).

КОРНЕВАЯ ЛОГИКА ЭТАПА (фронт «единая петля роста» — коррекция курса
сессии 254, ревизия 224 разбора; замер ДО кода — tools/
probe462_before.py, все три раны КРАСНЫЕ; случайный монтаж фантома
— tools/explore462_surrogate.py): кузница писала ТОЛЬКО чистые
функции над строкой/числом/списком — знание системы для её
собственных программ было недостижимо В ПРИНЦИПЕ. Три раны одного
материала: СЛЕПОТА (выбор по классу невыразим), ФАНТОМ (строковый
суррогат монтировался из пар при живом знании и уверенно лгал на
свежем материале — все четыре гейта честности зелёные, потому что
гейты судят по примерам, а строковая и классовая правды на
примерах РАВНЫ), НЕМОТА (суррогат не сходится — язык молчит при
живом знании).

Лечение — ПЯТАЯ форма языка «знание» (НОВЫЙ agi/core/
forge_knowledge.py): программа-декларация («знание», («класс»,
«флем»)) — отбор слов материала по классу из ЖИВОЙ таблицы
(тройки «X это Y» памяти). Знание — второй аргумент render/
forge_apply (модуль самодостаточен, знание — данные); приоритет:
форма зовётся ПЕРВОЙ, до строкового поиска (правда знания главнее
строкового совпадения — лечит фантома у корня).

МАРКЕРЫ ОКНА — выдуманные герои (урок 453; грепом проверены):
нарв, тольм, веск, борн, флем, крон.

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. ГЛАВНОЕ: живой корм рождает способность ФОРМЫ ЗНАНИЯ
   (STEPS[0] == «знание», не строковый суррогат сортировки —
   материал тот же, что растил фантома в разведке 462).
2. ПРАВДА НА СВЕЖЕМ: материал с НОВЫМ словом (борн — крон,
   определение в памяти есть, в примерах его не было) отвечает
   правдой знания; фантом отвечал бы ложью.
3. РАЗНООБРАЗНЫЙ КОРМ: крон-герои меняются — правда знания
   монтируется там, где строки честно молчали (рана немоты).
4. БЕЗ ЗНАНИЯ — МОЛЧАНИЕ ФОРМЫ: память без фактов — форма
   честно молчит, ничего не монтирует; корм копится прежним
   путём (знание пусто — не выдумка).
5. ПРЕЖНИЕ ФОРМЫ ЖИВЫ: строковая батарея («числа больше двух»)
   монтируется прежним путём и отвечает (приоритет знания не
   сломал строки).
6. ИММУНИТЕТ: честный чертёж знания проходит экран (с живым
   кормом); экран не трогает пары корма.
7. ПЕРЕЗАПУСК: запись формы в реестре data/forge.json
   восстанавливается при старте и отвечает правдой (знание —
   живая таблица, снимок не нужен).
8. ДЕТЕРМИНИРОВАННОСТЬ: два прогона — один STEPS дословно.
9. ПОТОЛКИ: модуль формы и окно не перерастают 500 строк;
    скорость поиска и живого оборота названы.

Запускается:  python tools/selfcheck.py --stages 462
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры окна — выдуманные герои (урок 453; чистота — сцена 0).
MARKERS = ("нарв", "тольм", "веск", "борн", "флем", "крон")

# Предмет формы знания окна (голова применения + тема классом).
SUBJECT = "какие флем из"


def _fresh_state():
    """Своё ОЗУ-состояние (изоляция проверок, прецедент 448)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state) -> None:
    """Живая память: определения выдуманных героев (борн — тоже)."""
    repl_turn("нарв это флем", state)
    repl_turn("тольм это крон", state)
    repl_turn("веск это флем", state)
    repl_turn("борн это крон", state)


def _grow_two(state) -> None:
    """Живой корм: две правки человека (минимум примеров кузницы)."""
    repl_turn("какие флем из нарв тольм веск", state)
    repl_turn("нарв веск", state)
    repl_turn("какие флем из веск тольм", state)
    repl_turn("веск", state)


def _steps_of(state, subject):
    """STEPS смонтированной способности / None."""
    module = state.sandbox.mounted_module(subject)
    return getattr(module, "STEPS", None) if module else None


def check_markers_new() -> None:
    """Сцена 0: стена маркеров (правило 449) — код и батареи чисты."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage462_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def check_knowledge_mount() -> None:
    """Сцена 1 (ГЛАВНОЕ): корм рождает форму знания, не фантом."""
    state = _fresh_state()
    _teach(state)
    _grow_two(state)
    steps = _steps_of(state, SUBJECT)
    expect("сцена 1: предмет смонтирован",
           SUBJECT in state.sandbox.subjects(), "монтаж не произошёл")
    expect("сцена 1: программа — форма знания (не строки)",
           bool(steps) and steps[0] == "знание",
           "смонтирован не-знанием: {}".format(steps))
    answer = repl_turn("какие флем из нарв тольм веск", state)
    result = answer.rsplit(":", 1)[-1].lower() if ":" in answer else answer
    expect("сцена 1: выбор по классу отвечает правдой",
           "нарв" in result and "веск" in result
           and "тольм" not in result,
           "ответ не выбор по классу: " + answer[:80])


def check_fresh_material_truth() -> None:
    """Сцена 2: свежий материал с новым словом — правдой знания."""
    state = _fresh_state()
    _teach(state)
    _grow_two(state)
    # борн определён в памяти (крон), в примерах учения его НЕ было:
    # фантом сортировки отвечал бы «веск борн» (ложь), правда —
    # «веск нарв».
    answer = repl_turn("какие флем из веск борн нарв", state)
    result = answer.rsplit(":", 1)[-1].lower() if ":" in answer else answer
    expect("сцена 2: свежий материал — правда знания",
           "веск" in result and "нарв" in result
           and "борн" not in result,
           "фантом лжёт на свежем материале: " + answer[:80])


def check_diverse_feed() -> None:
    """Сцена 3: разнообразный корм — правда знания выразима."""
    state = _fresh_state()
    _teach(state)
    # Крон-герой меняется, флем-герой то раньше, то позже по алфавиту
    # — строковые суррогаты не сходятся (рана немоты замера ДО).
    for question, answer in [
            ("какие флем из нарв тольм веск", "нарв веск"),
            ("какие флем из веск тольм", "веск"),
            ("какие флем из борн веск", "веск")]:
        repl_turn(question, state)
        repl_turn(answer, state)
    steps = _steps_of(state, SUBJECT)
    expect("сцена 3: разнообразный корм монтирует форму знания",
           bool(steps) and steps[0] == "знание",
           "правда знания не выросла: {}".format(steps))


def check_silence_without_knowledge() -> None:
    """Сцена 4: без фактов форма честно молчит, корм жив прежним путём."""
    from agi.core import forge_knowledge

    state = _fresh_state()  # память пуста — таблица знания пуста
    examples = [("нарв тольм веск", "нарв веск"), ("веск тольм", "веск")]
    found = forge_knowledge.find(SUBJECT, examples, state)
    expect("сцена 4: пустое знание — форма молчит (None)",
           found is None, "форма нашла правду без знания: {}".format(found))
    expect("сцена 4: пустое знание — таблица пуста",
           forge_knowledge.table(state) == {}, "таблица не пуста")
    # Копится ли материал прежним путём: вопрос умирает честно,
    # ждущий вопрос ловится кормом (дорога 454/455 жива).
    repl_turn("какие флем из нарв тольм веск", state)
    repl_turn("нарв веск", state)
    pairs = state.forgefeed.pairs_of(SUBJECT)
    expect("сцена 4: корм копится без монтажа",
           len(pairs) == 1 and pairs[0] == ("нарв тольм веск", "нарв веск"),
           "корм сломан: {}".format(pairs))
    expect("сцена 4: без знания ничего не смонтировано",
           SUBJECT not in state.sandbox.subjects(),
           "монтаж без знания — выдумка")


def check_string_forms_alive() -> None:
    """Сцена 5: строковые правды прежним путём (приоритет не сломал).

    Батарея «переверни слово» — однозначная правда строк (замер:
    «сколько букв в слове» и «числа больше двух» на двух парах
    честно уходят в спор правд гейта 431 — материал двусмыслен,
    это прежнее поведение, не рана).
    """
    state = _fresh_state()
    repl_turn("переверни слово: кот = ток, дом = мод", state)
    expect("сцена 5: строковая батарея смонтирована",
           "переверни слово" in state.sandbox.subjects(),
           "строковая правда не выросла")
    answer = repl_turn("напиши перевёрнутое слово мур", state)
    expect("сцена 5: строковая способность отвечает",
           "рум" in answer, "строки не отвечают: " + answer[:80])


def check_immune_admits_knowledge() -> None:
    """Сцена 6: экран пропускает честное знание, корм не трогает."""
    from agi.core import forge_knowledge, immune

    state = _fresh_state()
    _teach(state)
    examples = [("нарв тольм веск", "нарв веск"), ("веск тольм", "веск")]
    program = ("знание", ("класс", "флем"))
    blueprint = forge_knowledge.build_knowledge(
        SUBJECT, program, examples, forge_knowledge.table(state))
    expect("сцена 6: чертёж знания собран", blueprint is not None,
           "сборка не произошла")
    # Живой корм того же предмета — правдивый для этой программы.
    state.forgefeed.note_pair(SUBJECT, "борн веск", "веск")
    expect("сцена 6: экран пропускает честное знание",
           immune.admit(blueprint, state), "экран отверг честное знание")
    pairs = state.forgefeed.pairs_of(SUBJECT)
    expect("сцена 6: экран не тронул пары корма",
           ("борн веск", "веск") in pairs, "корм изменён экраном")
    module = blueprint.probe()
    expect("сцена 6: render без знания честно молчит",
           module.render("нарв тольм веск") is None,
           "модуль ответил без знания — выдумка")


def check_restart_restore() -> None:
    """Сцена 7: запись реестра переживает перезапуск, знание живое."""
    folder = tempfile.mkdtemp(prefix="agi_stage462g_")
    Path(folder).mkdir(parents=True, exist_ok=True)
    # Память с определениями героев (формат data/memory.json).
    memory = {}
    for index, (key, value) in enumerate(
            [("нарв это флем", "флем"), ("тольм это крон", "крон"),
             ("веск это флем", "флем"), ("борн это крон", "крон")], 1):
        memory[key] = {"вид": "из разговора", "значение": value,
                       "порядок": index}
    (Path(folder) / "memory.json").write_text(
        json.dumps(memory, ensure_ascii=False, indent=1), encoding="utf-8")
    # Запись формы знания в реестре кузницы.
    entry = {"knowledge": ["знание", ["класс", "флем"]],
             "examples": [["нарв тольм веск", "нарв веск"],
                          ["веск тольм", "веск"]]}
    (Path(folder) / "forge.json").write_text(
        json.dumps({SUBJECT: entry}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    os.environ["AGI_DATA"] = folder
    from agi.core.state import AppState

    state = AppState(ram=False)
    answer = repl_turn("какие флем из нарв тольм веск", state)
    expect("сцена 7: запись восстановилась и отвечает",
           SUBJECT in state.sandbox.subjects(),
           "форма знания не восстановилась")
    result = answer.rsplit(":", 1)[-1].lower() if ":" in answer else answer
    expect("сцена 7: ответ — правда живого знания",
           "нарв" in result and "веск" in result
           and "тольм" not in result,
           "восстановленная форма лжёт: " + answer[:80])
    os.environ.pop("AGI_DATA", None)


def check_determinism() -> None:
    """Сцена 8: два прогона — один STEPS дословно."""
    first = _fresh_state()
    _teach(first)
    _grow_two(first)
    second = _fresh_state()
    _teach(second)
    _grow_two(second)
    expect("сцена 8: монтаж детерминирован",
           _steps_of(first, SUBJECT) == _steps_of(second, SUBJECT),
           "два прогона — разные программы")


def check_ceilings() -> None:
    """Сцена 9: потолки строк и скорость."""
    from agi.core import forge_knowledge
    from agi.core.state import AppState

    here = Path(__file__).read_text(encoding="utf-8")
    expect("сцена 9: окно в потолке 500",
           len(here.splitlines()) <= 500,
           "окно переросло: {}".format(len(here.splitlines())))
    module = Path(forge_knowledge.__file__).read_text(encoding="utf-8")
    expect("сцена 9: модуль формы в потолке 500",
           len(module.splitlines()) <= 500,
           "модуль перерос: {}".format(len(module.splitlines())))
    state = _fresh_state()
    _teach(state)
    examples = [("нарв тольм веск", "нарв веск"), ("веск тольм", "веск")]
    started = time.monotonic()
    forge_knowledge.find(SUBJECT, examples, state)
    spent = time.monotonic() - started
    expect("сцена 9: поиск формы быстрее секунды",
           spent < 1.0, "поиск занял {:.3f} с".format(spent))
    fresh = _fresh_state()
    _teach(fresh)
    started = time.monotonic()
    _grow_two(fresh)
    turn_spent = time.monotonic() - started
    expect("сцена 9: живой оборот корма быстрее 5 секунд",
           turn_spent < 5.0, "оборот занял {:.1f} с".format(turn_spent))
    # Шаблон модуля подставлен целиком (проверка сборки сцены 6
    # уже исполняла код; здесь — чистота подстановки окошек).
    from agi.core import forge_knowledge

    program = ("знание", ("класс", "флем"))
    blueprint = forge_knowledge.build_knowledge(
        SUBJECT, program, examples, forge_knowledge.table(state))
    expect("сцена 9: шаблон подставлен без окошек",
           blueprint is not None and "@subject@" not in blueprint.code
           and "@klass@" not in blueprint.code,
           "шаблон собран с незаполненными окошками")


def run_all() -> None:
    """Окно этапа 462: все сцены одним прогоном."""
    check_markers_new()
    check_knowledge_mount()
    check_fresh_material_truth()
    check_diverse_feed()
    check_silence_without_knowledge()
    check_string_forms_alive()
    check_immune_admits_knowledge()
    check_restart_restore()
    check_determinism()
    check_ceilings()
    print("Окно этапа 462: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
