"""Ответы по фактам: поиск факта, цепочки вниз и вверх (ветвь мышления).

Вынесено из core/mind.py по лимиту строк (как рефлексы — см. core/
reflexes.py): мышление собирает ответ из ветвей, каждая ветвь —
маленький самостоятельный модуль. Здесь живут кирпичики ответа по
факту из памяти: поиск факта по фразе (с вопросными оборотами
и синонимами), поиск по форме слова (этап 36), ответ с продолжением
по цепочке вниз (chain.paths)
и ссылками вверх (chain.referenced_by), уверенность по длине цепочки
и ответ по обратной цепочке — «слова нет среди ключей, но оно
встречается в чужих значениях».

Модуль ничего не знает про уроки, правила и рефлексы — приоритет
источников выбирает мышление (core/mind.py).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import chain, morph, text
from .memory import Memory
from .state import AppState

# Вопросные обороты, которые отбрасываются перед поиском факта:
# «что такое москва» -> ищем факт «москва».
QUESTION_PREFIXES = (
    "что такое",
    "расскажи про",
    "расскажи о",
    "что ты знаешь про",
    "что ты знаешь о",
)


def strip_question(key: str) -> str:
    """Убирает вопросный оборот в начале фразы: «что такое москва» -> «москва».

    Оборот узнаётся по целым словам: «что такое» не тронет фразу
    «что такое-то». Неизвестный оборот остаётся как есть.
    """
    for prefix in QUESTION_PREFIXES:
        if key == prefix:
            return ""
        if key.startswith(prefix + " "):
            return key[len(prefix) + 1:].strip()
    return key


def fact_lookup(phrase: str, state: AppState) -> Optional[Tuple[str, str, Optional[str]]]:
    """Ищет факт, о котором спросили в свободной речи.

    Возвращает тройку (ключ, значение, синоним) или None. Синоним —
    слово пользователя, которое не нашлось в памяти само, но числится
    в словаре синонимов (см. core/synonyms.py) и привело к чужому ключу:
    «что такое главный город» с парой «столица = главный город» найдёт
    факт «столица». Прямое совпадение всегда важнее синонима; синонимы
    не выдумывают факты — нет факта, нет ответа.
    """
    key = strip_question(text.normalize(phrase))
    if not key:
        return None
    for fact_key, fact_value in state.memory.items():
        if text.normalize(fact_key) == key:
            return fact_key, fact_value, None
    for synonym in state.synonyms.lookup(key):
        for fact_key, fact_value in state.memory.items():
            if text.normalize(fact_key) == synonym:
                return fact_key, fact_value, key
    return None


def chain_confidence(links: int) -> str:
    """Уверенность по длине цепочки фактов: длиннее — меньше уверенности.

    Кирпичик этапа 10 docs/ROADMAP.md. Прямой факт (0 продолжений) —
    «уверен»; одна ссылка — «скорее уверен»; две и больше — «не уверен»
    (каждый шаг по ссылке — шанс, что цепочка ведёт не туда). Когда
    путей несколько, уверенность идёт по кратчайшему пути: короткая
    ветвь — лучшее, что есть у мышления.
    """
    if links <= 0:
        return "уверен"
    if links == 1:
        return "скорее уверен"
    return "не уверен"


def paths_word(count: int) -> str:
    """Слово «путь» в нужной форме: 1 путь, 2 пути, 5 путей.

    Маленький кирпичик русской грамматики для честного ответа
    о числе путей (см. paths_lines).
    """
    if count % 10 == 1 and count % 100 != 11:
        return "путь"
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return "пути"
    return "путей"


def paths_lines(all_paths: List[List[str]], truncated: bool) -> List[str]:
    """Строки ответа о путях цепочки: один путь — построчно, несколько — списком.

    Кирпичик этапа 10 (подсчёт путей): один путь печатается как раньше
    («Ещё по цепочке: столица = главный город»), несколько — с числом
    путей и каждый своей строкой («— столица = главный город -> …»).
    truncated — обход остановился на пределе путей, ответ честно
    признаётся, что показал не все.
    """
    if not all_paths:
        return []
    if len(all_paths) == 1:
        return ["Ещё по цепочке: {}.".format(step) for step in all_paths[0]]
    lines = ["Ещё по цепочке — {} {}:".format(len(all_paths), paths_word(len(all_paths)))]
    lines += ["— " + " -> ".join(path) for path in all_paths]
    if truncated:
        lines.append("…показал не все пути.")
    return lines


# Сколько фактов показывать в ответе по обратной цепочке: длинные списки
# утомляют, остальные считаются одной строкой «…и ещё N».
REVERSE_SHOWN = 5


def fact_reply(key: str, value: str, state: AppState,
               via: Optional[str] = None) -> Tuple[str, str, str]:
    """Ответ по факту со всеми путями цепочки: (текст, причина, уверенность).

    Кирпичик этапа 9 docs/ROADMAP.md: если слова значения сами являются
    ключами памяти, к ответу дописываются эти продолжения. Пример: факты
    «москва = столица россии» и «столица = главный город» дают ответ
    «Я это помню: москва = столица россии. Ещё по цепочке: столица =
    главный город». Без продолжений ответ остаётся прежним.

    Этап 10 (подсчёт путей): продолжения ищутся всеми ветвями (chain.
    paths), ответ показывает каждый путь, а причина называет их число
    («+2 пути по цепочке»). Уверенность — по кратчайшему пути: чем
    длиннее самый короткий путь, тем осторожнее ответ.

    via — слово, приведшее к факту через словарь синонимов (None —
    ключ спросили напрямую): ответ и причина честно говорят об этом.
    """
    lines: List[str] = []
    if via is not None:
        lines.append("«{}» — синоним «{}» по вашему словарю.".format(via, key))
    lines.append("Я это помню: {} = {}.".format(key, value))
    normalized = text.normalize(key)
    all_paths = chain.paths(state.memory, normalized)
    truncated = bool(all_paths) and chain.paths_truncated(state.memory, normalized)
    lines += paths_lines(all_paths, truncated)
    # Обратная сторона (этап 10): какие факты ссылаются на сам ключ.
    upward = chain.referenced_by(state.memory, normalized)
    if upward:
        lines.append("На «{}» ссылаются:".format(key))
        lines += ["— {}".format(one) for one in upward[:REVERSE_SHOWN]]
        if len(upward) > REVERSE_SHOWN:
            lines.append("…и ещё {}.".format(len(upward) - REVERSE_SHOWN))
    reason = "факт из памяти «{}»".format(key)
    if via is not None:
        reason += " (через синоним «{}»)".format(via)
    if all_paths:
        if len(all_paths) == 1:
            reason += " (+{} по цепочке)".format(len(all_paths[0]))
        else:
            reason += " (+{} {} по цепочке)".format(len(all_paths), paths_word(len(all_paths)))
        if truncated:
            reason += ", показал не все"
    if upward:
        reason += " (на «{}» ссылаются ещё {})".format(key, len(upward))
    shortest = min(len(path) for path in all_paths) if all_paths else 0
    return "\n".join(lines), reason, chain_confidence(shortest)


def reverse_lookup(phrase: str, state: AppState) -> Optional[Tuple[str, List[str]]]:
    """Факты, чьи значения ссылаются на слово вопроса: (слово, список).

    Кирпичик этапа 10 docs/ROADMAP.md (обратные цепочки): прямой факт
    не нашёлся — но, может, слово встречается в чужих значениях?
    «что такое главный город» с фактом «столица = главный город»
    получит честный ответ: прямого факта нет, но слово встречается.
    None — слова нет ни в одном значении.
    """
    key = strip_question(text.normalize(phrase))
    if not key:
        return None
    found = chain.referenced_by(state.memory, key)
    if not found:
        return None
    return key, found


def reverse_reply(key: str, found: List[str]) -> Tuple[str, str, str]:
    """Ответ по обратной цепочке: (текст, причина, уверенность).

    Прямого факта нет, поэтому ответ честно говорит об этом и перечисляет
    факты, в значениях которых слово встречается (не больше REVERSE_SHOWN,
    остальные — строкой «…и ещё N»). Уверенность — «скорее уверен»:
    факты ваши, но связь выведена, а не дана напрямую.
    """
    lines = ["Прямого факта про «{}» нет, но это слово встречается в памяти:".format(key)]
    lines += ["— {}".format(one) for one in found[:REVERSE_SHOWN]]
    if len(found) > REVERSE_SHOWN:
        lines.append("…и ещё {}.".format(len(found) - REVERSE_SHOWN))
    reason = ("факт по обратной цепочке: слово «{}» встречается в памяти — {}"
              .format(key, found[0]))
    return "\n".join(lines), reason, "скорее уверен"


def form_key(memory: Memory, word: str) -> Optional[str]:
    """Единственный ключ памяти с тем же корнем, что у слова / None (этапы 36+38).

    Слово в форме («столицу») находит ключ («столица»), если он один:
    два и больше — честно None (не угадать, кто из них «тот самый»).
    Ключ, равный слову, не считается: точное совпадение — дело
    точного поиска. Одно место правила для фактов (form_lookup)
    и знакомых слов (wordfacts._find_fact).
    """
    candidates = [fact_key for fact_key, _value in memory.items()
                  if text.normalize(fact_key) != word
                  and morph.alike(fact_key, word)]
    return candidates[0] if len(candidates) == 1 else None


def form_lookup(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Факт по форме слова: (ключ, значение, форма) / None (этап 36).

    Прямой факт не нашёлся, а спрашивали одно слово — в памяти ищется
    ключ с тем же корнем (form_key): «что такое столицу» найдёт
    факт «столица». Кандидатов должен быть ровно один: два и больше —
    честно не угадать, кто из них «тот самый» (None). Многословная
    фраза форм не подбирает: её честнее отдать обратной цепочке
    и знакомым словам.
    """
    key = strip_question(text.normalize(phrase))
    if not key or " " in key:
        return None
    fact_key = form_key(state.memory, key)
    if fact_key is None:
        return None
    return fact_key, state.memory.get_fact(fact_key), key


