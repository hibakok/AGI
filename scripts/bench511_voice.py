# -*- coding: utf-8 -*-
"""Замер ГОЛОСА БАШНИ ПО РАЗМЕРАМ (этап 511): скорость порождения с кэшем ключей против
пересчёта всего окна на каждом токене (прежнее правило этапа 510).

Зачем: размер живой Башни выбирают по качеству после жизни (Глобальные планы, «Размер живой
Башни»); барьером для большой модели в диалоге была скорость порождения. Здесь — числа
«было / стало» для каждого размера на одном ядре.

Запуск: python3 scripts/bench511_voice.py [--window 64] [--tokens 32]
Печатает строку на размер: скорость голоса с кэшем (ток/с), время полного хода по окну 128
и скорость прежнего правила (один полный ход на токен).
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
import time
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TOWER_BIG, TOWER_LIVE, TOWER_MID, TowerConfig  # noqa: E402
from agi.stream.transformer.speak import speak  # noqa: E402

SIZES = (("d128×4 (рождение)", TOWER_LIVE), ("d256×6 (ступень роста 1)", TOWER_MID),
         ("d384×6", TowerConfig(d=384, dff=1536, layers=6, heads=24)), ("d512×8 (ступень роста 2)", TOWER_BIG))
LINE = "%-22s весов %5.1f млн  голос с кэшем %6.0f ток/с   прежде (полный ход на токен) %6.1f ток/с"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=6004)
    ap.add_argument("--window", type=int, default=64)      # стартовое окно: дальше токены идут поверх кэша
    ap.add_argument("--tokens", type=int, default=32)      # порождаемых токенов
    a = ap.parse_args()
    rng = random.Random(511)
    for name, cfg in SIZES:
        tw = Tower(a.rows, cfg, [math.log(1.0 / a.rows)] * a.rows, 0)
        live = a.rows - 4
        tw.p["U"][(live - 1) * (cfg.d + 4) + cfg.d] = -1e30          # последняя живая строка никогда не выигрывает
        stop = live - 1
        window = array("q", [rng.randrange(live - 1) for _ in range(a.window)])
        speak(tw, window, 4, stop)                                     # разогрев (ядра, страницы памяти)
        t0 = time.process_time()
        said = speak(tw, window, a.tokens, stop)
        cached = time.process_time() - t0
        t0 = time.process_time()
        tw.probs_last(window)
        full = time.process_time() - t0
        n = sum(len(v) for v in tw.p.values()) // 3
        print(LINE % (name, n / 1e6, len(said[0]) / cached, 1.0 / full), flush=True)


if __name__ == "__main__":
    main()
