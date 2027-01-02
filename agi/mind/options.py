# -*- coding: utf-8 -*-
"""Кандидаты ответа и выбор политикой (этап 545; примесь Mind).

Прежний ответ останавливался на первом сработавшем органе. Теперь органы дают
альтернативы, а политика (policy.py) оценивает их по исходам показанных оборотов.
Пороги органов по-прежнему отсеивают слабые извлечения; они не решают, какой
полезный кандидат лучше после опыта.

Кирпичики: options(items) -> [(ответ, уверенность, причина, способ)];
answer_with_options(items) -> ((ответ, уверенность, причина), кандидаты).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import text
from .mixer import blend
from .policy import ANALOG, EPISODE, JUDGE, LINK, MEANING, MEMORY, ORDER, READ, Candidate
from .structure import PIC_KINDS

MEANING_MIN_STEP = 64    # векторы говорят в ответе только после стольких шагов учёбы
READ_REASON = "прочитано"   # причина ответа из памяти чтения (этап 563)
MIN_COVERAGE = 0.5       # ниже этой доли запроса эпизод не считается вспомненным
MIN_LEAD = 1.5           # редкий предмет должен вести у второго с таким запасом
MIN_ITEM = 0.4           # и весить не меньше этого
MIN_NEXT = 0.35          # порог вероятности для ответа «следующее слово»
MIN_SURE = 0.67          # порог надёжности длинного контекста (он встречался не один раз)
MIN_LINK = 0.3           # порог веса ответа «бывает вместе с названным»
MIN_ANALOG = 0.2         # порог веса ответа по аналогии
MIN_FAMILIAR = 0.5       # доля знакомых слов вопроса


class Options:
    """Генерация альтернатив и выбор одним обучаемым контуром."""

    def options(self, items: List[str]) -> List[Candidate]:
        """Все ответы, разрешённые собственными порогами органов, без повторов."""
        if not self.tokens or not items:
            return []
        cue = set(self._cue(items))
        asked = [self.lex.id(item) for item in items]
        ranked = [(cov, row) for cov, row in self.episodes.recall(cue) if cov >= MIN_COVERAGE]
        out: List[Candidate] = []
        remembered = self._remembered(ranked)
        if remembered:
            out.append(remembered + (MEMORY,))
        if self._judgable(asked):
            judged = self._by_judgement(asked)
            if judged:
                out.append(judged + (JUDGE,))
        read = self._read(asked)                  # этап 563: прочитанное по теме вопроса — целое предложение
        if read:                                  # информативнее слова-связи, поэтому раньше связей и аналогий
            out.append(read + (READ,))
        out.extend(self._structure_candidates(asked))
        if ranked:
            found = self._from_episodes(ranked, cue, text.join(items))
            if found:
                out.append(found + (EPISODE,))
        last = [i for i in asked if self._is_word(i)]
        soft = self._soft(last[-1]) if last else []
        out.extend(self._order_candidates(self.history + asked, soft, asked))
        return self._unique(out)

    def answer_with_options(self, items: List[str], allowed=None) -> Tuple[Tuple[str, float, str], List[Candidate]]:
        """Ответ и все альтернативы; allowed — фильтр голоса до выбора (живой оборот)."""
        if not self.tokens or not items:
            return ("", 0.0, "нет опыта"), []
        candidates = self.options(items)
        eligible = [one for one in candidates if allowed is None or allowed(one)]
        chosen = self.policy.choose(text.join(items), eligible)
        if chosen is None:
            return ("", 0.0, "не знаю"), candidates
        self._count_source(chosen[3])
        return chosen[:3], candidates

    def answer_items(self, items: List[str]) -> Tuple[str, float, str]:
        """Публичный ответ прежнего вида, выбранный политикой."""
        return self.answer_with_options(items)[0]

    def _count_source(self, source: str) -> None:
        """Счётчик сработавшего способа растёт только у действительно выбранного."""
        if source == JUDGE:
            self.judged += 1
        elif source == LINK:
            self.link_answers += 1
        elif source == ANALOG:
            self.analogies += 1
        elif source == READ:
            self.read_answers += 1

    def _read(self, asked: List[int]) -> Optional[Tuple[str, float, str]]:
        """Ответ чтением (этап 563): предложение прочитанного с наибольшей долей редких
        предметов вопроса (или ответ на него, если найден вопрос чужого диалога)."""
        pairs = [(i, self.lex.name(i)) for i in asked if self._is_word(i)]
        found = self.reading.answer(self.reading.items(pairs))
        if not found:
            return None
        return found[0], min(1.0, found[1]), READ_REASON

    @staticmethod
    def _unique(candidates: List[Candidate]) -> List[Candidate]:
        """Одинаковый текст оставляет первого кандидата: повторы не получают лишний голос."""
        seen = set()
        out = []
        for one in candidates:
            key = tuple(text.words(one[0]))
            if key and key not in seen:
                seen.add(key)
                out.append(one)
        return out

    def _structure_candidates(self, asked: List[int]) -> List[Candidate]:
        """Связь и аналогия — отдельные кандидаты, а не взаимоисключающие правила."""
        known = [i for i in asked if self._is_word(i) or self.lex.name(i)[:2] in PIC_KINDS]
        if len(known) < 2 or not self.structure.pairs:
            return []
        familiar = self.structure.familiar(known)
        if familiar < MIN_FAMILIAR:
            return []
        exclude = set(asked)
        pos = {item: number for number, item in enumerate(asked)}
        out: List[Candidate] = []
        linked = self.structure.ask(known, exclude, 2, pos)
        if linked and linked[0][1] >= MIN_LINK and linked[0][1] >= MIN_LEAD * (linked[1][1] if len(linked) > 1 else 0.0):
            out.append((text.plain(self.lex.name(linked[0][0])), min(1.0, linked[0][1]) * familiar,
                        "это бывает вместе с названным", LINK))
        analog = self.structure.analog(known, exclude, 2, pos)
        if analog and analog[0][1] >= MIN_ANALOG and analog[0][1] >= MIN_LEAD * (analog[1][1] if len(analog) > 1 else 0.0):
            out.append((text.plain(self.lex.name(analog[0][0])), min(1.0, analog[0][1]) * familiar,
                        "по аналогии с «{}»".format(text.plain(self.lex.name(analog[0][2]))), ANALOG))
        return out

    def _order_candidates(self, ctx: List[int], soft: List[int], asked: List[int]) -> List[Candidate]:
        """Уверенный счёт и смешанный смысл — два взгляда на продолжение."""
        out: List[Candidate] = []
        top = self.assoc.predict(ctx, soft, 1)
        if top and top[0][1] >= MIN_NEXT and self.assoc.sure >= MIN_SURE and not self.episodes.ender(top[0][0]):
            out.append((text.plain(self.lex.name(top[0][0])), top[0][1], "по предсказанию порядка слов", ORDER))
        meaning = self._by_meaning(ctx, soft, asked)
        if meaning[0]:
            out.append(meaning + (MEANING,))
        return out

    def _deep_context(self, asked: List[int]) -> List[int]:
        """Контекст глубины: хвост потока и слова вопроса в конце."""
        return self.deep.tail(self.deep.cfg.ctx - len(asked)) + asked

    def _by_meaning(self, ctx: List[int], soft: List[int], asked: List[int]) -> Tuple[str, float, str]:
        """Смесь счёта, векторов и глубины: лучший продолжатель при достаточной уверенности."""
        if self.embed.step < MEANING_MIN_STEP:
            return ("", 0.0, "не знаю")
        h = self.embed.context(ctx, self._esoft(soft, ctx))
        counted = [(i, p) for i, p in self.assoc.predict(ctx, soft, 10) if self._is_word(i)]
        vectors = self.embed.top_h(h, 10)
        depth = self.deep.forecast(self._deep_context(asked), 10)
        shares = self.gate.share(self.deep.hidden(), self.mixer.share()) if depth else self.mixer.share()   # этап 556: доля глубины — по контексту
        mixed = blend([counted, vectors, depth], shares, 10)
        if mixed and mixed[0][1] >= MIN_NEXT and not self.episodes.ender(mixed[0][0]):
            return (text.plain(self.lex.name(mixed[0][0])), mixed[0][1], "по смыслу слов")
        return ("", 0.0, "не знаю")


