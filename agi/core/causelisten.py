# -*- coding: utf-8 -*-
"""Выслушивание причин: «X R Y потому что Z» — причина становится знанием (этап 253).

СТОЛП «Понимание — данные» (ревизия 53 «Критического раззора», живая
проба ДО кода — tools/probe253_before.py; честный остаток ревизии
46: блокатор 2 «причинность» — ЖИВ). Независимый анализ по КОДУ
нашёл ТРИ стороны одного разрыва (все — требования 2/3/9 цели:
причина — одна из самых частых вещей человеческой речи, а память
программы не могла хранить её ВООБЩЕ):

1. ПРИЧИНА НЕ ЗАПИСЫВАЛАСЬ. «камень падает потому что земля тянет
   камень» — запасной отказ: ни писатели троек (stated), ни писатели
   связей (relationlisten) не видят «потому что».
2. ПРИЧИНА-ОПЫТ ЗАГРЯЗНЯЛА ТРОЙКУ: «кит это млекопитающее потому
   что кит кормит детей молоком» выслушивалась тройкой с мусором.
3. КОНТУР ОБУЧЕНИЯ РВАЛСЯ: зона «почему камень падает» + реплика
   «потому что земля тянет камень» + повтор вопроса — отказ.

Полная история механизма и честных правил — docs/части/ROADMAP_23.md
(этап 253) и этапы 271/274; здесь — только действующие кирпичики:

- CAUSE_MARKS: обороты причины («потому что», «потому», «так как»,
  «поскольку»);
- cause_split(phrase) -> (порция, причина) / None: деление фразы
  по ПЕРВОМУ обороту причины;
- cause_question(phrase, state) -> (X, R, Y) / None: вопрос
  «почему X R Y» (тройка, связь по складу или предикат-порция
  этапа 274: «почему вода мокрая» — субъект, ПУСТАЯ связь, значение);
- heard(phrase, state) -> (текст, причина, уверенность) / None:
  выслушивание причины: запись причины видом «причина» и порции
  фактом; порция без разбора — причина-кандидат (_pending, этап
  274: порция — кандидат склада связей, причина живёт кандидатом
  вида CAUSE до рождения связи);
- cause_reply(phrase, state) -> (текст, причина, увер.) / None:
  ответ на «почему X R Y» из памяти причин;
- waiting(phrase, state) -> bool: правда ли реплика «потому что Z»
  отвечает ждущей зоне-вопросу «почему X R Y»;
- hear_bare(phrase, state) -> (текст, причина, увер.) / None:
  голая реплика причины закрывает ждущую зону.

Тексты показа — модуль causetext (гигиена этапа 274, прецедент
sanstext.py). Модуль — писатель причин рядом с relatenegate
(отрицания) и relationlisten (связи): знает text, roleparse,
triples, relationlisten, factkind — не знает ни консоль, ни
порядок мышления (его держит skillreg).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import relationlisten, roleparse, text, triples
from . import causetext  # гигиена этапа 274: тексты показа — в своём модуле
from .state import AppState

# Обороты причины живой речи: первое вхождение от начала фразы
# делит её на порцию и причину. Порядок списка — порядок проверки
# (длиннее — раньше: «потому что» прежде «потому»; детерминизм).
CAUSE_MARKS = (
    "потому что",
    "так как",
    "поскольку",
    "потому",
)

# Минимум слов порции (субъект + связь) и причины: короче — не части.
MIN_SIDE = 2


def cause_split(phrase: str) -> Optional[Tuple[str, str]]:
    """Деление фразы по обороту причины: (порция, причина) / None.

    «камень падает потому что земля тянет камень» -> («камень
    падает», «земля тянет камень»). Первое вхождение оборота от
    начала (детерминизм); оборот — СРЕДИ фразы (порция и причина
    непусты: «потому что…» без порции — не причина, а вопрос зоны
    или фраза; «…потому что» без причины — оборот без хвоста, None).
    Формы оборота — CAUSE_MARKS; нормализация — вызывающего.
    """
    words = text.normalize(phrase).split()
    for mark in CAUSE_MARKS:
        piece = mark.split()
        size = len(piece)
        for start in range(0, len(words) - size + 1):
            if tuple(words[start:start + size]) != tuple(piece):
                continue
            portion = " ".join(words[:start])
            reason = " ".join(words[start + size:])
            if len(words[:start]) < MIN_SIDE:
                continue  # порция без субъекта и связи — не причина
            if not reason:
                continue  # оборот без хвоста — не деление
            return portion, reason
    return None


def bare_split(phrase: str) -> Optional[str]:
    """Голая причина: хвост после оборота в НАЧАЛЕ фразы / None.

    «потому что кит кормит детей молоком» -> «кит кормит детей
    молоком». Оборот стоит первым (порции нет — живой ответ
    на вопрос причины зоны, как урок этапа 237: отвечающая
    реплика не повторяет вопрос). Хвост короче MIN_SIDE — None.
    Причина-с-порцией разбирается cause_split'ом (первый, длиннее):
    здесь — только ГОЛАЯ реплика причины.
    """
    words = text.normalize(phrase).split()
    for mark in CAUSE_MARKS:
        piece = mark.split()
        size = len(piece)
        if tuple(words[:size]) != tuple(piece):
            continue
        reason = " ".join(words[size:])
        if len(words[size:]) < MIN_SIDE:
            continue  # хвост без причины — не реплика причины
        return reason
    return None


def _portion_parts(portion: str,
                   state: AppState) -> Optional[Tuple[str, Tuple[str, ...], str]]:
    """Разбор порции причины: (субъект, связь, значение) / None.

    Три дороги порции (в порядке честности): тройка «X это Y»
    главнее (знание этапа 57), выученная связь «X R Y» (этап 253;
    бесхвостая — значение пустая строка, этап 271: зона-путь и
    прямой путь одной валютой), предикат-порция из двух слов
    «вода мокрая» — субъект, ПУСТАЯ связь, значение (этап 274:
    «мокрая» — предикат прилагательным; порция длиннее двух слов
    без тройки и связи — НЕ предикат — честная граница: трёхсловный
    хвост живая речь несёт связью или определением).
    """
    sides = _triple_sides(portion)
    if sides is not None:
        x, y = sides
        return x, (triples.LINK,), y
    words = text.normalize(portion).split()
    known = relationlisten.parse_known(words, state.relations)
    if known is not None:
        return known
    # Этап 271: бесхвостая связь («камень падает») — значение пусто,
    # разбор тем же кирпичиком, каким зона-путь понимал её всегда.
    sides_state = _relation_sides_state(words, state)
    if sides_state is not None:
        return sides_state
    # Этап 274: предикат-порция («вода мокрая») — субъект и
    # значение без связи; порция длиннее двух слов — не предикат.
    if len(words) == 2:
        return words[0], (), words[1]
    return None


def _triple_sides(portion: str) -> Optional[Tuple[str, str]]:
    """Стороны тройки порции: (X, Y) / None — те же ворота, что stated.

    Врезка stated.statement без мнения и маркеров головы: порция
    причины — утверждение со связкой «это» в середине, стороны
    непустые, последняя сторона — не вопросное слово ( вопрос —
    не причина). Одна точка деления фразы уже была (cause_split):
    здесь — только чистота сторон.
    """
    words = text.normalize(portion).split()
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    if words and (roleparse.role_word(words[0]) is not None
                  or roleparse.is_marker(words[0])):
        return None
    for index in range(1, len(words) - 1):
        if words[index] == triples.LINK:
            x, y = " ".join(words[:index]), " ".join(words[index + 1:])
            if x and y and not roleparse.is_marker(words[-1]) \
                    and not roleparse.role_word(words[-1]):
                return x, y
    return None


def cause_key(subject: str, relation: Tuple[str, ...],
              value: str, reason: str) -> str:
    """Ключ знания причины: «X R Y потому что Z».

    Этап 271: значение бывает ПУСТЫМ (бесхвостая связь «камень
    падает») — пустая строка в ключ не входит вовсе («камень
    падает потому что …», без двойного пробела), как hear_bare
    всегда писал зона-путь: одна валюта ключа на обе дороги.

    Этап 274: связь бывает ПУСТОЙ (предикат-порция «вода мокрая») —
    пустая связь тоже не входит в ключ («вода мокрая потому что …»,
    без двойного пробела): одна валюта на все три дороги.
    """
    parts = [text.normalize(subject)]
    if relation:
        parts.append(" ".join(relation))
    if value:
        parts.append(text.normalize(value))
    parts.extend([CAUSE_MARKS[0], text.normalize(reason)])
    return " ".join(parts)


def _portion_key(subject: str, relation: Tuple[str, ...],
                 value: str) -> str:
    """Ключ факта порции: «X R Y» (та же дорога, что всегда).

    Этап 271: пустое значение (бесхвостая связь) даёт ключ «X R» —
    ключ связи без значения, как fact_key связей всегда писал бы;
    факт пишется СВОИМ ключом, значение факта — пустая строка
    (глагол без дополнения: «камень падает» — честно пусто).

    Этап 274: пустая связь (предикат-порция «вода мокрая») даёт
    ключ «X Y» без связи — та же чистота, без двойного пробела.
    """
    if tuple(relation) == (triples.LINK,):
        return triples.triple_key(subject, value)
    if not relation:
        # Этап 274: предикат-порция — ключ «X Y» без связи
        # (fact_key писал бы двойной пробел пустой связи).
        return " ".join([text.normalize(subject),
                         text.normalize(value)])
    if not value:
        return " ".join([text.normalize(subject), " ".join(relation)])
    return relationlisten.fact_key(subject, relation, value)


def heard(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Выслушать причину: (текст, причина, уверенность) / None.

    Фраза с оборотом причины и разбираемой порцией: причина пишется
    новым видом «причина», порция — фактом «из разговора» (своя
    дорога: знания связей растут, как всегда). Повтор — не спор:
    та же правда. Уверенность «скорее уверен» (человек сказал).
    None — фраза без оборота, порция без сторон, «?»-вопрос.

    Этап 274 (живая проба ДО кода — tools/probe274_before.py):
    порция, которую НЕ разобрать (связь не выучена, тройки нет,
    предиката нет), больше НЕ убивает причину: порция уходит
    КАНДИДАТОМ в склад связей (relations.remember) — повтор
    структуры («акула дышит жабрами» + порция «кит дышит
    лёгкими») родит связь, как рождал всегда; причина живёт
    кандидатом причины (вид CAUSE, ключ по СЫРОЙ порции) —
    когда связь родится, parse_known её разберёт и честный ключ
    причины допишется парой, а кандидат тихо переедет (значение
    то же). Требования 2/3 цели: причина, сказанная ДО выученной
    связи, — тоже опыт, она не имеет права умирать запасным
    отказом.
    """
    if text.asked(phrase):
        return None
    split = cause_split(phrase)
    if split is None:
        return None
    portion, reason = split
    parts = _portion_parts(portion, state)
    if parts is None:
        return _pending(portion, reason, phrase, state)
    subject, relation, value = parts
    from . import factkind  # лениво: тот же прецедент opinion

    key = cause_key(subject, relation, value, reason)
    again = state.memory.get_fact(key) is not None
    state.memory.set_fact(key, reason, factkind.CAUSE)
    if not again and state.memory.get_fact(
            _portion_key(subject, relation, value)) is None:
        state.memory.set_fact(_portion_key(subject, relation, value),
                              value, factkind.TALK)
    link = " ".join(relation)
    # Гигиена этапа 274 (прецедент — sanstext.py): тексты показа
    # причин живут в core/causetext.py; пустые связь/значение
    # не печатаются (этапы 271/274 — та же валюта).
    shown = causetext.again(subject, link, value) if again \
        else causetext.heard(subject, link, value, reason)
    # Этап 271: пустое значение не входит в показ причины ответа —
    # «для „камень падает“», без хвостового пробела.
    shown_portion = " ".join(
        part for part in (subject, link, value) if part)
    reason_note = ("из разговора: причина «{}» для «{}»"
                   .format(reason, shown_portion))
    return shown, reason_note, "скорее уверен"


