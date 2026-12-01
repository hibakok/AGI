"""Мышление: ответы на свободную речь (всё, что не команды).

Порядок ответа: сначала точные уроки пользователя (научен — отвечаю
как учили), потом точные правила пользователя («когда слова — ответ»),
потом факты из памяти (о них спросили в свободной речи; если значение
факта ссылается на другие факты — мышление проходит по ссылкам, см.
core/chain.py; прямого факта нет — пробуем словарь синонимов, см.
core/synonyms.py), потом уроки по опечатке (лёгкое обобщение, этап 11:
фраза с 1–2 правками получает ответ похожего урока, но точное знание
всегда важнее угаданного, поэтому нечёткий урок идёт после точных
источников, см. core/fuzzy.py), потом врождённые рефлексы (core/
reflexes.py — приветствие, настроение, благодарность, прощание; каждый
рефлекс — маленькая функция и одна строка в REFLEXES), потом знакомые
слова фразы (этап 12, core/wordfacts.py: прямой фразы нет, но часть
слов знакома — Агни честно делится знанием), потом запасной ответ.

Если к фразе подошло несколько источников сразу, приоритет выбирает
ответ (как и раньше), а причина дополнительно объясняет выбор: что ещё
подошло и кто главнее (конфликты, этап 9 docs/ROADMAP.md).

Уверенность ответа по фактам зависит от длины цепочки (этап 10):
прямой факт — «уверен», каждая ссылка в цепочке снижает уверенность
(см. _chain_confidence). Ответ по опечатке честно уверен меньше —
«скорее уверен» (см. _lesson_reply).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import chain, reflexes, text, wordfacts
from .reflexes import Reflex, REFLEXES, _matches  # переэкспорт: старый код зовёт mind.REFLEXES
from .state import AppState

# Вопросные обороты, которые отбрасываются перед поиском факта:
# «что такое москва» -> ищем факт «москва».
_QUESTION_PREFIXES = (
    "что такое",
    "расскажи про",
    "расскажи о",
    "что ты знаешь про",
    "что ты знаешь о",
)


def _strip_question(key: str) -> str:
    """Убирает вопросный оборот в начале фразы: «что такое москва» -> «москва».

    Оборот узнаётся по целым словам: «что такое» не тронет фразу
    «что такое-то». Неизвестный оборот остаётся как есть.
    """
    for prefix in _QUESTION_PREFIXES:
        if key == prefix:
            return ""
        if key.startswith(prefix + " "):
            return key[len(prefix) + 1:].strip()
    return key


def _fact_lookup(phrase: str, state: AppState) -> Optional[Tuple[str, str, Optional[str]]]:
    """Ищет факт, о котором спросили в свободной речи.

    Возвращает тройку (ключ, значение, синоним) или None. Синоним —
    слово пользователя, которое не нашлось в памяти само, но числится
    в словаре синонимов (см. core/synonyms.py) и привело к чужому ключу:
    «что такое главный город» с парой «столица = главный город» найдёт
    факт «столица». Прямое совпадение всегда важнее синонима; синонимы
    не выдумывают факты — нет факта, нет ответа.
    """
    key = _strip_question(text.normalize(phrase))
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


def _chain_confidence(links: int) -> str:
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


def _paths_word(count: int) -> str:
    """Слово «путь» в нужной форме: 1 путь, 2 пути, 5 путей.

    Маленький кирпичик русской грамматики для честного ответа
    о числе путей (см. _paths_lines).
    """
    if count % 10 == 1 and count % 100 != 11:
        return "путь"
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return "пути"
    return "путей"


def _paths_lines(all_paths: List[List[str]], truncated: bool) -> List[str]:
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
    lines = ["Ещё по цепочке — {} {}:".format(len(all_paths), _paths_word(len(all_paths)))]
    lines += ["— " + " -> ".join(path) for path in all_paths]
    if truncated:
        lines.append("…показал не все пути.")
    return lines


def _fact_reply(key: str, value: str, state: AppState,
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
    lines += _paths_lines(all_paths, truncated)
    # Обратная сторона (этап 10): какие факты ссылаются на сам ключ.
    upward = chain.referenced_by(state.memory, normalized)
    if upward:
        lines.append("На «{}» ссылаются:".format(key))
        lines += ["— {}".format(one) for one in upward[:_REVERSE_SHOWN]]
        if len(upward) > _REVERSE_SHOWN:
            lines.append("…и ещё {}.".format(len(upward) - _REVERSE_SHOWN))
    reason = "факт из памяти «{}»".format(key)
    if via is not None:
        reason += " (через синоним «{}»)".format(via)
    if all_paths:
        if len(all_paths) == 1:
            reason += " (+{} по цепочке)".format(len(all_paths[0]))
        else:
            reason += " (+{} {} по цепочке)".format(len(all_paths), _paths_word(len(all_paths)))
        if truncated:
            reason += ", показал не все"
    if upward:
        reason += " (на «{}» ссылаются ещё {})".format(key, len(upward))
    shortest = min(len(path) for path in all_paths) if all_paths else 0
    return "\n".join(lines), reason, _chain_confidence(shortest)


# Сколько фактов показывать в ответе по обратной цепочке: длинные списки
# утомляют, остальные считаются одной строкой «…и ещё N».
_REVERSE_SHOWN = 5


def _reverse_lookup(phrase: str, state: AppState) -> Optional[Tuple[str, List[str]]]:
    """Факты, чьи значения ссылаются на слово вопроса: (слово, список).

    Кирпичик этапа 10 docs/ROADMAP.md (обратные цепочки): прямой факт
    не нашёлся — но, может, слово встречается в чужих значениях?
    «что такое главный город» с фактом «столица = главный город»
    получит честный ответ: прямого факта нет, но слово встречается.
    None — слова нет ни в одном значении.
    """
    key = _strip_question(text.normalize(phrase))
    if not key:
        return None
    found = chain.referenced_by(state.memory, key)
    if not found:
        return None
    return key, found


def _reverse_reply(key: str, found: List[str]) -> Tuple[str, str, str]:
    """Ответ по обратной цепочке: (текст, причина, уверенность).

    Прямого факта нет, поэтому ответ честно говорит об этом и перечисляет
    факты, в значениях которых слово встречается (не больше _REVERSE_SHOWN,
    остальные — строкой «…и ещё N»). Уверенность — «скорее уверен»:
    факты ваши, но связь выведена, а не дана напрямую.
    """
    lines = ["Прямого факта про «{}» нет, но это слово встречается в памяти:".format(key)]
    lines += ["— {}".format(one) for one in found[:_REVERSE_SHOWN]]
    if len(found) > _REVERSE_SHOWN:
        lines.append("…и ещё {}.".format(len(found) - _REVERSE_SHOWN))
    reason = ("факт по обратной цепочке: слово «{}» встречается в памяти — {}"
              .format(key, found[0]))
    return "\n".join(lines), reason, "скорее уверен"


def _split_composite(phrase: str) -> List[str]:
    """Делит составной вопрос по союзу «и»: «а и б» -> [«а», «б»].

    Кирпичик этапа 9 docs/ROADMAP.md: фразы с несколькими ключами
    («что такое москва и что такое париж») получают один ответ на каждую
    часть. Части чистятся от повторов вопросных оборотов («что такое
    москва и что такое париж» -> части «что такое москва» и «что такое
    париж»). Без «и» — список из самой фразы (один элемент).
    """
    normalized = text.normalize(phrase)
    if " и " not in normalized:
        return [phrase.strip()] if phrase.strip() else []
    head, _, rest = normalized.partition(" и ")
    parts = [head.strip()]
    while True:
        piece, separator, rest = rest.partition(" и ")
        parts.append(piece.strip())
        if not separator:
            break
    # Части без вопросных оборотов в середине: «москва и что такое париж»
    # -> обе части получают оборот первой, если он у неё есть.
    first_prefix = ""
    for prefix in _QUESTION_PREFIXES:
        if head.startswith(prefix + " "):
            first_prefix = prefix + " "
            break
    cleaned: List[str] = []
    for part in parts:
        if not part:
            continue
        if first_prefix and not part.startswith(first_prefix):
            # Переносим оборот первой части на остальные, если у части
            # нет своего («что такое москва и париж» -> обе с оборотом).
            own = any(part.startswith(other + " ")
                     for other in _QUESTION_PREFIXES)
            if not own:
                part = first_prefix + part
        cleaned.append(part)
    return cleaned


def _answers_for(parts: List[str], state: AppState) -> List[str]:
    """Ответы на каждую часть составного вопроса (пустых частей нет).

    Часть, на которую не нашлось ответа, честно говорит об этом —
    соседние части не мешают друг другу.
    """
    replies: List[str] = []
    for part in parts:
        reply, reason, _ = think_with_source(part, state)
        if reason.startswith("ничего не подошло"):
            replies.append("Про «{}» мне пока нечего сказать.".format(part))
        else:
            replies.append(reply)
    return replies


def _word_reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ по знакомым словам фразы: (текст, причина, уверенность) / None.

    Кирпичик этапа 12 docs/ROADMAP.md (самообучение 2): прямой факт
    не нашёлся, но часть слов фразы Агни знает — он честно говорит,
    что знает, а чего не знает. «что такое красная планета» с фактом
    «планета» получит: «Про «планета» я знаю: планета = … А про
    «красная» — не знаю». None — знакомых слов нет вовсе: тогда честнее
    прежний запасной ответ (ничего не выдумывать). Уверенность «не
    уверен»: знание по слову — лишь часть ответа на вопрос целиком.
    """
    found = wordfacts.lookup(state.memory, state.synonyms, phrase)
    if found is None:
        return None
    facts, unknown = found
    if not facts:
        return None  # ни одного знакомого слова — нечем делиться
    lines = []
    for key, value, via in facts:
        if via is not None:
            lines.append("Про «{}» я знаю (это синоним «{}»): {} = {}."
                         .format(via, key, key, value))
        else:
            lines.append("Про «{}» я знаю: {} = {}.".format(key, key, value))
    if unknown:
        lines.append("А про {} — не знаю.".format(
            ", ".join("«{}»".format(word) for word in unknown)))
    lines.append("Научи меня целиком: «научи {} = ответ».".format(
        text.normalize(phrase)))
    reason = "знакомые слова фразы: {}".format(
        ", ".join(key for key, _, _ in facts))
    return "\n".join(lines), reason, "не уверен"



