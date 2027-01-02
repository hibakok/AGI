# -*- coding: utf-8 -*-
"""Ученик в цикле: Поток предлагает ответ ДО учителя и сверяется ПОСЛЕ (этап 490).

ДИАГНОЗ ПО КОДУ (сессия 281): петля поглощения «ученик повторяет
учителя → забирает работу» построена в проекте дважды — для старой
цепной модели себя (двойник, absorbtwin, этапы 275–299) и ни разу для
Потока, модели, объявленной главным фронтом. Поток — ветвь №46 из 46:
отвечает, лишь когда всё молчит, и ни один оборот не был измерен как
ЕГО работа. Поэтому прогресс главного фронта (перплексия на чужом
тексте) не менял поведение программы.

ЛЕКАРСТВО: Поток встаёт учеником в ту же петль — тот же шов оборота
(console/repl.turn), тот же вид ответа, те же правила честности:
- propose: ДО мышления Поток предлагает ответ на фразу (порождение по
  живому контексту) — без команд, на каждом обороте свободной речи;
- audit: ПОСЛЕ ответа учителя (рукописного мышления) предложение
  сверяется с ответом ДОСЛОВНО (нормализованные слова) по ВИДУ ответа;
  склад копит дословные, всего и попадания первого слова;
- готовый вид (склад: доля ≥ 0,75 за ≥ 3 ответов) и дословное уверенное
  предложение — ответ отдаётся ПОТОКУ (причина «поглощение потоком»,
  свой вид в статистике методов). Двойник стоит раньше: его претензии
  прежние, ученик берёт лишь то, чего двойник не взял.
ЭТАП 510 — СОБСТВЕННЫЙ ГОЛОС БАШНИ: ученик мог взять лишь то, что дословно
повторяет учителя, — сказать что-то сверх шаблона он не мог никогда. Теперь
ДО учителя Башня (единственный обучаемый ум с глубиной) предлагает своё
продолжение фразы силами самой модели (towermix.tower_say — слова и куски
подслов); предложение показывается человеком, когда оно уверенно (каждый
токен после первого ≥ 0,55), закончено (конец реплики) и не вырождено.
Правила честности те же: молодой Башни (жизни меньше TOWER_LIFE) слова нет;
поток учится в таком обороте ответу УЧИТЕЛЯ, а не своему голосу
(анти-самоэхо); причина ответа называет голос честно.
Правила честности (как у двойника): учителем всегда остаётся ответ
рукописного мышления (анти-самоэхо); «запасной» и «прочее» ученику не
принадлежат (незнание — работа ветви потока, не поглощение); авария
модели не рвёт диалог — оборот просто остаётся несверенным.
Кирпичики (вход → выход → функция):
- words(text) → [слово] — нормализация сверки: lowercase, буквы и цифры;
- propose(phrase, state) → (слова, вероятности, был ли конец) / None —
  предложение ученика ДО учителя;
- audit(state, kind, proposal, teacher_reply) → (текст, причина,
  уверенность) / None — сверка со складом и (готовому виду) передача;
- status_line(state) → str — честная строка «статуса» (пусто — мер нет).
Модуль знает Поток (через streammind) и склад ученика; ни про консоль,
ни про печать, ни про пути хранения он не знает.
"""
from __future__ import annotations

import re
from array import array
from typing import List, Optional, Tuple

from . import brainvoice, grounding, streammind
from ..stream import talkmem
from ..mind.deep import AGENT_ROLE, USER_ROLE   # этап 562: демонстрация «вопрос -> ответ советника» в заземлении
from .apprenticestore import ApprenticeStore  # noqa: F401 — сборка состояния (state.py)

REASON = "поглощение потоком"
NOT_MINE = ("", "прочее", "запасной")   # виды, которые ученику не передаются
SURE_FLOOR = streammind.MIN_PROB   # нижняя вероятность слова предложения (та же валюта, что у ветви потока)
SHOWN = 6           # сколько видов называет строка «статуса»
TOWER_LIFE = 20_000    # токенов жизни Башни до первого собственного голоса (молодая молчит; этап 510)
TOWER_TOKENS = 48      # потолок порождения Башни в токенах (слова и куски; этап 510)
TOWER_REASON = "по предсказанию башни"   # начало причины собственного голоса
EXPLORE_FLOOR = 0.35  # порог слов голоса Башни, когда ответ учителя только что НЕ помог (этап 514: контур пробует иначе)
ALT_MAX = 3           # этап 525: сколько альтернатив голоса Башни по исходу судит исход (обдумывание)
ALT_SHARE = 0.25      # доля массы лучшей строки для альтернативы первого шага (как у счёта, этап 516)
_WORD = re.compile(r"\w+", re.UNICODE)

