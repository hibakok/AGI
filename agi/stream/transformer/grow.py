# -*- coding: utf-8 -*-
"""РОСТ БАШНИ: большая сеть, повторяющая поведение малой (этап 512).

Зачем: живая модель насыщается (d128×4 — на 2–4 млн токенов), а ПК подаёт опыт
миллиардами токенов в сутки; модель фиксированного размера всегда будет мала —
то рано (большая модель долго учится), то поздно (малая насытилась). Лечение —
МОДЕЛЬ РАСТЁТ С ЖИЗНЬЮ: родившись малой (быстро учится), она в отмеченные
отметки жизни заменяется большей, которая с первого шага знает всё, что
выучила малая (сохраняющая функцию инициализация, Net2Net: Chen, Goodfellow,
Shazeer, 2015), и продолжает учиться там, где малая упёрлась в ёмкость.

Кирпичик: вход — Башня, новая TowerConfig (ширина d, ширина смешки dff и число
голов — целые кратные прежних; слоёв не меньше; окно то же) и зерно шума;
выход — новая Башня с теми же строками словаря и счётчиком шагов; функция —
перенести веса так, чтобы новая сеть давала ТЕ ЖЕ вероятности, что прежняя.

Правило переноса (k = d'/d = heads'/heads; kf = dff'/dff; dh и наклоны ALiBi
голов — прежние, наклоны повторяются):
- вложения E, P: строка = k копий; весь остаточный ток x = [x, …, x];
- норма строки из k копий даёт k копий нормы (та же среднеквадратичная);
- Wq, Wkv, Wo: каждый блок (bi, bj) из k×k = прежняя матрица / k — вход
  суммирует k копий, выход повторяется k раз;
- W1: блоки (kf × k) = W1 / k; W2: блоки (k × kf) = W2 / kf — смешка так же
  «копия на копию»;
- U: первые d столбцов — k копий / k, столбец смещения (частоты) — как был;
- гейты норм — k копий; новые слои — блоки с нулевыми Wo и W2 (тождество);
- Адам: моменты с нуля (шаг — по счётчику шагов прежней сети: расписание
  продолжается);
- ШУМ: копии голов равны и градиенты их равны — без шума они остались бы
  близнецами навсегда; поэтому Wq, Wkv, W1 получают шум ±noise·wscale.
"""
from __future__ import annotations

import random
from array import array

from ..motor.attnref import slopes_of
from ..motor.net import _random
from ..motor.ref import zero
from .config import TowerConfig
from .model import Tower


def can_grow(old: TowerConfig, new: TowerConfig) -> bool:
    """Можно ли вырасти из old в new: ширина, смешка и головы — целые кратные (не меньше), слоёв не меньше, окно то же."""
    return (new.d % old.d == 0 and new.dff % old.dff == 0 and new.heads % old.heads == 0
            and new.d * old.heads == old.d * new.heads        # ширина головы та же: копии голов повторяют прежние
            and new.d >= old.d and new.dff >= old.dff and new.heads >= old.heads
            and new.layers >= old.layers and new.ctx == old.ctx
            and new.experts == old.experts and new.topk == old.topk)   # этап 557: рост меняет ширину, не число экспертов


def _rows(dst, src, rows: int, width: int, k: int, tail: int, scale: float) -> None:
    """Строки src (rows × (width + tail)) -> dst (rows × (k·width + tail)): ширина — k копий · scale, хвост — как был."""
    out = k * width
    for r in range(rows):
        s, d = r * (width + tail), r * (out + tail)
        row = src[s:s + width]
        if scale != 1.0:
            row = array("f", [v * scale for v in row])
        for j in range(k):
            dst[d + j * width:d + (j + 1) * width] = row
        dst[d + out:d + out + tail] = src[s + width:s + width + tail]


def _blocks(dst, src, out: int, inn: int, ko: int, ki: int, scale: float, off: int = 0) -> None:
    """Матрица src (out × inn) -> dst с отступа off (ko·out × ki·inn): каждый блок (bi, bj) = src·scale."""
    for bi in range(ko):
        for r in range(out):
            s0 = r * inn
            row = array("f", [v * scale for v in src[s0:s0 + inn]])
            for bj in range(ki):
                d0 = off + (bi * out + r) * ki * inn + bj * inn
                dst[d0:d0 + inn] = row


def grow(tw: Tower, cfg: TowerConfig, seed: int = 0, noise: float = 1e-3) -> Tower:
    """Новая Башня размера cfg, повторяющая поведение tw (см. правило в шапке модуля).
    noise > 0 — шум ±noise·wscale на Wq, Wkv, W1 (разбивка симметрии копий; поведение — в пределах шума).
    -> новая Башня (строки словаря и счётчик шагов — прежние; моменты Адама — с нуля)."""
    old = tw.cfg
    if not can_grow(old, cfg):
        raise ValueError("рост: ширина, смешка и головы — целые кратные прежних, слоёв не меньше, окно то же")
    k, kf = cfg.d // old.d, cfg.dff // old.dff
    slopes = tuple(old.slopes) if old.slopes else tuple(slopes_of(old.heads))
    new = Tower(tw.rows, cfg._replace(slopes=slopes * (cfg.heads // old.heads)))
    p, q, d, dff, rows = tw.p, new.p, old.d, old.dff, tw.rows
    _rows(q["E"], p["E"], rows, d, k, 0, 1.0)
    _rows(q["P"], p["P"], old.ctx, d, k, 0, 1.0)
    _rows(q["U"], p["U"], rows, d, k, 4, 1.0 / k)
    for l in range(old.layers):
        _blocks(q[f"{l}.Wq"], p[f"{l}.Wq"], d, d, k, k, 1.0 / k)
        _blocks(q[f"{l}.Wkv"], p[f"{l}.Wkv"][:d * d], d, d, k, k, 1.0 / k)               # ключи: копии голов — в секции K
        _blocks(q[f"{l}.Wkv"], p[f"{l}.Wkv"][d * d:], d, d, k, k, 1.0 / k, k * d * k * d)   # значения: секция V начинается после K'
        _blocks(q[f"{l}.Wo"], p[f"{l}.Wo"], d, d, k, k, 1.0 / k)
        _blocks(q[f"{l}.W1"], p[f"{l}.W1"], dff, d, kf, k, 1.0 / k)
        _blocks(q[f"{l}.W2"], p[f"{l}.W2"], d, dff, k, kf, 1.0 / kf)
        for name in ("G1", "G2"):
            q[f"{l}.{name}"][:k * d] = p[f"{l}.{name}"][:d] * k
    q["Gf"][:k * d] = p["Gf"][:d] * k
    for l in range(old.layers, cfg.layers):            # новые слои — тождественные блоки
        zero(q[f"{l}.Wo"])
        zero(q[f"{l}.W2"])
    if noise > 0.0:
        rng = random.Random(seed)
        for l in range(cfg.layers):
            for name in ("Wq", "Wkv", "W1"):
                n = len(q[f"{l}.{name}"]) // 3                    # только веса: моменты Адама остаются нулями
                new._addv(q[f"{l}.{name}"], _random(n, rng, noise * cfg.wscale * 3 ** 0.5), n)
    new.t = tw.t
    return new
