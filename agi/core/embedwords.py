# -*- coding: utf-8 -*-
"""Словарь и соседи нейро-основы: публичная поверхность слов (этап 188).

Вынесено из embed.py по потолку строк методики (гигиена этапа 188,
прецедент — embedtrain.py и embedstore.py, вынесенные из embed.py
этапом 179): модель (embed.py) хранит данные и протоколы честности,
двигатель (embedtrain.py) — математику, хранилище (embedstore.py) —
файл, а ЗДЕСЬ живут кирпичики публичной поверхности СЛОВАРЯ — соседи
по смыслу, разрешение корня, встречи слова, словарь для ветвей
над моделью. embed.py делегирует сюда одной строкой на кирпичик:
потребители (embedmind, embedprofile, synsense, проверки) не меняются
вовсе — правило «одно изменение — минимум мест правки».

Пространство имён само-моделей (этапы 188–189): модель ветвей и модель
событий держат свои цепочки токенами с префиксом («вид:факт»,
«событие:картинка») — нормализация речи знаки препинания срезает,
реальное слово двоеточия содержать не может, коллизий нет. Публичная
поверхность фильтрует такие токены: соседями смысла и словарём для
ветвей служат только слова РЕЧИ и ВОСПРИЯТИЯ — внутренние токены
само-моделей не протекают в ответы пользователю («что рядом
по смыслу с X» никогда не ответит «вид:факт»).
"""
from __future__ import annotations

import math
from typing import List, Optional

from . import morph

# Знак пространства имён внутренних токенов само-моделей: двоеточие.
# Реальное слово речи его не содержит (нормализация срезает знаки) —
# один знак честно отделяет внутренние цепочки (виды ответов,
# события восприятия) от публичного словаря.
INTERNAL = ":"


def is_internal(word: str) -> bool:
    """Внутренний токен само-модели (публичной поверхностью не служит)."""
    return INTERNAL in word


def words(model) -> int:
    """Сколько слов живёт в модели (для проверок потолка)."""
    return len(model._words)


def knows(model, word: str) -> bool:
    """Слово уже в словаре модели (кирпичик честности «слова нет»)."""
    return word in model._vocab


def seen(model, word: str) -> int:
    """Сколько встреч пережило слово (индекс продолжений; для проверок)."""
    return sum(model._follows.get(word, {}).values())


def all_words(model) -> List[str]:
    """Слова словаря для ветвей над моделью — копия, БЕЗ внутренних
    токенов само-моделей (пространство имён не протекает наверх)."""
    return [word for word in model._words if not is_internal(word)]


def resolve(model, word: str) -> Optional[str]:
    """Слово модели для спрашиваемого: точное или по корню.

    «дельфином» спросили, модель слышала «дельфин» — корень один,
    слово модели находится. Мягкий знак и «й» корня смысла не
    держат: «тюленем» сводится к «тюлень» (находка живой пробы —
    морфология их не объединяет). Ничего не нашлось — None:
    честное «не знаю». При нескольких совпадающих корнях —
    алфавит (детерминизм). Внутренние токены само-моделей
    не разрешаются: у публичного словаря свои слова.
    """
    if word in model._vocab:
        return word
    wanted = _key(morph.stem(word))
    matches = sorted(other for other in model._words
                     if not is_internal(other)
                     and _key(morph.stem(other)) == wanted)
    return matches[0] if matches else None


