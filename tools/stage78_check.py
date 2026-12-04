# -*- coding: utf-8 -*-
"""Проверки этапа 78 (PNG с палитрой и серое с альфой: ступень R7 — шаг 5).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage77_check.py. Способность этапа — зрение понимает ещё два
вида PNG: ПАЛИТРА (тип 3 — индексы в таблице PLTE, чанк tRNS задаёт
прозрачность записей) и СЕРЫЙ С АЛЬФОЙ (тип 4). До этапа 78 честные
границы (обе — отказ None): палитровые PNG — иконки, скриншоты,
диаграммы — реальный мир картинок, теперь они тоже опыт. Проверяются:
декодер (палитра восстанавливает цвета, tRNS делает записи честно
невидимыми, серое с альфой видит тройкой), честные границы (индекс
вне палитры, PLTE после данных, длина PLTE не кратна трём, палитра
у не-палитрового файла, палитровый файл без PLTE — None; прежние
отказы чересстрочности/16 бит/CRC живы), живой опыт из папки
(палитровая картинка классифицируется теми же кирпичиками — единое
восприятие) и сквозной живой запуск. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from checklib import expect, repl_learn


def _folder(prefix: str = "agi_stage78_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


_RED = (200, 30, 30)
_BLUE = (30, 30, 200)
_BACK = (250, 240, 230)


def check_palette_decode() -> None:
    """Декодер: палитра восстанавливает цвета, tRNS честно прячет."""
    from agi.perception import png

    # Палитра без прозрачности: цвета восстанавливаются по индексам.
    data = png.build(4, 4, [_RED, _BLUE] * 8, color=3)
    picture = png.decode(data)
    expect("палитра: цвета восстановлены по индексам",
           picture is not None and picture.pixels[0] == _RED
           and picture.pixels[1] == _BLUE, str(picture and picture.pixels[:2]))
    expect("палитра: размеры честны",
           picture.width == 4 and picture.height == 4
           and picture.sampled == 16 == picture.total, "")

    # tRNS: запись с альфой 0 честно не видна (числа просмотра отражают).
    data = png.build(4, 4, [_RED, _BLUE] * 8, color=3,
                     palette=[_RED + (255,), _BLUE + (0,)],
                     transparencies=[255, 0])
    picture = png.decode(data)
    expect("палитра: tRNS — прозрачная запись не видна",
           picture is not None and len(picture.pixels) == 8
           and picture.total == 16, "")
    expect("палитра: видны только непрозрачные",
           picture is not None and all(p == _RED for p in picture.pixels),
           str(picture and picture.pixels[:4]))

    # Фильтры работают и на палитровых данных (индексы — те же байты).
    for filt in (0, 1, 2, 3, 4):
        data = png.build(4, 4, [_RED, _BLUE] * 8, color=3, filt=filt)
        picture = png.decode(data)
        expect("палитра: фильтр {} распаковывается".format(filt),
               picture is not None and picture.pixels[0] == _RED
               and picture.pixels[1] == _BLUE, str(filt))


def check_gray_alpha_decode() -> None:
    """Декодер: серый с альфой — тройкой, прозрачное не видно."""
    from agi.perception import png

    data = png.build(2, 2, [(100, 100, 100, 255), (50, 50, 50, 0)] * 2,
                     color=4)
    picture = png.decode(data)
    expect("серое с альфой: тройкой и только непрозрачное",
           picture is not None and len(picture.pixels) == 2
           and picture.pixels[0] == (100, 100, 100)
           and picture.total == 4, str(picture and picture.pixels))


def check_honesty() -> None:
    """Честные границы: битые палитровые файлы — None, прежние отказы живы."""
    import struct
    import zlib

    from agi.perception import png

    # Палитровый файл без PLTE — не по форме.
    pal = png.build(4, 4, [_RED] * 16, color=3,
                    palette=[_RED + (255,)])
    at = pal.index(b"PLTE") - 4
    length = struct.unpack(">I", pal[at:at + 4])[0]
    no_plte = pal[:at] + pal[at + 8 + length + 4:]
    expect("палитра: файл без PLTE — None",
           png.decode(no_plte) is None, "")

    # PLTE у не-палитрового файла (тип 2) — не по форме.
    rgb = png.build(2, 2, [_RED] * 4, color=2)
    plte_chunk = pal[at:at + 8 + length + 4]
    insert = rgb.index(b"IDAT") - 4
    expect("палитра: PLTE у RGB-файла — None",
           png.decode(rgb[:insert] + plte_chunk + rgb[insert:]) is None, "")

    # Длина PLTE не кратна трём — не по форме (пересобираем чанк с CRC).
    body = b"\x01\x02"  # 2 байта — не кратна 3
    head = struct.pack(">I", len(body)) + b"PLTE"
    fake = (head + body
            + struct.pack(">I", zlib.crc32(b"PLTE" + body) & 0xFFFFFFFF))
    insert = pal.index(b"IDAT") - 4
    expect("палитра: длина PLTE не кратна трём — None",
           png.decode(pal[:insert] + fake + pal[insert:]) is None, "")

    # Индекс за пределами таблицы — не по форме: файл с таблицей
    # из ОДНОЙ записи, но пикселями-индексами 0 и 1 (строитель такой
    # не собирает — чанк PLTE пересобираем руками с честным CRC).
    small = png.build(2, 2, [_RED, _BLUE] * 2, color=3)
    at = small.index(b"PLTE") - 4
    length = struct.unpack(">I", small[at:at + 4])[0]
    body = bytes(_RED)  # одна запись — индекс 1 вне таблицы
    head = struct.pack(">I", len(body)) + b"PLTE"
    one = (small[:at] + head + body
           + struct.pack(">I", zlib.crc32(b"PLTE" + body) & 0xFFFFFFFF)
           + small[at + 8 + length + 4:])
    expect("палитра: индекс вне таблицы — None",
           png.decode(one) is None, "")

    # Прежние честные границы живы: 16 бит, битый CRC; чересстрочность
    # с этапа 79 ПОНИМАЕТСЯ (Adam7 — stage79_check), честный отказ
    # остался для неизвестного метода (2 — не бывает).
    good = png.build(4, 4, [_RED] * 16)
    idat_start = good.index(b"IDAT") - 4
    tail = good[idat_start:]

    def _forged(depth: int, interlace: int) -> bytes:
        body = struct.pack(">IIBBBBB", 4, 4, depth, 2, 0, 0, interlace)
        return (png._SIGNATURE
                + struct.pack(">I", len(body)) + b"IHDR" + body
                + struct.pack(">I", zlib.crc32(b"IHDR" + body) & 0xFFFFFFFF)
                + tail)

    expect("палитра: неизвестная чересстрочность (2) — None",
           png.decode(_forged(8, 2)) is None, "")
    expect("палитра: 16 бит по-прежнему — None",
           png.decode(_forged(16, 0)) is None, "")
    broken = bytearray(good)
    broken[40] ^= 0xFF
    expect("палитра: битый CRC по-прежнему — None",
           png.decode(bytes(broken)) is None, "")


def check_experience() -> None:
    """Живой опыт: палитровая картинка — теми же кирпичиками классов."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import png

    root = _folder()
    try:
        op = root / "опыт"
        # Палитровые картинки двух классов: красные и синие круги.
        (op / "круг1.png").write_bytes(png.build(16, 16, [
            _RED if (r + c) % 8 < 4 else _BACK
            for r in range(16) for c in range(16)], color=3))
        (op / "круг2.png").write_bytes(png.build(12, 12, [
            _RED if (r + c) % 6 < 3 else _BACK
            for r in range(12) for c in range(12)], color=3))
        (op / "пёс1.png").write_bytes(png.build(16, 16, [
            _BLUE if (r * c) % 7 < 3 else _BACK
            for r in range(16) for c in range(16)], color=3))
        (op / "новая.png").write_bytes(png.build(18, 18, [
            _RED if (r + c) % 9 < 4 else _BACK
            for r in range(18) for c in range(18)], color=3))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("опыт: палитровые PNG посмотрены",
               state.album.count() == 4 and "круг1.png" in report,
               report[:200])
        repl_learn("круг1 это круг", state)
        repl_learn("круг2 это круг", state)
        repl_learn("пёс1 это пёс", state)
        reply, reason, _ = repl_learn("что на картинке новая", state)
        expect("опыт: палитровая новинка — верный класс (2 примера)",
               "«круг»" in reply and "скорее уверен" in reply
               or "«круг»" in reply, reply[:200])
        expect("опыт: «почему» честен по-прежнему",
               "вывод по похожести" in reason, reason[:120])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 78): палитровый PNG живым запуском."""
    from agi.perception import png

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage78e_"))
    try:
        op = root / "опыт"
        op.mkdir()
        (op / "кот1.png").write_bytes(png.build(16, 16, [
            _RED if (r + c) % 8 < 4 else _BACK
            for r in range(16) for c in range(16)], color=3))
        (op / "пёс1.png").write_bytes(png.build(16, 16, [
            _BLUE if (r * c) % 7 < 3 else _BACK
            for r in range(16) for c in range(16)], color=3))
        (op / "новая.png").write_bytes(png.build(20, 12, [
            _RED if (r + c) % 8 < 4 else _BACK
            for r in range(12) for c in range(20)], color=3))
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
        expect("сквозная: живой запуск с палитрой чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер смотрит палитровый PNG",
               "кот1.png" in banner and "посмотрел картинку" in banner,
               banner[:300])
        replies = [line for line in out.splitlines()
                   if "Агни>" in line and "На картинке" in line]
        answer = replies[-1] if replies else ""
        expect("сквозная: палитровая новинка получает класс",
               "«кот»" in answer and "вывод по похожести" in answer,
               answer[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 78 одной функцией (прецедент stage77)."""
    check_palette_decode()
    check_gray_alpha_decode()
    check_honesty()
    check_experience()
    check_e2e()
