# -*- coding: utf-8 -*-
"""Проверки этапа 254: роутер мышления — порядок ветвей из опыта.

Этап родил живую проба ДО кода (tools/probe254_before.py — разрыв:
методстат и исходы копятся, порядок ветвей не читает ни один).
Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые сценарии —
AppState, настоящие обороты реплики через checklib.repl_learn).

Что проверяется (все — на живом обороте):

1. НЕЙТРАЛЬНОСТЬ СВЕЖЕЙ ПАМЯТИ: без методстата порядок ветвей
   побитово врождённый (первый оборот — роутер не мешает живому
   мышлению, ответы не меняются);
2. ДЕТЕРМИНИЗМ: одинаковый склад — одинаковый порядок (два вызова
   подряд, чистая функция от методстата);
3. ОПЫТ ДВИГАЕТ ПОРЯДОК ВНУТРИ СЕГМЕНТА: уверенное семейство видов
   поднимается в своём сегменте, чужой сегмент не тронут;
4. ЯРУСЫ НЕ ПРОДАВАЮТСЯ: ветвь угаданного яруса (порождение — вид
   «нейро-генерация» с любой статистикой) не встаёт выше ветвей
   знания — сегментные стены вечны;
5. ОСТЫВШЕЕ СЕМЕЙСТВО ВНИЗ: поправки систематические опускают
   ветвь вниз своего сегмента (доказанный откат);
6. ОТКАТ САМ: ошибочный порядок исчезает без правки кода —
   следующая статистика перечитывается каждый оборот;
7. ЖИВОЙ ОТВЕТ ЧЕРЕЗ РОУТЕР: мышление отвечает через порядок
   роутера (skillreg.answer зовёт router.routed), ответы прежние
   (эквивалентность нейтрального порядка);
8. МЕРА В СТАТУСЕ: «статус» называет передвинутые ветви, тишина —
   порядок врождённый;
9. РЕГРЕССИИ: опечатки, уроки, факты, мнения — прежние (порядок
   врождённый на свежей памяти — ответы побитово прежние).

Запуск: python tools/stage254_check.py (или из selfcheck).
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
    """1 и 2: свежая память — порядок врождённый, детерминизм."""
    from agi.core import router, skillreg

    state = _fresh()
    expect("254-нейтраль: свежая память — порядок врождённый",
           router.order(state) == skillreg.names())
    again = router.order(state)
    expect("254-нейтраль: детерминизм — тот же склад, тот же порядок",
           router.order(state) == again)
    expect("254-нейтраль: мера молчит (нет передвинутых)",
           router.moved(state) == [] and router.status_line(state) == "")


def check_experience_moves() -> None:
    """3: уверенное семейство поднимается в своём сегменте."""
    from agi.core import router, skillreg

    state = _fresh()
    # Вычисления — вид «вычислено», все ответы «уверен»:
    for q in ["сколько будет 2+2", "сколько будет 3+3",
              "сколько будет 4+4", "сколько будет 5+5",
              "сколько будет 6+6"]:
        _say(q, state)
    order = router.order(state)
    innate = skillreg.names()
    # Сегмент вычисления (ярус 0): «вычисление» выше ветвей без
    # статистики того же сегмента — поднялось внутри сегмента:
    seg_names = [n for seg in router.segments() for n in seg]
    pos = order.index("вычисление")
    innate_pos = innate.index("вычисление")
    # вычисление поднялось (позиция уменьшилась):
    expect("254-опыт: уверенное семейство поднялось в сегменте",
           pos < innate_pos)
    # Стена сегментов: ветвь яруса 2 (порождение) не выше ветви
    # яруса 0 (прямой факт):
    expect("254-опыт: ярусы не продаются — порождение ниже факта",
           order.index("порождение") > order.index("прямой факт"))
    # Мера жива:
    expect("254-опыт: мера называет передвинутые ветви",
           "вычисление" in router.moved(state)
           and router.status_line(state) != "")


def check_cooled_down() -> None:
    """5: остывшее семейство опускается вниз своего сегмента."""
    from agi.core import router

    state = _fresh()
    # Мнения звучат (выслушивание — семейство «мнение»), потом их
    # правят систематически (поправки >= COOL_CORRECTIONS):
    for p in ["кофе вкусный", "чай вкусный", "чай горячий",
              "суп горячий", "хлеб свежий", "воздух свежий"]:
        _say(p, state)
    for _ in range(3):
        state.stats.note_correction("мнение")
    order = router.order(state)
    # Сегмент спроса: [спор, выслушивание, восприятие, применение]
    # выслушивание — вниз сегмента (за восприятием и применением):
    expect("254-остывание: остывшее семейство вниз сегмента",
           order.index("выслушивание")
           > order.index("применение способности"))
    # Остывание — доказанный откат, мера называет:
    expect("254-остывание: мера называет откат",
           "выслушивание" in router.moved(state))


def check_rollback() -> None:
    """6: ошибочный порядок откатывается сам — без правки кода.

    Деградация честна: семейство, набравшее неуверенных ответов,
    опускается ниже нетронутых ветвей (у него есть вина — у
    нейтральных нет); порядок перечитывается каждый оборот (чистая
    функция от методстата), никакое «запоминание порядка» не живёт.
    """
    from agi.core import router

    state = _fresh()
    for q in ["сколько будет 2+2", "сколько будет 3+3",
              "сколько будет 4+4"]:
        _say(q, state)
    order_before = router.order(state)
    seg = [one for one in router.segments()
           if "вычисление" in one][0]
    top_before = [n for n in order_before if n in seg][0]
    expect("254-откат: уверенное семейство на вершине сегмента",
           top_before == "вычисление")
    # Живые события методстата: следующие ответы того же семейства
    # неуверенны (ошибалось) — тот же кирпичик repl.note_answer:
    for _ in range(6):
        state.stats.note_answer("вычислено", "не уверен")
    order_after = router.order(state)
    top_after = [n for n in order_after if n in seg][0]
    expect("254-откат: деградация опускает семейство вниз",
           top_after != "вычисление"
           and order_after.index("вычисление")
           > order_before.index("вычисление"))


def check_live_answers() -> None:
    """7 и 9: мышление отвечает через роутер, ответы прежние."""
    from agi.console import commands

    state = _fresh()
    reply = _say("москва это столица россии", state)
    expect("254-живой оборот: тройка выслушивается прежним ответом",
           "Услышал и запомнил" in reply
           and "москва" in reply and "столица россии" in reply)
    question = _say("москва это что", state)
    expect("254-живой оборот: вопрос по ролям прежний",
           "москва" in question)
    lesson = commands.try_handle(
        "научи доброе утро = Доброе утро! Чаю?", state)
    expect("254-живой оборот: урок прежний",
           lesson is not None and "Выучил" in lesson)
    typo = _say("доброе утроо", state)
    expect("254-живой оборот: опечатка прежняя (похожий урок)",
           "Доброе утро! Чаю?" in typo)
    opinion = _say("кофе вкусный", state)
    expect("254-живой оборот: мнение прежнее",
           "ваше мнение" in opinion.lower())


def check_status() -> None:
    """8: статус называет передвинутые ветви числом и именами."""
    from agi.console import commands

    state = _fresh()
    for q in ["сколько будет 2+2", "сколько будет 3+3",
              "сколько будет 4+4", "сколько будет 5+5"]:
        _say(q, state)
    status = commands.try_handle("статус", state)
    if status is None:
        status = ""
    expect("254-статус: строка порядка мышления жива",
           "порядок мышления" in status
           and "вычислени" in status)


def run_all() -> None:
    """Все проверки этапа 254 (запускается из selfcheck)."""
    check_neutral()
    check_experience_moves()
    check_cooled_down()
    check_rollback()
    check_live_answers()
    check_status()


if __name__ == "__main__":
    run_all()
    print("stage254_check: все проверки пройдены")
