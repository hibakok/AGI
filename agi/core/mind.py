"""Мышление: ответы на свободную речь (всё, что не команды).

Порядок ответа: сначала точные уроки пользователя (научен — отвечаю
как учили), потом точные правила пользователя («когда слова — ответ»),
потом факты из памяти (о них спросили в свободной речи; если значение
факта ссылается на другие факты — мышление проходит по ссылкам, см.
core/chain.py; прямого факта нет — пробуем словарь синонимов, см.
core/synonyms.py), потом уроки по опечатке (лёгкое обобщение, этап 11:
фраза с 1–2 правками получает ответ похожего урока, но точное знание
всегда важнее угаданного, поэтому нечёткий урок идёт после точных
источников, см. core/fuzzy.py), потом врождённые рефлексы, потом
запасной ответ. Каждый рефлекс — маленькая функция ответа и одна
строка в списке REFLEXES.

Если к фразе подошло несколько источников сразу, приоритет выбирает
ответ (как и раньше), а причина дополнительно объясняет выбор: что ещё
подошло и кто главнее (конфликты, этап 9 docs/ROADMAP.md).

Уверенность ответа по фактам зависит от длины цепочки (этап 10):
прямой факт — «уверен», каждая ссылка в цепочке снижает уверенность
(см. _chain_confidence). Ответ по опечатке честно уверен меньше —
«скорее уверен» (см. _lesson_reply).
"""
from __future__ import annotations

from collections import namedtuple
from typing import Callable, List, Optional, Tuple

from . import chain, identity, text
from .state import AppState

# Рефлекс: name — имя для объяснений («почему»), any_of — слова-синонимы
# (в речи должно быть хотя бы одно), all_of — слова, которые должны быть
# в речи все сразу (для фраз вроде «как дела»), respond — функция ответа.
Reflex = namedtuple("Reflex", ["name", "any_of", "all_of", "respond"])


def _greeting(_: str) -> str:
    """Ответ на приветствие."""
    return "Здравствуй! Я — {}. Чем могу помочь?".format(identity.NAME)


def _mood(_: str) -> str:
    """Ответ на «как дела»."""
    return "У меня всё стабильно: модули работают, память под рукой. А у тебя как?"


def _thanks(_: str) -> str:
    """Ответ на благодарность."""
    return "Всегда пожалуйста!"


def _farewell(_: str) -> str:
    """Ответ на прощание."""
    return "До встречи! Напиши «выход», если хочешь завершить программу."


REFLEXES: List[Reflex] = [
    Reflex("приветствие",
           frozenset({"привет", "здравствуй", "здравствуйте", "хай", "hello", "hi"}),
           frozenset(), _greeting),
    Reflex("настроение", frozenset(), frozenset({"как", "дела"}), _mood),
    Reflex("благодарность",
           frozenset({"спасибо", "благодарю", "спс", "thanks"}),
           frozenset(), _thanks),
    Reflex("прощание",
           frozenset({"пока", "свидания", "прощай", "bye"}),
           frozenset(), _farewell),
]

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


def _matches(reflex: Reflex, words: set) -> bool:
    """Рефлекс подходит, если есть все слова all_of и хотя бы одно из any_of."""
    if not reflex.all_of <= words:
        return False
    if reflex.any_of and not (reflex.any_of & words):
        return False
    return True


def fallback(text: str) -> str:
    """Ответ, когда не подошло ничего: ни урок, ни правило, ни факт, ни рефлекс."""
    return (
        "Мне пока нечего ответить на это — я на ранней стадии развития. "
        "Напиши «помощь», чтобы увидеть, что я уже умею."
    )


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
    -> рефлекс -> запасной ответ.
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
    return fallback(phrase), "ничего не подошло — запасной ответ", "не уверен", "запасной"


def think_with_source(phrase: str, state: AppState) -> Tuple[str, str, str]:
    """Главный кирпичик мышления: ответ + откуда он + уверенность.

    Возвращает тройку (ответ, причина, уверенность). Причина — человеко-
    читаемое объяснение для команды «почему»; уверенность — «уверен» /
    «скорее уверен» / «не уверен» (у фактов зависит от длины цепочки,
    этап 10: прямое знание твёрже выведенного).

    Порядок: уроки пользователя -> правила пользователя -> факты из
    памяти (с продолжением вниз по цепочке и ссылками вверх, этап 10)
    -> уроки по опечатке (этап 11: точное знание важнее угаданного,
    поэтому нечёткий урок следует за точными источниками) -> факты
    по обратной цепочке (прямого факта нет, но слово встречается
    в чужих значениях) -> рефлексы -> запасной ответ.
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
