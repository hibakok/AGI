# -*- coding: utf-8 -*-
"""Проверки этапа 257: структурное свидетельство связи главнее мнения.

Этап родила живая проба ДО кода (tools/probe257_before.py — разрыв:
в естественном порядке обучения, высказывания вперёд, вторая фраза
пары СЪЕДАЛАСЬ МНЕНИЕМ раньше выслушивания связей; связь не рож-
далась, знание не писалось нигде). Здесь проверяется ПОВЕДЕНИЕ
ПОСЛЕ правки (живые сценарии — AppState, настоящие обороты реплики
через checklib.repl_learn; тот же путь, что у пользователя).

Что проверяется (все — на живом обороте):

1. ПАРА РОЖДАЕТ СВЯЗЬ МИМО МНЕНИЯ: «акула дышит жабрами»
   (кандидат) + «кит дышит лёгкими» (оценочный корень «лёгк»
   совпадает с «лёгкими» — орган дыхания) — связь «дышит»
   рождается, ОБА факта пишутся «из разговора»;
2. ВОССТАНОВЛЕНИЕ ЖИВО: вопросы после уроков («акула дышит чем»,
   «чем дышит кит») отвечаются ЗНАНИЕМ, причина — «связь»;
3. НАСТОЯЩЕЕ МНЕНИЕ НЕ ТРОНУТО: «кофе вкусный» — по-прежнему
   мнение (словарь оценок честен; ворота открываются только
   структурным свидетельством);
4. МНЕНИЕ НЕ ПИШЕТСЯ ПОД СВИДЕТЕЛЬСТВОМ: «кит дышит лёгкими»
   НЕ становится мнением о предмете «кит дышит» (склад views
   чист);
5. ОДНА ФРАЗА — НЕ СВИДЕТЕЛЬСТВО: «кот ест рыбу» без пары
   остаётся кандидатом, НЕ мнением и НЕ фактом;
6. ДУБЛЬ ФРАЗЫ — НЕ СВИДЕТЕЛЬСТВО: повтор той же фразы —
   не доказательство повтора структуры (прежняя честность);
7. «?»-РАССПРОЗ — НЕ СВИДЕТЕЛЬСТВО: «лиса охотится днём?»
   не рождает связь и не пишет факт (расспрос — не рассказ);
8. «НЕ»-ОТРИЦАНИЕ — НЕ СВИДЕТЕЛЬСТВО: связи из «не»-фраз
   не рождаются вовсе (отрицание — свой путь relatenegate);
9. ПРЕДИКАТ ЧИСТ: witness ничего не пишет (связи и кандидаты
   не тронуты) — запись остаётся в heard (одно место);
10. ТРЕТЬЯ ФРАЗА — СРАЗУ: разбор известной связью (parse_known)
    и задний счёт живут как до этапа;
11. ПЕРЕЗАПУСК ПЕРЕЖИВАЕТСЯ: склад (relationstore) честно
    сохраняется — выученная связь жива в следующей встрече
    (интеграционная проверка файла — изолированная папка);
12. ЭКВИВАЛЕНТНОСТЬ ПРЕЖНИХ ПУТЕЙ: установленный разбор
    «париж находится в франции» и урок зоны (этап 237) отвечают
    теми же текстами, что до этапа (проверки тех этапов живы).

Запуск: python tools/stage257_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, isolated_data_dir, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_pair_born() -> None:
    """1-4 + 9: пара рождает связь мимо мнения; предикат чист."""
    from agi.core import relationwitness

    state = _fresh()
    _say("акула это рыба", state)
    first = _say("акула дышит жабрами", state)
    expect("257-кандидат: первая фраза пары — кандидат (не мнение)",
           "мнение" not in first.lower())
    expect("257-кандидат: первая фраза — не факт (связи ещё нет)",
           state.memory.get_fact("акула дышит жабрами") is None)
    second = _say("кит дышит лёгкими", state)
    expect("257-рождение: вторая фраза пары — связь, не мнение",
           "связь" in second.lower() and "мнение" not in second.lower())
    expect("257-рождение: связь «дышит» выучена",
           ("дышит",) in state.relations.list_relations())
    expect("257-рождение: оба факта написаны",
           state.memory.get_fact("акула дышит жабрами") == "жабрами"
           and state.memory.get_fact("кит дышит лёгкими") == "лёгкими")
    expect("257-рождение: кандидаты склада пусты",
           state.relations.candidates() == [])
    # Восстановление: вопросы после уроков — знанием.
    answer = _say("акула дышит чем", state)
    expect("257-восстановление: вопрос отвечает знанием",
           "дышит" in answer and "«жабрами»" in answer)
    answer = _say("чем дышит кит", state)
    expect("257-восстановление: обратный порядок тоже знанием",
           "«лёгкими»" in answer)
    # Мнение не писалось под свидетельством.
    expect("257-мнение: «кит дышит» не стало предметом мнения",
           state.views.items("кит дышит") == [])
    # Настоящее мнение честно живёт.
    view = _say("кофе вкусный", state)
    expect("257-мнение: «кофе вкусный» — по-прежнему мнение",
           "мнение" in view.lower() and bool(state.views.items("кофе")))
    # Предикат чист: свидетельство не трогает склад.
    probe = _fresh()
    _say("сова охотится ночью", probe)
    before_relations = list(probe.relations.list_relations())
    before_candidates = probe.relations.candidates()
    evidence = relationwitness.witness("лиса охотится днём".split(), probe)
    expect("257-предикат: свидетельство найдено",
           evidence is not None and evidence[0] == "лиса"
           and evidence[1] == "днём"
           and evidence[2] == "сова" and evidence[3] == "ночью")
    expect("257-предикат: склад не тронут (связи те же)",
           probe.relations.list_relations() == before_relations)
    expect("257-предикат: кандидаты не тронуты",
           probe.relations.candidates() == before_candidates)


def check_no_witness_cases() -> None:
    """5-8: одна фраза, дубль, расспрос и отрицание — не ворота."""
    state = _fresh()
    _say("акула это рыба", state)
    solo = _say("кот ест рыбу", state)
    expect("257-одиночка: без пары — кандидат, не мнение",
           "мнение" not in solo.lower()
           and "кот ест рыбу" in state.relations.candidates())
    again = _say("кот ест рыбу", state)
    expect("257-дубль: повтор фразы — не свидетельство",
           "кот ест рыбу" in state.relations.candidates()
           and state.memory.get_fact("кот ест рыбу") is None)
    _say("сова охотится ночью", state)
    asked = _say("лиса охотится днём?", state)
    expect("257-расспрос: «?» не рождает связь и не пишет факт",
           state.memory.get_fact("лиса охотится днём") is None
           and ("охотится",) not in state.relations.list_relations())
    _say("кит ест рыбу", state)
    _say("пингвин не ест рыбу", state)
    expect("257-отрицание: связи из «не» не рождаются вовсе",
           all("не" not in " ".join(rel)
               for rel in state.relations.list_relations()))


def check_third_phrase() -> None:
    """10: третья фраза той же структуры разбирается сразу."""
    state = _fresh()
    _say("акула дышит жабрами", state)
    _say("кит дышит лёгкими", state)
    third = _say("тунец дышит жабрами", state)
    expect("257-третья: разбирается известной связью сразу",
           "запомнил" in third.lower()
           and state.memory.get_fact("тунец дышит жабрами") == "жабрами")
    fourth = _say("сова дышит лёгкими", state)
    expect("257-установленная: «лёгкими» при выученной «дышит» — "
           "связью, не мнением",
           "запомнил" in fourth.lower()
           and state.memory.get_fact("сова дышит лёгкими") == "лёгкими"
           and state.views.items("сова дышит") == [])


def check_persist() -> None:
    """11: склад переживает перезапуск (интеграционная, файл)."""
    import shutil

    from agi.core import relationlisten, relationstore, relationwitness
    from agi.core.state import AppState

    folder = isolated_data_dir()
    try:
        first = AppState()
        _say("акула дышит жабрами", first)
        _say("кит дышит лёгкими", first)
        expect("257-файл: связь выучена при жизни",
               ("дышит",) in first.relations.list_relations())
        second = AppState()
        expect("257-перезапуск: связь пережила рестарт файлом",
               ("дышит",) in second.relations.list_relations())
        expect("257-переэкспорт: константы живут у склада",
               relationlisten.MIN_REPEAT == relationstore.MIN_REPEAT
               and relationlisten.Relations is relationstore.Relations)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_equivalence() -> None:
    """12: прежние пути отвечают теми же текстами."""
    state = _fresh()
    first = _say("париж находится в франции", state)
    second = _say("москва находится в россии", state)
    expect("257-эквивалентность: рождение повтора живо (этап 177)",
           "находится" in second
           and "связь" in second.lower())
    # Установленная связь разбирает третью фразу сразу.
    third = _say("лондон находится в британии", state)
    expect("257-эквивалентность: установленная связь — сразу фактом",
           "запомнил" in third.lower()
           and state.memory.get_fact("лондон находится в британии")
           == "британии")
    zone = _fresh()
    _say("акула дышит чем", zone)
    lesson = _say("акула дышит жабрами", zone)
    expect("257-эквивалентность: урок зоны жив (этап 237)",
           "урок" in lesson.lower())
    repeat = _say("акула дышит чем", zone)
    expect("257-эквивалентность: повтор вопроса — знанием",
           "«жабрами»" in repeat)


def run_all() -> None:
    """Все проверки этапа 257 (живые обороты, ОЗУ-состояние)."""
    check_pair_born()
    check_no_witness_cases()
    check_third_phrase()
    check_persist()
    check_equivalence()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage257_check: все проверки пройдены")
