# -*- coding: utf-8 -*-
r"""СВЯЗКА ЛИТЕРАЛОВ И ОПРАВДАНИЕ ПЕРЕНОСА: скелет проверяется
знанием (этап 377).

Вынесено из explainmake.py гигиеной потолка 500 строк (прецеденты —
predicatesay.py 360, neurostore.py 357): этап 377 принёс два
правила честности СКЕЛЕТА, им — свой модуль, как ветвь кода.

РАНА (материал критического анализа сессии 193 по КОДУ, не по
планам; живая проба ДО кода — tools/probe377_before.py, сцены
А–Д; разведка — tools/explore377_skeleton.py). До этапа общий
литерал примеров НЕ проверялся знанием ВООБЩЕ — только слоты
подгонялись запросами (explainquery). Примеры ОДНОГО класса —
живая форма человека («объясни москва = город который большая» +
«объясни берлин = город который старый») — писали слово класса
литералом в скелет, и вопрос о предмете ДРУГОГО класса получал
ЛОЖЬ: «объясни щука» (тройка «рыба») отвечала «город который
хищная» — скелет заявлял чужой класс, знание молчало. Рана того
же класса, что 372 («дельфин дышит океане»: слот читал чужое
знание), только глубже: слот сегодня проверяется глаголом,
СКЕЛЕТ не проверялся НИЧЕМ. Предмет без тройки («объясни робот»)
— та же ложь из пустоты.

ЛЕЧЕНИЕ — два правила (кирпичики модуля):

- СВЯЗКА (bind): литерал, воспроизводимый запросом на ВСЕХ
  предметах группы, становится СЛОТОМ того запроса («город» —
  слот «класс», «который» — слот «род-формы»): при apply значение
  читается у СПРАШИВАЕМОГО предмета — «объясни щука» отвечает
  «рыба которая хищная», фраза, никем не сказанная (КОМПОЗИЦИЯ).
  Связка — НЕ гейт: литерал без запроса остаётся литералом
  (примеры без выводимого слова живут как раньше); страховка
  reproduce: связка, ломающая примеры, не принимается;
- ОПРАВДАНИЕ ПЕРЕНОСА (transfer_ok): предмет ВНЕ примеров
  получает каждый оставшийся ЛИТЕРАЛ оправданием — слово
  ОБЯЗАНО быть (1) словом ЯЗЫКА (GRAMMAR_WORDS: местоимения,
  предлоги — грамматика, не заявление о мире) или (2) словом
  СОБСТВЕННЫХ фактов предмета (subject_words: значение тройки,
  кортеж и значение связи, значение свойства). Литерал, который
  новый предмет не знает о себе, — ЛОЖЬ переноса: программа
  молчит (доктрина 372 «молчать, не лгать», доведённая до
  скелета). Предметы ПРИМЕРОВ не проверяются: примеры решают
  истину (гейт (а) reproduce), их слова — сказанные человеком.

Кирпичики модуля (по методике: вход, выход, функция):

- GRAMMAR_WORDS — слова языка (грамматика, не знание о мире);
- bind(программа, пары, состояние) -> программа — связка
  литералов со знанием (слоты вместо литералов);
- position_head(скелет, позиция) -> голова пробега перед
  литералом (та же валюта, что у голов слотов);
- example_subject(состояние, предмет) -> bool — предмет примеров
  (не проверяется оправданием);
- subject_words(предмет, состояние) -> {слово, …} — слова
  собственных фактов предмета (один взгляд: тройки, связи,
  свойства — те же точки правды, что у запросов);
- transfer_ok(скелет, предмет, состояние) -> bool — оправдание
  литералов при переносе на новый предмет.

Модуль знает выравнивание, запросы и сборку (explainalign,
explainquery, explainmake — лениво, без цикла импортов); ни про
консоль, ни про хранение, ни про реестр ветвей.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import explainalign, explainquery

# Скелет и программа — валюта explainmake (типы общие, импорт
# значений не нужен: bind получает и возвращает их же).
Skeleton = List[Optional[str]]
Program = Tuple[Skeleton, List[Tuple[str, Optional[str]]]]
Queries = List[Tuple[str, Optional[str]]]

# ЭТАП 377 (рана пробы 377 — оправдание литералов при переносе):
# СЛОВА ЯЗЫКА, не заявления о мире — относительные местоимения
# («зверь, который…») и предлоги головы («живёт в»). Перенос
# программы на НОВЫЙ предмет (вне примеров) оправдывает их без
# факта: грамматика — форма, не знание. Союзы («и», «но») и
# прочие служебные слова — честная граница v1 (тот же дух, что
# PREPOSITIONS: список растёт только живой пробой). Одна точка
# правды о словах языка — explainalign (импортируют и сборка,
# и связка: без циклов, список один на двоих).
GRAMMAR_WORDS = explainalign.GRAMMAR_WORDS

# Связка безглагольна у класса/свойства/род-формы; глагольную
# голову читает только кандидат «связь-объект» (голова пробега
# перед литералом — position_head, та же валюта, что у слотов).


def bind(program: Program, pairs: List[Tuple[str, str]],
         state) -> Program:
    """Связать литералы скелета со знанием: программа (этап 377).

    Литерал, который какой-нибудь запрос (explainquery.QUERIES)
    воспроизводит на ВСЕХ предметах группы, становится СЛОТОМ
    того запроса: «город» — слот «класс», «который» — слот
    «род-формы». Подгонка литерала — ТА ЖЕ, что у слотов
    (explainmake._fit_slot через голову пробега): одна точка
    подгонки на все слова. Связка — НЕ гейт: литерал без запроса
    остаётся литералом (отказ не ломает программу). Страховка
    reproduce: связка обязана воспроизводить примеры — отказ
    возвращает НЕсвязанную программу (связка не имеет права
    ломать то, что уже собрано честно).
    """
    from . import explainmake  # лениво: _fit_slot — точка подгонки

    skeleton, queries = program
    subjects = [pair[0] for pair in pairs]
    bound_skeleton = list(skeleton)
    bound_queries: Queries = []
    slot_at = 0
    for position, token in enumerate(skeleton):
        if token is None:  # существующий слот — своим запросом
            bound_queries.append(queries[slot_at])
            slot_at += 1
            continue
        if token == explainalign.PLACEHOLDER:
            continue  # место спрашиваемого — не связывается
        head = position_head(skeleton, position)
        fitted = explainmake._fit_slot(
            subjects, [token] * len(subjects), state, head)
        if fitted is None:
            continue  # литерал без запроса — остаётся литералом
        bound_skeleton[position] = None
        verb = head if fitted == "связь-объект" else None
        bound_queries.append((fitted, verb))
    bound = (bound_skeleton, bound_queries)
    if not explainmake.reproduce(bound, pairs, state):
        return program  # страховка: связка не ломает программу
    return bound


def position_head(skeleton: Skeleton,
                  position: int) -> Optional[str]:
    """Голова пробега скелета ПЕРЕД позицией литерала (этап 377).

    Пробег — слова от позиции назад до предыдущего слота (None),
    PLACEHOLDER или начала; голова — explainmake._run_head
    (предлог — с глаголом перед ним). Та же валюта, что у голов
    слотов (_slot_verb): одна точка превращения пробега в голову,
    вычислена по ИСХОДНОМУ скелету (до связки — глаголы чужих
    позиций не зависят от того, связаны ли они).
    """
    from . import explainmake  # лениво: _run_head — точка голов

    run: List[Optional[str]] = []
    for token in reversed(skeleton[:position]):
        if token is None or token == explainalign.PLACEHOLDER:
            break
        run.append(token)
    return explainmake._run_head(list(reversed(run)))


def example_subject(state, subject: str) -> bool:
    """Предмет — предмет примеров склада: True / False (этап 377).

    Предметы примеров НЕ проверяются оправданием: их слова —
    сказанные человеком (гейт (а) — примеры решают истину).
    Склада нет (прямые вызовы без состояния) — предмет честно
    «новый»: оправдание живёт (страховка от лжи сильнее молчания).
    """
    store = getattr(state, "explain", None)
    if store is None:
        return False
    try:
        return store.words(subject) is not None
    except AttributeError:
        return False


def subject_words(subject: str, state) -> set:
    """Слова СОБСТВЕННЫХ фактов предмета: {слово, …} (этап 377).

    Всё, что память говорит о предмете, без мнений о чужих словах:
    значение тройки («кит это зверь» — «зверь»), кортеж связи и
    её значение («кит живёт в океане» — «живёт», «в», «океане»),
    значение свойства («кит большой» — «большой»). Один взгляд
    на все три вида фактов — те же точки правды, что читают
    запросы (triples.lookup, relationlisten.parse_known,
    predanswer._predicate_tail): оправдание не заводит своего
    мнения о том, что есть факт (доктрина 371).
    """
    from . import predanswer, relationlisten, triples  # лениво

    words = {subject}
    found = triples.lookup(state.memory, subject)
    if found is not None:
        words.add(found[1])
    for key, _value in state.memory.items():
        parsed = relationlisten.parse_known(
            key.split(), state.relations)
        if parsed is not None and parsed[0] == subject:
            words.update(parsed[1])
            words.add(parsed[2])
        tail = predanswer._predicate_tail(key, subject, state)
        if tail is not None:
            words.add(tail)
    return words


def transfer_ok(filled: Skeleton, subject: str, state) -> bool:
    """Оправдание литералов при переносе: True / False (этап 377).

    Предмет ПРИМЕРА — оправдан всегда (примеры решают истину).
    Предмет ВНЕ примеров: каждый литерал заполненного скелета
    обязан быть словом ЯЗЫКА (GRAMMAR_WORDS) или словом
    СОБСТВЕННЫХ фактов предмета (subject_words). Слоты (None) и
    PLACEHOLDER не проверяются — они уже честны своими запросами.
    Литерал без оправдания — ЛОЖЬ переноса («город» щуке при
    тройке «рыба»): False, программа молчит (не выдумывать).
    """
    if example_subject(state, subject):
        return True
    known = subject_words(subject, state)
    for token in filled:
        if token is None or token == explainalign.PLACEHOLDER:
            continue  # слот и место спрашиваемого уже честны
        if token in known or token in GRAMMAR_WORDS:
            continue
        return False  # литерал без оправдания — ложь переноса
    return True
