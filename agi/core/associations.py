# -*- coding: utf-8 -*-
"""Группа ветвей смысла по опыту: поле, нейро-основа, знакомые слова.

Гигиена этапа 179 (лимит строк, прецедент — perceive.py этапа 174,
когда группа ветвей восприятия переехала целиком в свой модуль):
хвост цепочки мышления — ветви, отвечающие СМЫСЛОМ ИЗ ОПЫТА,
а не знанием памяти, — живёт здесь одним кирпичиком reply; mind
зовёт его одним вызовом. Порядок ветвей и тексты ответов не
изменились (перенос без изменений смысла):

- ассоциативное поле (этап 150): «чем похожи X и Y», «с чем
  связано X» — совместная встречаемость из всего опыта;
- нейро-основа опыта (этап 179): «что рядом по смыслу с X» —
  соседи слова в пространстве векторов, обучаемом ошибкой
  предсказания (обобщение общим контекстом: слова, ни разу
  не встретившиеся в одной фразе, честно сближаются);
- знакомые слова (этап 12): слова фразы, о которых есть записи;
- вывод по аналогии (этап 33): гипотеза по общему признаку соседей;
- знание по смыслу (этап 152): сосед по полю делится знанием.

Все ответы группы — «вывод, не факт» или осторожные пометки
врученными словами; знание памяти всегда отвечало раньше
(до этой группы идут факты, выводы и выслушивание).
"""
from __future__ import annotations

from typing import Optional, Tuple

from . import analogy, embedmind, fieldmind, wordfacts, wordnear
from .state import AppState


def reply(phrase: str,
          state: AppState) -> Optional[Tuple[str, str, str, str]]:
    """Ответ смыслом из опыта: (ответ, причина, уверенность, вид) / None.

    Порядок внутри группы (без изменений, каким был в mind): поле
    («ассоциации») -> нейро-основа («нейро-ассоциации», этап 179)
    -> знакомые слова («факт») -> аналогия («факт») -> знание
    по смыслу («факт»). None — ни одна ветвья смысла не подошла
    (запасной ответ живёт в mind, как раньше).
    """
    near = wordnear.reply(phrase, state)
    if near is not None:
        return near[0], near[1], near[2], "ассоциации"
    alike = fieldmind.reply(phrase, state)
    if alike is not None:
        return alike[0], alike[1], alike[2], "ассоциации"
    neural = embedmind.reply(phrase, state)
    if neural is not None:
        return neural[0], neural[1], neural[2], "нейро-ассоциации"
    word_reply = wordfacts.word_reply(phrase, state)
    if word_reply is not None:
        return word_reply[0], word_reply[1], word_reply[2], "факт"
    hypothesis = analogy.phrase_reply(phrase, state.memory,
                                      exclude=state.counterexamples.words())
    if hypothesis is not None:
        return hypothesis[0], hypothesis[1], hypothesis[2], "факт"
    by_meaning = wordfacts.meaning_reply(phrase, state)
    if by_meaning is not None:
        return by_meaning[0], by_meaning[1], by_meaning[2], "факт"
    return None
