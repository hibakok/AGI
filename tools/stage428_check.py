# -*- coding: utf-8 -*-
"""Проверки этапа 428 (развилочные программы языка кузницы).

КОРЕННАЯ РАНА (измерена живой пробой ДО кода — tools/
probe428_before.py): язык кузницы — только ПЛОСКИЕ конвейеры.
Предикатные батареи («числа равные: 1 1 = да») умирали запасным
отказом (ответ «да» не выводим композицией), развилочные
(«сумма или слитно: 1 2 = 3, кот дом = котдом») — честным отказом
поиска при живом, различённом материале: условного потока в цепочке
нет (потолок выразимости; прецедент — этап 164 синтеза).

ЛЕЧЕНИЕ: (1) ПРЕДИКАТЫ-ПРИМИТИВЫ (forge_lang: число_ли, слова_
равные, одно_слово — вопрос о входе как обычный шаг языка, плоский
поиск находит их композицией); (2) РАЗВИЛКА ЯЗЫКА (forge_program:
"если", судья, да-шаги, нет-шаги — единая дверь apply_program);
(3) ПОИСК РАЗВИЛОК (forge_branch: условия по ПОВЕДЕНИЮ на входах,
стороны — плоским поиском, гейт одиночной стороны MIN_SIDE=2
с первого дня — прецедент 413); (4) ГЕНЕРАТОР if/else (forge_make.
build_branch — настоящий Python: «слитно(перевёрнутые(слова(x)))
if одно_слово(x) else обрат(x)»); (5) РЕЕСТР обеих форм (forge.
remember/restore: развилка — to_json/from_json).

Шов: развилка ищется ПОСЛЕ провала плоского поиска (try_subject) —
плоские батареи прежние побитово (замер окна 426–427 зелёный).

Проверяется (живым оборотом repl_turn, ОЗУ-состояния; файловые —
в изолированной AGI_DATA):

1. РАНА А (предикатная): батарея монтируется поиском кузницы
   (примитив-вопрос), применение и свежие входы честны;
2. РАНА Б (развилочная): батарея «сумма или слитно» монтируется
   РАЗВИЛКОЙ, ответ называет условие и обе ветви;
3. применение развилки: числа — суммой, слова — слитно, свежий
   вход судится верно;
4. генератор: solve-строка — настоящий if/else Python; модуль
   развилки самодостаточен (STEPS-формой, roundtrip to_json/
   from_json равен оригиналу);
5. гейт одиночной стороны: материал одной стороной — «не нашлось»
   (развили не подгонка);
6. гейт тонкого материала — «мало» (та же валюта, что плоский);
7. гейт тождества: развилка, возвращающая вход — не работа;
8. гейты плоских батарей прежние (пара с именами, мало) — язык
   предикатов не сломал прежний поиск;
9. ЗАЩИТА: плоская батарея монтируется плоско (без развилки),
   побитово прежний ответ;
10. ЗАЩИТА: отказ синтеза прежним текстом (развилка не подменяет
    прежний отказ кузницы — шов 426 жив);
11. перезапуск (AGI_DATA): развилка переживает старт, реестр
    data/forge.json с формой "branch", применение живо;
12. скорость: поиск развилки — меньше трёх секунд (потолок
    назван: перебор условий × сторон).

Запускается:  python tools/selfcheck.py --stages 428
"""
from __future__ import annotations

import os
import shutil
import time

from checklib import expect, isolated_data_dir, repl_turn


def _fresh():
    """Свежее ОЗУ-состояние (изолированная песочница)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живой оборот одной репликой (сокращение для читаемости)."""
    return repl_turn(phrase, state)


PREDICATE_TEACH = ("числа равные: 1 1 = да, 2 2 = да, "
                   "1 2 = нет, 3 3 = да")
# ЭТАП 431 (различитель судит все правды; перегон за живым фактом):
# прежняя батарея (5 пар) была двусмысленной — сторона-да сходилась
# и суммой_цифр, монтаж шёл первой дешёвой правдой. Разведённый
# материал: «5 6 = 11» и «10 20 = 30» (убивают сумму_цифр и
# «уникальные»), «а = а» (однословный вход убивает «слитно ->
# фильтр»), «и ты мы = итымы» (третья нет-пара за MIN_SIDE).
BRANCH_TEACH = ("сумма или слитно: 1 2 = 3, 4 5 = 9, 5 6 = 11, "
                "10 20 = 30, кот дом = котдом, а б = аб, а = а, "
                "и ты мы = итымы, 2 7 = 9")
