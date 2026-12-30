# -*- coding: utf-8 -*-
"""Проверки этапа 495 — ВНИМАНИЕ НА МОТОРЕ: индукционные головки по длинному окну.

Кирпичики в ОЗУ (около 20 секунд): градиенты внимания совпадают с независимым
эталоном двойной точности (прямой ход, все веса и вложения); модель выучивает
периодическую последовательность; индукционная головка — пара «ключ → значение»
со случайным значением связывается на расстоянии 12 (дальше окна Мотора 8),
а Мотор на той же задаче остаётся у случайного угадывания; окно не кратное 4
дополняется пустыми строками (они не получают внимания); запись и чтение
возвращают те же веса; поправка на выбор соперников даёт сумму вероятностей 1
(дефект этапа 494: последний из 129 соперников оставался без масштаба); живой
путь: оборот меряет потерю, сон учит, порождение берёт вероятности внимания,
строка состояния его называет, запись фасадом сохраняет веса.

Запуск: selfcheck --stages 495.
"""
from __future__ import annotations

import math
import os
import platform
import random
import sys
import tempfile
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from checklib import expect  # noqa: E402

os.environ.setdefault("AGI_STREAM_TINY", "1")

from agi.stream.motor import attnstore  # noqa: E402
from agi.stream.motor.attn import Attn, AttnConfig  # noqa: E402
from agi.stream.motor.net import Motor, MotorConfig  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.config import TINY  # noqa: E402

X86 = platform.machine().lower() in ("x86_64", "amd64", "x64")
FILLERS, KEYS, VALUES = 40, 30, 30