def neighbors(model, word: str, limit: int) -> Optional[List[str]]:
    """Слова, ближайшие к данному по смыслу (косинус входных векторов).

    Полный проход словаря — честная цена обобщения: векторы
    сравниваются у ВСЕХ слов (отличие от поля — «кит» и «фыба»
    без общих фраз сближаются контекстом встреч). Честные пределы:
    меньше MEANING_MEET встреч или слабый вектор — None («смысла ещё
    мало», не выдумка); своё слово и внутренние токены само-моделей
    исключены (пространство имён не протекает в ответы смысла).
    Порог MEANING_MEET живёт у модели (embed) — правило меры, не
    словаря; порог нормы MIN_NORM тоже.
    """
    index = model._vocab.get(word)
    if index is None:
        return None
    if seen(model, word) < model.meaning_meet:
        return None
    own = model._vec_in[index]
    own_norm = math.sqrt(sum(one * one for one in own))
    if own_norm < model.min_norm:
        return None
    ranked = []
    for other_index, other in enumerate(model._words):
        if other_index == index or is_internal(other):
            continue
        row = model._vec_in[other_index]
        row_norm = math.sqrt(sum(one * one for one in row))
        if row_norm < model.min_norm:
            continue
        dot = sum(one * two for one, two in zip(own, row))
        ranked.append((dot / (own_norm * row_norm), other))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    return [other for _score, other in ranked[:limit]]


def _key(stem: str) -> str:
    """Ключ сравнения корней: без мягкого знака и «й» на конце.

    «тюлен» и «тюлень» — один ключ: ь/й не держат смысла корня
    (морфология их не отщепляет, а падежная форма без них живёт).
    """
    return stem.rstrip("ьй")


# Слова живой речи пользователя: потолок набора (превысившие его слова
# не запоминаются — прецедент VOCAB_CAP: память конечна, честно названа
# числом; сам набор заведомо меньше словаря модели).
USER_CAP = 8192

# Потолок списка кандидатов продолжения: полный ранжированный список
# нужен потребителям порождения (embedspeak), а не мере (TOP=3 у
# foresee); потолок назван числом — список не лекция (прецедент TOP).
CANDIDATE_CAP = 32


def note_user(model, words) -> None:
    """Помнит слова живой речи пользователя (этап 190).

    Этап 190 (порождение из нейро-основы): догадка продолжением
    строится ТОЛЬКО словами пользователя — слова собственных ответов
    (шаблоны «верного ответа», «нечего ответить») в догадку не
    протекают (ветвь не кормит сама себя, прецедент — изоляция
    потоков этапа 188). Слова запоминает hear живой речи и консолидация
    журнала (learn_history) — teach само-моделей сюда НЕ пишет:
    речь пользователя и ответы программы — разные потоки одного
    словаря. Соревнование с вектором не нужно: это честная книга
    происхождения слов, не мера.
    """
    for word in words:
        if word not in model._user_words \
                and len(model._user_words) < USER_CAP:
            model._user_words[word] = None


def heard_user(model, word: str) -> bool:
    """Слово говорил пользователь живой речью (не ответы программы)."""
    return word in model._user_words


def candidates(model, context: List[str],
               limit: int = CANDIDATE_CAP) -> List[str]:
    """Полный ранжированный список продолжений контекста (этап 190).

    Отличие от foresee (прогноза-меры): та возвращает ТОП-3 для честной
    сверки, и все три могут оказаться эхом — уже сказанными словами
    контекста (живая проба этапа 190: догадка обрывалась на одном слове,
    хотя продолжения были); ПОРОЖДЕНИЮ нужен весь список кандидатов —
    потребитель отфильтрует повторы сам. Ранжирование то же (скалярное
    произведение скрытого слоя с выходными векторами, при равенстве —
    алфавит, детерминизм), кандидаты — слова индекса продолжений,
    внутренние токены само-моделей не служат (публичная поверхность).
    """
    from . import embedtrain  # окно контекста — то же, что у движка

    hidden = model._trainer.hidden(model, context)
    if hidden is None:
        return []
    votes = {}
    for word in context[-embedtrain.CONTEXT:]:
        for other in model._follows.get(word, {}):
            if is_internal(other) or other in votes:
                continue
            row = model._vec_out[model._vocab[other]]
            votes[other] = sum(one * two
                               for one, two in zip(hidden, row))
    ranked = sorted(votes.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, _score in ranked[:limit]]
