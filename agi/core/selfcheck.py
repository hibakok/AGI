"""Самопроверка: короткие проверки каждой ветви программы.

Используется командой «статус» и инструментом tools/selfcheck.py.
Каждая проверка — маленький кирпичик-функция; новая проверка
добавляется одной строкой в список CHECKS.
"""
from __future__ import annotations

from collections import namedtuple
from pathlib import Path
from typing import Callable, List

from . import chain, identity, mind, storage
from .counters import Counters
from .gaps import Gaps
from .goals import Goals
from .journal import Journal
from .lessons import Lessons
from .memory import Memory
from .scripts import Scripts
from .state import AppState
from .synonyms import Synonyms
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


def check_gaps() -> Check:
    """Слепые зоны: считаются, сортируются, закрываются (этап 11)."""
    import tempfile  # ленивый импорт: старт программы не утяжеляется

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "gaps.json"
        gaps = Gaps(path=path)
        # Новая фраза — новая зона; знакомая — счётчик растёт.
        gaps.note("Абракадабра!")  # форма не важна — нормализуем
        ok = gaps.note("абракадабра") == 2
        ok = ok and gaps.note("дождь") == 1 and gaps.count() == 2
        ok = ok and gaps.total() == 3
        # Самые спрашиваемые — первыми (чему научиться в первую очередь).
        ok = ok and gaps.top() == [("абракадабра", 2), ("дождь", 1)]
        # Зона закрывается — фраза теперь отвечает (урок или факт).
        ok = ok and gaps.resolve("АБРАКАДАБРА!!!") and not gaps.resolve("нет такой")
        ok = ok and gaps.items() == [("дождь", 1)]
        # Зоны переживают перезапуск: новая копия читает тот же файл.
        reread = Gaps(path=path)
        ok = ok and reread.items() == [("дождь", 1)]
        # Битый файл — не катастрофа: список пуст, программа работает.
        path.write_text("{битый json", encoding="utf-8")
        ok = ok and Gaps(path=path).count() == 0
        # Потолок: новые зоны вытесняют самые неспрашиваемые.
        from .gaps import MAX_GAPS

        many = Gaps()
        many.note("первая")  # счётчик 1 — кандидат на вылет при переполнении
        for i in range(MAX_GAPS):
            many.note("фраза {}".format(i))
        ok = ok and many.count() == MAX_GAPS and "первая" not in dict(many.items())
    return Check("слепые зоны", ok, "карта пробелов для самообучения")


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


def check_scripts() -> Check:
    """Правила: создаются, срабатывают по словам, переживают перезапуск."""
    import tempfile  # ленивый импорт: старт программы не утяжеляется

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "scripts.json"
        scripts = Scripts(path=path)
        scripts.add("погода", "не смотрю в окно")
        scripts.add("сегодня погода", "по правилу — дождь")
        # Длинное условие важнее короткого: оба правила подходят,
        # сработать должно частное.
        hit = scripts.lookup("Какая сегодня погода?")
        ok = hit == ("по правилу — дождь", "сегодня погода", [])
        ok = ok and scripts.lookup("какая погода?") == ("не смотрю в окно", "погода", [])
        # Формы слов в правилах (этап 37): «погоде» — форма «погода»,
        # правило срабатывает и на неё, честно возвращая форму.
        ok = ok and scripts.lookup("какая сегодня погоде?") == (
            "по правилу — дождь", "сегодня погода", [("погоде", "погода")])
        ok = ok and scripts.lookup("привет") is None
        ok = ok and not scripts.add("", "пустое условие")
        # Правила переживают перезапуск: новая копия читает тот же файл.
        reread = Scripts(path=path)
        ok = ok and reread.count() == 2 and reread.lookup("погода сегодня") is not None
        # Битый файл — не катастрофа: правил нет, программа работает.
        path.write_text("{битый json", encoding="utf-8")
        ok = ok and Scripts(path=path).count() == 0
        ok = ok and scripts.forget("погода") and not scripts.forget("погода")
    return Check("правила", ok, "условие по словам, частное важнее общего")


def check_recall() -> Check:
    """Факты вспоминаются в свободной речи («что такое москва»)."""
    state = AppState(ram=True)
    state.memory.set_fact("Москва", "столица России")
    ok = "столица России" in mind.think("Что такое Москва?", state)
    ok = ok and "столица России" in mind.think("москва", state)
    ok = ok and "столица России" in mind.think("Расскажи про москва", state)
    # Нет такого факта — честный запасной ответ, а не выдумка.
    ok = ok and "помощь" in mind.think("что такое абориген", state)
    return Check("факты в речи", ok, "«что такое москва» находит факт")


