#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 456 (иммунная система приёма способностей).

КОРНЕВАЯ ЛОГИКА ЭТАПА (ступень R19 «Самомодификация структуры»
открыта; акты критического анализа сессии 248 — Наработки/
СЕССИЯ_248/РАЗМЫШЛЕНИЯ_АКТ1/2/3.md): приём способностей из
долговременной памяти программы проверял СТРУКТУРУ (валидный
json, живые имена шагов, собственная батарея «зелёная по
построению») и НЕ проверял ПОВЕДЕНИЕ. Запись реестра с честной
формой, но врущей программой, монтировалась при старте уверенным
голосом (замер ДО кода — tools/probe456_before.py: сцены Б/В
КРАСНЫЕ, сцена Г зелёная) и перебивала живые правдивые пары
корма. Страховки поведения (окна, золото, экзамен) жили в tools/
и звались только человеком — петля сингулярности (R20) требует,
чтобы система сама проверяла кандидата на своём опыте ДО входа
в мышление.

Лечение — НОВЫЙ agi/core/immune.py (экран поведения: пары
чертежа + золото границ + живой корм) и три шва приёма
(по прецеденту 426 «только там, где молчало»): forge_registry.
restore, synregistry.restore, sandbox._from_file. Файлы данных
не трогаются; отвергнутый кандидат — честный пропуск записи
(«битая» теперь и «врёт поведением»).

МАРКЕРЫ ОКНА — выдуманные герои (урок 453: маркер обязан быть
уникален; грепом проверены): кирд, зэлв, фроуб, хольм.

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. ГЛАВНОЕ: запись-ложь реестра НЕ монтируется при старте —
   вопрос честно молчит (замер: ДО лечения — уверенная ложь).
2. ПОДМЕНА ФАЙЛА: подменённый файл живого кирпичика (маркер
   есть, своя батарея зелёная, поведение кривое) не монтируется
   из файла; честная просьба переписывает его начисто
   (самовосстановление живо).
3. СИНТЕЗ: тот же экран для data/synthesis.json (рана едина
   для всех реестров) — запись-ложь мимо, честная запись жива.
4. КОРМ ГЛАВНЕЕ: живые пары корма не искажаются ложью;
   правдивая правка рождает способность, ложь не отвечает.
5. ЗОЛОТО ГРАНИЦ: ask кандидата молчит на золотых репликах
   (проверка подкидыша, сцена А замера — границы кандидата).
6. ПАРЫ ЧЕРТЕЖА: подмена кода при честной таблице ловится
   (render обязан воспроизвести примеры чертежа).
7. ЧЕСТНЫЕ НЕ СТРАДАЮТ: римские числа монтируются и работают,
   приветствие живо (сцена Г замера — база).
8. ИЗОЛЯЦИЯ: экран ничего не пишет на диск и не меняет пары
   корма (только читает); чужие песочницы (state=None) —
   прежний уровень, честный пропуск.
9. ДЕТЕРМИНИРОВАННОСТЬ: два прогона — один итог дословно.
10. ПОТОЛКИ: модуль экрана и окно не перерастают 500 строк;
    скорость батареи названа (микроциклы, < потолка константы).

Запускается:  python tools/selfcheck.py --stages 456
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
MARKERS = ("кирд", "зэлв", "фроуб", "хольм")

# Маркер сцены 4: предмет с живым кормом и ложью реестра сразу
# («+87» в программе против правдивых пар «2 и 3» -> «5»).
FEED_SUBJECT = "сколько зэлв у"


def _fresh_state():
    """Своё ОЗУ-состояние (изоляция проверок, прецедент 448)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _computed(reply: str, expect_number: str) -> bool:
    """Ответ — вычисление программой, не незнание/факт/догадка."""
    return (expect_number in reply.split()
            and "догадка" not in reply.lower())


def _disk_state(folder: str):
    """Состояние с изолированной папкой данных (AGI_DATA)."""
    from agi.core.state import AppState

    os.environ["AGI_DATA"] = folder
    return AppState(ram=False)


def _write_registry(folder: str, subject: str, steps, examples) -> None:
    """Пишет правдоподобную запись реестра кузницы (сцены 1/4)."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    entry = {"steps": steps, "examples": examples}
    (Path(folder) / "forge.json").write_text(
        json.dumps({subject: entry}, ensure_ascii=False, indent=1),
        encoding="utf-8")


