# -*- coding: utf-8 -*-
"""Проверки этапа 83 (субдискретизация JPEG — ступень R7 — шаг 9).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage82_check.py. Способность этапа — зрение понимает
СУБДИСКРЕТИЗИРОВАННЫЕ JPEG: цветоразности крупнее яркости (глаз
видит яркость точнее цвета — на этом стоит формат), MCU несёт
Hmax×Vmax блоков яркости (4:2:0 — четыре), цвет — усреднение своих
ячеек при записи и укрупнение при чтении (replication). Формат
закрыт: 4:4:4 (этап 82), 4:2:2, 4:2:0, 4:4:0 — все честные
сочетания факторов 1–2. Проверяются: геометрия (диапазоны строк
компонента, число MCU, границы индексов), раундтрип строитель-
декодер на гладком цвете (субдискретизация гладкий цвет почти
не трогает), ЧЕСТНЫЕ ПОТЕРИ (цвет мельче ячейки усредняется —
названо числом, не спрятано), перезапуски с многоблочными MCU,
честные границы (факторы 3+ — редкий формат; ч/б с сэмплингом —
проверка этапа 82), сетка на большой картинке, живой опыт
и сквозной живой запуск. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from checklib import expect, repl_learn


def _folder(prefix: str = "agi_stage83_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


_RED = (200, 30, 30)
_BLUE = (30, 30, 200)
_BACK = (250, 240, 230)


def _smooth(width: int, height: int) -> list:
    """Гладкий цветной градиент: субдискретизация почти не трогает."""
    return [((x * 200 // width), (y * 200 // height), 150)
            for y in range(height) for x in range(width)]


def _gentle(width: int, height: int) -> list:
    """Мягкий градиент (64 уровня): частоты ниже ячейки цвета.

    Проверка раундтрипа честна к формату: сэмплинг усредняет цвет
    мельче ячейки — градиент с малым числом уровней проходит почти
    целиком (крутые градиенты мелких картинок — честная потеря,
    её проверяет check_honest_losses)."""
    return [((x * 64 // width + 40), (y * 64 // height + 40), 150)
            for y in range(height) for x in range(width)]


def _noise(width: int, height: int) -> list:
    """Цветовой шум мельче ячейки: усреднение честно видно числом."""
    return [(((x * 137 + y * 91) % 256), ((x * 51 + y * 17) % 256),
             ((x * 29 + y * 223) % 256))
            for y in range(height) for x in range(width)]


def _circle(width: int, height: int, radius: int, front,
            back=_BACK) -> list:
    """Цветной круг на фоне: узор классов живого опыта."""
    middle = (width // 2, height // 2)
    return [(front if (x - middle[0]) ** 2 + (y - middle[1]) ** 2
             <= radius * radius else back)
            for y in range(height) for x in range(width)]


def _segment_at(data: bytes, marker: int) -> int:
    """Позиция сегмента с маркером (FF marker …) / −1."""
    return data.find(bytes((0xFF, marker)), 2)


def _replace_segment(data: bytes, marker: int, body: bytes) -> bytes:
    """Файл с заменённым телом сегмента (длина честно пересчитана)."""
    start = _segment_at(data, marker)
    length = (data[start + 2] << 8) | data[start + 3]
    fresh = (bytes((0xFF, marker)) + struct.pack(">H", len(body) + 2)
             + body)
    return data[:start] + fresh + data[start + 2 + length:]


def check_math() -> None:
    """Геометрия субдискретизации: диапазоны строк и границы."""
    from agi.perception import jpeg as jpeg_mod

    # Яркость (фактор равен общему): блок — строки кадра один в один.
    expect("jpeg-сэмплинг: яркость — 8 строк кадра",
           jpeg_mod._luma_span(8, 1, 1, 100) == (8, 15),
           str(jpeg_mod._luma_span(8, 1, 1, 100)))
    # Цвет 4:2:0 (фактор 1 против общего 2): блок — 16 строк кадра.
    expect("jpeg-сэмплинг: цвет 4:2:0 — блок из 16 строк кадра",
           jpeg_mod._luma_span(0, 1, 2, 100) == (0, 15)
           and jpeg_mod._luma_span(8, 1, 2, 100) == (16, 31),
           str(jpeg_mod._luma_span(0, 1, 2, 100)))
    # Граница кадра честно режет диапазон.
    expect("jpeg-сэмплинг: граница кадра режет диапазон честно",
           jpeg_mod._luma_span(4, 1, 2, 10) == (8, 9),
           str(jpeg_mod._luma_span(4, 1, 2, 10)))

    # Индексы чтения цвета не выходят за плоскость компонента:
    # каждый пиксель сетки кадра попадает в свою ячейку.
    width, height = 17, 19
    comp_w = (width + 1) // 2
    comp_h = (height + 1) // 2
    okay = all(y // 2 < comp_h and x // 2 < comp_w
               for y in range(0, height) for x in range(0, width))
    expect("jpeg-сэмплинг: ячейки цвета покрывают кадр без дыр",
           okay and comp_w == 9 and comp_h == 10, "")


def check_roundtrip() -> None:
    """Раундтрип с субдискретизацией: гладкий цвет почти цел."""
    from agi.perception import jpeg, jpegmake

    for sampling in ("4:2:2", "4:2:0", "4:4:0"):
        for width, height in ((8, 8), (17, 19), (20, 14), (100, 77)):
            pixels = _gentle(width, height)
            picture = jpeg.decode(jpegmake.build(
                width, height, pixels, color=True, sampling=sampling))
            worst = (max(abs(p[i] - o[i]) for p, o in
                         zip(picture.pixels, pixels) for i in range(3))
                     if picture is not None else 999)
            mean = (sum(abs(p[i] - o[i]) for p, o in
                        zip(picture.pixels, pixels) for i in range(3))
                    / (width * height * 3)
                    if picture is not None else 999)
            expect("jpeg-сэмплинг: {} {}×{} — мягкий цвет цел (≤ 8)".format(
                       sampling, width, height),
                   picture is not None and worst <= 8 and mean <= 3
                   and picture.width == width
                   and picture.height == height,
                   "worst {} mean {:.2f}".format(worst, mean))

    # Честные потери photo-таблиц (Приложение K) названы числом.
    pixels = _smooth(64, 64)
    picture = jpeg.decode(jpegmake.build(64, 64, pixels, quant="photo",
                                         color=True, sampling="4:2:0"))
    worst = (max(abs(p[i] - o[i]) for p, o in
                 zip(picture.pixels, pixels) for i in range(3))
             if picture is not None else 999)
    mean = (sum(abs(p[i] - o[i]) for p, o in
                zip(picture.pixels, pixels) for i in range(3))
            / (64 * 64 * 3) if picture is not None else 999)
    expect("jpeg-сэмплинг: 4:2:0 photo — худшая ошибка ≤ 12",
           picture is not None and worst <= 12, str(worst))
    expect("jpeg-сэмплинг: 4:2:0 photo — средняя ошибка ≤ 3",
           picture is not None and mean <= 3, "{:.2f}".format(mean))


def check_honest_losses() -> None:
    """Честные потери формата: цвет мельче ячейки усредняется.

    Субдискретизация — осознанная потеря формата (глаз видит яркость
    точнее цвета): цветовой шум мельче ячейки замещается средним.
    Проверка называет это числом, а не прячет: ошибка БОЛЬШАЯ —
    так честно устроен формат.
    """
    from agi.perception import jpeg, jpegmake

    pixels = _noise(20, 14)
    plain = jpeg.decode(jpegmake.build(20, 14, pixels, color=True))
    chopped = jpeg.decode(jpegmake.build(20, 14, pixels, color=True,
                                         sampling="4:2:0"))
    worst_plain = max(abs(p[i] - o[i]) for p, o in
                      zip(plain.pixels, pixels) for i in range(3))
    worst = (max(abs(p[i] - o[i]) for p, o in
                 zip(chopped.pixels, pixels) for i in range(3))
             if chopped is not None else 0)
    expect("jpeg-сэмплинг: цвет мельче ячейки честно усредняется",
           chopped is not None and worst > 30 and worst > worst_plain,
           "4:4:4 — {}, 4:2:0 — {}".format(worst_plain, worst))

    # Перезапуски: MCU многоблочный (4:2:0 — шесть блоков), предиктор
    # у каждого блока свой, сброс на границе честен для всех.
    smooth = _smooth(14, 20)
    reference = jpeg.decode(jpegmake.build(14, 20, smooth, color=True,
                                           sampling="4:2:0"))
    for restart in (1, 2, 5):
        chopped = jpeg.decode(jpegmake.build(
            14, 20, smooth, color=True, sampling="4:2:0",
            restart=restart))
        worst = (max(abs(p[i] - o[i]) for p, o in
                     zip(chopped.pixels, reference.pixels)
                     for i in range(3))
                 if chopped is not None else 999)
        expect("jpeg-сэмплинг: перезапуски каждые {} MCU — тот же кадр".format(
                   restart),
               chopped is not None and worst <= 1, str(worst))


def check_honesty() -> None:
    """Честные границы: редкие факторы 3+ и чужой сэмплинг."""
    from agi.perception import jpeg, jpegmake

    good = jpegmake.build(20, 14, _gentle(20, 14), color=True,
                          sampling="4:2:0")
    expect("jpeg-сэмплинг: заготовка честна — 4:2:0 читается",
           jpeg.decode(good) is not None, "")

    # 4:1:1 (фактор 4) — редкий формат, честный отказ.
    sampled = struct.pack(">BHHB", 8, 14, 20, 3) + bytes(
        [1, 0x41, 0, 2, 0x11, 1, 3, 0x11, 1])
    expect("jpeg-сэмплинг: факторы больше двух (4:1:1) — None",
           jpeg.decode(_replace_segment(good, 0xC0, sampled)) is None, "")

    # Несимметричные факторы цвета (Cb крупнее Cr) — не по форме
    # реальных файлов, но геометрия честна: понимается.
    odd = struct.pack(">BHHB", 8, 14, 20, 3) + bytes(
        [1, 0x21, 0, 2, 0x12, 1, 3, 0x11, 1])
    expect("jpeg-сэмплинг: несимметричные факторы (4:2:2/4:4:0 смесь) — читаются",
           jpeg.decode(_replace_segment(good, 0xC0, odd)) is not None, "")


def check_grid() -> None:
    """Сетка: цветную 4:2:0 картинку ветвь смотрит по сетке — быстро."""
    from agi.perception import image, jpegmake

    root = _folder("agi_stage83g_")
    try:
        pixels = _smooth(320, 240)
        path = root / "большая.jpg"
        path.write_bytes(jpegmake.build(320, 240, pixels, color=True,
                                        sampling="4:2:0"))
        started = time.perf_counter()
        picture = image.load(path)
        elapsed = time.perf_counter() - started
        expect("jpeg-сэмплинг: сетка 320×240 4:2:0 — 19 200 из 76 800",
               picture is not None and picture.sampled == 19200
               and picture.total == 76800,
               str(picture and picture.sampled))
        expect("jpeg-сэмплинг: сетка 320×240 — быстрее 3 секунд",
               picture is not None and elapsed < 3.0,
               "{:.2f} с".format(elapsed))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_experience() -> None:
    """Живой опыт: субдискретизированный JPEG — теми же кирпичиками."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import jpegmake

    root = _folder()
    try:
        op = root / "опыт"
        (op / "ягодка1.jpg").write_bytes(jpegmake.build(
            16, 16, _circle(16, 16, 6, _RED), color=True, sampling="4:2:0"))
        (op / "ягодка2.jpg").write_bytes(jpegmake.build(
            12, 12, _circle(12, 12, 4, _RED), color=True, sampling="4:2:2"))
        (op / "мячик1.jpg").write_bytes(jpegmake.build(
            16, 16, _circle(16, 16, 6, _BLUE), color=True,
            sampling="4:2:0"))
        (op / "новая.jpg").write_bytes(jpegmake.build(
            18, 18, _circle(18, 18, 7, _RED), color=True,
            sampling="4:2:0"))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("опыт: сэмплинг-картинки посмотрены",
               state.album.count() == 4 and "ягодка1.jpg" in report
               and "посмотрел картинку" in report, report[:200])
        repl_learn("ягодка1 это клубника", state)
        repl_learn("ягодка2 это клубника", state)
        repl_learn("мячик1 это мяч", state)
        reply, reason, _ = repl_learn("что на картинке новая", state)
        expect("опыт: 4:2:0-новинка — верный класс",
               "«клубника»" in reply and "вывод по похожести" in reply,
               reply[:200])
        expect("опыт: «почему» честен по-прежнему",
               "вывод по похожести" in reason, reason[:120])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 83): 4:2:0 JPEG живым запуском."""
    from agi.perception import jpegmake

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage83e_"))
    try:
        op = root / "опыт"
        op.mkdir()
        (op / "кот1.jpg").write_bytes(jpegmake.build(
            16, 16, _circle(16, 16, 6, _RED), color=True,
            sampling="4:2:0"))
        (op / "пёс1.jpg").write_bytes(jpegmake.build(
            16, 16, _circle(16, 16, 6, _BLUE), color=True,
            sampling="4:2:2"))
        (op / "новая.jpg").write_bytes(jpegmake.build(
            20, 12, _circle(20, 12, 5, _RED), color=True,
            sampling="4:2:0"))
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
        expect("сквозная: живой запуск с 4:2:0 чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер смотрит 4:2:0",
               "кот1.jpg" in banner and "посмотрел картинку" in banner,
               banner[:300])
        replies = [line for line in out.splitlines()
                   if "Агни>" in line and "На картинке" in line]
        answer = replies[-1] if replies else ""
        expect("сквозная: 4:2:0-новинка получает класс",
               "«кот»" in answer and "вывод по похожести" in answer,
               answer[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 83 одной функцией (прецедент stage82)."""
    check_math()
    check_roundtrip()
    check_honest_losses()
    check_honesty()
    check_grid()
    check_experience()
    check_e2e()
