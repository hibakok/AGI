# -*- coding: utf-8 -*-
"""Ответы на вопросы, понятые по ролям (этапы 63–65, ступень R4).

Чистая половина ветви — врождённый словарь маркеров/ролей и понимание
без знания — вынесена в core/roleparse.py по лимиту строк (прецедент —
core/composite.py из mind.py); здесь знание-зависимая половина:
субъект и значение вопроса РАЗРЕШАЮТСЯ знанием (обратные вызовы
fact_lookup / form_key / subjectforms, индекс значений) и строится
ответ на кирпичиках фактов (fact_reply / inference_reply — цепочки,
ссылки, споры, пометка вывода). Старые вызовы roles.understand /
roles.alike_words / roles.asks_value работают как раньше — чистые
кирпичики переэкспортированы внизу (прецедент — переэкспорты mind.py:
_split_composite, fallback).

Ступень R4 (docs/Лестница AGI.md): смысл вопроса живёт не в точной
фразе, а НАД словами. Инверсия этапа 63: субъект вопроса — кусок
фразы, который система УЖЕ ЗНАЕТ; понимание опирается на знание,
а не на шаблон фразы. Так «москву опиши», «опиши москву» и «москва
это что» — один вопрос про «москва», порядок слов свободен.

Этап 64 — вопрос о ЗНАЧЕНИИ: субъекта во фразе нет, а кусок похож
на значение факта («назови столицу россии» — спрашивают, чем столица
россии является): ответ называет ключ — «москва = столица россии».
Глагол значения («назови») меняет порядок путей: значение раньше
субъекта; значения не нашлось — вопрос честно пробует как обычный.

Этап 65 — формы многословного субъекта и роли «кто», «где», «почему».
Формы: кусок из 2+ слов подбирается пословным корнем к известным
многословным субъектам («назови столицы франции» — субъект «столица
франции», соседняя ветвь core/subjectforms.py с индексом по корню
первого слова). Роли: вопросное слово — сигнал, О ЧЁМ спросили:
«кто» и «где» спрашивают сущность (значение пробуется раньше
субъекта, как с «назови»: «кто столица россии» хочет услышать
«москва»), «почему» — причину (ответ честно отличает знание
от объяснения: цепочка фактов показывается, а её нет — честная
строка NO_EXPLANATION). Пометка понимания называет роль: «понял
как вопрос «где» про «москва»».

Этап 66 — выученные маркеры: словарь маркеров растёт из самой речи.
Вопрос, не понятый по ролям из-за ОДНОГО незнакомого слова вокруг
знакомого субъекта («опиши москва плиз»), оставляет слову улику
(roleparse.near_miss); хранит улики core/markers.py — слово, три
вопроса и два разных субъекта, само становится маркером, и дальше
«москва плиз что» понимается как вопрос. Обучение без команд
и ключевых слов — как требует цель.

Правила честности ветви (проверяет roleparse.understand):

- субъект один: два знакомых куска — не угадывать;
- вокруг субъекта — только маркеры: чужое слово честно не понимается;
- хоть один маркер: голое слово — прямой путь фактов;
- форма слова — догадка: помечена, уверенность не выше «скорее
  уверен» (facts.downgrade);
- канон («что такое москва») понимается и прежним путём — роли
  смотрят только то, что раньше молчало.

Модуль — ветвь мышления (как core/numbers.py): понимание живёт
в roleparse, знание — здесь, ответ строится на кирпичиках фактов.
"""
from __future__ import annotations

import weakref
from typing import Callable, Dict, List, Optional, Tuple

from . import facts, factkind, morph, roleparse, subjectforms, text, triples
from .memory import Memory
from .roleparse import Question, ValueQuestion
from .state import AppState

# Честная строка «почему» без объяснения (этап 65): знание есть,
# причины нет — сказать об этом прямо, а не изображать объяснение.
NO_EXPLANATION = "Объяснить пока не могу: я знаю только сам факт."


