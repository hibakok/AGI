"""Ответы по фактам: поиск факта, цепочки вниз и вверх (ветвь мышления).

Вынесено из core/mind.py по лимиту строк (как рефлексы — см. core/
reflexes.py): мышление собирает ответ из ветвей, каждая ветвь —
маленький самостоятельный модуль. Здесь живут кирпичики ответа по
факту из памяти: поиск факта по фразе (с вопросными оборотами
и синонимами), поиск по форме слова (этап 36), поиск тройки
по субъекту (этап 53, ступень R2 — «что такое столица» находит
тройку «столица это город»), ответ с продолжением по цепочке вниз
(chain.paths) и ссылками вверх (chain.referenced_by), уверенность
по длине цепочки и ответ по обратной цепочке — «слова нет среди
ключей, но оно встречается в чужих значениях».

Модуль ничего не знает про уроки, правила и рефлексы — приоритет
источников выбирает мышление (core/mind.py).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import chain, factkind, morph, text, triples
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

    Этап 53 (ступень R2): до словаря синонимов факт ищется и субъектом
    тройки — «что такое столица» находит тройку «столица это главный
    город» (ключ памяти), и ответ идёт обычным путём fact_reply: цепочки,
    ссылки вверх и уверенность работают как у любой пары. Тройка не
    суррогат: это тот же факт памяти, записанный структурным ключом.
    """
    key = strip_question(text.normalize(phrase))
    if not key:
        return None
    for fact_key, fact_value in state.memory.items():
        if text.normalize(fact_key) == key:
            return fact_key, fact_value, None
    for fact_key, fact_value in state.memory.items():
        sides = triples.parse(fact_key, fact_value)
        if sides is not None and sides[0] == key:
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


# Переэкспорт (гигиена лимита строк, этап 67+): показ путей цепочки
# (paths_word — форма слова «путь», paths_lines — строки ответа о путях)
# переехал в core/chain.py — логика путей и их показ живут одной ветвью;
# старый код и проверки зовут facts.paths_word / facts.paths_lines —
# имена продолжают работать (прецедент — mind._lesson_reply).
paths_word = chain.paths_word
paths_lines = chain.paths_lines


# Сколько фактов показывать в ответе по обратной цепочке: длинные списки
# утомляют, остальные считаются одной строкой «…и ещё N».
REVERSE_SHOWN = 5


def subject_asked(phrase: str, key: str, value: str) -> bool:
    """Спрашивали ли о самом субъекте факта: «что такое кит» / «кит это животное» (этап 61).

    True — спрашивали голое слово («что такое кит» -> «кит» = субъекту
    факта): у вопроса «что такое X» может быть несколько разных ответов
    в памяти — спор фактов называется спором. False — спрашивали
    конкретное утверждение («кит это животное»): ответ на него — сам
    факт, а не спор о субъекте.
    """
    asked = strip_question(text.normalize(phrase))
    x, _link, _y = triples.from_pair(key, value)
    return asked == x


