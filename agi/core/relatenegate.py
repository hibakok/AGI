# -*- coding: utf-8 -*-
"""Отрицание у связей-действий: «пингвин не летает» (этап 252).

Ревизия 52 «Критического разбора» (13.12.2026, девяносто четвёртая
сессия; независимый анализ по КОДУ и живой пробе ДО правки — tools/
probe252_before.py; вектор столпа «Понимание — данные», честный
остаток ревизии 51). Проба нашла разрыв ХУЖЕ прогноза, живущий
в самом писателе связей (relationlisten.heard):

1. ЗАПИСЬ — МУСОР. «пингвин не ест рыбу» при выученной связи
   «ест» ФАКТИЧЕСКИ писала ПОЗИТИВНЫЙ факт с ФАНТОМНЫМ субъектом
   «пингвин не» (ключ «пингвин не ест рыбу»): parse_known не
   требует, чтобы связь стояла в начале разбора, и «не» приклеился
   к субъекту. Отрицательное знание о мире («не летает», «не пьёт
   кофе») было невыговаримо в памяти программы ВООБЩЕ — а фантомный
   факт уже попадал в граф вывода (graphedges) и сводные.
2. ПОПРАВКА — ТУПИК. «кит ест рыбу» (записано) + «кит не ест
   рыбу» (поправка живой речи): поправка не слышалась вовсе —
   неверный факт-связь жил в памяти вечно. У троек этап 251 закрыл
   то же самое («кит это не рыба» убирает сторону); у связей
   петля обучения оставалась замкнутой в тупик.
3. УРОК-ОТРИЦАНИЕ НЕ ЗАКРЫВАЕТ ЗОНУ. Вопрос зоны («пингвин ест
   что») + урок-отрицание («пингвин не ест рыбу») — урок падал
   в тот же мусор, контур обучения рвётся на самом частом виде
   человеческого ответа — отрицательном.

Механизм (никакого нового ключевого слова — требование 3 цели:
частица «не» перед связью живой речи, как у троек этапа 251):

- РАЗБОР: слова фразы (после головы-филлеров и знака вопроса)
   ищут выученную связь; «не» НЕ в начале и НЕ в конце, а ПЕРЕД
   СВЯЗЬЮ — честное отрицание (negation); фантом («пингвин не»
   как субъект) не рождается: субъект — всё до «не», значение —
   всё после связи;
- ЗАПИСЬ: ключ отрицательного факта — «X не R Y», вид знания
   НОВЫЙ «отрицание» (factkind.DENIAL: «не R» — не утверждение,
   и не спор: знание о том, чего НЕТ); повтор не перезаписывает
   вид (тот же договор, что у всех писателей);
- ПОПРАВКА: «X не R Y» при живом позитивном факте «X R Y» —
   ПОПРАВКА (позитивный факт убирается, отрицание пишется;
   счётчик «споры решены» и летопись «поправка речью» — те же
   кирпичики, что у троек этапа 251: одно правило на всё знание);
- ОТРИЦАНИЕ ЧУЖОГО: позитивного факта не было — отрицание
   просто пишется (отрицательное знание само по себе честно:
   «пингвин не летает» — правда о мире, сказанная человеком);
- ПОТРЕБИТЕЛИ: вопросы по связям (relquestion: хвосты с «не»
   находят отрицательные факты), сводка о слове (subject_facts
   видит отрицания с пометкой «не»), граф вывода (graphedges:
   отрицательное ребро не строит путь ЛОЖНОГО вывода).

Правила честности (те же, что у всех писателей):

- «?»-фраза — вопрос, не отрицание (text.asked, этап 250);
- повтор отрицания — не спор с самим собой (спор — РАЗНЫЕ
  значения одной пары X R Y; «не» + «не» — одна правда);
- детерминизм: перебор связей в порядке склада (алфавит),
  разборы — от первого слова; одинаковый опыт даёт одинаковую
  запись.

Кирпичики модуля (по методике: вход, выход, функция):

- negation(phrase, relations) -> (субъект, связь, значение) /
  None — разбор фразы с «не» перед выученной связью;
- negative_key(subject, relation, value) -> ключ «X не R Y»;
- positive_key(subject, relation, value) -> ключ «X R Y»;
- store(state, subject, relation, value) -> str — запись
  отрицания (текст ответа: новый / повтор / поправка чужого
  позитивного);
- deny_known(state, phrase) -> (текст, причина, уверенность) /
  None — выслушивание отрицания при известной связи (вызывается
  relationlisten.heard ДО разбора позитивной фразы: «не» перед
  связью — не кандидат позитивной связи);
- facts_of(word, state) -> [(связь, значение)] — отрицательные
  факты-связи субъекта (для вопросных ветвей и сводки).

Модуль — помощник выслушивания (как relationlisten): знает
память, текст и склад связей; ни про консоль, ни про хранение
путей не знает.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from . import text

if TYPE_CHECKING:  # AppState — только аннотации: ветвь не тянет состояние
    from .state import AppState

# relationlisten НЕ импортируется сверху (это создало бы цикл:
# relationlisten зовёт relatenegate в heard — этап 252): его
# кирпичики (fact_key) зовутся лениво внутри positive_key, как
# в stated — opinion (прецедент изоляции).

# Частица отрицания перед связью — тот же маркер, что у троек
# этапа 251 (DENIAL_NOT в disputesolve): «не» перед СВЯЗЬЮ —
# отрицание действия, «не» в голове фразы — сдвиг подлежащего
# (живая речь: «не кит ест рыбу» — другое подлежащее). Одно
# слово на оба модуля — живёт здесь, у связей; тройки зовут
# своё (disputesolve.DENIAL_NOT): изоляция кирпичиков прежде
# чем дублирование.
NOT = "не"

# Порог слов: отрицание при связи — короткая живая фраза
# («пингвин не летает», «я не пью кофе»); тот же потолок,
# что у кандидатов связей (MIN_WORDS/MAX_WORDS relationlisten).
MIN_WORDS = 3
MAX_WORDS = 8


def negation(words: List[str], relations
             ) -> Optional[Tuple[str, Tuple[str, ...], str]]:
    """Разбор фразы с «не» перед связью: (субъект, связь, значение) / None.

    «пингвин не ест рыбу» при связи («ест») -> («пингвин»,
    («ест»,), «рыбу»). «не» стоит НЕ в начале (не сдвиг подле-
    жащего) и НЕ в конце (не частица смысла у значения); связь —
    выученный кусок СРАЗУ ПОСЛЕ «не». Субъект — слова до «не»
    (непустой: «не ест рыбу» — не отрицание, а фраза без
    подлежащего), значение — слова после связи (непустое).
    Первое совпадение от начала (детерминизм); связи не
    выучено — None: отрицание не рождает связи (та же честность,
    что позитивное выслушивание: связь учится повтором).
    """
    if NOT not in words:
        return None
    first = words.index(NOT)
    if first == 0 or first == len(words) - 1:
        return None
    for relation in relations.list_relations():
        size = len(relation)
        start = first + 1
        if tuple(words[start:start + size]) != relation:
            continue
        rest = words[start + size:]
        if not rest:
            continue
        subject = " ".join(words[:first])
        value = " ".join(rest)
        if not subject:
            continue
        return subject, relation, value
    return None


def negative_key(subject: str, relation: Tuple[str, ...],
                 value: str) -> str:
    """Ключ отрицательного факта: «X не R Y» (прецедент — fact_key)."""
    return " ".join([text.normalize(subject), NOT,
                     " ".join(relation), text.normalize(value)])


def positive_key(subject: str, relation: Tuple[str, ...],
                 value: str) -> str:
    """Ключ позитивного факта той же пары: «X R Y» (для поправки)."""
    from . import relationlisten

    return relationlisten.fact_key(subject, relation, value)


def store(state: "AppState", subject: str, relation: Tuple[str, ...],
          value: str) -> str:
    """Записать отрицание; вернуть честный текст исхода (одна точка).

    Три исхода (в порядке проверки):
    - ПОВТОР: отрицание уже записано — не перезаписывает вид
      (тот же договор, что у всех писателей: TALK не становится
      DENIAL), текст прежний, «почему» называет повтор;
    - ПОПРАВКА: живёт позитивный факт «X R Y» — он убирается
      (memory.forget), отрицание пишется, счётчик «споры решены»
      и летопись «поправка речью» пишутся ЗВЕРЩИМ (одна точка
      на поправку — счётчик и летопись всегда вместе);
    - НОВОЕ: ни того ни другого — отрицание пишется видом DENIAL.
    """
    from . import bio, factkind

    key = negative_key(subject, relation, value)
    existing = state.memory.get_fact(key)
    if existing is not None:
        return "повтор"
    positive = positive_key(subject, relation, value)
    had_positive = state.memory.get_fact(positive)
    if had_positive is not None:
        state.memory.forget(positive)
        state.counters.bump("споры решены")
        state.bio.note("поправка речью", "{} = {}".format(
            subject, " ".join([NOT, " ".join(relation), value])))
        kind = "поправка"
    else:
        kind = "новое"
    state.memory.set_fact(key, text.normalize(value), factkind.DENIAL)
    state.bio.note("отрицание из разговора", text.normalize(subject))
    return kind


def deny_known(state: "AppState", phrase: str
               ) -> Optional[Tuple[str, str, str]]:
    """Выслушивание отрицания при известной связи: ответ / None.

    Вход — живая фраза (знак вопроса и филлеры головы срезаны
    вызывающим). Разбор negation: не разобралось — None (фраза
    идёт путём позитивного выслушивания, как раньше). Разобралось
    — запись store и честный ответ: текст называет отрицание
    отрицанием («НЕ ест»), «почему» называет источник («из
    разговора: вы сказали»), уверенность «скорее уверен» (та же
    честность, что у позитивных связей: фразы сказал человек).
    """
    from . import roleparse

    words = text.normalize(phrase).split()
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    if not (MIN_WORDS <= len(words) <= MAX_WORDS):
        return None
    found = negation(words, state.relations)
    if found is None:
        return None
    subject, relation, value = found
    outcome = store(state, subject, relation, value)
    link = " ".join(relation)
    if outcome == "повтор":
        reason = ("из разговора: вы уже говорили «{}» — не {} — "
                  "«{}»".format(subject, link, value))
    elif outcome == "поправка":
        reason = ("поправка отрицанием: убрано «{} — {} — {}», "
                  "записано отрицание".format(subject, link, value))
    else:
        reason = ("из разговора: вы сказали «{}» — не {} — «{}»"
                  .format(subject, link, value))
    reply = ("Услышал и запомнил: «{}» — НЕ {} — «{}»{}.".format(
        subject, link, value,
        " (прежде я думала наоборот — поправила)" if outcome == "поправка"
        else ""))
    return reply, reason, "скорее уверен"


def facts_of(word: str, state: "AppState"
             ) -> List[Tuple[Tuple[str, ...], str]]:
    """Отрицательные факты-связи субъекта: [(связь, значение)].

    Скан ключей памяти, разбираемых negation (для вопросных ветвей
    и сводки о слове): «пингвин не летает» при связи «летает» —
    («пингвин», («летает»,), «рыбу»-хвост) отдаётся парой
    (связь, значение). Порядок — алфавит ключей памяти (детер-
    минизм). Пусто — отрицаний о слове нет.
    """
    word = text.normalize(word)
    if not word:
        return []
    found: List[Tuple[Tuple[str, ...], str]] = []
    for key, _value in state.memory.items():
        if NOT not in key:
            continue
        known = negation(key.split(), state.relations)
        if known is None or known[0] != word:
            continue
        _subject, relation, value = known
        found.append((relation, value))
    return found


def deny_zone_lesson(phrase: str, state: "AppState"
                     ) -> Optional[Tuple[str, str, str]]:
    """Урок-отрицание ждущей зоны ДО выученной связи: ответ / None.

    Третий разрыв живой пробы ДО кода (tools/probe252_before.py):
    вопрос зоны («пингвин ест что») + урок-отрицание («пингвин
    не ест рыбу») — урок падал в запасной отказ: связь «ест» ещё
    не выучена (deny_known молчит), а _matches_head зоны срывается
    на «не» в уроке (подпоследовательность по корням не растёт).
    Контур обучения рвётся на самом частом виде человеческого
    ответа — отрицательном.

    Правило честности: «не» перед связью — часть ПОЛЯРНОСТИ урока,
    не часть ГОЛОВЫ. Матч зоны идёт по чистым словам (без «не»),
    как у позитивного урока; «не» возвращается в ЗНАНИЕ: связь
    рождается парой «зона + урок» (как у zonelesson.heard этапа
    237), знание пишется ОТРИЦАНИЕМ (ключ «X не R Y», вид DENIAL).

    Вход — фраза урока. None — фраза не урок-отрицание (нет
    «не» перед связью, нет ждущей зоны, головы не совпали):
    фраза идёт обычным путём, как раньше.
    """
    from . import zonelesson

    words = zonelesson._prepared(phrase)
    if words is None or NOT not in words:
        return None
    # «не» в голове/хвосте без связи рядом — не урок-отрицание
    # (сдвиг подлежащего или частица смысла): чистим только «не»,
    # СТОЯЩЕЕ ПЕРЕД СВЯЗЬЮ головы. Матч зоны — по чистым словам.
    stripped = [word for word in words if word != NOT]
    if len(stripped) == len(words):
        return None  # «не» не было вовсе — позитивный урок
    pair = zonelesson._waiting_pair(stripped, state)
    if pair is None:
        return None
    head, tail, asked, piece = pair
    # Голова урока из чистых слов (без «не»): [пингвин, ест].
    # Позиция «не» в оригинале — перед связью: ищем её между
    # субъектом и связью исходных слов (первое «не» после
    # субъекта, до хвоста). Субъект — слова до «не», связь —
    # голова после (как у negation: связь выучивается парой
    # ниже, до пары она не в складе — здесь она из ГОЛОВЫ урока).
    index = words.index(NOT)
    subject = " ".join(words[:index])
    if not subject:
        return None
    link = tuple(head[-1:])
    if len(head) < 2:
        return None  # голова без связи — не урок (тот же порог zonelesson)
    value = " ".join(tail)
    if not value:
        return None
    # Связь рождается парой «зона + урок» (как у zonelesson.heard:
    # вопрос и урок — две фразы, несшие связь; learn считает
    # встречу пары рождением).
    state.relations.learn(link, phrase)
    outcome = store(state, subject, link, value)
    state.relations.forget(phrase)
    note = ""
    if piece is not None:
        note = " " + zonelesson._turn_born(piece, asked, phrase, state)
    link_text = " ".join(link)
    reason = ("из разговора: вы ответили на «{}» — «{}» — НЕ {} — «{}»"
              .format(asked, subject, link_text, value))
    if outcome == "поправка":
        reason += " (прежде я думала наоборот — поправила)"
    reply = ("Услышал и запомнил урок для вашего вопроса: «{}» — "
             "НЕ {} — «{}». Связь «{}» я поняла сама из вашей пары — "
             "вопрос «{}» и урок «{}» — вывод, не факт.{}"
             .format(subject, link_text, value, link_text, asked,
                     text.normalize(phrase), note))
    return reply, reason, "скорее уверен"
