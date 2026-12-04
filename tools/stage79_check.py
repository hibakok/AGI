# -*- coding: utf-8 -*-
"""Проверки этапа 79 (чересстрочность PNG — Adam7: ступень R7 — шаг 6).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage78_check.py. Способность этапа — зрение понимает
ЧЕРЕССТРОЧНЫЕ PNG (Adam7): семь волн решётками 8×8…1×2, картинка
приходит по кускам (формат придуман для медленных линий — верх виден
до конца файла), каждая волна со своими фильтрами 0–4. До этапа 79 —
честный отказ. Проверяются: геометрия волн (семь волн накрывают
тайл 8×8 ровно 64 пикселями — 1+1+2+4+8+16+32, без дыр и наложений),
декодер (волны собираются в тот же кадр, что строки: все цветовые
типы, нечётные размеры, фильтры), ЭТАЛОН (чересстрочный файл, собранный
НЕ строителем png.build, а по классической картинке-разбивке 8×8
из спецификации — декодер сверяется с внешним порядком, не с самим
собой), честные границы (обрезанная волна, неизвестный метод
чересстрочности, 16 бит — None), прозрачность честна и в волнах,
живой опыт из папки (чересстрочная картинка классифицируется теми
же кирпичиками — единое восприятие) и сквозной живой запуск.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

from checklib import expect, repl_learn


def _folder(prefix: str = "agi_stage79_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


_RED = (200, 30, 30)
_BLUE = (30, 30, 200)
_BACK = (250, 240, 230)


def _stripes(width: int, height: int, front, back) -> list:
    """Полосатая картинка: соседние строки разные — фильтрам есть что сжимать."""
    return [front if r % 2 == 0 else back
            for r in range(height) for _c in range(width)]


# Классическая разбивка 8×8 из спецификации PNG: номер волны для
# пикселя (x%8, y%8). Эталон для проверки геометрии — представление
# стандарта, независимое от таблицы шагов в png.py: если таблица
# и картинка расходятся, проверки ниже падают.
_TILE = [
    [1, 6, 4, 6, 2, 6, 4, 6],
    [7, 7, 7, 7, 7, 7, 7, 7],
    [5, 6, 5, 6, 5, 6, 5, 6],
    [7, 7, 7, 7, 7, 7, 7, 7],
    [3, 6, 4, 6, 3, 6, 4, 6],
    [7, 7, 7, 7, 7, 7, 7, 7],
    [5, 6, 5, 6, 5, 6, 5, 6],
    [7, 7, 7, 7, 7, 7, 7, 7],
]


def check_pattern() -> None:
    """Геометрия: семь волн накрывают кадр ровно один раз каждый пиксель."""
    from agi.perception import png

    # Тайл 8×8 — без дыр и наложений: 64 пикселя покрыты 64 раза.
    seen = set()
    for x0, y0, step_x, step_y, cols, rows in png._pass_shapes(8, 8):
        for r in range(rows):
            for c in range(cols):
                seen.add((x0 + c * step_x, y0 + r * step_y))
    expect("adam7: волны накрывают 8×8 ровно 64 раза",
           len(seen) == 64, str(len(seen)))

    # Нечётные размеры: 5×3 = 15 пикселей — все покрыты.
    seen = set()
    for x0, y0, step_x, step_y, cols, rows in png._pass_shapes(5, 3):
        for r in range(rows):
            for c in range(cols):
                seen.add((x0 + c * step_x, y0 + r * step_y))
    expect("adam7: волны накрывают 5×3 целиком",
           len(seen) == 15, str(len(seen)))


def check_roundtrip() -> None:
    """Декодер: волны собираются в тот же кадр, что строки (все типы)."""
    from agi.perception import png

    cases = [
        (5, 3, _stripes(5, 3, _RED, _BLUE), 2),   # RGB
        (5, 3, _stripes(5, 3, _RED, _BLUE), 0),   # серый
        (9, 7, _stripes(9, 7, _RED, _BLUE), 2),  # больше волн задето
        (2, 2, _stripes(2, 2, _RED, _BLUE), 2),  # крошка: 3 пикселя в волнах
        (1, 1, [_RED], 2),                       # одна волна, один пиксель
        (5, 3, [p + (255,) for p in _stripes(5, 3, _RED, _BLUE)], 6),  # RGBA
        (5, 3, [p + (255,) for p in _stripes(5, 3, _RED, _BLUE)], 4),  # я+а
        (7, 9, _stripes(7, 9, _RED, _BLUE), 3),   # палитра
    ]
    for width, height, pixels, color in cases:
        lined = png.decode(png.build(width, height, pixels, color=color))
        waved = png.decode(png.build(width, height, pixels, color=color,
                                     interlace=True))
        expect("adam7: {}×{} тип {} — тот же кадр, что строками".format(
                   width, height, color),
               lined is not None and waved is not None
               and lined.pixels == waved.pixels, "")

    # Фильтры работают и в волнах: соседями фильтра становятся соседи
    # ВОЛНЫ (по спецификации каждая сжималась сама по себе).
    pixels = _stripes(9, 7, _RED, _BLUE)
    for filt in (0, 1, 2, 3, 4):
        data = png.build(9, 7, pixels, filt=filt, interlace=True)
        picture = png.decode(data)
        expect("adam7: фильтр {} в волнах распаковывается".format(filt),
               picture is not None and list(picture.pixels) == pixels,
               str(filt))


def check_reference() -> None:
    """Эталон: чересстрочный файл собран НЕ строителем, а по картинке 8×8.

    Сверка декодера с внешним порядком волн (классическая разбивка
    тайла из спецификации): пиксели волн раскладывает картинка _TILE,
    не таблица строителя. Расхождение — ошибка геометрии.
    """
    from agi.perception import png

    def reference(width: int, height: int, pixels: list) -> bytes:
        """Чересстрочный PNG (фильтр 0) по картинке тайла."""
        passes = {p: [] for p in range(1, 8)}
        cols = {p: 0 for p in range(1, 8)}
        for y in range(height):
            row_passes = {}
            for x in range(width):
                p = _TILE[y % 8][x % 8]
                row_passes.setdefault(p, []).append(pixels[y * width + x])
            for p in sorted(row_passes):
                passes[p].append(row_passes[p])
                cols[p] = max(cols[p], len(row_passes[p]))
        raw = bytearray()
        for p in range(1, 8):
            for line in passes[p]:
                raw.append(0)
                for pixel in line:
                    raw += bytes(pixel[:3])
        body = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 1)

        def chunk(kind: bytes, payload: bytes) -> bytes:
            return (struct.pack(">I", len(payload)) + kind + payload
                    + struct.pack(">I",
                                  zlib.crc32(kind + payload) & 0xFFFFFFFF))

        return (png._SIGNATURE + chunk(b"IHDR", body)
                + chunk(b"IDAT", zlib.compress(bytes(raw)))
                + chunk(b"IEND", b""))

    for width, height in ((3, 5), (9, 7), (13, 11), (23, 8)):
        pixels = [((x * 9 + y * 13) % 256, (x * 5) % 256, (y * 7) % 256)
                  for y in range(height) for x in range(width)]
        picture = png.decode(reference(width, height, pixels))
        expect("adam7: эталон {}×{} совпал до пикселя".format(width, height),
               picture is not None and list(picture.pixels) == pixels
               and picture.width == width and picture.height == height, "")


def check_transparency() -> None:
    """Прозрачность честна и в волнах: невидимого пикселя нет."""
    from agi.perception import png

    half = [(100, 100, 100, 255), (50, 50, 50, 0)] * 18
    picture = png.decode(png.build(6, 6, half, color=6, interlace=True))
    expect("adam7: RGBA — прозрачные пиксели честно не видны",
           picture is not None and len(picture.pixels) == 18
           and picture.total == 36
           and all(p == (100, 100, 100) for p in picture.pixels), "")

    picture = png.decode(png.build(5, 3, _stripes(5, 3, _RED, _BLUE),
                                   color=3, palette=[_RED + (255,),
                                                      _BLUE + (0,)],
                                   transparencies=[255, 0], interlace=True))
    expect("adam7: палитра с tRNS — невидимые записи честны",
           picture is not None and len(picture.pixels) == 10
           and all(p == _RED for p in picture.pixels),
           str(picture and picture.pixels[:5]))


def check_honesty() -> None:
    """Честные границы: обрезанная волна и неизвестное — None."""
    import struct
    import zlib

    from agi.perception import png

    good = png.build(9, 7, _stripes(9, 7, _RED, _BLUE), interlace=True)
    expect("adam7: заготовка честна — полный поток жив",
           png.decode(good) is not None, "")

    def _reidat(data: bytes, body: bytes) -> bytes:
        """PNG с заменённым телом IDAT (длина и CRC честные)."""
        start = data.index(b"IDAT") - 4
        length = struct.unpack(">I", data[start:start + 4])[0]
        head = struct.pack(">I", len(body)) + b"IDAT"
        tail = struct.pack(">I", zlib.crc32(b"IDAT" + body) & 0xFFFFFFFF)
        return (data[:start] + head + body + tail
                + data[start + 8 + length + 4:])

    start = good.index(b"IDAT") + 4
    length = struct.unpack(">I", good[start - 4:start])[0]
    raw = zlib.decompress(good[start:start + length])
    expect("adam7: обрезанная волна — None",
           png.decode(_reidat(good, raw[:-4])) is None, "")

    # Подделка IHDR с ВЕРНЫМ CRC: 16 бит и неизвестный метод
    # чересстрочности — декодер обязан отказаться честно.
    lined = png.build(4, 4, [_RED] * 16)
    idat_start = lined.index(b"IDAT") - 4
    tail = lined[idat_start:]

    def _forged(depth: int, interlace: int) -> bytes:
        body = struct.pack(">IIBBBBB", 4, 4, depth, 2, 0, 0, interlace)
        return (png._SIGNATURE
                + struct.pack(">I", len(body)) + b"IHDR" + body
                + struct.pack(">I", zlib.crc32(b"IHDR" + body) & 0xFFFFFFFF)
                + tail)

    expect("adam7: 16 бит по-прежнему — None",
           png.decode(_forged(16, 0)) is None, "")
    expect("adam7: неизвестная чересстрочность (2) — None",
           png.decode(_forged(8, 2)) is None, "")


def check_experience() -> None:
    """Живой опыт: чересстрочная картинка — теми же кирпичиками классов."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import png

    root = _folder()
    try:
        op = root / "опыт"
        # Чересстрочные картинки двух классов: красные и синие круги.
        (op / "круг1.png").write_bytes(png.build(16, 16, [
            _RED if (r + c) % 8 < 4 else _BACK
            for r in range(16) for c in range(16)], interlace=True))
        (op / "круг2.png").write_bytes(png.build(12, 12, [
            _RED if (r + c) % 6 < 3 else _BACK
            for r in range(12) for c in range(12)], interlace=True))
        (op / "пёс1.png").write_bytes(png.build(16, 16, [
            _BLUE if (r * c) % 7 < 3 else _BACK
            for r in range(16) for c in range(16)], interlace=True))
        (op / "новая.png").write_bytes(png.build(18, 18, [
            _RED if (r + c) % 9 < 4 else _BACK
            for r in range(18) for c in range(18)], interlace=True))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("опыт: чересстрочные PNG посмотрены",
               state.album.count() == 4 and "круг1.png" in report,
               report[:200])
        repl_learn("круг1 это круг", state)
        repl_learn("круг2 это круг", state)
        repl_learn("пёс1 это пёс", state)
        reply, reason, _ = repl_learn("что на картинке новая", state)
        expect("опыт: чересстрочная новинка — верный класс",
               "«круг»" in reply, reply[:200])
        expect("опыт: «почему» честен по-прежнему",
               "вывод по похожести" in reason, reason[:120])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 79): чересстрочный PNG живым запуском."""
    from agi.perception import png

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage79e_"))
    try:
        op = root / "опыт"
        op.mkdir()
        (op / "кот1.png").write_bytes(png.build(16, 16, [
            _RED if (r + c) % 8 < 4 else _BACK
            for r in range(16) for c in range(16)], interlace=True))
        (op / "пёс1.png").write_bytes(png.build(16, 16, [
            _BLUE if (r * c) % 7 < 3 else _BACK
            for r in range(16) for c in range(16)], interlace=True,
            filt=2))
        (op / "новая.png").write_bytes(png.build(20, 12, [
            _RED if (r + c) % 8 < 4 else _BACK
            for r in range(12) for c in range(20)], interlace=True))
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            for phrase in ("кот1 это кот", "пёс1 это пёс",
                           "что на картинке новая"):
                proc.stdin.write(phrase + "\n")
                proc.stdin.flush()
                time.sleep(0.1)
            proc.stdin.write("выход\n")
            proc.stdin.flush()
            out, err = proc.communicate(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=10)
        expect("сквозная: живой запуск с чересстрочностью чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер смотрит чересстрочный PNG",
               "кот1.png" in banner and "посмотрел картинку" in banner,
               banner[:300])
        replies = [line for line in out.splitlines()
                   if "Агни>" in line and "На картинке" in line]
        answer = replies[-1] if replies else ""
        expect("сквозная: чересстрочная новинка получает класс",
               "«кот»" in answer and "вывод по похожести" in answer,
               answer[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 79 одной функцией (прецедент stage78)."""
    check_pattern()
    check_roundtrip()
    check_reference()
    check_transparency()
    check_honesty()
    check_experience()
    check_e2e()
