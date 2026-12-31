# -*- coding: utf-8 -*-
"""Примесь фасада Stream: связи слышат тот же опыт, что эпизоды.

Оборот диалога режется на предложения тем же делителем, что память эпизодов
(Episodes.sentences): вопрос ждёт научения (утверждение человека сразу после
него), утверждение рождает пары. Ответ программы длиннее AGENT_LIMIT слов и
предложение в кавычках (эхо чужих слов) знанием не становятся — правило эпизодов.
Файл или книга приходят уже номерами токенов (их кодирует Stream.text) и
режутся на предложения по точке, «!» и «?».

Кирпичики: _bind_init (создать память), _bind_hear (текст оборота + кто сказал),
_bind_feed (номера файла -> предложения), _bind_save / _bind_load (файл данных),
_bind_line (строка «статуса»).
"""
from __future__ import annotations

from typing import List

from . import bindstore
from .bindrows import load_rows, rows_of
from .bindings import Bindings
from .episodes import AGENT, AGENT_LIMIT, BOUNDARIES, MIN_WORDS, QUOTES, USER
from .tokens import RESERVED


class BindMix:
    """Связи в фасаде Потока: быстрая память «слова, сказанные вместе»."""

    def _bind_init(self) -> None:
        self.bindings = Bindings()
        self._bind_mark = 0     # touched памяти на момент последней записи

    def _bind_skip(self) -> None:
        """Вопросные слова ядра — не знание (словарь ядро ставит само)."""
        self.bindings.skip = frozenset(self.question_word or ())

    def _bind_hear(self, text: str, source: int) -> None:
        """Оборот услышан связями: предложения текста (фраза человека, ответ программы)."""
        if not text:
            return
        self._bind_skip()
        for ids, asked, quoted in self._sentence_pairs(text):
            if quoted or (source == AGENT and len(ids) > AGENT_LIMIT):
                continue
            self.bindings.hear(self.vocab.decode(ids), asked, close=True)

    def _sentence_pairs(self, text: str):
        """Предложения текста делителем эпизодов: [(номера, вопрос ли, в кавычках ли)]."""
        from .episodes import Episodes   # импорт здесь: episodes не знает про примесь

        return Episodes.sentences(text, self.vocab, self.question_word)

    def _bind_feed(self, ids: List[int]) -> None:
        """Файл или книга услышана связями: номера уже закодированы — резать по границам предложений."""
        self._bind_skip()
        current: List[str] = []
        for word in self.vocab.decode(ids):
            if word in BOUNDARIES:
                if len(current) >= MIN_WORDS:
                    self.bindings.hear(current, word == "?")
                current = []
            elif word not in QUOTES and word not in RESERVED:
                current.append(word)
        if len(current) >= MIN_WORDS:
            self.bindings.hear(current, False)
        self.bindings.forget_question()

    def _bind_save(self) -> None:
        """Записать память в файл данных, если она менялась с прошлой записи."""
        if self.folder is None or self.bindings.touched == self._bind_mark:
            return
        bindstore.save(self.folder, rows_of(self.bindings))
        self._bind_mark = self.bindings.touched

    def _bind_load(self) -> None:
        """Прочитать память из файла данных (нет файла или чужой формат — пустая)."""
        data = bindstore.load(self.folder)
        if data is not None:
            load_rows(self.bindings, data)
        self._bind_mark = self.bindings.touched

    def _bind_line(self) -> str:
        """Строка «статуса» памяти связей."""
        return self.bindings.line()
