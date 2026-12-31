# -*- coding: utf-8 -*-
"""Поток действует в диалоге: реакция человека судит оборот, исход учит модель (этап 514).

ДО ЭТАПА контур действия «действие -> ответ мира -> исход -> учёба» был замкнут
только в мирах (core/streamplay.py, этап 513). В диалоге обучаемая модель лишь
слушала пару «фраза -> ответ учителя» (streammind.learn_turn) и не могла узнать,
что показанный ответ ПЛОХ: человек переспрашивал — и учитель, и модель повторяли
то же самое. Сигнал «прошлый ответ не помог» читал только рукописный склад
(core/outcome.py, этап 233) — для рукописных же ветвей.

ТЕПЕРЬ тот же контур замкнут на живом обороте:

    ОТВЕТ ПОКАЗАН -> ЧЕЛОВЕК РЕАГИРУЕТ -> ИСХОД ОБОРОТА ПИШЕТСЯ В ПОТОК.

Исход — структурный факт диалога, без ключевых слов: следующая реплика человека
ПОВТОРИЛА фразу (те же слова) или ПОПРАВИЛА ответ (судит рукописный распознаватель
отрицания) — «неудачен»; оборот, где учитель сам не ответил («не знаю»), — «неудачен»
какой бы ни была реакция; иначе — «удачен» (разговор пошёл дальше; слабый, но
честный сигнал). Оборот без реакции (прощание, конец встречи) не пишется.

Каждый закрытый оборот ложится в Поток каналом событий (<с>) ДВУМЯ записями:
- ДЕЙСТВИЕ — исход в начале, условием (как «партия победа» у миров):
  «оборот удачен фраза <слова фразы> u<ключ> ответ <слова ответа> <к> реакция <слова реплики> <к>»;
  ключ — crc32 слов фразы, у неудачи «n…»: адрес «фраза в удачном обороте» прямо
  указывает на ответ, после которого человек НЕ переспросил;
- ОЦЕНКА — исход в конце: «фраза <слова> ответ <слова ответа> <к> исход p<ключ пары> удачен <к>»;
  доля «удачен» среди исходов после ключа пары (точная память счёта Потока,
  counter.seen) — оценка пары «фраза + ответ» (value). Ключ — последний токен
  перед словом исхода: у счёта ленивая глубина (узел из нескольких токенов
  рождается лишь при повторении контекста), а контекст из ОДНОГО токена — ключа
  — различает пары уже с первой встречи.

Выбор ответа (voice): показывается ответ учителя, кроме случая, когда
предложение модели при условии «удачен» уверено (правила ученика: конец реплики,
каждое слово выше пола, не вырождено), его оценка не ниже пола и выше оценки
ответа учителя на MARGIN (или ответ учителя ещё никакой реакцией не судим), —
тогда звучит модель. Так после переспроса модель отвечает тем, после которого не
переспрашивали, а учитель (исхода он не слышит) — тем же самым.

Правила честности: исход — только факт повтора или новизны реплики; оценка без
единого судимого оборота — None (модель не судит без опыта); голос модели не
заменяет учителя, если текст тот же; авария модели не рвёт диалог.
Вход — фраза, показанный ответ, следующая реплика; выход — исход, предложение,
оценка, голос, строки «статуса». Кирпичики: pair_key (пара -> ключ),
_head (фраза + исход -> начало записи), StreamTalk.arrive (реплика -> исход),
StreamTalk.shown (оборот -> ждёт реакции), StreamTalk.propose (фраза ->
предложение при условии «удачен»), StreamTalk.value (пара -> оценка),
StreamTalk.voice (фраза, предложение, учитель -> голос или None),
StreamTalk.lines (числа для «статуса»).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import apprentice, streammind
from .streamplay import digest
from ..stream.journal import turns_of
from ..stream.tokens import END_ID, EVENT_ID

GOOD, BAD = "удачен", "неудачен"      # слова исхода оборота в записи Потока
HEAD, PHRASE, ANSWER, REACT, VERDICT = "оборот", "фраза", "ответ", "реакция", "исход"
MARGIN = 0.2          # на сколько оценка предложения модели должна превзойти оценку ответа учителя
JUDGED_MAX = 4000     # потолок памяти «эту пару уже судила реакция» (свежее вытесняет старшее)
REASON = "по исходу оборотов"
NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError, MemoryError)

Proposal = Tuple[List[str], List[float], bool]
Voice = Tuple[str, str, str]


def _norm(text: str) -> str:
    """Нормализованные слова текста через пробел: регистр и знаки не в счёт."""
    return " ".join(apprentice.words(text))


def pair_key(phrase: str, reply: str) -> str:
    """Ключ пары «фраза + ответ» — точный адрес оценки пары в записи Потока."""
    return digest(_norm(phrase) + " | " + _norm(reply), "p")


def _head(phrase: str, outcome: str) -> str:
    """Начало записи действия: условие-исход, фраза и её ключ («u…» у удачи, «n…» у неудачи)."""
    return "{} {} {} {}".format(HEAD, outcome, PHRASE, phrase) + " " + digest(
        _norm(phrase), "u" if outcome == GOOD else "n")


class StreamTalk:
    """Контур действия в диалоге: исходы оборотов — в Поток; предложение, оценка и голос модели."""

    def __init__(self, stream) -> None:
        """stream — Поток (agi/stream/stream.py): словарь, счёт, прогноз и канал событий."""
        self.stream = stream
        self.waiting: Optional[Tuple[str, str, bool]] = None   # (фраза, показанный ответ, был ли без ответа)
        self.judged: Dict[str, bool] = {}    # ключ пары -> судима реакцией человека
        self.good = 0        # оборотов закрыто исходом «удачен»
        self.bad = 0         # оборотов закрыто исходом «неудачен» (человек повторил фразу)
        self.asked = 0       # сколько раз модель спрашивалась об ответе при условии «удачен»
        self.offered = 0     # сколько раз она предложила ответ (хоть неуверенный)
        self.spoke = 0       # сколько раз её предложение стало показанным ответом
        self.reasked = False  # прошлый оборот: УВЕРЕННЫЙ ответ не помог — человек переспросил (зона)

    def arrive(self, phrase: str, corrected: bool = False) -> Optional[str]:
        """Реплика пришла: закрыть ждущий оборот её исходом -> «удачен» / «неудачен» / None.

        Зовётся ДО предложения ответа на эту реплику: повтор известен заранее,
        запись падает в Поток прежде, чем модель предложит ответ на повторную фразу.
        corrected — реплика ПОПРАВИЛА прошлый ответ (судит рукописный распознаватель
        отрицания: учитель исхода, как ветви — учителя ответа).
        """
        waiting, self.waiting = self.waiting, None
        if waiting is None:
            return None
        asked, shown, unanswered = waiting
        repeated = _norm(asked) == _norm(phrase)
        self.reasked = repeated and not unanswered   # уверенный ответ не помог — фраза становится зоной
        outcome = BAD if unanswered or corrected or repeated else GOOD
        try:
            self._note(asked, shown, phrase, outcome)
        except NUMERIC:
            return None
        return outcome

    def shown(self, phrase: str, reply: str, unanswered: bool = False) -> None:
        """Ответ оборота показан человеку: оборот ждёт реакции (пустой ответ не ждёт).

        unanswered — учитель сам не ответил («не знаю»): такой оборот судится
        «неудачен» при любой реакции человека — неответ не помог в любом случае.
        """
        self.waiting = (phrase, reply, unanswered) if apprentice.words(reply) else None

    def propose(self, phrase: str) -> Optional[Proposal]:
        """Предложение модели при условии «оборот удачен»: (слова, вероятности, был конец) / None.

        None — опыта нет или авария модели. Прогноз идёт после «… <ключ> ответ» и
        обрывается концом реплики первой части записи.
        """
        self.asked += 1
        vocab = self.stream.vocab
        ctx = [EVENT_ID] + vocab.encode("{} {}".format(_head(phrase, GOOD), ANSWER))
        limit = self.stream.config.window - 1   # длинная фраза — хвостом (ключ и «ответ» в конце)
        if len(ctx) > limit:
            ctx = [EVENT_ID] + ctx[-(limit - 1):]
        try:
            found = self.stream.forecast(ctx, max_len=streammind.MAX_WORDS)
        except NUMERIC:
            return None
        if not found or not found[0]:
            return None
        self.offered += 1
        return vocab.decode(found[0]), list(found[1]), bool(found[2])

    def value(self, phrase: str, reply: str) -> Optional[float]:
        """Оценка пары «фраза + ответ» (0..1): доля «удачен» среди исходов после её ключа.

        Источник — точная память счёта Потока (counter.seen): сколько раз каждый
        исход шёл после ключа пары (последний токен перед словом исхода). None —
        ни одного судимого оборота (без опыта модель не судит) или у этой пары
        исходов ещё не было.
        """
        if not (self.good or self.bad):
            return None
        vocab, counter = self.stream.vocab, self.stream.counter
        ctx = [EVENT_ID] + vocab.encode("{} {} {} {}".format(PHRASE, phrase, ANSWER, reply)) \
            + [END_ID] + vocab.encode("{} {}".format(VERDICT, pair_key(phrase, reply)))
        try:
            good = counter.seen(ctx, vocab.id_of(GOOD))
            bad = counter.seen(ctx, vocab.id_of(BAD))
        except NUMERIC:
            return None
        total = good + bad
        return good / total if total > 0 else None

    def voice(self, phrase: str, proposal: Optional[Proposal],
              teacher: str) -> Optional[Voice]:
        """Голос модели по исходу: (текст, причина, уверенность) / None.

        Не None — предложение уверено (правила ученика: конец реплики, каждое слово
        выше пола, не вырождено), его оценка не ниже пола, текст отличен от ответа
        учителя, и оценка выше оценки учителя на MARGIN — либо ответ учителя ещё не
        судим никакой реакцией. Счётчик прозвучавших голосов растёт здесь же.
        """
        if proposal is None or not (self.good or self.bad):
            return None
        tokens, probs, ended = proposal
        if not ended or not tokens or not apprentice.plain(tokens) or not apprentice.sure(probs):
            return None
        text = streammind.speak(tokens)
        mine, theirs = self.value(phrase, text), self.value(phrase, teacher)
        if mine is None or mine < streammind.MIN_PROB:
            return None
        if apprentice.words(text) == apprentice.words(teacher):
            return None   # тот же текст — звучит учитель со своей причиной
        if theirs is not None and self.judged.get(pair_key(phrase, teacher)) \
                and mine < theirs + MARGIN:
            return None
        self.spoke += 1
        sure = sum(probs) / len(probs)
        return (text[:1].upper() + text[1:],
                "{} (ответ, после которого не переспрашивали; уверенность {:.0%}; "
                "выучено из опыта — не факт)".format(REASON, sure),
                "скорее уверен" if sure >= streammind.SURE_PROB else "не уверен")

    def replay(self, lines: List[str], skip=frozenset()) -> int:
        """Повторить исходы оборотов прошлых встреч по строкам журнала -> сколько закрыто.

        Читаются строки, чьи исходы ещё не в Потоке (stream.talk_lines): исход каждого
        оборота судит следующая реплика человека той же встречи; последний оборот
        встречи реакции не имеет и не судится. skip — слова-команды (их обороты —
        не речь; тот же набор, что у чтения журнала). Живая встреча пишет исходы сама
        (farewell двигает отметку), поэтому повтор не удваивает записи.
        """
        turns = turns_of(lines[self.stream.talk_lines:], skip)
        for (asked, shown), (reaction, _future) in zip(turns, turns[1:]):
            try:
                self._note(asked, shown, reaction,
                           BAD if _norm(asked) == _norm(reaction) else GOOD)
            except NUMERIC:
                break
        self.stream.talk_lines = len(lines)
        self.stream.dirty = True
        return max(0, len(turns) - 1)

    def lines(self) -> List[str]:
        """Строки «статуса»: пусто, пока ни один оборот не закрыт реакцией человека."""
        if not (self.good or self.bad):
            return []
        share = self.spoke / (self.good + self.bad)
        return ["Поток в диалоге: оборотов судимо {} (удачных {}, неудачных {}); "
                "ответов предложено {} из {}, прозвучало {} ({:.0%} судимых).".format(
                    self.good + self.bad, self.good, self.bad,
                    self.offered, self.asked, self.spoke, share)]

    def _note(self, asked: str, shown: str, reaction: str, outcome: str) -> None:
        """Записать закрытый оборот в Поток двумя записями (действие и оценка); счёт исходов."""
        self.stream.event_parts([
            "{} {} {}".format(_head(asked, outcome), ANSWER, shown),
            "{} {}".format(REACT, reaction)])
        self.stream.event_parts([
            "{} {} {} {}".format(PHRASE, asked, ANSWER, shown),
            "{} {} {}".format(VERDICT, pair_key(asked, shown), outcome)])
        if outcome == GOOD:
            self.good += 1
        else:
            self.bad += 1
        self.judged[pair_key(asked, shown)] = True
        if len(self.judged) > JUDGED_MAX:
            del self.judged[next(iter(self.judged))]
