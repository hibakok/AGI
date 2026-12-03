#!/usr/bin/env python3
"""Быстрая проверка всего репозитория (пара секунд).

Это инструмент мастерской ИИ (папка tools/), не часть программы.
Запуск из корня репозитория:  python tools/selfcheck.py
Выходной код 0 — всё хорошо, 1 — есть проблемы. Эту же проверку
запускает CI на GitHub (вкладка Actions).

Здесь живут модульные и командные проверки (без запуска программы);
сквозные проверки — в tools/e2e.py, общие кирпичики — в tools/checklib.py.
"""
from __future__ import annotations

import importlib
import shutil
import sys
from pathlib import Path

from checklib import FAIL, PASS, ROOT, expect, isolated_data_dir, mind_reply, run_program
import e2e
import stage14_check
import stage_check

# Модули проверок этапов 15+ (tools/stage<N>_check.py) — каждый открывает
# свои проверки одной функцией run_all(). Новый этап добавляется одной
# строкой в этот список (прецедент — реестр команд в console/commands.py),
# поэтому selfcheck.py не растёт с числом этапов (лимит 500 строк).
STAGE_MODULES = (
    "stage15_check", "stage16_check", "stage17_check", "stage18_check",
    "stage19_check", "stage20_check", "stage21_check", "stage22_check",
    "stage23_check", "stage24_check", "stage25_check", "stage26_check",
    "stage27_check", "stage28_check", "stage29_check", "stage30_check",
    "stage31_check", "stage32_check", "stage33_check", "stage34_check",
    "stage35_check", "stage36_check", "stage37_check", "stage38_check",
    "stage39_check", "stage40_check", "stage41_check", "stage42_check",
    "stage43_check", "stage44_check", "stage45_check", "stage46_check",
    "stage47_check", "stage48_check", "stage49_check", "stage50_check",
    "stage51_check", "stage52_check", "stage53_check", "stage54_check",
    "stage55_check", "stage56_check", "stage57_check", "stage61_check", "stage62_check",
    "stage63_check", "stage64_check", "stage65_check", "stage66_check",
)


def run_stage_checks() -> None:
    """Запускает проверки всех модулей этапов из STAGE_MODULES."""
    for name in STAGE_MODULES:
        importlib.import_module(name).run_all()


def check_core() -> None:
    """Ядро: встроенная самопроверка программы (та же, что в «статус»)."""
    from agi.core import selfcheck

    for one in selfcheck.run_checks():
        expect("ядро: " + one.name, one.ok, one.detail)


def check_console() -> None:
    """Консоль: реестр команд и работа с памятью через команды."""
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("консоль: реестр команд не пуст", len(commands.COMMANDS) > 0)
    expect("консоль: у каждой команды есть описание",
           all(command.description for command in commands.COMMANDS))
    expect("консоль: справка перечисляет все команды",
           all(command.names[0] in commands.help_text() for command in commands.COMMANDS))
    expect("консоль: неизвестное слово — не команда",
           commands.try_handle("абракадабра", state) is None)
    expect("консоль: «выход» даёт сигнал завершения",
           commands.try_handle("выход", state) is commands.EXIT_REPLY)
    commands.try_handle("запомни город = Москва", state)
    expect("консоль: «запомни» сохраняет факт",
           state.memory.get_fact("город") == "Москва")
    recall = commands.try_handle("вспомни город", state)
    expect("консоль: «вспомни» возвращает факт", recall == "город = Москва.", str(recall))
    forget = commands.try_handle("забудь город", state)
    expect("консоль: «забудь» удаляет факт",
           "удалён" in forget and state.memory.get_fact("город") is None, str(forget))


