# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА ДО кода этапа 270: застревает ли проверка закономерности?

Столп «Открытый автономный опыт», шаг 3 «игра-эксперимент» — единственный
незакрытый шаг столпа уровня 10 «Глобальных планов». Проба измеряет
ФАКТИЧЕСКОЕ поведение ДО правок (метод методики: не доверять докам,
смотреть на живое):

1. СВЕТ. Свежий игрок в ОЗУ играет сериями: когда регулярность «дар
   пары ключ и ягода» находится впервые, сколько свидетелей у неё
   и РАСТЁТ ли их число дальше (проверка гипотезы в живом обороте);
2. ЗАСТРЯВАНИЕ. Если после находки свидетели не растут — концепция
   навсегда остаётся кандидатом «проверяю ещё»: программа НИКОГДА
   не проверяет свои догадки о мире сама — рост остановился, потому
   что опыт игрока — повтор одного улучшенного пути;
3. ВОЗМОЖНОСТЬ. Показывает, что данные для проверки УЖЕ есть в опыте
   (состояния «по одному предмету — лаза нет»), но никто не ищет
   контрдоказательства — рост повторением, не поиском.

Запуск: python3 tools/probe270_before.py — печатает Замеры 1–3.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agi.worlds import concepts, player as player_module, world


def probe() -> int:
    """Проба: возвращает 0 — застревание показано, 1 — не показано."""
    failures = 0

    # Замер 1: первая находка закономерности живой серией.
    player = player_module.Player()
    found_at = None
    for index in range(72):
        explore = index % player_module.EXPLORE_EVERY == 0
        won, score, moves = player.play_game(explore=explore)
        player.note_game(moves, won, score, explore=explore)
        if found_at is None and concepts.regularity(
                player, fresh=world.World()):
            found_at = index + 1
    print("Замер 1: первая находка после {} партий".format(found_at))
    if found_at is None:
        print("ПРОМАХ: закономерность не найдена за 72 партии")
        return 1

    # Замер 2: растёт ли свидетельская база ПОСЛЕ находки.
    before = concepts.regularity(player, fresh=world.World())[3]
    grew = False
    witness_marks = [before]
    for index in range(120):
        explore = index % player_module.EXPLORE_EVERY == 0
        won, score, moves = player.play_game(explore=explore)
        player.note_game(moves, won, score, explore=explore)
        found = concepts.regularity(player, fresh=world.World())
        witness_marks.append(found[3] if found else 0)
        if found and found[3] > before:
            grew = True
    after = witness_marks[-1]
    stuck = witness_marks.count(before) == len(witness_marks)
    print("Замер 2: свидетелей при находке {}, после 120 партий — {} "
          "({})".format(
              before, after,
              "СТОЯТ НА МЕСТЕ" if stuck else "растут"))
    if grew:
        print("ПРОМАХ: свидетели растут сами — разрыва нет")
        failures += 1

    # Замер 3: есть ли в опыте данные для ПРОВЕРКИ (контрсостояния).
    states = set(player._good) | set(player._bad) | set(player._tries)
    with_hole = [one for one in states if "лаз есть" in one]
    alone_key = [one for one in states
                 if "ключ есть" in one and "ягода нет" in one]
    print("Замер 3: состояний с лазом {}, «ключ без ягоды» — {} "
          "(контрсостояний {} — данные для проверки есть, проверки "
          "нет)".format(
              len(with_hole), len(alone_key),
              "мало" if len(alone_key) < 2 else "достаточно"))
    if len(alone_key) < 2:
        print("ПРОМАХ: контрсостояний нет — проверять не на чем")
        failures += 1

    # Итог: застревание показано, если Замеры 2 и 3 честны.
    if failures:
        print("\nИтог пробы: разрыв НЕ показан (см. ПРОМАХИ).")
        return 1
    print("\nИтог пробы: РАЗРЫВ ПОКАЗАН — концепция «проверяю ещё» "
          "навсегда: свидетели не растут, программа не ищет "
          "контрсостояний сама. Рост остановился на повторении "
          "улучшенного пути — поиска НЕТ (шаг 3 столпа «Открытый "
          "автономный опыт» не закрыт).")
    return 0


if __name__ == "__main__":
    raise SystemExit(probe())