def _pending(portion: str, reason: str, phrase: str,
             state: AppState) -> Optional[Tuple[str, str, str]]:
    """Причина-кандидат до разбора порции: (текст, причина, увер.) / None.

    Этап 274 (живая проба ДО кода — tools/probe274_before.py):
    порция без разбора раньше убивала причину запасным отказом.
    Теперь порция — КАНДИДАТ склада связей (повтор структуры родит
    связь из порций), причина — КАНДИДАТ причины (вид CAUSE, ключ
    — сырая порция + оборот): когда связь родится, parse_known
    разберёт порцию, честный ключ причины напишется заново. None —
    порция из одного слова (повтора структуры из одного слова нет).
    """
    words = text.normalize(portion).split()
    if len(words) < MIN_SIDE:
        return None
    from . import factkind  # лениво: тот же прецедент opinion

    state.relations.remember(portion)
    pending_key = " ".join([text.normalize(portion), CAUSE_MARKS[0],
                            text.normalize(reason)])
    state.memory.set_fact(pending_key, reason, factkind.CAUSE)
    shown = causetext.pending(portion, reason)
    note = "причина-кандидат: {} = {}".format(pending_key, reason)
    return shown, note, "не уверен"


def cause_question(phrase: str,
                   state: Optional[AppState] = None) -> Optional[Tuple[str, str, str]]:
    """Вопрос причины по связи: («X», «R», «Y») / None.

    «почему камень падает» -> («камень», «падает», «»). Хвост после
    роли «почему» — утверждение связи-действия «X R Y»: субъект,
    связь-глагол и, возможно, значение. Значение пусто (глагол без
    дополнения: «камень падает») — честно пустая строка. Ни связи,
    ни «это» — None (тройки остались whythink: одна валюта).
    state=None — только тройки; связи требуют склада (разбор по
    состоянию — _cause_question_state, одна точка правды).

    Этап 274: предикат-порция («почему вода мокрая» — хвост
    из двух слов без «это» и без связи) разбирается предикатом:
    субъект, ПУСТАЯ связь, значение («вода», «», «мокрая») —
    та же валюта, что у бесхвостой связи этапа 271.
    """
    words = text.normalize(phrase).split()
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    if not words:
        return None
    if roleparse.role_word(words[0]) != "почему":
        return None
    tail = words[1:]
    if len(tail) < MIN_SIDE:
        return None
    sides = _triple_sides(" ".join(tail))
    if sides is not None:
        x, y = sides
        return x, triples.LINK, y
    if state is not None:
        sides_rel = _relation_sides_state(tail, state)
        if sides_rel is not None:
            subject, relation, value = sides_rel
            return subject, " ".join(relation), value
        # Этап 274: предикат-порция («вода мокрая») — два слова
        # без связи: субъект, пустая связь, значение. Длиннее двух
        # — не предикат (разбор житья связи или тройки).
        if len(tail) == 2 and tail[0] and tail[1]:
            return tail[0], "", tail[1]
    return None


