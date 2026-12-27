# -*- coding: utf-8 -*-
"""Вопросы по выученным связям: «где R X», «что R Y», «кто R Y» (этап 177).

Вторая половина этапа 177 (первая — выслушивание связей, agi/core/
relationlisten.py; гигиена лимита строк — разделение по прецеденту
perceive.py этапа 174): фраза-высказывание выучивает связь повтором
структуры, а ВОПРОС по этой связи отвечает знанием. Дороги — та же
валюта, что у графа знания «это»-троек: «что» (вперёд), «что
является» (назад), «почему» (причина), «докажи» (доказательство),
«каких фактов не хватает» (мост) — теперь и связь-глагол: «где
находится париж» — вперёд (значение факта субъекта), «что находится
в франции» / «кто ест рыбу» — назад (субъекты фактов со значением).

«Что» двусмысленно по словам («что ест кот» — вперёд, хвост
субъект; «что ест рыбу» — назад, хвост значение): направление
решает ЗНАНИЕ, не вопросное слово — сперва родная дорога вопросного
слова, при пустоте вторая. Вопросное слово замещает предлог: «где
находится париж» держит только первое слово связи («находится»),
«что находится в франции» — полную («находится в»); совпадение
по первому слову честно работает.

Правила честности:

- вопросное слово узнаётся СУЩЕСТВУЮЩИМИ словарями roleparse
  (QUESTION_WORDS и ROLE_WORDS — ни одного нового ключевого слова);
- знания нет ни в одну сторону — честный зов научить точной фразой;
  зона живёт (причины «связи нет» в answerkind.no_answer — то же
  правило, что у обратного вывода);
- сводка о слове (wordsummary) видит факты-связи субъектом —
  кирпичик subject_facts (один источник строк для «что ты знаешь
  про X»: запись «X R Y» — такое же знание о слове, как факт
  и тройка «это»).

Кирпичики модуля (по методике: вход, выход, функция):

- question_reply(phrase, state) -> (текст, причина, уверенность) /
  None — вопрос по выученной связи (вперёд/назад/незнание);
- subject_facts(word, state) -> [(связь, значение)] — факты-связи
  субъекта для сводки о слове;
- _relation_in_question(words, relations) -> связь в вопросе /
  None — совпадение слов связи (полное или по первому слову).

Модуль — ветвь мышления (как whythink/reversemind): знает память,
текст, роли и склад связей (relationlisten); ни про консоль, ни про
хранение путей не знает.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from . import relatenegate, relationlisten, roleparse, text

if TYPE_CHECKING:  # AppState — только аннотации: ветвь не тянет состояние
    from .state import AppState


# ЭТАП 466: связка «из» в вопросе — граница вопроса-ВЫБОРА
# («кто дышит жабрами из кот акула» — материал за ней): врождённая
# ветвь такой вопрос не разбирает (самоучитель кормит орган
# роста). Одна константа на ветвь, слово — то же, что у выбора
# по классу (forge_selfteach.FROM_WORD).
FROM_WORD = "из"


def subject_facts(word: str, state: AppState) -> List[Tuple[Tuple[str, ...], str]]:
    """Факты-связи субъекта: [(связь, значение)] по ключам «X R Y».

    Скан ключей памяти, начинающихся с «X » и разбираемых известной
    связью (relationlisten.parse_known): сводка о слове («что ты
    знаешь про париж») видит записи связей, как видит факты и тройки
    «это». Порядок — алфавит ключей памяти (как Memory.items):
    детерминизм. Пусто — связей о слове нет.
    """
    word = text.normalize(word)
    if not word:
        return []
    found: List[Tuple[Tuple[str, ...], str]] = []
    for key, _value in state.memory.items():
        if not key.startswith(word + " "):
            continue
        known = relationlisten.parse_known(key.split(), state.relations)
        if known is None or known[0] != word:
            continue
        _subject, relation, value = known
        found.append((relation, value))
    return found


def dispute_note(state, subject: str,
                  relation: Tuple[str, ...]) -> str:
    """Строка спора фактов-связей при записи: «Мои факты спорят: …» / «».

    Спор — один субъект и одна связь, но РАЗНЫЕ значения: «париж
    находится в франции» и «париж находится в италии» (обе записи —
    разные ключи памяти; молчаливое перечисление в вопросе спором
    не считается — спор называется в момент записи, как у «это»-троек
    этапа 61: одна честность на всё знание). Одинаковое значение
    (повтор фразы) — не спор: пустая строка. Порядок сторон — алфавит
    ключей памяти (устойчив); вид знания помечен скобкой у не-фактов
    (прецедент — triples.line).
    """
    from . import factkind  # лениво: метки вида у прямой зависимости

    link = " ".join(relation)
    subject = text.normalize(subject)
    prefix = subject + " " + link + " "
    sides: List[str] = []
    values = set()
    for key, _value in state.memory.items():
        if not key.startswith(prefix) or len(key) <= len(prefix):
            continue
        value_part = key[len(prefix):]
        values.add(text.normalize(value_part))
        normalized = factkind.normalize(
            state.memory.kind(key) or factkind.FACT)
        if normalized == factkind.INFERENCE:
            mark = " (мой вывод)"
        elif normalized == factkind.TALK:
            mark = " (из разговора)"
        elif normalized == factkind.TEXT:
            mark = " (из текста)"
        elif factkind.is_file(normalized):
            mark = " (из файла «{}»)".format(factkind.file_name(normalized))
        else:
            mark = ""
        sides.append("«{}» — {} — «{}»{}".format(
            subject, link, value_part, mark))
    if len(values) < 2:
        return ""
    return (" Мои факты спорят: {} — какой из них верен?"
            .format(" и ".join(sides)))


def _relation_in_question(words: List[str], relations: "relationlisten.Relations"
                          ) -> Optional[Tuple[Tuple[str, ...], int, List[str]]]:
    """Связь в вопросе: (полная связь, совпавших слов, хвост) / None.

    Вопросное слово замещает предлог: «где находится париж» держит
    только первое слово связи («находится»), «что находится
    в франции» — полную («находится в»). Совпадение ищется от
    ПОЛНОЙ связи вниз (полное главнее); главнее длиннее совпадение,
    при равных — более раннее (детерминизм). Позиция 0 — вопросное
    слово, связь с него не начинается.
    """
    best: Optional[Tuple[Tuple[str, ...], int, List[str]]] = None
    for relation in relations.list_relations():
        for start in range(1, len(words)):
            for size in range(len(relation), 0, -1):
                if start + size > len(words):
                    continue
                if tuple(words[start:start + size]) != relation[:size]:
                    continue
                tail = words[start + size:]
                if not tail:
                    break
                if best is None or size > best[1]:
                    best = (relation, size, tail)
                break
    return best


def question_reply(phrase: str, state: AppState
                   ) -> Optional[Tuple[str, str, str]]:
    """Вопрос по выученной связи: (текст, причина, уверенность) / None.

    Дороги: «где R X» — вперёд (факты субъекта X при связи R);
    «что R Y» / «кто R Y» — назад (факты со значением Y при связи R).
    «Что» двусмысленно по словам («что ест кот» — вперёд, хвост
    субъект; «что ест рыбу» — назад, хвост значение): направление
    решает ЗНАНИЕ, не вопросное слово — сперва дорога вопросного
    слова, при пустоте вторая (прецедент — двусмысленность
    meaninglisten честно молчит, здесь память сама называет сторону).
    Вопросное слово узнаётся существующими словарями roleparse
    (QUESTION_WORDS и ROLE_WORDS — никаких новых ключей). Знания
    нет ни в одну сторону — честный зов научить; зона живёт
    (причины «связи нет» в no_answer, как у обратного вывода).
    """
    words = text.normalize(phrase).split()
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    if not words or words[0] not in roleparse.QUESTION_WORDS:
        return None
    # Этап 226 (ревизия 30, находка живой пробы ДО кода): обороты
    # событий восприятия («что происходит в видео/звуке X») — дело
    # СВОИХ ветвей (cinemind/soundmind): предлог «в» — часть оборота,
    # а связь «в» выучивается живой речью легко, и ветвь связей
    # перехватывала вопрос раньше ветви видео, отвечая «связи нет»
    # на живой оборот. Оборот обязан уходить своей ветви: вопрос
    # о событиях потока — не вопрос по связи.
    if " ".join(words).startswith(
            ("что происходит в видео", "что происходит в звуке")):
        return None
    # Этап 253 (ревизия 53, живая проба ДО кода — tools/
    # probe253_before.py): вопрос причины («почему X R Y») — не
    # вопрос по связи: он спрашивает ПОЧЕМУ, а не КТО/ЧТО при
    # связи. До этапа «почему кот ест рыбу» отвечал обратным
    # вопросом по связи («Один ест „рыбу“: «кот»»), перехватывая
    # дорогу у причины из опыта (causelisten) и у почему-машины
    # (whythink). Роль «почему» — честный None здесь: вопрос
    # живёт своей ветвью причины (прецедент — обороты видео/звука
    # этапа 226 тем же местом).
    if roleparse.role_word(words[0]) == "почему":
        return None
    # ЭТАП 466 (фронт «единая петля роста», шаг 3 части 15 — форма
    # «связь»): вопрос-ВЫБОР со списком («кто дышит жабрами из кот
    # акула») — не запрос всей таблицы, а выбор из материала: связка
    # «из» отделяет материал, перебор фактов — работа самоучителя
    # (forge_selfteach.link_theme: правда кормит орган роста парой).
    # До этапа связь «дышит» находилась в вопросе, хвост «жабрами
    # из кот акула» не находил значения — и врождённая ветвь честно
    # отказывала, УМИРАЯ материалом для органа роста (проба 466,
    # сцена Б КРАСНАЯ). Тот же прецедент «вопрос не наш» (этапы
    # 226/253): None, мышление идёт к самоучителю.
    if FROM_WORD in words[1:]:
        return None
    found = _relation_in_question(words, state.relations)
    if found is None:
        return None
    relation, _size, tail = found
    tail_text = " ".join(tail)
    # Этап 241 (ревизия 45): формы «что»-семейства («чем дышит
    # кит») спрашивают то же, что «что» — БЕЗ роли (роль «что»
    # в понимании — вопрос по умолчанию, она не задаётся: живая
    # проба — «москва это что» остаётся вопросом про субъект).
    # Набор WHAT_FORMS — одно место правды для всех ветвей.
    role = roleparse.role_word(words[0]) or (
        "что" if words[0] in roleparse.WHAT_FORMS else None)
    if role is None:
        return None
    forward = _forward_answer(tail_text, relation, state)
    reverse = _reverse_answer(tail_text, relation, state)
    if role == "где":
        if forward is not None:
            return forward
        if reverse is not None:
            return reverse
    else:  # «что» / «кто»: назад — родная дорога, вперёд — запасная
        if reverse is not None:
            return reverse
        if forward is not None:
            return forward
    return _unknown_reply(role, tail_text, relation)


def _forward_answer(subject: str, relation: Tuple[str, ...],
                    state: AppState) -> Optional[Tuple[str, str, str]]:
    """Вперёд: факты субъекта X при связях СЕМЕЙСТВА R — значения / None.

    Вопросное слово замещает предлог, и связей одного семейства
    («находится в», «находится на») вопрос не различает: «где
    находится лондон» спрашивает про место ЦЕЛИКОМ — видны все связи
    семейства (первое слово связи), не только победитель алфавита
    (гигиена этапа 178: подтверждённая цепью связь была невидима
    вопросу — живая находка пробы этапа). Скан ключей памяти,
    начинающихся с «X » и содержащих связь семейства (ключи-факты
    «X R Y», значение Y — хвост ключа после связи). Ответ называет
    каждую связь с её значением; факта нет — None (звон научить
    строит question_reply, видевший обе дороги).
    """
    subject = text.normalize(subject)
    prefix = subject + " "
    links = sorted(
        " ".join(one) for one in state.relations.list_relations()
        if one and one[0] == relation[0])
    found: List[str] = []
    for key, _value in state.memory.items():
        if not key.startswith(prefix):
            continue
        rest = key[len(prefix):]
        # Этап 253 (ревизия 53): ключ причины «X R Y потому что Z» —
        # НЕ значение связи: скан хвоста после связи обязан видеть
        # оборот причины и молчать на нём (значение «рыбу потому что
        # кот любит рыбу» — мусор, живая проба хвостового вопроса
        # после записи причины). Причина — знание своей ветви.
        from . import causelisten  # лениво: без цикла импортов

        split_at = rest.find(" " + causelisten.CAUSE_MARKS[0] + " ")
        if split_at >= 0:
            continue
        # Этап 252 (ревизия 52): отрицательный ключ «X не R Y» —
        # тоже ответ о субъекте, только полярностью «не»: хвост
        # названного «не» — часть связи для скана, найденное
        # помечается «не» (значение честно названо с полярностью).
        denied = rest.startswith(relatenegate.NOT + " ")
        if denied:
            rest = rest[len(relatenegate.NOT) + 1:]
        for link in links:
            if rest.startswith(link + " ") and len(rest) > len(link) + 1:
                found.append("{}{} — «{}»".format(
                    "НЕ " if denied else "", link, rest[len(link) + 1:]))
                break
    if not found:
        return None
    listing = "; ".join(sorted(set(found)))
    return ("«{}» — {} (из разговора).".format(subject, listing),
            "связь: где «{}» — семейство «{}» из разговора".format(
                subject, relation[0]),
            "скорее уверен")


def _reverse_answer(value: str, relation: Tuple[str, ...],
                    state: AppState) -> Optional[Tuple[str, str, str]]:
    """Назад: субъекты фактов со значением Y при связи R / None.

    Скан значений памяти: факт «X R Y» имеет значение Y и ключ,
    кончающийся на «R Y» — субъект это начало ключа. Ответ
    перечисляет субъектов; никого — None (звон научить строит
    question_reply, видевший обе дороги).
    """
    link = " ".join(relation)
    value = text.normalize(value)
    suffix = " " + link + " " + value
    found: List[str] = []
    for key, fact_value in state.memory.items():
        if text.normalize(fact_value) != value:
            continue
        if not key.endswith(suffix):
            continue
        subject = key[:len(key) - len(suffix)]
        if subject:
            found.append(subject)
    if not found:
        return None
    listing = "; ".join("«{}»".format(one) for one in sorted(set(found)))
    return ("{} {} «{}» (из разговора): {}.".format(
        "Один" if len(set(found)) == 1 else "Несколько", link, value,
        listing),
        "связь: кто {} «{}» из разговора".format(link, value),
        "скорее уверен")


def _unknown_reply(role: str, tail: str,
                   relation: Tuple[str, ...]) -> Tuple[str, str, str]:
    """Честное незнание ни в одну сторону: зов научить точной фразой.

    «где» зовёт фразу-факт субъекта («кот ест …»), «что»/«кто» — фразу
    со значением («… ест рыбу»); причина «связи нет» — зона живёт
    (no_answer), как у обратного вывода. Уверенность «не уверен» —
    знание названо отсутствующим, не угадано.
    """
    link = " ".join(relation)
    tail = text.normalize(tail)
    if role == "где":
        return ("Не знаю, где «{}» {} — скажите «{} {} …», и я "
                "запомню.".format(tail, link, tail, link),
                "связи нет: где «{}»".format(tail), "не уверен")
    return ("Никого не знаю, кто {} «{}». Расскажите: «… {} {}» — "
            "и вопрос сможет ответить.".format(link, tail, link, tail),
            "связи нет: кто {} «{}»".format(link, tail), "не уверен")