def fact_reply(key: str, value: str, state: AppState,
               via: Optional[str] = None,
               subject_question: bool = False) -> Tuple[str, str, str]:
    """Ответ по факту со всеми путями цепочки: (текст, причина, уверенность).

    Кирпичик этапа 9: слова значения, являющиеся ключами памяти,
    дописываются к ответу продолжениями («Ещё по цепочке: …»).
    Этап 10: продолжения ищутся всеми ветвями (chain.paths), ответ
    показывает каждый путь, причина называет их число, уверенность —
    по кратчайшему пути. Этап 53: тройка отвечает своей строкой
    («столица — это — главный город»). via — слово, приведшее к факту
    через словарь синонимов (None — спросили сам ключ): ответ
    и причина честно говорят об этом. Этап 61: subject_question=True —
    вопрос о субъекте со спорящими ответами, спор называется спором
    раньше обычного пути. Этап 57 (R5): знание «из разговора»
    (factkind.TALK) отвечает «Вы сказали в разговоре», причина —
    «из разговора», уверенность не выше «скорее уверен» (downgrade).
    Этап 67 (R5 — шаг 2): знание «из текста» (factkind.TEXT) отвечает
    «Из вашего текста», причина — «из вашего текста» (тот же уровень
    честности, что у разговора: материал дал человек, но не командой).
    Этап 70 (R6 — шаг 1): знание «из файла «имя»» отвечает «Из файла
    «имя»» с тем же уровнем честности (файл опыта, factkind.is_file).
    """
    # Спор раньше всего: спорящее знание не отвечает за себя — сначала
    # спор, потом (если спора нет) обычный путь факта с цепочками.
    if subject_question:
        conflicting = triples.dispute_reply(state.memory, key, value)
        if conflicting is not None:
            return conflicting
    lines: List[str] = []
    if via is not None:
        lines.append("«{}» — синоним «{}» по вашему словарю.".format(via, key))
    if triples.parse(key, value) is not None:
        # Тройка (этап 53): структура знания видна в ответе.
        x, _link, y = triples.from_pair(key, value)
        # Источник назван честно (этапы 57+67+70, ступени R5–R6):
        # услышанное в разговоре, извлечённое из текста и принесённое
        # файлом опыта говорят, откуда знание; остальной ответ (цепочки,
        # ссылки) работает как у любого факта.
        kind = state.memory.kind(key)
        if kind == factkind.TALK:
            lines.append("Вы сказали в разговоре: «{}» — {} — «{}»."
                         .format(x, triples.LINK, y))
        elif kind == factkind.TEXT:
            lines.append("Из вашего текста: «{}» — {} — «{}»."
                         .format(x, triples.LINK, y))
        elif factkind.is_file(kind):
            lines.append("Из файла «{}»: «{}» — {} — «{}»."
                         .format(factkind.file_name(kind), x, triples.LINK, y))
        else:
            lines.append("Я это помню: «{}» — {} — «{}»."
                         .format(x, triples.LINK, y))
    else:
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
    kind = state.memory.kind(key)
    if kind == factkind.TALK:
        # Знание «из разговора» (этап 57): «почему» честно называет
        # источник — услышано в речи, уверенность не выше «скорее уверен».
        reason = "из разговора «{}»".format(key)
    elif kind == factkind.TEXT:
        # Знание «из текста» (этап 67): «почему» честно называет источник —
        # извлечено из скармливаемого материала (тот же уровень честности,
        # что у разговора: материал дал человек, но не командой).
        reason = "из вашего текста «{}»".format(key)
    elif factkind.is_file(kind):
        # Знание «из файла» (этап 70, R6): «почему» называет источник
        # точно — из какого файла пришло знание.
        reason = "из файла «{}» «{}»".format(factkind.file_name(kind), key)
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
    confidence = chain_confidence(shortest)
    if kind in (factkind.TALK, factkind.TEXT) or factkind.is_file(kind):
        # Услышанное в разговоре (этап 57), извлеченное из текста
        # (этап 67) и принесённое файлом опыта (этап 70): уверенность
        # не выше «скорее уверен» — данное человеком, но не командой
        # (каждый вид знания честно слабее предыдущего).
        confidence = downgrade(confidence)
    return "\n".join(lines), reason, confidence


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


def form_key(memory: Memory, word: str) -> Optional[str]:
    """Единственный ключ памяти с тем же корнем, что у слова / None (этапы 36+38; единый взгляд — этап 63).

    Слово в форме («столицу») находит ключ («столица»), если он один:
    два и больше — честно None (не угадать, кто из них «тот самый»).
    Ключ, равный слову, не считается: точное совпадение — дело
    точного поиска. Одно место правила для фактов (form_lookup),
    знакомых слов (wordfacts._find_fact) и вопросов по ролям
    (roles._known_form, этап 63). Этап 63 — единый взгляд формы:
    субъект тройки — тот же «ключ» для корня («москву» найдёт
    «москва это столица россии»), как пары и тройки стали одним
    фактом в word_fact (этап 62); без этого перефразировки на
    тройках молчали бы.
    """
    candidates: List[str] = []
    for fact_key, fact_value in memory.items():
        if text.normalize(fact_key) == word:
            continue  # точное совпадение — дело точного поиска
        # Понятие для корня: субъект тройки (если ключ — тройка)
        # или сам ключ. Многословный ключ корнем с одним словом
        # не совпадает — как и раньше.
        sides = triples.parse(fact_key, fact_value)
        concept = sides[0] if sides is not None else text.normalize(fact_key)
        if morph.alike(concept, word):
            candidates.append(fact_key)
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


