# -*- coding: utf-8 -*-
"""Проверки этапа 265: голое свойство знакомого предмета живёт знанием.

Этап родила живая проба ДО кода (tools/probe265_before.py —
независимый анализ по коду и живому диалогу; честный остаток
ревизии 64, потерянный в планах и восстановленный той же сессией):
гейт этапа 264 писал урок свойства только ответом на ждущий
вопрос; пользователь, УЖЕ знакомящий программу с предметом
(определение, связь, прошлый урок свойства), а потом говорящий
голое свойство БЕЗ вопроса («море это вода. море синее.»),
терял урок молча — факт не писался, «море какое?» оставалось
без свойства. Попрание требования 2 цели (обучение скармливанием
данных): человек учит о знакомом предмете — программа обязана
слышать.

Закрыто НОВЫМ кирпичиком agi/core/predicatehear.subject_witness
(свидетель предмета — та же философия, что свидетель подлежащего
этапа 259 у связей): тройка-определение (factindex.subject_lookup),
живое свойство (_predicate_tail) или выученная связь
(relationlisten.parse_known) о предмете. Гейт heard расширен:
ждущий вопрос ИЛИ знакомый предмет. Нить предмета свидетелем
НЕ стала (она замечает подлежащее САМОЙ фразы до мышления —
голое свойство «само-представлялось» бы, проба Замера 4;
контроль воспроизведён здесь проверкой 5).

Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые обороты реплики
через checklib.repl_learn — тот же путь, что у пользователя).

Что проверяется (все — на живом обороте, если не сказано иное):

1. ПРЕДМЕТ ЗНАКОМ ТРОЙКОЙ: «море это вода» → «море синее» —
   факт «из разговора», вопрос — знанием, повтор — «помню».
2. ГРУППА ЗНАКОМА СВЯЗЬЮ: арка 262 («красное море это море» +
   «…граничит с египтом» + «…с суданом») → «красное море
   тёплое» — факт ключом-группой, вопрос отвечает.
3. СВОЙСТВА НАКАПЛИВАЮТСЯ: урок зоны этапа 264 знакомит предмет
   — второе голое свойство пишется, вопрос перечисляет оба.
4. ГЕЙТ ЧЕСТНОСТИ ЖИВ: незнакомый предмет в свежей памяти —
   свойство не пишется (мусор фаззинга, гейт этапа 264).
5. САМО-СВИДЕТЕЛЬСТВА НЕТ: предмет, знакомый ТОЛЬКО нити
   (память пуста), свойством не знакомится.
6. КИРПИЧИК ЧИСТ: subject_witness ничего не пишет; источники
   свидетеля — тройка, связь, свойство; незнакомый и пустой —
   ложь.
7. КОНТРОЛИ ПРЕЖНИХ ДОРОГ: тройка, мнение, связь-арка 237,
   зона-мнение 263, зов игры.

Запуск: python tools/stage265_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_known_subject_property() -> None:
    """1: предмет знаком тройкой — голое свойство живёт знанием."""
    state = _fresh()
    _say("море это вода", state)
    reply = _say("море синее", state)
    expect("265-урок: голое свойство знакомого предмета — факт",
           state.memory.get_fact("море синее") == "синее"
           and state.memory.kind("море синее") == "из разговора")
    expect("265-урок: подтверждение называет свойство",
           "Услышал свойство" in reply and "синее" in reply)
    again = _say("море какое?", state)
    expect("265-вопрос: отвечает знанием",
           "синее" in again and "море — «синее»" in again)
    repeated = _say("море синее", state)
    expect("265-повтор: знание, не двойная запись",
           "помню" in repeated.lower()
           and state.memory.get_fact("море синее") == "синее")


def check_known_group_property() -> None:
    """2: группа знакома связью — свойство ключом-группой."""
    state = _fresh()
    _say("красное море это море", state)
    _say("красное море граничит с египтом", state)
    _say("красное море граничит с суданом", state)
    reply = _say("красное море тёплое", state)
    expect("265-группа: свойство группы знакомого предмета — факт",
           state.memory.get_fact("красное море тёплое") == "тёплое"
           and "тёплое" in reply)
    again = _say("красное море какое?", state)
    expect("265-группа: вопрос отвечает знанием (не догадкой)",
           "тёплое" in again and "догадк" not in again.lower())


def check_properties_accumulate() -> None:
    """3: урок зоны знакомит предмет — свойства накапливаются."""
    state = _fresh()
    _say("море какое?", state)
    _say("море синее", state)
    reply = _say("море тёплое", state)
    expect("265-накопление: второе свойство пишется",
           state.memory.get_fact("море тёплое") == "тёплое"
           and "тёплое" in reply)
    again = _say("море какое?", state)
    expect("265-накопление: вопрос перечисляет оба свойства",
           "синее" in again and "тёплое" in again
           and "догадк" not in again.lower())


def check_gate_stays_honest() -> None:
    """4-5: незнакомый предмет — прежний путь; нить — не свидетель."""
    fresh = _fresh()
    lesson = _say("море синее", fresh)
    expect("265-гейт: незнакомый предмет — прежний путь",
           "Услышал свойство" not in lesson
           and fresh.memory.get_fact("море синее") is None)
    noise = _fresh()
    junk = _say("хвоя мокрая", noise)
    expect("265-гейт: мусор о незнакомом — не факт",
           "Услышал свойство" not in junk
           and noise.memory.get_fact("хвоя мокрая") is None)
    # Нить знает предмет (замечена репликой), память — нет:
    # само-свидетельства быть не должно (урок Замера 4 пробы).
    thread_only = _fresh()
    thread_only.thread.note("море")
    reply = _say("море синее", thread_only)
    expect("265-гейт: предмет только в нити — прежний путь",
           "Услышал свойство" not in reply
           and thread_only.memory.get_fact("море синее") is None)


def check_bricks_pure() -> None:
    """6: subject_witness — источники, чистота, пустой предмет."""
    from agi.core import predicatehear

    state = _fresh()
    expect("265-свидетель: незнакомый предмет — ложь",
           predicatehear.subject_witness("море", state) is False)
    expect("265-свидетель: пустой предмет — ложь",
           predicatehear.subject_witness("", state) is False)
    state.memory.set_fact("море это вода", "вода", "из разговора")
    expect("265-свидетель: тройка знакомит предмет",
           predicatehear.subject_witness("море", state) is True)
    linked = _fresh()
    linked.memory.set_fact("акула быстрая", "быстрая", "из разговора")
    expect("265-свидетель: свойство-ключ знакомит предмет",
           predicatehear.subject_witness("акула", linked) is True)
    pair = _fresh()
    pair.memory.set_fact("красное море граничит с египтом",
                         "египтом", "из разговора")
    pair.relations.learn(("граничит", "с"),
                         "красное море граничит с египтом")
    expect("265-свидетель: связь знакомит группу",
           predicatehear.subject_witness("красное море", pair)
           is True)
    stranger = _fresh()
    stranger.memory.set_fact("море это вода", "вода", "из разговора")
    before = sorted(stranger.memory.items())
    predicatehear.subject_witness("море", stranger)
    predicatehear.subject_witness("океан", stranger)
    expect("265-свидетель: чистый предикат — ничего не пишет",
           sorted(stranger.memory.items()) == before)


def check_classic_arcs_intact() -> None:
    """7: контроли — тройка, мнение, связь, зона-мнение, игра."""
    triple = _fresh()
    reply = _say("кит это зверь", triple)
    expect("265-контроль: тройка — прежняя дорога",
           "это" in reply
           and triple.memory.get_fact("кит это зверь") == "зверь")
    view = _fresh()
    reply = _say("кофе вкусный", view)
    expect("265-контроль: мнение — прежняя дорога",
           "мнение" in reply.lower()
           and view.memory.get_fact("кофе вкусный") is None)
    classic = _fresh()
    _say("акула дышит чем?", classic)
    _say("акула дышит жабрами", classic)
    expect("265-контроль 237: связь — прежняя дорога",
           ("дышит",) in classic.relations.list_relations()
           and classic.memory.get_fact("акула дышит жабрами")
           == "жабрами")
    again = _say("акула дышит чем?", classic)
    expect("265-контроль 237: повтор вопроса — знанием",
           "жабрами" in again)
    zone = _fresh()
    _say("красное море какое?", zone)
    reply = _say("красное море красивое", zone)
    expect("265-контроль 263: оценочный урок — мнением",
           "мнение" in reply.lower()
           and zone.memory.get_fact("красное море красивое") is None)
    game = _fresh()
    invite = _say("поиграем вместе", game)
    expect("265-контроль игры: зов партии — не предикат",
           "свойство" not in invite.lower()
           and game.memory.get_fact("поиграем вместе") is None)


def run_all() -> None:
    """Все проверки этапа 265 (живые обороты, ОЗУ-состояние)."""
    check_known_subject_property()
    check_known_group_property()
    check_properties_accumulate()
    check_gate_stays_honest()
    check_bricks_pure()
    check_classic_arcs_intact()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage265_check: все проверки пройдены")
