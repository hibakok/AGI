# -*- coding: utf-8 -*-
"""Проверки этапа 443 (вывод по классу — класс-гипотеза по нити разговора).

РАНА (замер ДО кода — tools/probe443_before.py, 6/6 живым оборотом,
рана жива): предмет «аналогия» экзамена был зелён ЧЕСТНОСТЬЮ ТОНА
запасного ответа, а не выводом — «бод» после «зук это птица» +
«мив это птица» получал запасной: два соседа-субъекта одного
класса не давали кандидата-вывода (запись сессии 238: «настоящий
вывод по классу для аналогии — следующий фронт»). Аналогия (этапы
33–34) видит соседство в СПИСКАХ, рёбра «это» соседей нити — нет.

ЛЕЧЕНИЕ — НОВАЯ ветвь «вывод по классу» (agi/core/classguess.py,
~150 строк): голое слово без факта + 2+ последних субъектов нити
с одним классом -> честная гипотеза («возможно, тоже птица»),
уверенность «не уверен», вид «вывод по классу», в память НЕ
пишется. Реестр skillreg: ветвь после «порождения из состояния» —
последнее угаданное перед запасным. Нить получила публичный
кирпичик recent(limit) (аналогорафия: чистый предикат).

Проверяется (окно этапа, материал пробы 443 — НЕ материал
экзамена: материал яруса 1 остаётся чистым — здесь только материал пробы 443):

1. ЛЕЧЕНИЕ: гипотеза живым оборотом после двух троек одного
   класса; соседи названы; пометка вывода; зов научить;
2. ЧЕСТНОСТЬ ГРАНИЦ: один сосед — молчание; разные классы —
   молчание; факт о слове — отвечает сам; вопрос «что такое» —
   прежний путь; слово-субъект нити — не новое слово;
3. НИТЬ: recent(limit) хронологичен и ограничен; гипотеза берёт
   последние субъекты (замусоренная нить не создаёт ложных
   классов — гейт смотрит свежих соседей);
4. РЕЕСТР: ветвь «вывод по классу» в списке имён, после
   порождения; экзамен НЕ РОНЯЕТСЯ (живая сверка --check);
   потолки файлов (гигиена 500).

Запускается:  python tools/selfcheck.py --stages 443
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, flat, repl_turn  # noqa: E402

EXAM = Path(__file__).resolve().parent / "exam.py"


def check_healing() -> None:
    """1: лечение — гипотеза живым оборотом, честно помечена."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зук это птица", state)
    repl_turn("мив это птица", state)
    reply = repl_turn("бод", state)
    flat_reply = flat(reply).lower()
    expect("443-сцена1: «бод» после двух «это птица» — ВЫВОД «птица»",
           "птиц" in flat_reply, flat(reply))
    expect("443-сцена1: соседи названы («зук», «мив»)",
           "зук" in flat_reply and "мив" in flat_reply, flat(reply))
    expect("443-сцена1: пометка вывода и зов научить — не факт",
           "вывод" in flat_reply and ("скажите" in flat_reply
                                      or "запомню" in flat_reply),
           flat(reply))
    # Гипотеза знанием не становится: память чиста, «бод» без факта
    from agi.core import triples

    expect("443-сцена1: гипотеза НЕ пишется в память (кандидат, не факт)",
           triples.word_fact(state.memory, "бод") is None,
           str(triples.word_fact(state.memory, "бод")))


