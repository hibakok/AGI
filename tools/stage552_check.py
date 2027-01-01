# -*- coding: utf-8 -*-
"""Проверки этапа 552 — ПОТОКОБЕЗОПАСНЫЙ МОТОР: блок аргументов ядра — свой у каждой нити.

Болезнь (по коду и faulthandler): ядра одного размера общи для всех Моторов процесса
(ref._shared, attnk._CACHE), а Kernel хранил ОДИН блок аргументов на ядро. Две Башни
(старого потока и ума) учились в двух нитях: вторая перезаписывала указатели первой,
машинный код читал чужие массивы с чужими размерами — порча весов и SIGSEGV при
прощании. Лечение: блок аргументов — threading.local у каждого ядра.

Что доказывает (секунды, только ОЗУ):
1. Блок аргументов у нити свой: в двух нитях адреса блоков одного ядра различны,
   в одной нити — одинаковы (повторный вызов тем же блоком).
2. Две Башни одного размера (общие ядра) учатся одновременно в двух нитях на разных
   потоках — без аварии; потеря каждой по завершении та же, что при одиночной учёбе
   (в пределах 1e-4): чужая нить не трогает ни массивы, ни аргументы.
3. Прогноз из третьей нити во время учёбы двух других не рвёт массивов.
4. Живая проба: ядро блочного умножения, вызванное из двух нитей с разными массивами,
   даёт каждой нити её собственный результат (до исправления — чужой).
Запуск: python3 tools/stage552_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import sys
import threading
import time
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream.motor import ref                                   # noqa: E402
from agi.stream.motor.jit import Kernel, _FN                       # noqa: E402
from agi.stream.motor.ref import zeros                             # noqa: E402
from agi.stream.transformer.config import TOWER_TINY                # noqa: E402
from agi.stream.transformer.model import Tower                     # noqa: E402

FAILED = []
PASSED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    (PASSED if ok else FAILED).append(name)
    return ok


def check_blocks() -> None:
    """Блоки аргументов — по нити."""
    kern = Kernel(_FN(0), 12)
    mine = kern._addr                     # блок главной нити живёт, пока работает чужая — иначе адрес переиспользуется
    seen = {}

    def other() -> None:
        seen["other"] = kern._addr
    t = threading.Thread(target=other)
    t.start()
    t.join()
    check("адрес блока в другой нити иной, в своей — устойчив", seen["other"] != mine and kern._addr == mine,
          "{} / {}".format(mine, seen["other"]))


def _stream(seed: int, n: int = 4000) -> list:
    rng = random.Random(seed)
    out = []
    while len(out) < n:
        out.extend(rng.randrange(6, 40) for _ in range(rng.randrange(2, 9)))
        out.append(seed % 6)
    return out


def _train(tower: Tower, stream: list, steps: int, out: list) -> None:
    ctx = tower.cfg.ctx
    for k in range(steps):
        at = (k * ctx) % (len(stream) - ctx - 1)
        out.append(tower.step(array("q", stream[at:at + ctx + 1])))


def check_parallel() -> None:
    """Две Башни одного размера в двух нитях: результат как при одиночной учёбе."""
    k, err = ref.build()
    if err:
        check("мотор машинного кода доступен", False, str(err))
        return
    a, b = _stream(1), _stream(2)
    steps = 60
    solo = []
    for stream in (a, b):
        tower = Tower(64, TOWER_TINY)
        _train(tower, stream, steps, [])
        solo.append(tower)
    par = [Tower(64, TOWER_TINY), Tower(64, TOWER_TINY)]
    losses = [[], []]
    threads = [threading.Thread(target=_train, args=(par[i], s, steps, losses[i])) for i, s in enumerate((a, b))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    worst = 0.0
    for i in range(2):
        for name in par[i].p:
            x, y = par[i].p[name], solo[i].p[name]
            worst = max(worst, max(abs(p - q) for p, q in zip(x, y)))
    check("две Башни учатся одновременно; веса каждой те же, что при одиночной учёбе (общие ядра не мешают)",
          worst < 1e-4, "наибольшее расхождение весов {:.2e}".format(worst))
    check("потери обеих нитей конечны (ни одна не стала NaN от чужих указателей)",
          all(all(x == x and abs(x) < 1e6 for x in losses[i]) for i in range(2)),
          "последние {}".format([round(losses[i][-1], 3) if losses[i] else None for i in range(2)]))


def check_forecast_during_training() -> None:
    """Прогноз из третьей нити во время учёбы двух других."""
    a, b = _stream(3), _stream(4)
    par = [Tower(64, TOWER_TINY), Tower(64, TOWER_TINY)]
    stop = threading.Event()
    errors = []

    def trainer(tower: Tower, stream: list) -> None:
        try:
            ctx = tower.cfg.ctx
            while not stop.is_set():
                tower.step(array("q", stream[:ctx + 1]))
        except Exception as exc:  # noqa: BLE001
            errors.append(repr(exc))

    def asker() -> None:
        try:
            while not stop.is_set():
                par[0].probs_last(array("q", a[:16]))
        except Exception as exc:  # noqa: BLE001
            errors.append(repr(exc))

    threads = [threading.Thread(target=trainer, args=(par[0], a)), threading.Thread(target=trainer, args=(par[1], b)),
               threading.Thread(target=asker)]
    for t in threads:
        t.start()
    time.sleep(1.0)
    stop.set()
    for t in threads:
        t.join()
    check("прогноз из третьей нити во время учёбы двух других — без аварий и порчи",
          not errors and all(len(t.p["E"]) == 3 * t.rows * t.cfg.d for t in par), str(errors[:1]))


def check_kernel_isolation() -> None:
    """Живая проба: одно ядро block_matvec из двух нитей с разными массивами — каждой свой результат."""
    k, err = ref.build()
    if err:
        return
    d = 16
    run = k.block_matvec(d)
    W = array("f", [float(i + 1) for i in range(d * d)])
    X1 = array("f", [1.0] * d)
    X2 = array("f", [2.0] * d)
    Y1, Y2 = zeros(d), zeros(d)
    bad = []

    def worker(X, Y, want):
        for _ in range(2000):
            zero(Y)
            run(W, X, Y, d, 1)
            if abs(Y[0] - want) > 1e-3:
                bad.append(Y[0])
                return
    t1 = threading.Thread(target=worker, args=(X1, Y1, 136.0))
    t2 = threading.Thread(target=worker, args=(X2, Y2, 272.0))
    t1.start(); t2.start(); t1.join(); t2.join()
    check("одно ядро из двух нитей даёт каждой свой результат", not bad, str(bad[:1]))


def zero(a) -> None:
    import ctypes
    ctypes.memset(a.buffer_info()[0], 0, a.buffer_info()[1] * a.itemsize)


def run_all() -> None:
    """Все проверки этапа 552."""
    random.seed(552)
    check_blocks()
    check_parallel()
    check_forecast_during_training()
    check_kernel_isolation()
    print("stage552: проверок {}, провалов {}".format(len(PASSED) + len(FAILED), len(FAILED)))
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
