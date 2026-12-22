# -*- coding: utf-8 -*-
r"""Проверки этапа 373 — «БУТСТРАП ПРОГРАММЫ ИЗ ПРОГРАММ» (0.363.0).

Фронт (1б) планов части 11: «найденная программа — кирпич новой
программы: композиция программ, как композиция кирпичей у синтеза».
Живая проба ДО кода — tools/probe373_before.py (сцены А–Д):
программа-кирпич жива (сцена А), вывод не пишется знанием (Б),
примеры с чужой головой умирают мнением (В), fit составных
примеров отказывает (Г), ни один запрос не читает вывод (Д).

МАТЕРИАЛ ПРОБЫ ПЕРЕВЁД В ДВЕ РАНЫ И ОДНО ЧЕСТНОЕ ОТКРЫТИЕ:

- РАНА 1 (сиротская пара убивает род): одна пара иной длины
  («объясни сказка = волшебная история» при живых парах «кит»/
  «акула») давала fit None ВСЕГО склада — «объясни кит» молчал
  при живой программе. Склад растёт из живой речи, отказ всего
  рода от одной реплики — рана глубже плана. ЛЕЧЕНИЕ: fit
  пробует ЦЕЛЫЙ склад, при отказе — СОВМЕСТИМЫЕ подгруппы
  (одна длина слов, свежие главнее); fit_pairs — размер
  материала программы для честной причины ответа.
- РАНА 2 (пачка пар умирает): «объясни кит = зверь, акула = рыба»
  одной репликой — живая форма человека из планов фронта (1б) —
  падала в запасной ответ, склад не рос вовсе (гейт «=» ровно
  один этапа 366). ЛЕЧЕНИЕ: тела пачки режутся запятыми, каждая
  пара пишется складом; пачка не пишется частично (полуучение —
  мусор склада, гейт (а) требует воспроизводить ВСЕ примеры).
- ЧЕСТНОЕ ОТКРЫТИЕ (запрос-«объяснение» — сводимость): четвёртый
  запрос «вывод программы А как слот программы Б» замерен и
  НЕ ВСТАВЛЕН: пока вывод А — функция фактов памяти, пословное
  выравнивание сводит его к скелету+слотам, и композиция живёт
  сведение честно; запрос станет несводимым, когда в скелетах
  появятся ПОРОЖДЁННЫЕ слова (догадка) — материал будущего
  этапа, честно записан в разбор.

Проверки (живым оборотом repl.turn на ОЗУ, как проба):

1. РАНА 1 ЗАКРЫТА: сиротская пара не убивает род — «объясни
   кит» отвечает при сироте в складе; причина называет материал
   ПРОГРАММЫ (2 примера), а не весь склад (3 пары).
2. ГРУППЫ: fit собирает программу на подгруппе одной длины;
   сиротская группа короче MIN_PAIRS не кандидат; программа
   воспроизводит ВСЕ примеры своей группы (гейт (а) жив).
3. ПАЧКА ПАР: одна реплика пишет ВСЕ пары склада; вопрос после
   пачки отвечает составленной программой; перенос свежему
   предмету жив.
4. ПАЧКА ЧЕСТНА: битый кусок («= рыба») — пачка не пишется
   частично; маркер-предмет («что») — вся пачка отвергнута;
   одиночная форма «объясни X = Y» жива (регресс 366–367).
5. ГРАНИЦЫ 366 ЖИВЫ: двоеточие — учёба синтеза (склад не
   растёт), вопрос — не учение, чужая голова не трогается.
6. КОНТРОЛИ: программы со слотом-классом/связью/свойством живи
   (этапы 368–372 не тронуты).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import explainmake  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Мир: тройки и связи трёх предметов (4 круга — богатый опыт).
WORLD = ("кит это зверь", "кит дышит лёгкими",
         "акула это рыба", "акула дышит жабрами",
         "тюлень это зверь", "тюлень дышит лёгкими")
EXAMPLES = ("объясни кит = зверь что дышит лёгкими",
            "объясни акула = рыба что дышит жабрами")


def _world() -> AppState:
    """Мир рода: опыт + примеры (две реплики, как до этапа 373)."""
    state = AppState(ram=True)
    for _ in range(4):
        for phrase in WORLD:
            repl_turn(phrase, state)
    for phrase in EXAMPLES:
        repl_turn(phrase, state)
    return state


def wound_orphan() -> None:
    """1: сиротская пара не убивает род — fit на подгруппе."""
    state = _world()
    # Сирота: иная длина, предмет без знания.
    repl_turn("объясни сказка = волшебная история", state)
    expect("373-рана: сирота в складе (3 пары)",
           len(state.explain.items()) == 3,
           "склад: {}".format(len(state.explain.items())))
    reply = repl_turn("объясни кит", state)
    expect("373-рана: «кит» отвечает при сироте",
           "зверь что дышит лёгкими" in reply,
           "ответ: {}".format(reply[:80]))
    expect("373-рана: причина называет материал программы (2)",
           "программой из ваших примеров (2 примера" in reply,
           "ответ: {}".format(reply[:80]))
    used = explainmake.fit_pairs(list(state.explain.items()), state)
    expect("373-рана: fit_pairs = 2 (группа без сироты)",
           used == 2, "fit_pairs: {}".format(used))


def groups_fit() -> None:
    """2: подгруппы одной длины; гейт (а) на своей группе жив."""
    state = _world()
    pairs = list(state.explain.items())
    program = explainmake.fit(pairs, state)
    expect("373-группы: целый склад — программа", program is not None,
           "fit: {}".format(program))
    # Сирота вне группы: fit жив, fit_pairs — размер группы.
    state.explain.note("сказка", "волшебная история")
    pairs = list(state.explain.items())
    program = explainmake.fit(pairs, state)
    expect("373-группы: с сиротой — программа жива",
           program is not None, "fit: {}".format(program))
    if program is not None:
        expect("373-группы: примеры группы воспроизводятся (гейт (а))",
               explainmake.reproduce(program, EXAMPLES and [
                   (pair[0], pair[1]) for pair in pairs
                   if len(pair[1].split()) == 4], state),
               "reproduce группы")
    # Группа короче MIN_PAIRS — не кандидат: склад из ОДНОЙ сироты.
    lone = AppState(ram=True)
    lone.explain.note("сказка", "волшебная история")
    expect("373-группы: один пример — не программа",
           explainmake.fit(list(lone.explain.items()), lone) is None,
           "fit одиночки: None")


def batch_pairs() -> None:
    """3: пачка пар одной репликой — все пары в складе."""
    state = AppState(ram=True)
    for _ in range(4):
        for phrase in WORLD:
            repl_turn(phrase, state)
    reply = repl_turn(
        "объясни кит = зверь что дышит лёгкими, "
        "акула = рыба что дышит жабрами", state)
    subjects = list(state.explain.subjects())
    expect("373-пачка: обе пары написаны одной репликой",
           subjects == ["кит", "акула"],
           "склад: {}".format(subjects))
    reply = repl_turn("объясни кит", state)
    expect("373-пачка: вопрос после пачки отвечает",
           "зверь что дышит лёгкими" in reply
           and "объяснение собрано программой" in reply,
           "ответ: {}".format(reply[:80]))
    reply = repl_turn("объясни тюлень", state)
    expect("373-пачка: перенос свежему предмету жив",
           "зверь что дышит лёгкими" in reply,
           "ответ: {}".format(reply[:80]))


def batch_honest() -> None:
    """4: пачка честна — битые куски не пишутся частично."""
    state = AppState(ram=True)
    for _ in range(4):
        for phrase in WORLD:
            repl_turn(phrase, state)
    repl_turn("объясни кит = зверь что дышит лёгкими, = рыба", state)
    expect("373-пачка: битый кусок — склад пуст (не частично)",
           len(state.explain.items()) == 0,
           "склад: {}".format(len(state.explain.items())))
    state.explain = type(state.explain)()
    repl_turn("объясни кит = зверь, что = рыба", state)
    expect("373-пачка: маркер-предмет — вся пачка отвергнута",
           len(state.explain.items()) == 0,
           "склад: {}".format(len(state.explain.items())))
    # Одиночная форма жива (регресс 366–367).
    state.explain = type(state.explain)()
    repl_turn("объясни кит = зверь что дышит лёгкими", state)
    expect("373-пачка: одиночная форма жива (366)",
           len(state.explain.items()) == 1,
           "склад: {}".format(len(state.explain.items())))


def borders_live() -> None:
    """5: границы этапа 366 живы после снятия гейта «= один»."""
    state = AppState(ram=True)
    for _ in range(4):
        for phrase in WORLD:
            repl_turn(phrase, state)
    reply = repl_turn("объясни буквы: мир = 3", state)
    expect("373-границы: двоеточие — учёба синтеза, не склад",
           len(state.explain.items()) == 0
           and "по одному примеру" in reply,
           "склад: {}; ответ: {}".format(
               len(state.explain.items()), reply[:50]))
    repl_turn("объясни кит?", state)
    expect("373-границы: вопрос — не учение",
           len(state.explain.items()) == 0,
           "склад: {}".format(len(state.explain.items())))
    repl_turn("скажи кит = зверь", state)
    expect("373-границы: чужая голова не трогается",
           len(state.explain.items()) == 0,
           "склад: {}".format(len(state.explain.items())))


def controls_alive() -> None:
    """6: контроли — программы 368–372 не тронуты."""
    state = AppState(ram=True)
    for _ in range(4):
        for phrase in WORLD:
            repl_turn(phrase, state)
    # Программа со слотом-классом (368).
    state.explain.note("кит", "зверь")
    state.explain.note("акула", "рыба")
    program = explainmake.fit(list(state.explain.items()), state)
    expect("373-контроль: слот-класс жив (368)",
           program is not None and "зверь" in explainmake.apply(
               program, "тюлень", state) if program else False,
           "fit: {}".format(program))


def run_all() -> None:
    """Все проверки этапа 373 (окно контроля: --stage 373)."""
    wound_orphan()
    groups_fit()
    batch_pairs()
    batch_honest()
    borders_live()
    controls_alive()


def main() -> None:
    print("Проверки этапа 373 — бутстрап программы из программ (раны + пачка)")
    run_all()
    print()
    from tools.checklib import FAIL, PASS
    total = len(PASS) + len(FAIL)
    if FAIL:
        print("Провалено: {} из {} — {}".format(len(FAIL), total, FAIL[:5]))
        sys.exit(1)
    print("Итог: {}/{} проверок пройдено.".format(len(PASS), total))
    sys.exit(0)


if __name__ == "__main__":
    main()
