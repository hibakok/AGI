# -*- coding: utf-8 -*-
"""Проверки этапа 489 — Свои слова Коры: модель предлагает слова сама и учится на трудных соперниках.

Кирпичики без запуска программы (секунды): столбцы выходных векторов дают
ТОЧНО те же произведения «слово · h», что пословный счёт (отрицательные
поля и отрицательные суммы); до учёбы модель по полному словарю равна
частотной базе и предлагает самые частые слова; полный словарь столбцами
совпадает с пословным softmax после учёбы; цель — всегда в списке обучения,
свои слова входят в список; после учёбы на потоке, где цель вне чужих
кандидатов, потеря по полному словарю падает ниже базы (модель ПОДНИМАЕТ
цель и ОПУСКАЕТ соперников — то, чего не умела живая Кора-2); живой путь —
строка «статуса» называет покрытие своих слов, порождение работает,
перезагрузка возвращает кору и свои слова.

Запуск: selfcheck --stages 489.
"""
from __future__ import annotations

import math
import os
import random
import sys
import tempfile
from array import array
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from checklib import expect, isolated_data_dir  # noqa: E402

import agi.stream.neuro.store as storage  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.neuro import Neuro, learn_cands, losses_full  # noqa: E402
from agi.stream.neuro import pack  # noqa: E402
from agi.stream.neuro.full import learn_full  # noqa: E402
from agi.stream.neuro.suggest import losses_own, suggest  # noqa: E402
from agi.stream.neuro.train import cands_mixed, losses  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import Vocab  # noqa: E402

NOISE = ["вока", "трем", "зуль", "ноко", "пель", "рума", "свет", "дина"]
LESSON = "киты дышат лёгкими"


def _tiny() -> tuple:
    """Малая кора и словарь с шумом: цель LESSON — редкое слово вне частых."""
    vocab = Vocab(TINY)
    rng = random.Random(5)
    text = " ".join(rng.choice(NOISE) for _ in range(400))
    ids = vocab.encode(text)
    vocab.count(ids)
    return vocab, ids, rng


def check_cols() -> None:
    """Столбцы точны против пословного счёта (знаки, отрицательные суммы)."""
    rng = random.Random(1)
    d, rows = 16, 40
    flat = array('q', [rng.randint(-(1 << 40), 1 << 40) for _ in range(rows * d)])
    cols = pack.cols(flat, d)
    h = array('q', [rng.randint(-(1 << 22), 1 << 22) for _ in range(d)])
    acc = 0
    for value, col in zip(h, cols):
        acc += (value >> 12) * col
    lanes = pack.unpack(acc, rows)
    same = all(lanes[w] == sum((h[i] >> 12) * flat[w * d + i] for i in range(d)) for w in range(rows))
    expect("столбцы: все произведения «строка · h» равны пословным", same)
    expect("столбцы: d столбцов по rows полей", len(cols) == d and len(pack.unpack(cols[0], rows)) == rows)


def check_untrained() -> None:
    """До учёбы: свои слова = самые частые; потеря по полному словарю = частотная база."""
    vocab, ids, _ = _tiny()
    net = Neuro(TINY.neuro.d, TINY.neuro.lr, TINY.neuro.dev_max, rows=TINY.neuro.rows)
    ctx = ids[-net.span:]
    top = suggest(net, ctx, vocab, None, 3, vocab.top(8))
    expect("до учёбы модель предлагает самые частые слова", set(top[:3]) <= set(vocab.top(3)), str(top))
    base = [-math.log(vocab.smooth(sym)) for sym in ids[:50]]
    full = losses_full(net, ids[:50], vocab, ids[-net.span:], None)
    gap = max(abs(a - b) for a, b in zip(base, full))
    expect("до учёбы потеря по полному словарю равна частотной базе", gap < 1e-6, "{:.6f}".format(gap))