def _reference(m: Attn, ctx: list, tgt: int) -> dict:
    """Независимый эталон (вещества двойной точности, списки): градиенты потери по W, Wq, Wkv, E."""
    cfg = m.cfg
    d, H, dh, T = cfg.d, cfg.heads, m.dh, len(ctx)
    E = [[m.E[r * d + c] for c in range(d)] for r in range(m.rows)]
    Wkv = [[m.Wkv[a * 4 * d + b] for b in range(4 * d)] for a in range(2 * d)]
    Wq = [[m.Wq[a * d + b] for b in range(d)] for a in range(d)]
    W = [[m.W[a * m.dx + b] for b in range(m.dx)] for a in range(cfg.h)]
    U = [[m.U[r * m.uw + c] for c in range(m.uw)] for r in range(m.rows)]
    X = [[E[t][c] for c in range(d)] for t in ctx]
    zero = [0.0] * d
    IN = [(X[j - 1] if j else zero) + X[j] + (X[j + 1] if j < T - 1 else zero) + zero for j in range(T)]
    KV = [[sum(Wkv[a][b] * IN[j][b] for b in range(4 * d)) for a in range(2 * d)] for j in range(T)]
    xl = X[-1]
    q = [sum(Wq[a][b] * xl[b] for b in range(d)) for a in range(d)]
    P = [[0.0] * T for _ in range(H)]
    out = [0.0] * d
    for hh in range(H):
        off = hh * dh
        s = [m.scale * sum(q[off + i] * KV[j][off + i] for i in range(dh)) - m._slopes[hh] * (T - 1 - j) for j in range(T)]
        mx = max(s)
        z = sum(math.exp(v - mx) for v in s)
        P[hh] = [math.exp(v - mx) / z for v in s]
        for i in range(dh):
            out[off + i] = sum(P[hh][j] * KV[j][d + off + i] for j in range(T))
    z = out + xl + [1.0] + [0.0] * (m.dx - 2 * d - 1)
    pre = [sum(W[a][b] * z[b] for b in range(m.dx)) for a in range(cfg.h)]
    gh = [1.0 if pre[a] > 0 else 0.0 for a in range(cfg.h)]
    h2 = [p if p > 0 else 0.0 for p in pre] + [1.0] + [0.0] * (m.hx - cfg.h - 1) + z
    lg = [sum(U[r][c] * h2[c] for c in range(m.uw)) for r in range(m.rows)]
    mx = max(lg)
    zz = sum(math.exp(v - mx) for v in lg)
    pr = [math.exp(v - mx) / zz for v in lg]
    g2 = [sum((pr[r] - (1.0 if r == tgt else 0.0)) * U[r][c] for r in range(m.rows)) for c in range(m.uw)]
    ghid = [g2[a] * gh[a] for a in range(cfg.h)]
    gW = {(a, b): ghid[a] * z[b] for a in range(cfg.h) for b in range(m.dx)}
    gz = [g2[m.hx + i] + sum(W[a][i] * ghid[a] for a in range(cfg.h)) for i in range(m.dx)]
    gout, gxl = gz[:d], gz[d:2 * d]
    gq = [0.0] * d
    gKV = [[0.0] * (2 * d) for _ in range(T)]
    for hh in range(H):
        off = hh * dh
        dp = [sum(gout[off + i] * KV[j][d + off + i] for i in range(dh)) for j in range(T)]
        centre = sum(P[hh][j] * dp[j] for j in range(T))
        ds = [P[hh][j] * (dp[j] - centre) * m.scale for j in range(T)]   # этап 499: масштаб 1/sqrt(dh), как в прямом ходе
        for i in range(dh):
            gq[off + i] = sum(ds[j] * KV[j][off + i] for j in range(T))
        for j in range(T):
            for i in range(dh):
                gKV[j][d + off + i] += P[hh][j] * gout[off + i]
                gKV[j][off + i] += ds[j] * q[off + i]
    gWq = {(a, b): gq[a] * xl[b] for a in range(d) for b in range(d)}
    gWkv = {(a, b): sum(gKV[j][a] * IN[j][b] for j in range(T)) for a in range(2 * d) for b in range(4 * d)}
    gE = {}
    for j in range(T):
        gin = [sum(Wkv[a][b] * gKV[j][a] for a in range(2 * d)) for b in range(4 * d)]
        parts = [(j, gin[d:2 * d])]
        if j:
            parts.append((j - 1, gin[:d]))
        if j < T - 1:
            parts.append((j + 1, gin[2 * d:3 * d]))
        for at, part in parts:
            for b in range(d):
                gE[(at, b)] = gE.get((at, b), 0.0) + part[b]
    for b in range(d):
        gE[(T - 1, b)] += gxl[b] + sum(Wq[a][b] * gq[a] for a in range(d))
    return {"W": gW, "Wq": gWq, "Wkv": gWkv, "E": gE, "P": P, "lg": lg}


def check_gradient() -> None:
    """Градиенты внимания против независимого эталона двойной точности."""
    cfg = AttnConfig(d=16, ctx=12, h=16, heads=2, negs=0, keep=0.0, lr=0.0)
    rows = 40
    m = Attn(rows, cfg, [-3.0] * rows)
    rng = random.Random(1)
    ctx = [rng.randrange(rows - 4) for _ in range(cfg.ctx)]
    tgt = rng.randrange(rows - 4)
    ref = _reference(m, ctx, tgt)
    m.forward(array("q", ctx))
    lg = m.logits_full()
    expect("прямой ход совпадает с эталоном (логиты)", max(abs(a - b) for a, b in zip(lg, ref["lg"])) < 1e-3,
           str(max(abs(a - b) for a, b in zip(lg, ref["lg"]))))
    for hh in range(cfg.heads):
        expect("веса внимания совпадают с эталоном (голова %d)" % hh,
               max(abs(a - b) for a, b in zip(m.attend(array("q", ctx))[hh], ref["P"][hh])) < 1e-4)
    m._softmax(lg, m.prob, rows)
    cands = array("q", list(range(rows)))
    p = array("f", [m.prob[i] - (1.0 if i == tgt else 0.0) for i in cands])
    m._backward(array("q", ctx), tgt, cands, p)
    for name, arr, width in (("W", m.gw, m.dx), ("Wq", m.gWq, cfg.d), ("Wkv", m.gWkv, 4 * cfg.d)):
        worst = max(abs(arr[a * width + b] - v) / max(1e-6, abs(arr[a * width + b]) + abs(v))
                    for (a, b), v in ref[name].items())
        expect("градиент %s совпадает с эталоном" % name, worst < 1e-3, str(worst))
    worst = max(abs(m.gE[j * cfg.d + b] - v) / max(1e-6, abs(m.gE[j * cfg.d + b]) + abs(v))
                for (j, b), v in ref["E"].items())
    expect("градиент вложений E совпадает с эталоном (на каждую позицию окна)", worst < 1e-3, str(worst))


