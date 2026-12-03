# -*- coding: utf-8 -*-
"""Смысловые роли вопроса: субъект — знакомое слово (этап 63, ступень R4 — шаг 1; значение — этап 64, шаг 2).

Ступень R4 (docs/Лестница AGI.md): смысл вопроса живёт не в точной фразе,
а НАД словами. До этапа 63 вопрос понимался вопросными оборотами
из фиксированного списка (facts.QUESTION_PREFIXES: «что такое»,
«расскажи про»): оборот стоит в начале — факт ищется; «москву опиши»,
«москва это что», «расскажи мне про москву» оборотами не начинаются —
и честно молчали (на тройках молчало всё, кроме канона).

Инверсия этапа 63: субъект вопроса — кусок фразы, который система
УЖЕ ЗНАЕТ. Понимание опирается на знание, а не на шаблон фразы:
слова делятся на маркеры роли (вопросительные слова, глаголы речи,
заполнители — где бы они ни стояли) и субъект — единственный
знакомый кусок. Так «москву опиши», «опиши москву» и «москва это
что» — один вопрос про «москва», без общих корней с оборотом
«что такое»: порядок слов свободен, лишних слов нет.

Этап 64 — вопрос о ЗНАЧЕНИИ: субъекта во фразе нет, а кусок похож
на значение факта («назови столицу россии» — спрашивают, чем столица
россии является): ответ называет ключ — «москва = столица россии».
Это обратная сторона того же понимания: лестница прямо зовёт её
примером «что такое столица» = «столицу мне назови».

Слой маркеров — врождённый словарь (как окончания morph.ENDINGS):
вопросительные слова русского языка, глаголы речи в повелительной
форме и служебные заполнители. Это НЕ список вопросных фраз:
маркер узнаётся по одному слову в любом месте, а субъект ищется
знанием. Обучению маркерам из самой речи — следующие шаги R4.

Правила честности:

- субъект один: два знакомых куска в одной фразе — не угадывать,
  кто из них субъект (None);
- все слова вне субъекта — маркеры: чужое слово («что за город
  москва», где «город» не маркер) честно не понимается — фраза
  уходит прежним путям (знакомые слова, запасной);
- хоть один маркер: голое знакомое слово — прямой путь фактов,
  ролей там нет;
- форма слова — догадка: субъект, найденный только по корню
  («москву» вместо «москва»), отвечает с пометкой и уверенностью
  не выше «скорее уверен» (как у form_lookup);
- канон («что такое москва») понимается и прежним путём — роли
  смотрят только то, что раньше молчало.

Модуль — ветвь мышления (как core/numbers.py): чистое понимание
(understand) знает только текст и корни (text, morph), проверку
«знает ли система слово» делают обратные вызовы (fact_lookup /
form_key из core/facts.py — знание живёт в ветви фактов), а ответ
строится на кирпичиках фактов (fact_reply / inference_reply) —
цепочки, ссылки и споры работают как у прямого вопроса.
"""
from __future__ import annotations

import weakref
from typing import Callable, Dict, List, NamedTuple, Optional, Tuple

from . import facts, factkind, morph, text, triples
from .memory import Memory
from .state import AppState

# Вопросительные слова: о чём спрашивают. Закрытый класс русского
# языка — «что», «кто», «где», «когда», «почему», «сколько» с их
# формами. Одно слово — один маркер, место в фразе любое.
QUESTION_WORDS = frozenset((
    "что", "чего", "чему", "чем", "чём",
    "кто", "кого", "кому", "кем", "ком",
    "где", "куда", "откуда", "когда", "почему", "отчего", "зачем",
    "сколько", "как",
    "какой", "какая", "какое", "какие", "какого", "какую", "каким",
    "какими", "каков", "какова", "каково",
    "чей", "чья", "чьё", "чьего", "чьей", "чью",
))

