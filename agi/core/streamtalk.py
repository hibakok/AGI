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

Этап 516 — ОБДУМЫВАНИЕ: предложение не одно — жадное продолжение и до ALT_MAX
альтернатив (alternatives) оцениваются судьёй исхода, который ОБОБЩАЕТ
(core/outcomejudge.py): пара без судимого повтора оценивается по хвосту ответа
в исходах других фраз (безключевая запись исхода). Лучший по оценке уверенный
вариант звучит; учитель звучит, если он оценён выше (MARGIN) или текст тот же.

Правила честности: исход — только факт повтора или новизны реплики; оценка без
единого судимого оборота — None (модель не судит без опыта); голос модели не
заменяет учителя, если текст тот же; авария модели не рвёт диалог.
Вход — фраза, показанный ответ, следующая реплика; выход — исход, предложение,
оценка, голос, строки «статуса». Кирпичики: pair_key (пара -> ключ),
_head (фраза + исход -> начало записи), StreamTalk.arrive (реплика -> исход),
StreamTalk.shown (оборот -> ждёт реакции), StreamTalk.propose (фраза ->
предложение при условии «удачен»), StreamTalk.value (пара -> оценка),
StreamTalk.voice (фраза, предложение, учитель -> голос или None),
StreamTalk._ask (фраза -> номера контекста предложения), StreamTalk.alternatives
(фраза, жадкий текст -> [(альтернатива, число заданных слов)]), StreamTalk._deliberate
(фраза, предложение -> лучшее по оценке),
(фраза -> альтернативные продолжения), StreamTalk.lines (числа для «статуса»).

Этап 521 — ПОЛИТИКА ГОЛОСА (agi/core/voicepolicy.py): кто отвечает — учитель или
обучаемая модель — решает не запрет «говори лишь при доказанном превосходстве», а
оценка обучения с подкреплением (agi/stream/bandit.py): у трёх рук («учитель», «по
исходу», «башня») считаются попытки и удачи; оценка голоса = среднее пары (точная
оценка исходов или сглаженная доля удач руки) + бонус руки за редкость попытки.
Кандидат ученика допускается лишь при доказательствах: пара «фраза + ответ» судима
исходами ТОЧНО, либо ответ учителя на этой фразе судим неудачей ниже его обычной
доли удач (терять нечего); незнакомый ответ на незнакомой фразе не звучит (урок
золота: счёт без опыта пары откатывается на короткий контекст и чужой ответ
получает высокую уверенность). Награда руки — исход оборота, в котором она звучала
(arm в shown/arrive/_note); повтор журнала прошлых встреч рук не знает — в бандит
не пишется. Числа рук живут между встречами (store/restore, файл stream.voice.json).
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional, Tuple

from . import apprentice, outcomejudge, streammind
from .streamplay import digest
from ..stream.bandit import Bandit
from ..stream.journal import turns_of
from ..stream.tokens import END_ID, EVENT_ID

GOOD, BAD = "удачен", "неудачен"      # слова исхода оборота в записи Потока
HEAD, PHRASE, ANSWER, REACT, VERDICT = "оборот", "фраза", "ответ", "реакция", "исход"
MARGIN = 0.2          # на сколько оценка предложения модели должна превзойти оценку ответа учителя
ALT_MAX, ALT_SHARE = 4, 0.25  # этап 516: обдумывание — до ALT_MAX альтернатив с долей массы >= ALT_SHARE от лучшей
ALT_DEPTH = 2          # на какой глубине жадного пути ищутся альтернативы (первое и второе слово)
JUDGED_MAX = 4000     # потолок памяти «эту пару уже судила реакция» (свежее вытесняет старшее)
REASON = "по исходу оборотов"
ARM_TEACHER, ARM_OUTCOME, ARM_TOWER = 0, 1, 2   # этап 521: руки политики голоса — кто звучал в обороте
ARMS = ("учитель", "по исходу", "башня")       # их имена (первая в списке выигрывает ничьи — учитель)
VOICE_FILE = "stream.voice.json"               # файл чисел рук между встречами
NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError, MemoryError)