def fallback(text: str) -> str:
    """Ответ, когда не подошло ничего: ни урок, ни правило, ни факт, ни рефлекс."""
    return (
        "Мне пока нечего ответить на это — я на ранней стадии развития. "
        "Напиши «помощь», чтобы увидеть, что я уже умею."
    )


def no_answer(reason: str) -> bool:
    """Правда ли, что ответ не ответил на суть фразы (для слепых зон).

    Кирпичик этапа 12: ответ по знакомым словам честно делится знанием,
    но фразу целиком не закрывает — она остаётся слепой зоной и растёт
    в «чему научиться». Запасной ответ не отвечал и раньше. Одно место,
    где живёт это правило, — цикл диалога (console/repl.py) спрашивает
    здесь, а не сравнивает строки сам.
    """
    return reason.startswith("ничего не подошло") or \
        reason.startswith("знакомые слова")


# Короткие имена источников ответа — для объяснения конфликтов («почему»):
# именительный падеж (кто главнее) и родительный (главнее чего).
_SOURCE_TITLES = {
    "урок": "уроки",
    "правило": "правила",
    "факт": "факты",
    "рефлекс": "рефлексы",
}
_SOURCE_GENITIVE = {
    "урок": "уроков",
    "правило": "правил",
    "факт": "фактов",
    "рефлекс": "рефлексов",
}


