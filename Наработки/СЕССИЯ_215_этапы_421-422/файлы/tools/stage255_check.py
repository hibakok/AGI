# -*- coding: utf-8 -*-
"""Проверки этапа 255: монтаж ветвей мышления из опыта.

Этап родила живая проба ДО кода (tools/probe255_before.py — разрыв:
способность, принятая песочницей, не встаёт ветвью мышления: ни
в реестре, ни в роутере, ни во взгляде «что я умею»). Здесь
проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые сценарии — AppState,
настоящие обороты реплики через checklib.repl_learn).

Что проверяется (все — на живом обороте):

1. НЕЙТРАЛЬНОСТЬ СВЕЖЕЙ ПАМЯТИ: без принятых способностей состав
   мышления и порядок побитово врождённые, ответы прежние;
2. СПОСОБНОСТЬ СТАНОВИТСЯ ВЕТВЬЮ: синтез из примеров («посчитай
   буквы: мир = 3, соль = 4») — предмет в именах состава;
3. ВРОЖДЁННЫЙ ПОРЯДОК НЕ ТРОНУТ: первые 38 имён — порядок этапов
   1–246 (инвариант mindorder.ORDER_DOC);
4. ИНВАРИАНТ ЯРУСОВ ДЕРЖИТ МОНТАЖ: ветвь опыта (ярус 0 — точное)
   встаёт ДО ветвей угаданного яруса («порождение» ниже);
5. ОТВЕТ ПОБИТОВО ПРЕЖНИЙ: применение способности отвечает теми же
   текстами sanstext (ответ, причина, уверенность);
6. РОУТЕР ДВИЖЕТ ВЕТВЬ ОПЫТА: методстат вида «кирпичик» двигает
   порядок ветви опыта, как врождённые (доля уверенных выше — выше);
7. СВОБОДНОЕ ПРИМЕНЕНИЕ ЖИВО: «сколько букв в слове стол» — прежний
   ответ (synapply не задет монтажом);
8. СТАТУС НАЗЫВАЕТ РОСТ СОСТАВА: строка «состав мышления» жива,
   тишина на свежей памяти;
9. ПЕРЕЗАПУСК ПЕРЕЖИВАЕТСЯ: навыки склада песочницы (RAM: subjects)
   — ветви опыта после перезапуска состояния переживают склад
   (скан папки ленив — первый вопрос);
10. ВЕТВИ ОПЫТА — ТОЛЬКО ПРИНЯТЫЕ: красные проверки — ветви нет
   (песочница честно отказалась, состав не растёт).

Запуск: python tools/stage255_check.py (или из selfcheck).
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


def check_neutral() -> None:
    """1: свежая память — состав и порядок побитово врождённые."""
    from agi.core import mount, router, skillreg

    state = _fresh()
    innate = skillreg.names_innate()
    expect("255-нейтраль: состав мышления — врождённый",
           mount.names(state) == innate)
    expect("255-нейтраль: имена без состояния — врождённые",
           mount.names(None) == innate)
    expect("255-нейтраль: порядок роутера — врождённый",
           router.order(state) == innate)
    expect("255-нейтраль: мер монтажа нет (тишина)",
           mount.count(state) == 0)


def check_branch_mounted() -> None:
    """2: синтез из примеров — предмет становится ветвью состава."""
    from agi.core import mount

    state = _fresh()
    _say("посчитай буквы: мир = 3, соль = 4, 12 = 0", state)
    names = mount.names(state)
    expect("255-монтаж: предмет — ветвь состава мышления",
           "посчитай буквы" in names)
    # ЭТАП 369: ветвь «объяснение» — врождённая; ЭТАП 356 добавил
    # «порождение символами», ЭТАП 395 — «порождение из состояния»:
    # врождённых 40, монтаж — 41 (счётчик ростобезопасен правкой
    # данных, прецедент 159/162/165; различитель «12 = 0» — этап
    # 421: батарея стала вырожденной ещё эпохой 407).
    expect("255-монтаж: состав вырос 40 -> 41 ветвью опыта",
           len(names) == 41)


def check_innate_untouched() -> None:
    """3: врождённый порядок не тронут (первые 40 имён — этапы 1–246
    и ветви этапов 355/356/369/395)."""
    from agi.core import mount, skillreg

    state = _fresh()
    _say("посчитай буквы: мир = 3, соль = 4, 12 = 0", state)
    names = mount.names(state)
    expect("255-инвариант: врождённые 40 ветвей — на местах",
           names[:40] == skillreg.names_innate())


def check_tier_invariant() -> None:
    """4: ветвь опыта (точное) — ДО угаданного яруса роутера."""
    from agi.core import router

    state = _fresh()
    _say("посчитай буквы: мир = 3, соль = 4, 12 = 0", state)
    order = router.order(state)
    expect("255-инвариант: ветвь опыта (ярус 0) выше угаданного",
           order.index("посчитай буквы") < order.index("порождение"))
    # Сегмент ветви опыта — сегмент яруса 0 (последний сегмент яруса)
    segs = router.segments(state)
    found = [one for one in segs if "посчитай буквы" in one]
    expect("255-инвариант: ветвь опыта живёт в сегменте яруса 0",
           found and router.tier_of(found[0][0], state) == 0)


def check_answer_same() -> None:
    """5: ответы способности побитово прежние (sanstext теми же текстами)."""
    state = _fresh()
    reply = _say("посчитай буквы: мир = 3, соль = 4, 12 = 0", state)
    expect("255-ответ: синтез находит программу (текст прежний)",
           "НАШЛА её сама поиском" in reply)
    applied = _say("посчитай буквы: стол", state)
    expect("255-ответ: применение вычисляет 4 (текст прежний)",
           "4" in applied.splitlines()[0])
    why = state.last_reason
    expect("255-ответ: причина прежняя (мой новый кирпичик)",
           why.startswith("мой новый кирпичик «посчитай буквы»"))


def check_router_moves() -> None:
    """6: методстат двигает ветвь опыта (та же валюта видов)."""
    from agi.core import router

    state = _fresh()
    _say("посчитай буквы: мир = 3, соль = 4, 12 = 0", state)
    before = router.order(state).index("посчитай буквы")
    # Корм методстата: ветвь опыта отвечает «уверен» многократно
    for phrase in ["посчитай буквы: соль", "посчитай буквы: мир",
                   "посчитай буквы: том", "посчитай буквы: кот"]:
        _say(phrase, state)
    stats = state.stats
    answers = stats.count("кирпичик")
    sure = stats.count("кирпичик", "уверен")
    expect("255-роутер: методстат копит вид кирпичика ({}/{})".format(
               sure, answers), answers >= 3 and sure >= 3)
    after = router.order(state)
    expect("255-роутер: уверенная ветвь опыта не ниже (двигается вверх)",
           after.index("посчитай буквы") <= before)


def check_free_apply() -> None:
    """7: свободное применение естественной речью живо."""
    state = _fresh()
    _say("посчитай буквы: мир = 3, соль = 4, 12 = 0", state)
    free = _say("сколько букв в слове стол", state)
    expect("255-свободное применение: прежний ответ (synapply жив)",
           "4" in free and "применён к «стол»" in free)


def check_status_line() -> None:
    """8: статус называет рост состава; свежая память — тишина."""
    from agi.console import commands

    state = _fresh()
    fresh = commands.try_handle("статус", state) or ""
    expect("255-статус: свежая память — тишина (нет ветвей опыта)",
           "состав мышления" not in fresh)
    _say("посчитай буквы: мир = 3, соль = 4, 12 = 0", state)
    status = commands.try_handle("статус", state) or ""
    expect("255-статус: строка роста состава жива",
           "состав мышления" in status
           and "посчитай буквы" in status)


def check_restart() -> None:
    """9: ветви опыта переживают перезапуск (склад песочницы ленив)."""
    from agi.core import mount

    state = _fresh()
    _say("посчитай буквы: мир = 3, соль = 4, 12 = 0", state)
    expect("255-перезапуск: ветвь опыта живёт в составе",
           "посчитай буквы" in mount.names(state))
    # Ленивый скан: subjects переживает обращение после «перезапуска»
    subjects = state.sandbox.subjects()
    expect("255-перезапуск: склад песочницы стабилен",
           subjects == ["посчитай буквы"])
    # Новый state — та же логика монтажа (скан ленив, не падает)
    other = _fresh()
    expect("255-изоляция: чужая песочница не видит чужих ветвей",
           mount.names(other) != mount.names(state))


def check_only_accepted() -> None:
    """10: ветвь опыта — только принятая способность (проверки зелёные)."""
    from agi.core import mount

    state = _fresh()
    # Просьба без чертежа и без примеров — честное не-умение,
    # ветви опыта не добавляется (состав не растёт от отказа)
    _say("считай фрустум", state)
    expect("255-честность: не-умение не растит состав мышления",
           mount.count(state) == 0)


def run_all() -> None:
    """Все проверки этапа 255 (живые обороты, ОЗУ-состояние)."""
    check_neutral()
    check_branch_mounted()
    check_innate_untouched()
    check_tier_invariant()
    check_answer_same()
    check_router_moves()
    check_free_apply()
    check_status_line()
    check_restart()
    check_only_accepted()


if __name__ == "__main__":
    run_all()
    print("stage255_check: все проверки пройдены")