Proposal = Tuple[List[str], List[float], bool]
Voice = Tuple[str, str, str]


def _norm(text: str) -> str:
    """Нормализованные слова текста через пробел: регистр и знаки не в счёт."""
    return " ".join(apprentice.words(text))


def pair_key(phrase: str, reply: str) -> str:
    """Ключ пары «фраза + ответ» — точный адрес оценки пары в записи Потока."""
    return digest(_norm(phrase) + " | " + _norm(reply), "p")


def _rate(arms, group) -> str:
    """Доля удач группы рук (одной или двух) строкой «NN %» или «—» без проб — мера развития модели."""
    tries = sum(arms.tries[arm] for arm in group)
    return "{:.0%}".format(sum(arms.wins[arm] for arm in group) / tries) if tries else "—"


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
        self.alt_made = 0     # этап 516: альтернативных продолжений рождено обдумыванием
        self.alt_valued = 0   # из них судья исхода оценил
        self.arms = Bandit(ARMS)   # этап 521: политика голоса — попытки и удачи рук («учитель», «по исходу», «башня»)
        self.arm = ARM_TEACHER      # рука, которая звучит в обороте, что собирается (меняют голоса; умолчание — учитель)
        self.brain = None           # этап 550: склад порога голоса мозга (state.py связывает; None — проверкам достаточно)
        self.explored = 0          # этап 521: сколько раз звучала рука ученика по решению бандита (а не правилу превосходства)
        self.probes = 0            # этап 524: сколько раз звучала ПРОБА Башни на свежей фразе (без доказательств)
        self.probe_wins = 0        # из них оборот закрыт исходом «удачен» — мера исследования на живой встрече
        self.probe = False         # звучащий сейчас оборот — проба (сбрасывается при закрытии)
        self.confirmed = 0         # этап 562: сколько раз кора прочитала ответ учителя и подтвердила его (говорит учитель)
        self.reinforced = 0        # этап 562: сколько раз удачный голос коры стал её уроком (mind.voice.settle)

    def arrive(self, phrase: str, corrected: bool = False) -> Optional[str]:
        """Реплика пришла: закрыть ждущий оборот её исходом -> «удачен» / «неудачен» / None.

        Зовётся ДО предложения ответа на эту реплику: повтор известен заранее,
        запись падает в Поток прежде, чем модель предложит ответ на повторную фразу.
        corrected — реплика ПОПРАВИЛА прошлый ответ (судит рукописный распознаватель
        отрицания: учитель исхода, как ветви — учителя ответа).
        """
        waiting, self.waiting = self.waiting, None
        self.arm = ARM_TEACHER   # этап 521: новый оборот начинается с учителя; голоса меняют руку, отвечая
        if waiting is None:
            return None
        asked, shown, unanswered, arm = waiting
        repeated = _norm(asked) == _norm(phrase)
        self.reasked = repeated and not unanswered   # уверенный ответ не помог — фраза становится зоной
        outcome = BAD if unanswered or corrected or repeated else GOOD
        if self.probe:                                # этап 524: мера исследования — исход пробы
            self.probe = False
            self.probe_wins += outcome == GOOD
        try:
            self._note(asked, shown, phrase, outcome, arm)
        except NUMERIC:
            return None
        return outcome

    def shown(self, phrase: str, reply: str, unanswered: bool = False) -> None:
        """Ответ оборота показан человеку: оборот ждёт реакции (пустой ответ не ждёт).

        unanswered — показанный ответ был «не знаю»: такой оборот судится «неудачен»
        при любой реакции человека — неответ не помог в любом случае. Этап 521: с
        рукой звучавшего голоса (по умолчанию — учитель).
        """
        self.waiting = (phrase, reply, unanswered, self.arm) if apprentice.words(reply) else None

    def propose(self, phrase: str) -> Optional[Proposal]:
        """Предложение модели при условии «оборот удачен»: (слова, вероятности, был конец) / None.

        None — опыта нет или авария модели. Прогноз идёт после «… <ключ> ответ» и
        обрывается концом реплики первой части записи.
        """
        self.asked += 1
        try:
            found = self.stream.forecast(self._ask(phrase), max_len=streammind.MAX_WORDS)
        except NUMERIC:
            return None
        if not found or not found[0]:
            return None
        self.offered += 1
        return self.stream.vocab.decode(found[0]), list(found[1]), bool(found[2])

    def _ask(self, phrase: str) -> List[int]:
        """Номера контекста предложения: событие, условие «оборот удачен», фраза с ключом, «ответ»."""
        vocab = self.stream.vocab
        ctx = [EVENT_ID] + vocab.encode("{} {}".format(_head(phrase, GOOD), ANSWER))
        limit = self.stream.config.window - 1   # длинная фраза — хвостом (ключ и «ответ» в конце)
        if len(ctx) > limit:
            ctx = [EVENT_ID] + ctx[-(limit - 1):]
        return ctx

    def alternatives(self, phrase: str, spoken: str) -> List[Tuple[Proposal, int]]:
        """Альтернативные продолжения после «… ответ» (этап 516): до ALT_MAX вариантов.

        Поиск вширь: на каждом шаге жадного пути (1..ALT_DEPTH) рядом с лучшим
        словом берутся слова с долей массы >= ALT_SHARE от него (step_scores), и от
        каждого путь продолжается жадно (forecast, lead): на первом шаге — до
        ALT_MAX вариантов, глубже — до двух. spoken — текст жадного предложения:
        его повтор в список не входит. Элемент — (предложение, число заданных первых
        слов): заданные слова проверяются долей массы, остальные — правилом
        уверенности. Авария модели — пусто.
        """
        vocab = self.stream.vocab
        try:
            ctx = self._ask(phrase)
            out: List[Tuple[Proposal, int]] = []
            lead: List[int] = []
            for depth in range(ALT_DEPTH):
                scores = self.stream.step_scores(ctx, lead)
                ranked = sorted((item for item in scores.items() if item[0] != END_ID),
                                key=lambda item: -item[1])
                if not ranked:
                    break
                for sym, prob in ranked[1:1 + (ALT_MAX if depth == 0 else 2)]:
                    if prob < ALT_SHARE * ranked[0][1]:
                        break
                    found = self.stream.forecast(ctx, max_len=streammind.MAX_WORDS, lead=lead + [sym])
                    if found and found[0]:
                        out.append(((vocab.decode(found[0]), list(found[1]), bool(found[2])), len(lead) + 1))
                if scores.get(END_ID, 0.0) >= ranked[0][1]:   # жадный путь здесь кончился
                    break
                lead = lead + [ranked[0][0]]
        except NUMERIC:
            return []
        return [one for one in out if streammind.speak(one[0][0]) != spoken]

    def value(self, phrase: str, reply: str) -> Optional[float]:
        """Оценка пары «фраза + ответ» (0..1) или None — кирпичик _value без флага точности."""
        return self._value(phrase, reply)[0]

    def exact(self, phrase: str, reply: str) -> Tuple[Optional[float], bool]:
        """Оценка пары и флаг ТОЧНОСТИ (этап 521: политике голоса нужно только точное суждение;
        имя judged занято словарём «пара судима реакцией»)."""
        return self._value(phrase, reply)

    def _value(self, phrase: str, reply: str) -> Tuple[Optional[float], bool]:
        """Оценка пары «фраза + ответ»: (0..1 или None, точная ли).

        Точная — по узлу счёта из одного ключа пары (последний токен перед словом
        исхода; в узле вся история пары). Без судимого повтора пары (этап 516) —
        судья, который обобщает (outcomejudge.verdict): узел «последнее слово
        ответа, <к>, исход» — хвост ответа в исходах ДРУГИХ фраз. None — опыта нет
        вовсе (без опыта модель не судит) или не судим ни этот ответ, ни пара.
        """
        if not (self.good or self.bad or self.judged):   # этап 528: доказательство самошколы тоже судит пару
            return None, False
        head = "{} {} {} {}".format(PHRASE, phrase, ANSWER, reply)
        try:
            exact = outcomejudge.verdict(self.stream, outcomejudge.record(
                self.stream, head, "{} {}".format(VERDICT, pair_key(phrase, reply))), GOOD, BAD, depth=1)
            if exact is not None:
                return exact, True
            return outcomejudge.verdict(self.stream, outcomejudge.record(
                self.stream, head, outcomejudge.OUTCOME), GOOD, BAD, depth=outcomejudge.TAIL), False
        except NUMERIC:
            return None, False

    def voice(self, phrase: str, proposal: Optional[Proposal],
              teacher: str) -> Optional[Voice]:
        """Голос модели по исходу: (текст, причина, уверенность) / None.

        Не None — среди жадного предложения и его альтернатив (_deliberate, этап
        516) есть уверенное (конец реплики, каждое слово выше пола, не вырождено)
        и с оценкой не ниже пола; его текст отличен от ответа учителя, и оценка
        выше оценки учителя на MARGIN — либо учитель ещё без оценки, и тогда
        опыт модели о своей паре должен быть ТОЧНЫМ (по одному хвосту ответа
        нельзя подменять вовсе не судимый ответ: золото «приветствие и прощание» —
        модель подменила прощание единственным известным ей удачным ответом).
        Счётчик прозвучавших голосов растёт здесь же.
        """
        if proposal is None or not (self.good or self.bad):
            return None
        best = self._deliberate(phrase, proposal)
        if best is None:
            return None
        (tokens, probs, ended), mine, exact = best
        text = streammind.speak(tokens)
        theirs, _ = self._value(phrase, teacher)
        if mine < streammind.MIN_PROB:
            return None
        if apprentice.words(text) == apprentice.words(teacher):
            return None   # тот же текст — звучит учитель со своей причиной
        if theirs is None and not exact:
            return None   # учитель не судим вовсе: нужен точный опыт пары
        if theirs is not None and mine < theirs + MARGIN:
            return None   # учитель оценён (точно или по хвосту) и лучше — звучит он
        self.spoke += 1
        self.arm = ARM_OUTCOME   # этап 521: звучала рука «по исходу»
        sure = sum(probs) / len(probs)
        return (text[:1].upper() + text[1:],
                "{} (ответ, после которого не переспрашивали; уверенность {:.0%}; "
                "выучено из опыта — не факт)".format(REASON, sure),
                "скорее уверен" if sure >= streammind.SURE_PROB else "не уверен")

    def _deliberate(self, phrase: str, proposal: Proposal):
        """Обдумывание (этап 516): жадное предложение и его альтернативы — лучшее по оценке исхода.

        Возвращает (предложение, оценка, точная ли) или None: годны только
        законченные, уверенные и невырожденные предложения; оценка — _value (точная
        по ключу пары или обобщающая по хвосту). Счётчики «статуса»: сколько
        альтернатив рождено и оценено.
        """
        options = [(proposal, 0)] + self.alternatives(phrase, streammind.speak(proposal[0]))
        self.alt_made += len(options) - 1
        best = None
        for index, (one, forced) in enumerate(options):
            tokens, probs, ended = one
            if not ended or not tokens or not apprentice.plain(tokens) \
                    or not apprentice.sure(probs[forced:]):
                continue   # не закончено, вырождено или слова ПОСЛЕ заданных неуверенны
            value, exact = self._value(phrase, streammind.speak(tokens))
            if value is None:
                continue
            if index:
                self.alt_valued += 1
            if best is None or value > best[1]:
                best = (one, value, exact)
        return best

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
        lines = ["Поток в диалоге: оборотов судимо {} (удачных {}, неудачных {}); "
                 "ответов предложено {} из {}, прозвучало {} ({:.0%} судимых); "
                 "обдумано альтернатив {} (судья исхода оценил {}).".format(
                     self.good + self.bad, self.good, self.bad,
                     self.offered, self.asked, self.spoke, share,
                     self.alt_made, self.alt_valued)]
        if self.arms.total:
            lines.append("Политика голоса: {}; голос модели {:.0%} судимых оборотов (удачи {} против "
                         "учителя {}); проб политикой {}.".format(
                             self.arms.line(),
                             self.arms.share(ARM_OUTCOME) + self.arms.share(ARM_TOWER),
                             _rate(self.arms, (ARM_OUTCOME, ARM_TOWER)), _rate(self.arms, (ARM_TEACHER,)),
                             self.explored)
                    + ("; проб на новых фразах {} (удачи {})".format(self.probes, self.probe_wins) if self.probes else "")
                    + "; кора читает учителя как инструмент (этап 562): подтверждений {}, удачных голосов коры стало её уроками {}".format(
                        self.confirmed, self.reinforced))
        return lines

    def _note(self, asked: str, shown: str, reaction: str, outcome: str, arm: Optional[int] = None,
              count: bool = True) -> None:
        """Записать закрытый оборот в Поток: действие, оценка с ключом и оценка без ключа (этап 516); счёт исходов.
        arm (этап 521) — рука, звучавшая в обороте: её удача/неудача входит в бандит политики голоса;
        None — оборот из журнала прошлой встречи, руку не знает, бандит не трогает.
        count=False (этап 528) — доказательство самошколы: пара судима, но исходы диалога не считаются."""
        if arm is not None:
            self.arms.note(arm, outcome == GOOD)
        if arm == ARM_TOWER and count and self.brain is not None:
            self.brain.note(outcome == GOOD)   # этап 550: исход учит порог голоса мозга (brainvoice.py)
        self.stream.event_set([       # этап 523: три записи одним заходом — Башня шагает исход синхронно, ДО входа в историю
            ["{} {} {}".format(_head(asked, outcome), ANSWER, shown),
             "{} {}".format(REACT, reaction)],
            ["{} {} {} {}".format(PHRASE, asked, ANSWER, shown),
             "{} {} {}".format(VERDICT, pair_key(asked, shown), outcome)],
            ["{} {} {} {}".format(PHRASE, asked, ANSWER, shown),   # этап 516: без ключа — судья узнаёт ответ по хвосту в любой фразе
             "{} {}".format(VERDICT, outcome)]])
        if count:
            if outcome == GOOD:
                self.good += 1
            else:
                self.bad += 1
        self.judged[pair_key(asked, shown)] = True
        if len(self.judged) > JUDGED_MAX:
            del self.judged[next(iter(self.judged))]

    def store(self) -> None:
        """Записать числа рук политики голоса (этап 521) в файл папки данных; авария диска не рвёт прощание."""
        if self.stream.folder is None:
            return
        try:
            (self.stream.folder / VOICE_FILE).write_text(
                json.dumps(self.arms.to_json(), ensure_ascii=False), encoding="utf-8")
        except (OSError, TypeError, ValueError):
            pass

    def restore(self) -> bool:
        """Прочитать числа рук из файла (старт встречи) -> было ли что читать; нет файла или чужой состав рук — ложь."""
        if self.stream.folder is None:
            return False
        try:
            self.arms = Bandit.from_json(json.loads((self.stream.folder / VOICE_FILE).read_text(encoding="utf-8")),
                                        ARMS)
        except (OSError, TypeError, ValueError, KeyError):
            return False
        return True
