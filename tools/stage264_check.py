# -*- coding: utf-8 -*-
"""Проверки этапа 264: предикатные уроки «X Y» живут знанием.

Этап родила живая проба ДО кода (tools/probe264_before.py —
независимый анализ по коду и живому диалогу; честный остаток
ревизий 62–63, углублён той же пробой): предикатные уроки
свойств («море синее», «красное море тёплое») умирали ЦЕЛИКОМ —
тройка требовала «это», мнение — оценочного корня («синее» — не
оценка), связь — 3–8 слов и пары, зона — головы из 2 слов.
Пользователь, говорящий знание о свойстве мира, терял урок
молча; вопрос «море какое?» не получал ответа НИКОГДА — прямое
попрание требований 2/3 цели.

Закрыто НОВЫМ модулем agi/core/predicatehear.py (слух предикатных
уроков): чистый предикат phrase_sides (последнее слово — признак
свойства: не оценка, не вопросное, не служебное; голова — предмет
без местоимений, связей «это», «не» и глагольных окончаний),
запись фактом «из разговора» ключом-фразой «X Y» со значением
«Y» (прецедент — связи-тройки), ответ свойственного вопроса
фактами свойств (predicate_answer; гейт хвостового вопроса
поставлен ДО потолка трёх слов — «море какое» короче).

Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые обороты реплики
через checklib.repl_learn — тот же путь, что у пользователя).

Что проверяется (все — на живом обороте, если не сказано иное):

1. УРОК ПИШЕТСЯ: «море синее» после вопроса «море какое?» —
   факт «море синее» = «синее» вида «из разговора».
2. ВОПРОС ОТВЕЧАЕТ ЗНАНИЕМ: повтор «море какое?» — «синее»
   в ответе, зона закрыта.
3. ПОВТОР УРОКА — ЗНАНИЕ: «море синее» второй раз — «Я это
   помню» (двойной записи нет).
4. ГРУППА-ПРЕДМЕТ: «красное море тёплое» — свойство группы,
   ключ «красное море тёплое» (группа не рвётся).
5. КОНТРОЛЬ ТРОЙКИ: «кит это зверь» — прежний путь (не предикат).
6. КОНТРОЛЬ МНЕНИЯ: «кофе вкусный» — мнение (не предикат).
7. КОНТРОЛЬ СВЯЗИ: «акула дышит чем?» → «акула дышит жабрами» —
   арка зоны этапа 237 жива (глагольная голова — не предикат).
8. КОНТРОЛЬ ЗОНЫ ЭТАПА 263: «красное море какое?» → урок
   «красное море красивое» — дорога МНЕНИЯ (оценка), не предикат.
9. КИРПИЧИКИ ЧИСТЫ: phrase_sides — предикат (мусор — None,
   ничего не пишет); predicate_answer читает только ключи-свойства
   (тройка/связь/причина — не свойства).

Запуск: python tools/stage264_check.py (или из selfcheck).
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


def check_predicate_lesson() -> None:
    """1-3: урок свойства пишется, вопрос отвечает, повтор — знание."""
    state = _fresh()
    _say("море какое?", state)
    reply = _say("море синее", state)
    expect("264-урок: факт свойства пишется «из разговора»",
           state.memory.get_fact("море синее") == "синее"
           and state.memory.kind("море синее") == "из разговора")
    expect("264-урок: подтверждение называет свойство",
           "Услышал свойство" in reply and "синее" in reply)
    again = _say("море какое?", state)
    expect("264-вопрос: повтор — знанием",
           "синее" in again and "море — «синее»" in again)
    repeated = _say("море синее", state)
    expect("264-повтор урока: знание, не двойная запись",
           "помню" in repeated.lower()
           and state.memory.get_fact("море синее") == "синее")
    # ГЕЙТ честности этапа (урок полного прогона: голый предикат без
    # вопроса перехватывал чужие дороги — связи «находится в», зоны
    # этапа 94, фаззинг-мусор): урок свойства пишется ТОЛЬКО ответом
    # на ждущий свойственный вопрос, как урок зоны этапа 237.
    # Голое свойство без вопроса живёт прежним путём (зона/запасной).
    second = _fresh()
    lesson = _say("море синее", second)
    expect("264-гейт: свойство без вопроса — прежний путь (не факт)",
           "Услышал свойство" not in lesson
           and second.memory.get_fact("море синее") is None)


def check_group_predicate() -> None:
    """4: свойство группы-предмета — ключ-группа, не рваный субъект."""
    state = _fresh()
    _say("красное море какое?", state)
    lesson = _say("красное море тёплое", state)
    expect("264-группа: ключ — группа целиком",
           state.memory.get_fact("красное море тёплое") == "тёплое"
           and state.memory.get_fact("красное тёплое") is None)
    again = _say("красное море какое?", state)
    expect("264-группа: вопрос отвечает свойством",
           "тёплое" in again)


def check_classic_arcs_intact() -> None:
    """5-8 и игра: контроли — тройка, мнение, связь, зона-мнение, игра."""
    triple = _fresh()
    reply = _say("кит это зверь", triple)
    expect("264-контроль: тройка — прежняя дорога",
           "это" in reply and triple.memory.get_fact("кит это зверь") == "зверь")
    view = _fresh()
    reply = _say("кофе вкусный", view)
    expect("264-контроль: мнение — прежняя дорога (не предикат)",
           "мнение" in reply.lower()
           and view.memory.get_fact("кофе вкусный") is None)
    classic = _fresh()
    _say("акула дышит чем?", classic)
    _say("акула дышит жабрами", classic)
    expect("264-контроль 237: связь — прежняя дорога",
           ("дышит",) in classic.relations.list_relations()
           and classic.memory.get_fact("акула дышит жабрами") == "жабрами")
    again = _say("акула дышит чем?", classic)
    expect("264-контроль 237: повтор вопроса — знанием",
           "жабрами" in again)
    zone = _fresh()
    _say("красное море какое?", zone)
    reply = _say("красное море красивое", zone)
    expect("264-контроль 263: оценочный урок — мнением",
           "мнение" in reply.lower()
           and zone.memory.get_fact("красное море красивое") is None)
    # Живая регрессия сессии (найдена упавшей проверкой этапа 107):
    # повелительные обороты действия — НЕ предикаты: «поиграем
    # вместе» обязана жить ветвью игры (партия открывается),
    # а не фактом свойства «поиграем вместе = вместе».
    game = _fresh()
    invite = _say("поиграем вместе", game)
    expect("264-контроль игры: зов партии — не предикат",
           "свойство" not in invite.lower()
           and game.memory.get_fact("поиграем вместе") is None)
    cave = _fresh()
    invite_cave = _say("поиграем вместе в пещере", cave)
    expect("264-контроль игры: зов с миром — не предикат",
           "свойство" not in invite_cave.lower()
           and cave.memory.get_fact("поиграем вместе в пещере") is None)


def check_bricks_pure() -> None:
    """9: кирпичики чисты — предикаты, мусор, изоляция."""
    from agi.core import predicatehear

    expect("264-phrase_sides: свойство узнаётся",
           predicatehear.phrase_sides("море синее") == ("море", "синее"))
    expect("264-phrase_sides: группа узнаётся группой",
           predicatehear.phrase_sides("красное море тёплое")
           == ("красное море", "тёплое"))
    expect("264-phrase_sides: оценка — None (дорога мнений)",
           predicatehear.phrase_sides("кофе вкусный") is None)
    expect("264-phrase_sides: тройка — None (дорога троек)",
           predicatehear.phrase_sides("кит это зверь") is None)
    expect("264-phrase_sides: вопрос — None",
           predicatehear.phrase_sides("море какое?") is None)
    expect("264-phrase_sides: отрицание — None",
           predicatehear.phrase_sides("море не синее") is None)
    expect("264-phrase_sides: местоимение — None",
           predicatehear.phrase_sides("я устал") is None)
    expect("264-phrase_sides: глагольная голова — None (связь)",
           predicatehear.phrase_sides("акула дышит жабрами") is None)
    expect("264-phrase_sides: перечисление — None",
           predicatehear.phrase_sides("море тёплое и спокойное") is None)
    state = _fresh()
    before_facts = sorted(state.memory.items())
    predicatehear.phrase_sides("море синее")
    expect("264-phrase_sides: предикат ничего не пишет",
           sorted(state.memory.items()) == before_facts)
    state.memory.set_fact("море синее", "синее", "из разговора")
    state.memory.set_fact("море это вода", "вода", "из разговора")
    state.memory.set_fact("акула дышит жабрами", "жабрами",
                          "из разговора")
    answer = predicatehear.predicate_answer("море какое?", state)
    expect("264-predicate_answer: свойство читается, чужие — нет",
           answer is not None and "синее" in answer[0]
           and "вода" not in answer[0] and "жабрами" not in answer[0])
    expect("264-predicate_answer: не свойственный вопрос — None",
           predicatehear.predicate_answer("акула дышит чем?", state)
           is None)


def run_all() -> None:
    """Все проверки этапа 264 (живые обороты, ОЗУ-состояние)."""
    check_predicate_lesson()
    check_group_predicate()
    check_classic_arcs_intact()
    check_bricks_pure()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage264_check: все проверки пройдены")
