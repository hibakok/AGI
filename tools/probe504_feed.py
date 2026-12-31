# -*- coding: utf-8 -*-
"""Диагностика этапа 504: загрузка работника круга Башни при медленном шаге сна (прежде и теперь).

Зачем: шаг сна полной программы длится ~4,5 с (82 % — Кора-2), а круг работника — 2,7 с; прежде
круг опрашивался раз в шаг → работник простаивал. Здесь то же на малой модели: шаг сна
искусственно медленный (hook спит SLOW секунд), один работник. Считаются шаги Башни за окно
наблюдения и доля времени, что работник считал. «Прежний» — эмуляция: нить круга не работает,
круг обслуживает шаг сна. Ничего не доказывает: числа для решения.
Запуск: python3 tools/probe504_feed.py [--slow 1.5] [--watch 8]
"""
from __future__ import annotations

import argparse
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402


def run(mode: str, slow: float, watch: float) -> dict:
    """Одна жизнь: TINY-модель, один работник, медленный шаг сна. -> числа строки отчёта."""
    cfg = TINY._replace(tower_workers=1)
    st = Stream(cfg)
    rng = random.Random(504)
    st.text(" ".join(str(rng.randrange(40)) for _ in range(30000)))   # истории хватает на несколько кругов
    if mode == "прежде":
        st.tower_turn = lambda: False          # нить круга ничего не делает
        st.background.tower_serving = lambda: False   # шаг сна служит круг сам (как до этапа 504)
    st.hook = lambda: time.sleep(slow)
    began = st.tower.t
    st.background.resume()
    time.sleep(watch)
    st.background.pause()
    steps = st.tower.t - began
    merged = st.ttokens
    st.background.stop()
    return {"mode": mode, "steps": steps, "tokens": merged, "tps": merged / watch}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--slow", type=float, default=1.5)
    ap.add_argument("--watch", type=float, default=8.0)
    args = ap.parse_args()
    print("шаг сна замедлен до %.1f с; окно наблюдения %.0f с; один работник, малая модель" % (args.slow, args.watch))
    for mode in ("прежде", "теперь"):
        row = run(mode, args.slow, args.watch)
        print("%(mode)-8s: шагов башни %(steps)5d, токенов опыта %(tokens)7d за %(watch).0f с = %(tps)6.0f т/с" % dict(
            row, watch=args.watch))
