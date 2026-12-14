# -*- coding: utf-8 -*-
"""Выслушивание причин: «X R Y потому что Z» — причина становится знанием (этап 253).

СТОЛП «Понимание — данные» (ревизия 53 «Критического разбора», живая
проба ДО кода — tools/probe253_before.py; честный остаток ревизии
46: блокатор 2 «причинность» — ЖИВ). Независимый анализ по КОДУ
нашёл ТРИ стороны одного разрыва (все — требования 2/3/9 цели:
причина — одна из самых частых вещей человеческой речи, а память
программы не могла хранить её ВООБЩЕ):

1. ПРИЧИНА НЕ ЗАПИСЫВАЛАСЬ. «камень падает потому что земля тянет
   камень» — запасной отказ: ни писатели троек (stated), ни писатели
   связей (relationlisten) не видят «потому что». Единственный вид
   причин в памяти — «потому что вы мне это сказали» (почему-машина
   троек, этап 166): программа знала, КТО сказал, но не ПОЧЕМУ мир
   таков. Причинность — сердце понимания мира (и блокатор 2: без
   причин нет ни планирования, ни науки, ни предсказания).

2. ПРИЧИНА-ОПЫТ ЗАГРЯЗНЯЛА ТРОЙКУ. «кит это млекопитающее потому
   что кит кормит детей молоком» выслушивалась тройкой с мусором:
   «кит» — это — «млекопитающее потому что кит кормит детей
   молоком» (живая проба 5: «мои факты спорят» — свалка на свалке).
   Оборот «потому что» — живой части живой речи, разбор обязан
   видеть его раньше связки.

3. КОНТУР ОБУЧЕНИЯ РВАЛСЯ. «почему камень падает» (зона) →
   «потому что земля тянет камень» (причина живой речи) → повтор
   вопроса — тот же отказ: реплика причины падала в запасной
   ответ, зона не закрывалась — научить причинам диалогом было
   НЕВОЗМОЖНО (живая проба 9–11).

Механизм (никакого нового ключевого слова — требование 3 цели:
оборот «потому что» — живая часть живой речи, как «не» этапов
251–252 и «?» этапа 250; та же честность писателей):

- РАЗБОР CAUSE: фраза делится на ПОРЦИЮ и ПРИЧИНУ по обороту
  «потому что» (формы: «потому что», «потому», «так как», «поскольку»).
  Порция — утверждение «X R Y» (связь-глагол или тройка «это»),
  причина — утверждение-хвост «Z» (непустой). Порция без известной
  связи и без «это» — не причина, а фраза (None: связь учится
  повтором, как прежде);
- ЗАПИСЬ: ключ причины — «X R Y потому что Z», вид знания НОВЫЙ
  «причина» (factkind.CAUSE): знание о том, ПОЧЕМУ так. Порция
  пишется своим фактом «из разговора» (та же дорога, что всегда:
  «камень падает потому что земля тянет камень» рождает и знание
  связи, и знание причины);
- ОТВЕТ: «почему X R Y» ищет причину ключом — находит: «потому что
  Z (из разговора)»; причины нет — прежний путь whythink (факт-как-
  причина, путь по графу, честное «не знаю»);
- ПРИЧИНА ГОЛОСА ЗОНЫ: «почему камень падает» без знания — вопрос-
  зона («камень падает» — голова без «почему»: роль причины —
  чистая зона причины), реплика «потому что Z» закрывает её парой
  «вопрос + причина» (контур обучения причинности замкнут);
- БЕЗ ПОРЦИИ: «потому что Z» без утверждения-порции («земля тянет
  камень» уже не сказано) — причина ждёт вопроса зоны (голая реплика
  причины отвечает ждущей зоне, как урок этапа 237).

Правила честности (те же, что у всех писателей):

- «?»-фраза — вопрос, не причина (text.asked, этап 250);
- повтор причины — не спор с собой (та же правда);
- причина причины («А потому что Б потому что В») — первая причина
  разбирается, вторая живёт в хвосте (иерархия от головы: одна
  точка деления за раз — честнее, чем дерево в одной фразе);
- детерминизм: первое вхождение оборота от начала фразы.

Кирпичики модуля (по методике: вход, выход, функция):

- CAUSE_MARKS: словарь оборотов причины («потому что» и формы);
- cause_split(phrase) -> (порция, причина) / None: деление фразы
  по ПЕРВОМУ обороту причины (сырая фраза, знак «?» срезан вызывающим);
- cause_question(phrase, state) -> (X, R, Y) / None: вопрос «почему X R Y»
  (роль «почему» первой, хвост — утверждение со связью по складу);
- heard(phrase, state) -> (текст, причина, уверенность) / None:
  выслушивание причины при известной связи/тройке: запись причины
  и порции, честный ответ;
- cause_reply(phrase, state) -> (текст, причина, увер.) / None:
  ответ на «почему X R Y» из памяти причин (почему-машина связей;
  тройки остаются whythink — одна валюта: сначала причина из
  опыта, потом факт-как-причина, потом путь по графу);
- waiting(phrase, state) -> bool: правда ли реплика «потому что Z»
  отвечает ждущей зоне-вопросу «почему X R Y»;
- hear_bare(phrase, state) -> (текст, причина, увер.) / None:
  голая реплика причины («потому что Z») закрывает ждущую зону
  причины — контур обучения причинам (пара «вопрос + причина»).

Модуль — писатель причин рядом с relatenegate (отрицания) и
relationlisten (связи): знает text, roleparse, triples,
relationlisten, factkind — не знает ни консоль, ни порядок
мышления (его держит skillreg).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import relationlisten, roleparse, text, triples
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

    Порция — утверждение: тройка «X это Y» (связка в середине)
    или связь-глагол «X R Y» (выученная связь). Ни то ни другое —
    None: порция без сторон не рождает ключа причины. Порядок —
    тот же, что у выслушивания: тройка главнее (знание этапа 57).

    Этап 271 (ревизия 71, живая проба ДО кода — tools/
    probe271_before.py): прямое высказывание причины бесхвостой
    связи («камень падает потому что земля тянет» при выученной
    связи «падает») молча терялось — parse_known требует НЕПУСТОЕ
    значение, а зона-путь той же причины («почему камень падает»
    → «потому что земля тянет») уже понимал пустое значение
    кирпичиком _relation_sides_state. Асимметрия двух дорог одного
    контура обучения закрыта: порция бесхвостой связи разбирается
    тем же кирпичиком, значение — честная пустая строка (та же
    валюта, что у cause_question/hear_bare). Требования 2/3 цели:
    пользователь не обязан «добывать» причину вопросом — прямое
    высказывание учит с первой встречи.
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
    return _relation_sides_state(words, state)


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
    """
    parts = [text.normalize(subject), " ".join(relation)]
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
    """
    if tuple(relation) == (triples.LINK,):
        return triples.triple_key(subject, value)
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
    """
    if text.asked(phrase):
        return None
    split = cause_split(phrase)
    if split is None:
        return None
    portion, reason = split
    parts = _portion_parts(portion, state)
    if parts is None:
        return None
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
    # Этап 271: пустое значение (бесхвостая связь) не печатается —
    # «Услышала причину: «камень» — падает — потому что «…»»,
    # тот же показ, каким hear_bare всегда отвечал зона-пути.
    shown_value = " — «{}»".format(value) if value else ""
    shown = ("Услышала причину: «{}» — {}{} — потому что «{}». "
             "Причину запомнила; утверждение — знанием."
             .format(subject, link, shown_value, reason))
    if again:
        shown = "Причину «{} — {} — {}» я уже слышала — повтор." \
            .format(subject, link, value)
    # Этап 271: пустое значение не входит в показ причины ответа —
    # «для „камень падает“», без хвостового пробела.
    shown_portion = " ".join(
        part for part in (subject, link, value) if part)
    reason_note = ("из разговора: причина «{}» для «{}»"
                   .format(reason, shown_portion))
    return shown, reason_note, "скорее уверен"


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
    parts = [text.normalize(subject), relation]
    if value:
        parts.append(text.normalize(value))
    prefix = " ".join(parts + [CAUSE_MARKS[0]])
    found = _lookup_cause(prefix, state)
    if found is None:
        return None
    reason_value, reason_key = found
    # Этап 271: пустое значение не печатается — показ hear_bare.
    shown_value = " — «{}»".format(value) if value else ""
    answer = ("Почему «{}» — {}{} — потому что «{}» (из разговора)."
              .format(subject, relation, shown_value, reason_value))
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
    shown_value = " — «{}»".format(value) if value else ""
    shown = ("Поняла причину: «{}» — {}{} — потому что «{}». "
             "Причина запомнена — спросите «почему» снова."
             .format(subject, relation, shown_value, reason))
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
