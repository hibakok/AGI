# -*- coding: utf-8 -*-
"""Близость смысла двух слов: «близки ли X и Y» (этап 448).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe448_before.py, живой
оборот): у зрения и слуха есть «класс по похожести» — одна мера
близости признаков (shape_distance этапа 444, soundclass этапа
447), а у СЛОВ аналога нет. Вопрос «близки ли кит и дельфин»
падал в нейро-модель (бормотала продолжение фразы), вопрос
«близки ли кот и собака» разбирался МУСОРОМ («связь „ли“ я
поняла сама» — разбор ниже смысла), а «близки ли кит и буксир»
получал ВЫДУМКУ («буксир — тоже зверь» вместо честного молчания).
Ни одна ветвь не мерила СМЫСЛ двух слов числом — аналогия и
перенос жили только точным графом классов.

ЛЕЧЕНИЕ — ЗЕРКАЛО «КЛАСС ПО ПОХОЖЕСТИ» ДЛЯ СЛОВ, БЕЗ НОВЫХ
ХРАНИЛИЩ (материал уже в программе — ассоциативное поле):

1. ГРАММАТИКА ПАРЫ: оборот «близки ли X и Y» / «близкое ли X
   к Y» разбирается в пару слов — разбор живёт ЗДЕСЬ (один
   источник правды, как fieldmind._question).
2. МЕРА — совместная встречаемость ПОЛЯ: смысл слова — его
   соседи из опыта (field.associates), близость пары — доля
   общих соседей с весом (минимум честнее суммы — та же валюта,
   что field.common). НИ ОДНОГО нового хранилища: поле учится
   из памяти и речи само (этап 150), вопрос лишь читает его.
3. ГЕЙТЫ ЧЕСТНОСТИ (те же три, что у soundclass):
   - ОБА слова знакомы полю (field.knows) — незнакомец честно
     молчит («буксир» не в опыте — никаких догадок о нём);
   - ДВА общих соседа минимум для вердикта «близки» (один
     общий сосед бывает у случайных пар);
   - ответ помечен «вывод, не факт», уверенность «не уверен»
     (та же валюта, что у всех ветвей смысла).

Валюта ветви:
- близость 0..1 — доля общих соседей (минимум весов, делённый
  на меньший из двух профилей); 0.5 и выше — «близки», ниже
  при общих соседях — «скорее далеки», без общих — «не вижу
  близости»;
- причина называет общих соседей и число: «зверь (у обоих),
  близость 0.6» — человек видит, откуда вывод.

Кирпичики модуля (по методике: вход, выход, функция):

- NEAR_LEADS — обороты вопроса о близости пары;
- pair(phrase) -> (X, Y) / None — разбор грамматики пары;
- close(state, first, second) -> (число, общие) / None —
  близость двух слов по полю (None — незнакомец);
- reply(phrase, state) -> (ответ, причина, уверенность) / None —
  честный ответ ветви (None — не её вопрос).

Модуль — ветвь смысла над полем: знает field (совместная
встречаемость) и text (нормализация); ни про консоль, ни про
хранение он не знает. Зовётся из associations.reply ПЕРВОЙ —
спрос о паре слов прямее, чем ассоциации одного слова.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import field, text
from .state import AppState

# Обороты вопроса о близости пары слов. Один источник правды:
# и разбор ветви, и исчерпывающий список для is_question.
NEAR_LEADS = ("близки ли ", "близкое ли ", "близок ли ")

# Порог вердикта «близки»: доля общих соседей (минимум весов
# профиля пары, делённый на меньший профиль). Замер пробы 448:
# пары одного семейства дают 0.5+ (общие «зверь»/«вода»),
# пары разных семейств — 0.0.
NEAR_FLOOR = 0.5

# Минимум общих соседей для вердикта «близки»: один общий сосед
# бывает у случайных пар («ли» встречалось со всем).
SHARED_FLOOR = 2


def pair(phrase: str) -> Optional[Tuple[str, str]]:
    """Разбирает оборот «близки ли X и Y» в пару слов / None.

    Нормализация — text.normalize (одна валюта с fieldmind);
    разделитель пары — « и » (как у всех оборотов поля). Пустых
    слов и пар без союза не бывает — None, чужой вопрос не наш.
    """
    norm = text.normalize(phrase)
    for lead in NEAR_LEADS:
        if not norm.startswith(lead):
            continue
        rest = norm[len(lead):]
        if " и " not in rest:
            return None
        first, second = rest.split(" и ", 1)
        left = [word for word in text.normalize(first).split()
                if word not in field.FILLER]
        right = [word for word in text.normalize(second).split()
                 if word not in field.FILLER]
        if left and right:
            return " ".join(left), " ".join(right)
        return None
    return None


def close(state: AppState, first: str,
          second: str) -> Optional[Tuple[float, List[Tuple[str, int]]]]:
    """Близость двух слов по полю: (доля 0..1, общие соседи) / None.

    Профиль слова — его ассоциаты с весами (field.profile);
    общие соседи — минимум весов (общая связь — та, что есть
    у обеих сторон, та же валюта, что field.common); доля —
    сумма минимумов, делённая на вес МЕНЬШЕГО профиля (богатое
    слово честно делится на бедное). None — хотя бы одно слово
    полю незнакомо: незнакомец не получает выдуманной близости.
    """
    words_first = [w for w in first.split() if w not in field.FILLER]
    words_second = [w for w in second.split() if w not in field.FILLER]
    for word in words_first + words_second:
        if not state.field.knows(word):
            return None
    left = state.field.profile(words_first)
    right = state.field.profile(words_second)
    shared = {word: min(left[word], right[word])
              for word in left.keys() & right.keys()}
    if not shared:
        return 0.0, []
    common_weight = sum(shared.values())
    # СИЛЬНЕЙШАЯ сторона: rich word (зверь:5, вода:5) рядом с lean
    # (кот:1) делится на свой вес — 2/10=0.2, а не 2/2=1.0 (замер
    # пробы 448: минимум весов давал 1.0 бедной паре, идеальной — 0.4)
    stronger = max(sum(left.values()), sum(right.values()))
    if stronger <= 0:
        return 0.0, []
    ratio = min(1.0, common_weight / stronger)
    ordered = sorted(shared.items(),
                     key=lambda item: (-item[1], item[0]))
    return ratio, ordered


def _names(shared: List[Tuple[str, int]]) -> str:
    """Строка общих соседей: «зверь (у обоих), вода (у обоих)»."""
    return ", ".join("{} (у обоих)".format(word)
                     for word, _ in shared[:field.TOP_LIMIT])


def reply(phrase: str,
          state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ ветви: (ответ, причина, уверенность) / None.

    Порядок честности тот же, что у ветвей поля: sync лениво
    (первый вопрос платит один раз), незнакомцы молчат, вердикт
    помечен «вывод, не факт». None — фраза не вопрос о паре.
    """
    words = pair(phrase)
    if words is None:
        return None
    first, second = words
    state.field.sync(state.memory)
    measured = close(state, first, second)
    one, two = first, second
    if measured is None:
        reply_text = ("Слова «{}» или «{}» мне пока незнакомы — я не "
                      "встречала их в опыте рядом с другими словами, "
                      "и близость смысла оценить не могу. Расскажите "
                      "про них — смысл появится сам.".format(one, two))
        return (reply_text,
                "близость смысла: слово незнакомо полю", "не уверен")
    ratio, shared = measured
    if ratio >= NEAR_FLOOR and len(shared) >= SHARED_FLOOR:
        reply_text = ("Смыслы «{}» и «{}» близки: {} — близость {} "
                      "по совместной встречаемости. Вывод, не факт."
                      .format(one, two, _names(shared), round(ratio, 2)))
        return (reply_text,
                "близость смысла: общие соседи поля", "не уверен")
    if shared:
        reply_text = ("«{}» и «{}» скорее далеки по смыслу: общего "
                      "только {} — близость {}. Вывод, не факт."
                      .format(one, two, _names(shared), round(ratio, 2)))
        return (reply_text,
                "близость смысла: мало общего", "не уверен")
    reply_text = ("«{}» и «{}» не вижу близкими: в моём опыте их слова "
                  "не встречались рядом с одними и теми же словами "
                  "— близость 0. Вывод, не факт.".format(one, two))
    return (reply_text,
            "близость смысла: общих соседей нет", "не уверен")