Proposal = Tuple[List[str], List[float], bool]


def words(text: str) -> List[str]:
    """Слова текста для сверки: lowercase, только буквы и цифры (знаки не в счёт)."""
    return _WORD.findall(text.lower())


def propose(phrase: str, state) -> Optional[Proposal]:
    """Предложение ученика ДО учителя: (слова, вероятности, был ли конец) / None.

    None — опыта нет или модель дала аварию (обороты без сверки честны:
    не предложил — не считается). Слова — токены Потока (знаки при словах).
    """
    stream = state.stream
    if not stream.ready():
        return None
    try:
        found = stream.forecast(stream.context(phrase))
        if found is not None and not found[0]:
            return None                              # пустой прогноз (первый токен — конец реплики): сверки нет; прежде — IndexError (найдено проверкой 525)
        if found is not None and stream.talk.ids:   # этап 517: живая мера памяти — первый шаг смеси без неё (один шаг, не порождение)
            scores = stream.step_scores(talkmem.alone(stream.vocab, phrase))
            alone = max(scores.items(), key=lambda item: item[1])[0] if scores else None
            stream.talk.note(alone != found[0][0])
    except (FloatingPointError, OverflowError, ZeroDivisionError,
            ValueError, MemoryError):
        return None
    if found is None:
        return None
    ids, probs, ended = found
    named = [stream.vocab.word_of(one) for one in ids]
    named = [one for one in named if one is not None]
    return named, list(probs), bool(ended)


def tower_propose(phrase: str, state) -> Optional[Proposal]:
    """Предложение БАШНИ ДО учителя (этап 510): (слова, вероятности, был ли конец) / None.

    Продолжение контекста фразы силами одной Башни (towermix.tower_say): слова —
    свои номера, слово без номера — куски подслов, склеенные чтением (Vocab.decode).
    None — Башня молода (жизни меньше TOWER_LIFE), авария модели или Башня назвала
    строку без слова. Этап 550: контекст ЗАЗЕМЛЁН — до памяти разговора идет
    знание программы по теме фразы (grounding.context: факты памяти и пары
    «вопрос -> ответ» эпизодов ума); эхо самой фразы голосом не бывает; ответ,
    не касающийся найденного знания о теме, — не голос (grounding.related).
    """
    stream = state.stream
    if stream.ttokens < TOWER_LIFE:
        return None
    ctx = grounding.context(phrase, state, stream.config.tower.ctx)
    said = stream.tower_say(ctx, TOWER_TOKENS)
    if said is None:
        return None
    ids, probs, ended = said
    decoded = stream.vocab.decode(ids)
    if words(" ".join(decoded)) and words(" ".join(decoded)) == words(phrase):
        return None      # этап 550: повторить слова человека — не ответ
    if not grounding.related(phrase, decoded, state):
        return None      # этап 550: есть знание о теме, а ответ его не касается — пустой («Агни.»), не голос
    return decoded, list(probs), bool(ended)


def mind_propose(phrase: str, state, teacher: str = "") -> Optional[Proposal]:
    """Голос Башни УМА ПОСЛЕ учителя (этап 562; прежде — до учителя, этап 553):
    (слова, вероятности, был ли конец) / None.

    ЭТАП 562 — КОРА ЧИТАЕТ УЧИТЕЛЯ КАК ИНСТРУМЕНТ. Прежде голос строился ДО мышления и
    цензурировался знанием ядра (grounding.related): кора не могла сказать ничего,
    чего ядро не знает, — и не могла стать умнее учителя. Теперь ядро — инструмент
    коры («советник»): ответ учителя (teacher, если есть слова) ставится в заземление
    парой «вопрос -> ответ советника» (демонстрация), и кора порождает СВОЙ ответ после
    неё. Подтвердила ответ учителя — говорит учитель (voicepolicy.choose считает
    подтверждение); отличилась — решает исход оборота (бандит), а не согласие ядра.

    Заземление (agi/core/grounding.py pairs): факты памяти и пары «вопрос -> ответ»
    эпизодов; затем демонстрация; последние строки потока ума со знаками ролей и знак
    Агни. Фильтры голоса — только структурные, не о содержании: ум есть, ответ не пуст,
    не повтор слов человека. None — иначе (готовность и вырожденность судит
    voicepolicy.ready); авария модели не рвёт диалог.
    """
    deep = getattr(getattr(state, "mind", None), "deep", None)
    if deep is None:
        return None
    ground = grounding.pairs(phrase, state)
    if words(teacher):
        ground = ground + [(USER_ROLE, phrase), (AGENT_ROLE, teacher)]   # демонстрация: этот вопрос и ответ советника
    try:
        said = deep.speak(ground)
    except (FloatingPointError, OverflowError, ZeroDivisionError,
            ValueError, MemoryError):
        return None
    if said is None:
        return None
    mine, probs, ended = said
    if not mine or not words(" ".join(mine)):
        return None      # пустой ответ (одни знаки, имя роли) — не голос
    if words(" ".join(mine)) == words(phrase):
        return None      # повторить слова человека — не ответ
    return mine, list(probs), bool(ended)


