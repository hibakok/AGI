# -*- coding: utf-8 -*-
"""Ценность пробела: что ценнее узнать, и точный вопрос по делу (этап 94, R9 — шаг 2).

Ступень R9 (docs/Лестница AGI.md): «система сама выбирает, что ценнее
узнать, и сама задаёт пользователю точный вопрос по делу». Шаг 1
(этап 92, unknownmap) собрал незнание в карту; этот шаг даёт незнанию
МЕРУ: не все пробелы равноценны, и вместо «научите меня чему-нибудь»
Агни выбирает самый ценный и формулирует по нему один точный вопрос.

Мера ценности — честная и из настоящих данных (ничего не выдумано):

- спрос (зоны): сколько слепых зон несут слово — спрашивали именно
  об этом; счётчик зоны честнее частоты (зона — нажим пользователя
  на неработающее место);
- связь (знание): слово связано с известным — стоит в списке
  (значении факта соседа) или в значении чужого факта; связный пробел
  ценнее изолированного: его закрытие сразу работает с остальным
  знанием (аналогия, наследование, цепочки);
- вопросы (журнал): слово звучало в вопросах этой встречи — тема
  живая, а не прошлогодняя.

score = спрос × 2 + связи + вопросы (спрос главный — это прямой
сигнал человека; связь и вопросы — поддержка). Порядок устойчив:
при равном счёте — алфавит.

Точный вопрос по делу (не «научите меня», а подтверждение): для
самого ценного слова пробела Агни строит гипотезу из ЗНАНИЯ — соседи
слова по списку с общим признаком (analogy.hypothesis, тот же
кирпичик, что у вывода по аналогии): «вы сказали, что москва и париж —
столицы; берлин тоже столица?» — да/нет подтверждается одной фразой,
и ответ сразу становится знанием (путь потока, R5). Гипотезы нет —
вопрос проще и честнее: «что такое X?» (спрашивали — назовите
прямо). Вопрос один и по одному слову: точность важнее охвата.

Моменты показа:

- баннер при старте (main.run): ценный пробел вместо безликой
  горячей зоны — Агни сам открывает встречу деловым вопросом;
- карта незнания (unknownmap): первый пробел карты получает меру
  и вопрос — незнание не просто перечислено, а ранжировано.

Контрпримеры (counterexamples) — не кандидаты: слово, чей вывод
отвергнут, честно не поднимается (этап 50). Анти-повтор: поднятое
в баннере слово запоминается (Insights.note) — повторная встреча
поднимает следующий пробел, а не тот же.

Модуль — ветвь мышления (как unknownmap): знает ядро (память, зоны,
журнал, контрпримеры, анти-повтор) и текст. Ни про консоль, ни про
хранение.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import analogy, text, triples
from .state import AppState

# Вес спроса в мере ценности: счётчик зон — прямой сигнал человека,
# он главнее связей и журнала (поддержка).
_DEMAND_WEIGHT = 2

# Сколько слов пробела показывать в карте незнания (этап 92 зовёт
# unknown_words; здесь — строка ценности для первого из них).
_TOP_SHOWN = 1


def _zones_word(count: int) -> str:
    """Слово «зона» в нужной форме после числа: 1 зона, 2 зоны, 5 зон.

    Кирпичик русской грамматики (та же арифметика, что у _times_word
    в unknownmap и _zones_count_word в console/learn: ядро не импортирует
    консоль — правило слоёв). Этап 95: починена вёрстка «спрос: 1 зон».
    """
    if count % 100 in (11, 12, 13, 14):
        return "зон"
    if count % 10 == 1:
        return "зона"
    if 2 <= count % 10 <= 4:
        return "зоны"
    return "зон"


def _word_connections(state: AppState, word: str) -> int:
    """Связи слова с известным: списки и значения, где оно стоит.

    Честная мера связности пробела: слово стоит в значении чужого
    факта (список «города = москва париж берлин» для «берлин») или
    в значении вообще (упоминание). Каждое вхождение — связь: чем
    больше мест знания трогает пробел, тем ценнее его закрыть
    (аналогия и цепочки сразу заработают). Считает по нормализованным
    словам значений; слово-само-ключ связью не считается (у него
    есть факт — оно не пробел).
    """
    connections = 0
    for key, value in state.memory.items():
        if key == word:
            continue
        if word in text.normalize(value).split():
            connections += 1
    return connections


def _word_questions(state: AppState, word: str) -> int:
    """Сколько вопросов этой встречи несут слово (живая тема).

    Журнал живёт одной строкой на реплику; вопросы этой встречи —
    те, что после последнего разделителя сессий (метка «=== сессия»,
    пишет start_session): тема, о которой спрашивали сегодня, живее
    прошлогодней. find_user возвращает и прошлые встречи (они
    помечены) — честная мера берёт только сегодняшние. Формы слов
    не ловятся — точное слово.
    """
    questions = 0
    for phrase, past in state.journal.find_user(limit=100):
        if past:
            continue
        if word in text.normalize(phrase).split():
            questions += 1
    return questions


def score(state: AppState, word: str) -> int:
    """Мера ценности пробела-слова: спрос × 2 + связи + вопросы.

    Все слагаемые — из настоящих данных (зоны, память, журнал),
    ни одно не выдумано. Слово со фактом — не пробел, мера 0
    (вызывающий такое слово не спрашивает, но честность меры
    не зависит от вызывающего).
    """
    if triples.word_fact(state.memory, word) is not None:
        return 0
    demand = 0
    for zone, _count in state.gaps.items():
        if word in text.normalize(zone).split():
            demand += 1
    return (_DEMAND_WEIGHT * demand
            + _word_connections(state, word)
            + _word_questions(state, word))


def best(state: AppState, skip: Optional[set] = None
         ) -> Optional[Tuple[str, int, int, int]]:
    """Самый ценный пробел: (слово, мера, спрос, связи) / None.

    Кандидаты — слова без фактов из фраз слепых зон (unknownmap.
    unknown_words — тот же отбор, ядро R9); контрпримеры и поднятые
    (skip — анти-повтор Insights) честно пропускаются. Порядок
    устойчив: мера (больше — выше), при равной — алфавит. None —
    пробелов нет вовсе (нет зон, или все слова зон со фактами,
    или всё поднято/отвергнуто).
    """
    from . import unknownmap

    if skip is None:
        skip = set()
    excluded = state.counterexamples.words()
    best_found: Optional[Tuple[str, int, int, int]] = None
    for word, zone_count in unknownmap.unknown_words(state):
        if word in skip or word in excluded:
            continue
        demand = 0
        for zone, _count in state.gaps.items():
            if word in text.normalize(zone).split():
                demand += 1
        value = score(state, word)
        candidate_tuple = (word, value, demand,
                           _word_connections(state, word))
        if best_found is None or value > best_found[1]:
            best_found = candidate_tuple
    return best_found


def question(state: AppState, word: str) -> str:
    """Точный вопрос по делу для пробела-слова (один, не список).

    Гипотеза есть (соседи списка с общим признаком — analogy.
    hypothesis, тот же кирпичик, что у вывода по аналогии) — вопрос
    подтверждения: «вы сказали, что москва и париж — столицы;
    берлин тоже столица?». Гипотезы нет — прямой вопрос: «что такое
    X?». Путь ответа — поток (сказанное определение станет знанием,
    R5): вопрос кончается приглашением сказать одной фразой.
    """
    key = text.normalize(word)
    found = analogy.hypothesis(state.memory, key,
                               exclude=state.counterexamples.words())
    if found is not None:
        feature, peers, list_key, _list_value = found
        peers_text = " и ".join("«{}»".format(peer) for peer in peers)
        return ("Вы сказали, что {} — {}; а «{}» тоже {}? "
                "Просто скажите «да» или верное определение — я запомню."
                .format(peers_text, feature, key, feature))
    return ("Что такое «{}»? Спрашивали, а ответа у меня нет — "
            "просто скажите определение, я запомню из разговора."
            .format(key))


def line(state: AppState, skip: Optional[set] = None) -> str:
    """Строка о самом ценном пробеле для баннера и карты: «» — нет.

    Формат: «Самый важный мой пробел: «X» (мера: спрос N зон, связи M)»
    + точный вопрос по делу. Пустая строка — пробелов нет: показ
    честно молчит. Поднятое слово запоминается здесь же (Insights.note
    — анти-повтор, как у кандидата-факта): следующая встреча поднимет
    другой пробел.
    """
    found = best(state, skip=skip)
    if found is None:
        return ""
    word, value, demand, connections = found
    state.insights.note(word)
    parts = ["спрос: {} {}".format(demand, _zones_word(demand))]
    if connections:
        parts.append("связи: {}".format(connections))
    head = ("Самый важный мой пробел: «{}» ({}).".format(
        word, ", ".join(parts)))
    return head + "\n" + question(state, word)


def top_lines(state: AppState, limit: int = _TOP_SHOWN) -> List[str]:
    """Строки ценности для карты незнания (этап 92 зовёт без лимита).

    Первый пробел карты получает меру и точный вопрос; limit = 0 —
    без строк (карта зовёт с 1). Анти-повтор здесь НЕ трогается:
    карта отвечает на вопрос «чего ты не знаешь» прямо, слово
    поднимается показом баннера (line) — двойной записи нет.
    """
    found = best(state)
    if found is None or limit <= 0:
        return []
    word, value, demand, connections = found
    parts = ["спрос: {} {}".format(demand, _zones_word(demand))]
    if connections:
        parts.append("связи: {}".format(connections))
    return ["— самый ценный: «{}» ({})".format(word, ", ".join(parts))]
