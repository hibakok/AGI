#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диагностика раны 420-А по КОДУ: семейная подгонка БЕЗ ГЕЙТА (этап 420).

Рана замерена живым оборотом (tools/probe420_before.py, хвост): батарея
«посчитай слова длиннее трёх букв: дом кот бегемот = 1, а бб = 0,
еж далеко = 1» монтирует семейную «сколько букв д» (ложь) — врождённых
кандидатов НОЛЬ (гейт 399 зовёт семьи только при врождённых >= 2,
этап 402), а гейт 409 (clash) ловит только СЕМЕЙНУЮ правду против
найденной программы — здесь программа САМА семейная, второй правды
гейту не видно. Дверь семей (syndoors._families) не гейтится ВООБЩЕ.

Эта проба — замер по коду ДО лечения (урок 207/208: сначала понять
механизм, потом лечить). Сцены:

- А: рана по коду — doors находит семейную «сколько букв д» на
  батарее раны; применение на свежих входах врёт (ложь жива);
- Б: СКОЛЬКО семей проходят батарею раны (мера многозначности:
  если ДВЕ и больше — гейт по духу 399 обязан просить пару);
- В: граница ЧЕСТНОЙ семьи — «сколько букв о: молоко = 3,
  дорога = 2» монтируется БЕЗ вопросов (правда одна, различитель
  не нужен — иначе гейт умер бы для всей семейной учёбы);
- Г: граница — семейная учёба с различителем (сессия 209):
  «сосчитай все буквы о в фразе: молоко = 3, осётр = 0» +
  различитель — честный монтаж прежний;
- Д: где сидит гейт — столбцы reply: syngate.reply (уровень 1)
  молчит (врождённых 0), syngate.clash (409) молчит (программа
  сама семейная — distinct видит лишь «программа == семейная
  точка» и возвращает False).

Вывод лечения (по замеру): гейт СЕМЕЙНОЙ ОДИНОЧКИ — семенная
подгонка при пустом врождённом списке обязана доказать себя
КОНТРАСТНОЙ ПАРОЙ (свежий пример, не входящий в обучение) —
по духу гейта 399 (две правды) и прецеденту «дерево на одной
паре» (гейт 413): недоказанная одиночка — совпадение, не смысл.

Запуск:  python tools/probe420b_before.py  (секунды, ОЗУ-состояние)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from checklib import repl_turn  # noqa: E402

from agi.core.state import AppState  # noqa: E402

# Батарея раны (арифметика проверена кодом: «дом кот бегемот» —
# 1 слово длиннее трёх («бегемот»), «а бб» — 0, «еж далеко» — 1
# («далеко»); «кот далеко море лес» — 2 («далеко», «море» — 4 буквы);
# «дом кот» — 0).
WOUND = ("посчитай слова длиннее трёх букв: "
         "дом кот бегемот = 1, а бб = 0, еж далеко = 1")


def main() -> None:
    print("=== ПРОБА 420б: семейная подгонка БЕЗ ГЕЙТА (по коду) ===")
    # --- СЦЕНА А: рана по коду — двери находят ложь ---
    from agi.core import syndoors, synthesis

    state = AppState(ram=True)
    parsed = synthesis.parse(WOUND)
    subject, examples = parsed
    vocab = synthesis.vocabulary(state)
    program, vocab, cut = syndoors.doors(subject, examples, dict(vocab))
    print("[А] двери: программа = {!r} (cut={})".format(program, cut))
    if program is not None:
        flat = synthesis.flatten(program, vocab)
        from agi.core import synfamilies

        origin = "семейная" if synfamilies.contains(program) else "врождённая"
        print("[А] происхождение: {} ({} кирпич)".format(
            origin, "выученный" if synfamilies.is_param(program[0])
            else "врождённый"))
        for fresh, truth in (("кот далеко море лес", "2"), ("дом кот", "0")):
            made = synthesis._apply(flat, fresh)
            print("[А] применение «{}» (правда {}) -> {!r} — {}".format(
                fresh, truth, made,
                "ЛОЖЬ" if made != truth else "честно"))
    # --- СЦЕНА Б: сколько семей проходят батарею раны ---
    from agi.core import synfamilies

    fitted = []
    for family in synfamilies.FAMILIES:
        name = synfamilies._family(family).fit(examples)
        if name is not None:
            fitted.append(name)
    print("[Б] семей, проходящих батарею раны: {} ({})".format(
        len(fitted), ", ".join(fitted) or "ни одной"))
    # --- СЦЕНА В: граница — честная семейная учёба жива ---
    state_honest = AppState(ram=True)
    honest = repl_turn("сколько букв о: молоко = 3, дорога = 2, "
                       "оса = 1", state_honest)
    print("[В] честная семья «сколько букв о»: {} — {}".format(
        "НАШЛА" in honest, honest.splitlines()[0][:80]))
    fresh = repl_turn("сколько букв о: молоко", state_honest)
    print("[В] применение «молоко» -> «{}» (правда 3) — {}".format(
        fresh.strip(), "честно" if fresh.strip() == "3" else "ЛОЖЬ"))
    # --- СЦЕНА Г: граница — семейная учёба с различителем жива ---
    state_disc = AppState(ram=True)
    first = repl_turn("сосчитай все буквы о в фразе: "
                      "молоко = 3, осётр = 0", state_disc)
    print("[Г] сессия 209 (двух правды): гейт просит пару — {}".format(
        "Дайте ещё" in first or "ещё одну пару" in first))
    second = repl_turn("сосчитай все буквы о в фразе: "
                       "молоко = 3, осётр = 0, осётр море = 1",
                       state_disc)
    print("[Г] с различителем — {} — {}".format(
        "НАШЛА" in second, second.splitlines()[0][:80]))
    # --- СЦЕНА Д: где сидит гейт (оба молчат) ---
    from agi.core import syngate

    gate_one = syngate.reply(subject, examples, state)
    print("[Д] гейт уровня 1 (399): {}".format(
        "просит пару" if gate_one is not None else "МОЛЧИТ"))
    gate_clash = syngate.clash(subject, examples, program, state, WOUND)
    print("[Д] гейт двух правд (409): {}".format(
        "просит пару" if gate_clash is not None else "МОЛЧИТ"))
    print("=== ВЫВОД: семейная одиночка без контрастной пары — ")
    print("=== совпадение, не смысл; гейтить контрастной парой (413). ===")


if __name__ == "__main__":
    main()