ONE_SIDE_TEACH = "переверни или слей: кот = ток, дом кот = модток, дом = мод"
FLAT_TEACH = "слова длиннее двух букв: кот дом сыр = кот дом, а кот банан = кот банан"
AMBIGUOUS_TEACH = "произведение чисел больше двух: 1 4 5 = 20, 2 5 6 = 30"
STARS_TEACH = "переведи на язык звёзд: краб = ряк, рыба = абры"
IDENTITY_TEACH = "эхо или себя: 1 = 1, 2 = 2"


def check_predicate_mount() -> None:
    """1: рана А — предикатная батарея монтируется кузницей."""
    state = _fresh()
    answer = _say(PREDICATE_TEACH, state)
    expect("428-рана А: предикатная батарея смонтирована кузницей",
           "НАШЛА её сама поиском на своём ОБЩЕМ языке" in answer
           and "слова_равные" in answer, answer[:140])


def check_predicate_apply() -> None:
    """1.2: применение предиката и свежие входы честны."""
    state = _fresh()
    _say(PREDICATE_TEACH, state)
    first = _say("числа равные: 7 7", state)
    second = _say("числа равные: 7 8", state)
    expect("428-предикат: равные числа — «да»", first == "да", first[:60])
    expect("428-предикат: неравные — «нет»", second == "нет",
           second[:60])


def check_branch_mount() -> None:
    """2: рана Б — развилочная батарея монтируется развилкой."""
    state = _fresh()
    answer = _say(BRANCH_TEACH, state)
    expect("428-рана Б: развилка смонтирована кузницей",
           "НАШЛА её сама поиском" in answer
           and "если" in answer and "иначе" in answer, answer[:140])


def check_branch_apply() -> None:
    """3: применение развилки — судится верно, обе стороны живы."""
    state = _fresh()
    _say(BRANCH_TEACH, state)
    numbers = _say("сумма или слитно: 3 4", state)
    words = _say("сумма или слитно: сыр ком", state)
    expect("428-развилка: числа — суммой", numbers == "7", numbers[:60])
    expect("428-развилка: слова — слитно", words == "сырком",
           words[:60])


def check_generator() -> None:
    """4: solve-строка — настоящий if/else; roundtrip формы."""
    from agi.core import forge_branch, forge_make

    status, branch = forge_branch.find(
        "сумма или слитно",
        [("1 2", "3"), ("4 5", "9"), ("5 6", "11"),
         ("10 20", "30"), ("кот дом", "котдом"), ("а б", "аб"),
         ("а", "а"), ("и ты мы", "итымы"), ("2 7", "9")])
    expect("428-генератор: развилка ищется", status == "ок", status)
    if status != "ок":
        return
    roundtrip = forge_branch.from_json(forge_branch.to_json(branch))
    expect("428-генератор: roundtrip формы равен оригиналу",
           roundtrip == branch, repr(roundtrip)[:80])
    expression = forge_make._branch_expression(branch)
    expect("428-генератор: выражение — настоящий if/else",
           " if " in expression and " else " in expression
           and "== 'да'" in expression, expression[:100])
    blueprint = forge_make.build_branch(
        "сумма или слитно", branch,
        [("1 2", "3"), ("4 5", "9"), ("5 6", "11")])
    expect("428-генератор: модуль несёт форму развилки",
           '"если"' in blueprint.code and "STEPS" in blueprint.code,
           blueprint.code[:80])


def check_one_side_gate() -> None:
    """5: гейт одиночной стороны — развили не подгонка (413)."""
    from agi.core import forge_branch

    status, _payload = forge_branch.find(
        "переверни или слей",
        [("кот", "ток"), ("дом кот", "модток"), ("дом", "мод")])
    expect("428-гейт: одна сторона — не нашлось",
           status == "не нашлось", status)


def check_thin_gate() -> None:
    """6: тонкий материал — «мало» (валюта плоского поиска)."""
    from agi.core import forge_branch

    status, _payload = forge_branch.find(
        "одна правда", [("8 3", "2"), ("12 5", "2")])
    expect("428-гейт: одна правда — материал тонок", status == "мало",
           status)


