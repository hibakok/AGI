# -*- coding: utf-8 -*-
"""Проверки этапа 414 (точка смены: снятие — только найденным).

Задача «программа пишет программы» (Наработки/ЗАДАЧА_программы_
из_программ.md), уровень 10 — фронт столпа «Самоулучшение
структуры». Рана сессии 209, найдена живым оборотом при разборе
остатка молчаний разведки 403 («средняя длина слов» — дроби):
замер — tools/probe414_before.py.

РАНА: synthesis.reply снимал опровергнутую программу ДО нового
поиска (unmake + forget, путь переучивания этапа 160), а когда
новая батарея не ищется вовсе (дроби «3.0»/«1.5» — валюта вне
словаря), снятие не откатывалось: принятое умение умирало
МОЛЧА, ответ звучал как обычное «не нашлось», слово о смерти
не говорилось. Человек, попробовав новую валюту, терял
принятое целиком.

ЛЕЧЕНИЕ (порядок перевёрнут по прецеденту отката факта этапа
50): снятие — ТОЛЬКО в точке смены, когда новая программа
прошла все гейты (399/402/409/413), сверки (знак/буква/
единица) и проверки песочницы: synthesis.reply делает unmake
+ forget непосредственно перед make найденной. Протокол
сверки — synreply.relearn (флаг + «уже есть»), отказ с живым
прежним — synreply.keep_old («прежнюю способность НЕ тронула —
она жива»).

Генерационная честность: ДО этапа повторная учёба с неискомой
батареей убивала умение (доказано пробой, сцена А). Текущая
хранит принятое и честно зовёт переучиться связной батареей.

Что проверяется:

1. СНЯТИЕ ТОЛЬКО НАЙДЕННЫМ: отказ новой батарее НЕ снимает
   принятое умение (subjects жива, применение работает);
2. ОТКАЗ ЧЕСТЕН: слово «НЕ тронула — она жива» в отказе;
3. ПЕРЕУЧИВАНИЕ ЖИВО: правдивая поправка сменяет программу
   (путь этапа 160 не сломан): обе программы названы, снимание
   честно, применение по-новому;
4. «УЖЕ ЕСТЬ» ЖИВО: воспроизводимые примеры — прежний ответ,
   способность не тронута;
5. ПРАВДИВАЯ СМЕНА ПЕРЕЖИВАЕТ ПЕРЕЗАПУСК: переученная
   программа в реестре одна (старой записи нет), применение
   живо после рестарта;
6. ГЕЙТЫ НЕ СЛЕПЫ К ПЕРЕУЧЕНИЮ: повторная учёба вырожденной
   батареей на принятую способность — гейт 399/409 прежний
   (спрос пары), принятое живо;
7. ЖИВАЯ ПРОГРАММА: двойной клик — отказ хранит умение
   в живом диалоге.

Запускается всё вместе:  python tools/selfcheck.py --stages 414
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, repl_turn


def check_removal_only_by_found() -> None:
    """1: отказ новой батарее НЕ снимает принятое умение."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("посчитай среднюю длину слов: дом кот = 3, "
              "а бб = 2, море осётр = 4", state)
    refused = repl_turn("посчитай среднюю длину слов: "
                        "дом кот = 3.0, а бб = 1.5", state)
    expect("смена 414: отказ новой батарее прозвучал",
           "не нашла" in refused, refused.splitlines()[0][:100])
    kept = "посчитай среднюю длину слов" in state.sandbox.subjects()
    expect("смена 414: принятое умение живо после отказа",
           kept, str(list(state.sandbox.subjects())))
    used = repl_turn("посчитай среднюю длиню слов: дом кот", state) \
        if False else repl_turn(
            "посчитай среднюю длину слов: дом кот", state)
    expect("смена 414: применение принятое живо",
           used.strip() == "3", used)