def check_interface() -> None:
    """Интерфейс (этап 6): цветовые пометки статусов и справка по темам."""
    from agi.console import commands, ui
    from agi.core.state import AppState
    from agi.system import paths

    state = AppState(ram=True)
    expect("интерфейс: пометки статуса убираются из текста",
           ui.plain("+ успех\n! проблема\nбез пометки") == "успех\nпроблема\nбез пометки")
    expect("интерфейс: текст без пометок не меняется",
           ui.plain("просто строка") == "просто строка")
    expect("интерфейс: приглашение ввода на месте",
           ui.user_prompt().startswith("Вы>"))
    status = commands.try_handle("статус", state)
    marked = any(line.startswith("+ ") or line.startswith("! ")
                 for line in status.splitlines())
    expect("интерфейс: «статус» помечен цветом", marked, str(status)[:120])
    expect("интерфейс: чистый статус содержит самопроверку",
           "самопроверка" in ui.plain(status))
    expect("интерфейс: у каждой команды есть группа",
           all(command.group in commands.GROUP_ORDER for command in commands.COMMANDS))
    expect("интерфейс: каждая группа непуста",
           all(any(command.group == group for command in commands.COMMANDS)
               for group in commands.GROUP_ORDER))
    full = commands.help_text()
    expect("интерфейс: полная справка перечисляет все команды",
           all(command.names[0] in full for command in commands.COMMANDS))
    memory_help = commands.help_text("память")
    expect("интерфейс: тема показывает свои команды",
           "запомни" in memory_help and "вспомни" in memory_help)
    expect("интерфейс: тема не показывает чужие команды",
           "отмени" not in memory_help and "дневник" not in memory_help)
    unknown = commands.help_text("нетакая")
    expect("интерфейс: незнакомая тема называет доступные",
           "Память" in unknown and "Диалог" in unknown)
    expect("интерфейс: «помощь память» работает через реестр",
           "запомни" in commands.try_handle("помощь память", state))
    # Сквозной запуск: статус на экране, а журнал — без цветовых пометок.
    run = run_program("статус\nвыход\n")
    journal_file = Path(paths.journal_path())
    journal_text = journal_file.read_text(encoding="utf-8") if journal_file.exists() else ""
    expect("интерфейс: живой запуск отвечает статусом",
           run.returncode == 0 and "самопроверка" in run.stdout,
           run.stderr.strip()[:200])
    expect("интерфейс: пометки не попадают в журнал",
           "самопроверка" in journal_text and "+ самопроверка" not in journal_text,
           journal_text[:200])


def check_mind() -> None:
    """Мышление: рефлексы и запасной ответ."""
    from agi.core import identity, mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("мышление: узнаёт приветствие", identity.NAME in mind.think("Привет!!!", state))
    expect("мышление: отвечает на незнакомое", "помощь" in mind.think("ыыы 123", state))
    expect("мышление: пустой ввод не ломает", mind.think("", state) != "")


def check_learning() -> None:
    """Обучение: уроки учатся, применяются и забываются (через команды)."""
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("обучение: уроков изначально нет", state.lessons.count() == 0)
    commands.try_handle("научи проверка фраза = проверка ответ", state)
    expect("обучение: «научи» сохраняет урок",
           state.lessons.lookup("проверка фраза") == "проверка ответ")
    reply = mind_reply(state, "Проверка, фраза!!!")
    expect("обучение: выученный ответ выдаётся на ту же фразу",
           reply == "проверка ответ", str(reply))
    listing = commands.try_handle("уроки", state)
    expect("обучение: «уроки» показывает урок",
           "проверка фраза" in listing, str(listing))
    unlearned = commands.try_handle("разучи проверка фраза", state)
    expect("обучение: «разучи» удаляет урок",
           "забыт" in unlearned and state.lessons.lookup("проверка фраза") is None,
           str(unlearned))


def check_synonyms_commands() -> None:
    """Синонимы (этап 9): создание, список, удаление — через команды."""
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("синонимы: изначально пусты",
           "Синонимов нет" in commands.try_handle("синонимы", state))
    added = commands.try_handle("синоним столица = главный город", state)
    expect("синонимы: «синоним» создаёт пару",
           "Синонимы запомнены" in added and "в обе стороны" in added, str(added))
    expect("синонимы: «синоним» без «=» подсказывает формат",
           "Формат" in commands.try_handle("синоним столица", state))
    expect("синонимы: пустая пара отклоняется",
           "не должны быть пустыми" in commands.try_handle("синоним = ", state))
    expect("синонимы: повторная пара не дублируется",
           commands.try_handle("синоним столица = главный город", state)
           and state.synonyms.count() == 1)
    state.memory.set_fact("столица", "главный город")
    reply = mind_reply(state, "Что такое главный город?")
    expect("синонимы: вопрос со синонимом находит факт",
           "столица = главный город" in reply and "синоним" in reply, str(reply))
    listing = commands.try_handle("синонимы", state)
    expect("синонимы: «синонимы» показывает пару",
           "столица = главный город" in listing, str(listing))
    removed = commands.try_handle("несиноним столица", state)
    expect("синонимы: «несиноним» удаляет пару",
           "удалены" in removed and state.synonyms.count() == 0, str(removed))
    # Этап 10 (обратные цепочки) изменил поведение: слово «главный город»
    # встречается в значении факта, поэтому вопрос теперь получает ответ
    # по обратной цепочке. Смысл проверки прежний: без пары ответ идёт
    # НЕ через синоним (слова «синоним» в ответе нет).
    after = mind_reply(state, "что такое главный город")
    expect("синонимы: без пары ответ идёт не через синоним",
           "синоним" not in after and "столица = главный город" in after, str(after))