def downgrade(confidence: str) -> str:
    """Понижает «уверен» до «скорее уверен», ниже не трогает.

    Кирпичик честности (этап 36): догадка — форма слова или понимание
    вопроса по ролям (roles.reply, этап 63) — не может быть увереннее
    «скорее уверен», но «не уверен» понижать незачем. Одно место
    правила для всех, кто показывает угаданное знание; с этапа 63
    публичный (был _downgrade — появился второй потребитель).
    """
    return "скорее уверен" if confidence == "уверен" else confidence


def form_reply(key: str, value: str, form: str,
               state: AppState) -> Tuple[str, str, str]:
    """Ответ по факту, найденному через форму слова: (текст, причина, уверенность).

    Строится на кирпичике fact_reply (цепочки и ссылки работают как
    у прямого факта) с честной пометкой: ««столицу» — похоже на форму
    слова «столица», которое я знаю» — сначала оговорка, потом сам
    факт; уверенность — не выше «скорее уверен» (догадка о слове,
    а не точное знание: форма могла подойти и случайно). Этап 63
    (единый взгляд формы): понятие для показа — субъект тройки, если
    ключ — тройка (совпал корень «москва», а не весь ключ «москва
    это столица россии»; см. _concept в roles); обычный ключ — сам.
    """
    reply, reason, confidence = fact_reply(key, value, state)
    sides = triples.parse(key, value)
    concept = sides[0] if sides is not None else text.normalize(key)
    reply = ("«{}» — похоже на форму слова «{}», которое я знаю:\n{}"
             .format(form, concept, reply))
    reason = ("факт из памяти «{}» (по форме слова: «{}» похожа на «{}»)"
              .format(key, form, concept))
    return reply, reason, downgrade(confidence)


def inference_reply(key: str, value: str,
                    state: AppState,
                    subject_question: bool = False) -> Tuple[str, str, str]:
    """Ответ по собственному выводу Агни: (текст, причина, уверенность) (этап 49).

    Кирпичик ступени R1: слово, вписанное самим Агни (вид «вывод»,
    analogy.commit), отвечает фактом — но честно помеченным «мой
    вывод (не факт)» и приглашением поправить («неправда» откатит —
    этап 50; научите другому — тоже откат). Строится на fact_reply:
    цепочки и ссылки работают как у факта. Уверенность «не уверен»
    (вывод честно слабее факта), причина называет источник «мой вывод
    по аналогии» — «почему» честно объясняет, откуда знание. Этап 61:
    спор касается и выводов и проверяется раньше (subject_question —
    как у fact_reply).
    """
    # Спор раньше пометки вывода: «кит это рыба» (вывод) против «кит
    # это млекопитающее» (факт) — это спор, а не вывод.
    if subject_question:
        conflicting = triples.dispute_reply(state.memory, key, value)
        if conflicting is not None:
            return conflicting
    reply, reason, _confidence = fact_reply(key, value, state)
    # Первая строка fact_reply («Я это помню: …») не подходит выводу —
    # вывод не «помнят», его сделали; заменяем на честную строку вывода,
    # остальное (цепочки, ссылки) остаётся как есть.
    lines = reply.splitlines()
    if lines and lines[0].startswith("Я это помню: "):
        if triples.parse(key, value) is not None:
            x, _link, y = triples.from_pair(key, value)
            lines[0] = "Я вывел это сам (не факт): «{}» — {} — «{}».".format(
                x, triples.LINK, y)
        else:
            lines[0] = "Я вывел это сам (не факт): {} = {}.".format(key, value)
        reply = "\n".join(lines)
    reason = "мой вывод по аналогии: {} = {}".format(key, value)
    return reply, reason, "не уверен"