def check_refusal_is_honest() -> None:
    """2: отказ честно называет живое прежнее умение."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("посчитай слова: мама мыла раму = 3, кот = 1", state)
    refused = repl_turn("посчитай слова: мама мыла раму = 3.0, "
                        "кот = 1.5", state)
    expect("смена 414: отказ называет живое умение",
           "НЕ тронула" in refused and "жива" in refused,
           refused.splitlines()[0][:140])


def check_honest_relearn() -> None:
    """3: правдивая поправка сменяет программу (этап 160 жив).

    ЭТАП 418 (гигиена данных по прецеденту 206/210: батареи эпохи
    до-399 правятся различителями): старая батарея
    «дом кот = 3, а бб = 2» была НЕПРАВДОЙ для атома («а бб» —
    средняя (1+2)//2 = 1, не 2) — гейт честно видел двух ложных
    («длины слов → большее», «последнее слово → длина»), монтаж
    не случался; вторая батарея («дом кот = 3, а ббб = 2,
    оси оса = 3») атом НЕ опровергает (обе согласны) — сцена
    проверяла «сняла и НАШЛА», получая «уже есть». Канон 160:
    опровергающая батарея обязана находить ДРУГУЮ правду
    («прочитай номер: а = 1, б = 2» → «ав = 2, бав = 3,
    мама мыла = 9»: номер буквы → длина) — смена программ живым
    оборотом, «сняла», одна запись, применение по-новому.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = repl_turn("прочитай номер: а = 1, б = 2", state)
    expect("смена 414: первая способность принята",
           "НАШЛА" in first, first.splitlines()[0][:100])
    fixed = repl_turn("прочитай номер: ав = 2, бав = 3, "
                      "мама мыла = 9", state)
    expect("смена 414: переучивание сменяет программу",
           "сняла" in fixed and "НАШЛА" in fixed,
           fixed.splitlines()[0][:150])
    expect("смена 414: запись реестра одна (прежней нет)",
           len([one for one in state.sandbox.subjects()
                if one == "прочитай номер"]) == 1,
           str(list(state.sandbox.subjects())))
    used = repl_turn("прочитай номер: ба", state)
    expect("смена 414: применение по-новому",
           used.strip() == "2", used)


def check_already_have() -> None:
    """4: воспроизводимые примеры — честное «уже есть»."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("посчитай слова: мама мыла раму = 3, кот = 1", state)
    again = repl_turn("посчитай слова: мама мыла = 2, дом кот = 2",
                      state)
    expect("смена 414: «уже есть» прежний",
           "уже есть" in again, again.splitlines()[0][:110])
    used = repl_turn("посчитай слова: море", state)
    expect("смена 414: способность жива после «уже есть»",
           used.strip() == "1", used)


def check_restart() -> None:
    """5: правдивая смена переживает перезапуск (запись одна)."""
    from agi.core.state import AppState

    root = Path(tempfile.mkdtemp(prefix="agi_stage414_"))
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = str(root)
        first = AppState(ram=False)
        repl_turn("посчитай среднюю длину слов: дом кот = 3, "
                  "а бб = 2", first)
        repl_turn("посчитай среднюю длину слов: дом кот = 3, "
                  "а ббб = 2, оси оса = 3", first)
        data = json.loads((root / "synthesis.json").read_text(
            encoding="utf-8"))
        expect("смена 414: реестр хранит ОДНУ запись способности",
               "посчитай среднюю длину слов" in data
               and len(data["посчитай среднюю длину слов"]) > 0
               and len([one for one in data
                        if "среднюю длину" in one]) == 1,
               str(list(data)))
        second = AppState(ram=False)
        used = repl_turn("посчитай среднюю длину слов: а ббб", second)
        expect("смена 414: переученная жива после перезапуска",
               used.strip() == "2", used)
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def check_gates_see_relearn() -> None:
    """6: вырожденная батарея на принятую — гейт прежний, живо."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("посчитай заглавные: Мама = 1, дом кот = 2", state)
    again = repl_turn("посчитай заглавные: Мама = 1, Мам = 1", state)
    gate_said = ("догадк" in again or "правд" in again
                 or "уже есть" in again)
    expect("смена 414: гейт/«уже есть» на повторную учёбу прежний",
           gate_said, again.splitlines()[0][:140])
    kept = "посчитай заглавные" in state.sandbox.subjects()
    expect("смена 414: принятое живо после гейта", kept,
           str([one for one in state.sandbox.subjects()
                if "заглав" in one]))


def check_e2e() -> None:
    """7: живая программа — отказ хранит умение в диалоге."""
    from checklib import run_program

    folder = tempfile.mkdtemp(prefix="agi_stage414_e2e_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "посчитай слова: мама мыла раму = 3, кот = 1\n"
            "посчитай слова: мама мыла раму = 3.0, кот = 1.5\n"
            "посчитай слова: море\n"
            "выход\n")
        expect("сквозная 414: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная 414: отказ назвал живое умение",
               "НЕ тронула" in live.stdout, live.stdout[-500:])
        expect("сквозная 414: применение живо после отказа",
               "1" in live.stdout.split("НЕ тронула")[-1][:300],
               live.stdout[-300:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 414 — одной строкой для tools/selfcheck.py."""
    check_removal_only_by_found()
    check_refusal_is_honest()
    check_honest_relearn()
    check_already_have()
    check_restart()
    check_gates_see_relearn()
    check_e2e()
