# -*- coding: utf-8 -*-
"""Проверки этапа 71 (табличный файл как опыт: ступень R6 — шаг 2).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage70_check.py. Способность этапа — шаг 2 ступени R6 «Любые
файлы как опыт»: таблица (CSV с запятой, TSV с табом), положенная
в папку опыта (data/опыт) без всякой команды, сама становится опытом —
структура (заголовок + строки) даёт определения без ключевых слов.
Проверяются: разбор строк (split_line — кавычки, разделители), стили
таблиц (словарный «термин, определение» и атрибутивный «город,
страна» — мета-заголовки честно запрещают мусорные знания), потолок
строк, чтение из папки опыта (filefeed.read_new — таблицы и тексты
в одной встрече), источник «из файла «имя.csv»» в ответе и «почему»,
приоритет факта команды, спор, «статус», сквозной живой запуск
с перезапуском (сценарий ступени: вопросы по таблице отвечаются
источником, новый файл подхватывается к следующей встрече, старый
молчит). Запускается всё вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, mind_reply, run_program

# Словарная таблица сценария: мета-заголовки «термин, определение» —
# путь «ячейка -> ячейка» разрешён, путь «ячейка -> заголовок»
# запрещён (знания-шума нет).
DICT_TABLE = "термин, определение\nмосква, столица россии\nпариж, столица франции"

# Атрибутивная таблица: имена столбцов — признаки строк («москва —
# это — город»); путь «ячейка -> ячейка» молчит («москва это россия» —
# выдумка, а не знание).
ATTR_TABLE = "город, страна\nмосква, россия\nпариж, франция"


def _folder() -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage71_"))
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


def check_split_line() -> None:
    """Разбор строки таблицы: разделитель, кавычки, пустые ячейки."""
    from agi.core import tabfeed

    expect("разбор: запятая делит ячейки",
           tabfeed.split_line("москва, столица россии", ",")
           == ["москва", "столица россии"],
           str(tabfeed.split_line("москва, столица россии", ",")))
    expect("разбор: таб делит ячейки",
           tabfeed.split_line("москва\tстолица россии", "\t")
           == ["москва", "столица россии"], "")
    expect("разбор: запятая в кавычках — одна ячейка",
           tabfeed.split_line('"а, б", в', ",") == ["а, б", "в"], "")
    expect("разбор: двойная кавычка — честная кавычка",
           tabfeed.split_line('"скажу ""да"""', ",") == ['скажу "да"'], "")
    expect("разбор: пробелы вокруг ячеек убраны",
           tabfeed.split_line(" а , б ", ",") == ["а", "б"], "")
    expect("разбор: пустая ячейка остаётся",
           tabfeed.split_line("а,,б", ",") == ["а", "", "б"], "")
    expect("разбор: пустая строка — одна пустая ячейка",
           tabfeed.split_line("", ",") == [""], "")


def check_dict_style() -> None:
    """Словарная таблица: «термин, определение» -> только прямые пары."""
    from agi.core import tabfeed

    found, rows, mismatched, truncated = tabfeed.absorb_table(
        DICT_TABLE, ",")
    pairs = {(x, y) for x, y, _why in found}
    expect("словарь: прямые пары выучены",
           ("москва", "столица россии") in pairs
           and ("париж", "столица франции") in pairs, str(sorted(pairs)))
    expect("словарь: мусорных знаний нет (термин/определение)",
           ("москва", "термин") not in pairs
           and ("столица россии", "определение") not in pairs, "")
    expect("словарь: 2 строки прочитаны, совпали все",
           rows == 2 and mismatched == 0, "{}, {}".format(rows, mismatched))
    expect("словарь: не обрезан", not truncated, "")