def tower_asked(phrase: str, state) -> Optional[Proposal]:
    """Предложение БАШНИ ПО ИСХОДУ (этап 523): (слова, вероятности, был ли конец) / None.

    Порождение Башни по контексту условия «оборот удачен» (streamtalk._ask — тот же
    адрес, по которому отвечает счёт): модель, обученная записями исходов (event_set
    шагает их синхронно), обобщает «какой ответ после этой фразы не переспрашивали»,
    где счёт помнит лишь точную пару. None — Башня молода (TOWER_LIFE), авария модели
    или Башня назвала строку без слова. Кандидат руки «башня» в политике голоса.
    """
    stream = state.stream
    if stream.ttokens < TOWER_LIFE:
        return None
    ctx = state.streamtalk._ask(phrase)
    said = stream.tower_say(ctx, TOWER_TOKENS)
    if said is None:
        return None
    ids, probs, ended = said
    greedy = (stream.vocab.decode(ids), list(probs), bool(ended))
    return _deliberate(state.streamtalk, stream, phrase, ctx, greedy)


def _deliberate(talk, stream, phrase: str, ctx: List[int], greedy: Proposal) -> Proposal:
    """ОБДУМЫВАНИЕ голоса Башни по исходу (этап 525): жадное продолжение и до ALT_MAX альтернатив
    первого шага (stream.tower_alts, доля массы >= ALT_SHARE; каждая — жадное продолжение с
    заданным началом). Судит исход: пара «фраза + текст» с ТОЧНОЙ оценкой (судья счёта); звучит
    высшая оценённая, при равенстве — жадная; ничто не судимо — жадная. Незаконченная или
    вырожденная альтернатива не судится. Авария модели — жадная."""
    try:
        text = streammind.speak(greedy[0])
        rated = talk.exact(phrase, text)[0]
        best, value = greedy, 0.5 if rated is None else rated      # несудимая жадная — нейтральна (0,5): судимая неудачей альтернатива её не подменит
        for row, _share in stream.tower_alts(ctx, ALT_MAX, ALT_SHARE):
            said = stream.tower_say(ctx, TOWER_TOKENS, lead=array("q", [row]))
            if said is None:
                continue
            one = (stream.vocab.decode(said[0]), list(said[1]), bool(said[2]))
            if not one[2] or not plain(one[0]):
                continue
            rated = talk.exact(phrase, streammind.speak(one[0]))[0]
            if rated is not None and (value is None or rated > value):
                best, value = one, rated
        return best
    except (FloatingPointError, OverflowError, ZeroDivisionError, ValueError, MemoryError):
        return greedy


def tower_voice(state, proposal: Optional[Proposal],
                explore: bool = False) -> Optional[Tuple[str, str, str]]:
    """Собственный голос Башни: (текст, причина, уверенность) / None.

    Не None — предложение уверено (каждый токен после первого выше нижнего порога —
    та же валюта, что у ученика), закончено концом реплики и не вырождено; склад
    считает голос. Поток в этом обороте учится ответу учителя (консоль), не голосу.
    explore (этап 514) — ответ учителя на эту фразу только что НЕ помог (человек
    переспросил): порог слов ниже (EXPLORE_FLOOR) — контур действия пробует иначе,
    а исход пробы запишется в Поток и станет опытом; причина честно называет пробу.
    """
    if proposal is None:
        return None
    tokens, probs, ended = proposal
    brain = getattr(state, "brainvoice", None)   # этап 550: порог, выученный исходами оборотов
    passed = _sure(probs, EXPLORE_FLOOR if explore else SURE_FLOOR) if explore or brain is None else brain.sure(probs)
    if not ended or not tokens or not _plain(tokens) or not passed:
        return None
    state.apprentice.spoke()
    if brain is not None and not explore:
        brain.spoke()
    text = streammind.speak(tokens)
    sure = sum(probs) / len(probs)
    why = "пробую иначе: прошлый ответ не помог; " if explore else ""
    return (text[:1].upper() + text[1:],
            "{} ({}уверенность {:.0%}; выучено из опыта — не факт)".format(TOWER_REASON, why, sure),
            "скорее уверен" if sure >= streammind.SURE_PROB else "не уверен")