def _relation_sides_state(tail: List[str],
                          state: AppState) -> Optional[Tuple[str, Tuple[str, ...], str]]:
    """Стороны утверждения-связи по складу связей состояния.

    Тот же разбор, что у parse_known, но значение может быть пустым:
    «камень падает» — субъект и связь без дополнения. Субъект —
    слова до связи (непустой), значение — слова после (может быть
    пустым: глагол без объекта). Первое совпадение от начала
    (детерминизм, тот же порядок, что parse_known).
    """
    for relation in state.relations.list_relations():
        size = len(relation)
        for start in range(0, len(tail) - size + 1):
            if tuple(tail[start:start + size]) != relation:
                continue
            subject = " ".join(tail[:start])
            if not subject:
                continue
            value = " ".join(tail[start + size:])
            return subject, relation, value
    return None


def cause_reply(phrase: str,
                state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ на «почему X R Y» из памяти причин / None.

    Почему-машина связей: вопрос разбирается cause_question, ключ
    ищется в памяти — причина отвечает «потому что Z (из разговора)».
    Причины нет — None (фраза идёт прежним путём whythink: факт-
    как-причина, путь по графу, честное «не знаю»). Уверенность
    «скорее уверен»: причина — сказанное человеком, не вывод.

    Этап 274: у предикат-порции связь ПУСТАЯ («вода мокрая») —
    префикс «вода мокрая потому что» (без пустой связи в середине,
    двойного пробела нет) находит и честный ключ, и ключ кандидата:
    та же валюта, что у пустого значения этапа 271.
    """
    asked = cause_question(phrase, state)
    if asked is None:
        return None
    subject, relation, value = asked
    # Ключ причины зависит от хвоста: перебор причин памяти по префиксу
    # «X R Y потому что» — причина любая, первая по порядку склада.
    # Этап 271: значение ПУСТО (бесхвостая связь) в префикс не входит —
    # ключ причины писался той же валюотой (cause_key этапа 271),
    # двойной пробел не ищется вовсе.
    parts = [text.normalize(subject)]
    if relation:
        parts.append(relation)
    if value:
        parts.append(text.normalize(value))
    prefix = " ".join(parts + [CAUSE_MARKS[0]])
    found = _lookup_cause(prefix, state)
    if found is None:
        return None
    reason_value, reason_key = found
    # Гигиена этапа 274: текст ответа «почему» — causetext.why;
    # пустые связь/значение не печатаются (этапы 271/274).
    answer = causetext.why(subject, relation, value, reason_value)
    return answer, "причина из разговора: {}".format(reason_key), \
        "скорее уверен"


def _lookup_cause(prefix: str,
                  state: AppState) -> Optional[Tuple[str, str]]:
    """Поиск причины по префиксу ключа: (причина, ключ) / None.

    Причины хранятся ключом «X R Y потому что Z»: спрашивают без Z —
    перебор ключей памяти, начинающихся префиксом «X R Y потому что ».
    Первое совпадение (порядок склада — детерминизм). Возвращает
    (значение-причину, ключ) для честного ответа и причины.
    """
    for key, value in state.memory.items():
        if key.startswith(prefix + " "):
            return value, key
    return None


def waiting(phrase: str, state: AppState) -> bool:
    """Правда ли реплика причины отвечает ждущей зоне «почему X R Y».

    Голая причина «потому что земля тянет камень» (без порции)
    отвечает зоне вопроса «почему камень падает»: голова зоны —
    утверждение «камень падает», реплика несёт хвост причины.
    """
    return _waiting_pair(phrase, state) is not None


def _waiting_pair(phrase: str, state: AppState
                 ) -> Optional[Tuple[str, str, str, str]]:
    """Пара «зона-вопрос + реплика причины»: (X, R, Y, причина) / None.

    Зона-вопрос причины: «почему камень падает» — утверждением связи
    (голова «камень падает»); реплика причины несёт хвост после
    оборота. Пара находится, если в складе зон живёт вопрос причины
    и реплика отвечает оборотом причины. Возвращаемое: (субъект,
    связь, значение, текст-причина) — материал для hear_bare.
    """
    if text.asked(phrase):
        return None
    reason = bare_split(phrase)
    if reason is None:
        return None
    # Зона-вопрос причины: незакрытые зоны с ролью «почему» и головой-
    # утверждением связи; первая по порядку склада (детерминизм).
    for zone, _count in state.gaps.items():
        asked = cause_question(zone, state)
        if asked is None:
            continue
        subject, relation, value = asked
        return subject, relation, value, reason
    return None


def hear_bare(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Голая причина закрывает ждущую зону: (текст, причина, увер.) / None.

    Контур обучения причинам (живая проба 9–11 ДО кода: зона
    «почему камень падает» + реплика «потому что земля тянет
    камень» + повтор вопроса — отказ): реплика причины после
    вопроса зоны рождает знание причины С ПЕРВОЙ встречи. Пара
    «вопрос + причина» пишет причину ключом, зона закрывается
    знанием (та же философия, что урок зоны этапа 237).
    """
    if text.asked(phrase):
        return None
    pair = _waiting_pair(phrase, state)
    if pair is None:
        return None
    subject, relation, value, reason = pair
    from . import factkind  # лениво: тот же прецедент opinion

    rel_tuple = tuple(relation.split())
    key = cause_key(subject, rel_tuple, value, reason)
    state.memory.set_fact(key, reason, factkind.CAUSE)
    shown = causetext.bare(subject, relation, value, reason)
    note = "урок причины зоны: {} = {}".format(key, reason)
    return shown, note, "скорее уверен"


def _cause_question_state(phrase: str,
                           state: AppState) -> Optional[Tuple[str, str, str]]:
    """Вопрос причины по складу связей: (X, R, Y) / None.

    cause_question без состояния не знает выученных связей; здесь
    разбор хвоста идёт по складу связей состояния (та же точка
    правды, что tailask по связям).
    """
    return cause_question(phrase, state)
