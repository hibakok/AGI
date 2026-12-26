# -*- coding: utf-8 -*-
"""Проверки этапа 76 (признаки формы: ступень R7 — шаг 3).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage75_check.py. Способность этапа — шаг 3 ступени R7 «Зрение:
изображения как опыт»: признаки ФОРМЫ (сетка 5×5 средних яркостей —
«где светло и где темно») рядом с признаками цвета — до этого
«красный круг» и «красный квадрат» были неразличимы (один вектор
признаков). Проверяются: кирпичики формы (круг/квадрат/полосы
разводятся, размеры и шум не мешают, цвет не мешает), альбом (полная
запись читается, старая запись 16 чисел — валидна и классифицируется
по цвету), близость (две меры и общая), живой опыт (новая картинка
того же цвета узнаётся ВЕРНОЙ формой) и сквозной живой запуск.
Запускается всё вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time
from pathlib import Path

from checklib import expect, repl_learn


def _folder(prefix: str = "agi_stage76_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


# --- картинки-формы для проверок (чистый Python, как у этапа 75) ---

def _circle(size: int, color, back) -> list:
    """Круг цветом на фоне: круглая форма."""
    out = []
    cx = cy = size / 2
    radius = size / 2 - 1
    for row in range(size):
        for col in range(size):
            inside = (col - cx + 0.5) ** 2 + (row - cy + 0.5) ** 2 <= radius ** 2
            out.append(color if inside else back)
    return out


def _square(size: int, color, back) -> list:
    """Квадрат цветом на фоне: квадратная форма (тот же цвет!)."""
    out = []
    quarter = size // 4
    for row in range(size):
        for col in range(size):
            inside = (quarter <= row < size - quarter
                      and quarter <= col < size - quarter)
            out.append(color if inside else back)
    return out


def _stripe_h(size: int, color, back) -> list:
    """Горизонтальная полоса: светло в середине, темно по краям."""
    out = []
    for row in range(size):
        for col in range(size):
            inside = size // 3 <= row < 2 * size // 3
            out.append(color if inside else back)
    return out


def _stripe_v(size: int, color, back) -> list:
    """Вертикальная полоса: повёрнутая форма горизонтальной."""
    out = []
    for row in range(size):
        for col in range(size):
            inside = size // 3 <= col < 2 * size // 3
            out.append(color if inside else back)
    return out


_RED = (200, 30, 30)
_BLUE = (30, 30, 200)
_BACK = (30, 30, 30)


def check_shape_features() -> None:
    """Кирпичики формы: круг/квадрат/полосы разводятся, цвет не мешает."""
    from agi.perception import features, ppm
    from agi.perception.frame import Image

    size = 36
    circle = ppm.decode(ppm.build(size, size, _circle(size, _RED, _BACK)))
    square = ppm.decode(ppm.build(size, size, _square(size, _RED, _BACK)))
    stripe_h = ppm.decode(ppm.build(size, size, _stripe_h(size, _RED, _BACK)))
    stripe_v = ppm.decode(ppm.build(size, size, _stripe_v(size, _RED, _BACK)))
    blue_circle = ppm.decode(ppm.build(size, size, _circle(size, _BLUE, _BACK)))

    vec_circle = features.shape(circle)
    vec_square = features.shape(square)
    vec_h = features.shape(stripe_h)
    vec_v = features.shape(stripe_v)
    vec_blue_circle = features.shape(blue_circle)

    # Перегон за фактом (этап 444, прецедент 424): вектор формы
    # вырос до 52 — две сетки 50 + два скаляра bbox; смысл
    # проверки тот же: длина живого вектора равна константе.
    expect("форма: размер вектора — 52 (две сетки + два скаляра)",
           len(vec_circle) == features.SHAPE_SIZE == 52,
           str(len(vec_circle)))
    expect("форма: круг и квадрат различимы ({:.3f})".format(
            features.shape_distance(vec_circle, vec_square)),
           features.shape_distance(vec_circle, vec_square) > 0.05)
    expect("форма: круг и полоса различимы ({:.3f})".format(
            features.shape_distance(vec_circle, vec_h)),
           features.shape_distance(vec_circle, vec_h) > 0.05)
    expect("форма: полосы повёрнутой формы различимы ({:.3f})".format(
            features.shape_distance(vec_h, vec_v)),
           features.shape_distance(vec_h, vec_v) > 0.05)
    expect("форма: цвет не мешает — круги одного вида ({:.3f})".format(
            features.shape_distance(vec_circle, vec_blue_circle)),
           features.shape_distance(vec_circle, vec_blue_circle) < 0.05)
    expect("форма: одинаковые — ноль",
           features.shape_distance(vec_circle, vec_circle) == 0.0)

    # Размер не мешает: круг 36×36 и круг 72×72 — одна форма.
    big = ppm.decode(ppm.build(72, 72, _circle(72, _RED, _BACK)))
    vec_big = features.shape(big)
    expect("форма: размер не мешает ({:.3f})".format(
            features.shape_distance(vec_circle, vec_big)),
           features.shape_distance(vec_circle, vec_big) < 0.06)

    # Пустая проба — нули (честность, как у цвета).
    empty = Image(4, 4, [], 16, 0)
    expect("форма: пустая проба — нули",
           features.shape(empty) == [0.0] * features.SHAPE_SIZE)




def check_distance() -> None:
    """Общая близость: среднее цвета и формы; без формы — один цвет."""
    from agi.perception import features, ppm

    size = 36
    circle = ppm.decode(ppm.build(size, size, _circle(size, _RED, _BACK)))
    square = ppm.decode(ppm.build(size, size, _square(size, _RED, _BACK)))
    red_circle = features.of(circle)
    red_square = features.of(square)
    circle_form = features.shape(circle)
    square_form = features.shape(square)

    # Тот же цвет, разная форма: общая близость — среднее двух мер
    # (цвет почти одинаков, форма различает).
    by_color = features.color_distance(red_circle, red_square)
    by_shape = features.shape_distance(circle_form, square_form)
    both = features.distance(red_circle, red_square, circle_form, square_form)
    expect("близость: цвет круга и квадрата почти одинаков ({:.3f})".format(by_color),
           by_color < 0.3)
    expect("близость: форма их различает ({:.3f})".format(by_shape),
           by_shape > 0.05)
    expect("близость: общая — среднее двух ({:.3f})".format(both),
           abs(both - (by_color + by_shape) / 2) < 1e-9)

    # Без формы (старая запись) — честная мера одного цвета.
    expect("близость: без формы — один цвет",
           features.distance(red_circle, red_square) == by_color)

    # Чужая длина — 1 (несравнимое максимально непохоже).
    expect("близость: чужая длина цвета — 1",
           features.color_distance(red_circle, [0.5] * 3) == 1.0)
    expect("близость: чужая длина формы — 1",
           features.shape_distance(circle_form, [0.5] * 3) == 1.0)


def check_album_full() -> None:
    """Альбом: полная запись читается, старая (16 чисел) — валидна."""
    from agi.perception import album as album_module

    full = [0.1] * album_module.FULL_SIZE
    first = album_module.Album()
    first.note("кот1.ppm", ("кот1.ppm", 16, 16, 256, 256), full)
    expect("альбом: полная запись запомнена и узнаётся",
           first.features("кот1.ppm") == full)

    root = _folder("agi_stage76a_")
    try:
        path = root / "album.json"
        second = album_module.Album(path=path)
        second.note("кот1.ppm", ("кот1.ppm", 16, 16, 256, 256), full)
        third = album_module.Album(path=path)
        expect("альбом: полная запись переживает перезапуск",
               third.features("кот1.ppm") == full)

        # Старая запись этапов 74–75 (16 признаков цвета) валидна:
        # цвет виден, формы нет — эволюция формата, не слом.
        old = [0.05] * 16
        import json
        path.write_text(json.dumps(
            [["кот2.ppm", 16, 16, 256, 256, old]], ensure_ascii=False),
            encoding="utf-8")
        fourth = album_module.Album(path=path)
        expect("альбом: старая запись (16) читается",
               fourth.features("кот2.ppm") == old)
        # Мусорная длина — отбрасывается (25 или 17 — не форматы).
        path.write_text(json.dumps(
            [["кот3.ppm", 16, 16, 256, 256, [0.1] * 25],
             ["кот4.ppm", 16, 16, 256, 256, [0.1] * 17]],
            ensure_ascii=False), encoding="utf-8")
        fifth = album_module.Album(path=path)
        expect("альбом: чужая длина записи отбрасывается",
               fifth.count() == 0)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_old_album_classify() -> None:
    """Старая запись альбома честно классифицируется по цвету."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import album as album_module
    from agi.perception import ppm

    # Живой альбом со СТАРОЙ записью (16 чисел цвета) — как после
    # обновления с версии 0.70.0: классификация без формы обязана
    # работать по цвету (ничего не падает, мера честная).
    root = _folder("agi_stage76o_")
    try:
        (root / "опыт" / "новая.ppm").write_bytes(
            ppm.build(16, 16, [(200, 30, 30)] * 256))
        state = AppState(ram=True)
        filefeed.read_new(state)
        # Подменили запись альбома старым форматом (без формы).
        old = state.album.features("новая.ppm")[:16]
        state.album.note("новая.ppm", ("новая.ppm", 16, 16, 256, 256), old)
        repl_learn("кот1 это кот", state)  # класс для картинки-кота нет — просто знание
        reply, reason, _ = repl_learn("что на картинке новая", state)
        expect("старая запись: классификация не падает",
               "не назвали" in reply or "не узнаю" in reply or "скорее" in reply,
               reply[:120])
        expect("старая запись: признаков в альбоме 16",
               len(state.album.features("новая.ppm")) == 16)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_experience() -> None:
    """Опыт: форма живёт — та же форма узнаётся, чужой цвет нет."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import ppm

    root = _folder("agi_stage76e_")
    try:
        size = 36
        (root / "опыт" / "круг1.ppm").write_bytes(
            ppm.build(size, size, _circle(size, _RED, _BACK)))
        (root / "опыт" / "квад1.ppm").write_bytes(
            ppm.build(size, size, _square(size, _RED, _BACK)))
        # Новая картинка: КРУГ того же цвета — верный класс только
        # по форме (до этапа 76 она была бы равноудалена по цвету).
        (root / "опыт" / "новый_круг.ppm").write_bytes(
            ppm.build(48, 48, _circle(48, _RED, _BACK)))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("опыт: три картинки посмотрены",
               state.album.count() == 3 and "круг1.ppm" in report,
               report[:150])
        full = state.album.features("новый_круг.ppm")
        # Перегон за фактом (этап 444): полная запись — 16 цвета +
        # 52 формы (две сетки + два скаляра bbox); смысл тот же:
        # альбом хранит полные признаки живой картинки.
        expect("опыт: запись альбома полная (68)",
               len(full) == 16 + 52, str(len(full)))

        repl_learn("круг1 это круг", state)
        repl_learn("квад1 это квадрат", state)
        reply, reason, confidence = repl_learn(
            "что на картинке новый_круг", state)
        expect("опыт: новый круг — верный класс ФОРМОЙ",
               "«круг»" in reply and "квадрат" not in reply, reply[:200])
        expect("опыт: близость названа честно",
               "близость" in reply and "не факт" in reply, reply[:200])
        expect("опыт: «почему» называет вывод по похожести",
               "вывод по похожести" in reason, reason[:120])
        # Квадрат новинок не узнаёт: чужая форма честно далеко.
        (root / "опыт" / "новый_квад.ppm").write_bytes(
            ppm.build(48, 48, _square(48, _RED, _BACK)))
        state.feed = type(state.feed)()  # сброс списка прочитанных
        filefeed.read_new(state)
        reply, reason, _ = repl_learn("что на картинке новый_квад", state)
        expect("опыт: новый квадрат — верный класс ФОРМОЙ",
               "«квадрат»" in reply and reply.count("«круг»") == 0,
               reply[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 76): форма живым запуском — сценарий."""
    import subprocess
    import sys

    from agi.perception import ppm

    root = _folder("agi_stage76e2_")
    saved = os.environ.get("AGI_DATA")
    try:
        folder = root / "опыт"
        folder.mkdir(exist_ok=True)
        size = 36
        (folder / "круг1.ppm").write_bytes(
            ppm.build(size, size, _circle(size, _RED, _BACK)))
        (folder / "квад1.ppm").write_bytes(
            ppm.build(size, size, _square(size, _RED, _BACK)))
        (folder / "новая.ppm").write_bytes(
            ppm.build(48, 48, _circle(48, _RED, _BACK)))
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        for phrase in ("круг1 это круг", "квад1 это квадрат"):
            proc.stdin.write(phrase + "\n")
            proc.stdin.flush()
            time.sleep(0.05)
        proc.stdin.write("что на картинке новая\n")
        proc.stdin.flush()
        time.sleep(0.2)
        proc.stdin.write("выход\n")
        proc.stdin.flush()
        out, err = proc.communicate(timeout=30)
        expect("сквозная: живой запуск с формой чист",
               proc.returncode == 0, (err or "").strip()[:200])
        # Ответ — строка реплики: приглашение «Вы> » и ответ «Агни> »
        # печатаются в одну строку (фразы пользователя не эхосятся).
        replies = [line for line in out.splitlines()
                   if "Агни>" in line and "На картинке" in line]
        answer = replies[-1] if replies else ""
        expect("сквозная: новая картинка — класс по форме",
               "«круг»" in answer and "вывод по похожести" in answer,
               answer[:300])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def check_speed() -> None:
    """Скорость: форма не замедляет чтение картинок."""
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import ppm

    root = _folder("agi_stage76s_")
    try:
        pixels = _circle(200, _RED, _BACK)
        for index in range(20):
            (root / "опыт" / "к{}.ppm".format(index)).write_bytes(
                ppm.build(200, 200, pixels))
        state = AppState(ram=True)
        started = time.monotonic()
        filefeed.read_new(state)
        spent = time.monotonic() - started
        expect("скорость: 20 картинок 200×200 с формой быстрее 1 с",
               spent < 1.0 and state.album.count() == 20,
               "{:.3f} с".format(spent))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def run_all() -> None:
    """Все проверки этапа 76 — одной строкой для tools/selfcheck.py."""
    check_shape_features()
    check_distance()
    check_album_full()
    check_old_album_classify()
    check_experience()
    check_e2e()
    check_speed()
