# -*- coding: utf-8 -*-
"""Действие и исход в потоке: ум играет, предсказывая исход (этап 535).

Мир (agi/worlds) говорит текстом: состояние мира — строка, ход — слово, партия
кончается исходом. Для ума это те же предметы, что слова диалога. Партия
становится опытом так: каждый ход — фраза [слова состояния, ход «a:…», исход
«o:+» или «o:-»]. Исход известен только в конце партии, поэтому все ходы
выигранной партии помечаются победой, проигранной — поражением (в маленьком
мире каждый ход ведёт к исходу).

Выбор хода — без единого правила игры: ум предсказывает исход после «состояние
+ ход» той же ассоциативной памятью, что предсказывает следующее слово
(порядок слов сохраняется, поэтому «цель выход влево» и «цель выход вперёд» —
разные контексты). Цена хода — предсказанная доля побед; непробованный ход
стоит ровно половину, совпадающие цены разыгрываются наугад — так ум исследует
мир сам.

Порядок слов в состоянии мира — его язык: доска может стоять в начале строки,
а память порядка видит последние предметы. Поэтому одиночные знаки подряд
сливаются в один предмет (state_items): «x . o . .» -> «x.o..», «(0, 0)» -> «00».
Так доска или позиция — один предмет, и точка пустой клетки не рвёт фразу.

Кирпичики: state_items(state) -> [(предмет, род)]; board(state) -> строка знаков
доски или None; note_game(moves, won) — записать партию; values(state, actions)
-> {ход: цена}; choose(state, actions) -> (ход, цены).
"""
from __future__ import annotations

import random
from typing import Dict, List, Tuple

from . import text

WIN = "o:+"
DRAW = "o:="
LOSS = "o:-"
RESULTS = {"+": WIN, "=": DRAW, "-": LOSS}

def state_items(state_text: str) -> List[Tuple[str, str]]:
    """Предметы состояния: бегущие одиночные знаки (буква, цифра, точка) — один предмет."""
    out, run = [], []
    for item, _ in text.tokens(state_text):
        if len(text.plain(item)) == 1:
            run.append(text.plain(item))
            continue
        if run:
            out.append(("w:" + "".join(run), "w"))
            run = []
        out.append((item, "w"))
    if run:
        out.append(("w:" + "".join(run), "w"))
    return out


def board(state_text: str):
    """Строка знаков доски из состояния: предмет из одних букв, точек и цифр
    длиной не меньше 4 («x.o......»); нет такого — None."""
    for item, _ in state_items(state_text):
        body = item[2:]
        if item.startswith("w:") and len(body) >= 4 and all(ch == "." or ch.isalpha() and not ch.isupper() or ch.isdigit() for ch in body) and "." in body:
            return body
    return None


def legal(state_text: str, actions) -> Tuple[str, ...]:
    """Ходы, которые мир примет: клетки, где в доске стоит точка (пустая клетка).
    Доски нет — мир сам ограничивает ходы, все ходы допустимы."""
    marks = board(state_text)
    if marks is None or len(marks) != len(actions):
        return tuple(actions)
    return tuple(cell for cell, mark in zip(actions, marks) if mark == ".")


class Acting:
    """Ходы и исходы — поток того же ума: партия слышится фразами, выбор хода —
    предсказание исхода ассоциативной памятью (какое слово встречалось после
    «…цель выход влево a:вперёд»)."""

    def __init__(self, mind) -> None:
        self.mind = mind
        self.games = 0
        self.wins = 0

    def note_game(self, moves: List[Tuple[str, str]], result: str) -> None:
        """Услышать партию: каждый ход — фраза «состояние + ход + исход» (без записи
        в эпизоды: партий тысячи, они вытеснили бы диалог; учатся порядок слов и
        связи). result — «+» победа, «=» ничья, «-» поражение."""
        outcome = (RESULTS[result], "o")
        for state_text, action in moves:
            self.mind.hear_items(state_items(state_text) + [("a:" + action, "a"), outcome], "игра", remember=False)
        self.games += 1
        self.wins += 1 if result == "+" else 0
        self.mind.dirty = True

    def values(self, state_text: str, actions: Tuple[str, ...]) -> Dict[str, float]:
        """Цена каждого хода — предсказанная доля побед после «состояние + ход»:
        «o:+» и половина «o:=» (ничья) против «o:-» (сглаженная; непробованный ход — 0,5)."""
        lex, assoc = self.mind.lex, self.mind.assoc
        history = [lex.id(item) for item, _ in state_items(state_text)]
        prior = 1.0 / max(1, len(lex))
        out = {}
        for action in actions:
            context = history + [lex.id("a:" + action)]
            plus = assoc.probability(context, lex.id(WIN), (), len(lex))
            equal = assoc.probability(context, lex.id(DRAW), (), len(lex))
            minus = assoc.probability(context, lex.id(LOSS), (), len(lex))
            out[action] = (plus + 0.5 * equal + prior) / (plus + equal + minus + 2.0 * prior)
        return out

    def choose(self, state_text: str, actions: Tuple[str, ...]) -> Tuple[str, Dict[str, float]]:
        """Выбрать ход: самый дорогой; равные — наугад (исследование)."""
        values = self.values(state_text, actions)
        best = max(values.values())
        return random.choice([a for a, v in values.items() if v >= best - 1e-9]), values