def check_attr_style() -> None:
    """Атрибутивная таблица: столбцы — признаки, пары молчат."""
    from agi.core import tabfeed

    found, rows, _mis, _tr = tabfeed.absorb_table(ATTR_TABLE, ",")
    pairs = {(x, y) for x, y, _why in found}
    expect("атрибуты: ячейка -> заголовок («москва это город»)",
           ("москва", "город") in pairs and ("париж", "город") in pairs,
           str(sorted(pairs)))
    expect("атрибуты: второй столбец тоже признак",
           ("россия", "страна") in pairs and ("франция", "страна") in pairs,
           "")
    expect("атрибуты: выдуманная пара не пишется",
           ("москва", "россия") not in pairs, "")


def check_tsv() -> None:
    """TSV: тот же разбор, разделитель — таб."""
    from agi.core import tabfeed

    found, rows, _mis, _tr = tabfeed.absorb_table(
        "термин\tопределение\nмосква\tстолица россии", "\t")
    pairs = {(x, y) for x, y, _why in found}
    expect("tsv: пары выучены тем же разбором",
           ("москва", "столица россии") in pairs, str(sorted(pairs)))
    expect("tsv: строки посчитаны", rows == 1, str(rows))


def check_quotes_in_file() -> None:
    """Кавычки в файле: ячейка с запятой — честное значение."""
    from agi.core import tabfeed

    found, _rows, _mis, _tr = tabfeed.absorb_table(
        'термин, определение\n"москва, россия", столица', ",")
    pairs = {(x, y) for x, y, _why in found}
    expect("кавычки: составная ячейка — один субъект",
           ("москва, россия", "столица") in pairs, str(sorted(pairs)))


def check_edge_tables() -> None:
    """Граничные таблицы: пустая, одна строка, мусорные строки."""
    from agi.core import tabfeed

    found, rows, _mis, _tr = tabfeed.absorb_table("", ",")
    expect("граница: пустая таблица — ничего", not found and rows == 0, "")
    found, rows, _mis, _tr = tabfeed.absorb_table("   \n \n", ",")
    expect("граница: одни пробелы — ничего", not found and rows == 0, "")
    # Одна строка без заголовка: безымянная пара — определение.
    found, rows, _mis, _tr = tabfeed.absorb_table(
        "москва, столица россии", ",")
    pairs = {(x, y) for x, y, _why in found}
    expect("граница: одна строка — безымянная пара",
           ("москва", "столица россии") in pairs and rows == 1, "")
    # Строка из одной ячейки — не совпала (честное число, не молчание).
    found, rows, mismatched, _tr = tabfeed.absorb_table(
        "термин, определение\nмосква\nпариж, столица франции", ",")
    expect("граница: строка без пары посчитана честно",
           mismatched == 1 and rows == 2,
           "{}, {}".format(rows, mismatched))
    # Заголовок повторяется ячейкой — не знание.
    found, _r, _m, _t = tabfeed.absorb_table(
        "город, страна\nмосква, россия", ",")
    pairs = {(x, y) for x, y, _why in found}
    expect("граница: ячейка == имя столбца — не знание",
           ("город", "город") not in pairs, str(sorted(pairs)))


def check_rows_cap() -> None:
    """Длинная таблица: потолок строк назван честным числом."""
    from agi.core import tabfeed

    content = "термин, определение\n" + "\n".join(
        "слово{}, значение{}".format(index, index)
        for index in range(tabfeed.MAX_ROWS + 10))
    found, rows, _mis, truncated = tabfeed.absorb_table(content, ",")
    expect("потолок: строк читается MAX_ROWS",
           rows == tabfeed.MAX_ROWS, str(rows))
    expect("потолок: обрезание отмечено", truncated, "")
    expect("потолок: определения только из прочитанных строк",
           len(found) <= tabfeed.MAX_ROWS, str(len(found)))


