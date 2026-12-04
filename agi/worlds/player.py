# -*- coding: utf-8 -*-
"""Игрок мира-испытателя: учится играть лучше от попытки к попытке (этап 101).

Ступень R13 «Действие в мире: игра» (docs/Лестница AGI.md), шаг 1 —
СИСТЕМА КАК ИГРОК. До этажа 4 система только воспринимала (речь,
файлы, картинки, видео, звук); здесь она ДЕЛАЕТ: выбирает действие,
мир отвечает, партия заканчивается наградой — и игрок учится
ИЗ ОПЫТА, без подсказок человека (сценарий R13: «учится играть
лучше от попытки к попытке сама»).

Как учится игрок (метод — честный и маленький, без сторонних
библиотек):

- ОПЫТ ПАРТИИ: список пар «состояние мира -> действие» за партию
  и награда (число ходов). Опыт — записи того же единого вида,
  что и факты диалога: состояние — строка, действие — строка;
- УЛУЧШЕНИЕ ПО ПОВТОРУ: действие, которое в прошлой партии в том же
  состоянии вело к победе НЕ ХУЖЕ (ходов не больше), повторяется;
  действие, которое в том же состоянии вело к проигрышу или к худшей
  партии, больше не выбирается. Так серия партий сама движет
  результаты: что помогло — повторяется, что мешало — уходит;
- выбор действия: знакомое состояние с улучшенным действием —
  повторить его; незнакомое — попробовать новое действие (порядок
  действий ACTIONS: вперёд, назад, влево, вправо, возьми — первое,
  что ещё не отвергнуто в этом состоянии);
- потолок ходов MAX_STEPS на партию честно останавливает блуждание:
  партия без победы — проигрыш (награда 0), опыт записывается,
  следующий заход умнее.

Правила честности игрока:

- игрок не знает правил мира и не читает их: он видит только
  state() строкой и результат act() строкой — обучение только
  из пар «состояние -> действие -> награда» (никакого жульничества
  через import правил мира);
- счётчик партий и лучший результат честны: «статус» называет числа;
- память игрока переживает перезапуск (data/play.json): научение
  не теряется между встречами — как факты и уроки.

Игрок — не мышление и не консоль: модуль знает мир (world.py) и
хранение (system/files) — ни про память фактов, ни про диалог.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from ..system import files
from ..system.files import PathLike
from . import world

# Потолок ходов одной партии: честная граница блуждания. Партия,
# не закончившаяся победой за потолок, — проигрыш: опыт записывается
# (что не вело к победе — то отвергается), следующий заход умнее.
MAX_STEPS = 40

# Потолок памяти о состояниях: чужой файл с миллионом состояний
# читается только первыми — память лёгкая на любом домашнем диске
# (прецедент — MAX_KINDS у methodstats, MAX_FEED у feed).
MAX_STATES = 500

# Партий в одной серии (одна реплика «поиграй»): потолок честен —
# серия из 12 партий на поляне 4×4 идёт мгновенно на среднем ПК,
# а опыта серии хватает на настоящий шаг научения.
SERIES = 12

# Какая по счёту партия серии — разведка: каждая третья (index % 3).
# Баланс «использовать или разведать» честно посчитан опытом: чистое
# исполнение (без разведки) побеждает стабильно, но первый найденный
# путь застывает навсегда; чистая разведка блуждает и не побеждает.
# Чередование «две партии по опыту, одна — любопытство» даёт и победы,
# и настоящий рост: путь улучшается от 11 ходов к 10.
EXPLORE_EVERY = 3


class Player:
    """Игрок «поляны»: выбирает действия и учится из партий."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — опыт игрока только в ОЗУ (так работают
        проверки); иначе — долговременный: грузится при старте,
        сохраняется при каждом улучшении (data/play.json).
        """
        self._path = path
        # Живая совместная партия (этап 103): мир, открытый человеку,
        # и его ходы «состояние -> действие» — живут между репликами,
        # пока партия не кончится (None — совместной партии нет).
        self.game = None              # Optional[world.World]
        self.game_moves: List[Tuple[str, str]] = []
        # Улучшенный опыт: «состояние -> действие» — что вело к победе.
        self._good: Dict[str, str] = {}
        # Отвергнутое: «состояние -> список действий» — что вело
        # к проигрышу или к худшей партии, больше не выбирается.
        self._bad: Dict[str, List[str]] = {}
        # Внутрипартийная память «не могу»: действие, ответившее
        # краем мира в состоянии, не пробуется там снова ЭТОЙ партией
        # (живёт одну партию — свойство состояния, не вина действия).
        self._blocked: Dict[str, List[str]] = {}
        # Любопытство: сколько раз какое действие пробовано
        # в каждом состоянии (по всем партиям). Разведка выбирает
        # наименее испробованное — так каждый шаг мира бывает
        # попробованным, а не только первый по порядку.
        self._tries: Dict[str, Dict[str, int]] = {}
        # Число сыгранных партий и лучший результат (ходов; меньше —
        # лучше; None — побед ещё не было). Честные числа «статуса».
        self.games = 0
        self.best: Optional[int] = None
        if self._path is not None:
            self._load()

    # ---- выбор действия ----

    def choose(self, state: str, tried: List[str],
               explore: bool = False) -> str:
        """Действие игрока в состоянии: что попробовать дальше.

        Порядок честен: улучшенное действие прошлого опыта —
        повторить (что вело к победе, то и вести должно); иначе —
        первое ещё не пробованное здесь действие (порядок world.
        ACTIONS); всё отвергнуто — снова первое (безвыходное
        состояние не должно остановить партию).

        explore=True — разведка по ЛЮБОПЫТСТВУ: пробуется наименее
        испробованное в этом состоянии действие (счётчики _tries
        по всем партиям). Так разведка не блуждает кругами по
        порядку действий, а честно проверяет каждое направление
        мира — короткие пути находятся. Счётчик растёт на каждое
        пробование; победа разведки короче — обновляет путь
        (note_game), проигрыш разведки никого не отвергает
        (разведённый шаг — не вина действия).
        """
        good = self._good.get(state)
        if explore:
            counts = self._tries.setdefault(state, {})
            best_action: Optional[str] = None
            best_count = -1
            for action in world.ACTIONS:
                if action in tried:
                    continue
                count = counts.get(action, 0)
                if best_action is None or count < best_count:
                    best_action, best_count = action, count
            if best_action is not None:
                counts[best_action] = counts.get(best_action, 0) + 1
                return best_action
        if good is not None and good not in tried:
            return good
        for action in world.ACTIONS:
            if action not in tried and not self._is_bad(state, action):
                return action
        for action in world.ACTIONS:
            if action not in tried:
                return action
        return world.ACTIONS[0]

    def _has_other(self, state: str, good: str) -> bool:
        """Есть ли в состоянии действие, кроме улучшенного и отвергнутых."""
        for action in world.ACTIONS:
            if action != good and not self._is_bad(state, action):
                return True
        return False

    def _is_bad(self, state: str, action: str) -> bool:
        """Правда ли, что действие в состоянии отвергнуто опытом."""
        return action in self._bad.get(state, [])

    # ---- опыт партии ----

    def note_game(self, moves: List[Tuple[str, str]], won: bool,
                  score: int, explore: bool = False) -> bool:
        """Записать опыт партии: True — игрок стал лучше.

        Победа: действия партии в своих состояниях становятся
        «улучшенными» (если прошлый опыт в этом состоянии был хуже —
        перезаписываются); лучший результат честно обновляется.
        Проигрыш: НЕОТВЕРГНУТЫЕ действия партии отвергаются (в том же
        состоянии больше не выбираются) — но только те, что не
        числятся «улучшенными»: отвергнуть всё — значит разучиться
        ходить вовсе. Проигрыш РАЗВЕДКИ никого не отвергает: разведённый
        шаг — не вина действия, иначе любопытство наказывало бы себя
        само. Возврат: стало ли лучше (для честной строки «статуса»).
        """
        self.games += 1
        if won:
            better = self.best is None or score < self.best
            if better:
                self.best = score
            for state, action in moves:
                # Победа-РЕКОРД обновляет весь путь; победа-не-рекорд
                # заполняет только пустые места (чужой путь не должен
                # стирать найденный лучший).
                if better or state not in self._good:
                    self._good[state] = action
                self._forget_bad(state, action)
            self._save()
            return better
        if explore:
            return False  # разведка проиграла — никого не виним
        for state, action in moves:
            if self._good.get(state) != action:
                bad = self._bad.setdefault(state, [])
                if action not in bad:
                    bad.append(action)
                self._trim_bad(state)
        self._save()
        return False

    # ---- ход партии ----

    def play_game(self, explore: bool = False) -> Tuple[bool, int, List[Tuple[str, str]]]:
        """Сыграть партию целиком: (победа, ходов, опыт партии).

        Кирпичик серии: мир создаётся здесь, каждый ход — выбор
        (choose) и действие (world.act), потолок MAX_STEPS честно
        останавливает блуждание. Опыт — пары «состояние -> действие»:
        записи того же единого вида, что и факты диалога.
        explore=True — партия-разведка (choose ищет другое даже при
        улучшенном опыте): разведка в серии идёт первой партией,
        пока не найден путь короче лучшего.

        Внутрипартийная память честна: действие, на которое мир
        ответил «не могу» (край, пусто), в этом же состоянии больше
        не пробуется В ЭТОЙ партии — ходы не тратятся на стук
        в край раз за разом (опыт между партиями не пишется: «не
        могу» — свойство состояния, а не вина действия).
        """
        game = world.World()
        moves: List[Tuple[str, str]] = []
        while not game.finished() and game.steps < MAX_STEPS:
            state = game.state()
            tried = [action for one_state, action in moves
                     if one_state == state]
            tried += self._blocked_for(state)  # «не могу» этой партии
            action = self.choose(state, tried, explore=explore)
            moves.append((state, action))
            answer = game.act(action)
            if answer.startswith("не могу"):
                blocked = self._blocked.setdefault(state, [])
                if action not in blocked:
                    blocked.append(action)
        won = game.finished()
        self._blocked = {}  # память «не могу» живёт одну партию
        return won, game.score(), moves

    def _blocked_for(self, state: str) -> List[str]:
        """Действия, ответившие «не могу» в состоянии (эта партия)."""
        return list(self._blocked.get(state, []))

    def _forget_bad(self, state: str, action: str) -> None:
        """Убрать действие из отвергнутых: победа сильнее прошлого."""
        bad = self._bad.get(state)
        if bad and action in bad:
            self._bad[state] = [one for one in bad if one != action]

    def _trim_bad(self, state: str) -> None:
        """Потолок отвергнутых в состоянии: все 5 действий отвергнуты —
        список очищается (безвыходное состояние начинается заново)."""
        if len(self._bad.get(state, [])) >= len(world.ACTIONS):
            self._bad[state] = []

    # ---- показ ----

    def lines(self) -> List[str]:
        """Строки «статуса» об игровом опыте: пустой список — тишина.

        Честные числа: партий сыграно, лучший результат, улучшенных
        состояний. Партий не было — пустой список (как пустая
        статистика методов). Этап 102 (сценарий R13 «чему научилась»):
        рядом с числами — вывод игрока из опыта (insights_game.
        lessons — «что ведёт к победе, вывод из N попыток»), чтобы
        «статус» рассказывал о научении, а не только о количестве.
        """
        if self.games == 0:
            return []
        from . import insights_game
        best = "побед ещё не было" if self.best is None \
            else "лучший путь — {} ходов".format(self.best)
        return [
            "Играла в мире-испытателе: {} партий, {}.".format(
                self.games, best),
            "Опыт действия: {} состояний с улучшенными ходами.".format(
                len(self._good)),
        ] + insights_game.lessons(self)[:2]

    # ---- хранение ----

    def _load(self) -> None:
        """Грузит опыт из файла: битый молча отбрасывается.

        Потеря опыта игрока не роняет программу — худшее, что
        случится, учение начнётся заново (прецедент — methodstats).
        """
        import json

        try:
            data = json.loads(files.read_text(self._path) or "{}")
        except (ValueError, OSError, TypeError):
            return
        if not isinstance(data, dict):
            return
        good = data.get("улучшено") or {}
        bad = data.get("отвергнуто") or {}
        games = data.get("партий") or 0
        best = data.get("лучший")
        if isinstance(good, dict):
            self._good = {str(key): str(value) for key, value
                          in list(good.items())[:MAX_STATES]}
        if isinstance(bad, dict):
            self._bad = {}
            for state, actions in bad.items():
                if isinstance(actions, list):
                    self._bad[str(state)] = [str(one) for one in actions][
                        :len(world.ACTIONS) * 2]
        if isinstance(games, int) and not isinstance(games, bool) \
                and games >= 0:
            self.games = games
        if isinstance(best, int) and not isinstance(best, bool) \
                and best > 0:
            self.best = best

    def _save(self) -> None:
        """Сохраняет опыт в файл: неудача не роняет программу."""
        import json

        if self._path is None:
            return
        good = dict(list(self._good.items())[:MAX_STATES])
        bad = {state: actions[:len(world.ACTIONS) * 2]
               for state, actions in self._bad.items()}
        data = {"улучшено": good, "отвергнуто": bad,
                "партий": self.games, "лучший": self.best}
        files.write_text(self._path, json.dumps(
            data, ensure_ascii=False, sort_keys=True))
