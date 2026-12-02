"""Мышление: ответы на свободную речь (всё, что не команды).

Порядок ответа: сначала точные уроки пользователя (научен — отвечаю
как учили), потом точные правила пользователя («когда слова — ответ»),
потом сводка о слове («что ты знаешь про …» — карта всего знания
о слове: факты, синонимы, правила, слепые зоны; соседняя ветвь core/
wordsummary.py, этап 15; идёт раньше факта, потому что прямой факт —
лишь часть карты), потом память разговора («о чём мы говорили» —
честный пересказ журнала сессии по вопросам пользователя, включая
прошлые встречи; «что ты ответил» — собственные ответы Агни, а «о чём
мы говорили больше всего» — темы по частотам вопросов; соседняя ветвь
core/recap.py с core/topics.py, этапы 17–18; идёт сразу после сводки —
все эти вопросы о самом Агни, а наученное пользователем главнее),
потом факты из памяти (о них спросили в свободной
речи; поиск факта, цепочки вниз и вверх и уверенность по длине —
соседняя ветвь core/facts.py, вынесена из этого файла по лимиту строк;
пробуем и словарь синонимов, см. core/synonyms.py), потом уроки
по опечатке (лёгкое обобщение, этап 11: фраза с 1–2 правками получает
ответ похожего урока, но точное знание всегда важнее угаданного,
поэтому нечёткий урок идёт после точных источников, см. core/fuzzy.py),
потом врождённые рефлексы (core/reflexes.py — приветствие, настроение,
благодарность, прощание; каждый рефлекс — маленькая функция и одна
строка в REFLEXES), потом знакомые слова фразы (этап 12, core/
wordfacts.py: прямой фразы нет, но часть слов знакома — Агни честно
делится знанием), потом запасной ответ.

Если к фразе подошло несколько источников сразу, приоритет выбирает
ответ (как и раньше), а причина дополнительно объясняет выбор: что ещё
подошло и кто главнее (конфликты, этап 9 docs/ROADMAP.md).

Уверенность ответа по фактам зависит от длины цепочки (этап 10):
прямой факт — «уверен», каждая ссылка в цепочке снижает уверенность
(см. facts.chain_confidence). Ответ по опечатке честно уверен меньше —
«скорее уверен» (см. _lesson_reply).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import facts, recap, reflexes, text, topics, wordfacts, wordsummary
from .reflexes import Reflex, REFLEXES, _matches  # переэкспорт: старый код зовёт mind.REFLEXES
from .state import AppState


def _split_composite(phrase: str) -> List[str]:
    """Делит составной вопрос по союзу «и»: «а и б» -> [«а», «б»].

    Кирпичик этапа 9 docs/ROADMAP.md: фразы с несколькими ключами
    («что такое москва и что такое париж») получают один ответ на каждую
    часть. Части чистятся от повторов вопросных оборотов («что такое
    москва и что такое париж» -> части «что такое москва» и «что такое
    париж»). Без «и» — список из самой фразы (один элемент).

    Этап 22: союз «и» внутри фильтра вопроса о темах — не разделитель
    частей («о чём мы говорили больше всего про кофе и зонт» — фильтр
    из альтернатив, темы разбирают фразу целиком; см. topics._filter
    _groups) — такой вопрос не делится вовсе.
    """
    normalized = text.normalize(phrase)
    if " и " not in normalized:
        return [phrase.strip()] if phrase.strip() else []
    needle = topics.topics_word(phrase)
    if needle is not None and " и " in needle:
        # Вопрос о темах, и «и» сидит в его фильтре: делим не здесь —
        # фильтр разбирает альтернативы сам (этап 22).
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
    for prefix in facts.QUESTION_PREFIXES:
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
                     for other in facts.QUESTION_PREFIXES)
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


def is_fallback(reason: str) -> bool:
    """Правда ли, что ответ — запасной (источников не нашлось вовсе).

    Кирпичик этапа 16 docs/ROADMAP.md: запасной ответ и ответ
    по знакомым словам — оба «без ответа» (no_answer), но различаются
    для подсказок: ответ по знакомым словам уже сам просит научить
    («Научи меня целиком: …»), запасной — нет. Одно место, где живёт
    это различие, чтобы вызывающие не сравнивали строки сами.
    """
    return reason.startswith("ничего не подошло")


def no_answer(reason: str) -> bool:
    """Правда ли, что ответ не ответил на суть фразы (для слепых зон).

    Кирпичик этапа 12: ответ по знакомым словам честно делится знанием,
    но фразу целиком не закрывает — она остаётся слепой зоной и растёт
    в «чему научиться». Запасной ответ не отвечал и раньше. Одно место,
    где живёт это правило, — цикл диалога (console/repl.py) спрашивает
    здесь, а не сравнивает строки сам.
    """
    return is_fallback(reason) or reason.startswith("знакомые слова")


def is_farewell(reason: str) -> bool:
    """Правда ли, что ответ — врождённый рефлекс прощания («пока» и братья).

    Кирпичик этапа 27 docs/ROADMAP.md (самостоятельная работа в фоне,
    шаг 1): прощание — момент подведения итога встречи, и цикл диалога
    спрашивает здесь, а не сравнивает строку сам (прецедент —
    is_fallback / no_answer: одно место, где живёт правило распознавания
    причины ответа).
    """
    return reason.startswith("врождённый рефлекс «прощание»")


def answered(phrase: str, state: AppState) -> bool:
    """Есть ли теперь полный ответ на фразу (для закрытия слепых зон).

    Кирпичик этапа 13 docs/ROADMAP.md. Правило — то же, что у слепых
    зон (no_answer): фраза закрыта, если мышление нашло для неё полный
    ответ — урок, правило, факт (с цепочками и синонимами) или рефлекс.
    Запасной ответ и оглядка по знакомым словам фразу не закрывают:
    она остаётся зоной, из которой вырастет урок. Так «запомни»
    и «синоним» закрывают именно те зоны, которые начали отвечаться:
    знание, закрывшее фразу, закрывает и её зону (console/learn.py,
    close_answered).
    """
    return not no_answer(think_with_source(phrase, state)[1])


# Короткие имена источников ответа — для объяснения конфликтов («почему»):
# именительный падеж (кто главнее) и родительный (главнее чего).
_SOURCE_TITLES = {
    "урок": "уроки",
    "правило": "правила",
    "факт": "факты",
    "журнал": "журнал",
    "рефлекс": "рефлексы",
}
_SOURCE_GENITIVE = {
    "урок": "уроков",
    "правило": "правил",
    "факт": "фактов",
    "журнал": "журнала",
    "рефлекс": "рефлексов",
}


def _also_matched(phrase: str, state: AppState,
                  winner: str) -> List[Tuple[str, str]]:
    """Другие источники, которые тоже подошли к фразе: (вид, пояснение).

    Кирпичик этапа 9 docs/ROADMAP.md: приоритет источников фиксирован
    (урок -> правило -> факт -> рефлекс), но выбор обязан объясняться.
    Победивший вид (winner) в список не попадает; порядок списка — тот же
    приоритет. Пояснения короткие: «ваше правило «когда погода»».

    Сводка о слове (этап 15) — не конкуренция, а карта: всё, что она
    могла бы назвать (факты и обратные цепочки), уже внутри неё,
    а уроки и правила победили бы раньше цепочки. Поэтому победившая
    сводка списком «подошло ещё» не обманывает — он пуст.
    """
    if winner == "сводка":
        return []
    found: List[Tuple[str, str]] = []
    if winner != "урок" and state.lessons.lookup(phrase) is not None:
        found.append(("урок", "ваш урок «{}»".format(text.normalize(phrase))))
    if winner != "правило":
        rule = state.scripts.lookup(phrase)
        if rule is not None:
            found.append(("правило", "ваше правило «когда {}»".format(rule[1])))
    if winner != "факт":
        fact = facts.fact_lookup(phrase, state)
        if fact is not None:
            found.append(("факт", "факт «{}»".format(fact[0])))
        else:
            reverse = facts.reverse_lookup(phrase, state)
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

    Вид — короткое имя источника («урок», «правило», «факт», «сводка»,
    «журнал», «рефлекс» или «запасной»); он нужен объяснению конфликтов
    (см. _also_matched). Порядок: точный урок -> точное правило -> сводка
    о слове (этап 15, «что ты знаешь про …» — карта знания: факты,
    синонимы, правила и зоны; карта богаче факта, поэтому раньше него,
    но позже уроков и правил — наученное пользователем главнее)
    -> память разговора (этап 17, «о чём мы говорили» — пересказ журнала
    по вопросам пользователя, включая прошлые встречи; идёт сразу после
    сводки: оба вопроса о самом Агни, а наученное пользователем главнее)
    -> прямой факт (с цепочками в обе стороны) -> урок с опечаткой
    (этап 11, расстояние Левенштейна: точное знание всегда важнее
    угаданного) -> факт по обратной цепочке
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
    # Сводка о слове (этап 15): «что ты знаешь про …» отвечает картой
    # знания целиком — прямые факты, синонимы, правила и слепые зоны.
    # Идёт раньше факта (карта богаче: прямой факт — лишь её часть),
    # но позже уроков и правил: наученное пользователем главнее.
    word_summary = wordsummary.summary(phrase, state)
    if word_summary is not None:
        reply, reason, confidence = word_summary
        return reply, reason, confidence, "сводка"
    # Память разговора (этапы 17–18): «о чём мы говорили» — честный
    # пересказ журнала сессии по вопросам пользователя, включая прошлые
    # встречи (они помечены); «что ты ответил» — собственные ответы
    # Агни; «о чём мы говорили больше всего» — темы разговора по частотам
    # вопросов. Идёт сразу после сводки о слове: все эти вопросы —
    # о самом Агни (его знании, его разговоре), а наученное
    # пользователем (уроки, правила) всегда главнее.
    talk_memory = recap.recap(phrase, state)
    if talk_memory is not None:
        reply, reason, confidence = talk_memory
        return reply, reason, confidence, "журнал"
    fact = facts.fact_lookup(phrase, state)
    if fact is not None:
        key, value, via = fact
        reply, reason, confidence = facts.fact_reply(key, value, state, via)
        return reply, reason, confidence, "факт"
    similar = state.lessons.lookup_similar(phrase)
    if similar is not None:
        return _lesson_reply(*similar)
    reverse = facts.reverse_lookup(phrase, state)
    if reverse is not None:
        reply, reason, confidence = facts.reverse_reply(*reverse)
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

    Порядок: уроки пользователя -> правила пользователя -> сводка
    о слове (этап 15, «что ты знаешь про …») -> память разговора
    (этапы 17–18: «о чём мы говорили» — пересказ журнала, включая
    прошлые встречи; «что ты ответил» — собственные ответы Агни;
    «о чём мы говорили больше всего» — темы разговора) -> факты
    из памяти (с продолжением вниз по цепочке
    и ссылками вверх, этап 10) -> уроки по опечатке (этап 11) -> факты
    по обратной цепочке -> рефлексы -> знакомые слова фразы (этап 12)
    -> запасной ответ.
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