def _downgrade(confidence: str) -> str:
    """Понижает «уверен» до «скорее уверен», ниже не трогает.

    Кирпичик честности (этап 36): факт по форме — догадка о слове,
    а не точное знание; уверенность не может быть выше «скорее
    уверен», но «не уверен» понижать незачем. Одно место правила
    для всех, кто показывает уверенность по форме слова.
    """
    return "скорее уверен" if confidence == "уверен" else confidence


def form_reply(key: str, value: str, form: str,
               state: AppState) -> Tuple[str, str, str]:
    """Ответ по факту, найденному через форму слова: (текст, причина, уверенность).

    Строится на кирпичике fact_reply (цепочки и ссылки работают как
    у прямого факта) с честной пометкой: ««столицу» — похоже на форму
    слова «столица», которое я знаю» — сначала оговорка, потом сам
    факт; уверенность — не выше «скорее уверен» (догадка о слове,
    а не точное знание: форма могла подойти и случайно).
    """
    reply, reason, confidence = fact_reply(key, value, state)
    reply = ("«{}» — похоже на форму слова «{}», которое я знаю:\n{}"
             .format(form, key, reply))
    reason = ("факт из памяти «{}» (по форме слова: «{}» похожа на «{}»)"
              .format(key, form, key))
    return reply, reason, _downgrade(confidence)
