# -*- coding: utf-8 -*-
"""Проверки этапа 81 (JPEG как опыт: базовый ч/б — ступень R7 — шаг 7).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage79_check.py. Способность этапа — зрение понимает ЧЁРНО-БЕЛЫЕ
JPEG (последний ходовой формат реальных картинок): маркеры, таблицы
квантования и Хаффмана, поток битов с распаковкой 0xFF 0x00 и
маркерами перезапуска, обратное DCT. До этапа 81 — честный отказ.
Проверяются: математика DCT (зигзаг — перестановка, плоский блок —
тоже плоский, ортонормированная основа), раундтрип строитель-декодер
(tight-квантование — почти без потерь; перезапуски DRI — обнуление
предиктора DC), честные потери photo-таблицы, честные границы
(прогрессивный, 12 бит, не-базовое число компонентов, обрезанный файл,
мусор после EOI,
нет таблиц, маркер посреди блока, потолок пикселей), реестр форматов
(.jpg/.jpeg), сетка на большой картинке, живой опыт из папки (JPEG
классифицируется теми же кирпичиками — единое восприятие) и сквозной
живой запуск. Запускается всё вместе:  python tools/selfcheck.py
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


def _folder(prefix: str = "agi_stage81_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


_RED = (200, 30, 30)
_BLUE = (30, 30, 200)
_BACK = (250, 240, 230)


def _smooth(width: int, height: int) -> list:
    """Гладкий градиент: честные потери photo-таблицы малы."""
    return [((x * 200 // width + y * 50 // height),) * 3
            for y in range(height) for x in range(width)]


def _circle(width: int, height: int, radius: int,
            front=_RED, back=_BACK) -> list:
    """Круг на фоне: узор классов живого опыта."""
    middle = (width // 2, height // 2)
    return [(front if (x - middle[0]) ** 2 + (y - middle[1]) ** 2
             <= radius * radius else back)
            for y in range(height) for x in range(width)]


def _segment_at(data: bytes, marker: int) -> int:
    """Позиция сегмента с маркером (FF marker …) / −1."""
    start = data.find(bytes((0xFF, marker)), 2)
    return start


def _replace_segment(data: bytes, marker: int, body: bytes) -> bytes:
    """Файл с заменённым телом сегмента (длина честно пересчитана)."""
    start = _segment_at(data, marker)
    length = (data[start + 2] << 8) | data[start + 3]
    fresh = (bytes((0xFF, marker)) + struct.pack(">H", len(body) + 2)
             + body)
    return data[:start] + fresh + data[start + 2 + length:]


def check_math() -> None:
    """Математика DCT: зигзаг, плоскость, ортонормированность."""
    from agi.perception import jpegdct

    expect("jpeg: зигзаг — перестановка 0…63",
           sorted(jpegdct.ZIGZAG) == list(range(64)), "")
    mirror = jpegdct.natural_to_zigzag(list(range(64)))
    expect("jpeg: зигзаг в естественный порядок — зеркало",
           jpegdct.zigzag_to_natural(mirror) == list(range(64)), "")

    flat = jpegdct.idct(jpegdct.fdct([100] * 64))
    expect("jpeg: плоский блок — тоже плоский (сдвиг уровня)",
           set(flat) == {100}, str(set(flat)))

    import random
    random.seed(81)
    block = [random.randint(0, 255) for _ in range(64)]
    worst = max(abs(a - b) for a, b in
                zip(block, jpegdct.idct(jpegdct.fdct(block))))
    expect("jpeg: обратное DCT возвращает блок (без квантования)",
           worst <= 1, str(worst))

    # Ортонормированность основы (математика, не файлы): строки
    # ортогональны и единичны — потому прямой и обратный ход один
    # и тот же в зеркале.
    okay = True
    for u in range(8):
        for v in range(8):
            dot = sum(jpegdct._A[u][x] * jpegdct._A[v][x]
                      for x in range(8))
            if abs(dot - (1.0 if u == v else 0.0)) > 1e-9:
                okay = False
    expect("jpeg: основа DCT ортонормирована", okay, "")


def check_roundtrip() -> None:
    """Раундтрип строитель-декодер: tight-квантование и перезапуски."""
    from agi.perception import jpeg, jpegmake

    for width, height in ((8, 8), (1, 1), (3, 5), (20, 14), (100, 77)):
        pixels = [(((x * 13 + y * 29) % 256),) * 3
                  for y in range(height) for x in range(width)]
        picture = jpeg.decode(jpegmake.build(width, height, pixels))
        worst = (max(abs(p[0] - o[0]) for p, o in
                     zip(picture.pixels, pixels))
                 if picture is not None else 999)
        expect("jpeg: {}×{} tight — пиксели близко (потери ≤ 2)".format(
                   width, height),
               picture is not None and worst <= 2
               and picture.width == width and picture.height == height
               and picture.total == width * height
               and picture.sampled == width * height, str(worst))

    # Перезапуски: предиктор DC обнуляется на границах, маркеры RST
    # честно съедаются — кадр тот же, что без перезапусков.
    pixels = [(((x * 13 + y * 29) % 256),) * 3
              for y in range(20) for x in range(14)]
    plain = jpeg.decode(jpegmake.build(14, 20, pixels))
    for restart in (1, 2, 5):
        chopped = jpeg.decode(
            jpegmake.build(14, 20, pixels, restart=restart))
        worst = (max(abs(p[0] - o[0]) for p, o in
                     zip(chopped.pixels, plain.pixels))
                 if chopped is not None else 999)
        expect("jpeg: перезапуски каждые {} блока — тот же кадр".format(
                   restart),
               chopped is not None and worst <= 1, str(worst))


def check_photo() -> None:
    """Честные потери: photo-таблица (Приложение K) гладкую картинку
    возвращает близко — потери названы числом, не спрятаны."""
    from agi.perception import jpeg, jpegmake

    pixels = _smooth(64, 64)
    picture = jpeg.decode(jpegmake.build(64, 64, pixels, quant="photo"))
    worst = (max(abs(p[0] - o[0]) for p, o in
                 zip(picture.pixels, pixels))
             if picture is not None else 999)
    mean = (sum(abs(p[0] - o[0]) for p, o in
                zip(picture.pixels, pixels)) / len(pixels)
            if picture is not None else 999)
    expect("jpeg: photo-таблица — худшая ошибка ≤ 8",
           picture is not None and worst <= 8, str(worst))
    expect("jpeg: photo-таблица — средняя ошибка ≤ 3",
           picture is not None and mean <= 3,
           "{:.2f}".format(mean))


def check_honesty() -> None:
    """Честные границы: всё непонятое — None, не выдумка."""
    from agi.perception import jpeg, jpegmake

    good = jpegmake.build(20, 14, [(((x * 13 + y * 29) % 256),) * 3
                                   for y in range(14) for x in range(20)])
    expect("jpeg: заготовка честна — полный файл читается",
           jpeg.decode(good) is not None, "")

    # Прогрессивный (SOF2 вместо SOF0) — честный отказ.
    expect("jpeg: прогрессивный (SOF2) — None",
           jpeg.decode(good.replace(b"\xFF\xC0", b"\xFF\xC2", 1))
           is None, "")

    # 12 бит: точность кадра — честный отказ (файл не по форме).
    start = _segment_at(good, 0xC0)
    forged = good[:start + 4] + bytes([12]) + good[start + 5:]
    expect("jpeg: 12 бит — None", jpeg.decode(forged) is None, "")

    # Не-базовое число компонентов (Nf=2): один или три — понимаем,
    # два — не по форме. Граница этапа 81 двинулась этапом 82 (цветной
    # Nf=3 стал понимаемым) — проверка переписана на новую границу
    # (прецедент этапов 75/78, когда Adam7 закрыл прежние отказы).
    two = struct.pack(">BHHB", 8, 14, 20, 2) + bytes(
        [1, 0x11, 0, 2, 0x11, 0])
    expect("jpeg: не-базовое число компонентов (Nf=2) — None",
           jpeg.decode(_replace_segment(good, 0xC0, two)) is None, "")

    # Обрезанный: нет EOI — файла нет.
    expect("jpeg: обрезанный (нет EOI) — None",
           jpeg.decode(good[:-2]) is None, "")

    # Мусор после EOI — файл не по форме (тот же закон, что у PNG).
    expect("jpeg: мусор после EOI — None",
           jpeg.decode(good + b"\x00") is None, "")

    # Поток обрезан посреди блоков (EOI на месте) — выдумывать нельзя.
    sos = _segment_at(good, 0xDA)
    length = (good[sos + 2] << 8) | good[sos + 3]
    scan_start = sos + 2 + length
    cut = good[:scan_start + 10] + b"\xFF\xD9"
    expect("jpeg: поток обрезан посреди блока — None",
           jpeg.decode(cut) is None, "")

    # Маркер посреди блока (FF 99 в потоке) — потеря синхронизации.
    stuck = good[:scan_start] + b"\xFF\x99" + good[scan_start:]
    expect("jpeg: маркер посреди блока — None",
           jpeg.decode(stuck) is None, "")

    # Нет таблиц Хаффмана (оба DHT изъяты) — читать нечем.
    no_dht = good
    for _ in range(2):
        at = _segment_at(no_dht, 0xC4)
        size = (no_dht[at + 2] << 8) | no_dht[at + 3]
        no_dht = no_dht[:at] + no_dht[at + 2 + size:]
    expect("jpeg: без таблиц Хаффмана — None",
           jpeg.decode(no_dht) is None, "")

    # Потолок пикселей: кадр 1000×600 — больше MAX_JPEG_PIXELS.
    start = _segment_at(good, 0xC0)
    huge = (good[:start + 4] + bytes([8]) + struct.pack(">HH", 600, 1000)
            + good[start + 9:])
    expect("jpeg: больше 0.5 Мп — None (потолок)",
           jpeg.header(huge) is None, "")

    # Рассинхрон перезапусков: DRI 3 при маркерах каждые 2 — маркер
    # попадает посреди блока, файл не по форме.
    chopped = jpegmake.build(20, 14, _smooth(20, 14), restart=2)
    dri = _segment_at(chopped, 0xDD)
    mismatch = (chopped[:dri + 4] + struct.pack(">H", 3)
                + chopped[dri + 6:])
    expect("jpeg: рассинхрон перезапусков — None",
           jpeg.decode(mismatch) is None, "")


def check_registry() -> None:
    """Реестр: .jpg и .jpeg — одна ветвь, вход один."""
    from agi.perception import image, jpeg, jpegmake

    expect("jpeg: реестр знает .jpg/.jpeg (и регистр не важен)",
           image.is_image("КОТ.JPG") and image.is_image("кот.jpeg")
           and not image.is_image("кот.webp"), "")

    root = _folder("agi_stage81r_")
    try:
        pixels = _circle(16, 16, 6)
        for name in ("круг.jpg", "круг.jpeg"):
            path = root / name
            path.write_bytes(jpegmake.build(16, 16, pixels))
            picture = image.load(path)
            expect("jpeg: image.load читает «{}»".format(name),
                   picture is not None and picture.width == 16
                   and picture.height == 16, "")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_grid() -> None:
    """Сетка: большую картинку ветвь смотрит по сетке — и быстро."""
    from agi.perception import image, jpegmake

    root = _folder("agi_stage81g_")
    try:
        pixels = _smooth(500, 400)
        path = root / "большая.jpg"
        path.write_bytes(jpegmake.build(500, 400, pixels))
        started = time.perf_counter()
        picture = image.load(path)
        elapsed = time.perf_counter() - started
        expect("jpeg: сетка 500×400 — 12 500 из 200 000 пикселей",
               picture is not None and picture.sampled == 12500
               and picture.total == 200000,
               str(picture and picture.sampled))
        expect("jpeg: сетка 500×400 — быстрее 3 секунд",
               picture is not None and elapsed < 3.0,
               "{:.2f} с".format(elapsed))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_experience() -> None:
    """Живой опыт: JPEG — теми же кирпичиками классов (единое восприятие)."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import jpegmake

    root = _folder()
    try:
        op = root / "опыт"
        # Картинки двух классов: красные круги и синие узоры — JPEG.
        (op / "круг1.jpg").write_bytes(
            jpegmake.build(16, 16, _circle(16, 16, 6), quant="photo"))
        (op / "круг2.jpg").write_bytes(
            jpegmake.build(12, 12, _circle(12, 12, 4), quant="photo"))
        (op / "пёс1.jpg").write_bytes(
            jpegmake.build(16, 16, [_BLUE if (r * c) % 7 < 3 else _BACK
                                   for r in range(16)
                                   for c in range(16)], quant="photo"))
        (op / "новая.jpg").write_bytes(
            jpegmake.build(18, 18, _circle(18, 18, 7), quant="photo"))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("опыт: JPEG посмотрены (баннер честен)",
               state.album.count() == 4 and "круг1.jpg" in report
               and "посмотрел картинку" in report, report[:200])
        repl_learn("круг1 это круг", state)
        repl_learn("круг2 это круг", state)
        repl_learn("пёс1 это пёс", state)
        reply, reason, _ = repl_learn("что на картинке новая", state)
        expect("опыт: JPEG-новинка — верный класс",
               "«круг»" in reply and "вывод по похожести" in reply,
               reply[:200])
        expect("опыт: «почему» честен по-прежнему",
               "вывод по похожести" in reason, reason[:120])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 81): JPEG живым запуском."""
    from agi.perception import jpegmake

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage81e_"))
    try:
        op = root / "опыт"
        op.mkdir()
        (op / "кот1.jpg").write_bytes(
            jpegmake.build(16, 16, _circle(16, 16, 6), quant="photo"))
        (op / "пёс1.jpg").write_bytes(
            jpegmake.build(16, 16, [_BLUE if (r * c) % 7 < 3 else _BACK
                                   for r in range(16)
                                   for c in range(16)], quant="photo"))
        (op / "новая.jpg").write_bytes(
            jpegmake.build(20, 12, _circle(20, 12, 5), quant="photo"))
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
        expect("сквозная: живой запуск с JPEG чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер смотрит JPEG",
               "кот1.jpg" in banner and "посмотрел картинку" in banner,
               banner[:300])
        replies = [line for line in out.splitlines()
                   if "Агни>" in line and "На картинке" in line]
        answer = replies[-1] if replies else ""
        expect("сквозная: JPEG-новинка получает класс",
               "«кот»" in answer and "вывод по похожести" in answer,
               answer[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 81 одной функцией (прецедент stage79)."""
    check_math()
    check_roundtrip()
    check_photo()
    check_honesty()
    check_registry()
    check_grid()
    check_experience()
    check_e2e()
