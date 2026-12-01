"""Самопроверка: короткие проверки каждой ветви программы.

Используется командой «статус» и инструментом tools/selfcheck.py.
Каждая проверка — маленький кирпичик-функция; новая проверка
добавляется одной строкой в список CHECKS.
"""
from __future__ import annotations

from collections import namedtuple
from pathlib import Path
from typing import Callable, List

from . import identity, mind, storage
from .counters import Counters
from .goals import Goals
from .journal import Journal
from .lessons import Lessons
from .memory import Memory
from .state import AppState
from ..system import info

# Результат проверки: имя, прошла ли (ok), пояснение.
Check = namedtuple("Check", ["name", "ok", "detail"])


def check_identity() -> Check:
    """Модель себя заполнена: имя, версия, описание, умения."""
    ok = bool(identity.NAME and identity.VERSION
               and identity.about() and identity.abilities())
    return Check("модель себя", ok, "{} {}".format(identity.NAME, identity.VERSION))


def check_memory() -> Check:
    """Память: сохранить → прочитать → удалить."""
    memory = Memory()
    memory.set_fact("тест", "значение")
    ok = memory.get_fact("тест") == "значение" and memory.count() == 1
    ok = ok and memory.forget("тест") and memory.get_fact("тест") is None
    return Check("память", ok, "сохранить-прочитать-удалить работает")


def check_mind() -> Check:
    """Мышление отвечает и на знакомое, и на незнакомое."""
    state = AppState(ram=True)
    known = mind.think("Привет!!!", state)
    unknown = mind.think("абракадабра", state)
    ok = identity.NAME in known and "помощь" in unknown
    return Check("мышление", ok, "рефлексы и запасной ответ на месте")


def check_time() -> Check:
    """Часы и формат времени."""
    ok = len(info.now_string()) >= 16 and info.format_seconds(3725) == "01:02:05"
    return Check("время", ok, info.now_string())


def check_storage() -> Check:
    """Хранение: сохранить → перечитать; битый файл — не катастрофа."""
    import tempfile  # ленивый импорт: старт программы не утяжеляется

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "memory.json"
        saved = storage.save_facts(path, {"тест": "значение"})
        ok = saved and storage.load_facts(path) == {"тест": "значение"}
        path.write_text("{битый json", encoding="utf-8")
        ok = ok and storage.load_facts(path) == {}
    return Check("хранение", ok, "сохранение и загрузка фактов")


def check_learning() -> Check:
    """Обучение: урок сохраняется, применяется и забывается."""
    state = AppState(ram=True)
    state.lessons.teach("тест фраза", "тест ответ")
    used = mind.think("Тест, фраза!!!", state)  # та же фраза, но иначе записана
    ok = used == "тест ответ"
    ok = ok and state.lessons.forget("тест фраза") and mind.think("тест фраза", state) != "тест ответ"
    return Check("обучение", ok, "уроки учатся, применяются и забываются")


def check_journal() -> Check:
    """Журнал: реплики пишутся, читаются с конца, самообрезается."""
    import tempfile  # ленивый импорт: старт программы не утяжеляется

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "journal.log"
        journal = Journal(path=path)
        journal.start_session()
        journal.write_user("привет")
        journal.write_agent("Здравствуй!")
        ok = journal.stats() == (1, 1)
        entries = journal.last_entries()
        ok = ok and len(entries) == 3 and entries[-2].endswith("П: привет")
        ok = ok and entries[-1].endswith("А: Здравствуй!")
        # Самообрезка: журнал не растёт бесконечно (маленький предел).
        small = Journal(path=Path(folder) / "small.log", max_lines=5)
        for i in range(8):
            small.write_user("реплика {}".format(i))
        ok = ok and small.count() == 5 and small.last_entries(1)[0].endswith("реплика 7")
    return Check("журнал", ok, "реплики, чтение с конца, самообрезка")


def check_counters() -> Check:
    """Счётчики: увеличиваются, читаются, сортируются по алфавиту."""
    counters = Counters()
    counters.bump("команды")
    counters.bump("команды")
    counters.bump("фразы")
    ok = counters.value("команды") == 2 and counters.value("фразы") == 1
    ok = ok and counters.value("нет такого") == 0
    ok = ok and counters.items() == [("команды", 2), ("фразы", 1)]
    ok = ok and counters.count() == 2
    return Check("счётчики", ok, "считают события сессии")


def check_goals() -> Check:
    """Цели: добавляются, отмечаются, считаются; битый файл — не беда."""
    import tempfile  # ленивый импорт: старт программы не утяжеляется

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "goals.json"
        goals = Goals(path=path)
        first = goals.add("выучить стих")
        second = goals.add("полить цветы")
        ok = first == 1 and second == 2 and goals.open_count() == 2
        ok = ok and goals.mark_done(1) and goals.open_count() == 1
        ok = ok and not goals.mark_done(99) and not goals.add("   ")
        # Цели переживают перезапуск: новая копия читает тот же файл.
        reread = Goals(path=path)
        ok = ok and reread.count() == 2 and reread.items()[0] == (1, "выучить стих", True)
        # Битый файл — не катастрофа: список пуст, программа работает.
        path.write_text("{битый json", encoding="utf-8")
        ok = ok and Goals(path=path).count() == 0
    return Check("цели", ok, "добавление, отметка, сохранение, битый файл")


CHECKS: List[Callable[[], Check]] = [
    check_identity,
    check_memory,
    check_mind,
    check_time,
    check_storage,
    check_learning,
    check_journal,
    check_counters,
    check_goals,
]


def run_checks() -> List[Check]:
    """Выполняет все проверки; упавшая проверка не роняет программу."""
    results = []
    for one in CHECKS:
        try:
            results.append(one())
        except Exception as error:
            results.append(Check(one.__name__, False, "исключение: {!r}".format(error)))
    return results


def summary(checks: List[Check]) -> str:
    """Итог одной строкой, например «4/4 пройдено»."""
    ok_count = sum(1 for one in checks if one.ok)
    return "{}/{} пройдено".format(ok_count, len(checks))
