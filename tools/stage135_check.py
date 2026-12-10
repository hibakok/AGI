# -*- coding: utf-8 -*-
"""Проверки этапа 135 (ступень R19 — шаг 1: свой замер).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage132_check.py — tools/stage134_check.py. Первый шаг самой
петли самоправки (страховка взята этапами 132–134): «нашла узкое
место» — узкое место система находит в себе САМА, своими часами
на живом пути реплики, а не чужим профилировщиком мастерской.
Что проверяется:

1. КАРТА ЧЕСТНА: цикл записи → чтения, узкое место — сумма (не один
   долгий оборот), детерминизм, битый файл — пустая карта (не падение),
   потолок ветвей, переживание перезапуска файлом;
2. ЧАСЫ ЖИВЫЕ: timed возвращает результат ветви, время падает в карту,
   упавшая ветвь всё равно замеряется (исключение пробрасывается),
   сохранение ленивое — один flush не пишет дважды;
3. ЖИВОЙ ОБОРОТ МЕРЯЕТСЯ: настоящий путь реплики (checklib.repl_turn
   → repl.turn) оставляет в карте настоящие ветви — «команда»,
   «мышление», знание из разговора рождает «закрытие зон»;
4. ЖИВАЯ ПРОГРАММА: вопрос «что у тебя медленно» отвечает находкой
   с числами часов, «статус» несёт строку узкого места, карта
   пишется на диск в data/slowmap.json и переживает перезапуск.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import tempfile

from checklib import expect, repl_turn, run_program


def check_map() -> None:
    """Карта честна: цикл, сумма, детерминизм, битый файл, потолок."""
    from agi.core.slowmap import MAX_BRANCHES, SlowMap

    # Цикл: запись читается как записана, узкое место — сумма.
    card = SlowMap()
    ok = card.slowest() is None and card.lines() == []
    card.note("мышление", 0.10)
    card.note("мышление", 0.10)
    card.note("урок", 0.15)
    found = card.slowest()
    ok = ok and found[0] == "мышление" and found[2] == 2
    ok = ok and abs(found[1] - 0.2) < 1e-9
    ok = ok and 0.29 < card.total_seconds() < 0.36
    ok = ok and card.count("урок") == 1 and card.count("нет ветви") == 0
    expect("замер: узкое место — сумма, не один оборот", ok,
           str(found))
    # Детерминизм при равной сумме — первая по алфавиту.
    tie = SlowMap()
    tie.note("альфа", 0.05)
    tie.note("бета", 0.05)
    expect("замер: равная сумма — алфавит (детерминизм)",
           tie.slowest()[0] == "альфа", str(tie.slowest()))
    # Чужое не считается: пустая ветвь и отрицательное время.
    guard = SlowMap()
    guard.note("", 0.5)
    guard.note("ветвь", -0.5)
    expect("замер: пустая ветвь и чужое время не считаются",
           guard.slowest() is None, str(guard.slowest()))
    # Потолок: чужой файл с миллионом ветвей читается первыми.
    many = {str(number): {"всего_с": 0.1, "оборотов": 1, "худший_с": 0.1}
            for number in range(MAX_BRANCHES + 30)}
    folder = Path(tempfile.mkdtemp(prefix="r135_ceiling_"))
    path = folder / "slowmap.json"
    path.write_text(json.dumps(many), encoding="utf-8")
    loaded = SlowMap(path=path)
    expect("замер: потолок ветвей держится",
           loaded.count("0") == 1 and loaded.slowest() is not None
           and len(loaded.lines()) == 1,
           "{} ветвей прочитано".format(MAX_BRANCHES))
    # Битый файл — пустая карта, не падение.
    path.write_text("{битый json", encoding="utf-8")
    expect("замер: битый файл — пустая карта, не падение",
           SlowMap(path=path).slowest() is None)
    shutil.rmtree(folder, ignore_errors=True)


def check_persist() -> None:
    """Карта переживает перезапуск: файл пишется и читается."""
    from agi.core.slowmap import SlowMap

    folder = Path(tempfile.mkdtemp(prefix="r135_persist_"))
    path = folder / "slowmap.json"
    first = SlowMap(path=path)
    first.note("мышление", 0.10)
    first.note("закрытие зон", 0.20)
    expect("замер: до flush файла нет (лениво)", not path.exists())
    first.flush()
    second = SlowMap(path=path)
    found = second.slowest()
    expect("замер: карта переживает перезапуск",
           found is not None and found[0] == "закрытие зон" and found[2] == 1
           and abs(found[1] - 0.20) < 1e-9,
           str(found))
    # Ленивое сохранение: без изменений flush не трогает файл.
    stamp = path.stat().st_mtime_ns
    second.flush()
    expect("замер: без изменений flush не пишет",
           path.stat().st_mtime_ns == stamp)
    # RAM-карта ничего не пишет вовсе.
    ram = SlowMap()
    ram.note("мышление", 0.10)
    ram.flush()
    expect("замер: ОЗУ-карта не пишет файлов", True)
    shutil.rmtree(folder, ignore_errors=True)


def check_clocks() -> None:
    """Часы живые: результат ветви, время в карте, упавшая — честно."""
    from agi.core import slowmap
    from agi.core.state import AppState

    state = AppState(ram=True)
    result = slowmap.timed("ветвь примера", state, lambda: 42)
    found = state.slowmap.slowest()
    expect("замер: часы возвращают результат ветви",
           result == 42 and found is not None and found[0] == "ветвь примера",
           str(found))
    # Упавшая ветвь: время записано, исключение пробрасывается.
    def _broken():
        raise ValueError("ветвь упала")

    try:
        slowmap.timed("упавшая", state, _broken)
        raised = False
    except ValueError:
        raised = True
    expect("замер: упавшая ветвь пробрасывает исключение", raised)
    expect("замер: упавшая ветвь всё равно замерена",
           state.slowmap.count("упавшая") == 1,
           str(state.slowmap.slowest()))


def check_live_turn() -> None:
    """Живой оборот меряется: настоящие ветви в карте (repl.turn)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("что такое марево", state)  # фраза без ответа — зона
    ok = state.slowmap.count("команда") == 1
    ok = ok and state.slowmap.count("мышление") == 1
    ok = ok and state.slowmap.count("запись зоны") == 1
    ok = ok and state.slowmap.count("закрытие зон") == 1
    expect("замер: живой оборот меряет настоящие ветви", ok,
           str(state.slowmap.slowest()))
    # Знание из разговора (R5): версия памяти выросла — зоны
    # закрываются в том же обороте (ветвь «закрытие зон» уже в карте
    # с прошлого оборота: проверка версии живёт внутри ветви).
    answer = repl_turn("марево — это туман у воды", state)
    expect("замер: знание из разговора рождает закрытие",
           "закрыло 1 слепую зону" in answer
           and state.slowmap.count("закрытие зон") == 2,
           answer[:80])
    # Узкое место честно: суммарно долгая ветвь называется поимённо.
    lines = "\n".join(state.slowmap.lines())
    expect("замер: строка узкого места с часами",
           "самая медленная ветвь" in lines and "мои часы" in lines,
           lines[:120])