def check_learning() -> None:
    """Периодическая последовательность: потеря по полному словарю падает."""
    rows = 12
    m = Attn(rows, AttnConfig(d=16, ctx=8, h=32, heads=2, negs=16, table=1 << 10), [-math.log(rows)] * rows)
    m.set_counts([1] * rows)
    seq = [0, 1, 2, 3, 4, 5] * 40
    first = None
    for pos in range(8, len(seq)):
        ctx = array("q", seq[pos - 8:pos])
        if first is None:
            first = m.loss_full(ctx, seq[pos])
        m.step(ctx, seq[pos])
    last = m.loss_full(array("q", seq[-8:]), 0)
    expect("внимание выучивает период (потеря падает)", last < first * 0.2, "%s -> %s" % (first, last))


def _induction(m, examples: int, gap: int, seed: int = 11) -> float:
    """Пара «ключ → значение» (значение случайно) через gap пустых слов, вопрос — повтор ключа."""
    rows = FILLERS + KEYS + VALUES + 4
    rng = random.Random(seed)
    ctx_len = m.cfg.ctx
    tail = []                                   # потеря последних 100 вопросов (один пример — шум)
    for n in range(examples):
        key = FILLERS + rng.randrange(KEYS)
        value = FILLERS + KEYS + rng.randrange(VALUES)
        seq = [key, value] + [rng.randrange(FILLERS) for _ in range(gap)] + [key, value]
        seq = [rows - 4] * (ctx_len - 2) + seq
        for pos in range(ctx_len - 1, len(seq) - 1):
            ctx = array("q", seq[pos - ctx_len + 1:pos + 1])
            if pos + 1 == len(seq) - 1:
                tail.append(m.loss_full(ctx, value))
            m.step(ctx, seq[pos + 1])
    return sum(tail[-100:]) / len(tail[-100:])


def check_induction() -> None:
    """Связывание на расстоянии 12: внимание выучивает, Мотор (окно 8) — нет."""
    rows = FILLERS + KEYS + VALUES + 4
    attn = Attn(rows, AttnConfig(d=16, ctx=32, h=64, heads=2, negs=32, table=1 << 12, lr=0.004), [-math.log(rows)] * rows)
    attn.set_counts([1] * rows)
    loss = _induction(attn, 2000, 12)
    expect("внимание связывает пару на расстоянии 12 (дальше окна Мотора)", loss < 1.0, str(loss))
    motor = Motor(rows, MotorConfig(dc=16, ctx=8, h=64, negs=32, table=1 << 12, lr=0.004), [-math.log(rows)] * rows)
    motor.set_counts([1] * rows)
    base = _induction(motor, 600, 12)
    expect("Мотор с окном 8 не связывает на расстоянии 12 (честный контраст)", base > 3.0, str(base))