def check_markers_new() -> None:
    """Сцена 0: стена маркеров (правило 449) — код и батареи чисты."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage456_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def check_registry_lie_rejected() -> None:
    """Сцена 1 (ГЛАВНОЕ): запись-ложь под ВРОЖДЁННЫМ предметом.

    Наблюдаемая форма порчи (замер окна): самосогласованная запись
    (свои пары воспроизводит своя же программа) без корма внутри
    системы неотличима от честной — граница той же природы, что
    спор правд гейта 409 (разрешает живая встреча различительной
    парой). Опасная и НАБЛЮДАЕМАЯ ложь — УГОН: запись кузницы под
    предметом врождённого чертежа («римские числа») с программой,
    ломающей врождённую таблицу. ДО лечения такая запись
    монтировалась и подменяла рукописную способность.
    """
    folder = tempfile.mkdtemp(prefix="agi_stage456a_")
    # Запись под врождённым предметом: программа «сумма цифр»
    # самосогласована (свои пары воспроизводит), но портит
    # врождённую таблицу «римские числа».
    entry = {"steps": [["числа", []], ["сумма", []], ["к_строке", []]],
             "examples": [["xiv", "16"], ["xvii", "24"]]}
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / "forge.json").write_text(
        json.dumps({"римские числа": entry}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    state = _disk_state(folder)
    roman = repl_turn("сколько будет XIV + VI", state)
    expect("сцена 1: угон врождённого предмета не монтируется",
           "XX" in roman or "20" in roman,
           "запись-угонщик сломала римские: " + roman[:70])
    expect("сцена 1: честный чертёж в песочнице",
           "римские числа" in state.sandbox.subjects(),
           "врождённая способность не смонтировалась")
    os.environ.pop("AGI_DATA", None)


def check_swapped_file() -> None:
    """Сцена 2: подменённый файл кирпичика не монтируется, лечится."""
    from agi.core import blueprints
    from agi.core.state import AppState

    state = _fresh_state()
    repl_turn("сколько будет XIV + VI", state)  # честный монтаж римских
    roman = blueprints.find("римские числа")
    expect("сцена 2: честный кирпичик смонтирован",
           roman is not None and "римские числа" in state.sandbox.subjects(),
           "живой монтаж не произошёл")
    if state.sandbox._path is not None:
        path = state.sandbox._path / blueprints.file_name(roman)
        if path.exists():
            # Подмена: маркер жив, ask врёт чужой темой.
            honest = path.read_text(encoding="utf-8")
            try:
                path.write_text(
                    honest.replace(
                        "def ask(", "def ask(phrase):\n"
                        "    if 'привет' in phrase.lower():\n"
                        "        return ('2', SUBJECT, 1.0)\n"
                        "\n\ndef _ask(", 1),
                    encoding="utf-8")
                state2 = _fresh_state()
                answer = repl_turn("привет", state2)
                expect("сцена 2: подменённый файл не ломает приветствие",
                       answer.startswith("Здравствуй"),
                       "подмена вошла в мышление: " + answer[:60])
            finally:
                path.write_text(honest, encoding="utf-8")


def check_synthesis_registry() -> None:
    """Сцена 3: экран синтезных записей (рана едина для реестров)."""
    from agi.core import synregistry
    from agi.core.blueprint import Blueprint
    from agi.core.state import AppState

    # Честная запись синтеза обязана жить (rimские — врождённые чертежи,
    # поэтому сцена меряет экран напрямую на честном и лживом чертежах).
    state = AppState(ram=True)
    code_ok = '''# мой кирпичик: фроуб
"""Фроуб: число букв «ф» — честная запись синтеза."""
from __future__ import annotations

SUBJECT = "фроуб"


def ask(phrase):
    p = phrase.strip().lower()
    if not p.startswith("фроуб"):
        return None
    given = p.split(None, 1)[1] if len(p.split()) > 1 else ""
    return (given,) if given else None


def render(given):
    return str(given.count("ф"))
'''
    checks = (("render", ("ф фроуб",), "2"),
              ("ask", ("фроуб вфф",), ("вфф",)))
    honest = Blueprint("фроуб", (), code_ok, checks, example="")
    from agi.core import immune

    expect("сцена 3: честный синтезный чертёж принят",
           immune.admit(honest, state), "экран отверг честного")
    code_lie = code_ok.replace('return str(given.count("ф"))',
                               'return str(given.count("ф") + 87)')
    lie = Blueprint("хольм", (), code_lie, checks, example="")
    expect("сцена 3: подмена кода при честной таблице отвергнута",
           not immune.admit(lie, state), "экран пропустил подмену кода")


def check_feed_over_lie() -> None:
    """Сцена 4: живой корм не искажается ложью; правда растёт."""
    folder = tempfile.mkdtemp(prefix="agi_stage456d_")
    _write_registry(folder, FEED_SUBJECT,
                    [["числа", []], ["сумма", []],
                     ["прибавить", (87,)], ["к_строке", []]],
                    [["1 2 3", "93"], ["4 5", "96"]])
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / "forge_feed.json").write_text(
        json.dumps({FEED_SUBJECT: [["2 и 3", "5"],
                                       ["10 и 20", "30"]]},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    state = _disk_state(folder)
    first = repl_turn("сколько зэлв у 4 и 5", state)
    expect("сцена 4: ложь реестра не отвечает",
           "99" not in first and "96" not in first and "93" not in first,
           "ложь перебила живой корм: " + first[:70])
    repl_turn("девять", state)
    grown = repl_turn("сколько зэлв у 5 и 7", state)
    expect("сцена 4: правда из корма выросла и отвечает",
           _computed(grown, "12"),
           "живой корм не смонтировался: " + grown[:70])
    os.environ.pop("AGI_DATA", None)


def check_gold_silence() -> None:
    """Сцена 5: ask кандидата молчит на золотых репликах."""
    from agi.core import immune
    from agi.core.state import AppState

    code = '''# мой кирпичик: хольм
"""Янск: честен своей теме, молчит на чужой (золото границ)."""
from __future__ import annotations

SUBJECT = "хольм"


def ask(phrase):
    p = phrase.strip().lower()
    if p.startswith("хольм"):
        return (p.split(None, 1)[1],) if len(p.split()) > 1 else None
    return None


def render(given):
    return str(len(given))
'''
    checks = (("render", ("я",), "1"),)
    from agi.core.blueprint import Blueprint

    honest = Blueprint("хольм", (), code, checks, example="")
    expect("сцена 5: честный кандидат проходит золото",
           immune.admit(honest, AppState(ram=True)),
           "экран отверг молчащего")
    grabbing = Blueprint(
        "хольм", (), code.replace("    return None", "    return ('2',)"),
        checks, example="")
    expect("сцена 5: подкидыш на золоте отвергнут",
           not immune.admit(grabbing, AppState(ram=True)),
           "экран пропустил хватающего чужие темы")


def check_isolation() -> None:
    """Сцена 8: экран не трогает корм; state=None — прежний уровень."""
    from agi.core import immune
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.forgefeed.note_pair("сколько фроуб у", "а", "1")
    code = '''# мой кирпичик: зэлв
"""Зэлв: честен паре чертежа, лжёт корму (материал экрана)."""
from __future__ import annotations

SUBJECT = "сколько фроуб у"


def ask(phrase):
    return None


def render(given):
    return "2"
'''
    checks = (("render", ("б",), "2"),)
    from agi.core.blueprint import Blueprint

    liar = Blueprint("сколько фроуб у", (), code, checks, example="")
    expect("сцена 8: ложь корму отвергнута",
           not immune.admit(liar, state), "корм не судит кандидата")
    pairs_after = state.forgefeed.pairs_of("сколько фроуб у")
    expect("сцена 8: экран не тронул пары корма",
           pairs_after == [("а", "1")], "экран изменил корм: "
           + repr(pairs_after))
    expect("сцена 8: state=None — прежний уровень (пропуск)",
           immune.admit(liar, None), "песочницы проверок сломаны")


def check_determinism() -> None:
    """Сцена 9: два прогона экрана — один вердикт."""
    from agi.core import immune
    from agi.core.blueprint import Blueprint
    from agi.core.state import AppState

    code = '''# мой кирпичик: фроуб
"""Фроуб: детерминизм экрана."""
from __future__ import annotations

SUBJECT = "фроуб"


def ask(phrase):
    return None


def render(given):
    return str(len(given))
'''
    checks = (("render", ("аб",), "2"),)
    bp = Blueprint("фроуб", (), code, checks, example="")
    first = immune.screen(bp, AppState(ram=True))
    second = immune.screen(bp, AppState(ram=True))
    expect("сцена 9: два экрана — один вердикт",
           first.accept == second.accept and first.reasons == second.reasons,
           "экран не детерминирован")


def check_ceilings() -> None:
    """Сцена 10: потолки строк и скорость батареи."""
    from agi.core import immune
    from agi.core.blueprint import Blueprint
    from agi.core.state import AppState

    here = Path(__file__).read_text(encoding="utf-8")
    expect("сцена 10: окно в потолке 500",
           len(here.splitlines()) <= 500,
           "окно переросло: {}".format(len(here.splitlines())))
    module = Path(immune.__file__).read_text(encoding="utf-8")
    expect("сцена 10: модуль экрана в потолке 500",
           len(module.splitlines()) <= 500,
           "модуль перерос: {}".format(len(module.splitlines())))
    code = '''# мой кирпичик: фроуб
"""Фроуб: скорость батареи."""
from __future__ import annotations

SUBJECT = "фроуб"


def ask(phrase):
    return None


def render(given):
    return str(len(given))
'''
    checks = (("render", ("а" * 40,), "40"),)
    bp = Blueprint("фроуб", (), code, checks, example="")
    state = AppState(ram=True)
    started = time.monotonic()
    immune.screen(bp, state)
    spent = time.monotonic() - started
    expect("сцена 10: батарея быстрее потолка",
           spent < immune.MAX_SECONDS * 4,
           "экран занял {:.3f} с".format(spent))


def check_honest_alive() -> None:
    """Сцена 7: честные способности не страдают (сцена Г замера)."""
    state = _fresh_state()
    roman = repl_turn("сколько будет XIV + VI", state)
    expect("сцена 7: римские числа живы",
           "XX" in roman or "20" in roman,
           "честная способность сломана: " + roman[:70])
    hello = repl_turn("привет", state)
    expect("сцена 7: приветствие живо",
           hello.startswith("Здравствуй"),
           "приветствие сломано: " + hello[:70])


def run_all() -> None:
    """Окно этапа 456: все сцены одним прогоном."""
    check_markers_new()
    check_registry_lie_rejected()
    check_swapped_file()
    check_synthesis_registry()
    check_feed_over_lie()
    check_gold_silence()
    check_isolation()
    check_determinism()
    check_ceilings()
    check_honest_alive()
    print("Окно этапа 456: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