def explained(base: str) -> bool:
    """Есть ли в ответе объяснение: цепочка вниз или ссылки вверх (этап 65).

    Кирпичик честности «почему»: fact_reply показывает цепочки
    («Ещё по цепочке») и ссылки вверх («На «X» ссылаются») — это
    и есть доступное объяснение; их нет — остаётся сам факт, и «почему»
    честно признаёт это строкой NO_EXPLANATION.
    """
    return "Ещё по цепочке" in base or "На «" in base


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


def _known_span_form(state: AppState) -> Callable[[str], bool]:
    """Проверка «у куска из 2+ слов есть форма среди субъектов» (этап 65).

    Единственное место правила для ролей: subjectforms.knows —
    пословный корень куска против многословных ключей и субъектов
    троек (индекс по корню первого слова). Кандидат живёт, только
    если он один — как у form_key для одного слова.
    """
    def knows_span_form(span: str) -> bool:
        return subjectforms.knows(state.memory, span)
    return knows_span_form


def _value_key(state: AppState) -> Callable[[str], Optional[str]]:
    """Проверка «чьё это значение»: ключ факта с таким значением / None (этап 64).

    Значение факта сравнивается с куском пословно (roleparse.alike_words):
    точно или по корню — «столицу россии» узнаёт значение «столица
    россии» факта «москва это столица россии». Кандидат должен быть
    один: два факта с одним значением («москва = столица», «париж =
    столица») — честно None: не угадать, какой из них спрашивали.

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
                 if roleparse.alike_words(words, value_words) is not None]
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
    путь fact_lookup — с синонимами; путь формы — form_key для слова
    и subjectforms.key для куска из 2+ слов, этап 65), и возвращает
    то, что вернул бы прямой поиск по субъекту. None — вопрос не понял
    или факта у субъекта нет (честно молчу, выдумывать нельзя).
    Выученные маркеры (этап 66) участвуют в проверке «маркер ли
    слово» — работают как врождённые.
    """
    question = roleparse.understand(phrase, _known(state),
                                    _known_form(state),
                                    _known_span_form(state),
                                    state.markers.words())
    if question is None:
        return None
    if question.by_form:
        if " " in question.subject:
            key = subjectforms.key(state.memory, question.subject)
        else:
            key = facts.form_key(state.memory, question.subject)
        if key is None:
            return None
        return key, state.memory.get_fact(key), None, question
    found = facts.fact_lookup(question.subject, state)
    if found is None:
        return None
    return found[0], found[1], found[2], question


def _value_known(state: AppState) -> Callable[[str], bool]:
    """Проверка «кусок — чьё-то значение» для near_miss (этап 66).

    Кусок узнался значением факта (точно или по корню, _value_key) —
    для обучения маркеру этого достаточно: значение — тот же знакомый
    кусок, вокруг которого в вопросе живут маркеры.
    """
    value_key = _value_key(state)

    def knows(span: str) -> bool:
        return value_key(span) is not None
    return knows


