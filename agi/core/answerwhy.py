# -*- coding: utf-8 -*-
"""Объяснение конфликтов источников: «почему» называет проигравших (гигиена этапа 101).

Вынесено из core/mind.py по лимиту строк (526 -> 461; прецеденты —
core/lessonreply.py этапа 55, core/answerkind.py): мышление выбирает
ответ по фиксированному приоритету (порядок документирован в
_single_answer), а ЗДЕСЬ живёт честное объяснение выбора — какие ещё
источники подошли к фразе и кто главнее. Функции renamed: also_matched
(было _also_matched), priority_note (было _priority_note) — mind.py
переэкспортирует старые имена, проверки не меняются.

Кирпичики те же, что были в mind.py: словари коротких имён источников
(именительный и родительный падежи), поиск «что ещё подошло»
(уроки, правила, факты — прямые и по обратной цепочке, рефлексы)
и пояснение приоритета одной строкой.
"""
from __future__ import annotations

from typing import List, Tuple

from . import facts, lessonreply, text
from .reflexes import REFLEXES, _matches
from .state import AppState


_SOURCE_TITLES = {
    "урок": "уроки",
    "правило": "правила",
    "факт": "факты",
    "журнал": "журнал",
    "рефлекс": "рефлексы",
    "не-умение": "честное «не умею»",
    "кирпичик": "мои кирпичики",
}
_SOURCE_GENITIVE = {
    "урок": "уроков",
    "правило": "правил",
    "факт": "фактов",
    "журнал": "журнала",
    "рефлекс": "рефлексов",
    "не-умение": "честного «не умею»",
    "кирпичик": "моих кирпичиков",
}


def also_matched(phrase: str, state: AppState,
                  winner: str) -> List[Tuple[str, str]]:
    """Другие источники, которые тоже подошли к фразе: (вид, пояснение).

    Кирпичик этапа 9 docs/ROADMAP.md: приоритет источников фиксирован
    (урок -> правило -> факт -> рефлекс), но выбор обязан объясняться.
    Победивший вид (winner) в список не попадает; порядок списка — тот же
    приоритет. Пояснения короткие: «ваше правило «когда погода»».

    Сводка о слове (этап 15) — не конкуренция, а карта: всё, что она
    могла бы назвать (факты и обратные цепочки), уже внутри неё,
    а уроки и правила победили бы раньше цепочки. Поэтому победившая
    сводка списком «подошло ещё» не обманывает — он пуст.
    """
    if winner == "сводка":
        return []
    found: List[Tuple[str, str]] = []
    if winner != "урок" and state.lessons.lookup(phrase) is not None:
        found.append(("урок", "ваш урок «{}»".format(text.normalize(phrase))))
    if winner != "правило":
        rule = state.scripts.lookup(phrase)
        if rule is not None:
            found.append(("правило", "ваше правило «когда {}»".format(rule[1])))
    if winner != "факт":
        fact = facts.fact_lookup(phrase, state)
        if fact is not None:
            found.append(("факт", "факт «{}»".format(fact[0])))
        else:
            reverse = facts.reverse_lookup(phrase, state)
            if reverse is not None:
                found.append(("факт", "факт по обратной цепочке: {}".format(reverse[1][0])))
    if winner != "рефлекс":
        words = set(text.normalize(phrase).split())
        for reflex in REFLEXES:
            if _matches(reflex, words):
                found.append(("рефлекс", "рефлекс «{}»".format(reflex.name)))
                break
    return found


def priority_note(winner: str, others: List[Tuple[str, str]]) -> str:
    """Пояснение приоритета: «уроки главнее правил и фактов».

    Проигравшие перечисляются в порядке приоритета (кто ближе к победе —
    тот первый), а не по алфавиту.
    """
    kinds = {kind for kind, _ in others}
    # Порядок проигравших — приоритет мышления (урок -> правило ->
    # факт -> рефлекс), затем новые виды: «не умею» и кирпичики.
    # Незнакомый вид (когда also_matched встретит новый источник)
    # честно не ломает пояснение: .get с запасным родительным.
    losers = [_SOURCE_GENITIVE.get(kind, kind)
              for kind in ("урок", "правило", "факт", "рефлекс",
                           "не-умение", "кирпичик")
              if kind in kinds]
    return "{} главнее {}".format(
        _SOURCE_TITLES.get(winner, winner), " и ".join(losers))