def check_reasons() -> Check:
    """«Почему»: мышление различает источники ответа и уверенность."""
    state = AppState(ram=True)
    state.lessons.teach("проба", "пробный ответ")
    reply, reason, confidence = mind.think_with_source("проба", state)
    ok = reply == "пробный ответ" and "урок" in reason and confidence == "уверен"
    _, reason, confidence = mind.think_with_source("абракадабра", state)
    ok = ok and "запасной" in reason and confidence == "не уверен"
    _, reason, _ = mind.think_with_source("привет", state)
    ok = ok and "рефлекс" in reason
    state.memory.set_fact("москва", "столица")
    _, reason, _ = mind.think_with_source("что такое москва", state)
    ok = ok and "факт" in reason
    return Check("источник ответа", ok, "урок, рефлекс, факт и запасной ответ различимы")


def check_chains() -> Check:
    """Цепочки: факт ссылается на факт, цикл замыкается (этап 9)."""
    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("столица", "главный город")
    # Продолжение по ссылке: в значении есть слово-ключ «столица».
    ok = chain.follow(state.memory, "москва") == ["столица = главный город"]
    ok = ok and chain.follow(state.memory, "париж") == []
    full = chain.describe(state.memory, "москва")
    ok = ok and full == ("столица россии", ["столица = главный город"])
    # Цикл «а = б, б = а» не водит программу по кругу.
    looped = AppState(ram=True)
    looped.memory.set_fact("а", "б")
    looped.memory.set_fact("б", "а")
    ok = ok and chain.follow(looped.memory, "а") in ([], ["б = а"])
    # Ответ мышления дописывает продолжение и объясняет его в «почему».
    reply, reason, confidence = mind.think_with_source("что такое москва", state)
    ok = ok and "столица россии" in reply and "по цепочке" in reply
    ok = ok and "по цепочке" in reason
    # Уверенность зависит от длины цепочки (этап 10): прямее — твёрже.
    ok = ok and confidence == "скорее уверен" and "+1 по цепочке" in reason
    deep = AppState(ram=True)
    deep.memory.set_fact("москва", "столица россии")
    deep.memory.set_fact("столица", "главный город")
    deep.memory.set_fact("город", "населённый пункт")
    _, reason, confidence = mind.think_with_source("что такое москва", deep)
    ok = ok and confidence == "не уверен" and "+2 по цепочке" in reason
    ok = ok and mind.think_with_source("что такое город", deep)[2] == "уверен"
    return Check("цепочки", ok, "факт ссылается на факт, цикл не зацикливает, "
                               "уверенность — по длине цепочки")


def check_composite() -> Check:
    """Составные вопросы: «что такое X и что такое Y» (этап 9)."""
    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    reply = mind.think("что такое москва и что такое париж", state)
    ok = "столица россии" in reply and "столица франции" in reply
    # «и» во второй части без своего оборота — оборот переносится.
    short = mind.think("что такое москва и париж", state)
    ok = ok and "столица франции" in short
    # Часть без факта честно говорит «нечего сказать», соседям не мешает.
    mixed = mind.think("что такое москва и что такое абориген", state)
    ok = ok and "столица россии" in mixed and "нечего сказать" in mixed
    # Без «и» ничего не делится — прежнее поведение.
    ok = ok and "столица россии" in mind.think("что такое москва", state)
    return Check("составные вопросы", ok, "«X и Y» — ответ на каждую часть")


def check_synonyms() -> Check:
    """Синонимы: пары ищутся в обе стороны и ведут к фактам (этап 9)."""
    import tempfile  # ленивый импорт: старт программы не утяжеляется

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "synonyms.json"
        synonyms = Synonyms(path=path)
        synonyms.add("столица", "Главный город!")  # форма не важна — нормализуем
        ok = synonyms.lookup("столица") == ["главный город"]
        ok = ok and synonyms.lookup("главный город") == ["столица"]
        ok = ok and synonyms.lookup("дерево") == []
        ok = ok and not synonyms.add("", "пустое слово") and not synonyms.add("а", "а")
        ok = ok and synonyms.add("столица", "главный город") and synonyms.count() == 1
        # Синонимы переживают перезапуск: новая копия читает тот же файл.
        reread = Synonyms(path=path)
        ok = ok and reread.count() == 1 and reread.lookup("столица") == ["главный город"]
        # Битый файл — не катастрофа: словарь пуст, программа работает.
        path.write_text("{битый json", encoding="utf-8")
        ok = ok and Synonyms(path=path).count() == 0
        ok = ok and synonyms.forget("столица") and not synonyms.forget("столица")
    # Синоним помогает вспомнить факт в свободной речи — и честно молчит без факта.
    state = AppState(ram=True)
    state.memory.set_fact("столица", "главный город")
    state.synonyms.add("главный город", "столица")
    reply, reason, _ = mind.think_with_source("Что такое главный город?", state)
    ok = ok and "столица = главный город" in reply and "синоним" in reply
    ok = ok and "синоним" in reason
    ok = ok and "помощь" in mind.think("что такое абориген", state)
    return Check("синонимы", ok, "пара в обе стороны ведёт вопрос к факту")


