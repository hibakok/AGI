# -*- coding: utf-8 -*-
r"""Проверки этапа 389 — «ОБУЧАЕМЫЕ ВЛОЖЕНИЯ СУБСТРАТА: СЛЕД
ПРЕДМЕТА УЧИТСЯ» (0.379.0).

Шаг 2 задачи «рекуррентный субстрат» (фронт планов части 11; живая
проба ДО кода — tools/probe389_before.py, сцены А–Д): вложения
слов субстрата были заморожены резервуаром (случайные проекции,
граница шага 1 этапа 387 — тогда обучаемые вложения коллапсировали
к общему направлению: общие слова тянут векторы в разы чаще
предметных). Проба 389 измерила ЧЕСТНУЮ НОВОСТЬ: на движке
софтмакса по настоящим кандидатам (этап 388) частотный коллапс
НЕ ВОСПРОИЗВОДИТСЯ — позиции общих слов с предсказуемыми
продолжениями насыщаются (доля цели -> 1, градиент -> 0),
тянутся только живые конкуренты; защита (якорь-пружина) на
рабочей точке душит полезный дрейф (зазор +0.68 против +0.99) —
не берётся.

ЛЕЧЕНИЕ (recutrain.py): BPTT сквозь утечку — градиент позиции
(сумма долей·выходных строк ДО шага) течёт во входной вектор
каждого слова фразы с весом (1-LEAK)·LEAK^(i-1-k); шаг входа
IN_LR — одна валюта со стартом выхода, без затухания (замер
пробы). Замер после (реальный код): дальняя форма 100 циклов —
hit@1 10/12 (резервуар 5–7/12), перенос 388 жив, границы 387/388
проходят на новом движке (окно контроля 335/335).

Проверки:

1. ВЛОЖЕНИЯ УЧАТСЯ: входной вектор предмета двинулся от сеяного
   (дистанция > 0.01 после 100 циклов);
2. СПОСОБНОСТЬ ВЫРОСЛА: дальняя форма 300 циклов — hit@1 >= 10
   (резервуар давал 8);
3. ТОЧКА 100 ЦИКЛОВ: hit@1 >= 8 (резервуар 5);
4. РОСТ С ОПЫТОМ: 30 -> 100 циклов топ-3 растёт, молодая уже
   выше случая;
5. ГЕОМЕТРИЯ — ЗАЗОР: косинус «свой предмет − чужой» >= 0.3
   (коллапс убил бы разницу);
6. ГЕОМЕТРИЯ — ИЗОТРОПИЯ: межпредметный косинус <= 0.3
   (коллапс ~1);
7. ДОЛГИЙ БЕГ НА ЧАСТОТНОМ ДРАЙВЕРЕ: общий предлог с 12 разными
   продолжениями, 600 циклов — способность жива (>= 10/12),
   зазор держится;
8. ДЕТЕРМИНИЗМ: один порядок опыта — одна модель;
9. ХРАНЕНИЕ: обученные вложения переживают перезапуск (прогноз
   и сдвиг векторов на месте);
10. Тавтология НЕ ТРОГАЕТ вход: фраза из повторов не меняет
    вложения (шаг честно пуст);
11. ЖИВОЙ ОБОРОТ: repl.turn кормит модель (словарь растёт);
12. КОНТРОЛЬ 388: перенос на новом движке >= 5/12 топ-1.
"""
from __future__ import annotations

import math
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.recurrent import Recurrent  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from probe387_before import far_phrases  # noqa: E402
from probe389_before import _geometry  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Частотный драйвер длинного бега: общий предлог «около» с 12
# РАЗНЫМИ продолжениями (место) — позиции общих слов не насыщаются
# мгновенно, тянут вектор в 12 сторон за цикл.
DRIVER = ("муха около берега жужжит", "кит около скалы плывёт",
          "ворона около тростника каркает", "ёж около отмели фыркает",
          "сом около заводи молчит", "бобр около ракита строит",
          "сова около илов ухает", "рак около ямы пятится",
          "лещ около камыша мечет", "налим около мели прячется",
          "цапля около дамбы клюёт", "выдра около лимана ныряет")


