#!/usr/bin/env python3
"""Быстрая проверка всего репозитория (пара секунд).

Это инструмент мастерской ИИ (папка tools/), не часть программы.
Запуск из корня репозитория:  python tools/selfcheck.py
Выходной код 0 — всё хорошо, 1 — есть проблемы. Эту же проверку
запускает CI на GitHub (вкладка Actions).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PASS = []
FAIL = []


def expect(name: str, condition: bool, detail: str = "") -> None:
    """Регистрирует одну проверку и печатает строку [ OK ] / [FAIL]."""
    mark = "[ OK ]" if condition else "[FAIL]"
    line = mark + " " + name
    if detail:
        line += " — " + detail
    print(line)
    (PASS if condition else FAIL).append(name)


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
    run = _run_program("статус\nвыход\n")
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


def mind_reply(state, phrase: str) -> str:
    """Ответ мышления на фразу (уроки + рефлексы), минуя реестр команд."""
    from agi.core import mind

    return mind.think(phrase, state)


def check_learning_persist_e2e() -> None:
    """Сквозная проверка: урок переживает перезапуск программы."""
    first = _run_program("научи эхо = я тебя слышу\nвыход\n")
    expect("обучение: программа выучила урок",
           first.returncode == 0 and "Выучил" in first.stdout,
           first.stderr.strip()[:200])
    second = _run_program("ЭХО!!!\nвыход\n")
    expect("обучение: урок пережил перезапуск",
           "я тебя слышу" in second.stdout,
           second.stdout[-200:])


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


def check_journal_e2e() -> None:
    """Сквозная проверка: журнал пишется на диск и переживает перезапуск."""
    from agi.system import paths

    first = _run_program("привет\nдневник\nвыход\n")
    expect("самонаблюдение: «дневник» в живом запуске",
           first.returncode == 0 and "Дневник сессии" in first.stdout,
           first.stderr.strip()[:200])
    journal_file = Path(paths.journal_path())
    text = journal_file.read_text(encoding="utf-8") if journal_file.exists() else ""
    expect("самонаблюдение: файл журнала создан",
           "П: привет" in text and "А:" in text, text[:200])
    expect("самонаблюдение: строка-разделитель сессии на месте",
           "=== сессия" in text, text[:100])
    second = _run_program("дневник\nвыход\n")
    expect("самонаблюдение: журнал пережил перезапуск",
           "П: привет" in second.stdout, second.stdout[-200:])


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


def check_goals_e2e() -> None:
    """Сквозная проверка: цели переживают перезапуск, напоминание в баннере."""
    first = _run_program("цель добавь позвонить маме\nвыход\n")
    expect("цели: программа добавила цель",
           first.returncode == 0 and "Цель добавлена" in first.stdout,
           first.stderr.strip()[:200])
    second = _run_program("цели\nвыход\n")
    expect("цели: цель пережила перезапуск",
           "позвонить маме" in second.stdout, second.stdout[-200:])
    expect("цели: незавершённая цель видна в баннере",
           "незавершённых целей" in second.stdout.lower(), second.stdout[:200])
    third = _run_program("цель готово 1\nвыход\n")
    expect("цели: цель можно отметить во втором запуске",
           "выполнена" in third.stdout, third.stdout[-200:])
    fourth = _run_program("выход\n")
    expect("цели: выполненная цель не напоминает о себе",
           "незавершённых целей" not in fourth.stdout.lower(), fourth.stdout[:200])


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


def check_scripts_e2e() -> None:
    """Сквозная проверка: правило переживает перезапуск программы."""
    first = _run_program("когда дождь = беру зонт\nвыход\n")
    expect("правила: программа запомнила правило",
           first.returncode == 0 and "Правило запомнено" in first.stdout,
           first.stderr.strip()[:200])
    second = _run_program("на улице дождь\nвыход\n")
    expect("правила: правило пережило перезапуск",
           "беру зонт" in second.stdout, second.stdout[-200:])


def check_recall_e2e() -> None:
    """Сквозная проверка: факт отвечает на вопрос в следующем запуске."""
    first = _run_program("запомни москва = столица России\nвыход\n")
    expect("факты: программа сохранила факт",
           first.returncode == 0 and "Запомнено" in first.stdout,
           first.stderr.strip()[:200])
    second = _run_program("что такое москва?\nвыход\n")
    expect("факты: факт отвечает на вопрос в свободной речи",
           "столица России" in second.stdout, second.stdout[-200:])


def check_why_e2e() -> None:
    """Сквозная проверка: «почему» объясняет источник последнего ответа."""
    first = _run_program("привет\nпочему\nвыход\n")
    expect("почему: объясняет источник ответа",
           first.returncode == 0 and "рефлекс" in first.stdout,
           first.stderr.strip()[:200])
    expect("почему: называет уверенность",
           "Уверенность" in first.stdout, first.stdout[-200:])
    second = _run_program("почему\nвыход\n")
    expect("почему: без ответов — честно говорит",
           "ещё не было" in second.stdout, second.stdout[-200:])


def check_chains_unit() -> None:
    """Цепочки (этап 9): модульная проверка кирпичиков core/chain.py."""
    from agi.core import chain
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


def check_chains_e2e() -> None:
    """Сквозная проверка: цепочка фактов переживает перезапуск и отвечает."""
    first = _run_program("запомни москва = столица России\n"
                         "запомни столица = главный город\nвыход\n")
    expect("цепочки: программа сохранила оба факта",
           first.returncode == 0 and first.stdout.count("Запомнено") == 2,
           first.stderr.strip()[:200])
    second = _run_program("что такое москва\nпочему\nвыход\n")
    expect("цепочки: ответ идёт по цепочке после перезапуска",
           "столица России" in second.stdout and "по цепочке" in second.stdout,
           second.stdout[-300:])
    expect("цепочки: «почему» объясняет цепочку",
           "по цепочке" in second.stdout, second.stdout[-300:])


def check_composite_e2e() -> None:
    """Сквозная проверка: составной вопрос из двух частей."""
    first = _run_program("запомни москва = столица России\n"
                         "запомни париж = столица Франции\nвыход\n")
    expect("составные: программа сохранила оба факта",
           first.returncode == 0 and first.stdout.count("Запомнено") == 2,
           first.stderr.strip()[:200])
    second = _run_program("что такое москва и что такое париж\nвыход\n")
    expect("составные: обе части получают ответ",
           "столица России" in second.stdout and "столица Франции" in second.stdout,
           second.stdout[-300:])
    third = _run_program("что такое москва и что такое абориген\nвыход\n")
    expect("составные: часть без факта — честное «нечего сказать»",
           "столица России" in third.stdout and "нечего сказать" in third.stdout,
           third.stdout[-300:])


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


def _run_program(stdin_text: str):
    """Запускает «python -m agi», подаёт текст на вход, ждёт окончания."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "agi"],
        input=stdin_text,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(ROOT),
        env=env,
        timeout=30,
    )


