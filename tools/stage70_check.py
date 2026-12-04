# -*- coding: utf-8 -*-
"""Проверки этапа 70 (текстовый файл как опыт: ступень R6 — шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage69_check.py. Способность этапа — первый шаг ступени R6
«Любые файлы как опыт» (этаж 2 «Единое восприятие»): файл, положенный
в папку опыта (data/опыт) без всякой команды, сам становится опытом.
Проверяются: вид знания «из файла «имя»» (factkind), список прочитанных
(core/feed.py), чтение папки (filefeed.read_new — новые файлы, молчание
о прочитанных, перечитывание изменившихся, непонятые форматы, потолок),
ответ с источником «из файла «…»», приоритет факта команды, спор,
«статус», справка и сквозной живой запуск с перезапуском (сценарий
ступени: вопросы по файлу отвечаются с источником, новый файл
подхватывается к следующей встрече). Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time
from pathlib import Path

from checklib import expect, mind_reply, run_program

# Текст файла опыта для сценария: два определения («это» и тире — связи
# этапа 68) + вода без связи (непонятое честно посчитается, знанию не
# помешает) — как у этапа 67. Воды без связи просим именно так: «Токио
# — удивительный город» был бы определением (тире — связь).
SCENARIO_TEXT = ("Токио — это столица Японии. Токио очень красив "
                 "и ярок. Париж — это столица Франции.")


def _folder() -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage70_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


def _write(folder: Path, name: str, text: str) -> None:
    """Кладёт файл в папку опыта (без всякой команды — как пользователь)."""
    (folder / "опыт" / name).write_text(text, encoding="utf-8")


def check_factkind_file() -> None:
    """Вид знания «из файла»: кирпичики factkind (этап 70)."""
    from agi.core import factkind

    kind = factkind.file_kind("города.txt")
    expect("вид: файл с именем",
           kind == 'из файла «города.txt»', kind)
    expect("вид: пустое имя остаётся видом без имени",
           factkind.file_kind("") == "из файла", factkind.file_kind(""))
    expect("вид: is_file узнаёт файловый вид",
           factkind.is_file(kind), kind)
    expect("вид: is_file не трогает чужие виды",
           not factkind.is_file("факт") and not factkind.is_file("из текста")
           and not factkind.is_file("вывод") and not factkind.is_file(""))
    expect("вид: is_file переносит None (ключа нет)",
           not factkind.is_file(None))
    expect("вид: имя извлекается точно",
           factkind.file_name(kind) == "города.txt", factkind.file_name(kind))
    expect("вид: чужой вид даёт пустое имя",
           factkind.file_name("факт") == "")
    expect("вид: normalize принимает файловый вид как есть",
           factkind.normalize(kind) == kind)
    expect("вид: normalize не выдумывает файл из мусора",
           factkind.normalize("из файла") == "факт"
           and factkind.normalize("из файла без имени") == "факт")


def check_feed_storage() -> None:
    """Список прочитанных: новые/прочитанные/изменившиеся (core/feed.py)."""
    from agi.core.feed import Feed

    feed = Feed()
    expect("список: файл новый, пока не прочитан", feed.is_new("a.txt", 10, 1.0))
    feed.note("a.txt", 10, 1.0)
    expect("список: прочитанный с теми же метками не новый",
           not feed.is_new("a.txt", 10, 1.0))
    expect("список: изменившийся (размер) — новый",
           feed.is_new("a.txt", 12, 1.0))
    expect("список: изменившийся (время правки) — новый",
           feed.is_new("a.txt", 10, 2.0))
    expect("список: другой файл — новый", feed.is_new("b.txt", 10, 1.0))
    # Долговременность: список переживает перезапуск (новый экземпляр).
    path = Path(tempfile.mkdtemp(prefix="agi_feed_")) / "feed.json"
    disk = Feed(path=path)
    disk.note("города.txt", 100, 5.5)
    again = Feed(path=path)
    expect("список: переживает перезапуск",
           not again.is_new("города.txt", 100, 5.5)
           and again.is_new("города.txt", 101, 5.5))
    path.write_text("{битый json", encoding="utf-8")
    broken = Feed(path=path)
    expect("список: битый файл — пустой список, всё новое",
           broken.is_new("города.txt", 100, 5.5))
    shutil.rmtree(path.parent, ignore_errors=True)


def check_reads_new_file() -> None:
    """Файл читается сам: знания с видом «из файла «имя»» (сценарий R6)."""
    from agi.core import factkind, filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.txt", SCENARIO_TEXT)
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("чтение: отчёт назван",
               "Папка опыта" in report and "города.txt" in report,
               report[:200])
        expect("чтение: выучено 2 (ложных нет)",
               "выучил 2 новых знания" in report
               and "не понял 1 предложение" in report, report[:300])
        key = "токио это столица японии"
        expect("чтение: знание в памяти",
               state.memory.get_fact(key) is not None)
        expect("чтение: вид знания — из файла с именем",
               state.memory.kind(key) == factkind.file_kind("города.txt"),
               str(state.memory.kind(key)))
        expect("чтение: файл помечен прочитанным",
               state.feed.count() == 1, str(state.feed.count()))
        # Повторный опрос молчит: новостей нет (анти-повтор баннера).
        expect("чтение: прочитанный файл молчит",
               filefeed.read_new(state) == "")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_rereads_changed() -> None:
    """Изменившийся файл перечитывается; известное не дублируется."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.txt", "Токио — это столица Японии.")
        state = AppState(ram=True)
        filefeed.read_new(state)
        # Файл правили поверх: метки изменились — читать снова.
        time.sleep(0.01)
        _write(root, "города.txt",
               "Токио — это столица Японии. Рим — это столица Италии.")
        report = filefeed.read_new(state)
        expect("перечитка: изменившийся файл — снова новость",
               "города.txt" in report and "выучил 1 новое знание" in report,
               report[:250])
        expect("перечитка: известное не дублируется",
               state.memory.count() == 2, str(state.memory.count()))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_answer_source() -> None:
    """Вопрос по файлу: источник и уверенность честны (требование 5)."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.txt", SCENARIO_TEXT)
        state = AppState(ram=True)
        filefeed.read_new(state)
        reply, reason, confidence = _think("что такое токио", state)
        expect("ответ: источник — из файла с именем",
               "Из файла «города.txt»: «токио» — это — «столица японии»."
               in reply, reply[:200])
        expect("ответ: «почему» называет файл",
               reason.startswith('из файла «города.txt»'), reason)
        expect("ответ: уверенность понижена (скорее уверен)",
               confidence == "скорее уверен", confidence)
        expect("ответ: файловое знание — не слепая зона",
               "чему научиться" not in reply, reply[:150])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_honesty_order() -> None:
    """Факт команды не перезаписывается файлом; спор не молчит."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.txt",
               "Кит — это рыба. Токио — это столица Японии.")
        state = AppState(ram=True)
        state.memory.set_fact("кит это млекопитающее", "млекопитающее")
        report = filefeed.read_new(state)
        expect("честность: факт команды не перезаписан",
               state.memory.get_fact("кит это млекопитающее")
               == "млекопитающее")
        expect("честность: спор назван в момент чтения",
               "Мои факты спорят" in report and "кит" in report,
               report[:300])
        expect("честность: незнакомое из файла всё же выучено",
               "выучил 2 новых знания" in report, report[:250])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_unknown_entries() -> None:
    """Непонятые файлы честно названы; кодировка — честная строка."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "фото.webp", "не текст — бинарный мусор")
        (root / "опыт" / "архив").mkdir()
        _write(root, "битый.txt", "старый текст не в UTF-8")
        # Портим кодировку честно: перезаписываем байтами CP1251.
        (root / "опыт" / "битый.txt").write_bytes(
            "Токио — это столица Японии.".encode("cp1251"))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("незнакомое: чужой формат назван",
               "фото.webp" in report and "пока не понимаю формат" in report,
               report[:300])
        expect("незнакомое: папка без кадров честно названа",
               "архив" in report and "это папка без кадров" in report,
               report[:300])
        expect("незнакомое: не-UTF8 честно назван",
               "битый.txt" in report and "UTF-8" in report, report[:300])
        expect("незнакомое: ничего не выучено из непонятого",
               "выучил" not in report, report[:200])
        expect("незнакомое: непрочитанное не помечено прочитанным",
               state.feed.count() == 0, str(state.feed.count()))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_unknown_cap() -> None:
    """Много непонятых файлов: 3 поимённо, остальное — честным числом."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        for index in range(5):
            _write(root, "файл{}.dat".format(index), "мусор")
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("потолок незнакомого: три поимённо",
               "файл0.dat" in report and "файл2.dat" in report
               and "файл3.dat" not in report, report[:300])
        expect("потолок незнакомого: остаток честным числом",
               "…и ещё 2 файла не понял" in report, report[:300])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_files_cap() -> None:
    """Потолок файлов за встречу: остаток честно обещан на будущее."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        for index in range(filefeed.MAX_FILES + 1):
            _write(root, "файл{:02}.txt".format(index),
                   "Город{} — это столица страны{}.".format(index, index))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("потолок: обещание следующей встречи",
               "…и ещё 1 файл — прочитаю в следующие встречи." in report,
               report[-200:])
        expect("потолок: выучено ровно MAX_FILES",
               state.memory.count() == filefeed.MAX_FILES,
               str(state.memory.count()))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_status_and_help() -> None:
    """«Статус» считает файловое знание; справка зовёт в папку опыта."""
    from agi.console import commands
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.txt", SCENARIO_TEXT)
        state = AppState(ram=True)
        filefeed.read_new(state)
        reply = commands.try_handle("статус", state)
        expect("статус: файловое знание посчитано",
               "из файлов: 2" in reply, reply[:200])
        topic = commands.help_text("обучение")
        expect("справка: папка опыта названа",
               "data/опыт" in topic, topic[:300])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_triples_show_source() -> None:
    """«Тройки» показывают источник: честность всех мест показа (этап 70).

    Ответ и «почему» называют источник «из файла «имя»» — а список
    «тройки» (один кирпичик отображения triples.line на список, спор
    и путь вывода) молчал. Теперь источник назван везде: файл —
    «(из файла «имя»)», разговор — «(из разговора)», факт команды —
    без пометки (норма).
    """
    from agi.console import commands
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.txt", "Токио — это столица Японии.")
        state = AppState(ram=True)
        filefeed.read_new(state)
        mind_reply(state, "москва это столица россии")
        reply = commands.try_handle("тройки", state)
        expect("тройки: источник файла назван",
               "(из файла «города.txt»)" in reply, reply[:250])
        expect("тройки: источник разговора назван",
               "(из разговора)" in reply, reply[:250])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_speed() -> None:
    """Чтение большого файла — мгновенно (ограничение этажа: старт)."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        big = " ".join(
            "Город{} — это столица страны{}.".format(index, index)
            for index in range(40))
        _write(root, "большой.txt", big)
        state = AppState(ram=True)
        started = time.monotonic()
        report = filefeed.read_new(state)
        spent = time.monotonic() - started
        expect("скорость: 40 предложений читаются меньше секунды",
               spent < 1.0, "{:.3f} с".format(spent))
        expect("скорость: отчёт построен", "выучил 40 новых знаний" in report,
               report[:150])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_persistence_between_meets() -> None:
    """Между встречами: прочитанное молчит, знание живёт (feed.json)."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _write(root, "города.txt", "Токио — это столица Японии.")
        first = AppState()
        filefeed.read_new(first)
        # Вторая встреча: тот же файл — молчание; знание — в памяти.
        second = AppState()
        expect("между встречами: прочитанный файл молчит",
               filefeed.read_new(second) == "")
        expect("между встречами: знание живёт в памяти",
               second.memory.get_fact("токио это столица японии")
               == "столица японии")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def _think(phrase, state):
    """Ответ мышления с причиной и уверенностью (тонкая обёртка)."""
    from agi.core import mind

    return mind.think_with_source(phrase, state)


def check_e2e() -> None:
    """Сквозная проверка (этап 70): сценарий R6 живым запуском."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage70e_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(root)
    (root / "опыт").mkdir()
    try:
        (root / "опыт" / "города.txt").write_text(SCENARIO_TEXT,
                                                  encoding="utf-8")
        live = run_program(
            "что такое токио\n"
            "почему\n"
            "что такое кит\n"
            "статус\n"
            "помощь обучение\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: баннер отчитался о папке опыта",
               "Папка опыта" in live.stdout and "города.txt" in live.stdout,
               live.stdout[:400])
        expect("сквозная: вопрос отвечает источником «из файла»",
               "Из файла «города.txt»" in live.stdout, live.stdout[-600:])
        expect("сквозная: «почему» называет файл",
               "из файла «города.txt»" in live.stdout, live.stdout[-400:])
        expect("сквозная: незнакомое до файла — слепая зона (кит)",
               "чему научиться" in live.stdout, live.stdout[-800:])
        expect("сквозная: статус считает файловое знание",
               "из файлов: 2" in live.stdout, live.stdout[-500:])
        expect("сквозная: справка зовёт в папку опыта",
               "data/опыт" in live.stdout, live.stdout[-500:])
        # Новая встреча: старый файл молчит, новый подхвачен сам; зона
        # «что такое кит» из первой встречи закрылась файловым знанием
        # при старте (гигиена видит знание из файла — learn.close_answered).
        (root / "опыт" / "животные.txt").write_text(
            "Кит — это млекопитающее.", encoding="utf-8")
        again = run_program(
            "что такое кит\n"
            "что такое париж\n"
            "выход\n")
        expect("сквозная: перезапуск чистый",
               again.returncode == 0, again.stderr.strip()[:200])
        banner = again.stdout.split("\nВы>")[0]  # приветствие до первой реплики
        expect("сквозная: новый файл подхвачен сам",
               "животные.txt" in banner, banner[:300])
        expect("сквозная: старый файл не перечитан (баннер молчит)",
               "города.txt" not in banner, banner[:300])
        expect("сквозная: зона закрылась файловым знанием при старте",
               "При старте закрыто слепых зон" in again.stdout,
               again.stdout[:400])
        expect("сквозная: знание из файла переживает перезапуск",
               "Из файла «города.txt»" in again.stdout, again.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 70 — одной строкой для tools/selfcheck.py."""
    check_factkind_file()
    check_feed_storage()
    check_reads_new_file()
    check_rereads_changed()
    check_answer_source()
    check_honesty_order()
    check_unknown_entries()
    check_unknown_cap()
    check_files_cap()
    check_status_and_help()
    check_triples_show_source()
    check_speed()
    check_persistence_between_meets()
    check_e2e()