# Глаголы речи: просьба назвать или показать знание. Повелительные
# формы — обе, короткая и вежливая: «опиши» / «опишите».
SPEECH_VERBS = frozenset((
    "назови", "назовите",
    "скажи", "скажите",
    "расскажи", "расскажите",
    "покажи", "покажите",
    "опиши", "опишите",
    "объясни", "объясните",
    "подскажи", "подскажите",
    "напомни", "напомните",
))

# Глаголы значения (этап 64): их вопрос спрашивает КЛЮЧ по значению —
# «назови столицу» хочет услышать «москва», а не рассказ о слове
# «столица». Они же и маркеры (входят в SPEECH_VERBS): роль глагола
# решает только порядок путей — значение раньше субъекта; значения
# не нашлось — вопрос честно пробует как обычный.
VALUE_VERBS = frozenset(("назови", "назовите"))

# Заполнители и служебные слова вокруг субъекта: местоимения,
# вежливость, предлоги «про»/«о», связки «это»/«есть»/«такое».
FILLERS = frozenset((
    "а", "ну", "вот", "ведь", "же", "бы", "ли", "ка", "ещё",
    "я", "ты", "мне", "меня", "мной", "нам", "вам", "вас",
    "пожалуйста",
    "про", "о", "об", "обо", "за",
    "это", "такое", "есть",
))

# Все маркеры роли одним словарём (вопрос — глагол речи — заполнитель).
MARKERS = QUESTION_WORDS | SPEECH_VERBS | FILLERS

# Самый длинный кусок-субъект: «столица франции» — два слова, третье —
# запас многословных ключей; длиннее вопрос не спрашивает.
MAX_WORDS = 3


class Question(NamedTuple):
    """Понятый вопрос: (субъект, маркеры вокруг, догадка ли субъект).

    subject — слова субъекта, как их сказали («москву»); markers —
    кортеж распознанных маркеров в порядке фразы; by_form — субъект
    найден по корню, а не точно (догадка, честно помечается в ответе).
    """
    subject: str
    markers: Tuple[str, ...]
    by_form: bool


class ValueQuestion(NamedTuple):
    """Понятый вопрос о значении (этап 64): (кусок, ключ, маркеры).

    span — слова, похожие на значение факта («столицу россии»); key —
    ключ факта, чьё значение узналось («москва это столица россии»);
    markers — маркеры вокруг куска. Вопрос «назови столицу россии»
    спрашивает не про слово, а про то, ЧЕМ оно является: ответ называет
    ключ («москва»).
    """
    span: str
    key: str
    markers: Tuple[str, ...]


def is_marker(word: str) -> bool:
    """Правда ли, что слово — маркер роли (вопрос, глагол речи, заполнитель).

    Кирпичик словаря маркеров: проверка одного слова, без места
    в фразе — где маркер ни стоит, он маркер.
    """
    return word in MARKERS


def asks_value(phrase: str) -> bool:
    """Правда ли, что во фразе есть глагол значения: «назови …» (этап 64).

    Кирпичик порядка путей: вопрос с «назови» спрашивает ключ по
    значению — значение пробуется раньше субъекта; без глагола
    значения субъект главнее (прямой корень честнее оглядки
    по чужим значениям, как fact_lookup главнее reverse_lookup).
    """
    return any(word in VALUE_VERBS
               for word in text.normalize(phrase).split())


def _spans(words: List[str]):
    """Все куски фразы по 1–MAX_WORDS слов, длинные раньше.

    Генератор кортежей (кусок, начало, конец): «назови столица
    франции» даёт «назови столица франции», «назови столица»,
    «столица франции»… — от длинных к коротким, от начала к концу.
    """
    for size in range(min(MAX_WORDS, len(words)), 0, -1):
        for start in range(len(words) - size + 1):
            yield " ".join(words[start:start + size]), start, start + size


