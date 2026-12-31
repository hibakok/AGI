# -*- coding: utf-8 -*-
"""Память разговора Потока (этап 517): последние обороты диалога — контекст голоса модели.

ДО ЭТАПА каждый голос обучаемой модели (ученик и Башня — apprentice.propose /
tower_propose, ветвь «по предсказанию потока» — streammind.reply) строил контекст
ОДНОЙ фразой: Stream.context возвращал «<п> фраза <к> <а>». Во «сне» та же модель
учится на окнах, которые тянутся через несколько оборотов («<п> A <к> <а> B <к>
<п> A' <к> <а> …»), то есть учится «ответ по разговору», а в момент ответа видит
лишь «ответ по фразе» — на каждом обороте модель амнезируется. Уточнение («а собаку?»),
местоимение и тема разговора оставались работой рукописных ветвей, и ум диалога
оставался рукописным.

ТЕПЕРЬ Поток помнит разговор: TalkMemory хранит номера токенов последних оборотов
ровно в том виде, в каком их написал Stream.turn (продолжение обучающего потока, а не
новый формат), а Stream.context ставит их ПЕРЕД фразей и обрезает слева до окна
(остаётся хвост). Все голоса текстового канала зовут context — память приходит им
одной правкой. Канал событий (исходы оборотов, этап 514) не тронут: там память —
ключ пары.

Границы (честно): счёт имеет порядок 6 — для фразы длиннее трёх слов его контекст
занят словами фразы и маркерами, поэтому память видна счёту только на коротких фразах
(уточнения, местоимения — ровно там, где она и нужна); нейронные взгляды (Башня —
окно cfg.ctx, Внимание — 64) видят память целиком.

Кирпичики (вход → выход → функция):
- TalkMemory(limit) → память; limit — потолок токенов (окно Потока − 1);
- TalkMemory.add(номера оборота) → ничего; запомнить оборот (старейшее вытесняется);
- TalkMemory.context(хвост) → номера; память + хвост (фраза с маркерами) длиной
  не больше limit; конец хвоста (маркеры ответа) не режется никогда;
- turn_ids(словарь, фраза, ответ) → номера; оборот в виде потока учёбы — единственный
  источник формы оборота для Stream.turn, Stream.school и памяти;
- restore(Поток, строки журнала, услышано строк, skip) → сколько оборотов вспомнено;
  память прошлой встречи из УЖЕ услышанных строк журнала — без повторной учёбы.
"""
from __future__ import annotations

from typing import List, Optional

from .tokens import AGENT_ID, END_ID, EVENT_ID, USER_ID

TURNS_LINES = 24   # сколько последних строк журнала вспоминать при старте (12 оборотов)


class TalkMemory:
    """Память разговора: номера токенов последних оборотов (потолок — окно Потока)."""

    def __init__(self, limit: int) -> None:
        """limit — сколько токенов помнить (окно Потока − 1: остаётся место фразе)."""
        self.limit = limit
        self.ids: List[int] = []
        self.asked = 0        # живая мера: сколько предложений модели построено с памятью
        self.changed = 0      # из них скольких память изменила первое слово (против одного шага смеси без памяти)
        self.sensed = 0        # записей данных чувств (картинки, звуки), услышанных Потоком (этап 518)

    def note(self, changed: bool) -> None:
        """Живая мера: предложение с памятью учтено; changed — оно отличается от порождения без памяти."""
        self.asked += 1
        self.changed += int(changed)

    def line(self) -> str:
        """Строка «статуса» о памяти (пусто — предложений с памятью ещё не было)."""
        parts = []
        if self.asked:
            parts.append("память разговора изменила {} из {} предложений".format(self.changed, self.asked))
        if self.sensed:
            parts.append("данных чувств услышано {}".format(self.sensed))
        return "; ".join(parts)

    def add(self, ids: List[int]) -> None:
        """Запомнить оборот: номера в виде потока учёбы; старейшее вытесняется."""
        if len(ids) >= self.limit:
            self.ids = list(ids)[-self.limit:]
        else:
            self.ids = (self.ids + list(ids))[-self.limit:]

    def context(self, tail: List[int], limit: Optional[int] = None) -> List[int]:
        """Контекст ответа: память + tail (фраза с маркерами), не длиннее limit (по умолчанию — потолок памяти).

        tail длиннее предела — его хвост (маркеры ответа в конце сохраняются).
        """
        limit = self.limit if limit is None else limit
        if len(tail) >= limit:
            return list(tail)[-limit:]
        return (self.ids + list(tail))[-limit:]


def turn_ids(vocab, user_text: str, agent_text: str) -> List[int]:
    """Номера оборота в виде потока учёбы: <п> фраза <к> <а> ответ <к>."""
    return [USER_ID] + vocab.encode(user_text) + [END_ID, AGENT_ID] \
        + vocab.encode(agent_text) + [END_ID]


def alone(vocab, text: str) -> List[int]:
    """Номера контекста одной фразы без памяти (как до этапа 517) — контроль живой меры."""
    return [USER_ID] + vocab.encode(text) + [END_ID, AGENT_ID]


def picture_ids(vocab, words: List[str]) -> List[int]:
    """Номера записи картинки в памяти разговора: <с> слова пикселей <к> (этап 518)."""
    return [EVENT_ID] + vocab.encode(" ".join(words)) + [END_ID]


def restore(stream, lines: List[str], heard: int, skip=frozenset()) -> int:
    """Память разговора из строк журнала, которые Поток уже слышал (без учёбы).

    lines — строки журнала встреч, heard — сколько из них уже перечитано в Поток
    (Stream.heard_lines): вспоминаются только они, новые строки придут в память
    обычным путём (Stream.turn при консолидации). skip — слова-команды (их обороты —
    не речь). Возвращает число вспомненных оборотов.
    """
    from .journal import turns_of   # поздний импорт: stream.py импортирует этот модуль

    start = max(0, min(heard, len(lines)) - TURNS_LINES)
    turns = turns_of(lines[start:heard], skip)
    for asked, shown in turns:
        stream.talk.add(turn_ids(stream.vocab, asked, shown))
    return len(turns)