def check_e2e() -> None:
    """Сквозной запуск: программа стартует, отвечает и завершается без ошибок."""
    first = _run_program("выход\n")
    expect("сквозной: старт и чистое завершение", first.returncode == 0,
           first.stderr.strip()[:200])
    expect("сквозной: печатает прощание", "До встречи" in first.stdout)
    second = _run_program("привет\nкто\nвыход\n")
    expect("сквозной: баннер на месте", "Агни" in second.stdout and "универсальный" in second.stdout)
    expect("сквозной: рассказ о себе", "Что я уже умею" in second.stdout)


def check_persist_e2e() -> None:
    """Сквозная проверка: факт живёт между запусками программы."""
    first = _run_program("запомни проверка_запуска = ок\nвыход\n")
    expect("хранение: программа сохранила факт",
           first.returncode == 0 and "Запомнено" in first.stdout,
           first.stderr.strip()[:200])
    second = _run_program("вспомни проверка_запуска\nвыход\n")
    expect("хранение: факт пережил перезапуск",
           "проверка_запуска = ок" in second.stdout)


def _isolated_data_dir() -> str:
    """Временная папка данных, чтобы проверка не трогала данные пользователя.

    Переменная AGI_DATA направляет туда и программу, и её проверки
    (см. agi/system/paths.py).
    """
    folder = tempfile.mkdtemp(prefix="agi_selfcheck_")
    os.environ["AGI_DATA"] = folder
    return folder


def main() -> int:
    """Запускает все группы проверок и печатает итог."""
    print("Проверка репозитория: " + str(ROOT) + "\n")
    data_folder = _isolated_data_dir()
    check_core()
    check_console()
    check_interface()
    check_mind()
    check_learning()
    check_storage()
    check_entry()
    check_e2e()
    check_persist_e2e()
    check_learning_persist_e2e()
    check_journal_commands()
    check_journal_e2e()
    check_goals_commands()
    check_goals_e2e()
    check_scripts_commands()
    check_scripts_e2e()
    check_recall_e2e()
    check_why_e2e()
    check_chains_unit()
    check_chains_e2e()
    check_composite_e2e()
    shutil.rmtree(data_folder, ignore_errors=True)
    total = len(PASS) + len(FAIL)
    print("\nИтог: {}/{} проверок пройдено.".format(len(PASS), total))
    if FAIL:
        print("Проблемы: " + ", ".join(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