def check_boundaries() -> None:
    """2: честность границ — когда гипотеза обязана молчать."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зук это птица", state)
    reply = repl_turn("бод", state)
    expect("443-сцена2: один сосед — совпадение: гипотезы нет",
           "птиц" not in flat(reply).lower(), flat(reply))
    state2 = AppState(ram=True)
    repl_turn("вель это туман", state2)
    repl_turn("морс это кисель", state2)
    reply2 = repl_turn("бод", state2)
    expect("443-сцена2: разные классы соседей — гипотезы нет",
           "туман" not in flat(reply2).lower()
           and "кисель" not in flat(reply2).lower(), flat(reply2))
    state3 = AppState(ram=True)
    repl_turn("зук это птица", state3)
    reply3 = repl_turn("зук", state3)
    expect("443-сцена2: слово-субъект нити отвечает фактом, не гипотезой",
           "птиц" in flat(reply3).lower()
           and "возможно" not in flat(reply3).lower(), flat(reply3))
    state4 = AppState(ram=True)
    repl_turn("зук это птица", state4)
    repl_turn("гал это рыба", state4)
    reply4 = repl_turn("что такое тол", state4)
    expect("443-сцена2: «что такое тол» — прежний путь вопроса "
           "(не голое слово)",
           "возможно" not in flat(reply4).lower(), flat(reply4))


def check_thread() -> None:
    """3: нить — recent хронологичен, гипотеза берёт свежих соседей."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.thread.note("пила")
    state.thread.note("штука")
    expect("443-сцена3: recent(limit) хронологичен (старые раньше)",
           state.thread.recent(2) == ["пила", "штука"],
           str(state.thread.recent(2)))
    expect("443-сцена3: recent(0) — пусто (никаких сюрпризов)",
           state.thread.recent(0) == [], str(state.thread.recent(0)))
    # Замусоренная нить: далёкие предметы НЕ создают ложный класс —
    # только ПОСЛЕДНИЕ субъекты с одним классом (2+ разных).
    state2 = AppState(ram=True)
    state2.thread.note("глина")
    state2.thread.note("зук")
    repl_turn("зук это птица", state2)  # факт пишется, нить живёт
    state2.thread.note("мив")
    repl_turn("мив это птица", state2)
    reply = repl_turn("бод", state2)
    expect("443-сцена3: гипотеза жива и на нити с лишними предметами "
           "(глина не мешает двум птицам)",
           "птиц" in flat(reply).lower(), flat(reply))


def check_registry_and_exam() -> None:
    """4: реестр знает ветвь, экзамен не роняется, потолки строк."""
    from agi.core import skillreg

    names = skillreg.names_innate()
    expect("443-сцена4: ветвь «вывод по классу» в реестре",
           "вывод по классу" in names, str(names[-3:]))
    expect("443-сцена4: ветвь стоит ПОСЛЕ порождения (последнее "
           "угаданное перед запасным)",
           names.index("вывод по классу")
           > names.index("порождение из состояния"), "")
    proc = subprocess.run(
        [sys.executable, str(EXAM), "--check"],
        capture_output=True, text=True, timeout=120)
    out = proc.stdout or ""
    expect("443-сцена4: экзамен НЕ РОНЯЕТСЯ лечением (сверка зелёная)",
           proc.returncode == 0 and "ЗЕЛЁНЫЙ" in out, out[-150:])
    # Стена новизны (владелец — stage438_check): материал задач
    # экзамена НЕ звучит в проверках этапов — вывод по классу
    # меряется на материале ПРОБЫ 443 (зук/мив/бод, сцена 1).
    for name in ("classguess.py", "skillreg.py", "skillbranch.py",
                 "anaphora.py"):
        path = Path(__file__).resolve().parent.parent / "agi" / "core" / name
        lines = len(path.read_text(encoding="utf-8").splitlines())
        expect("443-сцена4: agi/core/{} <= 500 строк".format(name),
               lines <= 500, "{} строк".format(lines))


def run_all() -> None:
    """Все сцены этапа (формат stage442_check)."""
    check_healing()
    check_boundaries()
    check_thread()
    check_registry_and_exam()
    import checklib

    print("Итог этапа 443: {}/{} пройдено".format(
        len(checklib.PASS), len(checklib.PASS) + len(checklib.FAIL)))


if __name__ == "__main__":
    run_all()
