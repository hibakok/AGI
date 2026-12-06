# -*- coding: utf-8 -*-
"""Формы слов: ответы по фактам, найденным формой (гигиена этапа 136).

Семейство ответов «по форме слов» вынесено из core/facts.py по методике
«файл растёт — делим» (этап 136: правка петли R19 дополнила fact_lookup
и form_key индексом, и файл перешагнул лимит 500 строк; прецедент —
checks_views.py из checks_self.py этапа 114): здесь живут ответы,
которые строятся на ДОГАДКЕ о формах слов — многословная фраза
пословно по корню (form_phrase, этап 42) и синоним по форме слова
(synonym_form, этапы 39+48). Точный поиск по ключу, субъектам
и формам-корзинам остался в facts.py (fact_lookup, form_key) —
индекс этапа 136 ускоряет его, а догадки живут здесь, каждая
с честной пометкой и уверенностью не выше «скорее уверен».

Модуль — ветвь фактов: знает text, morph, facts (кирпичики ответа
fact_reply/downgrade/strip_question) и AppState — ни про консоль,
ни про хранение.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import morph, text
from .state import AppState


def form_phrase_lookup(phrase: str, state: AppState) -> Optional[Tuple[str, str, List[Tuple[str, str]]]]:
    """Факт по форме слов: (ключ, значение, формы) / None (этап 42).

    Морфология — шаг 6: этап 36 подобрал форму только одному слову,
    а многословный ключ честно молчал — «что такое столице франции»
    при факте «столица франции = париж» оставался без ответа, хотя
    каждое слово — форма слова ключа. Здесь фраза сравнивается
    с ключами пословно (общий кирпичик morph.match_words — тот же,
    что у уроков, этап 40): число слов то же, каждое слово точно
    или корнем, хоть одно — формой. Кандидат должен быть один: два
    и больше — честно None (правило «один кандидат»). Одно слово —
    дело form_lookup (этап 36).
    """
    from .facts import strip_question  # лениво: facts монтирует factforms

    key = strip_question(text.normalize(phrase))
    words = key.split()
    if len(words) < 2:
        return None  # одно слово подбирает форму form_lookup
    found: List[Tuple[str, str, List[Tuple[str, str]]]] = []
    for fact_key, fact_value in state.memory.items():
        forms = morph.match_words(words, text.normalize(fact_key).split())
        if forms is not None:
            found.append((fact_key, fact_value, forms))
    if len(found) != 1:
        return None
    fact_key, fact_value, forms = found[0]
    return fact_key, fact_value, key, forms


def form_phrase_reply(key: str, value: str, form: str,
                      forms: List[Tuple[str, str]],
                      state: AppState) -> Tuple[str, str, str]:
    """Ответ по факту, найденному по форме слов: (текст, причина, уверенность).

    Строится на fact_reply (цепочки и ссылки — как у прямого факта)
    с честной оговоркой: ««столице франции» — похоже на формы слов
    «столица франции», которые я знаю» — сначала оговорка, потом сам
    факт (form — спрашиваемая фраза целиком); причина называет формы
    пословно, уверенность — не выше «скорее уверен» (догадка
    о формах, а не точное знание).
    """
    from .facts import downgrade, fact_reply  # лениво (без цикла)

    reply, reason, confidence = fact_reply(key, value, state)
    forms_note = ", ".join("«{}» похожа на «{}»".format(one, word)
                           for one, word in forms)
    reply = ("«{}» — похоже на формы слов «{}», которые я знаю:\n{}"
             .format(form, key, reply))
    reason = "факт из памяти «{}» (по форме слов: {})".format(
        key, forms_note)
    return reply, reason, downgrade(confidence)


def synonym_form_lookup(phrase: str, state: AppState) -> Optional[Tuple[str, str, str, str]]:
    """Факт через синоним по форме слова: (ключ, значение, форма, словарное слово) / None (этап 39; многословно — этап 48).

    Морфология — шаг 4: прямой факт не нашёлся, формы среди ключей
    памяти тоже нет — слово пробует словарь синонимов по корню:
    «что такое столицей» с парой «москва = столица» и фактом «москва»
    найдёт факт через словарное слово «столица». Этап 48 (шаг 8):
    и многословная фраза — «что такое главному городу» с парой
    «столица = главный город» найдёт сторону «главный город» пословно
    по корню (Synonyms.form_pair) и через неё — факт «столица».
    Словарное слово приводит к синонимам (обычный lookup —
    транзитивность в подарок), и синонимов с фактами должен быть ровно
    один: два и больше — честно None (не угадать, чей факт «тот
    самый»). Идёт после формы ключа: прямой корень честнее словарного.
    """
    from .facts import strip_question  # лениво: facts монтирует factforms

    key = strip_question(text.normalize(phrase))
    if not key:
        return None
    pair_word = state.synonyms.form_pair(key)
    if pair_word is None:
        return None
    found: List[Tuple[str, str]] = []
    for synonym in state.synonyms.lookup(pair_word):
        for fact_key, fact_value in state.memory.items():
            if text.normalize(fact_key) == synonym:
                found.append((fact_key, fact_value))
    if len(found) != 1:
        return None
    fact_key, fact_value = found[0]
    return fact_key, fact_value, key, pair_word


def forms_word(form: str) -> str:
    """«форму слова» / «формы слов»: согласование числа слов (этап 48).

    Кирпичик русской грамматики (как paths_word): спрашивали одно
    слово — «форму слова», несколько — «формы слов». С этапа 65
    публичный (был _forms_word — появился второй потребитель: пометка
    форм многословного субъекта вопроса в roles.reply).
    """
    return "форму слова" if " " not in form else "формы слов"


def synonym_form_reply(key: str, value: str, form: str, synonym: str,
                       state: AppState) -> Tuple[str, str, str]:
    """Ответ по факту через синоним по форме слова: (текст, причина, уверенность).

    Строится на кирпичике fact_reply (цепочки и ссылки работают как
    у прямого факта) с честной оговоркой: сначала догадка о форме
    («столицей» — похоже на форму слова «столица», синонима «москва»
    по вашему словарю; несколько слов — «формы слов», этап 48),
    потом сам факт. Уверенность — не выше «скорее
    уверен» (догадка сразу о двух вещах: и о форме слова, и о синониме
    за ней). Причина честно называет всю цепочку догадки.
    """
    from .facts import downgrade, fact_reply  # лениво (без цикла)

    reply, reason, confidence = fact_reply(key, value, state)
    reply = ("«{}» — похоже на {} «{}», синонима «{}» "
             "по вашему словарю:\n{}"
             .format(form, forms_word(form), synonym, key, reply))
    reason = ("факт из памяти «{}» (по {}: «{}» {} на «{}» — "
              "синоним «{}»)"
              .format(key,
                      "форме слова" if " " not in form else "формам слов",
                      form,
                      "похожа" if " " not in form else "похоже",
                      synonym, key))
    return reply, reason, downgrade(confidence)
