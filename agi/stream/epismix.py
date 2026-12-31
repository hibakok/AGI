# -*- coding: utf-8 -*-
"""Шов эпизодов в Поток: оборот диалога -> быстрая память предложений.

Фасад Stream наследует эти методы. Состояние: episodes (память,
episodes.py) и matcher (сходство слов, stems.py) — он привязан к словарю
и пересоздаётся при чтении словаря с диска.

Кирпичики: _episodes_init (создать память), _remember_episodes (реплика
человека и ответ программы -> эпизоды), _episodes_json/_episodes_load
(память <-> данные файла), _episodes_line (строка «статуса»).
"""
from __future__ import annotations

from .episodes import AGENT, USER, Episodes
from .frames import Frames
from .stems import Matcher


class EpisMix:
    """Примесь фасада: всё, что соединяет эпизоды с оборотом диалога."""

    def _episodes_init(self) -> None:
        """Создать пустую память и сверку слов по текущему словарю.

        question_word — словарь вопросных слов ядра (этап 483; шов ставит
        agi/core/state.py): по нему предложение без «?» узнаётся вопросом.
        """
        self.episodes = Episodes()
        self.matcher = Matcher(self.vocab)
        self.question_word = None
        self.link_words = None       # врождённые слова-связки ядра («это», «—»), этап 483

    def _remember_episodes(self, user_text: str, agent_text: str) -> None:
        """Услышать оборот памятью эпизодов: реплика человека и ответ программы."""
        self.episodes.hear(user_text, USER, self.vocab, self.matcher, self.question_word)
        self.episodes.hear(agent_text, AGENT, self.vocab, self.matcher)
        self._bind_hear(user_text, USER)     # этап 519: тот же оборот слышат связи (bindmix.py)
        self._bind_hear(agent_text, AGENT)

    def _episodes_json(self) -> dict:
        """Память как данные файла stream.json: эпизоды и рамки."""
        return {"episodes": self.episodes.to_json(), "frames": self.episodes.frames.to_json(),
                "tally": self.episodes.tally_json()}

    def _episodes_load(self, data: dict) -> None:
        """Прочитать память из данных файла; сверка слов — по прочитанному словарю."""
        stored = data.get("memory", {})
        self.episodes = Episodes.from_json(stored.get("episodes", []), self.vocab)
        self.episodes.frames = Frames.from_json(stored.get("frames", []))
        if "tally" in stored:   # файлы до этапа 483 без счёта: слова вопросов выучиваются заново
            self.episodes.load_tally(stored["tally"])
        self.matcher = Matcher(self.vocab)

    def _episodes_line(self) -> str:
        """Строка состояния: сколько предложений помнит быстрая память."""
        return "эпизодов: {}".format(len(self.episodes))