def _learn_marker(phrase: str, state: AppState) -> Optional[str]:
    """Заметить почти понятый вопрос: улика слову-кандидату в маркеры (этап 66).

    Вопрос не понят по ролям, но вина ровно одного незнакомого слова
    (roleparse.near_miss — вокруг единственного знакомого куска):
    сначала путь субъекта (точный, форма слова, форма куска), не
    нашлось — путь значения («назови столицу плиз»). Улика уходит
    в state.markers: три вопроса и два разных субъекта — слово само
    становится маркером. Возвращает слово, СТАВШЕЕ маркером (для
    честного отчёта), иначе None.
    """
    learned = state.markers.words()
    miss = roleparse.near_miss(phrase, _known(state), _known_form(state),
                               _known_span_form(state), learned)
    if miss is None:
        miss = roleparse.near_miss(phrase, _value_known(state),
                                   learned=learned)
    if miss is None:
        return None
    word, subject = miss
    # ЭТАП 381 (рана пробы 381: оценочное слово — язык МНЕНИЙ,
    # не украшение вопроса): улика НЕ копится оценочному слову —
    # его дом ветвь мнений (opinionhear.eval_word по корню, тот же
    # словарь, что у слуха мнений). Три мнения о разных предметах
    # («кит красивая», «море красивая», «река красивая») отдавали
    # «красивую» словарю маркеров, порог срабатывал — и ветвь ролей
    # ПОНИМАЛА новое мнение как вопрос («озеро красивая» — «понял
    # как вопрос»), отвечала тройкой ДО ветви мнений: мнение
    # умирало неслышанным (views пуст, мост 380 молчал). Пропуск
    # до склада — одно место правды; путь «плиз» и пороги маркеров
    # не трогаются вовсе (живая проба — tools/probe381_before.py,
    # сцена Г: настоящий маркер выучивается как прежде).
    from . import opinionhear  # лениво: словарь оценок — одна точка

    if opinionhear.eval_word(word):
        return None
    if not state.markers.note(word, subject):
        return None
    # Этап 138 (петля R19 — третья правка): выученный маркер — знание
    # БЕЗ факта: версия памяти не растёт, журнал памяти его не видит,
    # а зоны со словом-маркером («фонарь риф» при субъекте «фонарь» из
    # старого факта) теперь отвечаются ролями. Слово копится в свежести
    # до ближайшего закрытия зон — инкрементальное закрытие тронет
    # зоны с ним (досягаемость слова — word и корень, как у фактов).
    state.fresh.learn(word)
    return word


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ на вопрос, понятый по ролям: (текст, причина, уверенность) / None.

    Строится на кирпичиках фактов — цепочки, ссылки вверх, споры
    и пометка вывода работают как у прямого вопроса («что такое X»):
    точный субъект зовёт fact_reply (с via-синонимом и спором —
    вопрос по ролям всегда «о самом субъекте»), собственный вывод —
    inference_reply, форма — fact_reply с честной пометкой формы
    (слова — этап 36+, куска из 2+ слов — этап 65, subjectforms).
    Сверху — пометка понимания: «„москву опиши“ — понял как вопрос
    про «москва»», с ролью — «„где москва“ — понял как вопрос «где»
    про «москва»». Уверенность — не выше «скорее уверен»
    (facts.downgrade): факт точен, но понимание вопроса выведено,
    а не услышано дословно.

    Этап 64 (R4 — шаг 2): субъект не узнался — вопрос пробует
    ЗНАЧЕНИЕ («назови столицу россии» спрашивает, чем является
    столица россии: кусок похож на значение факта, ответ назовёт
    ключ — «москва»; value_reply). Глагол значения («назови»)
    меняет порядок: значение раньше субъекта — «столицу мне назови»
    с фактом «москва = столица» услышит «москва», а не рассказ
    о слове «столица»; значения не нашлось — вопрос честно пробует
    как обычный.

    Этап 65 (R4 — шаг 3): слова сущности «кто»/«где» ведут себя как
    глагол значения (roleparse.asks_identity: «кто столица россии»
    хочет услышать сущность — «москва»); роль «почему» — про причину:
    ответ показывает цепочку фактов (объяснение), а её нет — честная
    строка NO_EXPLANATION. Многословный субъект-форма («назови
    столицы франции») разрешается ветвью subjectforms.

    Этап 66 (R4 — шаг 4): вопрос не понят — но если вина одного
    незнакомого слова вокруг знакомого куска, слово получает улику
    в выученные маркеры (_learn_marker): словарь растёт из самой
    речи, обучение без команд и ключевых слов.
    """
    value_question = roleparse.asks_value(phrase) \
        or roleparse.asks_identity(phrase)
    if value_question:
        answered = value_reply(phrase, state)
        if answered is not None:
            return answered
    found = lookup(phrase, state)
    if found is None:
        # Этап 66: почти понятый вопрос оставляет улику слову-кандидату
        # в маркеры — обучение из самой речи, без команд.
        _learn_marker(phrase, state)
        if not value_question:
            return value_reply(phrase, state)
        return None
    key, value, via, question = found
    if question.by_form:
        base, reason, confidence = facts.fact_reply(key, value, state)
        if question.role == "почему" and not explained(base):
            base += "\n" + NO_EXPLANATION
        concept = _concept(key, value)
        forms = facts.forms_word(question.subject)
        if question.role is None:
            text_reply = ("«{}» — понял как вопрос про «{}», "
                          "похоже на {} «{}»:\n{}"
                          .format(phrase, question.subject, forms,
                                  concept, base))
            reason = ("{} (вопрос понял по ролям: «{}» — {} «{}»)"
                      .format(reason, question.subject, forms, concept))
        else:
            text_reply = ("«{}» — понял как вопрос «{}» про «{}», "
                          "похоже на {} «{}»:\n{}"
                          .format(phrase, question.role, question.subject,
                                  forms, concept, base))
            reason = ("{} (вопрос понял по ролям: «{}», «{}» — {} «{}»)"
                      .format(reason, question.role, question.subject,
                              forms, concept))
        return text_reply, reason, facts.downgrade(confidence)
    if via is None and state.memory.kind(key) == factkind.INFERENCE:
        base, reason, confidence = facts.inference_reply(
            key, value, state, subject_question=True)
    else:
        base, reason, confidence = facts.fact_reply(
            key, value, state, via, subject_question=True)
    if question.role == "почему" and not explained(base):
        base += "\n" + NO_EXPLANATION
    if question.role is None:
        text_reply = "«{}» — понял как вопрос про «{}»:\n{}".format(
            phrase, question.subject, base)
        reason = "{} (вопрос понял по ролям)".format(reason)
    else:
        text_reply = "«{}» — понял как вопрос «{}» про «{}»:\n{}".format(
            phrase, question.role, question.subject, base)
        reason = "{} (вопрос понял по ролям: «{}» — про «{}»)".format(
            reason, question.role, question.subject)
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

    Этап 65: роль вопроса врезается в пометку («кто столица россии» —
    «понял как вопрос «кто» про значение «столица россии»»), а «почему»
    без объяснения честно признаёт это (NO_EXPLANATION). Выученные
    маркеры (этап 66) работают как врождённые: «назови столицу плиз»
    понимается, когда «плиз» набрал улики.
    """
    question = roleparse.understand_value(phrase, _value_key(state),
                                          state.markers.words())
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
    if question.role == "почему" and not explained(base):
        base += "\n" + NO_EXPLANATION
    forms = roleparse.alike_words(question.span.split(),
                                  text.normalize(value).split())
    if question.role is None:
        note = "«{}» — понял как вопрос про значение «{}»:\n{}".format(
            phrase, question.span, base)
        reason = "{} (вопрос понял по ролям: про значение «{}»)".format(
            reason, question.span)
    else:
        note = "«{}» — понял как вопрос «{}» про значение «{}»:\n{}".format(
            phrase, question.role, question.span, base)
        reason = "{} (вопрос понял по ролям: «{}» — про значение «{}»)".format(
            reason, question.role, question.span)
    if forms:
        forms_note = ", ".join("«{}» похожа на «{}»".format(one, word)
                               for one, word in forms)
        head, tail = note.split(":\n", 1)
        note = "{} (похоже на формы слов: {}):\n{}".format(
            head, forms_note, tail)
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


# Переэкспорт чистых кирпичиков понимания (гигиена лимита строк,
# этап 65): понимание переехало в core/roleparse.py, старый код
# и проверки зовут roles.understand / alike_words / asks_value —
# имена продолжают работать (прецедент — переэкспорты mind.py:
# _split_composite, fallback, _lesson_reply).
understand = roleparse.understand
understand_value = roleparse.understand_value
alike_words = roleparse.alike_words
is_marker = roleparse.is_marker
asks_value = roleparse.asks_value
asks_identity = roleparse.asks_identity
role_word = roleparse.role_word
roles_in_markers = roleparse.roles_in_markers
