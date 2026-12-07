# -*- coding: utf-8 -*-
"""Наследование признаков по спискам: «города = москва париж берлин» (этап 54, R2 — шаг 2).

Гигиена лимита строк этапа 149: семья кирпичиков наследования
(inherit, inherit_reply) переехала сюда из triples.py (504 строки —
над потолком 500 методики) по прецеденту рефлексов, вынесенных из
mind.py: код не менялся ни на строчку, только адрес — поведение
то же дословно (проверки этапа 54 зовут прежний путь
triples.inherit — реэкспорт ниже в triples.py).

Ступень R2 — шаг 2: слово без факта стоит в списке (значении чужого
факта), и у соседей из этого списка есть тройки «сосед это Y»
с ОДНИМ и тем же Y — значит, и наше слово, вероятно, «это Y»:
признак наследуется от соседей по списку. «города = москва париж
берлин» + «москва это город» + «париж это город» → берлин наследует
«город» (два соседа-свидетеля: одного мало — совпадение, два —
закономерность; прецедент порога — analogy.MIN_PEERS).

Импорт lookup — ленивый, внутри функций (прецедент — codemap.
map_text): triples.py переэкспортирует эту семью на верхнем
уровне, прямые импорты в обе стороны создали бы цикл; ленивый
импорт разрывает его без изменения поведения.

Модуль маленький и самостоятельный: знает text и Memory — ни про
консоль, ни про хранение.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import text
from .memory import Memory


def inherit(memory: Memory, word: str) -> Optional[Tuple[str, str, str, List[str]]]:
    """Признак слова по наследованию: (признак, ключ списка, значение, соседи) / None (этап 54).

    Ступень R2 — шаг 2: слово без факта стоит в списке (значении
    чужого факта), и у соседей из этого списка есть тройки «сосед
    это Y» с ОДНИМ и тем же Y — значит, и наше слово, вероятно, «это
    Y»: признак наследуется от соседей по списку. «города = москва
    париж берлин» + «москва это город» + «париж это город» → берлин
    наследует «город» (два соседа-свидетеля: одного мало — совпадение,
    два — закономерность; прецедент порога — analogy.MIN_PEERS).
    None — у слова есть факт, нет списка с ним, соседей с тройками
    меньше двух или признак соседей не один (не угадывать, чей
    признак наследуется). Соседи идут в порядке списка; слово
    исключается из своих соседей.
    """
    from .triples import lookup  # лениво: triples переэкспортирует нас

    key = text.normalize(word)
    if not key or memory.get_fact(key) is not None:
        return None
    for list_key, list_value in memory.items():
        value_words = text.normalize(list_value).split()
        if key not in value_words:
            continue
        features: dict = {}
        for other in value_words:
            if other == key:
                continue
            # Сосед из списка — субъект тройки (lookup), а не ключ:
            # тройка «москва это город» живёт под ключом «москва это
            # город», а соседа зовут «москва».
            found = lookup(memory, other)
            if found is None:
                continue
            _x, y, _kind = found
            features.setdefault(y, []).append(other)
        for y, peers in features.items():
            if len(peers) < 2:
                continue
            return y, list_key, list_value, peers
    return None


def inherit_reply(memory: Memory, word: str) -> Optional[Tuple[str, str, str]]:
    """Ответ по наследованию: (текст, причина, уверенность) / None (этап 54).

    «Берлин — это город — по наследованию: он в списке «города»
    с москвой и парижем, а оба — города (мои тройки). Вывод, не факт;
    если верно — просто скажите мне: «берлин это город …»»
    (этап 80 — подсказка зовёт путь потока, не команду). Уверенность —
    «не уверен»: наследование — вывод из структуры, а не прямое
    знание. Строится на inherit; None — наследования нет.
    """
    found = inherit(memory, word)
    if found is None:
        return None
    key = text.normalize(word)
    feature, list_key, list_value, peers = found
    peers_text = " и ".join("«{}»".format(peer) for peer in peers)
    reply = ("«{}» — это {} — по наследованию: он в списке «{} = {}» "
             "с {}, а каждое из них — {}. Вывод, не факт; если верно — "
             "просто скажите мне: «{} это {}»."
             .format(key, feature, list_key, list_value, peers_text,
                     feature, key, feature))
    reason = ("наследование по структуре: «{}» из списка «{}» с соседями "
              "— каждое «это {}»".format(key, list_key, feature))
    return reply, reason, "не уверен"