def understand(phrase: str, knows: Callable[[str], bool],
               knows_form: Optional[Callable[[str], bool]] = None
               ) -> Optional[Question]:
    """Понять вопрос по ролям: субъект — знакомый кусок, вокруг — маркеры.

    knows — проверка «знает ли система это точно» (ключ памяти,
    субъект тройки, синоним — fact_lookup); knows_form — «есть ли
    у слова форма среди известных слов» (form_key, только одно слово).
    Возвращает Question или None (не понял — не выдумываю). Правила
    честности — в шапке модуля: субъект один, вокруг только маркеры,
    маркер хоть один; точное знание главнее формы (форма пробуется,
    только когда точных кандидатов нет).
    """
    words = text.normalize(phrase).split()
    if len(words) < 2:
        return None  # одно слово — прямой путь фактов, ролей нет
    candidates: List[Tuple[str, int, int, bool]] = []
    for span, start, stop in _spans(words):
        if knows(span):
            candidates.append((span, start, stop, False))
    if not candidates and knows_form is not None:
        # Форма — только для однословного куска: у многословного
        # корни сравнивать пословно — отдельный кирпичик будущего шага.
        for index, word in enumerate(words):
            if knows_form(word):
                candidates.append((word, index, index + 1, True))
    understood: List[Question] = []
    for subject, start, stop, by_form in candidates:
        rest = words[:start] + words[stop:]
        if rest and all(is_marker(word) for word in rest):
            understood.append(Question(subject, tuple(rest), by_form))
    if len(understood) != 1:
        return None  # ноль или несколько — не угадывать
    return understood[0]


def alike_words(one: List[str], two: List[str]) -> Optional[List[Tuple[str, str]]]:
    """Пословное сравнение куска со значением: пары-формы / None (этап 64).

    Кирпичик для вопросов о значении: кусок «столицу россии» похож
    на значение «столица россии» — слов столько же, каждое равно
    или форма другого (морф. корень, как у morph.match_words, но
    точное совпадение всех слов — тоже успех, ведь вопрос о значении
    ищет именно его, а не отличие). Возвращает список пар несовпавших
    точно слов (пустой — точное совпадение) или None — не похоже.
    """
    if len(one) != len(two):
        return None
    forms: List[Tuple[str, str]] = []
    for word, other in zip(one, two):
        if word == other:
            continue
        if morph.alike(word, other):
            forms.append((word, other))
        else:
            return None
    return forms


def understand_value(phrase: str, value_key: Callable[[str], Optional[str]]
                     ) -> Optional[ValueQuestion]:
    """Понять вопрос о значении: кусок похож на значение, вокруг — маркеры.

    value_key — проверка «чье это значение»: возвращает ключ факта,
    чьё значение совпадает с куском (точно или пословно по корню),
    или None (нет или кандидатов много — не угадать). Возвращает
    ValueQuestion или None. Правила честности — те же: кусок один,
    вокруг только маркеры, маркер хоть один; «столицу мне назови» —
    вопрос о значении «столица», ответ назовёт ключ «москва».
    """
    words = text.normalize(phrase).split()
    if len(words) < 2:
        return None  # одно слово — прямой путь фактов, ролей нет
    understood: List[ValueQuestion] = []
    for span, start, stop in _spans(words):
        key = value_key(span)
        if key is None:
            continue
        rest = words[:start] + words[stop:]
        if rest and all(is_marker(word) for word in rest):
            understood.append(ValueQuestion(span, key, tuple(rest)))
    if len(understood) != 1:
        return None  # ноль или несколько — не угадывать
    return understood[0]


def _known(state: AppState) -> Callable[[str], bool]:
    """Проверка «система знает это слово точно»: fact_lookup — одно место.

    Ключи памяти, субъекты троек и стороны синонимов — один взгляд
    fact_lookup: что он находит, то и «знаю» (включая via-синонимы).
    """
    def knows(span: str) -> bool:
        return facts.fact_lookup(span, state) is not None
    return knows


def _known_form(state: AppState) -> Callable[[str], bool]:
    """Проверка «у слова есть форма среди известных»: form_key — одно место."""
    def knows_form(word: str) -> bool:
        return facts.form_key(state.memory, word) is not None
    return knows_form


