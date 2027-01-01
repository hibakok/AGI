# -*- coding: utf-8 -*-
"""ПРАКТИКА: школьная пара, шагнутая Башней СИНХРОННО и в том виде, в каком её видит голос (этап 526).

Школьная пара (Stream.school) пишет опыт счёта и очередь весов, а Башня видит её лишь
когда первый проход дойдёт до неё в истории — среди потока чужого текста, и в окне
из 128 целей на пару приходится хвост. ПРАКТИКА — та же пара плюс ЖИВОЙ шаг Башни
(towermix._tower_live с live=False: как оборот с человеком, этап 522, но без счёта в меру
«учится во время диалога»): окно = контекст, который видит голос модели (память разговора,
<п>, вопрос, <к>, <а>), + ответ и конец реплики. Чему научили — модель знает сразу;
при занятом круге работников окно встаёт в очередь повтора (tredo), слияние повторит его
поверх среднего весов. Счёт шагов практики — tpractice_steps (строка «статуса»).

Кирпичик: Stream.practice (фраза, ответ -> сколько окон шагнуто; 0 — авария модели,
урок в счёте и истории всё равно состоялся).
"""
from __future__ import annotations

from typing import List, Optional

from .talkmem import turn_ids
from .tokens import END_ID


class PracticeMix:
    """Примесь фасада Stream: практика самошколы — школьная пара синхронным шагом Башни."""

    tpractice_steps = 0

    def practice(self, user_text: str, agent_text: str, ground: Optional[List[int]] = None) -> int:
        """Школьная пара «фраза -> ответ» + синхронный шаг Башни в окне голоса. -> сколько окон шагнуто.
        ground (этап 550) — факты о предмете вопроса (<ф> …) впереди вопроса: шаг Башни
        идёт тем же окном, каким голос потом отвечает (grounding.context)."""
        self.school(user_text, agent_text, ground=ground)
        ids = turn_ids(self.vocab, user_text, agent_text)
        answer = ids[ids.index(END_ID) + 2:]            # ответ вместе с концом реплики
        lead = self.context(user_text, wide=True)
        if ground:
            lead = (list(ground) + lead)[-self.config.tower.ctx:]   # факты — сразу перед вопросом
        try:
            done = self._tower_live(answer, live=False, lead=lead)
        except (MemoryError, ValueError, IndexError):
            return 0
        self.tpractice_steps += done
        return done