def _also_matched(phrase: str, state: AppState,
                  winner: str) -> List[Tuple[str, str]]:
    """Другие источники, которые тоже подошли к фразе: (вид, пояснение).

    Кирпичик этапа 9 docs/ROADMAP.md: приоритет источников фиксирован
    (урок -> правило -> факт -> рефлекс), но выбор обязан объясняться.
    Победивший вид (winner) в список не попадает; порядок списка — тот же
    приоритет. Пояснения короткие: «ваше правило «когда погода»».
    """
    found: List[Tuple[str, str]] = []
    if winner != "урок" and state.lessons.lookup(phrase) is not None:
        found.append(("урок", "ваш урок «{}»".format(text.normalize(phrase))))
    if winner != "правило":
        rule = state.scripts.lookup(phrase)
        if rule is not None:
            found.append(("правило", "ваше правило «когда {}»".format(rule[1])))
    if winner != "факт":
        fact = _fact_lookup(phrase, state)
        if fact is not None:
            found.append(("факт", "факт «{}»".format(fact[0])))
        else:
            reverse = _reverse_lookup(phrase, state)
            if reverse is not None:
                found.append(("факт", "факт по обратной цепочке: {}".format(reverse[1][0])))
    if winner != "рефлекс":
        words = set(text.normalize(phrase).split())
        for reflex in REFLEXES:
            if _matches(reflex, words):
                found.append(("рефлекс", "рефлекс «{}»".format(reflex.name)))
                break
    return found


def _priority_note(winner: str, others: List[Tuple[str, str]]) -> str:
    """Пояснение приоритета: «уроки главнее правил и фактов».

    Проигравшие перечисляются в порядке приоритета (кто ближе к победе —
    тот первый), а не по алфавиту.
    """
    kinds = {kind for kind, _ in others}
    losers = [_SOURCE_GENITIVE[kind]
              for kind in ("урок", "правило", "факт", "рефлекс")
              if kind in kinds]
    return "{} главнее {}".format(_SOURCE_TITLES[winner], " и ".join(losers))


