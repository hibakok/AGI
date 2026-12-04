# -*- coding: utf-8 -*-
"""Проверки этапа 75 (PNG как опыт: ступень R7 — шаг 2).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage74_check.py. Способность этапа — шаг 2 ступени R7 «Зрение:
изображения как опыт»: PNG — самый ходовой реальный формат — читается
своим декодером чистого Python (zlib стандартной библиотеки): фильтры
0–4 распаковываются по спецификации, прозрачные пиксели честно не
видны, CRC чанков проверяется. Проверяются: декодер (фильтры,
серый/RGB, CRC, битые файлы, потолок пикселей), реестр (.png в
DECODERS, load по суффиксу), папка опыта (PNG читается и классом
называется как PPM/BMP), сквозной живой запуск. Запускается всё
вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import struct
import tempfile
import time
import zlib
from pathlib import Path

from checklib import expect, repl_learn


def _folder(prefix: str = "agi_stage75_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


def _solid(size: int, red: int, green: int, blue: int) -> list:
    """Однотонная картинка size×size — класс без шума."""
    return [(red, green, blue)] * (size * size)


def _red(width: int, height: int, noise: int = 0) -> list:
    """«Красная» картинка с шумом — класс узнаваем, но не одинаков."""
    out = []
    for row in range(height):
        for col in range(width):
            other = 20 + ((row * 3 + col * 5) % (noise + 1))
            out.append((min(200 + (row % 5) * 10, 255), other, other))
    return out


def _blue(width: int, height: int, noise: int = 0) -> list:
    """«Синяя» картинка с тем же шумом — второй класс."""
    out = []
    for row in range(height):
        for col in range(width):
            other = 20 + ((row * 3 + col * 5) % (noise + 1))
            out.append((other, other, min(200 + (row % 5) * 10, 255)))
    return out


def check_decode() -> None:
    """Декодер PNG: все фильтры 0–4 распаковываются одинаково верно."""
    from agi.perception import png

    pixels = _red(8, 6, 5)
    for filt in (0, 1, 2, 3, 4):
        data = png.build(8, 6, pixels, filt=filt)
        picture = png.decode(data)
        ok = picture is not None and picture.pixels == pixels
        expect("png: фильтр {} распаковывается верно".format(filt),
               ok, str(picture and picture.pixels[:3]))

    gray = png.build(4, 4, _solid(4, 96, 200, 30), color=0)
    picture = png.decode(gray)
    expect("png: серый канал — тройкой",
           picture is not None and picture.pixels[0] == (96, 96, 96),
           str(picture and picture.pixels[0]))

    # Сетка: большая картинка (внутри потолка PNG) — проба по шагу.
    wide = png.build(600, 400, _solid(1, 10, 200, 30) * 240000)
    picture = png.decode(wide, 5, 5)
    expect("png: сетка берёт пробу",
           picture is not None and picture.sampled < picture.total
           and picture.total == 240000,
           str(picture and (picture.total, picture.sampled)))


def check_honesty() -> None:
    """Честные границы: битые файлы, потолок, чужие параметры — None."""
    import struct
    import zlib

    from agi.perception import png

    good = png.build(4, 4, _solid(4, 1, 2, 3))
    expect("png: чужая подпись — None",
           png.decode(b"NOT A PNG AT ALL" + good) is None)
    broken_crc = bytearray(good)
    broken_crc[40] ^= 0xFF  # испортили CRC чанка IDAT
    expect("png: битый CRC — None", png.decode(bytes(broken_crc)) is None)
    cut = good[:len(good) - 12]  # обрезали IEND
    expect("png: без IEND — None", png.decode(cut) is None)

    # Подделка IHDR с ВЕРНЫМ CRC: глубина 16 и неизвестный метод
    # чересстрочности (2 — не бывает) — декодер обязан отказаться
    # честно (данные после IHDR те же). Сама чересстрочность Adam7
    # (1) с этапа 79 ПОНИМАЕТСЯ — её проверки живут в stage79_check.
    idat_start = good.index(b"IDAT") - 4
    tail = good[idat_start:]

    def _forged(depth: int, interlace: int) -> bytes:
        body = struct.pack(">IIBBBBB", 4, 4, depth, 2, 0, 0, interlace)
        return (png._SIGNATURE
                + struct.pack(">I", len(body)) + b"IHDR" + body
                + struct.pack(">I", zlib.crc32(b"IHDR" + body) & 0xFFFFFFFF)
                + tail)

    expect("png: неизвестная чересстрочность (2) — None",
           png.decode(_forged(8, 2)) is None)
    expect("png: глубина 16 бит — None", png.decode(_forged(16, 0)) is None)

    huge = png.build(800, 700, _solid(1, 1, 2, 3) * 560000)
    expect("png: выше потолка пикселей — None", png.decode(huge) is None)


def check_registry() -> None:
    """Реестр: .png зарегистрирован, load читает PNG по суффиксу."""
    from agi.perception import image, png

    expect("реестр: .png в DECODERS", ".png" in image.DECODERS)
    root = _folder("agi_stage75r_")
    try:
        path = root / "опыт" / "кот1.png"
        path.write_bytes(png.build(16, 16, _red(16, 16, 4)))
        picture = image.load(path)
        expect("реестр: load читает PNG по суффиксу",
               picture is not None and picture.pixels[0][0] > 150,
               str(picture and picture.pixels[0]))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_experience() -> None:
    """PNG — опыт: папка читает, класс из разговора, классификация."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import png

    root = _folder("agi_stage75e_")
    try:
        (root / "опыт" / "кот1.png").write_bytes(
            png.build(16, 16, _red(16, 16, 4)))
        (root / "опыт" / "собака1.png").write_bytes(
            png.build(16, 16, _blue(16, 16, 4)))
        (root / "опыт" / "новая.png").write_bytes(
            png.build(20, 12, _red(20, 12, 4)))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("опыт: PNG-картинки посмотрены",
               state.album.count() == 3 and "кот1.png" in report,
               report[:200])
        repl_learn("кот1 это кот", state)
        repl_learn("собака1 это собака", state)
        reply, reason, _ = repl_learn("что на картинке новая", state)
        expect("опыт: PNG классифицируется по похожести",
               "«кот»" in reply and "похожа" in reply, reply[:200])
        expect("опыт: «почему» называет вывод",
               "вывод по похожести" in reason, reason[:120])
        reply, _, _ = repl_learn("что ты видел про кот", state)
        expect("опыт: «что ты видел» видит PNG",
               "кот1.png" in reply, reply[:150])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 75): PNG живым запуском — сценарий R7."""
    import subprocess
    import sys

    from agi.perception import png

    root = _folder("agi_stage75e2_")
    saved = os.environ.get("AGI_DATA")
    try:
        folder = root / "опыт"
        (folder / "кот1.png").write_bytes(png.build(16, 16, _red(16, 16, 4)))
        (folder / "собака1.png").write_bytes(
            png.build(16, 16, _blue(16, 16, 4)))
        (folder / "новая.png").write_bytes(png.build(16, 16, _red(16, 16, 3)))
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
        proc.stdin.write("выход\n")
        proc.stdin.flush()
        out, err = proc.communicate(timeout=30)
        expect("сквозная: живой запуск с PNG чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер смотрит PNG",
               "кот1.png" in banner and "посмотрел картинку" in banner,
               banner[:300])
        expect("сквозная: PNG-новинка получает верный класс",
               "«кот»" in out and "вывод по похожести" in out, out[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def check_speed() -> None:
    """Скорость: 20 PNG 200×200 читаются быстрее секунды."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import png

    root = _folder("agi_stage75s_")
    try:
        for index in range(20):
            (root / "опыт" / "к{}.png".format(index)).write_bytes(
                png.build(200, 200, _solid(1, 200, 25, 25) * 40000))
        state = AppState(ram=True)
        started = time.monotonic()
        filefeed.read_new(state)
        spent = time.monotonic() - started
        expect("скорость: 20 PNG 200×200 быстрее 1 с",
               spent < 1.0 and state.album.count() == 20,
               "{:.3f} с".format(spent))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def run_all() -> None:
    """Все проверки этапа 75 — одной строкой для tools/selfcheck.py."""
    check_decode()
    check_honesty()
    check_registry()
    check_experience()
    check_e2e()
    check_speed()