def check_transitive_commands() -> None:
    """Транзитивные синонимы (этап 10): цепочка пар ведёт к факту — через команды."""
    from agi.console import commands
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    commands.try_handle("запомни столица = главный город", state)
    commands.try_handle("синоним столица = град", state)
    commands.try_handle("синоним град = сити", state)
    reply = mind_reply(state, "Что такое сити?")
    expect("транзитивные: дальний синоним ведёт вопрос к факту",
           "столица = главный город" in reply and "синоним" in reply, str(reply))
    reply, reason, _ = mind.think_with_source("что такое сити", state)
    expect("транзитивные: «почему» честно называет синоним",
           "через синоним" in reason, str(reason))
    removed = commands.try_handle("несиноним град", state)
    expect("транзитивные: размыкание цепочки удаляет дальний путь",
           "удалены" in removed and "помощь" in mind_reply(state, "что такое сити"),
           str(removed))


def check_reverse_commands() -> None:
    """Обратные цепочки (этап 10): слово вопроса ищется в чужих значениях."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("столица", "главный город")
    # Целое значение — вопрос по ролям (этап 64, R4), часть значения —
    # слово ищется в значениях (обратная цепочка, этап 10 жив).
    reply = mind_reply(state, "что такое главный город")
    expect("обратные: целое значение — вопрос по ролям",
           "понял как вопрос про значение" in reply and "столица = главный город" in reply, str(reply))
    reply = mind_reply(state, "что такое россии")
    expect("обратные: часть значения — слово ищется в значениях",
           "Прямого факта" in reply and "москва = столица россии" in reply, str(reply))
    reply, reason, _ = mind.think_with_source("что такое столица", state)
    expect("обратные: прямой факт дописывает ссылки вверх",
           "На «столица» ссылаются" in reply and "москва = столица россии" in reply,
           str(reply)[:200])
    expect("обратные: «почему» объясняет ссылки вверх",
           "ссылаются" in reason, str(reason))
    # Урок главнее: «почему» честно называет и обратный факт проигравшим.
    conflicted = AppState(ram=True)
    conflicted.memory.set_fact("столица", "главный город")
    conflicted.lessons.teach("главный город", "по-урочному")
    reply, reason, _ = mind.think_with_source("главный город", conflicted)
    expect("обратные: конфликт с уроком поясняет обратную цепочку",
           reply == "по-урочному" and "обратной цепочке" in reason, str(reason))


def check_conflicts_commands() -> None:
    """Конфликты источников (этап 9): выбор объясняется в «почему»."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.lessons.teach("погода", "по-урочному")
    state.scripts.add("погода", "по-правилу")
    state.memory.set_fact("погода", "по-факту")
    reply, reason, _ = mind.think_with_source("погода", state)
    expect("конфликты: урок побеждает правило и факт",
           reply == "по-урочному", str(reply))
    expect("конфликты: «почему» называет проигравших",
           "правило" in reason and "факт" in reason, str(reason))
    expect("конфликты: «почему» объясняет, кто главнее",
           "уроки главнее правил и фактов" in reason, str(reason))
    # Правило главнее факта, когда урока нет.
    state.lessons.forget("погода")
    reply, reason, _ = mind.think_with_source("погода", state)
    expect("конфликты: без урока побеждает правило",
           reply == "по-правилу", str(reply))
    expect("конфликты: факт назван проигравшим",
           "правила главнее фактов" in reason, str(reason))
    # Урок перекрывает и рефлекс: «пока» — врождённое прощание.
    reflex_state = AppState(ram=True)
    reflex_state.lessons.teach("пока", "по-урочному")
    reply, reason, _ = mind.think_with_source("пока", reflex_state)
    expect("конфликты: урок перекрывает рефлекс",
           reply == "по-урочному" and "рефлекс" in reason, str(reason))


