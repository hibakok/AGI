# -*- coding: utf-8 -*-
"""ПОЛИТИКА ГОЛОСА: кто отвечает — учитель или обучаемая модель — решает бандит (этап 521).

ДО ЭТАПА обучаемая модель говорила лишь при ДОКАЗАННОМ превосходстве: каждое слово
выше 0,55 (apprentice.tower_voice) либо оценка пары выше 0,55 и выше оценки учителя
на MARGIN (streamtalk.voice). У модели с перплексией 15–20 средняя вероятность слова
0,05–0,07 — такой ответ почти не случается; опыт пар копится лишь из оборотов, где
модель УЖЕ говорила. Круг замкнут: не говорит -> нет опыта -> не говорит. Это не
правило осторожности, а отсутствующая политика исследования.

ТЕПЕРЬ исходом оборота (streamtalk.arrive: повтор/поправка = «неудачен», иначе
«удачен») судится РУКА, которая звучала: «учитель», «по исходу», «башня». Политика
считает оценку каждого голоса по схеме байесовского UCB (аги/stream/bandit.py):

    оценка голоса = среднее пары «фраза + ответ» + бонус руки за редкость попытки,
    среднее пары  = точная оценка исходов (судья счёта) или, если пара не судима,
                    доля удач руки (а без проб — 0,5),
    бонус руки     = sqrt(2·ln(N+1)/(n+1)) — редкая рука доверия получает больше.

Говорит наибольшая оценка; при ничьей и нестрогом проигрыше — учитель (его голос
идёт со своей причиной).

КАКОЙ ОТВЕТ МОДЕЛЬ МОЖЕТ СКАЗАТЬ (доказательства, не вера — урок золота, сессия 303:
счёт без опыта пары откатывается на короткий контекст и чужой ответ получает высокую
уверенность, «14 + 6» -> «я вычислил: 2 × 2 = 4»): кандидат годен, когда (а) его
пара с этой фразой судима исходами ТОЧНО — модель слышала реакцию на этот ответ здесь;
либо (б) ответ учителя на этой фразе судим неудачей ниже своей обычной доли удач —
терять нечего, проба оправдана. Незнакомый ответ на незнакомую фразу не звучит.

ПРОБА НА СВЕЖЕЙ ФРАЗЕ (этап 524). Рана по коду: фильтр доказательств отменял бонус руки
бандита до всякой арифметики — на фразе, где учитель ещё не судим, модель молчала ВСЕГДА,
оттого у неё не копился опыт пар на новых фразах, и обогнать учителя на новой фразе она
не могла никогда (круг «не говорит -> нет опыта -> не говорит»). Урок золота касался
СЧЁТА (рука «по исходу»: счёт без опыта пары откатывается на короткий контекст и чужой
ответ получает высокую уверенность) — счёт и теперь не пробует. Голос БАШНИ (нейронной
модели) уверен собственной вероятностью слов, и ему разрешена ОГРАНИЧЕННАЯ проба: пара не
судима, учитель на этой фразе не судим удачей, модель уверена (каждое слово после первого
>= EXPLORE_FLOOR — пол пробы после переспроса, этап 514), бюджет проб не исчерпан (проб
руки «башня» меньше EXPLORE_TRIES + EXPLORE_SHARE·проб учителя; и бонусная арифметика
бандита: пока проб Башни меньше проб учителя, её бонус выше, при равных — ничья в пользу
учителя, поэтому в начале жизни проб меньше, чем у учителя). Исход оборота судит
пару точно — следующая проба на этой фразе уже идёт по доказательствам.

Кандидаты ученика: голос Башни (apprentice.tower_propose — продолжение разговора
силами одной нейронной модели), голос Башни ПО ИСХОДУ (этап 523, apprentice.tower_asked —
порождение нейронной моделью при условии «оборот удачен»; та же рука «башня») и ответ
по исходу (streamtalk.propose — при условии «оборот удачен», точная память счёта). Оба обязаны закончиться концом реплики и не
быть вырожденными; текст, равный ответу учителя, не годится (учитель скажет его сам).
Награда — исход оборота; счёт рук живёт между встречами (streamtalk.store/restore).
Правила превосходства прежние: когда они уже дали голос (voicepolicy.choose), политика
не спрашивается.

ВОПРОС САМОШКОЛЫ (этап 529): если самошкола уже сверяла модель с учителем на этой фразе
(selfschool.knows) и ответ модели отличается от ответа учителя — он не пробуется без точного
доказательства (проба остаётся там, где учителю нечего ответить; живая встреча сессии 305:
уверенная проба «делают.» на «как зовут моего кота?»).

Вход — фраза, состояние, кандидаты и ответ учителя; выход — (текст, причина,
уверенность) или None (звучит учитель). Авария модели не рвёт диалог (None).
Кирпичики: ready (предложение -> закончено и невырождено), same (два текста -> та же
нормализованная строка), _value (фраза, текст -> (точная оценка или None)),
_score (фраза, текст, рука -> оценка голоса), speak (оборот -> голос или None),
choose (оборот -> первый голос по порядку: Башня, по исходу, политика).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import apprentice, streammind
from .streamtalk import ARMS, ARM_OUTCOME, ARM_TEACHER, ARM_TOWER, Proposal, Voice

REASON = "голос ученика по политике"
EXPLORE_TRIES = 5      # свободные пробы руки «башня» на незнакомых фразах при рождении (этап 524)
EXPLORE_SHARE = 0.1    # затем — по одной пробе на каждые десять проб учителя: исследование затухает к 10 % оборотов
# Этап 562: эта осторожная проба осталась для фраз, где учитель ОТВЕТИЛ и ещё не судим. Где учитель
# молчит или судим неудачей (nothing_to_lose, teacher_silent), голос коры решает бандит без пола и бюджета.


def ready(proposal: Optional[Proposal]) -> bool:
    """Предложение годно кандидатом в голос: закончено концом реплики, непусто и не вырождено."""
    if proposal is None:
        return False
    tokens, _, ended = proposal
    return bool(ended and tokens and apprentice.plain(tokens))


def same(text: str, other: str) -> bool:
    """Тот ли это текст (регистр и знаки не в счёт)."""
    return apprentice.words(text) == apprentice.words(other)


def _value(talk, phrase: str, text: str) -> Optional[float]:
    """ТОЧНАЯ оценка исходов пары «фраза + текст» (судья счёта) или None — пара не судима / авария.
    Обобщение по хвосту ответа (этап 516) здесь не годится: чужой ответ с чужим удачным
    последним словом получал бы высокую оценку (урок золота)."""
    try:
        value, exact = talk.exact(phrase, text)
    except Exception:  # noqa: BLE001 — судья исхода: любая авария модели — «не судима»
        return None
    return value if exact else None


def _probe(talk, arm: int, proposal: Proposal, value: Optional[float], theirs: Optional[float]) -> bool:
    """ПРОБА НА СВЕЖЕЙ ФРАЗЕ (этап 524): может ли кандидат руки «башня» прозвучать без
    доказательств. Условия: рука «башня»; пара не судима (value None); учитель на этой фразе
    не судим удачей (не судим вовсе или ниже своей обычной доли удач); модель уверена
    собственными вероятностями слов (пол EXPLORE_FLOOR); бюджет проб не исчерпан
    (EXPLORE_TRIES + EXPLORE_SHARE·проб учителя; сверх того пробу решает бонус бандита)."""
    if arm != ARM_TOWER or value is not None:
        return False
    if theirs is not None and theirs >= talk.arms.prior(ARM_TEACHER):
        return False
    if talk.arms.tries[ARM_TOWER] >= EXPLORE_TRIES + EXPLORE_SHARE * talk.arms.tries[ARM_TEACHER]:
        return False
    return apprentice.sure(proposal[1], apprentice.EXPLORE_FLOOR)


def _score(talk, value: Optional[float], arm: int) -> float:
    """Оценка голоса руки arm с точной оценкой пары value (None — не судима): среднее + бонус руки."""
    return talk.arms.mean(arm, value) + talk.arms.bonus(arm)


def speak(phrase: str, state, tower: Optional[Proposal], acting: Optional[Proposal],
          teacher: str, asked: Optional[Proposal] = None, teacher_silent: bool = False) -> Optional[Voice]:
    """Голос ученика по политике: (текст, причина, уверенность) / None — звучит учитель.

    teacher_silent (этап 562) — учитель не ответил («не знаю»): терять нечего, голос коры решает
    бандит без пола слов и без бюджета проб — исход оборота судит реакция человека. Так цикл
    «не говорит → нет исходов → не говорит» разомкнут там, где он и был замкнут.

    Первыми стоят правила превосходства (choose зовёт их раньше); здесь — когда они
    молчали. Кандидаты: голос Башни (продолжение разговора), голос Башни ПО ИСХОДУ
    (этап 523, asked — порождение при условии «оборот удачен»; та же рука «башня») и
    ответ по исходу (счёт). Ставит руку оборота (state.streamtalk.arm) и считает пробу.
    """
    talk = state.streamtalk
    theirs = _value(talk, phrase, teacher)          # судим ли ответ учителя на этой фразе
    nothing_to_lose = teacher_silent or (theirs is not None and theirs < talk.arms.prior(ARM_TEACHER))
    found: List[Tuple[float, int, Proposal, Optional[float], str, bool]] = []
    for arm, proposal, label in ((ARM_TOWER, tower, ""), (ARM_TOWER, asked, "по исходу; "), (ARM_OUTCOME, acting, "")):
        if not ready(proposal):
            continue
        text = streammind.speak(proposal[0])
        value = _value(talk, phrase, text)
        if same(text, teacher) and value is None:
            continue      # дословный ответ учителя без доказательств — не голос (учитель скажет его сам); судимая пара (этап 526: доказано в самошколе или реакцией человека) — голос модели
        probed = value is None and not nothing_to_lose
        if probed and not same(text, teacher) and getattr(state, "selfschool", None) is not None \
                and state.selfschool.knows(phrase):
            continue      # этап 529: вопрос самошколы — модель здесь уже сверялась с учителем; отличный от учителя ответ без доказательства не пробуют
        if probed and not _probe(talk, arm, proposal, value, theirs):
            continue      # незнакомый ответ на фразе, где учитель не судим неудачей, — только проба Башни (этап 524)
        found.append((_score(talk, value, arm), arm, proposal, value, label, probed))
    if not found:
        return None
    score, arm, proposal, value, label, probed = max(found, key=lambda one: (one[0], -one[1]))
    if score <= _score(talk, theirs, ARM_TEACHER):
        return None
    tokens, probs, _ = proposal
    talk.arm = arm
    talk.explored += 1
    talk.probe, talk.probes = probed, talk.probes + (1 if probed else 0)   # этап 524: мера исследования
    text = streammind.speak(tokens)
    sure = sum(probs) / len(probs)
    judged = ("проба на новой фразе" if probed else "не судима") if value is None else "оценка пары {:.0%}".format(value)
    return (text[:1].upper() + text[1:],
            "{} ({}; {}{}{}; уверенность {:.0%}; выучено из опыта — не факт)".format(
                REASON, ARMS[arm], "как учитель; " if same(text, teacher) else "", label, judged, sure),
            "скорее уверен" if sure >= streammind.SURE_PROB else "не уверен")


def choose(phrase: str, state, tower: Optional[Proposal], acting: Optional[Proposal],
           teacher: str, reasked: bool = False, asked: Optional[Proposal] = None,
           teacher_silent: bool = False) -> Optional[Voice]:
    """Все голоса обучаемой модели по порядку (один вход оборота реплики): Башня (правило
    превосходства, на переспросе — проба с нижним полом), по исходу (правило
    превосходства), затем политика (с кандидатом Башни по исходу — этап 523).
    Ставит руку оборота (streamtalk.arm)."""
    school = getattr(state, "selfschool", None)     # состояния проверок без самошколы — прежние правила
    if ready(tower) and same(streammind.speak(tower[0]), teacher):
        # этап 562: кора прочла ответ учителя (он стоял в её заземлении как демонстрация) и
        # подтвердила его — подмены нет, говорит учитель; мера подтверждений растёт, исход
        # оборота достаётся руке учителя
        talk = getattr(state, "streamtalk", None)
        if talk is not None:
            talk.confirmed += 1
        tower = None
    if ready(tower) and school is not None and school.answer(phrase, state) is not None:
        text = streammind.speak(tower[0])        # этап 529: учитель ответил на эту фразу — отличающийся голос модели
        if not same(text, teacher) and _value(state.streamtalk, phrase, text) is None:
            tower = None                         # без доказательства (судимой пары) не звучит и по правилу превосходства
    voice = apprentice.tower_voice(state, tower, reasked)
    if voice is not None:
        state.streamtalk.arm = ARM_TOWER
        return voice
    voice = state.streamtalk.voice(phrase, acting, teacher)
    if voice is not None:
        return voice
    return speak(phrase, state, tower, acting, teacher, asked, teacher_silent)
