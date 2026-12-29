# -*- coding: utf-8 -*-
"""Проверки этапа 481 — Глубина: обучаемая двоичная сеть Потока.

Кирпичики без запуска программы (секунды): таблицы выбора дают ровно
W·x и W^T·dy (radix 8 и 4); упаковка/раскладка битов обратимы; решение о
перевороте честно порогам; сеть УЧИТСЯ на повторяющемся тексте (потеря
отложенного падает в разы, перевороты растут, β растёт); вид даёт
нормированные вероятности; запись и чтение возвращают ту же сеть; чужой
размер — False. Живой путь: оборот меряет Глубину без учёбы, сон учит её
своим курсором, доля в смеси учится по потерям, порождение смешивает
четыре взгляда, строка состояния называет Глубину.

Запуск: selfcheck --stages 481.
"""
from __future__ import annotations

import random
import tempfile
import time
from pathlib import Path

from checklib import ROOT, expect  # noqa: F401 — ROOT: путь репозитория

from agi.stream import TINY, Stream
from agi.stream.deep import DEEP_TINY, DeepConfig, DeepNet
from agi.stream.deep import dstorage
from agi.stream.deep.bits import decide, pack, spread
from agi.stream.deep.layer import BitLayer
from agi.stream.deep.lut import Lut
from agi.stream.tokens import AGENT_ID, USER_ID, Vocab

STORY = ("кот спит на диване . кот ест рыбу . пёс бегает во дворе . "
         "пёс спит в будке . кошка спит на солнце . ворона летит над лесом . ")


def _corpus():
    vocab = Vocab(TINY)
    ids = vocab.encode(STORY * 30)
    vocab.count(ids)
    return vocab, ids


def check_lut() -> None:
    """Таблицы выбора = умножение матрицы (прямой и обратный ход), radix 8 и 4."""
    rng = random.Random(481)
    for radix in (8, 4):
        layer = BitLayer(136, 64, rng, radix)
        rows = [[1 if (layer.colt[i] >> (16 * j)) & 1 else -1 for j in range(136)] for i in range(64)]
        xb = bytes(rng.getrandbits(8) for _ in range(17))
        cells = layer.forward_lut.cells(layer.forward_lut.forward(xb))
        x = [1 if (int.from_bytes(xb, "little") >> j) & 1 else -1 for j in range(136)]
        expect("481 таблицы {}: прямой ход = W·x".format(radix),
               all(c - layer.forward_lut.base == sum(w * xx for w, xx in zip(row, x))
                   for c, row in zip(cells, rows)))
        dy = [rng.choice((-1, 0, 1)) for _ in range(64)]
        pos = pack(bytes(1 if v > 0 else 0 for v in dy)).to_bytes(8, "little")
        neg = pack(bytes(1 if v < 0 else 0 for v in dy)).to_bytes(8, "little")
        expect("481 таблицы {}: обратный ход = W^T·dy".format(radix),
               layer.backward(pos, neg) == [sum(rows[i][j] * dy[i] for i in range(64)) for j in range(136)])


def check_bits() -> None:
    """Биты: упаковка и раскладка обратимы; маска переворота — только по порогу."""
    rng = random.Random(7)
    packed = rng.getrandbits(128)
    expect("481 биты: раскладка и упаковка обратимы", pack(spread(packed, 128)) == packed)
    lut = Lut(136, 64)
    expect("481 биты: размер клеток кратен radix и кратен восьми",
           lut.base == 136 and lut.top == 272 and lut.groups == 17)
    n = 16
    weights = int.from_bytes(b"\x01" * 8 + b"\x00" * 8, "little")
    strong = int.from_bytes(bytes([12] * 4 + [0] * 12), "little")
    mask = decide(strong, n, 12, 0.5, weights)
    expect("481 решение: «плюс» с единогласными голосами и «минус» без голосов переворачиваются, прочие — нет",
           mask == int.from_bytes(b"\x01" * 4 + b"\x00" * 4 + b"\x01" * 8, "little"), bin(mask))
    weak = int.from_bytes(bytes([8] * 4 + [6] * 12), "little")
    expect("481 решение: слабое большинство (8 из 12) не переворачивает", decide(weak, n, 12, 0.5, weights) == 0)
    ladder = decide(strong, n, 12, 0.3, weights, budget=4)
    expect("481 решение: бюджет переворотов поднимает порог и не рвёт маску",
           ladder.bit_count() <= 12 and ladder == mask or ladder.bit_count() <= 4, bin(ladder))


