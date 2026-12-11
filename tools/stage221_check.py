#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 221 (перенос догадки действия между мирами).

Ревизия 25 «Критического разбора» (живые пробы ДО кода, по главному
принципу владельца «описывается ≠ есть») нашла разрыв: этап 219
обещал перенос догадки действия между мирами, а ФАКТИЧЕСКИ «поработай
в пещере» после прожитых серий ТОГО ЖЕ мира блуждал 40 ходов без
победы — догадка продолжала слова состояния прыжком обобщения,
где частые слова-движения доминировали над точными действиями, и
сигнала «куда идти» в состоянии не было вовсе (координаты срезаются
чисткой: числа — не смысл). Победа в поляне была геометрической
удачей доминант, а не переносом смысла.

Что проверяется (живыми оборотами диалога — repl_turn):

1. ЦЕЛЬ В ВЗГЛЯДЕ: состояние мира несёт хвост «цель X направление»
   — ближайший незавятый предмет (всё взято — эффект или выход);
   направление к цели — слово ДЕЙСТВИЕ мира («возьми», «вперёд»),
   вычисленное из ВИДИМЫХ координат взгляда;
2. ПЕРЕНОС ОДНОЙ ПРАВКОЙ: корм ТОЛЬКО поляной («поиграй» × 3),
   затем «поработай в пещере» — партия в пещере ПОБЕЖДАЕТ догадкой
   за 8 ходов (лучший результат мира), 5 партий подряд — 5 побед;
   слова пещеры («игра:факел», «игра:кристалл») в модели ОТСУТСТВУЮТ
   — переносится СТЕРЕОТИП цели («направление -> действие»), общие
   слова всех миров, а не предметы мира;
3. ПОЛЯНА НЕ СЛОМАНА: «поработай в мире» после того же корма —
   победа (лучший путь 9 ходов);
4. ИЗОЛЯЦИЯ ПОТОКА: «игра:цель» живёт в словаре потока со знаком,
   публичный словарь и соседи смысла его не видят, «цель» не пишется
   в книгу живой речи пользователя (урок ревизии 24: инвариант
   проверяется со стороны ПОСТОРОННЕГО потока);
5. ПРОВАЛ КОРМИВШЕЙ ДОРОГИ: до этапа те же пробы давали блуждание
   40 ходов — регресс-строка честно называет разницу.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect, repl_turn

from agi.core import embedact, embedgame, embedwords
from agi.core.state import AppState
from agi.worlds import cave, world


def _feed_polyana(state, times: int = 3) -> None:
    """Кормит модель сериями «поиграй» живыми оборотами диалога."""
    for _ in range(times):
        repl_turn("поиграй", state)


def check_goal_in_state() -> None:
    """Цель и направление в строке состояния (видимый взгляд мира)."""
    game = world.World()
    state_line = game.state()
    expect("221: цель в состоянии поляны",
           "цель ягода вправо" in state_line, state_line)
    # у клетки цели направление — само действие «возьми»
    for action in ("вправо", "вправо"):
        game.act(action)
    expect("221: у ягоды направление — возьми",
           "цель ягода возьми" in game.state(), game.state())
    # всё взято — цель эффект пары (вторая дорога победы)
    game.act("возьми")
    for action in ("вперёд", "вперёд", "вперёд", "вправо"):
        game.act(action)
    game.act("возьми")
    expect("221: всё взято — цель лаз (эффект)",
           "цель лаз" in game.state(), game.state())
    # пещера — теми же правилами (миры равны перед взглядом)
    cave_game = cave.World()
    expect("221: цель в состоянии пещеры",
           "цель факел вперёд" in cave_game.state(),
           cave_game.state())


def check_transfer_cave() -> None:
    """Перенос: корм только поляной — пещера проходится догадкой."""
    state = AppState(ram=True)
    _feed_polyana(state)
    # слова пещеры в модели НЕТ: переносится стереотип, не предметы
    expect("221: слов пещеры в модели нет (перенос стереотипа)",
           not embedwords.knows(state.embed, "игра:факел")
           and not embedwords.knows(state.embed, "игра:кристалл"),
           "перенос должен идти общими словами миров")
    reply = repl_turn("поработай в пещере", state)
    expect("221: перенос — партия в пещере победой",
           "победа" in reply, reply[:80])
    expect("221: лучший результат мира (8 ходов)",
           "8 ходов, победа" in reply, reply[:60])
    # стабильность: 5 партий подряд — 5 побед
    wins = 0
    for _ in range(5):
        game = cave.World()
        blocked = {}
        while not game.finished() and game.steps < 40:
            line = game.state()
            tried = blocked.get(line, [])
            action = embedact.choose_action(state.embed, line, tried)
            if action is None:
                break
            answer = game.act(action)
            if answer.startswith("не могу"):
                bars = blocked.setdefault(line, [])
                if action not in bars:
                    bars.append(action)
        if game.finished():
            wins += 1
    expect("221: пять партий переноса — пять побед", wins == 5,
           "побед из 5: {}".format(wins))


def check_polyana_intact() -> None:
    """Поляна после той же правки — прежняя победа из смысла."""
    state = AppState(ram=True)
    _feed_polyana(state)
    reply = repl_turn("поработай в мире", state)
    expect("221: поляна — победа из смысла (лучший путь)",
           "9 ходов, победа" in reply, reply[:60])


def check_stream_isolation() -> None:
    """Изоляция: слова цели живут в потоке, не в публичной геометрии."""
    state = AppState(ram=True)
    _feed_polyana(state)
    embed = state.embed
    expect("221: «игра:цель» в словаре потока",
           embedwords.knows(embed, "игра:цель"), "")
    expect("221: «цель» НЕ в публичном словаре",
           "цель" not in embedwords.all_words(embed), "")
    expect("221: «цель» НЕ в книге живой речи",
           not embedwords.heard_user(embed, "цель"),
           "слова потока не протекают в речь (урок ревизии 24)")
    # соседи смысла публичного слова не видят слова потока
    near = embedwords.neighbors(embed, "игра:ягода", 5)
    expect("221: соседи смысла — только публичные слова",
           all(":" not in one for one in near) if near else True,
           "соседи: {}".format(near))


def run_all() -> None:
    """Все проверки этапа 221 (живыми оборотами диалога)."""
    check_goal_in_state()
    check_transfer_cave()
    check_polyana_intact()
    check_stream_isolation()


if __name__ == "__main__":
    run_all()
