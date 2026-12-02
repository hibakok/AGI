# -*- coding: utf-8 -*-
"""Вывод по аналогии: общий признак соседей слова по списку (этап 33).

Кирпичик уровня 8 «Глобальных планов» — обобщение знаний: из фактов
«москва = столица россии» и «париж = столица франции» виден общий
признак «столица». Если малознакомое слово стоит в одном списке
с несколькими такими ключами (ваш факт «города = москва париж
берлин»), Агни честно предлагает гипотезу: возможно, и это слово —
такой же. Гипотеза всегда помечена «вывод по аналогии» и никогда
не выдаёт себя за факт: она зовёт научить («запомни берлин =
столица …»), а не подменяет знание.

Два момента показа (прецедент — кандидат-правило этапов 25–27):

- дописывается к ответу по обратной цепочке (addition): «что такое
  берлин» уже слышит, где слово встречается в памяти, — гипотеза
  добавляет к этому закономерность соседей;
- отдельный ответ (reply), когда обратная цепочка не нашлась
  (многословная фраза без совпадения) — последняя надежда перед
  запасным ответом, после знакомых слов (этап 12).

Правила честности:

- признак ключа — первое слово значения его факта («москва = столица
  россии» -> «столица»): так в значениях живёт категория;
- соседи — слова из одного значения факта, где стоит незнакомое слово
  (один список — одно наблюдение; списки не смешиваются);
- гипотеза требует MIN_PEERS соседей с одним признаком: один сосед —
  совпадение, два — закономерность;
- у самого слова факта быть не должно — иначе оно отвечает само,
  и гипотеза не нужна.

Модуль маленький и самостоятельный: знает только память (Memory)
и текст (text) — ни про консоль, ни про хранение.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import text
from .memory import Memory
from .wordfacts import _key_words

# Сколько соседей с общим признаком достаточно для гипотезы:
# один сосед — совпадение, два — закономерность.
MIN_PEERS = 2


def feature(memory: Memory, key: str) -> Optional[str]:
    """Признак ключа: первое слово значения его факта / None.

    «москва = столица россии» -> «столица», «париж = столица франции»
    -> «столица»: первый признак, по которому ключи похожи. Нет факта
    или значение пустое — признака нет (None).
    """
    value = memory.get_fact(text.normalize(key))
    if not value:
        return None
    words = text.normalize(value).split()
    return words[0] if words else None


def hypothesis(memory: Memory, word: str) -> Optional[Tuple[str, List[str], str, str]]:
    """Гипотеза о слове: (признак, соседи, ключ списка, значение) / None.

    Слово без собственного факта стоит в списке (значении чужого
    факта), и у соседей из этого списка один признак (feature) —
    похоже, что и наше слово с ним. Соседи идут в порядке списка —
    порядок устойчив от запуска к запуску. None — у слова есть свой
    факт (оно отвечает само), нет списка с ним, или соседей с общим
    признаком меньше MIN_PEERS.
    """
    key = text.normalize(word)
    if not key or memory.get_fact(key) is not None:
        return None
    for list_key, list_value in memory.items():
        value_words = text.normalize(list_value).split()
        if key not in value_words:
            continue
        features: Dict[str, List[str]] = {}  # признак -> соседи с ним
        seen = set()
        for other in value_words:
            if other == key or other in seen:
                continue
            seen.add(other)
            other_feature = feature(memory, other)
            if other_feature is None:
                continue
            features.setdefault(other_feature, []).append(other)
        for other_feature, others in features.items():
            if len(others) >= MIN_PEERS:
                return (other_feature, others, list_key, list_value)
    return None


def _both_word(count: int) -> str:
    """«обоих» / «всех»: согласование числа соседей в тексте гипотезы.

    Кирпичик русской грамматики (как learn._times_word): у двух соседей
    признак «у обоих», у трёх и больше — «у всех».
    """
    return "обоих" if count == 2 else "всех"


def _tail(word: str, feature: str) -> str:
    """Хвост гипотезы — один на оба момента показа (этап 33).

    «Возможно, и «берлин» — столица? Вывод по аналогии, не факт;
    если верно — научите: «запомни берлин = столица …»» — один текст
    для дописывания к ответу обратной цепочки и для отдельного ответа
    (прецедент — group_line: один текст на все места показа).
    """
    return ("Возможно, и «{}» — {}? Вывод по аналогии, не факт; "
            "если верно — научите: «запомни {} = {} …»."
            .format(word, feature, word, feature))


def _addition_text(word: str, found: Tuple[str, List[str], str, str]) -> str:
    """Текст гипотезы для дописывания к ответу обратной цепочки.

    found — результат hypothesis (признак, соседи, ключ списка,
    значение). «Кстати, слова «москва» и «париж» из этого списка —
    с признаком «столица»: возможно, и «берлин» — столица? …» —
    соседям встреченного списка общий признак, Агни сам замечает
    закономерность и честно помечает её выводом.
    """
    word_key = text.normalize(word)
    feature_word, peers, _list_key, _list_value = found
    peers_text = " и ".join("«{}»".format(peer) for peer in peers)
    return ("Кстати, слова {} из этого списка — с признаком «{}». {}"
            .format(peers_text, feature_word, _tail(word_key, feature_word)))


def addition(memory: Memory, word: str) -> str:
    """Гипотеза строкой для ответа обратной цепочки: «» — гипотезы нет.

    Дописывается к «слово встречается в памяти» (core/facts.py,
    reverse_reply): соседям встреченного списка общий признак —
    Агни сам замечает закономерность и честно помечает её выводом.
    """
    found = hypothesis(memory, word)
    if found is None:
        return ""
    return _addition_text(word, found)


def enrich(memory: Memory, reply: str, reason: str,
           word: str) -> Tuple[str, str]:
    """Дописывает гипотезу к ответу и причине обратной цепочки (этап 33).

    Момент показа «что такое берлин» уже отвечал, где слово
    встречается в памяти, — гипотеза добавляет закономерность соседей
    в ответ, а «почему» называет её выводом: причина получает
    «(+ вывод по аналогии: «берлин» — столица)». Гипотезы нет —
    ответ и причина возвращаются как были. Уверенность не меняется:
    главный источник ответа — обратная цепочка, гипотеза — добавка.
    """
    found = hypothesis(memory, word)
    if found is None:
        return reply, reason
    word_key = text.normalize(word)
    addition_text = _addition_text(word_key, found)
    reason = ("{} (+ вывод по аналогии: «{}» — {})"
              .format(reason, word_key, found[0]))
    return reply + "\n" + addition_text, reason


def reply(memory: Memory, word: str) -> Optional[Tuple[str, str, str]]:
    """Отдельный ответ-гипотеза: (текст, причина, уверенность) / None.

    «Про «берлин» факта у меня нет, но слова «москва» и «париж» стоят
    с ним в одном списке (ваш факт «города = москва париж берлин») —
    и у обоих признак «столица». Возможно, и «берлин» — столица? …».
    Уверенность — «не уверен»: гипотеза честно слабее факта.
    None — гипотезы нет (см. hypothesis).
    """
    found = hypothesis(memory, word)
    if found is None:
        return None
    word_key = text.normalize(word)
    feature_word, peers, list_key, list_value = found
    peers_text = " и ".join("«{}»".format(peer) for peer in peers)
    text_reply = (
        "Про «{}» факта у меня нет, но слова {} стоят с ним в одном "
        "списке (ваш факт «{} = {}») — и у {} признак «{}». {}"
        .format(word_key, peers_text, list_key, list_value,
                _both_word(len(peers)), feature_word,
                _tail(word_key, feature_word))
    )
    reason = "вывод по аналогии: {} — «{}» из одного списка с «{}»".format(
        peers_text, feature_word, word_key)
    return text_reply, reason, "не уверен"


def phrase_reply(phrase: str, memory: Memory) -> Optional[Tuple[str, str, str]]:
    """Гипотеза по словам фразы: первое подходящее слово / None.

    Кирпичик для мышления (core/mind.py): делит фразу на осмысленные
    слова (тот же отбор, что у знакомых слов — wordfacts._key_words:
    стоп-слова и короткие не проверяются) и пробует гипотезу по
    каждому в порядке фразы. Первая найденная — ответ (дальше
    перебирать незачем: одна гипотеза на фразу). None — гипотезы
    ни по одному слову нет.
    """
    for word in _key_words(phrase):
        found = reply(memory, word)
        if found is not None:
            return found
    return None