def check_journal_commands() -> None:
    """Самонаблюдение: команда «дневник» и счётчики через реестр команд."""
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Журнал в ОЗУ, как в настоящей сессии: реплики писал бы цикл диалога.
    state.journal.start_session()
    state.journal.write_user("привет")
    state.journal.write_agent(mind_reply(state, "привет"))
    state.counters.bump("фразы")
    diary = commands.try_handle("дневник", state)
    expect("самонаблюдение: «дневник» отвечает",
           bool(diary) and "Дневник сессии" in diary, str(diary)[:120])
    expect("самонаблюдение: «дневник» показывает реплики",
           bool(diary) and "П: привет" in diary, str(diary)[:200])
    status = commands.try_handle("статус", state)
    expect("самонаблюдение: «статус» показывает счётчики",
           bool(status) and "ответов" in status and "фраз" in status, str(status)[:200])


def check_goals_commands() -> None:
    """Цели: добавление, список, отметка — через команды консоли."""
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("цели: список изначально пуст",
           "Целей нет" in commands.try_handle("цели", state))
    added = commands.try_handle("цель добавь выучить стих", state)
    expect("цели: «цель добавь» добавляет цель",
           "Цель добавлена: №1" in added, str(added))
    commands.try_handle("цель добавь полить цветы", state)
    listing = commands.try_handle("цели", state)
    expect("цели: «цели» показывает обе цели",
           "выучить стих" in listing and "полить цветы" in listing, str(listing)[:200])
    expect("цели: открытые цели видны в списке",
           "[ ]" in listing and "Незавершённых: 2" in listing, str(listing)[:200])
    done = commands.try_handle("цель готово 1", state)
    expect("цели: «цель готово N» отмечает цель",
           "выполнена" in done and "выучить стих" in done, str(done))
    expect("цели: отметка видна в списке", "[x]" in commands.try_handle("цели", state))
    expect("цели: «статус» показывает цели",
           "целей в списке" in commands.try_handle("статус", state))
    expect("цели: несуществующий номер отклоняется",
           "нет" in commands.try_handle("цель готово 99", state))
    expect("цели: пустая цель отклоняется",
           "Формат" in commands.try_handle("цель добавь", state))


def check_scripts_commands() -> None:
    """Правила: создание, срабатывание, список, отмена — через команды."""
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("правила: изначально пусты",
           "Правил нет" in commands.try_handle("правила", state))
    added = commands.try_handle("когда погода = беру зонт", state)
    expect("правила: «когда» создаёт правило",
           "Правило запомнено" in added, str(added))
    expect("правила: «когда» без «=» подсказывает формат",
           "Формат" in commands.try_handle("когда погода", state))
    expect("правила: пустое правило отклоняется",
           "не должны быть пустыми" in commands.try_handle("когда = ответ", state))
    reply = mind_reply(state, "Какая сегодня погода?")
    expect("правила: правило отвечает в свободной речи",
           reply == "беру зонт", str(reply))
    listing = commands.try_handle("правила", state)
    expect("правила: «правила» показывает правило",
           "погода" in listing and "беру зонт" in listing, str(listing)[:200])
    canceled = commands.try_handle("отмени погода", state)
    expect("правила: «отмени» удаляет правило",
           "отменено" in canceled and state.scripts.count() == 0, str(canceled))
    expect("правила: после отмены правило молчит",
           mind_reply(state, "какая погода") != "беру зонт")


def check_chains_unit() -> None:
    """Цепочки (этап 9): модульная проверка кирпичиков core/chain.py."""
    from agi.core import chain, mind
    from agi.core.memory import Memory
    from agi.core.state import AppState

    memory = Memory()
    memory.set_fact("москва", "столица россии")
    memory.set_fact("столица", "главный город")
    expect("цепочки: прямое продолжение находится",
           chain.follow(memory, "москва") == ["столица = главный город"])
    expect("цепочки: без ссылок — пусто",
           chain.follow(memory, "париж") == [])
    expect("цепочки: describe даёт факт и продолжения",
           chain.describe(memory, "москва") == ("столица россии", ["столица = главный город"]))
    looped = Memory()
    looped.set_fact("а", "б")
    looped.set_fact("б", "а")
    expect("цепочки: цикл не зацикливается",
           chain.follow(looped, "а") in ([], ["б = а"]))
    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("столица", "главный город")
    reply = mind_reply(state, "что такое москва")
    expect("цепочки: ответ дописывает продолжение",
           "столица россии" in reply and "по цепочке" in reply, str(reply)[:200])
    # Уверенность по длине цепочки (этап 10): одна ссылка — «скорее уверен»,
    # две — «не уверен», прямой факт без ссылок — «уверен».
    _, reason, confidence = mind.think_with_source("что такое москва", state)
    expect("цепочки: одна ссылка — «скорее уверен»",
           confidence == "скорее уверен" and "+1 по цепочке" in reason, str(reason))
    state.memory.set_fact("город", "населённый пункт")
    expect("цепочки: две ссылки — «не уверен»",
           mind.think_with_source("что такое москва", state)[2] == "не уверен")
    expect("цепочки: прямой факт без ссылок — «уверен»",
           mind.think_with_source("что такое город", state)[2] == "уверен")


