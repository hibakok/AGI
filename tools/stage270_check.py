# -*- coding: utf-8 -*-
"""Проверки этапа 270: игра-эксперимент — сама проверяю догадки о мире.

Этап родила живая проба ДО кода (tools/probe270_before.py — честный
остаток столпа «Открытый автономный опыт», шаг 3: после находки
закономерности свидетели СТОЯТ НА МЕСТЕ 5→5 после 120 партий, опыт —
повтор одного улучшенного пути, контрсостояний никто не ищет). Здесь
проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые партии, настоящий игрок
в ОЗУ — тот же путь, что у пользователя).

Что проверяется:

1. МИР БРОСКА: действие «брось» кладёт предмет в клетку, гасит
   эффект пары («лаз пропал»), «возьми» поднимает обратно
   («открылся лаз»); пустые руки и чужой предмет — честные «не могу»;
2. ЭКСПЕРИМЕНТ ПОДТВЕРЖДАЕТ: после находки закономерности run
   возвращает подтверждение (бросила — пропал, подняла — вернулся);
3. РОСТ ИЗ ЗАМЫСЛА: контрольная партия рождает состояния
   «предмет есть + предмет нет» (контрсостояния необходимости пары),
   которых повтор пути не рождал — свидетели «по одному» растут;
4. ЧЕСТНОСТЬ БЕЗ ГИПОТЕЗЫ: свежий опыт без закономерности —
   run молчит (None), тишина без выдуманных гипотез;
5. ЗАПАСНОЙ ПРЕДМЕТ: бросается предмет пары, не запирающий выход
   (spare_item), победа доигрывается прежним путём — контрольная
   партия побеждает;
6. ОПЫТ ПИШЕТСЯ: обе партии пишутся игроку (note_game), партия
   в счётчике игр, лучший путь не портится;
7. ПРАКТИКА ЗОВЁТ: autonomy.practice после серии доигрывает
   эксперимент и возвращает строки исходов в баннере;
8. КОНТРОЛИ НЕ ТРОНУТЫ: возьми без предмета — «не могу: тут нет
   предмета» (прежний ответ мира жив), победа выходом с ключом
   прежняя (finished — правила этапов 101+).

Запуск: python tools/stage270_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect  # noqa: E402

from agi.core.state import AppState  # noqa: E402
from agi.worlds import concepts, experiments, world  # noqa: E402
from agi.worlds import player as player_module  # noqa: E402


def _warmed_player(parties: int = 72) -> "player_module.Player":
    """Игрок с прогретым опытом: закономерность уже найдена."""
    player = player_module.Player()
    for index in range(parties):
        explore = index % player_module.EXPLORE_EVERY == 0
        won, score, moves = player.play_game(explore=explore)
        player.note_game(moves, won, score, explore=explore)
    return player


def check_world_drop() -> None:
    """Мир честно бросает и поднимает предмет, гася эффект пары."""
    game = world.World()
    game.position = (0, 2)
    answer = game.act("возьми")
    expect("270-мир: подъём предмета", "поднял" in answer, answer)
    game.position = (3, 3)
    answer = game.act("возьми")
    expect("270-мир: эффект пары открылся",
           "открылся" in answer, answer)
    answer = game.act("брось ягода")
    expect("270-мир: бросок гасит эффект",
           answer.startswith("выпустил") and "пропал" in answer, answer)
    answer = game.act("брось ягода")
    expect("270-мир: пустые руки — честное «не могу»",
           answer.startswith("не могу"), answer)
    answer = game.act("возьми")
    expect("270-мир: повторный подъём возвращает эффект",
           "открылся" in answer, answer)
    answer = game.act("брось ключ")
    expect("270-мир: бросок второго предмета гасит эффект снова",
           "пропал" in answer, answer)
    answer = game.act("брось ключ")
    expect("270-мир: руки уже пусты",
           "не могу" in answer, answer)
    answer = game.act("брось инопланетный")
    expect("270-мир: чужой предмет — честное «не могу»",
           answer.startswith("не могу"), answer)
    # Контроль: прежние ответы мира не тронуты.
    fresh = world.World()
    answer = fresh.act("возьми")
    expect("270-мир: возьми без предмета — прежний ответ",
           answer == "не могу: тут нет предмета", answer)
    expect("270-мир: партия не сыграна пустыми руками",
           not fresh.finished(), "правила этапа 101 живы")


def check_experiment_confirms() -> None:
    """Эксперимент подтверждает догадку и растит контрсостояния."""
    player = _warmed_player()
    found = concepts.regularity(player, fresh=world.World())
    expect("270-прогрев: закономерность найдена",
           found is not None, str(found))
    if found is None:
        return
    before_states = set(player._good) | set(player._bad) | set(player._tries)
    before_alone = len([one for one in before_states
                        if "ключ есть" in one and "ягода нет" in one])
    line = experiments.run(player, world.POLYANA)
    expect("270-эксперимент: подтверждение с исходом",
           line is not None and "подтвердилась" in line, str(line))
    expect("270-эксперимент: исход называет бросок и возврат",
           "бросила" in line and "вернулся" in line, str(line))
    after_states = set(player._good) | set(player._bad) | set(player._tries)
    after_alone = len([one for one in after_states
                       if "ключ есть" in one and "ягода нет" in one])
    expect("270-рост: контрсостояния «по одному» родились",
           after_alone > before_alone,
           "было {}, стало {}".format(before_alone, after_alone))
    expect("270-рост: опыт партии вырос",
           len(after_states) > len(before_states),
           "было {}, стало {}".format(
               len(before_states), len(after_states)))
    # Путь и счётчик не пострадали.
    expect("270-опыт: партии в счётчике игрока",
           player.games >= 74, str(player.games))
    expect("270-опыт: лучший путь цел",
           player.best is not None and player.best <= 10, str(player.best))


def check_honesty_without_hypothesis() -> None:
    """Без находки — тишина; запасной предмет честен."""
    expect("270-гипотеза: свежий опыт — тишина",
           experiments.run(player_module.Player()) is None,
           "нет находки — нет эксперимента")
    spare = experiments.spare_item(world.POLYANA, "ключ", "ягода")
    expect("270-запасной: бросается не выходной предмет",
           spare == "ягода", str(spare))
    spare_cave = experiments.spare_item(
        world.World(layout=__import__(
            "agi.worlds.cave", fromlist=["CAVE"]).CAVE
        ).layout, "факел", "кристалл")
    expect("270-запасной: в пещере бросается факел",
           spare_cave == "факел", str(spare_cave))
    # Запирает «a»: запасной — «b».
    layout = world.Layout(
        name="чужой", items=[("a", (0, 1)), ("b", (1, 1))],
        exit_cell=(3, 0), exit_item="a", effect="x", effect_cell=(2, 2),
        marks=("a", "b"))
    # Запирает «a»: запасной — «b».
    expect("270-запасной: выбирается не запирающий",
           experiments.spare_item(layout, "a", "b") == "b", "")
    expect("270-запасной: оба запирают — None",
           experiments.spare_item(
               world.Layout(name="чужой",
                            items=[("a", (0, 1)), ("b", (1, 1))],
                            exit_cell=(3, 0), exit_item="a",
                            effect="x", effect_cell=(2, 2),
                            marks=("a", "b")),
               "a", "a") is None, "бросать некого")


def check_practice_calls_experiment() -> None:
    """Практика после серии играет эксперимент и говорит о нём."""
    state = AppState(ram=True)
    for index in range(72):
        explore = index % player_module.EXPLORE_EVERY == 0
        won, score, moves = state.player.play_game(explore=explore)
        state.player.note_game(moves, won, score, explore=explore)
    from agi.core import autonomy
    banner = autonomy.practice(state)
    expect("270-практика: баннер серии жив",
           banner is not None and "сама сыграла" in banner,
           str(banner)[:80])
    expect("270-практика: баннер несёт эксперимент",
           "эксперимент" in banner.lower(), str(banner)[-160:])


def check_cave_transfer() -> None:
    """Эксперимент работает и во втором мире (перенос)."""
    from agi.worlds import cave
    player = _warmed_player()
    # Прогрев пещерой: закономерность пещеры требует опыта пещеры.
    for index in range(72):
        explore = index % player_module.EXPLORE_EVERY == 0
        won, score, moves = player.play_game(
            explore=explore, layout=cave.CAVE)
        player.note_game(moves, won, score, explore=explore)
    found = concepts.regularity(
        player, fresh=world.World(layout=cave.CAVE))
    expect("270-пещера: закономерность найдена",
           found is not None, str(found))
    if found is None:
        return
    line = experiments.run(player, cave.CAVE)
    expect("270-пещера: эксперимент подтверждает",
           line is not None and "подтвердилась" in line, str(line))


def run_all() -> None:
    """Открывает все проверки этапа 270 (зовёт selfcheck)."""
    check_world_drop()
    check_experiment_confirms()
    check_honesty_without_hypothesis()
    check_practice_calls_experiment()
    check_cave_transfer()


if __name__ == "__main__":
    run_all()