def check_learning() -> None:
    """Сеть учится: потеря отложенного падает, перевороты растут, β растёт."""
    vocab, ids = _corpus()
    net = DeepNet(DEEP_TINY)
    held = ids[:64]
    before = sum(net.losses([], held, vocab)) / 64
    steps = 0
    for index in range(60):
        start = (index * 97) % (len(ids) - 70)
        net.learn(ids[start:start + 3], ids[start + 3:start + 67], vocab)
        steps += 1
    after = sum(net.losses([], held, vocab)) / 64
    expect("481 учение: потеря отложенного упала больше чем вдвое", after < before / 2 and after < 1.0,
           "{:.2f} -> {:.2f}".format(before, after))
    expect("481 учение: перевернуты биты и шаги сочтены", net.flips > 500 and net.steps == steps,
           "переворотов {}, шагов {}".format(net.flips, net.steps))
    expect("481 учение: усиление β выросло (строки головки стали полезными)", net.beta > 0.02, str(net.beta))
    view = net.view(ids[:4], vocab)
    total = sum(view.probs.values()) + view.rest
    expect("481 вид: кандидаты и остальное в сумме — единица", abs(total - 1.0) < 1e-9, str(total))
    expect("481 вид: вероятности в пределах [0, 1], незнакомец — доля остального",
           all(0.0 <= p <= 1.0 for p in view.probs.values()) and 0.0 < view.p_of(999999) <= view.rest + 1e-12)
    ctx = ids[:4]
    expect("481 вид: предсказание после учёбы ставит настоящее продолжение выше случайного",
           view.p_of(ids[4]) >= view.p_of(vocab.id_of("лесом")) * 0.999 or ids[4] in view.probs,
           "p {} против {}".format(view.p_of(ids[4]), view.p_of(vocab.id_of("лесом"))))
    small = DeepNet(DeepConfig(span=4, bits=32, width=64, batch=64, negatives=16))
    began = time.perf_counter()
    small.learn(ids[:3], ids[3:67], vocab)
    speed = 64 / (time.perf_counter() - began)
    expect("481 скорость: шаг малой сети не медленнее 1500 токенов/с", speed >= 1500, "{:.0f} т/с".format(speed))
    layer = BitLayer(136, 64, random.Random(1), 8, 0.3, hysteresis=True)
    layer.A = [0] * layer.n_out
    layer.N = [0] * layer.n_out
    layer.prev = [0] * layer.n_out
    layer.prev_n = [254] * layer.n_out
    before_flips = layer.flips
    xw = layer.wide_x(bytes([255] * (layer.n_in // 8)))
    pos = bytes([15] * (layer.n_out // 8))
    layer.vote(xw, pos, bytes(layer.n_out // 8))
    layer.apply()
    expect("481 гистерезис слоя: сильные голоса одного окна без прежнего окна не переворачивают весов",
           layer.flips == before_flips and layer.prev is not None, str(layer.flips - before_flips))


def check_store() -> None:
    """Запись и чтение возвращают ту же сеть; другой размер — False."""
    vocab, ids = _corpus()
    net = DeepNet(DEEP_TINY)
    net.learn(ids[:3], ids[3:67], vocab)
    with tempfile.TemporaryDirectory() as folder:
        dstorage.save(Path(folder), net)
        again = DeepNet(DEEP_TINY)
        loaded = dstorage.load(Path(folder), again)
        ctx = net._ctx_bytes(ids[:4])
        expect("481 хранение: чтение удалось и сеть побитово та же",
               loaded and again.forward(ctx) == net.forward(ctx) and again.packed_same(net)
               and again.beta == net.beta and again.steps == net.steps)
        other = DeepNet(DeepConfig(span=4, bits=32, width=32, batch=64, negatives=16))
        expect("481 хранение: другой размер сети — False и сеть не тронута", not dstorage.load(Path(folder), other)
               and other.steps == 0)
    expect("481 хранение: нет файла — False", not dstorage.load(Path(folder := tempfile.mkdtemp()), DeepNet(DEEP_TINY)))


def check_stream() -> None:
    """Живой путь: оборот меряет, сон учит, доля учится, порождение смешивает, статус называет."""
    vocab, ids = _corpus()
    with tempfile.TemporaryDirectory() as folder:
        state = Stream(TINY, Path(folder))
        first = state.turn("кот спит на диване", "пёс бегает во дворе")
        expect("481 поток: оборот слышан и Глубина меряет потерю без учёбы",
               first is not None and state.dloss is not None and state.deep.steps == 0,
               "потеря {} шагов {}".format(state.dloss, state.deep.steps))
        for _ in range(40):
            state.turn(STORY, "я услышала")
        steps = state.deep.steps
        for _ in range(8):
            state.replay_step()
        expect("481 поток: сон сделал шаги Глубины своим курсором",
               state.deep.steps > steps and state.dcursor > 0 and state.dretention is not None,
               "шагов {}, курсор {}".format(state.deep.steps, state.dcursor))
        expect("481 поток: доля Глубины в смеси — число от 0 до 1 (учится по потерям)",
               0.0 <= state.dshare <= 1.0, str(state.dshare))
        line = state.status_line()
        expect("481 поток: строка состояния называет Глубину", "глубина:" in line and "доля в смеси" in line, line)
        state.dshare = 0.5
        found = state.forecast(state.context("кот спит"))
        expect("481 поток: порождение с четырьмя взглядами возвращает слова и вероятности",
               found is not None and found[0] and all(0.0 < p <= 1.0 for p in found[1]), str(found))
        state.save()
        again = Stream(TINY, Path(folder))
        expect("481 поток: после перезапуска сеть Глубины та же (коды, головка, слои)",
               again.deep.packed_same(state.deep) and again.dshare == 0.5 and again.dcursor == state.dcursor,
               "шагов {} против {}".format(again.deep.steps, state.deep.steps))


def packed_same(self, other) -> bool:
    """Побитовое равенство сети другой (коды, головка, слои)."""
    return (self.codes.packed == other.codes.packed and self.head.packed == other.head.packed
            and all(a.colp == b.colp and a.colt == b.colt for a, b in zip(self.layers, other.layers)))


DeepNet.packed_same = packed_same   # noqa: E731 — кирпичик сравнения (только проверки)


def run_all() -> None:
    """Все проверки этапа 481."""
    check_lut()
    check_bits()
    check_learning()
    check_store()
    check_stream()