def _value_key(state: AppState) -> Callable[[str], Optional[str]]:
    """Проверка «чьё это значение»: ключ факта с таким значением / None (этап 64).

    Значение факта сравнивается с куском пословно (alike_words): точно
    или по корню — «столицу россии» узнаёт значение «столица россии»
    факта «москва это столица россии». Кандидат должен быть один:
    два факта с одним значением («москва = столица», «париж = столица»)
    — честно None: не угадать, какой из них спрашивали.

    Гигиена скорости (прецедент — индекс субъектов троек этапа 62):
    значения индексируются по корню первого слова (стем — необходимое
    условие совпадения), кэш живёт по версии памяти (Memory.version
    растёт при каждом изменении) — сотни фактов не просматриваются
    на каждый кусок фразы.
    """
    def value_key(span: str) -> Optional[str]:
        words = span.split()
        if not words:
            return None
        candidates = _value_index(state.memory).get(morph.stem(words[0]), ())
        found = [key for value_words, key in candidates
                 if alike_words(words, value_words) is not None]
        if len(found) != 1:
            return None
        return found[0]
    return value_key


# Кэш индекса значений (гигиена скорости этапа 64): память ->
# (версия, индекс). Слабая ссылка не держит чужую память после
# конца встречи; построение — один проход по фактам.
_VALUE_INDEX: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()


def _value_index(memory: Memory) -> Dict[str, List[Tuple[List[str], str]]]:
    """Индекс значений: корень первого слова -> [(слова значения, ключ)].

    Совпадение куска со значением требует равенства числа слов
    и корня первого слова (alike_words) — корень и есть ключ индекса:
    кандидатами становятся только значения, чьё первое слово —
    возможная форма первого слова куска. Перечитывается, только
    когда память менялась (сравнение версий).
    """
    cached = _VALUE_INDEX.get(memory)
    if cached is not None and cached[0] == memory.version:
        return cached[1]
    index: Dict[str, List[Tuple[List[str], str]]] = {}
    for fact_key, fact_value in memory.items():
        value_words = text.normalize(fact_value).split()
        if value_words:
            index.setdefault(morph.stem(value_words[0]),
                             []).append((value_words, fact_key))
    _VALUE_INDEX[memory] = (memory.version, index)
    return index


