# -*- coding: utf-8 -*-
"""Проверки этапа 72 (структурный файл как опыт: ступень R6 — шаг 2а).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage71_check.py. Способность этапа — шаг 2а ступени R6 «Любые
файлы как опыт»: JSON-файл, положенный в папку опыта (data/опыт) без
всякой команды, сам становится опытом — вложенность «имя — значение»
даёт определения без ключевых слов. Проверяются: разбор значений
(_stringify — строки, числа, списки, null), вложенность (_walk —
ключ родителя уточняет субъект, глубина честна), потолок определений,
чтение из папки опыта (filefeed.read_new — тексты, таблицы и JSON
в одной встрече), источник «из файла «имя.json»» в ответе и «почему»,
приоритет факта команды, спор, битый JSON, «статус», сквозной живой
запуск с перезапуском (сценарий ступени). Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, run_program

# Словарь сценария: имена — субъекты, значения — определения.
DICT_JSON = json.dumps({
    "москва": "столица россии",
    "париж": "столица франции",
}, ensure_ascii=False)

# Вложенность: ключ родителя уточняет предмет определения.
NESTED_JSON = json.dumps({
    "россия": {"столица": "москва", "площадь": "17 миллионов км²"},
}, ensure_ascii=False)

# Список в значении — то же значение, что в речи («города = москва париж»).
LIST_JSON = json.dumps({"города": ["москва", "париж", "берлин"]},
                       ensure_ascii=False)


def _folder() -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage72_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


def _write(folder: Path, name: str, text: str) -> None:
    """Кладёт файл в папку опыта (без всякой команды — как пользователь)."""
    (folder / "опыт" / name).write_text(text, encoding="utf-8")


def _think(phrase, state):
    """Ответ мышления с причиной и уверенностью (тонкая обёртка)."""
    from agi.core import mind

    return mind.think_with_source(phrase, state)


def check_stringify() -> None:
    """Разбор значений: строки, числа, списки, null — честность."""
    from agi.core import jsonfeed

    expect("значения: строка берётся как есть",
           jsonfeed._stringify("столица россии ") == "столица россии", "")
    expect("значения: пробелы по краям убраны",
           jsonfeed._stringify("  москва  ") == "москва", "")
    expect("значения: число становится текстом",
           jsonfeed._stringify(18123) == "18123", "")
    expect("значения: дробное число тоже",
           jsonfeed._stringify(1.5) == "1.5", "")
    expect("значения: логическое — да/нет",
           jsonfeed._stringify(True) == "да"
           and jsonfeed._stringify(False) == "нет", "")
    expect("значения: список склеивается как в речи",
           jsonfeed._stringify(["москва", "париж", "берлин"])
           == "москва париж берлин", "")
    expect("значения: null — не знание",
           jsonfeed._stringify(None) is None, "")
    expect("значения: пустая строка — не знание",
           jsonfeed._stringify("   ") is None, "")
    expect("значения: пустой список — не знание",
           jsonfeed._stringify([]) is None, "")
    expect("значения: словарь значением не бывает",
           jsonfeed._stringify({"а": 1}) is None, "")


def check_statements() -> None:
    """Определения из JSON: словарь — родитель, вложенность — уточнение."""
    from agi.core import jsonfeed

    found = jsonfeed.parse(DICT_JSON)
    pairs = {(x, y) for x, y, _why in found}
    expect("словарь: прямые пары выучены",
           ("москва", "столица россии") in pairs
           and ("париж", "столица франции") in pairs, str(sorted(pairs)))
    # Вложенность: путь от ключа вверх — уточнение субъекта
    # (головное слово + родители, как «столица россии» в речи).
    found = jsonfeed.parse(NESTED_JSON)
    pairs = {(x, y) for x, y, _why in found}
    expect("вложенность: субъект уточнён родителем",
           ("столица россия", "москва") in pairs
           and ("площадь россия", "17 миллионов км²") in pairs,
           str(sorted(pairs)))
    # Список в значении: значение — как в речи.
    found = jsonfeed.parse(LIST_JSON)
    pairs = {(x, y) for x, y, _why in found}
    expect("список: значение склеено как в речи",
           ("города", "москва париж берлин") in pairs, str(sorted(pairs)))
    # Глубина три уровня: путь копится честно (головное слово + все родители).
    deep = json.dumps({"земля": {"европа": {"франция": "париж"}}},
                      ensure_ascii=False)
    found = jsonfeed.parse(deep)
    pairs = {(x, y) for x, y, _why in found}
    expect("глубина: три уровня — полный путь субъекта",
           ("франция европа земля", "париж") in pairs, str(sorted(pairs)))
    # Верхний список — не словарь: имён нет, определений нет.
    expect("граница: список верхнего уровня — пусто",
           jsonfeed.parse('["москва", "париж"]') == [], "")
    expect("граница: число верхнего уровня — пусто",
           jsonfeed.parse("42") == [], "")
    expect("граница: пустой объект — пусто",
           jsonfeed.parse("{}") == [], "")
    # null и пустые значения — не знание.
    expect("граница: null — не определение",
           jsonfeed.parse('{"москва": null}') == [], "")
    expect("граница: пустая строка — не определение",
           jsonfeed.parse('{"москва": ""}') == [], "")
    # Битый JSON — None (неопыт, прочитанным не помечается).
    expect("граница: битый JSON — None",
           jsonfeed.parse('{"москва": ') is None, "")
    # Пустой ключ — не предмет.
    expect("граница: пустой ключ пропущен",
           jsonfeed.parse('{"": "москва"}') == [], "")


def check_cap() -> None:
    """Большой JSON: потолок определений назван честным числом."""
    from agi.core import jsonfeed

    big = {("слово{}".format(index)): "значение{}".format(index)
           for index in range(jsonfeed.MAX_ITEMS + 10)}
    found = jsonfeed.parse(json.dumps(big, ensure_ascii=False))
    expect("потолок: определений не больше MAX_ITEMS",
           len(found) == jsonfeed.MAX_ITEMS, str(len(found)))


def check_reads_from_folder() -> None:
    """JSON читается из папки опыта: знания, отчёт, список прочитанных."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.json", DICT_JSON)
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("чтение: отчёт назван и с именем файла",
               "Папка опыта" in report and "города.json" in report,
               report[:200])
        expect("чтение: выучено 2, без потерь",
               "выучил 2 новых знания" in report, report[:250])
        expect("чтение: JSON помечен прочитанным",
               state.feed.count() == 1, str(state.feed.count()))
        expect("чтение: знание — в памяти с видом файла",
               state.memory.get_fact("москва это столица россии")
               == "столица россии")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_mix_with_others() -> None:
    """Текст, таблица и JSON в одной встрече: все читаются честно."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "а.txt", "Токио — это столица Японии.")
        _write(root, "б.csv", "термин, определение\nрим, столица италии")
        _write(root, "в.json", DICT_JSON)
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("вместе: все три файла в отчёте",
               "а.txt" in report and "б.csv" in report
               and "в.json" in report, report[:300])
        expect("вместе: все помечены прочитанными",
               state.feed.count() == 3, str(state.feed.count()))
        expect("вместе: знания всех источников в памяти",
               state.memory.get_fact("токио это столица японии")
               == "столица японии"
               and state.memory.get_fact("рим это столица италии")
               == "столица италии"
               and state.memory.get_fact("москва это столица россии")
               == "столица россии")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_nested_and_lists_learn() -> None:
    """Вложенность и списки из папки: знания пишутся, список живёт."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "вложенность.json", NESTED_JSON)
        _write(root, "списки.json", LIST_JSON)
        state = AppState(ram=True)
        filefeed.read_new(state)
        expect("вложенность: уточнённый субъект в памяти",
               state.memory.get_fact("столица россия это москва")
               == "москва")
        expect("список: значение-список в памяти тройкой",
               state.memory.get_fact("города это москва париж берлин")
               == "москва париж берлин")
        # Список из JSON кормит вывод по аналогии (этап 33), как любой
        # список речи: научим соседей — Агни сам предложит гипотезу
        # о необученном слове списка.
        state.memory.set_fact("москва это столица россии", "столица россии")
        state.memory.set_fact("париж это столица франции", "столица франции")
        reply = _think("что такое берлин", state)[0]
        expect("список: аналогия видит слова из JSON-списка",
               "столица" in reply and "Вывод по аналогии, не факт" in reply,
               reply[:250])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_changed_reread() -> None:
    """Изменившийся JSON перечитывается: новое — честная новость."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.json", '{"москва": "столица"}')
        state = AppState(ram=True)
        filefeed.read_new(state)
        _write(root, "города.json",
               '{"москва": "столица", "париж": "столица франции"}')
        import time
        time.sleep(0.01)
        second = filefeed.read_new(state)
        expect("перечитка: изменение замечено",
               "города.json" in second, second[:200])
        expect("перечитка: новое знание выучено",
               state.memory.get_fact("париж это столица франции")
               == "столица франции")
        third = filefeed.read_new(state)
        expect("перечитка: не менялась — молчание",
               "города.json" not in third, third[:150])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_answer_source() -> None:
    """Вопрос по JSON: источник и уверенность честны (требование 5)."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.json", DICT_JSON)
        state = AppState(ram=True)
        filefeed.read_new(state)
        reply, reason, confidence = _think("что такое москва", state)
        expect("ответ: источник — из файла с именем",
               "Из файла «города.json»: «москва» — это — «столица россии»."
               in reply, reply[:200])
        expect("ответ: «почему» называет файл",
               reason.startswith("из файла «города.json»"), reason)
        expect("ответ: уверенность понижена (скорее уверен)",
               confidence == "скорее уверен", confidence)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_honesty_order() -> None:
    """Факт команды не перезаписывается JSON; спор не молчит."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "спор.json", '{"кит": "рыба"}')
        state = AppState(ram=True)
        state.memory.set_fact("кит это млекопитающее", "млекопитающее")
        report = filefeed.read_new(state)
        expect("честность: факт команды не перезаписан",
               state.memory.get_fact("кит это млекопитающее")
               == "млекопитающее")
        expect("честность: спор назван в момент чтения",
               "Мои факты спорят" in report, report[:250])
        expect("честность: спорное из JSON всё же выучено",
               "выучил 1 новое знание" in report, report[:250])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_broken_json() -> None:
    """Битый JSON: честная строка, прочитанным НЕ помечается."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "битый.json", '{"москва": ')
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("битый: честная строка с подсказкой",
               "не смог разобрать JSON" in report
               and "битый.json" in report, report[:250])
        expect("битый: прочитанным не помечен",
               state.feed.count() == 0, str(state.feed.count()))
        # Починили — прочитался в ту же встречу при новом опросе.
        _write(root, "битый.json", '{"москва": "столица россии"}')
        import time
        time.sleep(0.01)
        second = filefeed.read_new(state)
        expect("битый: починенный файл читается",
               "выучил 1 новое знание" in second, second[:250])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_speed() -> None:
    """Большой JSON читается мгновенно (ограничение этажа: старт)."""
    import time

    from agi.core import filefeed, jsonfeed
    from agi.core.state import AppState

    root = _folder()
    try:
        big = {("слово{}".format(index)): "значение{}".format(index)
               for index in range(jsonfeed.MAX_ITEMS)}
        _write(root, "большой.json",
               json.dumps(big, ensure_ascii=False))
        state = AppState(ram=True)
        started = time.monotonic()
        report = filefeed.read_new(state)
        spent = time.monotonic() - started
        expect("скорость: {} определений читаются меньше секунды".format(
            jsonfeed.MAX_ITEMS), spent < 1.0, "{:.3f} с".format(spent))
        expect("скорость: отчёт построен",
               "выучил {} новых знаний".format(jsonfeed.MAX_ITEMS) in report,
               report[:150])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_status_and_unknown() -> None:
    """«Статус» считает JSON тем же «из файлов»; чужой формат назван."""
    from agi.console import commands
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.json", DICT_JSON)
        state = AppState(ram=True)
        filefeed.read_new(state)
        reply = commands.try_handle("статус", state)
        expect("статус: JSON считаются «из файлов»",
               "из файлов: 2" in reply, reply[:250])
        _write(root, "фото.webp", "мусор")
        report = filefeed.read_new(state)
        # Этапы 74+75+81: список честных форматов вырос — картинки
        # .bmp/.jpeg/.jpg/.png/.ppm читаются, сообщение называет их
        # (проверка обновлена вместе с сообщением).
        expect("незнакомое: чужой формат честно назван",
               "фото.webp" in report
               and "читаю тексты .txt, таблицы .csv/.tsv, "
               "структуры .json" in report
               and "картинки .bmp/.jpeg/.jpg/.png/.ppm" in report, report[:300])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 72): сценарий R6 живым запуском."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage72e_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(root)
    (root / "опыт").mkdir()
    try:
        (root / "опыт" / "города.json").write_text(DICT_JSON,
                                                   encoding="utf-8")
        live = run_program(
            "что такое москва\n"
            "почему\n"
            "статус\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: баннер отчитался о JSON",
               "Папка опыта" in live.stdout and "города.json" in live.stdout,
               live.stdout[:400])
        expect("сквозная: вопрос отвечает источником «из файла»",
               "Из файла «города.json»" in live.stdout, live.stdout[-600:])
        expect("сквозная: «почему» называет файл",
               "из файла «города.json»" in live.stdout, live.stdout[-400:])
        expect("сквозная: статус считает JSON",
               "из файлов: 2" in live.stdout, live.stdout[-500:])
        # Новая встреча: старый JSON молчит, новый подхвачен сам.
        (root / "опыт" / "вложенность.json").write_text(NESTED_JSON,
                                                        encoding="utf-8")
        again = run_program(
            "что такое столица россии\n"
            "выход\n")
        expect("сквозная: перезапуск чистый",
               again.returncode == 0, again.stderr.strip()[:200])
        banner = again.stdout.split("\nВы>")[0]
        expect("сквозная: новый JSON подхвачен сам",
               "вложенность.json" in banner, banner[:300])
        expect("сквозная: старый JSON не перечитан (молчание)",
               "— «города.json»" not in banner, banner[:300])
        expect("сквозная: вложенное знание отвечает",
               "москва" in again.stdout, again.stdout[-300:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 72 — одной строкой для tools/selfcheck.py."""
    check_stringify()
    check_statements()
    check_cap()
    check_reads_from_folder()
    check_mix_with_others()
    check_nested_and_lists_learn()
    check_changed_reread()
    check_answer_source()
    check_honesty_order()
    check_broken_json()
    check_speed()
    check_status_and_unknown()
    check_e2e()
