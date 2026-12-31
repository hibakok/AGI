# -*- coding: utf-8 -*-
"""Мир-испытатель «крестики-нолики»: игра с СОПЕРНИКОМ (этап 515).

До этапа 515 все миры проекта были загадками без воли: «поляна» и «пещера»
отвечали на один и тот же ход одинаково каждый раз. Здесь мир отвечает ХОДОМ:
после хода игрока («x») ходит соперник («o»). Игрок не знает правил — он видит
только строку доски, называет клетку и читает ответ мира, как в любом мире;
выбор хода — тот же контур действия (core/streamplay.py): ход при условии
«партия победа», исход партии учит модель.

Соперник — часть МИРА, не ума: рукописная политика СИЛОЙ от 0 до 3 (LEVEL):
0 — свободная клетка псевдослучайно; 1 — брать свой выигрыш, иначе свободная;
2 — + мешать выигрышу игрока; 3 — + центр и углы по кругу. Мир обязан быть
обучаемым: против силы 3 с нуля игрок не выживает (замер: 0 непроигранных из 12)
— потому по умолчанию сила 1, а УЧЕБНАЯ ПРОГРАММА (core/autonomy.py) поднимает
уровень, когда игрок за серию перестаёт проигрывать. «Случайный» ход — функция
ТОЛЬКО доски (код расстановки): соперник детерминирован, проигрыш всегда вина
пути, и отвержение ходов после проигрыша (worlds/player.py) работает честно.

Исход: три «x» в ряд — победа; три «o» — поражение; полная доска — ничья.
Ничья — не поражение (won(): игрок учится не проигрывать сильному сопернику,
а не только побеждать слабого). Клетки — слова «а1…в3»: одно слово — один ход,
Поток прогнозирует одно слово после «действие».

Кирпичики: CELLS (клетки), LINES (ряды), LAYOUT (имя мира для реестра),
Game.actions (ходы мира), Game.state (доска строкой), Game.act (ход игрока ->
ответ мира с ходом соперника), Game.finished / Game.won / Game.score (исход).
"""
from __future__ import annotations

from typing import List, Tuple

CELLS = ("а1", "а2", "а3", "б1", "б2", "б3", "в1", "в2", "в3")
LEVEL = 1   # действующая сила соперника (учебная программа автономии меняет её)
LINES = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))
CORNERS = (0, 2, 6, 8)
CENTER = 4


class Layout:
    """Имя мира для реестра и записи партии (тот же атрибут name, что у устройств сетки)."""

    name = "крестики"


LAYOUT = Layout()   # экземпляр для реестра (registry.DUELS)


def root() -> str:
    """Корень, которым речь называет мир («крестики», «крестики-нолики»)."""
    return "крестик"


class Game:
    """Партия в крестики-нолики: игрок ставит «x», мир отвечает «o»."""

    def __init__(self, strength: int = None) -> None:
        """strength — сила соперника на эту партию (None — действующий LEVEL)."""
        self.strength = LEVEL if strength is None else strength
        self.board: List[str] = ["."] * 9
        self.moves = 0            # ходов сделано (обеих сторон)
        self.over = False
        self.lost = False
        self.layout = LAYOUT
        self.stable = True   # «не могу» — свойство состояния навсегда (доска в строке состояния): игрок помнит его между партиями

    def actions(self) -> Tuple[str, ...]:
        """Ходы мира: названия клеток."""
        return CELLS

    def state(self) -> str:
        """Что видит игрок: доска, число ходов и СИЛА соперника.

        Сила — часть состояния: от неё зависит ответ мира, и опыт против слабого
        соперника не должен предсказывать ходы против сильного (замер: без силы в
        строке совет модели, выученный на силе 1, снижал игру на силе 3).
        """
        return "доска {} ходов {} соперник сила {}".format(" ".join(self.board), self.moves, self.strength)

    def act(self, cell: str) -> str:
        """Ход игрока в клетку -> ответ мира: свой знак, затем ход соперника и исход."""
        if self.over:
            return "не могу: партия окончена"
        if cell not in CELLS:
            return "не могу: нет такой клетки"
        index = CELLS.index(cell)
        if self.board[index] != ".":
            return "не могу: клетка занята"
        self.board[index] = "x"
        self.moves += 1
        answer = "поставил x в " + cell
        if self._line("x"):
            return self._over(answer + ", три x в ряд, победа")
        if not self._free():
            return self._over(answer + ", доска полна, ничья")
        reply = self._answer()
        self.board[reply] = "o"
        self.moves += 1
        answer += ", соперник поставил o в " + CELLS[reply]
        if self._line("o"):
            self.lost = True
            return self._over(answer + ", три o в ряд, проигрыш")
        if not self._free():
            return self._over(answer + ", доска полна, ничья")
        return answer

    def finished(self) -> bool:
        """Партия окончена (любым исходом)."""
        return self.over

    def won(self) -> bool:
        """Не проиграна: победа или ничья (сильному сопернику и ничья — успех)."""
        return self.over and not self.lost

    def score(self) -> int:
        """Награда: число ходов игрока (меньше — лучше)."""
        return (self.moves + 1) // 2

    def _over(self, answer: str) -> str:
        self.over = True
        return answer

    def _free(self) -> List[int]:
        return [index for index, mark in enumerate(self.board) if mark == "."]

    def _line(self, mark: str) -> bool:
        return any(all(self.board[index] == mark for index in line) for line in LINES)

    def _answer(self) -> int:
        """Ход соперника по силе: 1 — свой выигрыш; 2 — + помеха; 3 — + центр и углы."""
        plans = ("o",) if self.strength == 1 else ("o", "x") if self.strength >= 2 else ()
        for mark in plans:
            for line in LINES:
                marks = [self.board[index] for index in line]
                if marks.count(mark) == 2 and "." in marks:
                    return line[marks.index(".")]
        free = self._free()
        if CENTER in free and self.strength >= 3:
            return CENTER
        corners = [index for index in CORNERS if index in free]
        if corners and self.strength >= 3:
            return corners[self._code() % len(corners)]
        return free[self._code() % len(free)]   # «случайно» — функция только доски

    def _code(self) -> int:
        """Код расстановки: x в клетке i даёт (i+1), o — удвоенное; пустые клетки — ноль."""
        return sum((index + 1) * (1 if mark == "x" else 2) for index, mark in enumerate(self.board) if mark != ".")
