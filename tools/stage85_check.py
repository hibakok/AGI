# -*- coding: utf-8 -*-
"""Проверки этапа 85 (видео-папка кадров как опыт — R8, шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage84_check.py. Способность этапа: папка кадров, положенная
в папку опыта (data/опыт/имя/) БЕЗ всякой команды, воспринимается
как ОДНО видео — временнóй поток: кадры по порядку имён, устоявшаяся
смена картинки видна СЦЕНАМИ, сцены и признаки кадров переживают
перезапуск (видеотека data/video.json). Потолки честны: кадров
больше 24 за встречу — смотрится каждый N-й равномерно, битые кадры
пропускаются с честным числом, папка без кадров и видео из одних
битых кадров — честное «не понял» / «не смог посмотреть». Темы
свежие («ливень» — вертикальные холодные полосы, «штора» —
горизонтальные тёплые) — в проверках репозитория их не было
(правило 5 лестницы, тренировка заранее). Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from checklib import expect


def _folder(prefix: str = "agi_stage85_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


# СВЕЖИЕ темы: имена и узоры не встречались системе ни в одной проверке
# (grep по tools/ их не найдёт) — учили не этих. Сцена «ливень»
# меняется на сцену «штора»: близость ~0.58 (порог SCENE_STEP 0.3
# калиброван с запасом: внутри сцены ≤ 0.21).
def _rain(size: int, phase: int = 0) -> list:
    """«ливень» — вертикальные полосы, холодный цвет (свежая тема)."""
    return [((60, 80, 140) if (c + phase) % 6 < 3 else (180, 200, 230))
            for r in range(size) for c in range(size)]


def _curtain(size: int, phase: int = 0) -> list:
    """«штора» — горизонтальные полосы, тёплый цвет (свежая тема)."""
    return [((200, 150, 90) if (r + phase) % 6 < 3 else (70, 50, 40))
            for r in range(size) for c in range(size)]


def _dim(rain: list, share: float) -> list:
    """Кадр, затемнённый до доли share: плавное изменение внутри сцены."""
    return [(int(p[0] * share), int(p[1] * share), int(p[2] * share))
            for p in rain]


def check_watch() -> None:
    """Смотрит видео из папки опыта: сцены, честные числа, потолки.

    Сценарий: 8 кадров двух тем вперемешку форматов (PPM + PNG —
    единое восприятие между форматами, прецедент экзамена R7) →
    видео посмотрено, 2 сцены, запись в видеотеке честна. Битый кадр
    не роняет видео и не теряет сцену. Потолок кадров назван числом
    («смотрел каждый 5-й»). Плавное затемнение сценой не становится —
    сцена это СМЕНА, а не шевеление.
    """
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import png, ppm, videolib

    root = _folder()
    try:
        op = root / "опыт"
        video = op / "ливень-штора"
        video.mkdir()
        for i in range(4):  # сцена 1: ливень
            (video / "00{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _rain(16, phase=i % 2)))
        for i in range(4):  # сцена 2: штора, другой формат
            (video / "0{}.png".format(4 + i)).write_bytes(
                png.build(16, 16, _curtain(16, phase=i % 2)))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        record = state.videolib.record("ливень-штора")
        expect("видео: посмотрено, отчёт честен",
               "«ливень-штора» (видео)" in report and "8 кадров" in report
               and "2 сцены" in report and state.videolib.count() == 1,
               report[:200])
        expect("видео: запись честна (8 кадров, шаг 1, битых 0)",
               record == ("ливень-штора", 8, 8, 1, 0), str(record))
        expect("видео: сцены на границе тем (кадр 0 и 4)",
               state.videolib.scenes("ливень-штора") == [0, 4],
               str(state.videolib.scenes("ливень-штора")))
        vectors = state.videolib.vectors("ливень-штора")
        expect("видео: признаки каждого кадра (цвет + форма, вперемешку "
               "форматов)",
               vectors is not None and len(vectors) == 8
               and all(len(one) == videolib.FULL_SIZE for one in vectors),
               "" if vectors is None else str(len(vectors)))
        expect("видео: прочитанное не перечитывается",
               filefeed.read_new(state) == "", "второй опрос не молчит")
        # Битый кадр: не роняет видео и не теряет сцену.
        video2 = op / "ливень2"
        video2.mkdir()
        for i in range(3):
            (video2 / "00{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _rain(16, phase=i % 2)))
        (video2 / "003.ppm").write_bytes(b"broken frame")
        for i in range(4, 6):
            (video2 / "00{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _curtain(16, phase=i % 2)))
        state2 = AppState(ram=True)
        report2 = filefeed.read_new(state2)
        expect("видео: битый кадр назван числом, видео живо",
               "6 кадров" in report2 and "1 кадр не смог посмотреть" in report2,
               report2[:200])
        expect("видео: сцена не потеряна из-за битого кадра",
               state2.videolib.scenes("ливень2") == [0, 3],
               str(state2.videolib.scenes("ливень2")))
        # Потолок кадров: 100 кадров — равномерный шаг 5, 2 сцены.
        long = op / "длинное"
        long.mkdir()
        for i in range(50):
            (long / "a{:03}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _rain(16, phase=i % 2)))
        for i in range(50):
            (long / "b{:03}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _curtain(16, phase=i % 2)))
        state3 = AppState(ram=True)
        report3 = filefeed.read_new(state3)
        expect("видео: потолок кадров — равномерный шаг назван числом",
               "100 кадров" in report3 and "смотрел каждый 5-й" in report3
               and "2 сцены" in report3
               and state3.videolib.record("длинное") == (
                   "длинное", 100, 20, 5, 0),
               report3[:200])
        # Плавное затемнение — НЕ сцена (0.58 между темами против
        # ~0.07 между соседними затемнениями).
        dim = op / "закат"
        dim.mkdir()
        for i in range(8):
            (dim / "c{:03}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _dim(_rain(16), 1.0 - 0.08 * i)))
        state4 = AppState(ram=True)
        report4 = filefeed.read_new(state4)
        expect("видео: плавное изменение — одна сцена, не восемь",
               "1 сцена" in report4
               and state4.videolib.scenes("закат") == [0],
               report4[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_honest_limits() -> None:
    """Честные границы: папка без кадров, все кадры битые, потолок видео.

    Папка без кадров — честное «не понял» (не выдуманное пустое
    видео). Все кадры битые — «не смог посмотреть», прочитанным
    НЕ помечается (починят — посмотрится в следующую встречу). Видео
    больше потолка MAX_VIDEOS — честное обещание «в следующие
    встречи» (проверяется в отдельной чистой папке: битое видео тоже
    честно занимает слот потолка).
    """
    from agi.core import filefeed, videofeed
    from agi.core.state import AppState
    from agi.perception import ppm

    root = _folder(prefix="agi_stage85h_")
    try:
        op = root / "опыт"
        (op / "заметки").mkdir()
        (op / "заметки" / "a.txt").write_text("москва это столица")
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("границы: папка без кадров — честное «не понял»",
               "«заметки»: это папка без кадров" in report,
               report[:200])
        # Все кадры битые: не посмотрено, не помечено, повторная попытка.
        (op / "мусор").mkdir()
        for i in range(3):
            (op / "мусор" / ("00{}.ppm".format(i))).write_bytes(b"xx")
        state2 = AppState(ram=True)
        report2 = filefeed.read_new(state2)
        expect("границы: одни битые кадры — «не смог посмотреть видео»",
               "«мусор»: не смог посмотреть видео" in report2,
               report2[:200])
        expect("границы: битое видео не помечено прочитанным",
               not state2.videolib.has("мусор")
               and "«мусор»" in filefeed.read_new(state2),
               "битое видео помечено или не повторяется")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]
    # Потолок видео за встречу: отдельная чистая папка опыта.
    root = _folder(prefix="agi_stage85h2_")
    try:
        op = root / "опыт"
        for n in range(videofeed.MAX_VIDEOS + 1):
            one = op / "т{}".format(n)
            one.mkdir()
            for i in range(2):
                (one / ("00{}.ppm".format(i))).write_bytes(
                    ppm.build(16, 16, _rain(16, phase=i % 2)))
        state3 = AppState(ram=True)
        report3 = filefeed.read_new(state3)
        expect("границы: потолок видео назван числом",
               state3.videolib.count() == videofeed.MAX_VIDEOS
               and "…и ещё 1 видео — посмотрю в следующие встречи" in report3,
               "смотрено {}, строка потолка: {}".format(
                   state3.videolib.count(),
                   "есть" if "и ещё 1 видео" in report3 else "нет"))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_persist() -> None:
    """Сцены переживают перезапуск; кадр добавили — видео новое.

    Живые файлы данных (AGI_DATA): первое состояние смотрит видео
    и пишет видеотеку, ВТОРОЕ состояние (новый процесс — новое
    состояние, файлы те же) помнит сцены по имени без перечитывания
    кадров; добавленный кадр меняет метки папки — видео перечитано,
    новая сцена честно названа.
    """
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import ppm

    root = _folder(prefix="agi_stage85p_")
    try:
        op = root / "опыт"
        video = op / "поток"
        video.mkdir()
        for i in range(4):
            (video / "00{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _rain(16, phase=i % 2)))
        first = AppState()
        filefeed.read_new(first)
        second = AppState()
        expect("перезапуск: сцены пережили перезапуск",
               second.videolib.count() == 1
               and second.videolib.scenes("поток") == [0]
               and second.videolib.vectors("поток") is not None
               and len(second.videolib.vectors("поток")) == 4,
               str(second.videolib.record("поток")))
        expect("перезапуск: прочитанное не перечитывается",
               filefeed.read_new(second) == "", "второй опрос не молчит")
        # Кадр добавили: метки папки изменились — видео новое,
        # новая сцена честно названа.
        for i in range(4, 8):
            (video / "0{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _curtain(16, phase=i % 2)))
        third = AppState()
        report = filefeed.read_new(third)
        expect("перезапуск: добавленный кадр — видео новое, сцена найдена",
               "«поток»" in report and "8 кадров" in report
               and third.videolib.scenes("поток") == [0, 4],
               report[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_videolib() -> None:
    """Кирпичики видеотеки: потолок, битый файл, мусорные записи.

    Видеотека — память ветви (прецедент альбома): потолок MAX_FILMS
    уносит самое старое видео; битый файл читается пустым (программа
    жива, всё перечитается); мусорные записи отбрасываются молча —
    сцены не по возрастанию, признаков не столько, сколько кадров,
    вектор не той длины.
    """
    import json

    from agi.perception import videolib
    from agi.system import files

    root = _folder(prefix="agi_stage85v_")
    try:
        path = root / "video.json"
        vector = [0.5] * videolib.FULL_SIZE
        lib = videolib.VideoLib(path=path)
        for i in range(videolib.MAX_FILMS + 1):
            lib.note("видео{}".format(i),
                     ("видео{}".format(i), 8, 8, 1, 0), [0], [vector] * 8)
        expect("видеотека: потолок уносит самое старое",
               lib.count() == videolib.MAX_FILMS
               and not lib.has("видео0") and lib.has("видео1"),
               "count = {}".format(lib.count()))
        # Битый файл: читается пустым, программа жива.
        files.write_text(path, "{битый json")
        broken = videolib.VideoLib(path=path)
        expect("видеотека: битый файл читается пустым",
               broken.count() == 0, "count = {}".format(broken.count()))
        # Мусорные записи отбрасываются молча (валидация честная).
        junk = [
            ["имя", 8, 8, 1, 0, [0], [vector] * 9],      # признаков больше
            ["имя2", 8, 4, 1, 0, [0, 3, 2], [vector] * 4],  # сцены не по порядку
            ["имя3", 8, 4, 1, 0, [5], [vector] * 4],    # сцена вне кадров
            ["имя4", 8, 4, 1, 0, [], [vector] * 4],     # смотрел — сцены нет
            ["имя5", 8, 4, 1, 0, [0], [[0.5] * 3] * 4],  # вектор не той длины
            ["имя6", 8, 4, 0, 0, [0], []],              # не смотрел, есть сцена
            [42, 8, 8, 1, 0, [0], [vector] * 8],       # имя не строка
            ["имя7", 8, 8, 0, 0, [0], [vector] * 8],   # шаг 0 не смотрит
            ["имя8", 4, 8, 1, 0, [0], [vector] * 8],   # посмотрел больше целого
        ]
        files.write_text(path, json.dumps(junk, ensure_ascii=False))
        trash = videolib.VideoLib(path=path)
        expect("видеотека: мусорные записи отброшены",
               trash.count() == 0, "count = {}".format(trash.count()))
        good = [["имя9", 8, 8, 1, 0, [0, 4], [vector] * 8]]
        files.write_text(path, json.dumps(good, ensure_ascii=False))
        clean = videolib.VideoLib(path=path)
        expect("видеотека: честная запись читается",
               clean.count() == 1 and clean.scenes("имя9") == [0, 4]
               and len(clean.vectors("имя9")) == 8,
               str(clean.record("имя9")))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_poll() -> None:
    """Фоновый опрос (этап 73) видит видео-папки метками кадров.

    Прецедент stage73: новое — True, прочитанное — False, изменили
    кадр (метки папки) — True. Видео-папка живёт в опросе теми же
    метками кадров (folder_stamp), что и в полном чтении — иначе
    опрос врал бы «новое» каждый раз.
    """
    import time

    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import ppm

    root = _folder(prefix="agi_stage85o_")
    try:
        state = AppState(ram=True)
        video = root / "опыт" / "поток"
        video.mkdir()
        for i in range(2):
            (video / "00{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _rain(16, phase=i % 2)))
        expect("опрос: новое видео — True", filefeed.poll(state), "")
        filefeed.read_new(state)
        expect("опрос: прочитанное видео — False",
               not filefeed.poll(state), "")
        time.sleep(0.01)
        (video / "002.ppm").write_bytes(
            ppm.build(16, 16, _curtain(16)))  # кадр добавили
        expect("опрос: добавленный кадр — видео новое — True",
               filefeed.poll(state), "")
        filefeed.read_new(state)
        expect("опрос: после чтения — False",
               not filefeed.poll(state), "")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 85): видео живым запуском (Popen)."""
    from agi.perception import ppm

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage85e_"))
    try:
        op = root / "опыт"
        video = op / "ливень-штора"
        video.mkdir(parents=True)
        for i in range(4):
            (video / "00{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _rain(16, phase=i % 2)))
        for i in range(4):
            (video / "0{}.ppm".format(4 + i)).write_bytes(
                ppm.build(16, 16, _curtain(16, phase=i % 2)))
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            proc.stdin.write("выход\n")
            proc.stdin.flush()
            out, err = proc.communicate(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=10)
        expect("сквозная: живой запуск с видео чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер смотрит видео и называет сцены",
               "«ливень-штора» (видео)" in banner and "8 кадров" in banner
               and "2 сцены" in banner, banner[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 85 одной функцией (прецедент stage84)."""
    check_watch()
    check_honest_limits()
    check_persist()
    check_videolib()
    check_poll()
    check_e2e()
