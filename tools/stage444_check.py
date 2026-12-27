# -*- coding: utf-8 -*-
"""Проверки этапа 444 (форма: скаляры bbox — слепота сетки излечена).

РАНА (замер ДО кода — tools/probe444_before.py, гейт пробы
ЗЕЛЁНЫЙ на скалярах, КРАСНЫЙ на прежней мере): задача «класс по
похожести (форма)» яруса 2 честно красная (база 0.430.0 — 17/18):
на свежем круге ответ «ромб» (близость 94%). ЖИВОЙ замер пробы
показал слепоту ПРИЗНАКОВ, не порога: сетка 5×5 на фигуре 16×16
занимает ~3×3 клетки, МЕЖклассовые расстояния сетки НИЖЕ
внутриклассовых (ромб—круг 0.064 против круг—круг 0.102) —
никакая настройка STRONG_ALIKE не лечит слепоту признаков.

ЛЕЧЕНИЕ (agi/perception/features.py): два СКАЛЯРА bbox в конец
вектора формы (SHAPE_SIZE 50 -> 52) — ЗАПОЛНЕННОСТЬ (доля небелых
пикселей внутри bbox: круг ≈ 0.785, ромб 0.5, квадрат 1.0) и
УДЛИНЁННОСТЬ (ширина/высота bbox: полосы от пятен). Мера
shape_distance — среднее трёх слагаемых (сетка средней, сетка
доли, скаляры), разрез по КОНСТАНТЕ 25/25/2, не «пополам».
Миграция старых векторов: embedvision/embedspace._padded
достраивает старую длину 66 скалярами-нулями (плоская обрезка
ломала бы сетку доли — сумму 1).

Проверяется (окно этапа; материал — фигуры сцены В3 и пробы 444,
материал экзамена в окнах не звучит — стена новизны):

1. ЛЕЧЕНИЕ: скаляры живых кадров разводят классы; мера после
   правки даёт свежему кругу круговых соседей ближе ромбов;
2. ЧЕСТНОСТЬ ГРАНИЦ: полоса отличается удлинённостью; пустой
   кадр — нулевые скаляры; чужая длина векторов — мера 1;
   квадрата/ромба (разные заполненности) разведены и после
   правки (квадрат не входил в задачу — расширение без запроса);
3. МИГРАЦИЯ: старая запись 66 достраивается [0, 0] без обрезки
   сетки доли; старая 16 — цвет без формы; чужая — нули;
4. ЭКЗАМЕН: сверка --check зелёная (после взятия «формы» ни один
   предмет не упал; итог растёт с ярусами — окно не меряет снимок);
   потолки файлов (гигиена 500); selfcheck экспресс цел.

Запускается:  python tools/selfcheck.py --stages 444
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, flat, repl_turn  # noqa: E402

EXAM = Path(__file__).resolve().parent / "exam.py"


def _frame_from(cell, size=16):
    """Функция-пиксель -> живой кадр (тот же кирпичик, что проба 444)."""
    from agi.perception import frame as frame_mod

    pixels = []
    for y in range(size):
        for x in range(size):
            pixels.append(tuple(cell(x, y) or (255, 255, 255)))
    return frame_mod.Image(width=size, height=size, pixels=pixels,
                           total=size * size, sampled=size * size)


def check_healing() -> None:
    """1: скаляры разводят классы; мера ведёт свежий круг к кругам."""
    from agi.perception import features

    circle_a = _frame_from(lambda x, y: (0, 0, 255)
                           if (x - 8) ** 2 + (y - 8) ** 2 <= 36 else None)
    circle_b = _frame_from(lambda x, y: (0, 0, 255)
                           if (x - 7) ** 2 + (y - 9) ** 2 <= 30 else None)
    diamond = _frame_from(lambda x, y: (0, 0, 255)
                          if abs(x - 8) + abs(y - 8) <= 5 else None)
    square = _frame_from(lambda x, y: (0, 0, 255)
                         if 5 <= x <= 10 and 5 <= y <= 10 else None)
    fresh = _frame_from(lambda x, y: (0, 0, 255)
                        if (x - 8) ** 2 + (y - 8) ** 2 <= 25 else None)

    expect("444-сцена1: длина вектора формы 52 (50 сеток + 2 скаляра)",
           features.SHAPE_SIZE == 52, str(features.SHAPE_SIZE))
    vec_circle = features.shape(circle_a)
    vec_diamond = features.shape(diamond)
    expect("444-сцена1: вектор формы имеет новую длину 52",
           len(vec_circle) == 52 and len(vec_diamond) == 52, "")
    inside = features.shape_distance(features.shape(circle_a),
                                     features.shape(circle_b))
    cross = features.shape_distance(features.shape(circle_a),
                                    features.shape(diamond))
    expect("444-сцена1: МЕЖкласс теперь ДАЛЬШЕ внутрикласса "
           "(круг-ромб {:.3f} > круг-круг {:.3f})".format(cross, inside),
           cross > inside, "cross={:.3f} inside={:.3f}".format(cross, inside))
    gap_circle = features.shape_distance(features.shape(fresh),
                                         features.shape(circle_a))
    gap_diamond = features.shape_distance(features.shape(fresh),
                                          features.shape(diamond))
    expect("444-сцена1: свежий круг ближе к КРУГУ ({:.3f}), чем к ромбу "
           "({:.3f})".format(gap_circle, gap_diamond),
           gap_circle < gap_diamond,
           "circle={:.3f} diamond={:.3f}".format(gap_circle, gap_diamond))
    gap_square = features.shape_distance(features.shape(square),
                                         features.shape(diamond))
    expect("444-сцена1: квадрат от ромба разведён ({:.3f} > порога "
           "узнавания 0.2)".format(gap_square),
           gap_square > 0.2, "{:.3f}".format(gap_square))
    scal = vec_circle[-2:]
    expect("444-сцена1: скаляры круга в конце вектора — заполненность "
           "≈ 0.67, удлинённость 1.0",
           0.6 < scal[0] < 0.85 and abs(scal[1] - 1.0) < 0.01,
           str(scal))


def check_boundaries() -> None:
    """2: удлинённость, пустой кадр, чужие длины, инвариант размера."""
    from agi.perception import features

    stripe = _frame_from(lambda x, y: (0, 0, 255) if y <= 3 else None)
    spot = _frame_from(lambda x, y: (0, 0, 255)
                       if (x - 8) ** 2 + (y - 8) ** 2 <= 36 else None)
    scal_stripe = features.shape(stripe)[-2:]
    scal_spot = features.shape(spot)[-2:]
    expect("444-сцена2: ПОЛОСА различима удлинённостью "
           "(полоса {:.2f} < пятна {:.2f})".format(scal_stripe[1],
                                                  scal_spot[1]),
           scal_stripe[1] < scal_spot[1] * 0.5, str(scal_stripe))
    empty = _frame_from(lambda x, y: None)
    expect("444-сцена2: пустой кадр — нулевые скаляры (честно, как сетки)",
           features.shape(empty)[-2:] == [0.0, 0.0],
           str(features.shape(empty)[-2:]))
    expect("444-сцена2: чужие длины — мера 1 (несравнимое непохоже)",
           features.shape_distance([0.1] * 50, [0.1] * 50) == 1.0,
           "")
    big_circle = _frame_from(lambda x, y: (0, 0, 255)
                             if (x - 16) ** 2 + (y - 16) ** 2 <= 144
                             else None, size=32)
    small = features.shape(_frame_from(
        lambda x, y: (0, 0, 255)
        if (x - 8) ** 2 + (y - 8) ** 2 <= 36 else None, size=16))
    big = features.shape(big_circle)
    gap = features.shape_distance(small, big)
    expect("444-сцена2: размер не мешает форме (круг 16 и круг 32 — "
           "близость {:.3f} < 0.2)".format(gap), gap < 0.2,
           "{:.3f}".format(gap))


def check_migration() -> None:
    """3: старые записи признаков переживают смену длины честно."""
    from agi.core import embedspace, embedvision
    from agi.perception import features

    old_full = [0.4] * (features.SIZE + 50)  # запись этапов 76–443
    expect("444-сцена3: старая полная запись (66) достраивается "
           "скалярами-нулями, сетки целы",
           embedspace._padded(old_full) == old_full + [0.0, 0.0]
           and embedvision._padded(old_full) == old_full + [0.0, 0.0], "")
    short = [0.4] * features.SIZE  # запись этапов 74–75 (только цвет)
    expect("444-сцена3: короткая запись (16) — цвет без формы, нули",
           len(embedspace._padded(short)) == embedspace.FEATURE_LEN
           and embedspace._padded(short)[features.SIZE:] == [0.0] * 52, "")
    odd = [0.4] * 33  # чужая длина
    expect("444-сцена3: чужая длина — нули (не выдумываем признаков)",
           embedspace._padded(odd) == [0.0] * embedspace.FEATURE_LEN
           and embedvision._padded(odd) == [0.0] * embedvision.FEATURE_LEN,
           "")


def check_exam_and_limits() -> None:
    """4: экзамен не роняется (сверка), потолки строк, экспресс цел."""
    proc = subprocess.run(
        [sys.executable, str(EXAM), "--check"],
        capture_output=True, text=True, timeout=120)
    out = proc.stdout or ""
    # Правило этапа 449: «18/18» был снимком эпохи (ярус 3 сделал
    # итог 25/25). Постоянный факт: сверка зелёная и ни один предмет
    # не упал — итоги растут с ярусами, окно не роняется.
    expect("444-сцена4: экзамен после взятия «формы» — сверка "
           "зелёная, ни один предмет не упал",
           proc.returncode == 0 and "ЗЕЛЁНЫЙ" in out
           and "[FAIL]" not in out, out[-150:])
    for name in ("features.py", "embedvision.py", "embedspace.py"):
        path = Path(__file__).resolve().parent.parent / "agi" \
            / ("perception" if name == "features.py" else "core") / name
        lines = len(path.read_text(encoding="utf-8").splitlines())
        expect("444-сцена4: {} <= 500 строк (гигиена)".format(name),
               lines <= 500, "{} строк".format(lines))


def run_all() -> None:
    """Все сцены этапа (формат stage443_check)."""
    check_healing()
    check_boundaries()
    check_migration()
    check_exam_and_limits()
    import checklib

    print("Итог этапа 444: {}/{} пройдено".format(
        len(checklib.PASS), len(checklib.PASS) + len(checklib.FAIL)))


if __name__ == "__main__":
    run_all()
