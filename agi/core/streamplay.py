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

from . import outcomejudge
from ..stream.tokens import EVENT_ID
from ..worlds import world

WON, LOST = "победа", "проигрыш"     # слова исхода в записи партии
ASK, STEP, REPLY = "действие", "состояние", "ответ"   # слова-разделители записи
HEAD = "ход"          # этап 516: запись шага с исходом — «ход состояние … действие … <к> исход p<ключ> исход …»
DEPTH = 1             # судья миров читает узел из одного ключа пары «состояние + действие»
ALT_MAX, ALT_SHARE = 4, 0.3   # этап 516: кандидаты хода — до ALT_MAX действий с долей массы >= ALT_SHARE от лучшего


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


def step_tail(state: str, action: str) -> str:
    """Вторая часть записи шага: «исход p<ключ пары>» — ключ пары «состояние + действие»
    стоит последним токеном перед словом исхода, узел глубины 1 различает пары с первой
    записи и хранит все их исходы (то же правило ключа, что у оценки оборота, этап 514).
    """
    return "{} {}".format(outcomejudge.OUTCOME, digest(state + " | " + action, "p"))


def step_head(state: str, action: str) -> str:
    """Первая часть записи шага: «ход состояние <слова> действие <слово>»."""
    return "{} {} {} {} {}".format(HEAD, STEP, state, ASK, action)


class StreamPlay:
    """Советник игрока: ход от обучаемой модели и запись партий в Поток."""

    def __init__(self, stream) -> None:
        """stream — Поток (agi/stream/stream.py): его словарь, прогноз и канал событий."""
        self.stream = stream
        self.asked = 0     # сколько раз модель спрашивалась о ходе
        self.spoke = 0     # сколько ходов предложила модель (принято игроком)
        self.games = 0     # партий записано в Поток
        self.weighed = 0   # этап 516: ходов оценено судьёй исхода (выбор из кандидатов)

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
        allowed = tuple(actions or world.ACTIONS)
        picked = self._weighed(state, tried, allowed, won)   # этап 516: выбор из кандидатов судьёй исхода
        if picked is not None:
            self.spoke += 1
            return picked
        forecast = self.stream.forecast(self._context(state, won), max_len=1)
        if not forecast or not forecast[0]:
            return None
        word = self.stream.vocab.word_of(forecast[0][0])
        if word in allowed and word not in tried:   # этап 515: ходы — от мира
            self.spoke += 1
            return word
        return None

    def _weighed(self, state: str, tried: Sequence[str], allowed: tuple, won: bool):
        """Ход по судье исхода (этап 516): лучшее из допустимых действий-кандидатов или None.

        Кандидаты — действия мира среди первых слов прогноза (step_scores, до
        ALT_MAX с долей массы >= ALT_SHARE от лучшего), не в запретах игрока.
        Каждого оценивает судья исхода (outcomejudge.verdict: запись «ход
        состояние … действие … <к> исход p<ключ пары>» -> доля побед) — только если счёт
        знает именно ЭТУ пару «состояние + действие» (ключ пары — последний
        токен перед исходом: одно действие без состояния совета не даёт — доски
        различны, урок проверки 515); при won=False победа
        заменяется поражением (условие исхода — как у жадного хода). None — ни один
        кандидат не оценён или среди оценённых нет исхода нужного вида (опыт одних
        проигрышей ничего не советует) — тогда ходит прежнее жадное правило.
        """
        try:
            scores = self.stream.step_scores(self._context(state, won))
        except outcomejudge.NUMERIC:
            return None
        vocab = self.stream.vocab
        ranked = sorted(scores.items(), key=lambda item: -item[1])
        top = ranked[0][1] if ranked else 0.0
        head = step_head(state, "")
        best, taken = None, 0
        for sym, prob in ranked:
            word = vocab.word_of(sym)
            if word is None or word not in allowed or word in tried or prob < ALT_SHARE * top:
                continue
            taken += 1
            value = outcomejudge.verdict(self.stream, outcomejudge.record(
                self.stream, head + word, step_tail(state, word)), WON, LOST, depth=DEPTH)
            if value is None:
                continue
            self.weighed += 1
            score = value if won else 1.0 - value
            if score > 0.0 and (best is None or score > best[0]):
                best = (score, word)
            if taken >= ALT_MAX:
                break
        return None if best is None else best[1]

    def note(self, moves: Sequence[Tuple[str, str]], won: bool, score: int,
             answers: Optional[Sequence[str]] = None,
             name: str = "поляна") -> None:
        """Записать сыгранную партию в Поток (канал событий): исход, ходы, ответы мира."""
        self.games += 1
        self.stream.event(game_text(name, moves, answers, won, score))
        for state, action in moves:   # этап 516: каждый шаг — с исходом партии; ключ состояния — без исхода
            self.stream.event_parts([
                step_head(state, action),
                "{} {}".format(step_tail(state, action), WON if won else LOST)])

    def lines(self) -> List[str]:
        """Строки «статуса»: пусто, пока модель не предложила ни одного хода."""
        if not self.spoke:
            return []
        return ["Поток в игре: ходов предложено {} из {} вопросов, оценено судьёй исхода {}, "
                "партий записано в поток: {}.".format(self.spoke, self.asked, self.weighed, self.games)]

    def _context(self, state: str, won: bool) -> List[int]:
        """Номера контекста для прогноза хода: событие, исход, состояние, ключ, «действие»."""
        vocab = self.stream.vocab
        return ([EVENT_ID] + vocab.encode("партия " + (WON if won else LOST))
                + vocab.encode("{} {}".format(STEP, state))
                + vocab.encode(key(state, won))
                + vocab.encode(ASK))