def _feed(model, phrases, cycles) -> None:
    """Кормит модель живым оборотом hear (валюта проб 387+)."""
    for _ in range(cycles):
        for phrase in phrases:
            model.hear(phrase)


def _measure(model, phrases) -> tuple:
    """(hit@1, топ-3) конечного слова чистым foresee (правило 388)."""
    hit1 = 0
    hit3 = 0
    for phrase in phrases:
        parts = phrase.split()
        guess = model.foresee(parts[:-1], limit=3)
        if not guess:
            continue
        if guess[0] == parts[-1]:
            hit1 += 1
        if parts[-1] in guess:
            hit3 += 1
    return hit1, hit3


def _distance(one, two) -> float:
    """Евклидова дистанция векторов (мера сдвига вложения)."""
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(one, two)))


def embeddings_learn() -> None:
    """1: входной вектор предмета двинулся от сеяного."""
    model = Recurrent()
    phrases = far_phrases()
    model.hear(phrases[0])           # слово заведено — снимок сеяного
    seed = list(model._e_in[model._vocab["муха"]])
    _feed(model, phrases, 100)
    shifted = _distance(seed, model._e_in[model._vocab["муха"]])
    expect("389-учёба: вложение предмета двинулось от сеяного",
           shifted > 0.01, "сдвиг {:.4f}".format(shifted))


def ability_grew() -> None:
    """2: дальняя форма 300 циклов — сильно выше резервуара."""
    model = Recurrent()
    _feed(model, far_phrases(), 300)
    hit1, hit3 = _measure(model, far_phrases())
    expect("389-способность: 300 циклов hit@1 >= 10 (резервуар 8)",
           hit1 >= 10, "hit@1 {}, топ-3 {}".format(hit1, hit3))
    expect("389-способность: топ-3 >= 11",
           hit3 >= 11, "топ-3 {}".format(hit3))


def point_100() -> None:
    """3: точка 100 циклов — вдвое выше резервуара."""
    model = Recurrent()
    _feed(model, far_phrases(), 100)
    hit1, hit3 = _measure(model, far_phrases())
    expect("389-точка-100: hit@1 >= 8 (резервуар 5)",
           hit1 >= 8, "hit@1 {}, топ-3 {}".format(hit1, hit3))


def growth_with_experience() -> None:
    """4: способность растёт 30 -> 100 циклов, молодая выше случая."""
    young = Recurrent()
    _feed(young, far_phrases(), 30)
    young_hit1, young_hit3 = _measure(young, far_phrases())
    grown = Recurrent()
    _feed(grown, far_phrases(), 100)
    grown_hit1, grown_hit3 = _measure(grown, far_phrases())
    expect("389-рост: 30 циклов уже выше случая (топ-3 >= 4)",
           young_hit3 >= 4, "молодая: {}".format(young_hit3))
    expect("389-рост: 100 циклов сильнее 30",
           grown_hit3 > young_hit3 or grown_hit1 > young_hit1,
           "30: {}/{}; 100: {}/{}".format(
               young_hit1, young_hit3, grown_hit1, grown_hit3))


def geometry_gap() -> None:
    """5: зазор «свой − чужой» жив (коллапс убил бы разницу)."""
    model = Recurrent()
    _feed(model, far_phrases(), 100)
    gap, _inter = _geometry(model, far_phrases())
    expect("389-геометрия: зазор косинусов >= 0.3",
           gap >= 0.3, "зазор {:+.3f}".format(gap))


def geometry_isotropy() -> None:
    """6: межпредметный косинус низкий (изотропия жива)."""
    model = Recurrent()
    _feed(model, far_phrases(), 300)
    _gap, inter = _geometry(model, far_phrases())
    expect("389-геометрия: межпредметный косинус <= 0.3",
           inter <= 0.3, "межпредметный {:.3f}".format(inter))


def long_run_on_driver() -> None:
    """7: частотный драйвер, длинный бег — коллапса нет."""
    model = Recurrent()
    _feed(model, DRIVER, 600)
    hit1, hit3 = _measure(model, DRIVER)
    gap, inter = _geometry(model, DRIVER)
    expect("389-драйвер: 600 циклов hit@1 >= 10 (коллапса нет)",
           hit1 >= 10, "hit@1 {}, топ-3 {}".format(hit1, hit3))
    expect("389-драйвер: зазор держится >= 0.2",
           gap >= 0.2, "зазор {:+.3f}, межпредметный {:.3f}".format(
               gap, inter))


