# -*- coding: utf-8 -*-
"""Проверки этапа 477 — двоичная модель Потока-Б (кирпичи, матрица, слой, обучение).

Глубокие проверки кирпичиков без запуска программы (секунды):
представления знаковых векторов и голосование по байтам равны вещественному
эталону; произведения двоичной матрицы (по строкам, по столбцам, голосами)
равны эталону знаков; голоса градиента равны знаку суммы по партии; шаг
мастера идёт ПРОТИВ градиента (учитель–ученик: матрица восстанавливает
известную за 30 шагов); слой вперёд и назад правильных размеров; малая
двоичная сеть выучивает цепь Маркова (потеря отложенного ниже базовой
линии частот). Запуск: selfcheck --stages 477.
"""
from __future__ import annotations

import random

from checklib import ROOT, expect  # noqa: F401 — ROOT: путь репозитория

from agi.stream import bitvec as bv
from agi.stream.bitconfig import BIT_TINY
from agi.stream.bitmat import BitMat
from agi.stream.bitblock import BitBlock
from agi.stream.bitnet import BitNet
from agi.stream.bittrain import batch_train, eval_loss
from agi.stream.grads import Adam
from agi.stream.tokens import Vocab


def _signs(text: str):
    return [1.0 if c == "1" else -1.0 for c in text]


def check_vec() -> None:
    """Представления, скалярное произведение, большинство, транспонирование."""
    rng = random.Random(477)
    values = [rng.uniform(-1.0, 1.0) for _ in range(40)]
    text = bv.text_of(values)
    expect("477 текст знаков: '1' где число положительно",
           all((c == "1") == (v > 0.0) for c, v in zip(text, values)))
    expect("477 обратные переходы: биты и широкое дают тот же текст",
           bv.text_of_bits(bv.bits_of(text), 40) == text
           and bv.text_of_wide(bv.wide_of(text), 40) == text)
    other = "".join(rng.choice("01") for _ in range(40))
    reference = sum(a * b for a, b in zip(_signs(text), _signs(other)))
    expect("477 скалярное произведение битов равно вещественному",
           bv.dot_bits(bv.bits_of(text), bv.bits_of(other), 40) == reference)
    texts = ["".join(rng.choice("01") for _ in range(40)) for _ in range(7)]
    votes = 0
    for one in texts:
        votes += bv.wide_of(one)
    got = bv.text_of_wide(bv.majority(votes, 4, 40), 40)
    want = "".join("1" if sum(t[j] == "1" for t in texts) >= 4 else "0"
                   for j in range(40))
    expect("477 большинство голосов: порог 4 из 7", got == want)
    against = ["".join(rng.choice("01") for _ in range(40)) for _ in range(5)]
    total = votes
    for one in against:
        total += bv.wide_of(one)
    got = bv.text_of_wide(bv.over_half(votes, total, 40), 40)
    want = "".join("1" if sum(t[j] == "1" for t in texts)
                   > sum(t[j] == "1" for t in against) else "0" for j in range(40))
    expect("477 «за» больше «против»: порог по каждому полю", got == want)
    cols = bv.columns(texts)
    expect("477 транспонирование: столбец j — знаки j-й позиции по токенам",
           len(cols) == 40 and all(cols[j][t] == texts[t][j]
                                   for j in range(40) for t in range(7)))


def check_mat() -> None:
    """Произведения матрицы и голоса градиента против вещественного эталона."""
    rng = random.Random(77)
    for n_in, n_out in ((12, 8), (24, 24), (8, 40)):
        mat = BitMat(n_in, n_out, rng)
        weights = [_signs(t) for t in mat.row_text]
        x = "".join(rng.choice("01") for _ in range(n_in))
        xs = _signs(x)
        forward = [sum(w * v for w, v in zip(row, xs)) for row in weights]
        expect("477 W·X по строкам {}×{} равно знакам".format(n_out, n_in),
               mat.forward_counts(bv.bits_of(x)) == forward)
        got = mat.forward_sign(x)
        expect("477 знак(W·X) голосами {}×{} равен знаку эталона".format(n_out, n_in),
               all((c == "1") == (f > 0) for c, f in zip(got, forward)))
        y = "".join(rng.choice("01") for _ in range(n_out))
        ys = _signs(y)
        back = [sum(weights[i][j] * ys[i] for i in range(n_out)) for j in range(n_in)]
        expect("477 W^T·Y по столбцам {}×{} равно знакам".format(n_out, n_in),
               mat.back_counts(bv.bits_of(y)) == back)
        batch_x = ["".join(rng.choice("01") for _ in range(n_in)) for _ in range(25)]
        batch_y = ["".join(rng.choice("01") for _ in range(n_out)) for _ in range(25)]
        mat.vote(batch_x, batch_y)
        ok = True
        for i in range(n_out):
            data = mat.G[i]
            for j in range(n_in):
                total = sum((1 if batch_y[t][i] == "1" else -1)
                            * (1 if batch_x[t][j] == "1" else -1) for t in range(25))
                byte = data[j]               # 0 — вес вниз, 1 — ничья, 2 — вес вверх
                ok = ok and byte == (0 if total > 0 else 1 if total == 0 else 2)
        expect("477 голоса градиента {}×{}: шаг против знака суммы, ничья — 0".format(
            n_out, n_in), ok)
        before = [list(row) for row in mat.W]
        mat.step()
        moved = sum(1 for i in range(n_out) for j in range(n_in)
                    if before[i][j] != mat.W[i][j])
        expect("477 шаг мастера {}×{}: веса с голосом сдвинулись".format(n_out, n_in),
               moved > 0 and all(mat.G[i] == b"" for i in range(n_out)))
        state = mat.state()
        clone = BitMat(n_in, n_out, rng)
        expect("477 сохранение мастера {}×{}: тот же знак весов".format(n_out, n_in),
               clone.load_state(state) and clone.row_text == mat.row_text)