def check_full_exact() -> None:
    """После учёбы полный словарь столбцами совпадает с пословным softmax, написанным здесь же (эталон
    со massой номеров без встреч: Σ exp(логит) по встреченным номерам + частотная масса остальных = Z)."""
    vocab, ids, _ = _tiny()
    net = Neuro(TINY.neuro.d, TINY.neuro.lr, TINY.neuro.dev_max, rows=TINY.neuro.rows)
    learn_full(net, ids[:200], vocab, ids[-net.span:], None)
    counted = sorted(vocab.counts())
    tail = sum(vocab.smooth(sym) for sym in range(vocab.speakable()) if sym not in vocab.counts()) \
        + 0.5 * vocab.config.buckets / (vocab.total + 0.5 * vocab.size())
    ctx = list(ids[-net.span:])
    reference = []
    for sym in ids[200:260]:
        feats = net._feats(ctx, vocab, None)
        harr = net._activate(net._sum(feats)[0])[0]
        raw, _ = net._logits(counted, harr, vocab)
        z = sum(math.exp(value) for value in raw) + tail
        own = raw[counted.index(sym)] if sym in counted else vocab.log_prior(sym)
        reference.append(math.log(z) - own)
        ctx = (ctx + [sym])[-net.span:]
    mine = losses_full(net, ids[200:260], vocab, ids[-net.span:], None)
    gap = max(abs(x - y) for x, y in zip(mine, reference))
    expect("полный словарь: столбцы против пословного эталона", gap < 1e-4, "{:.6f}".format(gap))


def check_learns_target() -> None:
    """Цель вне чужих кандидатов: с трудными соперниками модель выучивает её по полному словарю."""
    vocab, ids, rng = _tiny()
    lead = ids[-30:]
    lesson = vocab.encode(LESSON)
    stream = lesson * 40                                   # урок повторяется среди шума
    noise = [vocab.encode(word)[0] for word in NOISE]
    body = [sym for _ in range(40) for sym in [rng.choice(noise) for _ in range(6)] + lesson]
    net = Neuro(TINY.neuro.d, TINY.neuro.lr, TINY.neuro.dev_max, rows=TINY.neuro.rows)
    propose = lambda ctx, target: vocab.top(4)             # чужие кандидаты — только частые слова: цели там нет
    before = losses_full(net, lesson * 5, vocab, lead, None)
    learn_cands(net, body, vocab, lead, propose, classes=None, own=20)
    after = losses_full(net, lesson * 5, vocab, lead, None)
    mean = lambda row: sum(row) / len(row)
    expect("цель — всегда в списке обучения, свои слова — тоже",
           lesson[1] in cands_mixed(net, lead, lesson[1], propose, vocab, None, 20))
    expect("учёба с трудными соперниками: потеря цели по полному словарю падает",
           mean(after) < 0.8 * mean(before), "{:.2f} -> {:.2f}".format(mean(before), mean(after)))
    hits: list = []
    losses_own(net, lesson * 5, vocab, lead, None, 20, hits)
    expect("цель появляется в СВОЁМ топе модели", sum(hits) / len(hits) > 0.5, "{:.0%}".format(sum(hits) / len(hits)))


def check_live() -> None:
    """Живой путь: мерка по своим словам, порождение со своими словами, перезагрузка."""
    isolated_data_dir()
    if True:
        with tempfile.TemporaryDirectory() as tmp:
            state = Stream(TINY, Path(tmp))
            for n in range(30):
                state.turn("расскажи про китов %d" % n, LESSON + " и живут в океане номер %d" % n)
            for _ in range(12):
                state.replay_step()
            state.background_steps = 64
            for _ in range(6):
                state._neuro_sleep(3.0, 2.0)
            expect("живой путь: доля целей в своём топе измерена", state.own_recall is not None,
                   str(state.own_recall))
            expect("живой путь: строка состояния называет свои слова", "свои слова" in state._neuro_line(),
                   state._neuro_line())
            state.nshare = 0.5
            forecast = state.forecast(state.context("киты дышат"))
            expect("порождение со своими словами работает", forecast is not None and forecast[0], str(forecast))
            twin = Neuro(TINY.neuro.d, TINY.neuro.lr, TINY.neuro.dev_max, rows=TINY.neuro.rows)
            twin.rng.setstate(state.neuro.rng.getstate())   # незнакомые признаки получают случайные строки — тот же генератор
            expect("перезагрузка: кора читается с диска", storage.loads(storage.dumps(state.neuro), twin)
                   and twin.out == state.neuro.out and twin.emb == state.neuro.emb)
            words_a = suggest(state.neuro, state.context("киты"), state.vocab, state.classes, 10)
            words_b = suggest(twin, state.context("киты"), state.vocab, state.classes, 10)
            expect("перезагрузка: свои слова одинаковы", words_a == words_b)


def run_all() -> None:
    check_cols()
    check_untrained()
    check_full_exact()
    check_learns_target()
    check_live()


if __name__ == "__main__":
    run_all()