def _sure(probs: List[float], floor: float = SURE_FLOOR) -> bool:
    """Уверенно ли предложение: каждое слово выше порога floor (валюта ветви потока)
    — кроме ПЕРВОГО слова, если ответ длиннее одного слова: первое слово — выбор
    формы начала ответа после вопроса (с ним соперничают другие начала), а не
    знание; с порогом по нему «ведёт сам» гасло при верных ответах (сессия 292:
    школа 12/12 дословно, средняя p 0,81, первое слово 0,40)."""
    inner = probs[1:] if len(probs) > 1 else probs
    return bool(probs) and min(inner) >= floor


def _plain(mine: List[str]) -> bool:
    """Не вырождено ли предложение (одно слово много раз подряд — не ответ)."""
    return not (len(mine) >= 3 and len(set(mine)) == 1)


# Публичные имена кирпичиков уверенности: ими судит голос модели по исходу оборотов (streamtalk, этап 514).
sure, plain = _sure, _plain


def audit(state, kind: str, proposal: Optional[Proposal],
          teacher_reply: str) -> Optional[Tuple[str, str, str]]:
    """Сверка ученика с учителем и (готовому виду) передача работы.

    Возвращает (текст, причина, уверенность), если вид готов, предложение
    дословно совпадает с ответом учителя и модель уверена; иначе None.
    Склад учитывается всегда, когда есть что сверять.
    """
    teacher = words(teacher_reply)
    if proposal is None or not teacher or kind in NOT_MINE:
        return None
    tokens, probs, ended = proposal
    mine = words(" ".join(tokens))   # сверка — словами, звучание — токенами (знаки при словах)
    store = state.apprentice
    exact = bool(mine) and mine == teacher and _plain(mine)
    first = bool(mine) and bool(teacher) and mine[0] == teacher[0]
    led = exact and ended and store.ready(kind) and _sure(probs)
    store.note(kind, exact, first, led)
    if not led:
        return None
    return _voice(tokens, probs, kind, store)


def _voice(tokens: List[str], probs: List[float], kind: str,
           store: ApprenticeStore) -> Tuple[str, str, str]:
    """Звучание передачи: текст ученика (его токены со знаками), причина, уверенность."""
    text = streammind.speak(tokens)
    sure = sum(probs) / len(probs)
    row = store.row(kind)
    reason = "{}: вид «{}» — дословно {} из {} (уверенность {:.0%}; выучено из опыта)".format(
        REASON, kind, row["exact"], row["totals"], sure)
    return (text[:1].upper() + text[1:],
            reason,
            "скорее уверен" if sure >= streammind.SURE_PROB else "не уверен")


def _turns(count: int) -> str:
    """Склонение: 1 оборот, 2 оборота, 5 оборотов."""
    if count % 10 == 1 and count % 100 != 11:
        return "оборот"
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return "оборота"
    return "оборотов"


def status_line(state) -> str:
    """Честная строка «статуса»: сверено, дословно, по видам, что ведёт сам."""
    store = state.apprentice
    total = store.totals()
    voice = "башня говорила своим голосом {} раз{}".format(
        store.spoken, " ({:.0%} оборотов)".format(store.spoken / total) if total else "") if store.spoken else ""
    memory = state.stream.talk.line()   # этап 517: живая мера памяти разговора
    if not total:                                   # этап 512: доля голосов Башни в оборотах — автоматическая мера «Переворота»
        return "; ".join(one for one in (voice, memory) if one)
    parts = ["{} {}/{}".format(kind, store.row(kind)["exact"],
                               store.row(kind)["totals"])
             for kind in store.kinds()[:SHOWN]]
    line = "сверено {} {}, дословно {} ({:.0%}); по видам: {}".format(
        total, _turns(total), store.exact(), store.exact() / total,
        ", ".join(parts))
    if voice:
        line += "; " + voice
    if memory:
        line += "; " + memory
    leading = store.leading()
    return line + ("; ведёт сам: " + ", ".join(leading) if leading else "")