def check_conflicts() -> Check:
    """Конфликты: приоритет фиксирован, выбор объясняется (этап 9)."""
    state = AppState(ram=True)
    # Подошли сразу трое: урок, правило и факт — побеждает урок.
    state.lessons.teach("погода", "по-урочному")
    state.scripts.add("погода", "по-правилу")
    state.memory.set_fact("погода", "по-факту")
    reply, reason, _ = mind.think_with_source("Погода?", state)
    ok = reply == "по-урочному" and "урок" in reason
    ok = ok and "правило" in reason and "факт" in reason and "главнее" in reason
    # Без урока побеждает правило — и честно называет факт проигравшим.
    other = AppState(ram=True)
    other.scripts.add("погода", "по-правилу")
    other.memory.set_fact("погода", "по-факту")
    reply, reason, _ = mind.think_with_source("что такое погода", other)
    ok = ok and reply == "по-правилу" and "факт" in reason and "главнее" in reason
    # Один источник — без пояснения о конфликте (поведение прежнее).
    third = AppState(ram=True)
    third.lessons.teach("только урок", "один ответ")
    _, reason, _ = mind.think_with_source("только урок", third)
    ok = ok and "подошло ещё" not in reason
    return Check("конфликты источников", ok, "приоритет объясняется в «почему»")


def check_transitive() -> Check:
    """Транзитивные синонимы: «а = б, б = в» значит «а = в» (этап 10)."""
    synonyms = Synonyms()
    synonyms.add("а", "б")
    synonyms.add("б", "в")
    # Прямой синоним первым, дальний (через цепочку пар) — за ним.
    ok = synonyms.lookup("а") == ["б", "в"]
    ok = ok and synonyms.lookup("в") == ["б", "а"]
    ok = ok and synonyms.lookup("дерево") == []
    # Цикл в словаре не зацикливает поиск: «в = а» замыкает граф.
    looped = Synonyms()
    looped.add("а", "б")
    looped.add("б", "в")
    looped.add("в", "а")
    ok = ok and sorted(looped.lookup("а")) == ["б", "в"]
    # Транзитивный синоним ведёт вопрос к факту через две пары.
    state = AppState(ram=True)
    state.memory.set_fact("столица", "главный город")
    state.synonyms.add("столица", "град")
    state.synonyms.add("град", "сити")
    reply, reason, _ = mind.think_with_source("Что такое сити?", state)
    ok = ok and "столица = главный город" in reply and "синоним" in reply
    ok = ok and "синоним" in reason
    # Удаление пары размыкает цепочку: дальний синоним больше не находится.
    state.synonyms.forget("град")
    ok = ok and "помощь" in mind.think("что такое сити", state)
    return Check("транзитивные синонимы", ok, "цепочка пар даёт дальние синонимы")


def check_reverse() -> Check:
    """Обратные цепочки: кто ссылается на слово — тоже отвечает (этап 10)."""
    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("столица", "главный город")
    # Кирпичик: какие факты ссылаются на слово из вопроса.
    ok = chain.referenced_by(state.memory, "столица") == ["москва = столица россии"]
    ok = ok and chain.referenced_by(state.memory, "главный город") == ["столица = главный город"]
    ok = ok and chain.referenced_by(state.memory, "москва") == []
    ok = ok and chain.referenced_by(state.memory, "столичный") == []
    # Прямой факт есть: ответ дописывает ссылки вверх («наизнанку»).
    reply, reason, _ = mind.think_with_source("что такое столица", state)
    ok = ok and "На «столица» ссылаются" in reply and "москва = столица россии" in reply
    ok = ok and "ссылаются" in reason
    # Прямого факта нет — вопрос о целом значении отвечает смыслом
    # (этап 64, ступень R4): «что такое главный город» спрашивает,
    # что является главным городом, — ответ называет факт «столица».
    bare = AppState(ram=True)
    bare.memory.set_fact("столица", "главный город")
    reply, reason, confidence = mind.think_with_source("что такое главный город", bare)
    ok = ok and "понял как вопрос про значение" in reply \
        and "столица = главный город" in reply
    ok = ok and "вопрос понял по ролям" in reason and confidence == "скорее уверен"
    # Слово — часть многословного значения: роли его не забирают
    # (одно слово ≠ целое значение из двух), обратная цепочка
    # отвечает оглядкой, как раньше (этап 10 жив).
    part = AppState(ram=True)
    part.memory.set_fact("москва", "столица россии")
    reply, reason, confidence = mind.think_with_source("что такое столица", part)
    ok = ok and "Прямого факта" in reply and "москва = столица россии" in reply
    ok = ok and "обратной цепочке" in reason and confidence == "скорее уверен"
    # Нигде не встречается — прежний честный запасной ответ.
    ok = ok and "помощь" in mind.think("что такое абориген", bare)
    return Check("обратные цепочки", ok, "факты, ссылающиеся на слово, тоже отвечают")


