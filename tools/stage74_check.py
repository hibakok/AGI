# -*- coding: utf-8 -*-
"""Проверки этапа 74 (картинки как опыт: ступень R7 — шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage73_check.py. Способность этапа — шаг 1 ступени R7 «Зрение:
изображения как опыт»: PPM и BMP из папки опыта воспринимаются сами —
своими декодерами чистого Python, признаки помнятся в альбоме, классы
называются обычными фразами, новая картинка узнаётся по похожести
с честной уверенностью, «что ты видел» — опыт глазами. Проверяются:
декодеры (P6, P3 с комментариями, BMP оба порядка строк, битые
файлы), сетка просмотра и честные числа, признаки (свои близки,
чужие далеки), альбом (запоминание, переживание перезапуска, потолок,
битый файл), папка опыта (картинки читаются, чужой формат честен),
мышление (название без команды, классификация, названная картинка,
«что ты видел», честные отказы, зона живёт до названия). Запускается
всё вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from checklib import expect, repl_learn


def _folder(prefix: str = "agi_stage74_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


def _solid(size: int, red: int, green: int, blue: int) -> list:
    """Однотонная картинка size×size — класс без шума."""
    return [(red, green, blue)] * (size * size)


def _red(width: int, height: int, noise: int = 0) -> list:
    """«Красная» картинка width×height с шумом — класс узнаваем, но не одинаков."""
    out = []
    for row in range(height):
        for col in range(width):
            other = 20 + ((row * 3 + col * 5) % (noise + 1))
            out.append((min(200 + (row % 5) * 10, 255), other, other))
    return out


def _blue(width: int, height: int, noise: int = 0) -> list:
    """«Синяя» картинка width×height с тем же шумом — второй класс."""
    out = []
    for row in range(height):
        for col in range(width):
            other = 20 + ((row * 3 + col * 5) % (noise + 1))
            out.append((other, other, min(200 + (row % 5) * 10, 255)))
    return out


def check_ppm() -> None:
    """Декодер PPM: P6 и P3, комментарии, шкала, битые файлы."""
    from agi.perception import ppm

    data = ppm.build(4, 4, _solid(4, 200, 30, 30))
    picture = ppm.decode(data)
    expect("ppm: P6 разбирается",
           picture is not None and picture.pixels[0] == (200, 30, 30)
           and picture.total == 16 and picture.sampled == 16,
           str(picture))

    ascii_data = ("P3\n# комментарий\n2 2\n255\n"
                  "255 0 0  0 255 0\n0 0 255  10 10 10\n").encode("utf-8")
    picture = ppm.decode(ascii_data)
    expect("ppm: P3 с комментарием разбирается",
           picture is not None and picture.pixels == [
               (255, 0, 0), (0, 255, 0), (0, 0, 255), (10, 10, 10)],
           str(picture))

    scaled = b"P3\n1 1\n15\n15 0 0\n"
    picture = ppm.decode(scaled)
    expect("ppm: шкала 15 приводится к 255",
           picture is not None and picture.pixels[0] == (255, 0, 0),
           str(picture))

    expect("ppm: чужой магик — None", ppm.decode(b"P5\n1 1\n255\n\x00") is None)
    expect("ppm: обрезанный файл — None",
           ppm.decode(b"P6\n4 4\n255\n\xff\x00\x00") is None)
    expect("ppm: пустой файл — None", ppm.decode(b"") is None)


def check_bmp() -> None:
    """Декодер BMP: оба порядка строк, мусор отвергается."""
    from agi.perception import bmp

    pixels = [(1, 2, 3), (4, 5, 6), (7, 8, 9),
              (10, 11, 12), (13, 14, 15), (16, 17, 18)]
    bottom = bmp.decode(bmp.build(3, 2, pixels))
    expect("bmp: снизу вверх разбирается",
           bottom is not None and bottom.pixels[0] == (1, 2, 3)
           and bottom.pixels[-1] == (16, 17, 18), str(bottom))
    top = bmp.decode(bmp.build(3, 2, pixels, top_down=True))
    expect("bmp: сверху вниз разбирается",
           top is not None and top.pixels[0] == (1, 2, 3)
           and top.pixels[-1] == (16, 17, 18), str(top))
    expect("bmp: чужой файл — None", bmp.decode(b"NOT BMP AT ALL") is None)
    expect("bmp: обрезанный — None",
           bmp.decode(bmp.build(3, 2, pixels)[:30]) is None)


def check_grid() -> None:
    """Сетка просмотра: шаги по размеру, честные числа пробы."""
    from agi.perception import frame

    expect("сетка: маленькая — целиком", frame.plan(16, 16) == (1, 1))
    row_step, col_step = frame.plan(2000, 1000)
    sampled = frame.sampled_count(2000, 1000, row_step, col_step)
    expect("сетка: большая — около 20 000 проб",
           1000 <= sampled <= frame.SAMPLE_TARGET + 2000,
           "{}×{} шаг {}, проб {}".format(2000, 1000, row_step, sampled))

    from agi.perception import ppm
    big = ppm.build(2000, 1000, _solid(1, 255, 0, 0) * 2000000)
    picture = ppm.decode(big, row_step, col_step)
    expect("сетка: сетка декодирует только пробу",
           picture is not None and picture.sampled == sampled
           and picture.total == 2000000, str(picture and picture.sampled))


def check_features() -> None:
    """Признаки: свои близки, чужие далеки; размеры не мешают."""
    from agi.perception import features, ppm

    one = features.of(ppm.decode(ppm.build(100, 100, _red(100, 100, 8))))
    two = features.of(ppm.decode(ppm.build(80, 60, _red(80, 60, 8))))
    other = features.of(ppm.decode(ppm.build(100, 100, _blue(100, 100, 8))))
    alike = features.distance(one, two)
    apart = features.distance(one, other)
    expect("признаки: один класс — близко (близость {:.3f})".format(alike),
           alike < 0.15)
    expect("признаки: чужой класс — далеко (близость {:.3f})".format(apart),
           apart > 0.35)
    expect("признаки: размер вектора — 16", len(one) == features.SIZE)
    expect("признаки: одинаковые — ноль", features.distance(one, one) == 0.0)


def check_album() -> None:
    """Альбом: запоминание, переживание перезапуска, потолок, битый файл."""
    from agi.perception import album as album_module

    vector = [0.0] * 16
    vector[3] = 1.0
    first = album_module.Album()
    first.note("кот1.ppm", ("кот1.ppm", 16, 16, 256, 256), vector)
    expect("альбом: имя запомнено",
           first.has("кот1.ppm") and first.count() == 1)
    expect("альбом: признаки узнаются",
           first.features("кот1.ppm") == vector)
    expect("альбом: числа просмотра узнаются",
           first.record("кот1.ppm") == ("кот1.ppm", 16, 16, 256, 256))
    expect("альбом: чужого имени нет", not first.has("кот2.ppm"))

    root = _folder("agi_stage74a_")
    try:
        path = root / "album.json"
        second = album_module.Album(path=path)
        second.note("кот1.ppm", ("кот1.ppm", 16, 16, 256, 256), vector)
        third = album_module.Album(path=path)
        expect("альбом: переживает перезапуск",
               third.has("кот1.ppm") and third.features("кот1.ppm") == vector)
        path.write_text("{битый json", encoding="utf-8")
        fourth = album_module.Album(path=path)
        expect("альбом: битый файл — пуст",
               fourth.count() == 0)
        path.write_text(json.dumps([["x", 1, 1, 1, 1, [0.5] * 16],
                                    "мусор", [1, 2]], ensure_ascii=False),
                        encoding="utf-8")
        fifth = album_module.Album(path=path)
        expect("альбом: мусорные записи отброшены",
               fifth.count() == 1 and fifth.has("x"))
        flooded = album_module.Album(path=path)
        for index in range(album_module.MAX_ALBUM + 10):
            flooded.note("картинка{}.ppm".format(index),
                         ("x", 1, 1, 1, 1), vector)
        expect("альбом: потолок держится",
               flooded.count() == album_module.MAX_ALBUM)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_imagefeed() -> None:
    """Папка опыта: картинки читаются, чужой формат честен, сетка названа."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import ppm

    root = _folder()
    try:
        (root / "опыт" / "кот1.ppm").write_bytes(
            ppm.build(16, 16, _red(16, 16, 4)))
        (root / "опыт" / "собака1.ppm").write_bytes(
            ppm.build(16, 16, _blue(16, 16, 4)))
        (root / "опыт" / "большая.ppm").write_bytes(
            ppm.build(500, 500, _solid(1, 210, 20, 20) * 250000))
        (root / "опыт" / "фото.webp").write_bytes("мусор".encode("utf-8"))
        (root / "опыт" / "битая.ppm").write_bytes("не картинка".encode("utf-8"))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("папка: картинки посмотрены",
               state.album.count() == 3
               and state.album.has("кот1.ppm")
               and state.album.has("собака1.ppm")
               and state.album.has("большая.ppm"),
               report[:200])
        expect("папка: отчёт называет картинки",
               "кот1.ppm" in report and "посмотрел картинку" in report,
               report[:200])
        expect("папка: сетка названа честными числами",
               "по сетке" in report and "из 250 000" in report,
               report[:300])
        expect("папка: чужой формат честно не понят",
               "фото.webp" in report and "не понимаю формат" in report,
               report[:300])
        expect("папка: битая картинка честно названа",
               "битая.ppm" in report and "не смог посмотреть" in report,
               report[:300])
        expect("папка: битая картинка не прочитана",
               not state.album.has("битая.ppm")
               and state.feed.count() == 3)
        expect("папка: список прочитанных помнит картинки",
               state.feed.count() >= 3)
        second = filefeed.read_new(state)
        expect("папка: прочитанное не перечитывается",
               second == "" or "кот1.ppm" not in second, second[:100])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_vision() -> None:
    """Мышление: названия, классификация, «что ты видел», честные отказы."""
    from agi.core import mind
    from agi.core.state import AppState
    from agi.perception import bmp, ppm

    root = _folder("agi_stage74v_")
    try:
        (root / "опыт" / "кот1.ppm").write_bytes(
            ppm.build(16, 16, _red(16, 16, 4)))
        (root / "опыт" / "кот2.ppm").write_bytes(
            ppm.build(20, 12, _red(20, 12, 5)))
        (root / "опыт" / "собака1.ppm").write_bytes(
            ppm.build(16, 16, _blue(16, 16, 4)))
        (root / "опыт" / "собака2.bmp").write_bytes(
            bmp.build(18, 14, _blue(18, 14, 5)))
        (root / "опыт" / "новая.ppm").write_bytes(
            ppm.build(16, 16, _red(16, 16, 4)))
        state = AppState(ram=True)
        from agi.core import filefeed
        filefeed.read_new(state)

        # Название класса — обычной фразой, без команды (R5 слушает).
        reply, reason, confidence = repl_learn("кот1 это кот", state)
        expect("зрение: название без команды — знание",
               state.memory.get_fact("кот1 это кот") == "кот"
               and "Услышал" in reply, reply[:120])
        repl_learn("кот2 это кот", state)
        repl_learn("собака1 это собака", state)
        repl_learn("собака2.bmp это собака", state)
        expect("зрение: имя с суффиксом — то же знание",
               state.memory.get_fact("собака2 bmp это собака") == "собака")

        # Классификация новой картинки — верный класс, честный вывод.
        reply, reason, confidence = repl_learn(
            "что на картинке новая", state)
        expect("зрение: новая картинка — верный класс",
               "«кот»" in reply and "похожа" in reply, reply[:200])
        expect("зрение: классификация — вывод, не факт",
               "вывод по похожести" in reason and "не факт" in reply,
               reason[:120])
        expect("зрение: уверенность по силе похожести",
               confidence in ("скорее уверен", "не уверен"), confidence)

        # Названная картинка — знание с источником.
        reply, reason, _ = mind.think_with_source(
            "что на картинке кот1", state)
        expect("зрение: названная картинка — класс с источником",
               "«кот»" in reply and "в разговоре" in reply, reply[:150])

        # Вопрос об увиденном — источником «из изображений».
        reply, reason, _ = mind.think_with_source(
            "что ты видел про кот", state)
        expect("зрение: «что ты видел про кот» — список",
               "«кот1.ppm»" in reply and "«кот2.ppm»" in reply, reply[:200])
        expect("зрение: источник — из изображений",
               "из изображений" in reason, reason[:120])

        # Форма слова класса: длинное слово узнаётся формой («собаку»
        # -> «собака», как у фактов); короткое («кота» -> «кот») —
        # честная граница MIN_STEM: 3-буквенный корень не отщепляется.
        reply, _, _ = mind.think_with_source("что ты видел про собаку", state)
        expect("зрение: форма слова класса узнаётся",
               "«собака1.ppm»" in reply, reply[:150])

        # Голый вопрос — всё зрение списком.
        reply, _, _ = mind.think_with_source("что ты видел", state)
        expect("зрение: «что ты видел» — итог целиком",
               "5" in reply and "кот — 2" in reply
               and "собака — 2" in reply, reply[:150])

        # Чужой класс — честное «не видел».
        reply, _, _ = mind.think_with_source("что ты видел про слона", state)
        expect("зрение: чужой класс — честно",
               "не видел" in reply and "слона" in reply, reply[:150])

        # Утверждение с именем — не вопрос зрения.
        reply, reason, _ = mind.think_with_source("новая красивая", state)
        expect("зрение: утверждение — не вопрос зрения",
               "вывод по похожести" not in reason, reason[:120])

        # Классификация зону не закрывает (вывод, не факт);
        # название — закрывает (знание).
        state.gaps.note("что на картинке новая")
        zones_before = state.gaps.count()
        repl_learn("что на картинке новая", state)
        expect("зрение: вывод зону не закрывает",
               state.gaps.count() == zones_before,
               "{} -> {}".format(zones_before, state.gaps.count()))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 74): сценарий R7 живым запуском.

    Картинки двух классов лежат в папке опыта без всякой команды:
    баннер честно отчитывается «посмотрел картинку»; классы названы
    в диалоге обычными фразами; новая картинка получает верный класс
    с честной уверенностью; «что ты видел» отвечает опытом с
    источником «из изображений».
    """
    import subprocess
    import sys

    from agi.perception import bmp, ppm

    root = _folder("agi_stage74e_")
    saved = os.environ.get("AGI_DATA")
    try:
        folder = root / "опыт"
        folder.mkdir(exist_ok=True)
        (folder / "кот1.ppm").write_bytes(ppm.build(16, 16, _red(16, 16, 4)))
        (folder / "собака1.ppm").write_bytes(ppm.build(16, 16, _blue(16, 16, 4)))
        (folder / "новая.bmp").write_bytes(bmp.build(16, 16, _red(16, 16, 4)))
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        for phrase in ("кот1 это кот", "собака1 это собака"):
            proc.stdin.write(phrase + "\n")
            proc.stdin.flush()
            time.sleep(0.05)
        proc.stdin.write("что на картинке новая\n")
        proc.stdin.flush()
        time.sleep(0.2)
        proc.stdin.write("что ты видел про кот\n")
        proc.stdin.flush()
        time.sleep(0.2)
        proc.stdin.write("выход\n")
        proc.stdin.flush()
        out, err = proc.communicate(timeout=30)
        expect("сквозная: живой запуск с картинками чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер честно смотрит картинки",
               "посмотрел картинку" in banner and "кот1.ppm" in banner,
               banner[:300])
        expect("сквозная: классификация даёт верный класс",
               "«кот»" in out and "вывод по похожести" in out, out[-600:])
        expect("сквозная: «что ты видел» — источник из изображений",
               "«кот1.ppm»" in out and "изображен" in out, out[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def check_speed() -> None:
    """Скорость: 20 картинок 200×200 читаются быстрее секунды (сетка)."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import ppm

    root = _folder("agi_stage74s_")
    try:
        folder = root / "опыт"
        for index in range(20):
            (folder / "к{}.ppm".format(index)).write_bytes(
                ppm.build(200, 200, _solid(1, 200, 25, 25) * 40000))
        state = AppState(ram=True)
        started = time.monotonic()
        filefeed.read_new(state)
        spent = time.monotonic() - started
        expect("скорость: 20 картинок 200×200 быстрее 1 с",
               spent < 1.0 and state.album.count() == 20,
               "{:.3f} с".format(spent))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def run_all() -> None:
    """Все проверки этапа 74 — одной строкой для tools/selfcheck.py."""
    check_ppm()
    check_bmp()
    check_grid()
    check_features()
    check_album()
    check_imagefeed()
    check_vision()
    check_e2e()
    check_speed()
