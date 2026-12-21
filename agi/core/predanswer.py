# -*- coding: utf-8 -*-
"""Ответ свойственного вопроса — вынесен из predicatehear (гигиена
потолка 500 строк этапом 360; прецедент — stateways/stated этапа 353:
перенос дословный, поведение и тексты побитово прежние, старые
вызовы живут переэкспортом predicatehear).

Кирпичики (по методике: вход, выход, функция):

- predicate_answer(фраза, состояние) -> (текст, причина,
  уверенность) / None — ответ на «море какое?» сканом фактов
  свойств предмета (вопросы + отрицания «море не синее»);
- _predicate_tail(ключ, предмет, состояние) -> свойство / None —
  свойство из ключа факта: хвост после предмета — ровно одно
  слово без «это», причин и выученных связей.

Потребители прежние: tailask (вопрос свойства), проверки этапов
263/264/266 (через переэкспорт predicatehear.predicate_answer).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import roleparse, text
from .state import AppState
from . import triples  # noqa: F401 — переэкспорт для кирпичика ниже


def predicate_answer(phrase: str, state: AppState
                     ) -> Optional[Tuple[str, str, str]]:
    """Ответ свойственного вопроса фактами свойств: (текст,
    причина, уверенность) / None.

    Вопрос «море какое?», «кот какие?» (questionspot.property_ask —
    свойственная форма) спрашивает СВОЙСТВА подлежащего. Ответ —
    скан фактов памяти: ключи, начинающиеся предметом вопроса
    (голова без формы — «море »), чей хвост после предмета — одно
    слово-свойство без связей и «это» (ключ «море синее» = хвост
    «синее»; ключ «море это вода» — тройка, не свойство — молчит;
    ключ «акула дышит жабрами» — связь, раскладывается известной
    связью — молчит). ЭТАП 266: ключи-отрицания («море не
    синее» — predicatenegate.negative_tail) отвечают «не
    «синее»» — знание о том, чего НЕТ, тоже ответ. Пусто — None:
    зона живёт, зов научить прежний. Несколько свойств —
    перечисляются все (два свойства одного предмета не спорят:
    «море синее» + «море тёплое» — оба правда).
    """
    from . import predicatenegate, questionspot  # лениво

    words = text.normalize(phrase).split()
    if not questionspot.property_ask(words):
        return None
    head = words[:-1]
    while head and head[0] in roleparse.FILLERS:
        head = head[1:]
    if not head:
        return None
    subject = " ".join(head)
    found: List[str] = []
    for key, _value in state.memory.items():
        rest = _predicate_tail(key, subject, state)
        if rest is not None:
            found.append("«{}»".format(rest))
            continue
        negative = predicatenegate.negative_tail(key, subject)
        if negative is not None:
            found.append("не «{}»".format(negative))
    if not found:
        return None
    return ("{} — {} (из разговора).".format(
                subject, " и ".join(found)),
            "свойство из памяти: {} — {}".format(
                subject, ", ".join(found)),
            "скорее уверен")


def _predicate_tail(key: str, subject: str,
                    state: AppState) -> Optional[str]:
    """Свойство из ключа факта: хвост после предмета / None.

    Ключ обязан начинаться предметом «X …» и хвост после него —
    ровно ОДНО слово без связи «это» и выученных связей: ключ
    «море синее» → «синее». Ключ-тройка («море это вода»), ключ
    связи («акула дышит жабрами»), ключ причины (с оборотом
    «потому что»), отрицание («море не синее») — не свойство
    (None): их дороги свои. Чистый предикат: одна проверка —
    один смысл.
    """
    from . import causelisten, relatenegate, relationlisten  # лениво

    prefix = subject + " "
    if not key.startswith(prefix):
        return None
    rest = key[len(prefix):].strip()
    if not rest or " " in rest:
        return None  # хвост пуст или длиннее слова — не свойство
    if rest == triples.LINK or rest == relatenegate.NOT:
        return None  # тройка или отрицание — не свойство
    if (" " + causelisten.CAUSE_MARKS[0] + " ") in (" " + key + " "):
        return None  # ключ причины — знание своей ветви
    known = relationlisten.parse_known(key.split(), state.relations)
    if known is not None:
        return None  # ключ раскладывается связью — не предикат
    return rest