def _lesson_reply(key: str, reply: str, edits: int) -> Tuple[str, str, str, str]:
    """Ответ по уроку (в том числе нечёткому): (ответ, причина, уверенность, вид).

    Этап 11 (лёгкое обобщение): edits — число правок, на которое фраза
    пользователя отличается от фразы урока. 0 — точное совпадение
    («ваш урок»), 1 и больше — опечатка («ваш урок … отличается на N
    правок»), уверенность честно ниже: «скорее уверен» вместо «уверен».
    """
    if edits <= 0:
        return reply, "ваш урок «{}»".format(key), "уверен", "урок"
    return (
        reply,
        "ваш урок «{}» (фраза отличается на {} правк{})".format(
            key, edits, "у" if edits == 1 else "и"),
        "скорее уверен", "урок",
    )


def _single_answer(phrase: str, state: AppState) -> Tuple[str, str, str, str]:
    """Ответ по фиксированному приоритету: (ответ, причина, уверенность, вид).

    Вид — короткое имя источника («урок», «правило», «факт», «рефлекс»
    или «запасной»); он нужен объяснению конфликтов (см. _also_matched).
    Порядок: точный урок -> точное правило -> прямой факт (с цепочками
    в обе стороны) -> урок с опечаткой (этап 11, расстояние Левенштейна:
    точное знание всегда важнее угаданного) -> факт по обратной цепочке
    -> рефлекс -> знакомые слова фразы (этап 12: слова, о которых есть
    факты, честно называются со своими фактами, незнакомые — тоже;
    слабее рефлексов, срабатывают только при знакомых словах)
    -> запасной ответ.
    """
    learned = state.lessons.lookup(phrase)
    if learned is not None:
        key = text.normalize(phrase)
        return _lesson_reply(key, learned, 0)
    rule = state.scripts.lookup(phrase)
    if rule is not None:
        reply, condition = rule
        return reply, "ваше правило «когда {}»".format(condition), "уверен", "правило"
    fact = _fact_lookup(phrase, state)
    if fact is not None:
        key, value, via = fact
        reply, reason, confidence = _fact_reply(key, value, state, via)
        return reply, reason, confidence, "факт"
    similar = state.lessons.lookup_similar(phrase)
    if similar is not None:
        return _lesson_reply(*similar)
    reverse = _reverse_lookup(phrase, state)
    if reverse is not None:
        reply, reason, confidence = _reverse_reply(*reverse)
        return reply, reason, confidence, "факт"
    words = set(text.normalize(phrase).split())
    for reflex in REFLEXES:
        if _matches(reflex, words):
            return (reflex.respond(phrase),
                    "врождённый рефлекс «{}»".format(reflex.name),
                    "скорее уверен", "рефлекс")
    # Знакомые слова — слабее рефлексов (этап 12): здравствуйте важнее
    # оглядки по словам; срабатывают только когда есть что сказать.
    word_reply = _word_reply(phrase, state)
    if word_reply is not None:
        return word_reply[0], word_reply[1], word_reply[2], "факт"
    return fallback(phrase), "ничего не подошло — запасной ответ", "не уверен", "запасной"


def think_with_source(phrase: str, state: AppState) -> Tuple[str, str, str]:
    """Главный кирпичик мышления: ответ + откуда он + уверенность.

    Возвращает тройку (ответ, причина, уверенность). Причина — человеко-
    читаемое объяснение для команды «почему»; уверенность — «уверен» /
    «скорее уверен» / «не уверен» (у фактов зависит от длины цепочки,
    этап 10: прямое знание твёрже выведенного).

    Порядок: уроки пользователя -> правила пользователя -> факты из
    памяти (с продолжением вниз по цепочке и ссылками вверх, этап 10)
    -> уроки по опечатке (этап 11) -> факты по обратной цепочке
    -> рефлексы -> знакомые слова фразы (этап 12) -> запасной ответ.
    Составные вопросы («что такое X и что такое Y») делятся
    на части и обрабатываются по очереди.

    Кирпичик этапа 9 (конфликты): если к фразе подошло сразу несколько
    источников, ответ выбирает приоритет (как и раньше), а причина
    дополнительно называет остальных и объясняет, кто главнее.
    """
    parts = _split_composite(phrase)
    if len(parts) > 1:
        return "\n".join(_answers_for(parts, state)), \
            "составной вопрос: {} части".format(len(parts)), "уверен"
    reply, reason, confidence, kind = _single_answer(phrase, state)
    others = _also_matched(phrase, state, kind)
    if others:
        reason += " (подошло ещё: {}; {})".format(
            ", ".join(note for _, note in others),
            _priority_note(kind, others),
        )
    return reply, reason, confidence


def think(phrase: str, state: AppState) -> str:
    """Подбирает ответ на свободную речь (без объяснения).

    Тонкая обёртка над think_with_source — для мест, которым нужен
    только ответ (проверки, старый вызывающий код).
    """
    return think_with_source(phrase, state)[0]
