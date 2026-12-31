# -*- coding: utf-8 -*-
"""Поток играет: обучаемая модель выбирает ходы мира и учится на исходе (этап 513).

До этапа 513 обучаемая модель (Поток) только предсказывала текст: в мирах играла
рукописная таблица игрока (worlds/player.py — «состояние -> хорошее действие»).
Здесь впервые замкнут контур АГЕНТА:

    МОДЕЛЬ ДЕЙСТВУЕТ -> МИР ОТВЕЧАЕТ -> ИСХОД ПАРТИИ УЧИТ МОДЕЛЬ.

Партия — текст в едином потоке опыта (канал событий <с>), тот же поток, что и диалог:

    «партия поляна победа ходов 8 состояние … действие вперёд ответ шаг
     состояние … действие возьми ответ поднял ключ, открылся лаз … конец»

Ход: модель прогнозирует слово-действие после «… состояние … действие», а контекст
начинается словами «партия победа» — модель выбирает ход так, будто партия будет
выиграна (та же мысль, что у «Decision Transformer»: исход — условие в начале
записи). Проигранные партии тоже пишутся в поток — они учат модель ОТВЕТАМ мира
(что бывает после какого хода), а в выбор хода не мешают: адрес состояния несёт
исход — ключ «w…» у побед, «l…» у проигрышей (key). Модель молчит (опыта нет или
вероятность ниже пола Потока) — None, и ход делает рукописный игрок.

Правила честности:
- модель не знает правил мира: она видит только строку состояния, своё действие и
  строку ответа мира — как игрок;
- знание хода рождается из ИСХОДА партии, а не из подсказки: пока партии не выиграны,
  условие «победа» ни к чему не ведёт (отрицательный контроль — stage513_check);
- числа честны: сколько раз модель спрашивалась, сколько ходов предложила, сколько
  партий записано в поток — строка «статуса».

Вход — строка состояния мира (world.World.state), список запретов; выход — действие
(world.ACTIONS) или None. Функция — совет хока и запись партии в Поток.
Кирпичики: key (состояние и исход -> слово-ключ), step_text (ход -> текст),
game_text (партия -> текст), StreamPlay.move (состояние -> действие или None),
StreamPlay.note (партия -> Поток), StreamPlay.lines (числа для «статуса»).
"""
from __future__ import annotations

import zlib
from typing import List, Optional, Sequence, Tuple

from ..stream.tokens import EVENT_ID
from ..worlds import world

WON, LOST = "победа", "проигрыш"     # слова исхода в записи партии
ASK, STEP, REPLY = "действие", "состояние", "ответ"   # слова-разделители записи


def digest(text: str, prefix: str) -> str:
    """Слово-ключ текста: префикс и восемь знаков crc32 — точный адрес внутри записи Потока."""
    return "{}{:08x}".format(prefix, zlib.crc32(text.encode("utf-8")) & 0xFFFFFFFF)


def key(state: str, won: bool) -> str:
    """Слово-ключ состояния с исходом: «w1a2b3c4d» у победы, «l…» у проигрыша.

    Ключ — точный адрес «такое состояние в выигранной партии»: счёт Потока
    (n-граммы) различает состояния по последним словам записи, а ключ ставится
    последним перед словом «действие» — потому одно слово адресует весь взгляд.
    Слова состояния остаются рядом: нейронные взгляды читают их и переносят
    опыт на похожие состояния (ключ этому не мешает).
    """
    return digest(state, "w" if won else "l")


def step_text(state: str, action: str, answer: Optional[str],
              won: bool) -> str:
    """Один ход текстом записи: состояние, ключ, действие, ответ мира."""
    text = "{} {} {} {} {}".format(STEP, state, key(state, won), ASK, action)
    return text + (" {} {}".format(REPLY, answer) if answer else "")


def game_text(name: str, moves: Sequence[Tuple[str, str]],
              answers: Optional[Sequence[str]], won: bool, score: int) -> str:
    """Партия текстом потока: исход, число ходов, ходы, конец."""
    parts = []
    for index, (state, action) in enumerate(moves):
        answer = answers[index] if answers is not None and index < len(answers) else None
        parts.append(step_text(state, action, answer, won))
    return "партия {} {} ходов {} {} конец".format(
        name, WON if won else LOST, score, " ; ".join(parts))


class StreamPlay:
    """Советник игрока: ход от обучаемой модели и запись партий в Поток."""

    def __init__(self, stream) -> None:
        """stream — Поток (agi/stream/stream.py): его словарь, прогноз и канал событий."""
        self.stream = stream
        self.asked = 0     # сколько раз модель спрашивалась о ходе
        self.spoke = 0     # сколько ходов предложила модель (принято игроком)
        self.games = 0     # партий записано в Поток

    def move(self, state: str, tried: Sequence[str],
             actions: Optional[Sequence[str]] = None, won: bool = True) -> Optional[str]:
        """Ход модели в состоянии: слово-действие или None (модель молчит).

        won — условие исхода: True — «партия будет выиграна» (обычный ход); False —
        «проиграна» — так проверка убеждается, что выбор идёт от исхода.

        Контекст — канал событий, условие «партия победа», состояние и его ключ,
        слово «действие»; Поток прогнозирует следующее слово. Принимается только
        слово-действие мира, не входящее в запреты игрока (уже пробованное здесь
        или ответившее «не могу»). Иначе None — ход делает рукописный игрок.
        """
        self.asked += 1
        forecast = self.stream.forecast(self._context(state, won), max_len=1)
        if not forecast or not forecast[0]:
            return None
        word = self.stream.vocab.word_of(forecast[0][0])
        if word in tuple(actions or world.ACTIONS) and word not in tried:   # этап 515: ходы — от мира
            self.spoke += 1
            return word
        return None

    def note(self, moves: Sequence[Tuple[str, str]], won: bool, score: int,
             answers: Optional[Sequence[str]] = None,
             name: str = "поляна") -> None:
        """Записать сыгранную партию в Поток (канал событий): исход, ходы, ответы мира."""
        self.games += 1
        self.stream.event(game_text(name, moves, answers, won, score))

    def lines(self) -> List[str]:
        """Строки «статуса»: пусто, пока модель не предложила ни одного хода."""
        if not self.spoke:
            return []
        return ["Поток в игре: ходов предложено {} из {} вопросов, партий записано в поток: {}.".format(
            self.spoke, self.asked, self.games)]

    def _context(self, state: str, won: bool) -> List[int]:
        """Номера контекста для прогноза хода: событие, исход, состояние, ключ, «действие»."""
        vocab = self.stream.vocab
        return ([EVENT_ID] + vocab.encode("партия " + (WON if won else LOST))
                + vocab.encode("{} {}".format(STEP, state))
                + vocab.encode(key(state, won))
                + vocab.encode(ASK))
