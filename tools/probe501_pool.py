# -*- coding: utf-8 -*-
"""Диагностика круга работников Башни: время передачи весов против времени счёта (этап 501).

Зачем: работники получают веса сообщением через канал и возвращают их тем же путём
(локальный SGD). Пока круг шёл ~13 с (1470 т/с), передача была ничтожной; после этапа
500 (4571 т/с) круг из 20 окон длится доли секунды — и доля передачи неизвестна.
Замер: круг с W окнами на одного работника — время круга против времени счёта тех же
шагов одним процессом; отдельно — цена упаковки/распаковки весов (pickle) и их размер.
Ничего не доказывает: числа для решения о размере круга и способе обмена.
Запуск: python3 tools/probe501_pool.py [--rows 6001] [--windows 20,80]
"""
from __future__ import annotations

import argparse
import os
import pickle
import random
import sys
import time
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.towerpool import TowerPool  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=6001)
    ap.add_argument("--windows", default="20,80")
    args = ap.parse_args()
    rng = random.Random(501)
    tw = Tower(args.rows, TOWER_LIVE)
    names = sorted(tw.p)
    windows = [array("q", [rng.randrange(args.rows - 4) for _ in range(TOWER_LIVE.ctx + 1)])
               for _ in range(max(int(w) for w in args.windows.split(",")))]
    t0 = time.process_time()
    for w in windows[:20]:
        tw.step(w)
    per_step = (time.process_time() - t0) / 20
    t0 = time.process_time()
    for w in windows[:4]:
        tw.loss(w)
    per_fwd = (time.process_time() - t0) / 4
    weights = [tw.p[n] for n in names]
    blob = pickle.dumps(weights, pickle.HIGHEST_PROTOCOL)
    t0 = time.process_time()
    pickle.loads(blob)
    unpickle = time.process_time() - t0
    print("строк %d: шаг %.1f мс, прямой ход %.1f мс; веса %.1f МБ (pickle высший протокол: %.0f мс на распаковку)" % (
        args.rows, per_step * 1e3, per_fwd * 1e3, len(blob) / 1e6, unpickle * 1e3))
    for count in [int(w) for w in args.windows.split(",")]:
        jobs = [windows[:count]]
        compute = count * per_step + min(4, count) * per_fwd
        pool = TowerPool(args.rows, TOWER_LIVE, 1)
        pool.dispatch([tw.p[n] for n in names], jobs)      # разогрев: работник построил башню
        while pool.poll() is None:
            time.sleep(0.01)
        t0 = time.process_time()
        w0 = time.time()
        took = pool.dispatch([tw.p[n] for n in names], jobs)
        while pool.poll() is None:
            time.sleep(0.005)
        wall = time.time() - w0
        cpu = time.process_time() - t0
        pool.close()
        print("окон %3d: круг %.2f с (процессор главного %.2f с), счёт тем же шагом %.2f с → накладные %.0f%% "
              "(%.0f т/с опыта на работника; принято %d)" % (
                  count, wall, cpu, compute, 100 * (wall - compute) / compute, count * TOWER_LIVE.ctx / wall, took))


if __name__ == "__main__":
    main()
