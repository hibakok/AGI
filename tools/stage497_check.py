# -*- coding: utf-8 -*-
"""Проверки этапа 497 — МНОГОЯДЕРНЫЙ СОН ВНИМАНИЯ (сессия 287).

Что проверяется (секунды):
0. Настройка: полная модель — работников «по числу ядер» (-1), малая (проверки) — 0;
   auto_workers() даёт от 1 до WORKERS_MAX.
2. Среднее весов (mean_into) равно среднему арифметическому, посчитанному в Python.
3. Пул равен ручному локальному SGD: два круга на точном режиме (без случайных
   соперников) — веса после усреднения совпадают с эталоном, где копии учатся
   вручную теми же шагами; эталон-копии получают от главного ту же часть
   массивов, что и работники пула (веса и, при SHARE_MOMENTS, моменты Адама).
4. Работники — разные процессы (pid отличаются от главного и друг от друга).
5. Павший работник не рвёт круг: его результат None, остальные собраны; когда
   не осталось живых — пул честно говорит «не жив».
6. Шов: Stream с работниками — attn_wake создаёт пул, сон раздаёт круги и
   собирает среднее (attn.t растёт, строка «статуса» называет работников),
   attn_sleep_end закрывает их.
7. Фоновая петля: Background.resume будит работников в главной нити,
   Background.stop закрывает их (работники не переживают прощание).
"""
from __future__ import annotations

import math
import os
import random
import sys
import tempfile
import time
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.config import DEFAULT, TINY  # noqa: E402
from agi.stream.motor import attnpool, attnstore  # noqa: E402
from agi.stream.motor.attn import Attn, AttnConfig  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402

RESULTS: list = []
ARRAYS = attnstore.ARRAYS


