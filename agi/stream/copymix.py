# -*- coding: utf-8 -*-
"""Взгляд ПОВТОРА: слово вопроса — кандидат в ответ (этап 491).

ДИАГНОЗ ПО ЗАМЕРУ ШКОЛЫ (сессия 281): после урока «что такое киты?» →
«вы сказали в разговоре: «киты» — это — «звери»» ученик начинал верно,
но вместо предмета называл предмет ПОСЛЕДНЕЙ выученной пары («москва»):
счёт n-грамм не дотягивается от ««» назад до «киты» (порядок контекста
мал), а признаки «предмет вопроса = первое слово ответа» в его взглядах
нет. Это задача СВЯЗЫВАНИЯ (binding): в нейросетях её решают вниманием
и копированием. Здесь — минимальный взгляд того же рода: его
распределение — слова текущего вопроса (сколько раз слово встретилось в
вопросе, делённое на число слов вопроса).

Доля взгляда в смеси (cshare) учится на ШКОЛЬНЫХ парах «самовопрос →
ответ учителя» по потерям против счёта — тем же правилом, что доли
весов, Глубины и Коры (sigmoid(чужая − своя), скользящее среднее). В
живом обороте доля НЕ учится: без школы (проверки, свежая память) смесь
побитово прежняя.

Кирпичики (вход → выход → функция):
- _copy_dist(ids) → {номер: доля} — распределение повтора: слова фразы с
  весами копируемости (copyable — учится: бывало ли слово в ответе, когда
  было в вопросе; «что» и «такое» гаснут, предмет — растёт: внимание
  без рукописных правил);
- _copy_probs(ctx) → {номер: доля} / None — то же для порождения (None —
  доля мала, взгляд выключен);
- _copy_gate(ctx) → 0..1 — выученный вентиль «когда копировать»: после
  двух последних слов ответ бывал словом вопроса (copygate, учится);
- _copy_mix(prob, sym, dist, ctx) → float — подгон слова из вопроса:
  p + доля · вес · вентиль · (1 − p); слово не из вопроса взгляд не трогает;
- _copy_learn(user_ids, agent_ids, lead) → None — доля по одной школьной
  паре: потеря повтора против потери счёта на связываемых словах ответа;
- _copy_line() → str — часть строки «статуса» (пусто, пока доля мала).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .tokens import AGENT_ID, BEGIN_ID, EVENT_ID, FILE_ID, PAD_ID, USER_ID

SKIP = (PAD_ID, USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID)   # служебные номера — не слова вопроса
MIN_SHARE = 0.01   # ниже этой доли взгляд не участвует в порождении
NEUTRAL = 0.5     # копируемость слова, которого школа ещё не видела


class CopyMix:
    """Примесь фасада Stream: взгляд повтора и его доля в смеси."""

    def _copy_dist(self, ids: List[int]) -> Dict[int, float]:
        """Распределение повтора: слова фразы с весами копируемости (сумма — 1)."""
        dist: Dict[int, float] = {}
        total = 0.0
        for one in ids:
            if one in SKIP:
                continue
            dist[one] = dist.get(one, 0.0) + self.copyable.get(one, NEUTRAL)
            total += self.copyable.get(one, NEUTRAL)
        if total:
            for one in dist:
                dist[one] /= total
        return dist

    def _copy_probs(self, ctx: List[int]) -> Optional[Dict[int, float]]:
        """Распределение для порождения: None, пока доля взгляда мала."""
        if self.cshare < MIN_SHARE:
            return None
        return self._copy_dist(ctx)

    def _copy_gate(self, ctx: List[int]) -> float:
        """Вентиль «когда копировать»: после двух последних слов ответ бывал словом вопроса?"""
        if len(ctx) < 2:
            return NEUTRAL
        return self.copygate.get((ctx[-2], ctx[-1]), NEUTRAL)

    def _copy_mix(self, prob: float, sym: int, dist: Dict[int, float],
                  ctx: List[int]) -> float:
        """Примесь повтора к вероятности слова (смесь линейная, как у весов)."""
        extra = dist.get(sym, 0.0) * self._copy_gate(ctx)
        if not extra:
            return prob   # слово не из вопроса (или здесь не копируют) — взгляд не трогает
        return prob + self.cshare * extra * (1.0 - prob)

    def _copy_learn(self, user_ids: List[int], agent_ids: List[int],
                    lead: List[int]) -> None:
        """Доля повтора по одной школьной паре: чья потеря на словах ответа меньше."""
        if not user_ids or not agent_ids:
            return
        answer = set(agent_ids)
        for one in user_ids:   # копируемость слова: бывало ли оно в ответе, когда было в вопросе
            self.copyable[one] = 0.8 * self.copyable.get(one, NEUTRAL) + 0.2 * (one in answer)
        dist = self._copy_dist(user_ids)
        ctx = list(lead) + list(agent_ids)
        for pos in range(len(lead), len(ctx)):   # вентиль по месту: после каких двух слов копировали
            key = (ctx[pos - 2], ctx[pos - 1])
            self.copygate[key] = 0.8 * self.copygate.get(key, NEUTRAL) + 0.2 * (ctx[pos] in dist)
        bound = [one for one in agent_ids if one in dist]   # связываемые: слова ответа из вопроса
        if not bound:
            return
        copy_loss = -sum(_log(dist[one]) for one in bound) / len(bound)
        count_loss = self.counter.loss(self.counter.hashes(lead), bound) / len(bound)
        weight = 1.0 / (1.0 + pow(2.718281828, min(50.0, copy_loss - count_loss)))
        self.cshare = weight if self.cshare == 0.0 else 0.9 * self.cshare + 0.1 * weight

    def _copy_line(self) -> str:
        """Часть строки «статуса» о взгляде повтора (пусто, пока доля мала)."""
        if self.cshare < MIN_SHARE:
            return ""
        return ", доля повтора в смеси {:.0%}".format(self.cshare)


def _log(value: float) -> float:
    """Натуральный логарифм с полом (нулевая вероятность — не авария)."""
    from math import log
    return log(value if value > 1e-300 else 1e-300)