def check_reads_from_folder() -> None:
    """Таблица читается из папки опыта: знания, отчёт, список."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.csv", DICT_TABLE)
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("чтение: отчёт назван и с именем файла",
               "Папка опыта" in report and "города.csv" in report,
               report[:200])
        expect("чтение: выучено 2, без потерь",
               "выучил 2 новых знания" in report, report[:250])
        expect("чтение: таблица помечена прочитанной",
               state.feed.count() == 1, str(state.feed.count()))
        expect("чтение: знание — в памяти с видом файла",
               state.memory.get_fact("москва это столица россии")
               == "столица россии")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_mix_with_text() -> None:
    """Таблица и текст в одной встрече: оба читаются, отчёт честен."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "а.csv", DICT_TABLE)
        _write(root, "б.txt", "Токио — это столица Японии.")
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("вместе: оба файла в отчёте",
               "а.csv" in report and "б.txt" in report, report[:250])
        expect("вместе: оба помечены прочитанными",
               state.feed.count() == 2, str(state.feed.count()))
        expect("вместе: знания обоих источников в памяти",
               state.memory.get_fact("москва это столица россии")
               == "столица россии"
               and state.memory.get_fact("токио это столица японии")
               == "столица японии")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_changed_reread() -> None:
    """Изменившаяся таблица перечитывается: новое — честная новость."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.csv", "термин, определение\nмосква, столица")
        state = AppState(ram=True)
        filefeed.read_new(state)
        # Меняем содержимое (правка поверх) — метки меняются.
        _write(root, "города.csv",
               "термин, определение\nмосква, столица\nпариж, столица франции")
        import time
        time.sleep(0.01)
        second = filefeed.read_new(state)
        expect("перечитка: изменение замечено",
               "города.csv" in second, second[:200])
        expect("перечитка: новое знание выучено",
               state.memory.get_fact("париж это столица франции")
               == "столица франции")
        # Не менялась — молчание.
        third = filefeed.read_new(state)
        expect("перечитка: не менялась — молчание",
               "города.csv" not in third, third[:150])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_answer_source() -> None:
    """Вопрос по таблице: источник и уверенность честны (требование 5)."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.csv", DICT_TABLE)
        state = AppState(ram=True)
        filefeed.read_new(state)
        reply, reason, confidence = _think("что такое москва", state)
        expect("ответ: источник — из файла с именем",
               "Из файла «города.csv»: «москва» — это — «столица россии»."
               in reply, reply[:200])
        expect("ответ: «почему» называет файл",
               reason.startswith("из файла «города.csv»"), reason)
        expect("ответ: уверенность понижена (скорее уверен)",
               confidence == "скорее уверен", confidence)
        # Атрибутивное знание отвечает тем же мышлением: «что такое
        # москва» после атрибутивной таблицы — «москва это город».
        _write(root, "признаки.csv", ATTR_TABLE)
        state.feed.is_new("признаки.csv", 1, 1.0)  # метки не важны —
        # прямой вызов разбора: знание атрибутов вписывается тем же порядком
        from agi.core import tabfeed
        found, _rows, _mis, _tr = tabfeed.absorb_table(ATTR_TABLE, ",")
        from agi.core import factkind, passage
        passage._absorb(state.memory, found,
                        factkind.file_kind("признаки.csv"))
        reply, _reason, _conf = _think("что такое москва", state)
        expect("ответ: атрибутивное знание из таблицы тоже отвечает",
               "город" in reply, reply[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_honesty_order() -> None:
    """Факт команды не перезаписывается таблицей; спор не молчит."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "спор.csv", "термин, определение\nкит, рыба")
        state = AppState(ram=True)
        state.memory.set_fact("кит это млекопитающее", "млекопитающее")
        report = filefeed.read_new(state)
        expect("честность: факт команды не перезаписан",
               state.memory.get_fact("кит это млекопитающее")
               == "млекопитающее")
        expect("честность: спор назван в момент чтения",
               "Мои факты спорят" in report, report[:250])
        expect("честность: спорное из таблицы всё же выучено",
               "выучил 1 новое знание" in report, report[:250])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_speed() -> None:
    """Большая таблица читается мгновенно (ограничение этажа: старт)."""
    import time

    from agi.core import tabfeed
    from agi.core.state import AppState

    root = _folder()
    try:
        big = "термин, определение\n" + "\n".join(
            "слово{}, значение{}".format(index, index)
            for index in range(tabfeed.MAX_ROWS))
        _write(root, "большая.csv", big)
        from agi.core import filefeed
        state = AppState(ram=True)
        started = time.monotonic()
        report = filefeed.read_new(state)
        spent = time.monotonic() - started
        expect("скорость: {} строк читаются меньше секунды".format(
            tabfeed.MAX_ROWS), spent < 1.0, "{:.3f} с".format(spent))
        expect("скорость: отчёт построен",
               "выучил {} новых знаний".format(tabfeed.MAX_ROWS) in report,
               report[:150])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_status_and_unknown() -> None:
    """«Статус» считает таблицы тем же «из файлов»; чужой формат назван."""
    from agi.console import commands
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.csv", DICT_TABLE)
        state = AppState(ram=True)
        filefeed.read_new(state)
        reply = commands.try_handle("статус", state)
        expect("статус: таблицы считаются «из файлов»",
               "из файлов: 2" in reply, reply[:250])
        _write(root, "фото.webp", "мусор")
        report = filefeed.read_new(state)
        # Этапы 74+75+81: список честных форматов вырос — картинки
        # .bmp/.jpeg/.jpg/.png/.ppm читаются, сообщение называет их
        # (проверка обновлена вместе с сообщением — таково же правило
        # карточек CODE_MAP).
        expect("незнакомое: чужой формат честно назван",
               "фото.webp" in report
               and "читаю тексты .txt, таблицы .csv/.tsv, "
               "структуры .json" in report
               and "картинки .bmp/.jpeg/.jpg/.png/.ppm" in report,
               report[:250])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 71): сценарий R6 живым запуском."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage71e_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(root)
    (root / "опыт").mkdir()
    try:
        (root / "опыт" / "города.csv").write_text(DICT_TABLE,
                                                 encoding="utf-8")
        live = run_program(
            "что такое москва\n"
            "почему\n"
            "статус\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: баннер отчитался о таблице",
               "Папка опыта" in live.stdout and "города.csv" in live.stdout,
               live.stdout[:400])
        expect("сквозная: вопрос отвечает источником «из файла»",
               "Из файла «города.csv»" in live.stdout, live.stdout[-600:])
        expect("сквозная: «почему» называет файл",
               "из файла «города.csv»" in live.stdout, live.stdout[-400:])
        expect("сквозная: статус считает таблицу",
               "из файлов: 2" in live.stdout, live.stdout[-500:])
        # Новая встреча: старая таблица молчит, новая подхвачена сама.
        (root / "опыт" / "страны.csv").write_text(
            ATTR_TABLE, encoding="utf-8")
        again = run_program(
            "что такое москва\n"
            "выход\n")
        expect("сквозная: перезапуск чистый",
               again.returncode == 0, again.stderr.strip()[:200])
        banner = again.stdout.split("\nВы>")[0]
        expect("сквозная: новая таблица подхвачена сама",
               "страны.csv" in banner, banner[:300])
        expect("сквозная: старая таблица не перечитана (молчание)",
               "— «города.csv»" not in banner, banner[:300])
        expect("сквозная: знание атрибутов отвечает",
               "город" in again.stdout, again.stdout[-300:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 71 — одной строкой для tools/selfcheck.py."""
    check_split_line()
    check_dict_style()
    check_attr_style()
    check_tsv()
    check_quotes_in_file()
    check_edge_tables()
    check_rows_cap()
    check_reads_from_folder()
    check_mix_with_text()
    check_changed_reread()
    check_answer_source()
    check_honesty_order()
    check_speed()
    check_status_and_unknown()
    check_e2e()