def expect(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append(ok)
    print("[ {} ] {} — {}".format("OK" if ok else "FAIL", name, detail))


def _model(seed: int = 497) -> Attn:
    random.seed(seed)
    cfg = AttnConfig(d=16, ctx=16, h=16, heads=2, negs=0, table=1 << 10, lr=0.004)
    rows = 40
    m = Attn(rows, cfg, [-math.log(rows)] * rows)
    m.set_counts([1] * rows)
    return m


def _part(m: Attn, name: str) -> int:
    """Длина передаваемой работнику части массива: с моментами Адама (SHARE_MOMENTS) или только веса."""
    return len(getattr(m, name)) // (1 if attnpool.SHARE_MOMENTS else attnpool.PARTS)


def _copy_weights(dst: Attn, src: Attn) -> None:
    """Как работник получает состояние главного: та же часть массива, что переносит пул."""
    for name in ARRAYS:
        n = _part(src, name)
        getattr(dst, name)[:n] = getattr(src, name)[:n]


def _seq(n: int, seed: int) -> array:
    rng = random.Random(seed)
    return array("q", [rng.randrange(36) for _ in range(16 + n)])


def _collect(pool) -> list:
    while True:
        results = pool.poll()
        if results is not None:
            return results
        time.sleep(0.005)


def check_config() -> None:
    expect("полная модель: работников сна «по числу ядер» (-1)", DEFAULT.attn_workers == -1, str(DEFAULT.attn_workers))
    expect("малая модель (проверки): сон в одной нити (0)", TINY.attn_workers == 0, str(TINY.attn_workers))
    n = attnpool.auto_workers()
    expect("auto_workers: 0 на двух ядрах, иначе 2…потолок", n == 0 or 2 <= n <= attnpool.WORKERS_MAX, str(n))


def check_mean() -> None:
    m = _model()
    rng = random.Random(1)
    parts = []
    for _ in range(3):
        parts.append([array("f", [rng.uniform(-2, 2) for _ in range(_part(m, name))]) for name in ARRAYS])
    moments = [getattr(m, name)[_part(m, name):] for name in ARRAYS]     # хвост за передаваемой частью (пуст при SHARE_MOMENTS)
    attnpool.mean_into(m, parts)
    worst = 0.0
    for i, name in enumerate(ARRAYS):
        a = getattr(m, name)
        want = [sum(p[i][j] for p in parts) / len(parts) for j in range(len(parts[0][i]))]
        worst = max(worst, max(abs(x - y) for x, y in zip(a, want)))
    expect("среднее = среднее арифметическое (все пять массивов)", worst < 1e-4, "%.1e" % worst)
    expect("хвост массива за передаваемой частью не тронут", all(getattr(m, name)[_part(m, name):] == old for name, old in zip(ARRAYS, moments)))


def check_local_sgd() -> None:
    """Два круга пула против ручного локального SGD: копии с собственными моментами Адама,
    веса каждой копии в начале круга — среднее предыдущего круга."""
    m = _model()
    pool = attnpool.AttnPool(m, 2)
    refs = []
    for _ in range(2):
        r = _model()
        _copy_weights(r, m)
        refs.append(r)
    jobs = [[_seq(48, 10 + i), _seq(48, 20 + i)] for i in range(2)]
    worst = 0.0
    for rnd in range(2):
        pool.dispatch(m, [(s, False) for s in jobs[rnd]], None, pool.gen, 99 + rnd)
        results = _collect(pool)
        live = [r for r in results if r is not None]
        expect("круг %d: оба работника вернули веса" % (rnd + 1), len(live) == 2, str([r is not None for r in results]))
        for ref, seq in zip(refs, jobs[rnd]):
            _copy_weights(ref, m)
            for pos in range(16, len(seq)):
                ref.step(seq[pos - 16:pos], seq[pos])
        attnpool.mean_into(m, [r["weights"] for r in live])
        expect("круг %d: шаги работников равны шагам эталона" % (rnd + 1),
               all(r["t"] == ref.t for r, ref in zip(live, refs)), "%s / %s" % ([r["t"] for r in live], [ref.t for ref in refs]))
        for name in ARRAYS:
            a, want = getattr(m, name), getattr(refs[0], name)
            b = getattr(refs[1], name)
            n = _part(m, name)                                 # сравнивается передаваемая часть (веса; с SHARE_MOMENTS — и моменты)
            scale = max(max(abs(v) for v in want[:n]), 1e-6)
            for i in range(n):
                worst = max(worst, abs(a[i] - 0.5 * (want[i] + b[i])) / scale)
    pool.close()
    expect("веса после усреднения = ручной локальный SGD (два круга)", worst < 1e-4, "%.1e" % worst)


def check_message_weights() -> None:
    """Без общей памяти (файл недоступен) веса идут сообщением: тот же круг, тот же результат."""
    saved = attnpool._Shared

    def no_memory(*args, **kwargs):
        raise OSError("общая память недоступна")

    attnpool._Shared = no_memory
    try:
        m = _model()
        pool = attnpool.AttnPool(m, 2)
        pool.dispatch(m, [(_seq(32, 31), False), (_seq(32, 32), False)], None, pool.gen, 5)
        results = _collect(pool)
        pool.close()
    finally:
        attnpool._Shared = saved
    live = [r for r in results if r is not None]
    expect("веса сообщением (общая память недоступна): оба работника ответили весами",
           len(live) == 2 and all(len(r["weights"]) == len(ARRAYS) for r in live))


def check_processes() -> None:
    m = _model()
    pool = attnpool.AttnPool(m, 2)
    pool.dispatch(m, [(_seq(32, 3), False), (_seq(32, 4), False)], None, pool.gen, 7)
    results = _collect(pool)
    pids = [r["pid"] for r in results if r is not None]
    expect("работники — разные процессы", len(set(pids)) == 2 and os.getpid() not in pids,
           "главный %d, работники %s" % (os.getpid(), pids))
    pool.close()


def check_dead_worker() -> None:
    m = _model()
    pool = attnpool.AttnPool(m, 2)
    pool._procs[0].terminate()
    pool._procs[0].join(2)
    took = pool.dispatch(m, [(_seq(16, 5), False)], None, pool.gen, 11)
    results = _collect(pool)
    expect("павший работник: круг собран с остального", took == 1 and sum(r is not None for r in results) == 1
           and pool.live() == 1, "%d взяли, живых %d" % (took, pool.live()))
    pool._procs[1].terminate()
    pool._procs[1].join(2)
    expect("не осталось живых — пул не жив", not pool.alive() and pool.live() == 0)
    pool.close()


def _stream(workers: int) -> Stream:
    config = TINY._replace(attn_workers=workers)
    return Stream(config, None)


def check_stream() -> None:
    stream = _stream(2)
    for n in range(12):
        stream.turn("киты дышат лёгкими и живут в океане %d" % n, "понял про китов %d" % n)
    stream.attn_wake()
    expect("attn_wake (главная нить): работники созданы", stream._attn_pool is not None and stream._attn_pool.live() == 2)
    for _ in range(40):
        stream.replay_step()
        time.sleep(0.01)
        if stream.atokens > 0 and not stream._attn_pool.busy():
            break
    expect("сон работников: круги собраны, шаги Внимания растут", stream.atokens > 0 and stream.attn.t > 0,
           "токенов работниками %d, шагов %d, скорость %.0f т/с" % (stream.atokens, stream.attn.t, stream.aspeed or 0))
    line = stream._attn_line()
    expect("строка состояния называет работников сна", "сон на 2 работниках" in line, line[-90:])
    stream.attn_sleep_end()
    expect("attn_sleep_end закрывает работников", stream._attn_pool is None and stream._attn_pool_off)


def check_background() -> None:
    stream = _stream(2)
    for n in range(6):
        stream.turn("привет %d" % n, "привет, я слушаю %d" % n)
    stream.background.resume()
    expect("Background.resume будит работников в главной нити", stream._attn_pool is not None)
    time.sleep(0.05)
    stream.background.pause()
    stream.background.stop()
    expect("Background.stop закрывает работников до записи модели", stream._attn_pool is None and stream._attn_pool_off)


def run_all() -> None:
    check_config()
    check_mean()
    check_local_sgd()
    check_processes()
    check_message_weights()
    check_dead_worker()
    check_stream()
    check_background()
    failed = RESULTS.count(False)
    print("stage497_check: " + ("все проверки пройдены" if not failed else "FAIL %d из %d" % (failed, len(RESULTS))))
    return 1 if failed else 0   # код выхода отдаёт __main__ (stagerun/CI звали run_all и видели «упал: SystemExit»)


if __name__ == "__main__":
    sys.exit(run_all())