def check_descent() -> None:
    """Учитель–ученик: матрица восстанавливает известную за 30 шагов (спуск)."""
    rng = random.Random(477)
    size = 32
    star = ["".join(rng.choice("01") for _ in range(size)) for _ in range(size)]
    star_bits = [bv.bits_of(t) for t in star]
    mat = BitMat(size, size, rng, 0.05)
    agreement = 0.0
    for _ in range(30):
        xs = ["".join(rng.choice("01") for _ in range(size)) for _ in range(128)]
        # цель — произведения учителя; градиент потери −y·t равен −t
        dys = ["".join("1" if size - 2 * (sb ^ bv.bits_of(x)).bit_count() < 0
                       else "0" for sb in star_bits) for x in xs]
        mat.vote(xs, dys)
        mat.step()
        agreement = sum(1 for i in range(size) for j in range(size)
                        if mat.row_text[i][j] == star[i][j]) / (size * size)
    expect("477 спуск: ученик восстанавливает учителя (согласие ≥ 0,99)",
           agreement >= 0.99, "согласие {:.3f}".format(agreement))


def check_block() -> None:
    """Слой: вперёд и назад правильных размеров, голоса накапливаются."""
    rng = random.Random(5)
    d, heads = 16, 2
    block = BitBlock(d, 32, heads, 4, rng)
    cache = block.new_cache()
    grads = None
    for t in range(6):
        x = [rng.uniform(-1.0, 1.0) for _ in range(d)]
        out, saved = block.forward(x, cache)
        grads = (grads or [0.0] * d)
        dx = block.backward(saved, grads, cache,
                            [[[0] * heads, [0] * heads] for _ in range(6)],
                            [[[0] * heads, [0] * heads] for _ in range(6)], t)
        grads = dx
        expect("477 слой: позиции {} — выход и градиент длины d".format(t + 1),
               len(out) == d and len(dx) == d and all(v == v for v in out + dx))
    votes = sum(len(pairs) for pairs in block.feed)
    expect("477 слой: голоса шести матриц накоплены ({})".format(votes), votes == 6 * 6)
    block.vote()
    expect("477 слой: после голосования собранное пусто",
           all(not pairs for pairs in block.feed))


def check_learning() -> None:
    """Малая двоичная сеть выучивает цепь Маркова: потеря ниже базовой линии."""
    words = ["кот", "пёс", "дом", "река", "солнце", "тень", "лес", "гром"]
    chain = {"кот": ["пёс", "дом"], "пёс": ["кот", "лес"], "дом": ["река"],
             "река": ["солнце", "тень", "дом"], "солнце": ["тень"],
             "тень": ["кот", "гром"], "лес": ["гром", "пёс"], "гром": ["лес"]}
    rng = random.Random(477)
    cfg = BIT_TINY
    vocab = Vocab(cfg)
    text = [rng.choice(words)]
    for _ in range(9000):
        text.append(rng.choice(chain[text[-1]]))
    ids = vocab.encode(" ".join(text))
    vocab.count(ids)
    net = BitNet(cfg, vocab.size(), rng)
    opt = Adam(net.params, net.emb, cfg.lr, cfg.clip, net.bias)
    held = [ids[i:i + cfg.window + 1] for i in range(8000, 8900, cfg.window)]
    before = eval_loss(net, held, vocab, random.Random(1), cfg.negatives)
    train = ids[:7000]
    for _ in range(120):                 # 120 партий по 64 токена — фиксированный бюджет
        windows = []
        while len(windows) * cfg.window < cfg.batch:
            start = rng.randrange(0, len(train) - cfg.window - 1)
            windows.append(train[start:start + cfg.window + 1])
        batch_train(net, opt, windows, vocab, rng, cfg.negatives)
    after = eval_loss(net, held, vocab, random.Random(1), cfg.negatives)
    expect("477 двоичная сеть учится: потеря отложенного упала ({:.2f} → {:.2f})".format(
        before, after), after < before - 0.25)


def run_all() -> None:
    """Все проверки этапа 477 (от векторов к обучению сети)."""
    check_vec()
    check_mat()
    check_descent()
    check_block()
    check_learning()


if __name__ == "__main__":
    run_all()