def lookup(phrase: str, state: AppState
           ) -> Optional[Tuple[str, str, Optional[str], Question]]:
    """Вопрос по ролям: (ключ, значение, синоним, вопрос) / None.

    Находит факт, о котором спросили: субъект ищется знанием (точный
    путь fact_lookup — с синонимами; путь формы — form_key), и возвращает
    то, что вернул бы прямой поиск по субъекту. None — вопрос не понял
    или факта у субъекта нет (честно молчу, выдумывать нельзя).
    """
    question = understand(phrase, _known(state), _known_form(state))
    if question is None:
        return None
    if question.by_form:
        key = facts.form_key(state.memory, question.subject)
        if key is None:
            return None
        return key, state.memory.get_fact(key), None, question
    found = facts.fact_lookup(question.subject, state)
    if found is None:
        return None
    return found[0], found[1], found[2], question


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ на вопрос, понятый по ролям: (текст, причина, уверенность) / None.

    Строится на кирпичиках фактов — цепочки, ссылки вверх, споры
    и пометка вывода работают как у прямого вопроса («что такое X»):
    точный субъект зовёт fact_reply (с via-синонимом и спором —
    вопрос по ролям всегда «о самом субъекте»), собственный вывод —
    inference_reply, форма — fact_reply с честной пометкой формы.
    Сверху — пометка понимания: «„москву опиши“ — понял как вопрос
    про «москва»»: понимание фразы — догадка, и она честно видна.
    Уверенность — не выше «скорее уверен» (facts.downgrade): факт
    точен, но понимание вопроса выведено, а не услышано дословно.

    Этап 64 (R4 — шаг 2): субъект не узнался — вопрос пробует
    ЗНАЧЕНИЕ («назови столицу россии» спрашивает, чем является
    столица россии: кусок похож на значение факта, ответ назовёт
    ключ — «москва»; value_reply). Глагол значения («назови»)
    меняет порядок: значение раньше субъекта — «столицу мне назови»
    с фактом «москва = столица» услышит «москва», а не рассказ
    о слове «столица»; значения не нашлось — вопрос честно пробует
    как обычный.
    """
    value_question = asks_value(phrase)
    if value_question:
        answered = value_reply(phrase, state)
        if answered is not None:
            return answered
    found = lookup(phrase, state)
    if found is None:
        if not value_question:
            return value_reply(phrase, state)
        return None
    key, value, via, question = found
    if question.by_form:
        base, reason, confidence = facts.fact_reply(key, value, state)
        concept = _concept(key, value)
        text_reply = ("«{}» — понял как вопрос про «{}», похоже на форму "
                      "слова «{}»:\n{}"
                      .format(phrase, question.subject, concept, base))
        reason = ("{} (вопрос понял по ролям: «{}» — форма слова «{}»)"
                  .format(reason, question.subject, concept))
        return text_reply, reason, facts.downgrade(confidence)
    if via is None and state.memory.kind(key) == factkind.INFERENCE:
        base, reason, confidence = facts.inference_reply(
            key, value, state, subject_question=True)
    else:
        base, reason, confidence = facts.fact_reply(
            key, value, state, via, subject_question=True)
    text_reply = "«{}» — понял как вопрос про «{}»:\n{}".format(
        phrase, question.subject, base)
    reason = "{} (вопрос понял по ролям)".format(reason)
    return text_reply, reason, facts.downgrade(confidence)


def value_reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ на вопрос о значении: (текст, причина, уверенность) / None (этап 64).

    «Назови столицу россии» спрашивает не про слово, а про то, ЧЕМ
    оно является: кусок похож на значение факта, ответ называет ключ —
    «Я это помню: москва = столица россии» (прямое значение, цепочки
    и ссылки работают — fact_reply; собственный вывод помечен —
    inference_reply). Пометка понимания честна: «понял как вопрос
    про значение «столица россии»», а если кусок отличался формами
    слов — оговорка, как у форм («столицу россии» — похоже на формы
    слов «столица россии»). Уверенность — не выше «скорее уверен»:
    факт точен, но понимание вопроса выведено.
    """
    question = understand_value(phrase, _value_key(state))
    if question is None:
        return None
    value = state.memory.get_fact(question.key)
    if value is None:
        return None
    if state.memory.kind(question.key) == factkind.INFERENCE:
        base, reason, confidence = facts.inference_reply(
            question.key, value, state)
    else:
        base, reason, confidence = facts.fact_reply(question.key, value, state)
    forms = alike_words(question.span.split(),
                        text.normalize(value).split())
    note = "«{}» — понял как вопрос про значение «{}»:\n{}".format(
        phrase, question.span, base)
    if forms:
        forms_note = ", ".join("«{}» похожа на «{}»".format(one, word)
                               for one, word in forms)
        note = ("«{}» — понял как вопрос про значение «{}» "
                "({}):\n{}".format(phrase, question.span,
                                   "похоже на формы слов: " + forms_note,
                                   base))
    reason = "{} (вопрос понял по ролям: про значение «{}»)".format(
        reason, question.span)
    return note, reason, facts.downgrade(confidence)


def _concept(key: str, value: str) -> str:
    """Понятие для показа: субъект тройки X, обычный ключ — как есть.

    Кирпичик честного показа: форма нашла ключ-тройку «москва это
    столица россии» по корню субъекта — показывать надо «москва»
    (что совпало), а не весь ключ (где ещё «это» и «столица
    россии»). Обычный ключ показывается сам.
    """
    sides = triples.parse(key, value)
    if sides is not None:
        return sides[0]
    return text.normalize(key)
