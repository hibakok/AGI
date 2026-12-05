# -*- coding: utf-8 -*-
"""Совместная игра с человеком: партия под контролем человека, учение наблюдением (этап 103).

Ступень R13 «Действие в мире: игра» (docs/Лестница AGI.md), шаг 3 —
ИГРА С ЧЕЛОВЕКОМ. Требование цели: «Обучение ИИ должно производиться
во время взаимодействия с пользователем» — мир-испытатель открывает
себя человеку: «поиграем вместе» — партия «поляны», в которой человек
ведёт игру своими фразами («вперёд», «возьми»), а Агни — ПАРТНЁР:
наблюдает, учится из самой игры и по просьбе («подскажи») делится
своим ходом из опыта. Никаких особых команд и режимов: «поиграем
вместе» и «подскажи» — та же свободная речь, что и «поиграй».

Как устроена совместная партия (честно и просто):

- ХОД ЧЕЛОВЕКА: во время активной партии фраза, несущая действие
  мира («вперёд», «назад», «влево», «вправо», «возьми»), понимается
  как ход — мир отвечает тем же кирпичиком world.act, что и в серии;
- УЧЕНИЕ НАБЛЮДЕНИЕМ: каждый ход человека записывается в опыт
  игрока Агни парой «состояние -> действие»; победа человека —
  победа партии: его путь пишется улучшенными ходами тем же
  кирпичиком note_game, и если путь человека короче лучшего пути
  Агни — лучший путь становится путём ЧЕЛОВЕКА (научение из
  взаимодействия, без всяких «правильно/неправильно»: человек —
  не учитель, а партнёр, у которого можно научиться);
- ПОДСКАЗКА: «подскажи» (и формы речи) во время партии — Агни
  называет свой ход для текущего состояния из улучшенного опыта
  («мой опыт: отсюда — вперёд») или честно признаёт, что опыта
  здесь нет; подсказка — не ход, партия продолжается;
- СЧЁТ РОСТА: итог партии честно сравнивает число ходов с лучшим
  путём игрока — рост виден числом («это лучше моего лучшего пути —
  спасибо за науку»).

Правила честности:

- активная партия одна (player.game): новая «поиграем вместе»
  и серия «поиграй» честно закрывают прежнюю (drop_active — опыт
  записывается остановом без победы);
- «стоп» — человек прекращает партию (без победы, опыт записан);
- фраза без действия мира и без просьбы подсказки — не ход: партия
  живёт, фраза уходит обычному мышлению (в партии можно спросить
  «что такое ключ»);
- победа та же: выход с ключом.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import world
from .player import Player
from .world import Layout

# Максимальная длина совместной партии — тот же честный потолок
# блуждания, что и у серии (MAX_STEPS игрока).
MAX_JOINT_STEPS = 40

# Слова прекращения партии: «стоп», «хватит», «сдаюсь» — живая речь
# одного корня с прекращением, честно узнаваемая в любом окружении.
STOP_WORDS = ("стоп", "хватит", "сдаюсь")

# Корни просьбы подсказки: «подскажи», «подскажешь», «посоветуй» —
# живые формы одного смысла (как GAME_ROOTS у игровой речи).
ADVICE_ROOTS = ("подскаж", "посовет", "совет")


def steps_word(count: int) -> str:
    """Число ходов по-русски: «1 ход», «2 хода», «5 ходов».

    Кирпичик честной речи: итог партии звучит грамотно при любом
    числе (род слова зависит от последней цифры: 1 — ход, 2–4 —
    хода, 5+ и 11–14 — ходов).
    """
    if count % 10 == 1 and count % 100 != 11:
        return "{} ход".format(count)
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return "{} хода".format(count)
    return "{} ходов".format(count)


def _clean(phrase: str) -> str:
    """Фраза к нижнему регистру без пунктуации (кирпичик узнавания)."""
    return " ".join("".join(
        char if char.isalnum() else " " for char in phrase.lower()
    ).split())


def world_action(phrase: str) -> Optional[str]:
    """Действие мира во фразе: «вперёд» / ... / «возьми» / None.

    Фраза человека понимается по корню слова (как world.act): «шаг
    вперёд», «вперёд!», «иди вперёд» — всё несёт «вперёд». «Возьми»
    узнаётся и в живых формах («возьму», «взять», «подними»).
    Ни одного действия — None (фраза — не ход).
    """
    cleaned = _clean(phrase)
    for action in world.ACTIONS:
        if action in cleaned:
            return action
    if "возьм" in cleaned or "взят" in cleaned or "подн" in cleaned:
        return "возьми"
    return None


def is_stop(phrase: str) -> bool:
    """Правда ли, что фраза просит прекратить партию («стоп», «хватит»)."""
    return any(word in _clean(phrase).split() for word in STOP_WORDS)


def is_advice_request(phrase: str) -> bool:
    """Правда ли, что фраза просит подсказку («подскажи», «посоветуй»)."""
    cleaned = _clean(phrase)
    return any(root in cleaned for root in ADVICE_ROOTS)


def advice(player: Player) -> str:
    """Подсказка Агни в активной партии: ход из опыта или честное «не знаю».

    Кирпичик партнёрства: улучшенный опыт игрока знает ход для
    текущего состояния — Агни называет его («мой опыт: отсюда —
    вперёд»); опыта нет — честное признание («здесь мой опыт молчит
    — попробуйте любое направление, я запомню»). Подсказка — не ход:
    партия ждёт хода человека.
    """
    game = player.game
    if game is None:
        return ""
    state = game.state()
    action = player._good.get(state)
    if action is None:
        return ("Мой опыт здесь молчит — этого состояния я ещё "
                "не проходила. Попробуйте любое направление: я "
                "запомню ваш ход.")
    return "Мой опыт: отсюда — {}.".format(action)


def start(player: Player, layout: Optional[Layout] = None) -> str:
    """Начать совместную партию: правила и стартовое состояние.

    «поиграем вместе» — партия открывается: Агни объясняет правила
    одной строкой (человек ходит, Агни смотрит и учится, «подскажи» —
    ход из опыта, «стоп» — конец) и называет стартовое состояние.
    Активная партия и её ходы живут в игроке (player.game,
    player.game_moves) между репликами. Этап 107 (перенос в другие
    миры): layout — устройство мира (None — «поляна»); правила
    партии одни, «поиграем вместе в пещере» открывает партию
    в пещере теми же словами и кирпичиками.
    """
    game_layout = layout if layout is not None else world.POLYANA
    player.game = world.World(layout=game_layout)
    player.game_moves = []
    item_cell = dict(game_layout.items).get(game_layout.exit_item)
    return "\n".join([
        "Совместная партия в «{}»: вы ходите фразами «вперёд», "
        "«назад», «влево», «вправо», «возьми» («стоп» — закончить). "
        "Я смотрю и учусь из ваших ходов; скажите «подскажи» — "
        "назову ход из своего опыта. Победа — встать на выход {} "
        "с {} ({}).".format(game_layout.prepositional,
                            game_layout.exit_cell,
                            game_layout.exit_item, item_cell),
        "Партия началась. {}".format(player.game.state()),
    ])


def _finish(player: Player, score: int, won: bool,
            layout: Optional[Layout] = None) -> str:
    """Итог совместной партии: победа/останов, счёт роста, вывод.

    Победа — победа человека в общей партии: важен путь человека
    против лучшего пути Агни (счёт роста) и вывод «что ведёт
    к победе» (insights_game.lessons — тот же кирпичик, что и у
    серии). Опыт записан до вызова (note_game в вызывающем), здесь —
    только честный текст. Число ходов грамотное (steps_word).
    """
    from . import insights_game

    lines: List[str] = []
    if won:
        lines.append("Победа! Партия за {}.".format(steps_word(score)))
        if player.best is not None and score < player.best:
            lines.append("Ваш путь короче моего лучшего ({} ходов) — "
                         "спасибо за науку: теперь мой лучший путь — "
                         "ваш.".format(player.best))
        elif player.best is not None and score == player.best:
            lines.append("Мой лучший путь — те же {} ходов: мы "
                         "пришли к одному.".format(player.best))
        elif player.best is not None:
            lines.append("Мой лучший путь — {} ходов: есть куда "
                         "расти.".format(player.best))
    else:
        lines.append("Партия остановлена ({}, без победы). "
                     "Опыт записан: что не вело к победе — больше не "
                     "делаю.".format(steps_word(score)))
    # Этап 107: вывод о пути строится по миру сыгранной партии —
    # улучшенные ходы пещеры собираются в путь пещеры (layout=None —
    # поляна, мир по умолчанию).
    lines.extend(insights_game.lessons(player, layout=layout))
    return "\n".join(lines)


def drop_active(player: Player) -> None:
    """Закрыть активную совместную партию без победы (опыт честно записан).

    Кирпичик честности (этап 103): новая серия «поиграй» или новая
    партия «поиграем вместе» во время живой партии не оставляет ту
    висеть — партия закрывается, её опыт записывается тем же
    note_game (останов без победы: что не вело к победе — больше
    не выбирается), и новая игра начинается с чистого мира. Молча:
    текст итога здесь не нужен, у новой игры свой отчёт.
    """
    if player.game is None:
        return
    score = player.game.score()
    player.note_game(list(player.game_moves), False, score)
    player.game = None
    player.game_moves = []


def _close(player: Player, won: bool, score: int,
          layout: Optional[Layout] = None) -> str:
    """Записать опыт и закрыть партию: вернуть текст итога (_finish)."""
    player.note_game(list(player.game_moves), won, score)
    text = _finish(player, score, won, layout=layout)
    player.game = None
    player.game_moves = []
    return text


def human_move(player: Player, phrase: str) -> Optional[str]:
    """Ход человека в активной партии: ответ мира строкой / None.

    Кирпичик хода человека: фраза с действием мира в активной партии
    — ход. Мир отвечает (ушёл/поднял/не могу/не понимаю); «не могу»
    — ход потрачен честно (край — часть мира), «не понимаю» — не ход
    (партия живёт). Ход записывается в общий опыт партии ДО действия
    (состояние видно до хода — как у серии). Победа — итог с выводом:
    путь человека пишется игроку улучшенными ходами (учение
    наблюдением — note_game с won=True). Потолок ходов — останов
    без победы. None — фраза не ход (партия живёт, фраза уходит
    обычному мышлению).
    """
    game = player.game
    if game is None:
        return None
    if is_advice_request(phrase):
        return advice(player)
    if is_stop(phrase):
        score = game.score()
        return _close(player, won=False, score=score,
                      layout=game.layout)
    action = world_action(phrase)
    if action is None:
        return None
    state_now = game.state()
    answer = game.act(action)
    if answer.startswith("не понимаю"):
        return None  # не действие мира — не ход, партия живёт
    player.game_moves.append((state_now, action))
    lines = ["Вы: {} — {}".format(action, answer)]
    if game.finished():
        lines.append(_close(player, won=True, score=game.score(),
                            layout=game.layout))
        return "\n".join(lines)
    if game.steps >= MAX_JOINT_STEPS:
        lines.append(_close(player, won=False, score=game.score(),
                            layout=game.layout))
    return "\n".join(lines)