def check_paths() -> Check:
    """Подсчёт путей: все ветви цепочки находятся и считаются (этап 10)."""
    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("столица", "главный город")
    # Одна ветвь — путь один, прежний формат ответа.
    ok = chain.paths(state.memory, "москва") == [["столица = главный город"]]
    ok = ok and chain.follow(state.memory, "москва") == ["столица = главный город"]
    ok = ok and not chain.paths_truncated(state.memory, "москва")
    reply, reason, _ = mind.think_with_source("что такое москва", state)
    ok = ok and "Ещё по цепочке: столица = главный город." in reply
    ok = ok and "+1 по цепочке" in reason
    # Вторая ветвь: «россии = большая страна» — путей уже два.
    state.memory.set_fact("россии", "большая страна")
    ok = ok and len(chain.paths(state.memory, "москва")) == 2
    reply, reason, confidence = mind.think_with_source("что такое москва", state)
    ok = ok and "2 пути" in reply and "— столица = главный город" in reply
    ok = ok and "— россии = большая страна" in reply
    ok = ok and "+2 пути по цепочке" in reason
    # Уверенность — по кратчайшему пути: обе ветви длиной 1, значит
    # «скорее уверен» (а не «не уверен» от суммы шагов).
    ok = ok and confidence == "скорее уверен"
    # Ветвление больше предела: показаны не все пути — ответ признаётся.
    wide = AppState(ram=True)
    wide.memory.set_fact("исток", "альфа бета гамма дельта")
    wide.memory.set_fact("альфа", "один")
    wide.memory.set_fact("бета", "два")
    wide.memory.set_fact("гамма", "три")
    wide.memory.set_fact("дельта", "четыре")
    ok = ok and len(chain.paths(wide.memory, "исток")) == chain.MAX_PATHS
    ok = ok and chain.paths_truncated(wide.memory, "исток")
    reply, reason, _ = mind.think_with_source("что такое исток", wide)
    ok = ok and "показал не все" in reply and "показал не все" in reason
    # Цикл не зацикливает обход, глубина ограничена — как и раньше.
    looped = AppState(ram=True)
    looped.memory.set_fact("зима", "лето")
    looped.memory.set_fact("лето", "весна")
    looped.memory.set_fact("весна", "зима")
    ok = ok and chain.paths(looped.memory, "зима") == [["лето = весна", "весна = зима"]]
    return Check("подсчёт путей", ok, "все ветви цепочки находятся и считаются")


CHECKS: List[Callable[[], Check]] = [
    check_identity,
    check_memory,
    check_mind,
    check_time,
    check_storage,
    check_learning,
    check_journal,
    check_counters,
    check_gaps,
    check_goals,
    check_scripts,
    check_recall,
    check_reasons,
    check_chains,
    check_composite,
    check_synonyms,
    check_transitive,
    check_reverse,
    check_paths,
    check_conflicts,
]


def run_checks() -> List[Check]:
    """Выполняет все проверки; упавшая проверка не роняет программу.

    Основные проверки — список CHECKS выше; проверки мышления этапа 11
    (опечатки в уроках) живут в checks_think.py, проверки самопознания
    этапа 95 (ступень R9) — в checks_self.py (лимит 500 строк)
    и подключаются здесь по одной строке.
    """
    results = []
    for one in CHECKS:
        try:
            results.append(one())
        except Exception as error:
            results.append(Check(one.__name__, False, "исключение: {!r}".format(error)))
    from .checks_think import run_extra_checks

    results += run_extra_checks()
    # Этап 95 (ступень R9: «самопроверка покрывает новую ступень»):
    # проверки самопознания — карта незнания и ценность пробела —
    # тоже встроены в программу (команда «статус» видит умение
    # «знать, чего не знаю», а не только ранние этапы).
    from .checks_self import run_self_checks

    results += run_self_checks()
    from .checks_stream import run_self_checks as run_stream_checks  # 475: Поток

    results += run_stream_checks()
    return results


def summary(checks: List[Check]) -> str:
    """Итог одной строкой, например «4/4 пройдено»."""
    ok_count = sum(1 for one in checks if one.ok)
    return "{}/{} пройдено".format(ok_count, len(checks))
