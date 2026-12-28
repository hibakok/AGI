# -*- coding: utf-8 -*-
"""Кузница: гипотеза класса из материала — знание растёт из
примеров (этап 473).

КОРЕННАЯ РАНА (фронт «единая петля роста», шаг 5 части 15 —
«ПРОГРАММЫ, ПИШУЩИЕ ЗНАНИЕ»; замер ДО кода — tools/
probe473_before.py, сцена Г КРАСНАЯ живым оборотом): орган роста
писал СПОСОБНОСТИ, но никогда — ЗНАНИЕ. Правда «пёстры из зола
крап бусина» = «зола крап» — отбор по классу, которого знание не
знает, — невыразима ни одной строковой программой: все поиски
честно молчали, правка человека умирала, обобщение из примеров
не происходило НИКОГДА. Система не образовывала понятий сама —
знание росло только буквальной речью человека.

ЛЕЧЕНИЕ — ПЯТАЯ дорога поиска в forge.try_subject (после фильтра,
до мета-поиска ночи; порядок честности: вычисленная строка точнее
выведенного класса — гипотеза слабее всех строковых правд):
правда батареи — отбор по НЕИЗВЕСТНОМУ классу. Класс-слово —
последнее не-предложное слово предмета («пёстры из» ->
«пёстры»), приведено к единственному числу ОДНИМ источником со
слухом пачки (classword.reduce_class — таблица главнее
морфологии). Члены — слова ответов материала.

ГЕЙТЫ — САМЫЕ СТРОГИЕ (знание — память программы: ложь здесь
отравляет все формы знания):

- материал формы «знание» (462): ответ — подсписок входа, есть
  и оставленные, и выброшенные слова, пар не меньше двух, входы
  разные, ответы разные (один источник — forge_knowledge.
  _sublist_of);
- НЕПРОТИВОРЕЧИВОСТЬ: слово, оставленное в одном примере, не
  бывает выброшенным в другом (где оно есть во входе) — иначе
  класса нет, есть шум;
- НИ ОДИН член не имеет ИНОГО класса в живой таблице (чужой факт
  главнее вывода — спор не наш суд, молчание честно); член того
  же класса — уже известная правда, посадка не нужна;
- класс-слово чисто: одно слово, не короче 3 знаков, приведение
  состоялось или слово уже единственное;
- ЭКРАН ИММУНИТЕТА (456 жив той же точкой — sandbox.make): чертёж
  формы «знание» строится со СНИМКОМ-ОВЕРЛЕЕМ (знание ещё НЕ
  писано), а ПОСАДКА тройками — ТОЛЬКО после зелёных проверок
  песочницы (не прошла — откат: посаженные ключи снимаются,
  память не отравлена).

ПОРЯДОК МОНТАЖА (рана отравления лечится порядком): чертёж
(снимок с гипотезой) -> посадка тройками вида «вывод» ->
sandbox.make (проверки + экран иммунитета видят ЖИВУЮ таблицу
с посаженным) -> зелёные? нет — ОТКАТ посаженного. Реестр:
форма «знание» («знание», («класс», X)) — восстановление читает
живую таблицу (тройки вида «вывод» переживают перезапуск памятью;
потерянная память — способность честно молчит).

ЧЕСТНОСТЬ ОТВЕТА: гипотеза — ВЫВОД, не факт: текст монтажа
говорит это прямо, уверенность «не уверен» (уверенным класс
станет, когда человек подтвердит — контур подтверждения stated
жив: услышанная пачка/тройка того же смысла делает вывод фактом).

Кирпичики модуля (по методике: вход, выход, функция):

- is_hypothesis(program) -> bool — форма программы: «гипотеза»?;
- class_word(subject) -> слово / None — класс-слово предмета
  (последнее не-предложное слово);
- find(subject, examples, state) -> («ок», программа) / None —
  поиск гипотезы по примерам (все гейты выше);
- overlay(program, table) -> {слово: класс} — таблица с гипотезой
  (снимок для чертежа и экрана);
- knowledge_program(program) -> («знание», («класс», X)) — форма
  реестра (монтаж — существующая форма 462);
- build(subject, program, examples, state) -> Blueprint — чертёж
  со снимком-оверлеем;
- plant(program, state) -> [ключи] — посадка тройками «вывод»;
- rollback(keys, state) -> None — откат посадки (монтаж не встал).

Модуль — дорога кузницы над знанием: знает forge_knowledge (форма
и приведение класса), triples, factkind и AppState; ни про фразу,
ни про консоль, ни про хранение он не знает.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

if TYPE_CHECKING:  # только для аннотаций (цикл импортов с state)
    from .state import AppState
    from .blueprint import Blueprint

_Example = Tuple[str, str]

# Минимальная длина класса-слова: короче — обрывок, не класс.
MIN_CLASS_CHARS = 3


def is_hypothesis(program) -> bool:
    """Программа — форма «гипотеза»? (маркер + класс + члены)."""
    return (isinstance(program, tuple) and len(program) == 2
            and program[0] == "гипотеза"
            and isinstance(program[1], tuple) and len(program[1]) == 2
            and isinstance(program[1][0], str) and program[1][0]
            and isinstance(program[1][1], tuple)
            and all(isinstance(one, str) and one
                    for one in program[1][1]))


def class_word(subject: str) -> Optional[str]:
    """Класс-слово предмета формы выбора / None.

    ФОРМА ВЫБОРА (один источник с самоучителем — FROM_WORD):
    предмет кончается предлогом «из», класс — слово ПЕРЕД ним,
    а перед классом — не больше ОДНОЙ головы двери: врождённое
    вопросное слово (synapply.ASK_WORDS: «какие глим из»),
    повелительная форма (requestform.imperative: «выбери пестров
    из») или никакой («пёстры из» — голова класс-слова сама).
    Чужие предметы — «кто летает быстро из» (глагол и наречие
    перед «из» — территория формы «связь» 466), «сколько букв
    в слове» («из» нет вовсе) — честный None: гипотеза чужой
    формы не ворует (рана каскада окна 469-Б — «быстро»
    прикидывался классом).
    """
    from .forge_selfteach import FROM_WORD

    words = subject.split()
    if len(words) < 2 or words[-1] != FROM_WORD:
        return None
    klass = words[-2]
    before = words[:-2]
    if len(before) > 1:
        return None  # перед классом больше головы — чужая форма
    if before:
        from . import requestform, synapply

        head = before[0]
        if head not in synapply.ASK_WORDS \
                and not requestform.imperative(head):
            return None
    if len(klass) < MIN_CLASS_CHARS or klass.isdigit():
        return None
    return klass


def _members(examples: List[_Example]) -> Optional[List[str]]:
    """Члены гипотезы из ответов материала / None (противоречие).

    Ответы — подсписки входов (гейт 462 ниже): член — слово
    ответа. НЕПРОТИВОРЕЧИВОСТЬ: слово, оставленное в одном
    примере, обязано оставаться во ВСЕХ примерах, где оно есть во
    входе (иначе класса нет — шум). Возврат — члены в порядке
    первого появления.
    """
    kept: List[str] = []
    for given, expected in examples:
        parts = expected.split()
        for word in parts:
            if word not in kept:
                kept.append(word)
    for given, expected in examples:
        given_words = set(given.split())
        for word in kept:
            in_given = word in given_words
            in_answer = word in expected.split()
            if in_given and not in_answer:
                return None  # выброшен там, где класс бы оставил
    return kept or None


def find(subject: str, examples: List[_Example], state: "AppState"
         ) -> Optional[Tuple[str, object]]:
    """Поиск гипотезы: («ок», программа) / None.

    Все гейты докстринга модуля; ни один не прошёл — None (молчание:
    прежние дороги отвечают как были). Экран: таблица с гипотезой
    ОБЯЗАНА воспроизводить ВСЕ примеры отбором формы «знание» —
    иначе это не класс, а подгонка.
    """
    from . import classword, forge_knowledge

    if len(examples) < 2:
        return None
    if len(set(given for given, _ in examples)) < 2:
        return None
    if len(set(answer for _, answer in examples)) < 2:
        return None
    if not forge_knowledge._sublist_of(examples):
        return None
    word = class_word(subject)
    if word is None or len(word) < MIN_CLASS_CHARS or " " in word:
        return None
    table = forge_knowledge.table(state)
    klass = classword.reduce_class(word, table)
    if not klass or len(klass) < MIN_CLASS_CHARS:
        return None
    members = _members(examples)
    if not members:
        return None
    for member in members:
        live = table.get(member)
        if live is not None and live != klass:
            return None  # чужой факт главнее вывода — спор не наш суд
    know = dict(table)
    for member in members:
        know[member] = klass
    program = ("знание", ("класс", klass))
    if not all(forge_knowledge.apply_knowledge(program, given, know)
               == expected for given, expected in examples):
        return None  # экран: отбор с гипотезой не воспроизводит материал
    return "ок", ("гипотеза", (klass, tuple(members)))


def overlay(program, table) -> dict:
    """Таблица с гипотезой: {слово: класс} (снимок чертежа)."""
    know = dict(table or {})
    if is_hypothesis(program):
        klass, members = program[1]
        for member in members:
            know[member] = klass
    return know


def knowledge_program(program):
    """Форма реестра: гипотеза -> «знание» (монтаж — форма 462)."""
    if not is_hypothesis(program):
        return program
    klass, _members = program[1]
    return ("знание", ("класс", klass))


def build(subject: str, program, examples: List[_Example],
          state: "AppState") -> "Blueprint":
    """Чертёж гипотезы: форма «знание» со СНИМКОМ-ОВЕРЛЕЕМ.

    Знание ещё НЕ писано (посадка — только после зелёных проверок):
    снимок чертежа несёт таблицу с гипотезой, чтобы проверки
    модуля видели правду способности, которой ещё нет в памяти.
    """
    from . import forge_knowledge

    return forge_knowledge.build_knowledge(
        subject, knowledge_program(program), examples,
        overlay(program, forge_knowledge.table(state)))


def plant(program, state: "AppState") -> List[str]:
    """Посадка гипотезы тройками «вывод»: [ключи] (для откката).

    Каждый член — тройка «член это класс» видом «вывод» (вывод из
    примеров, не факт: подтверждение человека усилит — контур
    stated жив). Уже известное тем же классом не трогается;
    конфликт гейтами отсеян раньше (find молчит). Возвращает
    ключи НОВЫХ записей — монтаж не встал, посадка откатывается
    (rollback): память программы не отравлена ложью.
    """
    from . import factkind, forge_knowledge, triples

    if not is_hypothesis(program):
        return []
    klass, members = program[1]
    planted: List[str] = []
    for member in members:
        key = triples.triple_key(member, klass)
        if state.memory.get_fact(key) is not None:
            continue  # уже известно — не трогаем (чужая правда жива)
        triples.set_triple(state.memory, member, klass,
                           factkind.INFERENCE)
        planted.append(key)
    return planted


def rollback(keys: List[str], state: "AppState") -> None:
    """Откат посадки: монтаж не встал — гипотеза не живёт."""
    for key in keys:
        state.memory.forget(key)
