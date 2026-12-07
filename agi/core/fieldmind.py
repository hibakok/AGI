# -*- coding: utf-8 -*-
"""Вопросы к ассоциативному полю: похожесть и связи слов из опыта (этап 150).

Ветвь мышления над полем (прецедент — visionmind/soundmind над своими
хранилищами): узнаёт два оборота вопроса и отвечает выученными
связями — до знакомых слов (пользователь спросил именно про связи:
это точный спрос, а не периферия встречаемости).

- «чем похожи X и Y» / «что общего у X и Y» — общие ассоциаты двух
  предметов: слова, встречавшиеся в опыте рядом с обоими. Так
  «москва» и «париж» дают «столица» — вывод, которого не даёт ни
  одна строковая ветвь (аналогия требует списков, факт — точного
  совпадения): похожесть понимается по употреблению, как у человека;
- «с чем связано X» / «какие ассоциации у X» — профиль предмета:
  с какими словами он встречался рядом в опыте;
- «как связаны X и Y» / «что связывает X и Y» — ЦЕПОЧКА ассоциаций:
  путь по графу поля до трёх шагов (шаг 4 столпа, разрыв 6 разбора:
  вывод был ограничен соединением ровно двух фактов — путь любой
  длины под потолком честности).

Честность ответа: ассоциация — не знание. Вес — число встреч рядом
(«столица (3 встречи рядом)»), пометка «вывод, не факт» — в тексте
ответа, уверенность «не уверен», источник — «ассоциативное поле»
(статистика методов считает его отдельным видом ответа). Пустое
поле отвечает честным «нет ассоциаций» и зовёт рассказать — опыт
пополнит связи сам, без команд.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import field, text
from .state import AppState

# Обороты вопроса — общие с полем (field.COMMON_LEADS / field.LINK_LEADS /
# field.PATH_LEADS): один источник правды, чтобы наблюдение поля и разбор
# мышления не разошлись.
COMMON_LEADS = field.COMMON_LEADS
LINK_LEADS = field.LINK_LEADS
PATH_LEADS = field.PATH_LEADS

# Сколько показывать связей/общих слов в одном ответе: потолок поля
# (field.TOP_LIMIT); здесь — своя строка, чтобы текст ответа не зависел
# от внутренностей поля (изоляция ветвей: field — хранение, fieldmind — речь).
SHOW_LIMIT = 5


def is_question(phrase: str) -> bool:
    """Оборот вопроса к полю — общее имя field.is_question (для мышления).

    Мышление спрашивает перед делением составного вопроса: «чем
    похожи X и Y» — цельный вопрос о поле, «и» в нём — часть спроса,
    а не разделитель (прецедент этапа 106 — факт и высказывание
    главнее догадки о составном вопросе).
    """
    return field.is_question(phrase)


def _words(part: str) -> List[str]:
    """Слова предмета вопроса: нормализация без служебных слов поля."""
    return [word for word in text.normalize(part).split()
            if word not in field.FILLER]


def _question(phrase: str):
    """Разбирает оборот вопроса о поле или None.

    («общее», слова первого, слова второго) / («связи», слова) / None.
    Не узнанный оборот — None: поле отвечает только на свой прямой
    спрос (как сводка и карта незнания узнают свои обороты), чужие
    фразы уходят дальше по порядку мышления — ни одна ветвь не
    перехватывает чужое.
    """
    norm = text.normalize(phrase)
    for lead in PATH_LEADS:
        if not norm.startswith(lead):
            continue
        rest = norm[len(lead):]
        if " и " in rest:
            first, second = rest.split(" и ", 1)
            left, right = _words(first), _words(second)
            if left and right:
                return "путь", left, right
        return None
    for lead in COMMON_LEADS:
        if not norm.startswith(lead):
            continue
        rest = norm[len(lead):]
        if " и " in rest:
            first, second = rest.split(" и ", 1)
            left, right = _words(first), _words(second)
            if left and right:
                return "общее", left, right
        return None
    for lead in LINK_LEADS:
        if norm.startswith(lead):
            words = _words(norm[len(lead):])
            if words:
                return "связи", words, None
    return None


def _times(count: int) -> str:
    """Число встреч рядом человеческим словом: 1 встреча, 2 встречи, 5 встреч."""
    if count % 10 == 1 and count % 100 != 11:
        return "{} встреча рядом".format(count)
    if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        return "{} встречи рядом".format(count)
    return "{} встреч рядом".format(count)


def _line(words: List[Tuple[str, int]]) -> str:
    """Строка показа связей: «столица (3 встречи рядом), город (2 …)»."""
    return ", ".join("{} ({})".format(word, _times(count))
                     for word, count in words[:SHOW_LIMIT])


def _common_reply(state: AppState, first: List[str],
                  second: List[str]) -> Tuple[str, str, str]:
    """Ответ об общем двух предметов: общие ассоциаты и прямая связь."""
    shared = state.field.common(first, second)
    direct = state.field.related(first, second)
    if not shared and not direct:
        reply = ("Не вижу, чем «{}» и «{}» похожи: в моём опыте их слова "
                 "не встречались рядом с одними и теми же словами. "
                 "Расскажите про них — ассоциации появятся сами."
                 .format(" ".join(first), " ".join(second)))
        return reply, "ассоциативное поле: общего не нашлось", "не уверен"
    parts = []
    if shared:
        parts.append("Похожи через: {} — слова, встречавшиеся в моём опыте "
                     "рядом с обоими".format(_line(shared)))
    if direct:
        parts.append("и даже рядом друг с другом они встречались "
                     "({})".format(_times(direct)))
    reply = "{}. Это мои ассоциации — вывод, не факт.".format(
        ", ".join(parts))
    return reply, "ассоциативное поле: общее по совместной встречаемости", \
        "не уверен"


def _links_reply(state: AppState, words: List[str]) -> Tuple[str, str, str]:
    """Ответ о связях предмета: ближайшие ассоциаты поля с числом встреч."""
    row = []
    for word in words:
        for other, weight in state.field.associates(word):
            known = [item for item in row if item[0] == other]
            if known:
                row[row.index(known[0])] = (other, known[0][1] + weight)
            else:
                row.append((other, weight))
    row.sort(key=lambda item: (-item[1], item[0]))
    if not row:
        reply = ("У меня пока нет ассоциаций со словом «{}»: оно ещё не "
                 "встречалось в моём опыте рядом с другими словами. "
                 "Расскажите — и связи появятся сами.".format(" ".join(words)))
        return reply, "ассоциативное поле: связей ещё нет", "не уверен"
    reply = ("Со словом «{}» в моём опыте чаще всего встречаются рядом: {} "
             "— мои ассоциации по совместной встречаемости, вывод, не факт."
             .format(" ".join(words), _line(row)))
    return reply, "ассоциативное поле: связи по совместной встречаемости", \
        "не уверен"


def _path_reply(state: AppState, first: List[str],
                second: List[str]) -> Tuple[str, str, str]:
    """Ответ о пути между предметами: цепочка ассоциаций по графу поля.

    Первый вывод НАД полем (шаг 4 столпа «Единое семантическое
    пространство», разрыв 6 разбора: вывод был ограничен соединением
    ровно двух фактов): поиск в ширину соединяет предметы цепочкой
    совместной встречаемости любой длины до потолка — «москва»
    и «париж» через «столица». Прямая встреча (один шаг) и общее
    слово названы своими словами; пути нет — честное «не нашлось»
    с путём рассказать: связи появятся сами.
    """
    chain = state.field.path(first, second)
    one, two = " ".join(first), " ".join(second)
    if chain is None:
        reply = ("Пути между «{}» и «{}» в моём опыте не нашлось: их слова "
                 "не встречались рядом — даже через два-три слова. "
                 "Расскажите про них — связи появятся сами.".format(one, two))
        return reply, "ассоциативное поле: пути не нашлось", "не уверен"
    if len(chain) == 1:
        reply = ("«{}» и «{}» связывает само слово «{}» — оно есть у обоих."
                 .format(one, two, chain[0]))
        return reply, "ассоциативное поле: общее слово", "не уверен"
    steps = len(chain) - 1
    if steps == 1:
        reply = ("«{}» и «{}» встречались рядом в моём опыте — мои "
                 "ассоциации, вывод, не факт.".format(one, two))
        return reply, "ассоциативное поле: прямая встреча", "не уверен"
    middle = " — ".join(chain[1:-1])
    reply = ("«{}» и «{}» связаны через: {} ({} шага) — мои ассоциации "
             "по совместной встречаемости, вывод, не факт.".format(
                 one, two, middle, steps))
    return reply, "ассоциативное поле: путь по совместной встречаемости", \
        "не уверен"


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ вопросом к полю: (ответ, причина, уверенность) или None.

    Сначала синхронизирует поле с памятью фактов (лениво: обычный
    диалог факт-частью не платит, вопрос — платит один раз), потом
    отвечает по виду спроса. Порядок мышления зовёт после рефлексов
    и до знакомых слов: прямой спрос о связях точнее периферии.
    """
    question = _question(phrase)
    if question is None:
        return None
    state.field.sync(state.memory)
    kind, first, second = question
    if kind == "общее":
        return _common_reply(state, first, second)
    if kind == "путь":
        return _path_reply(state, first, second)
    return _links_reply(state, first)
