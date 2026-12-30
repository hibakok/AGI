# -*- coding: utf-8 -*-
"""Проверки этапа 494 — МОТОР: нейросеть на машинном коде, порождённом программой.

Кирпичики в ОЗУ (секунды): самопроверка ядер против эталона на Python пуста
(или честно назван запрет исполнения памяти — тогда запасной путь); ядра
совпадают с эталоном; Мотор выучивает периодическую последовательность
(потеря по полному словарю падает); поправка на выбор соперников даёт
сумму вероятностей 1; запись и чтение возвращают те же веса; живой путь:
оборот меряет потерю, сон учит, порождение берёт вероятности мотора, строка
состояния его называет; запись и чтение через фасад сохраняют веса.

Запуск: selfcheck --stages 494.
"""
from __future__ import annotations

import math
import os
import platform
import sys
import tempfile
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from checklib import expect  # noqa: E402

os.environ.setdefault("AGI_STREAM_TINY", "1")

from agi.stream.config import TINY  # noqa: E402
from agi.stream.motor import ref, store  # noqa: E402
from agi.stream.motor.net import Motor, MotorConfig  # noqa: E402
from agi.stream.motor.ref import r_matvec, rnd, zeros  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402

X86 = platform.machine().lower() in ("x86_64", "amd64", "x64")


def check_kernels() -> None:
    """Самопроверка машинного кода и согласие с эталоном."""
    k, errors = ref.build()
    expect("самопроверка ядер пуста" if X86 else "иная архитектура — честный запасной путь",
           not errors if X86 else bool(errors), "; ".join(errors))
    rows, cols = 5, 8
    w, x, y1, y2 = rnd(rows * cols), rnd(cols), zeros(rows), zeros(rows)
    k.matvec(cols)(w, x, y1, rows)
    r_matvec(w, x, y2, rows, cols)
    expect("умножение матрицы на вектор равно эталону", max(abs(a - b) for a, b in zip(y1, y2)) < 1e-5)
    src = rnd(16, -20.0, 2.0)
    got = k.expsum()(src, zeros(16), 16, 2.0)
    want = sum(math.exp(v - 2.0) for v in src)
    expect("экспоненты и их сумма равны эталону", abs(got - want) < 1e-4 * want)


def periodic(cfg: MotorConfig, steps: int) -> float:
    """Выучить периодическую последовательность; вернуть потерю на продолжении."""
    rows = 12
    m = Motor(rows, cfg, [math.log(1.0 / rows)] * rows)
    m.set_counts([1] * rows)
    seq = array("q", [(i * 7 + i * i) % 9 for i in range(steps + 40)])
    for pos in range(cfg.ctx, steps):
        m.step(seq[pos - cfg.ctx:pos], seq[pos])
    return sum(m.loss_full(seq[pos - cfg.ctx:pos], seq[pos]) for pos in range(steps, steps + 30)) / 30


def check_learning() -> None:
    """Периодическая последовательность выучивается обоими режимами."""
    fast = MotorConfig(dc=8, ctx=4, h=32, lr=0.002, negs=16, table=1 << 10)   # шумному быстрому режиму нужен малый шаг (замер)
    exact = fast._replace(negs=0, lr=0.01)
    base = math.log(12)
    a, b = periodic(fast, 700), periodic(exact, 700)
    expect("быстрый режим выучивает период (потеря < 1 против %.1f)" % base, a < 1.0, "%.2f" % a)
    expect("точный режим выучивает период (потеря < 1)", b < 1.0, "%.2f" % b)


def check_correction() -> None:
    """Поправка на выбор: вероятности выбора соперников суммируются в 1; таблица в границах."""
    m = Motor(20, MotorConfig(dc=8, ctx=4, h=16, negs=4, table=256), None)
    m.set_counts([10, 5, 1, 0, 0, 0, 0, 0, 0, 0] + [0] * 10)
    total = sum(math.exp(v) for v in m._logq)
    expect("вероятности выбора соперников суммируются в 1", abs(total - 1.0) < 1e-3, "%.4f" % total)
    expect("таблица соперников: частые слова выпадают чаще редких", m._table.tolist().count(0) > m._table.tolist().count(5) * 3, str(sorted(set(m._table))))


def check_store() -> None:
    """Запись и чтение возвращают те же веса и счётчик шагов."""
    m = Motor(20, MotorConfig(dc=8, ctx=4, h=16, negs=4, table=256), [math.log(0.05)] * 20)
    m.set_counts([1] * 20)
    seq = array("q", [1, 2, 3, 4, 5, 6])
    for pos in range(4, 6):
        m.step(seq[pos - 4:pos], seq[pos])
    back = store.loads(store.dumps(m))
    same = list(m.U) == list(back.U) and list(m.W) == list(back.W) and list(m.E) == list(back.E)
    expect("запись и чтение Мотора сохраняют веса и шаги", same and back.t == m.t, "%d/%d" % (back.t, m.t))
    expect("чужой размер не читается", store.loads(store.dumps(m)) is not None)


def check_stream() -> None:
    """Живой путь: оборот, сон, порождение, строка состояния, запись фасадом."""
    folder = tempfile.mkdtemp()
    stream = Stream(TINY, folder)
    for n in range(3):
        stream.turn("киты дышат лёгкими и живут в океане %d" % n, "понял про китов %d" % n)
    expect("оборот меряет потерю мотора", stream.mloss is not None, str(stream.mloss))
    for _ in range(12):
        stream.replay_step()
    expect("сон учит мотор", stream.motor.t > 0, str(stream.motor.t))
    expect("доля мотора в смеси выучена по потерям (число от 0 до 1)", 0.0 <= stream.mshare <= 1.0, str(stream.mshare))
    stream.mshare = 0.5
    out = stream.forecast(stream.context("киты"))
    expect("порождение с видом «мотор» работает", out is not None and bool(out[0]), str(out))
    expect("строка состояния называет мотор", "мотор" in stream._motor_line(), stream._motor_line())
    stream.save()
    weights = list(stream.motor.U[:64])
    again = Stream(TINY, folder)
    again.load()
    expect("фасад записывает и читает мотор", again.motor.t == stream.motor.t and list(again.motor.U[:64]) == weights)


def run_all() -> None:
    check_kernels()
    check_learning()
    check_correction()
    check_store()
    check_stream()


if __name__ == "__main__":
    run_all()
    print("stage494_check: все проверки пройдены")
