# -*- coding: utf-8 -*-
"""Тексты ответов кросс-модального поиска (гигиена этапа 225).

Вынесено из crossmodal.py по потолку строк методики (506 — лимит
500; прецеденты — visiontalk.py из visionmind.py, opinionhear.py
и analogyshow.py этапа 218): crossmodal.py — поиск по смыслу
(кандидаты, похожесть, порядок), ЗДЕСЬ живут ТЕКСТЫ ОТВЕТОВ:
пустой опыт, субъект без смысла, «похожего не нашлось», показ
сущности строкой и найденное в ответ целиком. Публичные имена
прежние: crossmodal делегирует, тексты до буквы прежние (проверки
этапов 153–225 зовут crossmodal.* — через переэкспорт).

Кирпичики модуля (по методике: вход, выход, функция):

- _experience_line(state, классы) -> строка — карта опыта
  восприятия для честного «не нашлось»;
- no_experience_reply() -> (текст, причина, уверенность) — опыт
  восприятия пуст: искать не в чем, честно сказано;
- no_links_reply(подпись, ствол, state, классы) -> тройка —
  субъект без связей в опыте: не по чему искать;
- not_found_reply(подпись, state, классы) -> тройка — опыт есть,
  похожего не нашлось: карта опыта и путь научить;
- line(модальность, имя, хвост) -> строка — показ сущности
  скобкой: «картинка «кот4» (кот)»;
- found_reply(подпись, находки) -> тройка — найденное одним
  ответом с честной пометкой «вывод, не факт».
"""
from __future__ import annotations

from typing import Dict, List, Tuple

from .state import AppState


def _experience_line(state: AppState,
                     classes: Dict[str, List[str]]) -> str:
    """Что есть в опыте восприятия — для честного «не нашлось»."""
    parts: List[str] = []
    if classes:
        parts.append("классы картинок: {}".format(", ".join(classes)))
    if state.videolib.count():
        parts.append("видео: {}".format(state.videolib.count()))
    if state.soundlib.count():
        parts.append("звуки: {}".format(state.soundlib.count()))
    if not parts:
        return ""
    return " Мой опыт восприятия: {}.".format("; ".join(parts))


def no_experience_reply() -> Tuple[str, str, str]:
    """Совсем пустой опыт: искать не в чем — честно сказано."""
    return ("Искать похожее мне пока не в чем: картинок, видео "
            "и звуков я ещё не видел. Положите их в папку опыта "
            "(data/опыт) — и поиск по смыслу заработает.",
            "кросс-модальный поиск: опыта восприятия нет",
            "не уверен")


def no_links_reply(subject_label: str, stem: str,
                   state: AppState,
                   classes: Dict[str, List[str]]) -> Tuple[str, str, str]:
    """Субъект без смысла: у имени нет связей в опыте — не по чему искать."""
    known = _experience_line(state, classes)
    reply = ("Похожее на {} мне искать не по чему: связей с этим именем "
             "в моём опыте нет. Скажите «{} это …» — и поиск "
             "заработает.{}".format(subject_label, stem, known))
    return reply, "кросс-модальный поиск: у субъекта нет смысла", \
        "не уверен"


def not_found_reply(subject_label: str, state: AppState,
                    classes: Dict[str, List[str]]) -> Tuple[str, str, str]:
    """Опыт есть, похожего не нашлось: карта опыта и путь научить."""
    known = _experience_line(state, classes)
    invite = (" Классы картинок мне ещё не назвали — скажите "
              "«имя это …», и я начну искать похожее."
              if not classes else "")
    reply = ("Похожего на {} по смыслу не нашлось: в моём опыте нет "
             "слов, встречавшихся рядом и с ним, и с другими предметами."
             "{}{} Расскажите, что с чем связано, — связи появятся "
             "сами.".format(subject_label, known, invite))
    return reply, "кросс-модальный поиск: похожего не нашлось", \
        "не уверен"


def line(kind: str, name: str, tail: str) -> str:
    """Показ сущности одной скобкой: «картинка «кот4» (кот)».

    tail — смысловой центр («кот» / «сцены: кот» / «гром — услышала
    в смысле» / «» для звука без узнавания: честный звук показы-
    вается именем).
    """
    return "{} «{}»{}".format(kind, name,
                              " ({})".format(tail) if tail else "")


def found_reply(subject_label: str,
                lines: List[str], top_detail: str) -> Tuple[str, str, str]:
    """Найденное одним ответом: подпись, показы, причина похожести.

    Честная пометка протокола поля (этап 150): ассоциация — не
    знание, ответ «вывод, не факт», уверенность «не уверен», причина
    названа точной строкой похожести сильнейшей находки.
    """
    reply = ("Похожее на {}: {}. Это поиск по смыслу из всего "
             "моего опыта — вывод, не факт.".format(
                 subject_label, "; ".join(lines)))
    reason = "кросс-модальный поиск по смыслу: {}".format(top_detail)
    return reply, reason, "не уверен"
