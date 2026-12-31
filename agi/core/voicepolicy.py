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

Кандидаты ученика: голос Башни (apprentice.tower_propose — продолжение разговора
силами одной нейронной модели) и ответ по исходу (streamtalk.propose — при условии
«оборот удачен», точная память счёта). Оба обязаны закончиться концом реплики и не
быть вырожденными; текст, равный ответу учителя, не годится (учитель скажет его сам).
Награда — исход оборота; счёт рук живёт между встречами (streamtalk.store/restore).
Правила превосходства прежние: когда они уже дали голос (voicepolicy.choose), политика
не спрашивается.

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


def _score(talk, value: Optional[float], arm: int) -> float:
    """Оценка голоса руки arm с точной оценкой пары value (None — не судима): среднее + бонус руки."""
    return talk.arms.mean(arm, value) + talk.arms.bonus(arm)


def speak(phrase: str, state, tower: Optional[Proposal], acting: Optional[Proposal],
          teacher: str) -> Optional[Voice]:
    """Голос ученика по политике: (текст, причина, уверенность) / None — звучит учитель.

    Первыми стоят правила превосходства (choose зовёт их раньше); здесь — когда они
    молчали. Ставит руку оборота (state.streamtalk.arm) и считает пробу.
    """
    talk = state.streamtalk
    theirs = _value(talk, phrase, teacher)          # судим ли ответ учителя на этой фразе
    nothing_to_lose = theirs is not None and theirs < talk.arms.prior(ARM_TEACHER)
    found: List[Tuple[float, int, Proposal, Optional[float]]] = []
    for arm, proposal in ((ARM_TOWER, tower), (ARM_OUTCOME, acting)):
        if not ready(proposal):
            continue
        text = streammind.speak(proposal[0])
        if same(text, teacher):
            continue
        value = _value(talk, phrase, text)
        if value is None and not nothing_to_lose:
            continue      # незнакомый ответ на фразе, где учитель не судим неудачей, — не говорят
        found.append((_score(talk, value, arm), arm, proposal, value))
    if not found:
        return None
    score, arm, proposal, value = max(found, key=lambda one: (one[0], -one[1]))
    if score <= _score(talk, theirs, ARM_TEACHER):
        return None
    tokens, probs, _ = proposal
    talk.arm = arm
    talk.explored += 1
    text = streammind.speak(tokens)
    sure = sum(probs) / len(probs)
    judged = "не судима" if value is None else "оценка пары {:.0%}".format(value)
    return (text[:1].upper() + text[1:],
            "{} ({}; {}; уверенность {:.0%}; выучено из опыта — не факт)".format(
                REASON, ARMS[arm], judged, sure),
            "скорее уверен" if sure >= streammind.SURE_PROB else "не уверен")


def choose(phrase: str, state, tower: Optional[Proposal], acting: Optional[Proposal],
           teacher: str, reasked: bool = False) -> Optional[Voice]:
    """Все голоса обучаемой модели по порядку (один вход оборота реплики): Башня (правило
    превосходства, на переспросе — проба с нижним полом), по исходу (правило
    превосходства), затем политика. Ставит руку оборота (streamtalk.arm)."""
    voice = apprentice.tower_voice(state, tower, reasked)
    if voice is not None:
        state.streamtalk.arm = ARM_TOWER
        return voice
    voice = state.streamtalk.voice(phrase, acting, teacher)
    if voice is not None:
        return voice
    return speak(phrase, state, tower, acting, teacher)