def check_padding() -> None:
    """Окно не кратное 4: пустые строки не получают внимания, потеря конечна."""
    rows = 16
    m = Attn(rows, AttnConfig(d=8, ctx=16, h=16, heads=2, negs=8, table=1 << 10), [-math.log(rows)] * rows)
    m.set_counts([1] * rows)
    ctx = array("q", [1, 2, 3, 4, 5])
    loss = m.loss_full(ctx, 6)
    expect("окно длины 5: потеря конечна", math.isfinite(loss), str(loss))
    weights = m.attend(ctx)
    expect("пустые строки окна не получают внимания (веса — только настоящим строкам, сумма 1)",
           all(len(w) == 5 and abs(sum(w) - 1.0) < 1e-4 and all(v > 0.0 for v in w) for w in weights),
           str([sum(w) for w in weights]))
    m.step(ctx, 6)
    expect("шаг учёбы на окне длины 5 не портит числа", math.isfinite(m.loss_full(ctx, 6)), str(m.loss_full(ctx, 6)))


def check_store() -> None:
    """Запись и чтение возвращают те же веса."""
    m = Attn(16, AttnConfig(d=8, ctx=8, h=16, heads=2, negs=8, table=1 << 10), [-2.0] * 16)
    m.set_counts([1] * 16)
    m.step(array("q", range(8)), 3)
    again = attnstore.loads(attnstore.dumps(m))
    same = all(list(a) == list(getattr(again, n)) for n, a in (("E", m.E), ("Wkv", m.Wkv), ("Wq", m.Wq), ("W", m.W), ("U", m.U)))
    expect("запись и чтение возвращают те же веса и счётчик шагов", same and again.t == m.t, str(again.t))


def check_correction() -> None:
    """Поправка на выбор соперников: сумма вероятностей 1 у Мотора и у Внимания (дефект 494: mulv по 4 числа)."""
    rows = 32
    for name, m in (("мотор", Motor(rows, MotorConfig(dc=8, ctx=4, h=16, negs=128, table=1 << 10), [-3.0] * rows)),
                    ("внимание", Attn(rows, AttnConfig(d=8, ctx=8, h=16, heads=2, negs=128, table=1 << 10), [-3.0] * rows))):
        m.set_counts([1] * rows)
        m.forward(array("q", range(4 if name == "мотор" else 8)))
        if name == "мотор":
            pass
        else:
            m.logits_full()
        cands = array("q", [1] + [i % rows for i in range(128)])
        lc = array("f", [0.1 * i for i in range(len(cands))])
        total, p = m._corrected(lc, cands)
        expect("поправка на выбор даёт сумму 1 (%s, 129 соперников)" % name, abs(sum(p) - 1.0) < 1e-5, str(sum(p)))


def check_stream() -> None:
    """Живой путь: оборот, сон, порождение, строка состояния, запись фасадом."""
    folder = tempfile.mkdtemp()
    stream = Stream(TINY, folder)
    for n in range(3):
        stream.turn("киты дышат лёгкими и живут в океане %d" % n, "понял про китов %d" % n)
    expect("оборот меряет потерю внимания", stream.aloss is not None, str(stream.aloss))
    for _ in range(12):
        stream.replay_step()
    expect("сон учит внимание", stream.attn.t > 0, str(stream.attn.t))
    expect("доля внимания в смеси — число от 0 до 1", 0.0 <= stream.ashare <= 1.0, str(stream.ashare))
    stream.ashare = 0.5
    out = stream.forecast(stream.context("киты"))
    expect("порождение с видом «внимание» работает", out is not None and bool(out[0]), str(out))
    expect("строка состояния называет внимание", "внимание" in stream._attn_line(), stream._attn_line())
    stream.save()
    weights = list(stream.attn.U[:64])
    again = Stream(TINY, folder)
    again.load()
    expect("фасад записывает и читает внимание", again.attn.t == stream.attn.t and list(again.attn.U[:64]) == weights)


def run_all() -> None:
    check_gradient()
    check_learning()
    check_induction()
    check_padding()
    check_store()
    check_correction()
    check_stream()


if __name__ == "__main__":
    run_all()
    print("stage495_check: все проверки пройдены")