def check_entry() -> None:
    """Точка входа: start.py импортируется без ошибок."""
    import start  # noqa: F401 — достаточно, что импорт проходит

    expect("вход: start.py импортируется", True)


def check_storage() -> None:
    """Хранение: словарь ↔ файл JSON, устойчивость к неприятностям."""
    from agi.core import storage
    from agi.core.memory import Memory
    from agi.system import paths

    path = Path(paths.data_dir()) / "unit.json"
    expect("хранение: нет файла — память пуста", storage.load_facts(path) == {})
    expect("хранение: сохранение проходит",
           storage.save_facts(path, {"город": "Москва"}))
    expect("хранение: загрузка возвращает факты",
           storage.load_facts(path) == {"город": "Москва"})
    path.write_text("{битый json", encoding="utf-8")
    expect("хранение: битый JSON — память пуста", storage.load_facts(path) == {})
    path.write_text("[1, 2, 3]", encoding="utf-8")
    expect("хранение: не словарь — память пуста", storage.load_facts(path) == {})
    path.write_text('{"город": 5, "имя": "Агни"}', encoding="utf-8")
    expect("хранение: не-строки отброшены",
           storage.load_facts(path) == {"имя": "Агни"})
    first = Memory(path=path)
    first.set_fact("приветствие", "салют")
    second = Memory(path=path)
    expect("хранение: новая память читает сохранённое",
           second.get_fact("приветствие") == "салют")


def main() -> int:
    """Запускает все группы проверок и печатает итог."""
    print("Проверка репозитория: " + str(ROOT) + "\n")
    data_folder = isolated_data_dir()
    check_core()
    check_console()
    check_interface()
    check_mind()
    check_learning()
    check_storage()
    check_entry()
    e2e.check_e2e()
    e2e.check_persist_e2e()
    e2e.check_learning_persist_e2e()
    check_synonyms_commands()
    e2e.check_synonyms_e2e()
    check_transitive_commands()
    e2e.check_transitive_e2e()
    check_reverse_commands()
    e2e.check_reverse_e2e()
    check_conflicts_commands()
    e2e.check_conflicts_e2e()
    check_journal_commands()
    e2e.check_journal_e2e()
    check_goals_commands()
    e2e.check_goals_e2e()
    check_scripts_commands()
    e2e.check_scripts_e2e()
    e2e.check_recall_e2e()
    e2e.check_why_e2e()
    check_chains_unit()
    e2e.check_chains_e2e()
    stage_check.check_paths_unit()
    e2e.check_paths_e2e()
    stage_check.check_noanswer_counter()
    stage_check.check_gaps_commands()
    e2e.check_gaps_e2e()
    e2e.check_hint_e2e()
    stage_check.check_gap_groups()
    e2e.check_similar_e2e()
    e2e.check_composite_e2e()
    stage_check.check_fuzzy_lessons()
    e2e.check_fuzzy_e2e()
    stage_check.check_known_words_commands()
    e2e.check_known_words_e2e()
    stage_check.check_knowledge_closes_zones()
    e2e.check_zone_close_e2e()
    stage_check.check_zone_details()
    e2e.check_hygiene_e2e()
    stage14_check.check_zones_filter()
    e2e.check_filter_e2e()
    stage14_check.check_zone_rule_hint()
    stage14_check.check_zones_progress()
    # Этапы 15+ — модули из списка STAGE_MODULES: каждый открывается
    # своей run_all() (гигиена этапа 25 — эскиз ROADMAP исполнен).
    run_stage_checks()
    shutil.rmtree(data_folder, ignore_errors=True)
    total = len(PASS) + len(FAIL)
    print("\nИтог: {}/{} проверок пройдено.".format(len(PASS), total))
    if FAIL:
        print("Проблемы: " + ", ".join(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
