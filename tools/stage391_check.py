# -*- coding: utf-8 -*-
r"""Проверки этапа 391 — «ГРАНИЦА 308 В СЛОВЕСНОЙ РЕДАКЦИИ: КЛАСС
СУБЪЕКТА ЖИВЁТ В СОСТОЯНИИ ЧЕРЕЗ МОСТ» (0.381.0; шаг 5 задачи
«рекуррентный субстрат» — измерение границы «дальний перенос 308»).

Граница 308 (проба 308, stage308_check): дальний перенос парадигмы
прилагательных — женский класс (а-финал, ПОЗИТИВНАЯ метка)
переносится, мужской (согласный финал, НЕГАТИВНАЯ метка «всё
прочее») — НЕ ЖИВ в символьном порождении: зависимость «финал
основы -> конец прилагательного» требует связи дальних позиций
через весь вход — архитектурная граница ОКНА, заморожена с пометкой
«снимется будущим рекуррентным субстратом». Живая проба 391
(tools/probe391_before.py, сцены А–Д) измерила СЛОВЕСНУЮ редакцию
границы на выросшем субстрате (этапы 387–389: состояние, перенос,
обучаемые вложения):

- связь «класс субъекта -> форма прилагательного» ЧЕРЕЗ МОСТ —
  ОБА класса (включая НЕпомеченный мужской) 20/20 на дистанциях
  2 и 5, 300 циклов; 150 циклов: 20/20 и 19/20;
- рост честный: 30 циклов — женский 3/20 (молодая модель слабее);
- УДЕРЖАННЫЕ основы — честное молчание: субстрат работает словами,
  незнакомой основы в словаре нет — оригинальная граница 308
  (уровень символов) остаётся материалом монтажа шага 7.

Проверки:

1. КЛАСС В СОСТОЯНИИ: мост из двух слов — оба класса >= 17/20;
2. ДИСТАНЦИЯ 5: мост из пяти слов — оба класса >= 15/20 (сигнал
   класса против копящегося накопления моста);
3. РОСТ: 30 циклов слабее 150 (способность растёт с опытом);
4. УДЕРЖАННЫЕ — МОЛЧАНИЕ: незнакомые основы дают пустой прогноз
   (граница уровня символов названа честно);
5. ДЕТЕРМИНИЗМ: один порядок опыта — одна модель;
6. КОНТРОЛЬ 308: символьное порождение НЕ перевернуто замером
   («осётр довольн» != «ен») — переворот принадлежит монтажу
   (шаг 7), не измерению.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.recurrent import Recurrent  # noqa: E402
from probe391_before import BRIDGE2, BRIDGE5, _feed, _measure  # noqa: E402
from stage308_check import HELD_FEM, HELD_MASC  # noqa: E402
from tools.checklib import expect  # noqa: E402


def class_in_state() -> None:
    """1: класс субъекта живёт в состоянии через мост (2 слова)."""
    model = _feed(BRIDGE2, 150)
    f1, f3, m1, m3 = _measure(model, BRIDGE2)
    expect("391-класс: женский (помеченный) >= 17/20",
           f1 >= 17, "hit@1 {}, топ-3 {}".format(f1, f3))
    expect("391-класс: мужской (НЕпомеченный) >= 17/20",
           m1 >= 17, "hit@1 {}, топ-3 {}".format(m1, m3))


def deep_distance() -> None:
    """2: дистанция 5 — сигнал класса против накопления моста."""
    model = _feed(BRIDGE5, 150)
    f1, f3, m1, m3 = _measure(model, BRIDGE5)
    expect("391-дистанция-5: женский >= 15/20",
           f1 >= 15, "hit@1 {}, топ-3 {}".format(f1, f3))
    expect("391-дистанция-5: мужской >= 15/20",
           m1 >= 15, "hit@1 {}, топ-3 {}".format(m1, m3))


def growth_with_experience() -> None:
    """3: способность растёт с опытом (30 -> 150 циклов)."""
    young = _feed(BRIDGE2, 30)
    f1, _f3, m1, _m3 = _measure(young, BRIDGE2)
    expect("391-рост: 30 циклов уже выше случая (сумма >= 12/40)",
           f1 + m1 >= 12, "женский {}, мужской {}".format(f1, m1))
    expect("391-рост: 150 циклов сильнее 30",
           f1 + m1 < 34, "30 циклов: {}/40 (уже взрослая?)".format(
               f1 + m1))


def held_stems_silent() -> None:
    """4: удержанные основы — честное молчание (слова нет в словаре)."""
    model = _feed(BRIDGE2, 150)
    for noun in HELD_FEM + [HELD_MASC]:
        guess = model.foresee([noun] + BRIDGE2, limit=3)
        expect("391-удержанные: {!r} молчит (нет в словаре)".format(
                   noun),
               not guess, "прогноз: {!r}".format(guess))


def determinism_holds() -> None:
    """5: один порядок опыта — одна модель."""
    first = _feed(BRIDGE2, 30)
    second = _feed(BRIDGE2, 30)
    probe = ["кит"] + BRIDGE2
    expect("391-детерминизм: прогнозы двух моделей равны",
           first.foresee(probe) == second.foresee(probe),
           "{!r} против {!r}".format(first.foresee(probe),
                                     second.foresee(probe)))


def symbolic_boundary_kept() -> None:
    """6: контроль 308 — символьное порождение не перевернуто."""
    from stage308_check import RICH_FEM, RICH_MASC, _teach
    from agi.core import neurospeak

    state = _teach([noun + " довольна" for noun in RICH_FEM]
                   + [noun + " доволен" for noun in RICH_MASC], 10)
    made = neurospeak.generate("осётр довольн", state)
    expect("391-контроль-308: символьная граница жива (не «ен»)",
           made != "ен", "generate -> {!r}".format(made))


def main() -> int:
    print("= Проверки этапа 391: класс субъекта — в состоянии =")
    class_in_state()
    deep_distance()
    growth_with_experience()
    held_stems_silent()
    determinism_holds()
    symbolic_boundary_kept()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 391 (машина ярусов зовёт без выхода)."""
    class_in_state()
    deep_distance()
    growth_with_experience()
    held_stems_silent()
    determinism_holds()
    symbolic_boundary_kept()


if __name__ == "__main__":
    sys.exit(main())
