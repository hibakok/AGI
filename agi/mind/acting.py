# -*- coding: utf-8 -*-
"""Действие и исход в потоке: ум играет, просчитывая вперёд (этапы 535, 541).

Мир (agi/worlds) говорит текстом: состояние мира — строка, ход — слово, партия
кончается исходом. Для ума это те же предметы, что слова диалога. Состояние
слышится ОДНИМ предметом (states.py), поэтому партия — короткий поток
«s1 a1 s2 a2 … o», где после хода стоит состояние, в которое пришёл мир (соперник
— часть мира, его ответ уже внутри перехода). Ум слышит партию дважды:
1) потоком переходов — счёт точно учит «(состояние, ход) -> следующее состояние»
   и исход последнего хода; 2) каждым ходом фразой «предметы состояния +
   оцениваемый ход + исход партии» — прямой прогноз исхода без просчёта по
   грубому контексту (перенос на похожие состояния; зачёт исхода каждому ходу,
   как на этапе 535). Две зернистости одного опыта: целое — точно, части — с переносом.

Выбор хода — смесь двух взглядов (foresee.py): прямой прогноз исхода и ПРОСЧЁТ
(«если пойду так, мир станет таким; там лучший исход такой»); веса — из
состязания на настоящих исходах. Равные цены разыгрываются наугад. Ни одного
правила игры: мир и ходы названы словами самого мира.

Порядок слов в состоянии — язык мира: доска может стоять в начале строки, а
память порядка видит последние предметы. Поэтому одиночные знаки подряд
сливаются в один предмет (states.state_items): «x . o . .» -> «x.o..»,
«(0, 0)» -> «00». Так доска или позиция — один предмет, и точка пустой клетки
не рвёт фразу.

Кирпичики: board(state) -> строка знаков доски или None; legal(state, actions)
-> ходы, которые мир примет; note_game(moves, result) — услышать партию;
values(state, actions, vocabulary) -> {ход: цена}; choose(state, actions,
vocabulary) -> (ход, цены).
"""
from __future__ import annotations

import random
from typing import Dict, List, Optional, Sequence, Tuple

from .foresee import DRAW, LOSS, VALUE, WIN, Foreseer
from .states import SEP, STATE, is_state, state_item, state_items, state_text

RESULTS = {"+": WIN, "=": DRAW, "-": LOSS}


def board(state_text: str):
    """Строка знаков доски из состояния: предмет из одних букв, точек и цифр
    длиной не меньше 4 («x.o......»); нет такого — None."""
    for item, _ in state_items(state_text):
        body = item[2:]
        if item.startswith("w:") and len(body) >= 4 and all(ch == "." or ch.isalpha() and not ch.isupper() or ch.isdigit() for ch in body) and "." in body:
            return body
    return None


def legal(state_text: str, actions: Sequence[str]) -> Tuple[str, ...]:
    """Ходы, которые мир примет: клетки, где в доске стоит точка (пустая клетка).
    Доски нет — мир сам ограничивает ходы, все ходы допустимы."""
    marks = board(state_text)
    if marks is None or len(marks) != len(actions):
        return tuple(actions)
    return tuple(cell for cell, mark in zip(actions, marks) if mark == ".")


class Acting:
    """Ходы и исходы — поток того же ума: партия слышится переходами и оценками,
    выбор хода — смесь прямого прогноза исхода и просчёта по выученной модели."""

    def __init__(self, mind) -> None:
        self.mind = mind
        self.games = 0
        self.wins = 0
        self.foreseer = Foreseer(mind, legal)

    def note_game(self, moves: List[Tuple[str, str]], result: str) -> None:
        """Услышать партию (без записи в эпизоды: партий тысячи, они вытеснили бы
        диалог). result — «+» победа, «=» ничья, «-» поражение."""
        outcome = (RESULTS[result], "o")
        chain: List[Tuple[str, str]] = []
        for state_text_in, action in moves:
            chain.append(state_item(state_text_in))
            chain.append(("a:" + action, "a"))
        chain.append(outcome)
        self.mind.hear_items(chain, "игра", remember=False)
        for state_text_in, action in moves:
            self.mind.hear_items(state_items(state_text_in) + [(VALUE + action, "a"), outcome], "игра", remember=False)
        self.games += 1
        self.wins += 1 if result == "+" else 0
        self.foreseer.judge(result)
        self.mind.dirty = True

    def values(self, state_text: str, actions: Sequence[str], vocabulary: Optional[Sequence[str]] = None) -> Dict[str, float]:
        """Цена каждого хода — смесь прямого прогноза исхода и просчёта (веса — из состязания).
        vocabulary — все ходы мира (для просчёта воображённых состояний); нет — сами actions."""
        words = tuple(vocabulary) if vocabulary is not None else tuple(actions)
        return {action: self.foreseer.assess(state_text, action, words)[2] for action in actions}

    def choose(self, state_text: str, actions: Sequence[str], vocabulary: Optional[Sequence[str]] = None) -> Tuple[str, Dict[str, float]]:
        """Выбрать ход: самый дорогой; равные — наугад (исследование)."""
        words = tuple(vocabulary) if vocabulary is not None else tuple(actions)
        values, reports = {}, {}
        for action in actions:
            direct, plan, whole = self.foreseer.assess(state_text, action, words)
            values[action], reports[action] = whole, (direct, plan)
        best = max(values.values())
        chosen = random.choice([a for a, v in values.items() if v >= best - 1e-9])
        self.foreseer.tried.append(reports[chosen])
        return chosen, values
