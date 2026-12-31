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

# Потолок памяти «не могу» между партиями (для миров с марковским состоянием, этап 515).
BLOCKED_MAX = 2000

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
        self.adviser = None           # советник-Поток (core/streamplay.py, этап 513): предлагает ход первым и учится на исходе
        self.world_name = "поляна"     # мир последней партии — записывается в Поток
        self.actions = world.ACTIONS   # ходы мира (этап 515: мир с соперником приносит свои)
        self.last_answers: List[str] = []   # ответы мира на ходы последней сыгранной партии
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

    def choose(self, state: str, tried: List[str]) -> str:
        """Действие игрока в состоянии: что сделать.

        Порядок честен: улучшенное действие прошлого опыта —
        повторить (что вело к победе, то и вести должно); иначе —
        первое ещё не пробованное здесь действие (порядок world.
        ACTIONS); всё отвергнуто — снова первое (безвыходное
        состояние не должно остановить партию).
        """
        if self.adviser is not None:   # этап 513: обучаемая модель предлагает ход первой
            move = self.adviser.move(state, tried, self.actions)
            if move is not None:
                return move
        good = self._good.get(state)
        if good is not None and good not in tried:
            return good
        for action in self.actions:
            if action not in tried and not self._is_bad(state, action):
                return action
        for action in self.actions:
            if action not in tried:
                return action
        return self.actions[0]

    def _deviation(self, state: str, tried: List[str]) -> Optional[str]:
        """Уклонение разведки от лучшего пути: первое непробованное альтернативное действие / None (этап 105).

        Любопытство ОТ ЛУЧШЕГО ПУТИ: разведка идёт по улучшенному
        опыту и уклоняется ОДИН раз за партию — на первое действие,
        которое ещё никогда не пробовалось в этом состоянии (счётчик
        _tries). Так разведка не блуждает от старта (замер этапа 104:
        блуждающая разведка за 180 партий не собрала ни одной пары
        предметов), а честно проверяет каждое направление НАДЁЖНОГО
        пути — многодетальные находки (ягода ДО ключа) досягаемы.
        Уклонение — не отвержение: счётчик растёт, но _bad не трогается
        (проигрыш разведки никого не винит — note_game). None —
        состояние без улучшенного хода (путь не заведён) или все
        альтернативы уже пробованы (сметаны — партия играет по опыту).
        """
        good = self._good.get(state)
        if good is None:
            return None  # уклоняться не от чего: путь не заведён
        counts = self._tries.setdefault(state, {})
        for action in self.actions:
            if action in tried or action == good:
                continue
            if self._is_bad(state, action):
                continue
            if counts.get(action, 0) == 0:
                counts[action] = 1
                return action
        return None

    def _has_other(self, state: str, good: str) -> bool:
        """Есть ли в состоянии действие, кроме улучшенного и отвергнутых."""
        for action in self.actions:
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
        if self.adviser is not None:   # этап 513: исход партии — в Поток
            answers = self.last_answers if len(self.last_answers) == len(moves) else None
            self.adviser.note(moves, won, score, answers, self.world_name)
            self.last_answers = []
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

    def play_game(self, explore: bool = False,
                  layout: Optional["world.Layout"] = None, game=None
                  ) -> Tuple[bool, int, List[Tuple[str, str]]]:
        """Сыграть партию целиком: (победа, ходов, опыт партии).

        Кирпичик серии: мир создаётся здесь, каждый ход — выбор
        (choose) и действие (world.act), потолок MAX_STEPS честно
        останавливает блуждание. Опыт — пары «состояние -> действие»:
        записи того же единого вида, что и факты диалога.
        explore=True — партия-разведка: любопытство ОТ ЛУЧШЕГО ПУТИ
        (этап 105): партия идёт по улучшенному опыту и уклоняется
        ОДИН раз (_deviation — первое непробованное направление
        на пути), дальше играет по опыту: находки рядом с надёжным
        путём досягаемы, разведка не блуждает от старта.
        Этап 107 (перенос в другие миры): layout — устройство мира
        (None — «поляна»); игрок играет в любой мир теми же
        кирпичиками — опыт различает миры сам (состояния говорят
        на языке свойств своего мира).

        Внутрипартийная память честна: действие, на которое мир
        ответил «не могу» (край, пусто), в этом же состоянии больше
        не пробуется В ЭТОЙ партии — ходы не тратятся на стук
        в край раз за разом (опыт между партиями не пишется: «не
        могу» — свойство состояния, а не вина действия).
        """
        game = game() if game is not None else world.World(layout=layout)   # этап 515: фабрика иного мира
        self.actions = tuple(game.actions()) if hasattr(game, "actions") else world.ACTIONS
        moves: List[Tuple[str, str]] = []
        answers: List[str] = []   # ответы мира — для записи партии в Поток (этап 513)
        deviated = False  # уклонение разведки — одно на партию
        while not game.finished() and len(moves) < MAX_STEPS:
            state = game.state()
            tried = [action for one_state, action in moves
                     if one_state == state]
            tried += self._blocked_for(state)  # «не могу» этой партии
            action = None
            if explore and not deviated:
                action = self._deviation(state, tried)
                if action is not None:
                    deviated = True
            if action is None:
                action = self.choose(state, tried)
            moves.append((state, action))
            answer = game.act(action)
            answers.append(answer)
            if answer.startswith("не могу"):
                blocked = self._blocked.setdefault(state, [])
                if action not in blocked:
                    blocked.append(action)
        won = game.won() if hasattr(game, "won") else game.finished()   # этап 515: ничья — не поражение
        if not getattr(game, "stable", False) or len(self._blocked) > BLOCKED_MAX:
            self._blocked = {}  # память «не могу» живёт одну партию (у миров со скрытым в состоянии содержимым — так и должно быть); этап 515: мир с марковским состоянием (stable) хранит её между партиями, потолок BLOCKED_MAX
        self.last_answers = answers
        self.world_name = game.layout.name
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
        if len(self._bad.get(state, [])) >= len(self.actions):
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
        Этап 104 (ступень R14): последней строкой — кандидат-концепция,
        если закономерность мира нашлась в опыте (concepts.
        candidate_line — «мой вывод из игры, проверяю ещё»).
        """
        if self.games == 0:
            return []
        from . import insights_game
        best = "побед ещё не было" if self.best is None \
            else "лучший путь — {} ходов".format(self.best)
        lines = [
            "Играла в мире-испытателе: {} партий, {}.".format(
                self.games, best),
            "Опыт действия: {} состояний с улучшенными ходами.".format(
                len(self._good)),
        ] + insights_game.lessons(self)[:2]
        if self.adviser is not None:   # этап 513: честное число ходов обучаемой модели
            lines.extend(self.adviser.lines())
        from . import concepts

        concept = concepts.candidate_line(self)
        if concept:
            lines.append(concept)
        return lines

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
                        :len(self.actions) * 2]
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
        bad = {state: actions[:len(self.actions) * 2]
               for state, actions in self._bad.items()}
        data = {"улучшено": good, "отвергнуто": bad,
                "партий": self.games, "лучший": self.best}
        files.write_text(self._path, json.dumps(
            data, ensure_ascii=False, sort_keys=True))
