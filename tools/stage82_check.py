# -*- coding: utf-8 -*-
"""Проверки этапа 82 (цветной JPEG 4:4:4 — ступень R7 — шаг 8).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage81_check.py. Способность этапа — зрение понимает ЦВЕТНЫЕ
JPEG: RGB хранится как яркость и две цветоразности (YCbCr —
человеческий глаз видит яркость точнее цвета), три компонента
с раздельными таблицами квантования (яркость и цвет), блоки
чередуются по MCU (Y, Cb, Cr — порядок SOF). До этапа 82 — честный
отказ. Проверяются: математика цвета (преобразование BT.601
туда-обратно, серый пиксель — без цветоразностей), раундтрип
строитель-декодер (tight — ошибки в пределах округления DCT и цвета;
photo — честные потери названы числом), перезапуски с тремя
предикторами, честные границы (субдискретизация 4:2:0 — следующий
этап; компоненты SOS не в порядке SOF), цвет как признак классов
(красный круг и синий круг — одна форма, разные классы: решает
ЦВЕТ), живой опыт из папки и сквозной живой запуск. Запускается всё
вместе:  python tools/selfcheck.py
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


def _folder(prefix: str = "agi_stage82_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


_RED = (200, 30, 30)
_BLUE = (30, 30, 200)
_BACK = (250, 240, 230)


def _vary(width: int, height: int) -> list:
    """Цветная картинка с полным разбросом каналов (стресс округлений)."""
    return [((x * 13 + y * 29) % 256, (x * 7 + y * 11) % 256,
             (x * 3 + y * 5) % 256)
            for y in range(height) for x in range(width)]


def _smooth(width: int, height: int) -> list:
    """Гладкий цветной градиент: честные потери photo-таблицы малы."""
    return [((x * 200 // width), (y * 200 // height), 150)
            for y in range(height) for x in range(width)]


def _circle(width: int, height: int, radius: int, front, back=_BACK) -> list:
    """Цветной круг на фоне: форма одна, цвет решает."""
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
    """Математика цвета: BT.601 туда-обратно, серый — без цветоразностей."""
    from agi.perception import jpegcolor

    worst = 0
    for red in range(0, 256, 17):
        for green in range(0, 256, 19):
            for blue in range(0, 256, 23):
                back = jpegcolor.to_rgb(
                    *jpegcolor.from_rgb(red, green, blue))
                worst = max(worst, abs(back[0] - red),
                            abs(back[1] - green), abs(back[2] - blue))
    expect("jpeg-цвет: BT.601 туда-обратно — в пределах округления",
           worst <= 1, str(worst))

    for gray in (0, 128, 255):
        luma, cb, cr = jpegcolor.from_rgb(gray, gray, gray)
        back = jpegcolor.to_rgb(luma, cb, cr)
        expect("jpeg-цвет: серый {} — цветоразностей нет".format(gray),
               cb == 128 and cr == 128
               and max(abs(back[0] - gray), abs(back[1] - gray),
                       abs(back[2] - gray)) <= 1,
               "{} {} {}".format(luma, cb, cr))


def check_roundtrip() -> None:
    """Раундтрип цветной строитель-декодер: tight и photo."""
    from agi.perception import jpeg, jpegmake

    for width, height in ((8, 8), (20, 14), (100, 77)):
        pixels = _vary(width, height)
        picture = jpeg.decode(jpegmake.build(width, height, pixels,
                                              color=True))
        worst = (max(abs(p[i] - o[i]) for p, o in
                     zip(picture.pixels, pixels) for i in range(3))
                 if picture is not None else 999)
        expect("jpeg-цвет: {}×{} tight — пиксели близко (≤ 5)".format(
                   width, height),
               picture is not None and worst <= 5
               and picture.width == width and picture.height == height
               and picture.sampled == width * height, str(worst))

    pixels = _smooth(64, 64)
    picture = jpeg.decode(jpegmake.build(64, 64, pixels, quant="photo",
                                         color=True))
    worst = (max(abs(p[i] - o[i]) for p, o in
                 zip(picture.pixels, pixels) for i in range(3))
             if picture is not None else 999)
    mean = (sum(abs(p[i] - o[i]) for p, o in
                zip(picture.pixels, pixels) for i in range(3))
            / (64 * 64 * 3) if picture is not None else 999)
    expect("jpeg-цвет: photo-таблицы — худшая ошибка ≤ 8",
           picture is not None and worst <= 8, str(worst))
    expect("jpeg-цвет: photo-таблицы — средняя ошибка ≤ 3",
           picture is not None and mean <= 3, "{:.2f}".format(mean))

    # Перезапуски: предикторы у КАЖДОГО компонента свой — сброс
    # на границе честен для всех трёх, кадр тот же, что без них.
    pixels = _vary(14, 20)
    plain = jpeg.decode(jpegmake.build(14, 20, pixels, color=True))
    for restart in (1, 2, 5):
        chopped = jpeg.decode(
            jpegmake.build(14, 20, pixels, color=True, restart=restart))
        worst = (max(abs(p[i] - o[i]) for p, o in
                     zip(chopped.pixels, plain.pixels) for i in range(3))
                 if chopped is not None else 999)
        expect("jpeg-цвет: перезапуски каждые {} MCU — тот же кадр".format(
                   restart),
               chopped is not None and worst <= 1, str(worst))


def check_honesty() -> None:
    """Честные границы: субдискретизация и порядок компонентов."""
    from agi.perception import jpeg, jpegmake

    good = jpegmake.build(20, 14, _vary(20, 14), color=True)
    expect("jpeg-цвет: заготовка честна — цветной файл читается",
           jpeg.decode(good) is not None, "")

    # Сэмплинг в Ч/Б файле (один компонент с факторами 2×2) — в одном
    # компоненте сэмплинг не бывает, файл не по форме. Граница этапа 82
    # двинулась этапом 83 (субдискретизация цветного стала понятна) —
    # проверка переписана на новую границу (прецедент этапов 75/78/81).
    gray = jpegmake.build(20, 14, _vary(20, 14))
    start = _segment_at(gray, 0xC0)
    sampled = struct.pack(">BHHB", 8, 14, 20, 1) + bytes([1, 0x22, 0])
    length = (gray[start + 2] << 8) | gray[start + 3]
    forged = (gray[:start] + bytes((0xFF, 0xC0))
              + struct.pack(">H", len(sampled) + 2) + sampled
              + gray[start + 2 + length:])
    expect("jpeg-цвет: сэмплинг в ч/б файле — None (не бывает)",
           jpeg.decode(forged) is None, "")

    # Компоненты SOS не в порядке SOF — скан не по форме.
    swapped = bytes([3, 2, 0x00, 1, 0x00, 3, 0x00, 0, 63, 0])
    expect("jpeg-цвет: компоненты SOS не в порядке SOF — None",
           jpeg.decode(_replace_segment(good, 0xDA, swapped)) is None, "")

    # Двум таблицам квантования — своё место: файл с одной таблицей
    # (вторую изъяли), а SOF ссылается на обе — читать нечем.
    at = _segment_at(good, 0xDB)
    length = (good[at + 2] << 8) | good[at + 3]
    body = good[at + 4:at + 2 + length]
    half = (bytes((0xFF, 0xDB))
            + struct.pack(">H", len(body[:65]) + 2) + body[:65])
    cut = good[:at] + half + good[at + 2 + length:]
    expect("jpeg-цвет: не хватает таблицы цветоразностей — None",
           jpeg.decode(cut) is None, "")


def check_color_classes() -> None:
    """Цвет как признак: одна форма — разные классы, решает цвет."""
    from agi.perception import features, jpeg, jpegmake

    red = jpeg.decode(jpegmake.build(16, 16, _circle(16, 16, 6, _RED),
                                     color=True))
    blue = jpeg.decode(jpegmake.build(16, 16, _circle(16, 16, 6, _BLUE),
                                      color=True))
    other = jpeg.decode(jpegmake.build(20, 20, _circle(20, 20, 7, _RED),
                                       color=True))
    same = features.distance(features.of(red), features.of(other),
                             features.shape(red), features.shape(other))
    other_shape = features.distance(features.of(red), features.of(blue),
                                    features.shape(red), features.shape(blue))
    expect("jpeg-цвет: красный круг ближе красного круга (не синего)",
           same < other_shape,
           "{:.3f} < {:.3f}".format(same, other_shape))


def check_experience() -> None:
    """Живой опыт: цветной JPEG — теми же кирпичиками классов."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import jpegmake

    root = _folder()
    try:
        op = root / "опыт"
        # Форма одна (круги), цвет решает: красные — «клубника»,
        # синие — «мяч»; JPEG цветной, классы названы фразами.
        (op / "ягодка1.jpg").write_bytes(
            jpegmake.build(16, 16, _circle(16, 16, 6, _RED), color=True))
        (op / "ягодка2.jpg").write_bytes(
            jpegmake.build(12, 12, _circle(12, 12, 4, _RED), color=True))
        (op / "мячик1.jpg").write_bytes(
            jpegmake.build(16, 16, _circle(16, 16, 6, _BLUE), color=True))
        (op / "новая.jpg").write_bytes(
            jpegmake.build(18, 18, _circle(18, 18, 7, _RED), color=True))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("опыт: цветные JPEG посмотрены",
               state.album.count() == 4 and "ягодка1.jpg" in report
               and "посмотрел картинку" in report, report[:200])
        repl_learn("ягодка1 это клубника", state)
        repl_learn("ягодка2 это клубника", state)
        repl_learn("мячик1 это мяч", state)
        reply, reason, _ = repl_learn("что на картинке новая", state)
        expect("опыт: цветная JPEG-новинка — верный класс (цвет решил)",
               "«клубника»" in reply and "вывод по похожести" in reply,
               reply[:200])
        expect("опыт: «почему» честен по-прежнему",
               "вывод по похожести" in reason, reason[:120])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 82): цветной JPEG живым запуском."""
    from agi.perception import jpegmake

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage82e_"))
    try:
        op = root / "опыт"
        op.mkdir()
        (op / "кот1.jpg").write_bytes(
            jpegmake.build(16, 16, _circle(16, 16, 6, _RED), color=True))
        (op / "пёс1.jpg").write_bytes(
            jpegmake.build(16, 16, _circle(16, 16, 6, _BLUE), color=True))
        (op / "новая.jpg").write_bytes(
            jpegmake.build(20, 12, _circle(20, 12, 5, _RED), color=True))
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
        expect("сквозная: живой запуск с цветным JPEG чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер смотрит цветной JPEG",
               "кот1.jpg" in banner and "посмотрел картинку" in banner,
               banner[:300])
        replies = [line for line in out.splitlines()
                   if "Агни>" in line and "На картинке" in line]
        answer = replies[-1] if replies else ""
        expect("сквозная: цветная JPEG-новинка получает класс",
               "«кот»" in answer and "вывод по похожести" in answer,
               answer[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 82 одной функцией (прецедент stage81)."""
    check_math()
    check_roundtrip()
    check_honesty()
    check_color_classes()
    check_experience()
    check_e2e()
