# -*- coding: utf-8 -*-
"""Двоичная матрица Потока-Б: знаковые веса, вещественный мастер, знаковый спуск.

Веса прямого хода — знаки ±1. «Мастер» — вещественные числа, но шаг по
ним дешевле Адама: градиент известен только знаком (голос по партии), и
мастер делает шаг lr против этого знака с лёгким затуханием:
W = W·(1 − lr·wd) − lr·знак(градиента): градиент положителен — вес вниз. Мастер хранит «уверенность» веса:
чем дальше от нуля, тем больше согласных голосов нужно, чтобы знак
перевернулся. Поэтому шумный градиент не щёлкает весами (опыт сессии 268:
голосование со счётчиками и короткой памятью взрывается, вещественный
мастер — учится).

Умножение (X — знаковый вектор на входе, Y — на выходе; «биты» — бит на
знак, «текст» — '0'/'1'):
- forward_sign: знак(W·X) голосами по столбцам (|X+| сложений целых);
- forward_counts: W·X точно, подсчётом совпадений битов по строкам;
- back_counts: W^T·Y точно, подсчётом совпадений битов по столбцам.
forward_sign годится, пока вход не длиннее 254 знаков (счёт совпадений
должен влезть в байт); длиннее — только forward_counts.
Градиент весов — голосами: знак суммы по партии произведений знаков равен
знаку(T − 2·подсчёт(DY_i ^ X_j)); DY и X — биты по токенам партии.

Кирпичики: BitMat.refresh (представления знаков из мастера), BitMat.
forward_sign / forward_counts / back_counts, BitMat.vote (партия ->
голоса; один вызов на шаг), BitMat.step (голоса -> шаг мастера),
BitMat.state / load_state (хранение).
"""
from __future__ import annotations

import random
from typing import List, Tuple

from . import bitvec as bv

# байт голоса = направление шага + 1: '1' (градиент > 0) — вес вниз (0),
# '2' (ничья) — 1, '0' (градиент < 0) — вес вверх (2)
_VOTE = bytes.maketrans(b"012", b"\x02\x00\x01")
MIN_MASTER = 0.5      # стартовый модуль мастера: столько же голосов нужно для первого переворота


class BitMat:
    """Двоичная матрица n_out × n_in с вещественным мастером и знаковым спуском."""

    def __init__(self, n_in: int, n_out: int, rng: random.Random,
                 lr: float = 0.02, wd: float = 0.01) -> None:
        self.n_in = n_in
        self.n_out = n_out
        self.lr = lr
        self.keep = 1.0 - lr * wd
        self.one_out = bv.ones(n_out)
        self.W: List[List[float]] = [
            [MIN_MASTER if rng.random() < 0.5 else -MIN_MASTER for _ in range(n_in)]
            for _ in range(n_out)]
        self.G: List[bytes] = [b""] * n_out
        self.refresh()

    def refresh(self) -> None:
        """Представления знаков весов: строки (биты), столбцы и их сумма."""
        self.row_text = [bv.text_of(row) for row in self.W]
        self.row_bits = [bv.bits_of(t) for t in self.row_text]
        col_text = bv.columns(self.row_text)
        self.col_bits = [bv.bits_of(t) for t in col_text]
        self.col_pos = [bv.wide_of(t) for t in col_text]
        self.col_total = sum(self.col_pos)

    def forward_sign(self, x_text: str) -> str:
        """Знак(W·X): '1', где совпадений знаков больше половины входов."""
        plus = 0
        count = 0
        for c, col in zip(x_text, self.col_pos):
            if c == "1":
                plus += col
                count += 1
        agree = plus + (self.n_in - count) * self.one_out - (self.col_total - plus)
        return bv.text_of_wide(bv.majority(agree, self.n_in // 2 + 1, self.n_out),
                               self.n_out)

    def forward_counts(self, x_bits: int) -> List[int]:
        """W·X точно: длина − 2·число несовпадений по каждой строке."""
        n = self.n_in
        return [n - 2 * (r ^ x_bits).bit_count() for r in self.row_bits]

    def back_counts(self, dy_bits: int) -> List[int]:
        """W^T·Y точно: длина − 2·число несовпадений по каждому столбцу."""
        n = self.n_out
        return [n - 2 * (c ^ dy_bits).bit_count() for c in self.col_bits]

    def vote(self, x_texts: List[str], dy_texts: List[str]) -> None:
        """Голоса градиента по партии (один вызов на шаг матрицы).

        x_texts — тексты входа по токенам, dy_texts — тексты градиента
        выхода по токенам; голос строки — знак суммы произведений знаков.
        """
        size = len(x_texts)
        x_cols = [bv.bits_of(t) for t in bv.columns(x_texts)]
        dy_cols = [bv.bits_of(t) for t in bv.columns(dy_texts)]
        for i, di in enumerate(dy_cols):
            # '1' — градиент положителен (вес вниз), '0' — отрицателен (вес вверх)
            self.G[i] = "".join(
                "1" if 2 * (di ^ xj).bit_count() < size else
                "0" if 2 * (di ^ xj).bit_count() > size else "2"
                for xj in x_cols).encode().translate(_VOTE)

    def step(self) -> None:
        """Шаг мастера: затухание и шаг против знака голоса; знаки перестроить."""
        lr, keep = self.lr, self.keep
        for i, data in enumerate(self.G):
            if data:
                self.W[i] = [a * keep + lr * (b - 1)
                             for a, b in zip(self.W[i], data)]
                self.G[i] = b""
        self.refresh()

    def state(self) -> List[List[float]]:
        """Мастер для хранения."""
        return [list(row) for row in self.W]

    def load_state(self, rows: List[List[float]]) -> bool:
        """Мастер из хранения; False — размер не сошёлся."""
        if len(rows) != self.n_out or any(len(r) != self.n_in for r in rows):
            return False
        self.W = [list(row) for row in rows]
        self.G = [b""] * self.n_out
        self.refresh()
        return True