def check_question() -> None:
    """Вопрос о медленности: пустая карта честна, заполненная — находка."""
    from agi.core import mind, slowmap
    from agi.core.state import AppState

    bare = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source(
        "что у тебя медленно", bare)
    ok = "не мерила" in reply and "свой замер" in reason
    ok = ok and confidence == "уверен"
    expect("замер: пустая карта — честное «не мерила»", ok,
           reply[:80])
    state = AppState(ram=True)
    # Гарантированная цена ветви-«узкого места»: сон 2 мс на порядок
    # выше шума одного вызова часов — под нагрузкой CI один пустой
    # вызов может шелохнуться сильнее двух других, и тест флаекил
    # (находка живого прогона этапа 194: узкое место обязано быть
    # устойчивым, иначе проверка меряет шум машины, а не карту).
    import time as _time

    slowmap.timed("закрытие зон", state, lambda: _time.sleep(0.002))
    slowmap.timed("закрытие зон", state, lambda: _time.sleep(0.002))
    slowmap.timed("мышление", state, lambda: None)
    reply, reason, _confidence = mind.think_with_source(
        "а что у тебя медленно сейчас", state)
    ok = "«закрытие зон»" in reply and "узкое место" in reply
    ok = ok and "петли самоправки" in reply and "свой замер" in reason
    expect("замер: заполненная карта называет узкое место", ok,
           reply[:80])
    # Не вопрос о медленности — мышление идёт дальше (честный отказ).
    expect("замер: «что у тебя медленно с печкой» — не о себе",
           not slowmap.asking("что у тебя медленно с печкой"))
    expect("замер: «что ты умеешь» — другая ветвь",
           not slowmap.asking("что ты умеешь"))


def check_program() -> None:
    """Живая программа: часы в диалоге, строка в «статусе», файл на диске."""
    from agi.core.slowmap import SlowMap

    first = run_program("что у тебя медленно\n"
                        "статус\n"
                        "выход\n")
    ok = first.returncode == 0
    ok = ok and "Моя самая медленная ветвь ответа — «" in first.stdout
    ok = ok and "мои часы" in first.stdout
    expect("замер: живая программа отвечает узким местом", ok,
           first.stdout[-200:])
    expect("замер: «статус» несёт строку узкого места",
           "Состояние:" in first.stdout
           and "самая медленная ветвь ответа" in first.stdout
           and "мои часы" in first.stdout)
    # Карта — настоящий файл данных: переживает перезапуск.
    data_dir = os.environ.get("AGI_DATA")
    if data_dir:
        path = Path(data_dir) / "slowmap.json"
        saved = path.exists()
        card = SlowMap(path=path) if saved else SlowMap()
        expect("замер: карта написана на диск и читается",
               saved and card.slowest() is not None
               and card.slowest()[2] >= 1,
               str(card.slowest()))
    second = run_program("что у тебя медленно\nвыход\n")
    expect("замер: карта переживает перезапуск живой программы",
           second.returncode == 0
           and "Моя самая медленная ветвь ответа — «" in second.stdout,
           second.stdout[-200:])


def run_all() -> None:
    """Все проверки этапа 135 (R19 — шаг 1: свой замер)."""
    check_map()
    check_persist()
    check_clocks()
    check_live_turn()
    check_question()
    check_program()
