#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРОБА 444 ДО КОДА — замер слепоты формы и лекарства-скаляров.

Этап 444 «форма» (сессия 240): задача «класс по похожести (форма)»
яруса 2 честно красная (база 0.430.0 = 17/18). Эта проба —
ЖИВОЙ ЗАМЕР ДО правки кода (правило контура: проба раньше кода,
база не роняется):

(а) shape_distance ЖИВЫМИ признаками между всеми парами фигур
    сцены В3 — показать слепоту: межклассовые расстояния равны
    внутриклассовым (сетка 5×5 на фигуре 16×16 тоньше различий);
(б) скаляр ЗАПОЛНЕННОСТИ bbox (доля тельных пикселей внутри
    ограничивающего прямоугольника фигуры): ожидание круг ≈ π/4
    ≈ 0.785, ромб ≈ 0.5, квадрат 1.0 — разведение тремя фигурами
    одним скаляром, инвариант к размеру;
(в) скаляр УДЛИНЁННОСТИ bbox (ширина/высота): круг 1.0 — не
    различает круг с ромбом, но различает полосы (страховка
    будущего яруса);
(г) решение задачи В3 ОДНИМИ новыми скалярами: ближайший сосед
    свежего круга по (б) должен быть «круг», не «ромб».

Признаки считает ЖИВОЙ код: agi.perception.features (импорт,
не копия). Фигуры — те же функции-пиксели, что в сцене В3
(tools/exam_tier2.py), картинки собираются тем же путём PPM P3.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.perception import features, frame as frame_mod  # noqa: E402
from agi.perception import image as image_mod  # noqa: E402

# ---------------------------------------------------------------------
# Кирпичик фигур: функция-пиксель -> кадр Image 16×16 (как сцена В3).
# ---------------------------------------------------------------------

def _frame(cell, size=16):
    """Функция-пиксель -> живой кадр Image (белое поле, синяя фигура)."""
    pixels = []
    for y in range(size):
        for x in range(size):
            rgb = cell(x, y) or (255, 255, 255)
            pixels.append(tuple(rgb))
    return frame_mod.Image(width=size, height=size, pixels=pixels,
                           total=size * size, sampled=size * size)


def _load_ppm(path):
    """Читает PPM P3 (тот же путь, что filefeed — живое чтение)."""
    return image_mod.load(str(path))


# ---------------------------------------------------------------------
# Новые скаляры — КАНДИДАТЫ (считаются здесь, ДО правки features).
# ---------------------------------------------------------------------

def _bbox_fill(frame):
    """Заполненность bbox: доля тельных (небелых) пикселей фигуры.

    Тельный пиксель — не белый фон (у сцены В3 фигура синяя на
    белом). bbox — минимальный прямоугольник тельных пикселей.
    """
    body = [(i % frame.width, i // frame.width, px)
            for i, px in enumerate(frame.pixels)
            if px != (255, 255, 255)]
    if not body:
        return 0.0, 0.0
    xs = [x for x, _, _ in body]
    ys = [y for _, y, _ in body]
    box_area = (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)
    fill = len(body) / box_area
    stretch = (max(xs) - min(xs) + 1) / (max(ys) - min(ys) + 1)
    return fill, stretch


def main() -> int:
    print("ПРОБА 444 (ДО кода): фигуры сцены В3, живые признаки")
    # Фигуры сцены В3 (tools/exam_tier2.py, один в один).
    krug_a = _frame(lambda x, y: (0, 0, 255)
                    if (x - 8) ** 2 + (y - 8) ** 2 <= 36 else None)
    krug_b = _frame(lambda x, y: (0, 0, 255)
                    if (x - 7) ** 2 + (y - 9) ** 2 <= 30 else None)
    romb_a = _frame(lambda x, y: (0, 0, 255)
                    if abs(x - 8) + abs(y - 8) <= 5 else None)
    romb_b = _frame(lambda x, y: (0, 0, 255)
                    if abs(x - 7) + abs(y - 9) <= 5 else None)
    krug_novyi = _frame(lambda x, y: (0, 0, 255)
                        if (x - 8) ** 2 + (y - 8) ** 2 <= 25 else None)
    kvadrat = _frame(lambda x, y: (0, 0, 255)
                     if 5 <= x <= 10 and 5 <= y <= 10 else None)

    figures = {
        "krug_a (круг)": krug_a,
        "krug_b (круг)": krug_b,
        "romb_a (ромб)": romb_a,
        "romb_b (ромб)": romb_b,
        "krug_novyi (НОВЫЙ круг)": krug_novyi,
        "kvadrat (квадрат, вне задачи)": kvadrat,
    }

    # (а) слепота живой меры shape_distance.
    print("\n(а) shape_distance ЖИВЫМИ признаками (сетка 5×5, 50 чисел):")
    shapes = {name: features.shape(fig) for name, fig in figures.items()}
    names = list(figures)
    for i, one in enumerate(names):
        for two in names[i + 1:]:
            d = features.shape_distance(shapes[one], shapes[two])
            klass = ""
            if ("круг" in one and "круг" in two) or ("ромб" in one and "ромб" in two):
                klass = "ВНУТРИкласс"
            elif ("круг" in one and "ромб" in two) or ("ромб" in one and "круг" in two):
                klass = "МЕЖДУкласс"
            print("  {:28s} <-> {:28s}: {:.3f} {}".format(one, two, d, klass))

    # (б,в) скаляры-кандидаты на живых кадрах.
    print("\n(б,в) скаляры bbox (заполненность, удлинённость):")
    scalars = {}
    for name, fig in figures.items():
        fill, stretch = _bbox_fill(fig)
        scalars[name] = (fill, stretch)
        print("  {:28s}: заполненность={:.3f}  удлинённость={:.3f}"
              .format(name, fill, stretch))

    # (г) решение задачи В3 одним скаляром заполненности.
    print("\n(г) ближайший сосед krug_novyi по ОДНОМУ скаляру заполненности:")
    target = scalars["krug_novyi (НОВЫЙ круг)"][0]
    best = None
    for name in ("krug_a (круг)", "krug_b (круг)", "romb_a (ромб)", "romb_b (ромб)"):
        gap = abs(scalars[name][0] - target)
        mark = " <- БЛИЖАЙШИЙ" if best is None or gap < best[1] else ""
        if best is None or gap < best[1]:
            best = (name, gap)
        print("  |{} - {:.3f}| = {:.3f}{}".format(name, target, gap, mark))
    print("  ВЕРДИКТ: ближайший сосед — {} (ожидался КРУГ)".format(best[0]))
    ok = "круг" in best[0]
    print("  ГЕЙТ ПРОБЫ: {}".format("ЗЕЛЁНЫЙ" if ok else "КРАСНЫЙ"))

    # (д) контроль: живое чтение PPM (путь filefeed) даёт те же скаляры.
    import tempfile
    from exam_tier2 import _write_ppm  # живой кирпичик сцены

    folder = Path(tempfile.mkdtemp(prefix="probe444_"))
    _write_ppm(folder / "probe.ppm", lambda x, y: (0, 0, 255)
               if (x - 8) ** 2 + (y - 8) ** 2 <= 25 else None)
    live = _load_ppm(folder / "probe.ppm")
    live_fill, _ = _bbox_fill(live)
    print("\n(д) контроль живого чтения PPM: заполненность={:.3f} "
          "(внутренний расчёт {:.3f})".format(live_fill, target))
    shutil.rmtree(folder, ignore_errors=True)  # папка с probe.ppm целиком
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