def determinism_holds() -> None:
    """8: один порядок опыта — одна модель."""
    first = Recurrent()
    second = Recurrent()
    _feed(first, far_phrases(), 30)
    _feed(second, far_phrases(), 30)
    probe = far_phrases()[0].split()[:-1]
    expect("389-детерминизм: прогнозы двух моделей равны",
           first.foresee(probe) == second.foresee(probe),
           "{!r} против {!r}".format(first.foresee(probe),
                                     second.foresee(probe)))


def storage_survives_restart() -> None:
    """9: обученные вложения переживают перезапуск (файл)."""
    folder = tempfile.mkdtemp(prefix="agi_stage389_")
    try:
        path = Path(folder) / "recurrent.json"
        model = Recurrent(path=path)
        phrases = far_phrases()
        model.hear(phrases[0])      # слово заведено — снимок сеяного
        seed = list(model._e_in[model._vocab["муха"]])
        _feed(model, phrases, 50)
        before = _distance(seed, model._e_in[model._vocab["муха"]])
        model.flush()
        reborn = Recurrent(path=path)
        after = _distance(seed, reborn._e_in[reborn._vocab["муха"]])
        probe = phrases[0].split()[:-1]
        expect("389-хранение: прогноз пережил перезапуск",
               reborn.foresee(probe) == model.foresee(probe),
               "{!r} против {!r}".format(reborn.foresee(probe),
                                        model.foresee(probe)))
        expect("389-хранение: обученный сдвиг вектора на месте",
               before > 0.01 and after > 0.01,
               "сдвиг в памяти {:.4f}, после рестарта {:.4f}".format(
                   before, after))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def tautology_touches_nothing() -> None:
    """10: фраза из повторов — шаг входа честно пуст."""
    model = Recurrent()
    model.hear("кит плывёт")
    seed = list(model._e_in[model._vocab["кит"]])
    pairs = model._trainer.pairs
    model.hear("кит кит кит кит")       # только тавтологии
    expect("389-тавтология: повтор не двигает вложение",
           model._e_in[model._vocab["кит"]] == seed,
           "вектор двинулся?")
    expect("389-тавтология: пар обучения не прибавилось",
           model._trainer.pairs == pairs,
           "было {}, стало {}".format(pairs, model._trainer.pairs))


def live_turn_feeds_model() -> None:
    """11: живой оборот диалога кормит модель (repl.turn)."""
    state = AppState(ram=True)
    before = state.recurrent.words()
    repl_turn("кит плывёт в океане быстро", state)
    after = state.recurrent.words()
    expect("389-оборот: словарь растёт от живой речи",
           after > before, "слов было {}, стало {}".format(
               before, after))


def control_388() -> None:
    """12: перенос 388 жив на движке обучаемых вложений."""
    from stage388_check import FIRST, PAIRS, SECOND, _clean_measure

    model = Recurrent()
    for _ in range(300):
        for subject, tail in PAIRS:
            model.hear(FIRST.format(subject))
            model.hear(SECOND.format(tail))
    hit1, hit3 = _clean_measure(model)
    expect("389-контроль-388: перенос >= 5 из 12 топ-1",
           hit1 >= 5, "hit@1 {}, топ-3 {}".format(hit1, hit3))


def main() -> int:
    print("= Проверки этапа 389: обучаемые вложения субстрата =")
    embeddings_learn()
    ability_grew()
    point_100()
    growth_with_experience()
    geometry_gap()
    geometry_isotropy()
    long_run_on_driver()
    determinism_holds()
    storage_survives_restart()
    tautology_touches_nothing()
    live_turn_feeds_model()
    control_388()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 389 (машина ярусов зовёт без выхода)."""
    embeddings_learn()
    ability_grew()
    point_100()
    growth_with_experience()
    geometry_gap()
    geometry_isotropy()
    long_run_on_driver()
    determinism_holds()
    storage_survives_restart()
    tautology_touches_nothing()
    live_turn_feeds_model()
    control_388()


if __name__ == "__main__":
    sys.exit(main())