def check_identity_gate() -> None:
    """7: развилка-тождество — не работа (правило 412).

    Батарея «эхо или себя» не доходит до forge_branch.find напрямую
    (плоский поиск снимает тождественные батареи раньше — его
    правило); проверяем честность формы: развилка с пустыми ветвями
    на тождественных примерах отвергается самим поиском."""
    from agi.core import forge_branch

    status, _payload = forge_branch.find(
        "эхо или себя",
        [("дом", "дом"), ("кот", "кот"), ("1", "1"), ("а б", "а б")])
    expect("428-гейт: тождество — не работа", status != "ок", status)


def check_flat_gates_alive() -> None:
    """8: гейты плоских батарей прежние (пара, мало)."""
    from agi.core import forge_search

    # ЭТАП 429 (перегон за живым фактом, урок 424): прежняя батарея
    # монтируется «ок» (мягкие пробы сняли артефактный спор) —
    # честный спор после мягких проб: «хвосты слов», 5 правд.
    status, payload = forge_search.find(
        "хвосты слов", [("а кот", "кот"), ("и ты", "ты")])
    expect("428-плоско: различитель прежний (пара с числом)",
           status == "пара" and payload[0] >= 2,
           "{} {}".format(status, payload and payload[0]))


def check_flat_guard() -> None:
    """9: плоская батарея — плоско, побитово прежний ответ."""
    state = _fresh()
    answer = _say(FLAT_TEACH, state)
    expect("428-защита: плоская батарея — прежний монтаж",
           "НАШЛА её сама поиском на своём ОБЩЕМ языке" in answer
           and "если" not in answer, answer[:140])


def check_refusal_guard() -> None:
    """10: отказ кузницы прежним текстом (шов 426 жив)."""
    state = _fresh()
    answer = _say(STARS_TEACH, state)
    expect("428-защита: отказ прежним текстом синтеза",
           "Я перебрала композиции своих кирпичей" in answer,
           answer[:100])


def check_restart() -> None:
    """11: перезапуск — развилка переживает старт (AGI_DATA)."""
    previous = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        from agi.core.state import AppState

        first = AppState()
        _say(BRANCH_TEACH, first)
        import json
        from pathlib import Path

        registry = Path(folder) / "forge.json"
        expect("428-перезапуск: реестр с формой branch",
               registry.exists())
        data = json.loads(registry.read_text(encoding="utf-8"))
        entry = data.get("сумма или слитно", {})
        expect("428-перезапуск: запись — развилка",
               "branch" in entry and "steps" not in entry,
               str(entry)[:80])
        second = AppState()
        answer = _say("сумма или слитно: 8 2", second)
        expect("428-перезапуск: развилка жива после старта",
               answer == "10", answer[:60])
    finally:
        if previous is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = previous
        shutil.rmtree(folder, ignore_errors=True)


def check_speed() -> None:
    """12: поиск развилки — меньше трёх секунд (потолок назван)."""
    from agi.core import forge_branch

    started = time.time()
    forge_branch.find(
        "сумма или слитно",
        [("1 2", "3"), ("4 5", "9"), ("кот дом", "котдом"),
         ("а б", "аб"), ("2 7", "9")])
    spent = time.time() - started
    expect("428-скорость: поиск развилки меньше трёх секунд",
           spent < 3.0, "{:.3f} с".format(spent))


CHECKS = [check_predicate_mount, check_predicate_apply,
          check_branch_mount, check_branch_apply, check_generator,
          check_one_side_gate, check_thin_gate, check_identity_gate,
          check_flat_gates_alive, check_flat_guard,
          check_refusal_guard, check_restart, check_speed]


def run_all() -> None:
    """Все проверки этапа 428 (одним вызовом — окно контроля)."""
    check_predicate_mount()
    check_predicate_apply()
    check_branch_mount()
    check_branch_apply()
    check_generator()
    check_one_side_gate()
    check_thin_gate()
    check_identity_gate()
    check_flat_gates_alive()
    check_flat_guard()
    check_refusal_guard()
    check_restart()
    check_speed()


if __name__ == "__main__":
    # Прямой запуск (точка входа сломана с этапа 428: импортировался
    # несуществующий checklib.run_stage — окно жило только внутри
    # selfcheck, где модуль импортируется без __main__; лечение
    # этапа 449 — тот же шаблон входа, что у stage438_check).
    run_all()
    import checklib

    print("Итог этапа 428: {}/{} пройдено".format(
        len(checklib.PASS), len(checklib.PASS) + len(checklib.FAIL)))
