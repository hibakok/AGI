# -*- coding: utf-8 -*-
"""Проверки этапа 243: комбинации знаний в репетиции (шаг 2 столпа).

ЭТАП 243 — РЕПЕТИЦИЯ КОМБИНАЦИЙ (столп «Открытый автономный опыт»,
docs/части/Глобальные_планы_8.md, шаг 2; живая проба ДО кода —
tools/probe243_combinations.py): между знаниями нет НИ ОДНОЙ пары —
«париж находится в франции» и «франция это страна» два острова,
фраза-мост им недостижима. Теперь цепные комбинации X -> M -> Y
(агi/core/comboprep.py — зрячий граф graphedges, братские швы —
фикция — не строятся) кормят субстрат новыми парами при старте:
рост прогноза без человека, без записи в память.

Что проверяем (все сценарии — живые:AppState, настоящие обороты
repl.turn, никакой правки рук):

1. тишина без материала: свежая память — комбинаций нет, баннер
   молчит; знания без сшивок (нет пар рёбер) — тоже молчит;
2. рост: живой диалог (два урока связей + тройка) — комбинация
   построена и накормлена, баннер называет её, новые пары
   слышимы прямым индексом продолжений;
3. новизна: комбинация из сплошь известных пар не репетируется
   (тишина, не шум) — вторая репетиция без новых комбинаций
   молчит про комбинации;
4. границы честности: братский шов (общий родитель) НЕ строится
   («кот»/«пёс» из «зверь» — фикция); файловое знание в комбинации
   не участвует (своя дорога корма, урок этапа 199);
5. тихая учёба: счётчики живой меры и версия памяти не тронуты
   (комбинация — вывод, в память НЕ пишется);
6. потолок COMBO_CAP честен числом;
7. детерминизм: одинаковая память — одинаковые комбинации;
8. порции со своим пустым хвостом: чужих швов между комбинациями
   нет (последнее слово порции без продолжений от чужой порции);
9. живой запуск: перезапуск с сшиваемыми знаниями называет
   комбинации в баннере, вторая встреча молчит.

Запуск: python tools/stage243_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, run_program  # noqa: E402


def _islands():
    """Состояние живого диалога со сшиваемыми знаниями (с нуля).

    Два урока одной связи (повтор структуры выучивает её живой
    речью, без команд) + тройка о посреднике: граф получает
    цепные рёбра париж -> франции -> страна.
    """
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl.turn("париж находится в франции", state)
    repl.turn("москва находится в россии", state)
    repl.turn("франция это страна", state)
    return state


def check_silence() -> None:
    """Свежая память и знания без сшивок — честная тишина."""
    from agi.core import comboprep, rehearse
    from agi.core.state import AppState

    state = AppState(ram=True)
    line = rehearse.rehearse(state)
    expect("243: свежая память — комбинаций нет, баннер молчит",
           line is None, str(line))
    # Знания есть, но рёбра не сшиваются (нет пары X -> M -> Y):
    # два острова без посредника — комбинаций не построить.
    state2 = AppState(ram=True)
    from agi.core import factkind
    state2.memory.set_fact("кит это млекопитающее", "млекопитающее",
                           factkind.TALK)
    state2.memory.set_fact("москва это столица", "столица",
                           factkind.TALK)
    pairs = comboprep.chain_pairs(state2.memory, state2.relations)
    expect("243: острова без посредника — комбинаций нет",
           not pairs, str(pairs))


def check_growth() -> None:
    """Живой диалог: комбинация построена, накормлена, названа."""
    from agi.core import comboprep, rehearse

    state = _islands()
    pairs = comboprep.chain_pairs(state.memory, state.relations)
    expect("243: цепная комбинация построена",
           len(pairs) == 1
           and "париж" in pairs[0][0] and "страна" in pairs[0][0],
           str(pairs))
    expect("243: комбинация нова субстрату",
           comboprep.is_new(state.embed, pairs[0][0]),
           str(pairs))
    line = rehearse.rehearse(state)
    expect("243: баннер называет комбинации",
           line is not None and "новыми парами" in line
           and "1 комбинация" in line, str(line))
    # Пары-мостики слышимы прямым индексом: франции -> франция
    # (форма слова стала парой) и франция -> страна (новая цепь).
    follows = state.embed._follows
    expect("243: пара-мостик «франции»->«франция» накормлена",
           "франция" in follows.get("франции", {}),
           str(sorted(follows.get("франции", {}))))


def check_news_only() -> None:
    """Комбинации из сплошь известных пар — не новость (тишина)."""
    from agi.core import rehearse

    state = _islands()
    first = rehearse.rehearse(state)
    second = rehearse.rehearse(state)
    # Первая репетиция несла комбинации; вторая — та же память,
    # все пары уже слышаны: строка комбинаций обязана молчать
    # (порядки могут честно дотягивать векторы — их строка не шум).
    expect("243: первая репетиция назвала комбинации",
           first is not None and "новыми парами" in first, str(first))
    expect("243: вторая репетиция — комбинации молчат",
           second is None or "новыми парами" not in second,
           str(second))


def check_siblings() -> None:
    """Братский шов (общий родитель) — фикция, не строится вовсе."""
    from agi.core import comboprep, factkind
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("кот это зверь", "зверь", factkind.TALK)
    state.memory.set_fact("пёс это зверь", "зверь", factkind.TALK)
    pairs = comboprep.chain_pairs(state.memory, state.relations)
    expect("243: братский шов не строится",
           not pairs, str(pairs))


def check_file_knowledge() -> None:
    """Файловое знание в комбинации не участвует (дорога 195–206)."""
    from agi.core import comboprep, factkind
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("кит это млекопитающее", "млекопитающее",
                           factkind.TALK)
    state.memory.set_fact("млекопитающее дышит лёгкими", "лёгкими",
                           factkind.file_kind("книга.txt"))
    pairs = comboprep.chain_pairs(state.memory, state.relations)
    expect("243: файловый посредник не сшивает",
           not pairs, str(pairs))
    # и текстовый тоже (is_text — те же ворота, что у порядков 242)
    state.memory.set_fact("млекопитающее дышит лёгкими", "лёгкими",
                          factkind.TEXT)
    pairs = comboprep.chain_pairs(state.memory, state.relations)
    expect("243: текстовый посредник не сшивает",
           not pairs, str(pairs))


def check_quiet() -> None:
    """Тихая учёба: живая мера и память комбинациями не тронуты."""
    from agi.core import rehearse

    state = _islands()
    total = state.embed.total()
    tried = state.embed.tried()
    hits = state.embed.hits()
    version = state.memory.version
    rehearse.rehearse(state)
    expect("243: счётчики живой меры не тронуты",
           state.embed.total() == total
           and state.embed.tried() == tried
           and state.embed.hits() == hits,
           "реплик {}/{} прогнозов {}/{} попаданий {}/{}".format(
               state.embed.total(), total, state.embed.tried(), tried,
               state.embed.hits(), hits))
    expect("243: память комбинациями не пишется (вывод ждёт человека)",
           state.memory.version == version,
           "версия {} -> {}".format(version, state.memory.version))


def check_cap() -> None:
    """Потолок комбинаций одной репетиции честен числом (32).

    40 сшиваемых троек «X_i это часть» + «часть это целое» — граф
    даёт 40 цепных комбинаций, потолок держит 32 (в живом диалоге
    связи-глаголы выучиваются повтором структуры сами — но потолок
    честно проверять на тройках «это», которые граф видит всегда).
    """
    from agi.core import comboprep, factkind
    from agi.core.state import AppState

    state = AppState(ram=True)
    for index in range(40):
        state.memory.set_fact("край{} это часть".format(index),
                              "часть", factkind.TALK)
    state.memory.set_fact("часть это целое", "целое", factkind.TALK)
    pairs = comboprep.chain_pairs(state.memory, state.relations)
    expect("243: потолок комбинаций — 32 из 40",
           len(pairs) == 32, str(len(pairs)))


def check_determinism() -> None:
    """Одинаковая память — одинаковые комбинации."""
    from agi.core import comboprep, factkind
    from agi.core.state import AppState

    def _built():
        state = AppState(ram=True)
        state.memory.set_fact("кит это млекопитающее", "млекопитающее",
                              factkind.TALK)
        state.memory.set_fact("млекопитающее это животное",
                              "животное", factkind.TALK)
        state.memory.set_fact("москва это столица", "столица",
                              factkind.TALK)
        return state

    first = comboprep.chain_pairs(_built().memory, None)
    second = comboprep.chain_pairs(_built().memory, None)
    expect("243: одинаковая память — одинаковые комбинации",
           first == second and first, "{} / {}".format(first, second))


def check_no_seam() -> None:
    """Порции своим пустым хвостом: чужих швов между комбинациями нет."""
    from agi.core import factkind, rehearse
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Две комбинации с разными словами: шов между порциями — выдумка.
    state.memory.set_fact("кит это млекопитающее", "млекопитающее",
                          factkind.TALK)
    state.memory.set_fact("млекопитающее это животное", "животное",
                          factkind.TALK)
    state.memory.set_fact("москва это столица", "столица",
                          factkind.TALK)
    state.memory.set_fact("столица это город", "город",
                          factkind.TALK)
    rehearse.rehearse(state)
    follows = state.embed._follows
    # Последние слова порций ([...животное] и [...город]) не продолжаются
    # словами ЧУЖОЙ порции: шов алфавитного порядка — выдумка.
    expect("243: чужих швов между комбинациями нет",
           "москва" not in follows.get("животное", {})
           and "кит" not in follows.get("город", {})
           and "животное" not in follows.get("москва", {}),
           str(sorted(
               (word, sorted(row)) for word, row in follows.items()
               if word in ("животное", "город", "москва"))))


def check_live() -> None:
    """Живая программа: перезапуск называет комбинации в баннере.

    Три настоящих запуска в одной папке данных (AGI_DATA): встреча
    с уроками-островами → перезапуск — баннер называет комбинации
    → третья встреча — комбинации молчат (новостей нет).
    """
    import os
    import shutil

    from checklib import isolated_data_dir

    saved = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        teach = "\n".join(["париж находится в франции",
                           "москва находится в россии",
                           "франция это страна", "выход"]) + "\n"
        first = run_program(teach)
        second = run_program("выход\n")
        third = run_program("выход\n")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
    text_first = flat(first.stdout or "")
    text_second = flat(second.stdout or "")
    text_third = flat(third.stdout or "")
    expect("243: живой запуск — первая встреча без комбинаций",
           "новыми парами" not in text_first, text_first[:200])
    expect("243: живой запуск — перезапуск назвал комбинации",
           "новыми парами" in text_second
           and "силлогизмом" in text_second, text_second[:300])
    expect("243: живой запуск — третья встреча молчит (комбинации)",
           "новыми парами" not in text_third, text_third[:200])


def run_all() -> None:
    """Все проверки этапа 243 (запускается из selfcheck)."""
    check_silence()
    check_growth()
    check_news_only()
    check_siblings()
    check_file_knowledge()
    check_quiet()
    check_cap()
    check_determinism()
    check_no_seam()
    check_live()


if __name__ == "__main__":
    run_all()
    print("Этап 243: все проверки пройдены.")
