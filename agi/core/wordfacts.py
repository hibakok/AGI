"""Поиск фактов по словам фразы (этап 12: самообучение 2; формы — этап 38).

Кирпичик docs/ROADMAP.md, этап 12. Когда мышление не нашло ни урока,
ни правила, ни факта на всю фразу, Агни не сдаётся сразу: он делит
фразу на слова и смотрит, какие из них ему всё же знакомы — есть ли
в памяти факт с таким ключом. Так «что такое красная планета» найдёт
факт про «планета», если он есть.

Правила честности:

- только слова достаточной длины (MIN_WORD_LEN) — короткие вроде «и»
  или «он» почти всегда есть в памяти и лишь засоряют ответ;
- стоп-слова (вопросные и связки) не считаются знанием — «что такое
  красная планета» проверяет слова «красная» и «планета», а не «что»;
- порядок ответа — порядок слов в фразе (так думает человек, слушая
  вопрос), не более MAX_WORDS фактов, чтобы ответ не превращался
  в список всей памяти;
- синонимы не работают тут по смыслу: фраза целиком уже пробовала
  синонимы в fact_lookup (core/facts.py) и не нашла — слово целиком
  тоже честно пробует словарь синонимов (возможно, у слова есть пара,
  которая приведёт к факту);
- форма слова (этап 38) — последний канал поиска: единственный ключ
  с тем же корнем (facts.form_key), честно с пометкой «похоже на форму
  слова»; два кандидата — не угадывается;
- цепочки не раскрываются: это не прямой ответ, а оглядка по знакомым
  словам (продолжения умышленно нет — сначала пусть факты будут прямыми).

Модуль маленький и самостоятельный: не знает ни про консоль, ни про
хранение — только про память (Memory), синонимы (Synonyms) и текст
(text). Мышление (core/mind.py) зовёт его последней надеждой перед
запасным ответом.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import facts, text
from .memory import Memory
from .synonyms import Synonyms

# Слово короче не проверяется: «и», «он», «бы» есть почти в любой фразе
# и почти в любой памяти — такой «знакомый» не помогает, а шумит.
MIN_WORD_LEN = 4

# Сколько знакомых слов показывать в ответе: длинные списки утомляют,
# остальное честно посчитается строкой «…и ещё N».
MAX_WORDS = 3

# Слова, которые не считаются знанием, даже если факт про них есть:
# вопросные обороты и связки — служебные, а не предметные слова.
_STOP_WORDS = frozenset({
    "что", "чтобы", "какой", "какая", "какое", "каков", "такое",
    "расскажи", "покажи", "скажи", "скажешь", "знаешь", "знаешь ли",
    "мне", "тебе", "есть", "было", "будет", "мог бы", "можно",
    "такое", "сейчас", "тогда", "почему", "зачем", "когда", "где",
    "кто", "что-нибудь", "что-то", "про", "про это", "например",
    "пожалуйста", "хотел", "хочу", "хочется", "могу", "можешь",
    "сколько",
})


def _key_words(phrase: str) -> List[str]:
    """Слова фразы, которые стоит проверять в памяти.

    Порядок — порядок слов во фразе. Отбрасываются стоп-слова, слова
    короче MIN_WORD_LEN и повторы: «что такое красная планета красная»
    проверяет «красная» и «планета» по одному разу.
    """
    seen = set()
    result: List[str] = []
    for word in text.normalize(phrase).split():
        if len(word) < MIN_WORD_LEN or word in _STOP_WORDS:
            continue
        if word not in seen:
            seen.add(word)
            result.append(word)
    return result


def _find_fact(word: str, memory: Memory, synonyms: Synonyms) -> Optional[Tuple[str, str, Optional[str], Optional[str]]]:
    """Ищет факт по одному слову: (ключ, значение, синоним, форма) или None.

    Сначала слово напрямую сравнивается с ключами памяти (как
    fact_lookup в core/facts.py, только для одного слова). Прямого
    факта нет — пробуется словарь синонимов: если у слова есть пара
    и она приводит к факту, честно возвращается синоним (каким словом
    нашлось). Нет и синонима — форма слова (этап 38): единственный
    ключ с тем же корнем (facts.form_key) — «планеты» найдёт «планета»,
    честно с пометкой формы; кандидатов два и больше — не угадывается.
    Синонимы и формы не выдумывают факты: нет — нет ответа по слову.
    """
    for fact_key, fact_value in memory.items():
        if text.normalize(fact_key) == word:
            return fact_key, fact_value, None, None
    for synonym in synonyms.lookup(word):
        for fact_key, fact_value in memory.items():
            if text.normalize(fact_key) == synonym:
                return fact_key, fact_value, word, None
    form_match = facts.form_key(memory, word)
    if form_match is not None:
        return form_match, memory.get_fact(form_match), None, word
    return None


def known(memory: Memory, synonyms: Synonyms, phrase: str) -> List[Tuple[str, str, Optional[str], Optional[str]]]:
    """Знакомые слова фразы со своими фактами: [(ключ, значение, синоним, форма)].

    Список пуст, если ни одно слово фразы не найдено в памяти. Порядок —
    порядок слов во фразе, не больше MAX_WORDS. Синоним — слово фразы,
    приведшее к факту через словарь (None — факт найден по самому
    слову); форма — слово фразы, приведшее к факту по общему корню
    (этап 38, None — не через форму).
    """
    result: List[Tuple[str, str, Optional[str], Optional[str]]] = []
    for word in _key_words(phrase):
        found = _find_fact(word, memory, synonyms)
        if found is not None:
            result.append(found)
        if len(result) >= MAX_WORDS:
            break
    return result


def lookup(memory: Memory, synonyms: Synonyms, phrase: str) -> Optional[Tuple[List[Tuple[str, str, Optional[str], Optional[str]]], List[str]]]:
    """Всё, что Агни знает о словах фразы: (найденное, незнакомые слова).

    Возвращает None, если в фразе вообще нет слов для проверки (одни
    стоп-слова или короткие). Иначе — пару: список найденных фактов
    (как known, порядок по фразе) и список незнакомых слов (порядок
    по фразе, тоже очищен от стоп-слов и коротких). Пустой список
    найденного — «ни одного знакомого слова» (все слова незнакомы;
    форма слова — тоже канал знакомства, этап 38).
    """
    words = _key_words(phrase)
    if not words:
        return None
    found: List[Tuple[str, str, Optional[str], Optional[str]]] = []
    unknown: List[str] = []
    for word in words:
        fact = _find_fact(word, memory, synonyms)
        if fact is None:
            unknown.append(word)
        elif len(found) < MAX_WORDS:
            found.append(fact)
        elif word not in unknown:
            unknown.append(word)  # сверх потолка — честно в незнакомые
    return found, unknown


def word_reply(phrase: str, state) -> Optional[Tuple[str, str, str]]:
    """Ответ по знакомым словам фразы: (текст, причина, уверенность) / None.

    Кирпичик этапа 12 docs/ROADMAP.md (самообучение 2), вынесен из
    core/mind.py по прецеденту facts.py (этап 41 — гигиена лимита
    строк: поиск и текст ответа живут в одной ветви). Прямой факт
    не нашёлся, но часть слов фразы Агни знает — он честно говорит,
    что знает, а чего не знает. «что такое красная планета» с фактом
    «планета» получит: «Про «планета» я знаю: планета = … А про
    «красная» — не знаю». None — знакомых слов нет вовсе: тогда честнее
    прежний запасной ответ (ничего не выдумывать). Уверенность «не
    уверен»: знание по слову — лишь часть ответа на вопрос целиком.
    """
    found = lookup(state.memory, state.synonyms, phrase)
    if found is None:
        return None
    facts, unknown = found
    if not facts:
        return None  # ни одного знакомого слова — нечем делиться
    lines: List[str] = []
    for key, value, via, form in facts:
        if via is not None:
            lines.append("Про «{}» я знаю (это синоним «{}»): {} = {}."
                         .format(via, key, key, value))
        elif form is not None:
            # Форма слова (этап 38): слово фразы нашло факт по общему
            # корню — честная пометка, как у факта по форме.
            lines.append("Про «{}» я знаю (похоже на форму слова «{}»): "
                         "{} = {}."
                         .format(form, key, key, value))
        else:
            lines.append("Про «{}» я знаю: {} = {}.".format(key, key, value))
    if unknown:
        lines.append("А про {} — не знаю.".format(
            ", ".join("«{}»".format(word) for word in unknown)))
    # Этап 80 (изъятие команд из подсказок): зов пути потока, не команды.
    lines.append("Скажите мне ответ целиком — я запомню его "
                "из разговора.")
    reason = "знакомые слова фразы: {}".format(
        ", ".join(key for key, _value, _via, _form in facts))
    return "\n".join(lines), reason, "не уверен"
