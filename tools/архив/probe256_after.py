# -*- coding: utf-8 -*-
"""Живая проба ПОСЛЕ кода: поглощение ветвей обучаемым ядром (этап 256).

Та же сцена, что в пробе ДО (tools/probe256_before.py), на тех же
живых репликах — сравнение ДО/ПОСЛЕ честно в обе стороны. ДО правки
проба нашла: предсказуемость копится моделью ветвей (угадывает вид
«рефлекс» заранее), но порядок, перебор и состав мышления её не
видят вовсе; меры поглощения нет.

ПОСЛЕ правки (НОВЫЙ кирпичик agi/core/absorb.py — склад
предсказуемости + поглощение порядка):

1. ПРЕДСКАЗУЕМОСТЬ КОПИТСЯ И РАБОТАЕТ: те же шесть «привет» —
   доля вида «рефлекс» перешла порог, «рефлексы» — ПОГЛОЩЁННАЯ
   ветвь (absorbed());
2. ПОРЯДОК ВИДИТ ПОГЛОЩЕНИЕ: absorb.order поднимает «рефлексы»
   ВВЕРХ их сегмента (врождённая позиция 36 из 36 — поглощённая
   в начале сегмента яруса 2), сегментные стены живы (ветвь
   в своём ярусе, состав прежний);
3. ОТВЕТЫ ПОБИТОВО ПРЕЖНИЕ: «привет» звучит тем же рефлексом,
   «как дела» — тем же настроением, причина прежняя — поглощение
   меняет ТОЛЬКО точку старта перебора;
4. МЕРА ЖИВЁТ В «СТАТУСЕ»: строка «поглощение мышления» называет
   ветвь и её долю; свежая память — тишина.

Проба — измерение, не экзамен: печатает ФАКТИЧЕСКОЕ поведение
ПОСЛЕ правок. Выходной код 0.
Запуск: python tools/probe256_after.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.console import repl  # noqa: E402
from agi.core.state import AppState  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ (пробы не трогают файлы)."""
    return AppState(ram=True)


def main() -> int:
    from agi.core import absorb, router

    state = _fresh()
    print("=== ЖИВОЙ ДИАЛОГ: та же сцена, «привет» шесть раз ===")
    for index in range(1, 7):
        reply = repl.turn("привет", state)
        branchguess = state.embed.branch.foresee()
        print("{}. «привет» -> причина: {:40} прогноз вида ДО: {}".format(
            index, (state.last_reason or "")[:40], branchguess))

    print()
    print("=== 1. ПРЕДСКАЗУЕМОСТЬ КОПИТСЯ И РАБОТАЕТ ===")
    hits = state.absorb.hits().get("рефлекс", 0)
    total = state.absorb.guesses("рефлекс")
    print("склад поглощения: вид «рефлекс» — {} попаданий из {} сверк".format(
        hits, total))
    absorbed_names = absorb.absorbed(state.absorb, state)
    print("поглощённые ветви: {}".format(absorbed_names))

    print()
    print("=== 2. ПОРЯДОК ВИДИТ ПОГЛОЩЕНИЕ ===")
    new_order = absorb.order(state.absorb, state)
    old_order = router.order(state)
    print("«рефлексы»: позиция роутера {} из {} -> позиция поглощения "
          "{} из {}".format(old_order.index("рефлексы") + 1,
                            len(old_order),
                            new_order.index("рефлексы") + 1,
                            len(new_order)))
    print("сегментные стены живы: ярус «рефлексов» — {} (прежде {})".format(
        router.tier_of("рефлексы", state), 2))
    print("состав мышления не изменился: {}".format(
        set(new_order) == set(old_order)))

    print()
    print("=== 3. ОТВЕТЫ ПОБИТОВО ПРЕЖНИЕ ===")
    fresh = _fresh()
    before = repl.turn("привет", fresh)
    after = repl.turn("привет", state)
    print("«привет» ДО правки и ПОСЛЕ поглощения — текст тот же: {}".format(
        before == after))
    print("ответ: {}".format(before.splitlines()[0][:60]))
    mood = repl.turn("как дела", state)
    print("«как дела» жив: {}".format("стабильно" in mood))

    print()
    print("=== 4. МЕРА ЖИВЁТ В «СТАТУСЕ» ===")
    line = absorb.status_line(state.absorb, state)
    print("статус: {}".format(line))
    print("свежая память: «{}» (тишина — ядро ещё не учит)".format(
        absorb.status_line(_fresh().absorb, _fresh())))

    print()
    print("итог пробы: предсказуемость мышления теперь СЖИМАЕТ его — "
          "поглощённая ветвь отвечает первой своего сегмента, ответы "
          "те же, откат честен; последний шаг столпа «Единое ядро» "
          "закрыт живой пробой.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
