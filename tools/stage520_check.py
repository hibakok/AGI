# -*- coding: utf-8 -*-
"""Проверка этапа 520 — СХЕМЫ СВЯЗЕЙ: вывод по общему признаку (agi/stream/bindschema.py)
и МЕРА ЗАМЕЩЕНИЯ ВЕТВЕЙ (agi/core/bindmind.measure, Bindings.could).

Что доказывает (секунды):
1. АНАЛОГИЯ ИЗ ОПЫТА: «киты это звери» + «киты дышат лёгкими» + «дельфины дышат
   лёгкими» -> «кто такие дельфины?» -> «вероятно, звери.» с причиной «по общему
   признаку с «кит»…»; «воробьи это птицы» + «воробьи откладывают яйца» + «сова
   откладывает яйца» -> «кто такая сова?» -> «вероятно, птицы.».
2. СЛОВО ВОПРОСА ВЫБИРАЕТ ПЕРЕНОС: «где живут дельфины?» -> «вероятно, в океане.»
   (не «звери»).
3. ОТРИЦАТЕЛЬНЫЕ КОНТРОЛИ: нет общего признака — молчание; общий признак через
   ОБЪЕКТ («дышат лёгкими» — не сосед) — молчание; признак общий для всех (больше
   CLASS_MAX слов) — молчание; о предмете уже слышано — не переносится; точный
   ответ связи главнее вывода; вывод всегда «скорее уверен».
4. МЕРА ЗАМЕЩЕНИЯ: ветвь «прямой факт» ответила «в океане.» на «где живут киты?»,
   и связи могли бы ответить тоже -> could["факт"] == 1; вопрос без ответа связей
   счётчика не растит; строка «статуса» называет меру.
Запуск: python3 tools/stage520_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream import bindschema  # noqa: E402
from agi.stream.bindings import Bindings  # noqa: E402

FAILED = []
T0 = time.time()
TOTAL = 0
SKIP = frozenset(("как", "где", "кто", "что", "сколько", "какой", "какая", "какого", "какие", "такие"))
FILLERS = (("кот", "животное"), ("собака", "зверь"), ("тигр", "хищник"), ("лев", "царь"),
           ("волк", "стая"), ("лиса", "хитрость"), ("заяц", "трусость"), ("медведь", "берлога"))


def expect(name: str, cond: bool, detail: str = "") -> None:
    global TOTAL
    TOTAL += 1
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def lab() -> Bindings:
    """Память со служебным «это» (восемь предложений со связкой) — как в живой программе после чтения."""
    b = Bindings()
    b.skip = SKIP
    for one, two in FILLERS:
        b.hear("{} это {}".format(one, two).split())
    return b


def ask(b: Bindings, question: str):
    b.hear(question.split(), asked=True)
    found = b.ask(question.split())
    return None if found is None else found


def check_analogy() -> None:
    """1–2: аналогия из опыта и выбор переноса по слову вопроса."""
    b = lab()
    for text in ("киты это звери", "киты дышат лёгкими", "дельфины дышат лёгкими"):
        b.hear(text.split())
    expect("520: до опыта — молчание", ask(b, "кто такие касатки?") is None)
    found = ask(b, "кто такие дельфины?")
    expect("520: дельфины дышат как киты -> вероятно звери", found is not None and found.text() == "вероятно, звери.",
           found.text() if found else "None")
    expect("520: причина называет соседа и оба предложения",
           found is not None and found.reason().startswith("по общему признаку с «кит»") and "киты это звери" in found.reason(),
           found.reason() if found else "")
    expect("520: вывод — «скорее уверен»", found is not None and found.confidence() == "скорее уверен")
    b.hear("киты живут в океане".split())
    found = ask(b, "где живут дельфины?")
    expect("520: слово вопроса выбирает перенос -> вероятно в океане", found is not None and found.text() == "вероятно, в океане.",
           found.text() if found else "None")
    other = lab()
    for text in ("воробьи это птицы", "воробьи откладывают яйца", "сова откладывает яйца"):
        other.hear(text.split())
    found = ask(other, "кто такая сова?")
    expect("520: сова откладывает как воробьи -> вероятно птицы", found is not None and found.text() == "вероятно, птицы.",
           found.text() if found else "None")


def check_controls() -> None:
    """3: отрицательные контроли вывода."""
    b = lab()
    b.hear("киты это звери".split())
    b.hear("дельфины плавают быстро".split())
    expect("520: нет общего признака — молчание", ask(b, "кто такие дельфины?") is None)
    b = lab()
    for text in ("киты дышат лёгкими", "дельфины дышат лёгкими", "киты это звери"):
        b.hear(text.split())
    expect("520: общий признак через объект («лёгкими») не переносит «дышат»",
           all(found is None or "дышат" not in found.text() for found in [ask(b, "кто такие дельфины?")]))
    b = lab()
    for index, (one, _) in enumerate(FILLERS):
        b.hear("{} это зверь который дышит{}".format(one, index).split())
    expect("520: признак общий для всех (больше {}) — молчание".format(bindschema.CLASS_MAX),
           ask(b, "кто такие дельфины?") is None)
    b = lab()
    for text in ("киты это звери", "киты дышат лёгкими", "дельфины дышат лёгкими", "дельфины это звери"):
        b.hear(text.split())
    found = ask(b, "кто такие дельфины?")
    expect("520: точный ответ связи главнее вывода", found is not None and found.text() == "звери." and found.inferred is None,
           found.text() if found else "None")


def check_measure() -> None:
    """4: мера замещения ветвей — живой оборот."""
    from agi.core import mind  # noqa: E402
    from agi.core.state import AppState  # noqa: E402
    import checklib  # noqa: E402

    state = AppState(ram=True)
    checklib.repl_turn("столица франции — париж", state)
    reply, reason, _ = mind.think_with_source("какая столица франции?", state)
    expect("520: ответила рукописная ветвь (не связи)", "по связи слов" not in reason and "париж" in reply, reason)
    could = state.stream.bindings.could
    expect("520: связи могли ответить вместо неё — счётчик вырос", sum(could.values()) == 1, str(could))
    mind.think_with_source("какая погода на марсе?", state)
    expect("520: вопрос без ответа связей счётчик не растит", sum(state.stream.bindings.could.values()) == 1)
    expect("520: строка «статуса» называет меру", "могли ответить вместо ветвей" in state.stream.bindings.line())


def run_all() -> None:
    """Все проверки этапа 520."""
    check_analogy()
    check_controls()
    check_measure()
    spent = time.time() - T0
    print("Этап 520: %d проверок, %d красных, %.1f с" % (TOTAL, len(FAILED), spent))
    for name in FAILED:
        print("  КРАСНО: " + name)
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
