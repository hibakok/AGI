# -*- coding: utf-8 -*-
"""Проверки этапа 429 (память поиска кузницы).

КОРЕННЫЕ РАНЫ (измерены живой пробой ДО кода — tools/
probe429_before.py; диагностика по коду — tools/diag429_scene_c.py):

- РАНА-1 СКОРОСТЬ (сцены A/D): кузница не помнила ПОИСК — повторная
  встреча той же НЕ-ИЩУЩЕЙСЯ батареи (язык не менялся) перебирала
  все композиции заново (второй отказ — столько же, сколько первый:
  ~4.6 с на живом обороте против 0.03 с из памяти);
- РАНА-2 ДАННЫЕ (сцена B): молчания поиска нигде не копились —
  ни файла, ни счётчика встреч: контур «язык растёт сам» (шаг 5
  фронта «генеральный синтез», прямой материал R20) не имел
  материала «какая батарея сколько раз молчала и с чем»;
- РАНА-3 ГЛУХОТА БАТАРЕИ (сцена A, вскрыта трассировкой): фразы
  батарей с «и» ВНУТРИ ПРИМЕРА («…, и ты мы = ымыт, …») рвались
  составным вопросом (composite.split) на части ДО синтеза —
  учение умирало, не дойдя до кузницы (правило материала этапа
  129 защищало только глагольные головы);
- РАНА-4 ЖЁСТКИЕ ПРОБЫ (диагностика diag429): неприменимость шага
  к ПРОБЕ (обрезок «а» из «а кот»: фильтр «длиннее 1» пуст ->
  None) убивала программу целиком — честная батарея «слова длиннее
  одной буквы» не монтировалась (докстринг _probes «ими меряют
  РАСХОЖДЕНИЕ» и код разошлись).

ЛЕЧЕНИЕ (4 кирпичика): (1) forge_memory.py — реестр
data/forge_memory.json «предмет -> статус/спрос/материал/отпечаток»
(инвалидация по росту языка: len(PRIMITIVES)+len(COMPOSITE));
(2) быстрый путь памяти В synthesis.reply ДО дверей синтеза (шов
один; try_subject только записывает молчания и снимает при
монтаже/«уже есть»); (3) ворота батареи в composite.split:
двоеточие + « = » — форма учения, «и» внутри — материал (проверка
оригинала, normalize съедает признаки); (4) мягкие пробы в
_enumerate: None на пробе — наблюдаемое поведение, None на
примере — фатален прежним порядком.

Проверяется (живым оборотом repl_turn, ОЗУ-состояния; файловые —
в изолированной AGI_DATA):

1. РАНА-3: батарея с «и» в примере ДОХОДИТ до кузницы — честный
   отказ синтеза/кузницы звучит, не догадка;
2. РАНА-1: повтор той же батареи — из ПАМЯТИ: текст памяти
   («не перебираю заново», «Вы просили N раз»), время — доли
   секунды против секунд поиска;
3. РАНА-2: молчание копится (спрос 2 после двух встреч), материал
   записи жив (silences отдаёт предмет с примерами);
4. перезапуск (AGI_DATA): молчание переживает старт — файл
   forge_memory.json, второй оборот после рестарта — из памяти;
5. монтаж стирает молчание (предмет говорящий — записей нет);
6. «уже есть» при живой способности — молчания не несёт (clear);
7. рост языка: запись слепа при смене отпечатка (язык вырос —
   поиск заново, не по памяти);
8. «пара» из памяти: просьба той же пары с именами правд той
   встречи, счётчик встреч растёт;
9. РАНА-4: батарея «слова длиннее одной буквы» (обрезки в пробах)
   монтируется поиском — жёсткие пробы не душат честный фильтр;
10. ЗАЩИТА: монтаж «ок» прежним текстом (память не меняет успех);
11. ЗАЩИТА: составной вопрос жив (делится по «и» без
    двоеточия/равенства) — ворота батареи не рвут вопросы;
12. ЗАЩИТА: отказ синтеза прежним текстом при пустой памяти
    (первая встреча — побитово прежний ответ);
13. потолок кода: forge_memory.py — не больше 500 строк
    (гигиена методики).

Запускается:  python tools/selfcheck.py --stages 429
"""
from __future__ import annotations

import os
import shutil
import time

from checklib import expect, isolated_data_dir, repl_turn

from agi.core import forge_grow  # этап 430: живой отпечаток

X_TEACH = ("перевёрнутые слова без коротких слитно: "
           "а кот дом = модток, и ты мы = ымыт, о сын = ныс, "
           "о кот мы = токым")
FILTER_TEACH = ("слова длиннее одной буквы: а кот = кот, "
                "кот а дом = кот дом")
FLAT_TEACH = ("слова длиннее двух букв: "
              "кот дом сыр = кот дом, а кот банан = кот банан")
STARS_TEACH = "переведи на язык звёзд: краб = ряк, рыба = абры"


def _fresh():
    """Свежее ОЗУ-состояние (изолированная песочница)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живой оборот одной репликой (сокращение для читаемости)."""
    return repl_turn(phrase, state)


def check_battery_gate() -> None:
    """1: рана-3 — батарея с «и» в примере доходит до кузницы."""
    state = _fresh()
    answer = _say(X_TEACH, state)
    honest = ("перебрала композиции" in answer
              or "не нашла программу" in answer)
    expect("429-рана-3: батарея с «и» в примере дошла до поиска",
           honest and "догад" not in answer, answer[:90])


def check_memory_speed() -> None:
    """2: рана-1 — повтор из памяти: текст и секунды."""
    state = _fresh()
    _say(X_TEACH, state)
    start = time.perf_counter()
    second = _say(X_TEACH, state)
    spent = time.perf_counter() - start
    expect("429-рана-1: повтор — из памяти (текст)",
           "не перебираю заново" in second
           and "Вы просили это 2 раз" in second, second[:90])
    expect("429-рана-1: повтор — из памяти (время)",
           spent < 0.5, "{:.3f} с".format(spent))


def check_silences_data() -> None:
    """3: рана-2 — молчание копится: спрос и материал."""
    from agi.core import forge_memory

    state = _fresh()
    _say(X_TEACH, state)
    _say(X_TEACH, state)
    memory = forge_memory.load(state.sandbox)
    subject = X_TEACH.split(":")[0]
    entry = memory.get(subject, forge_grow.fingerprint(state.sandbox, state))
    expect("429-рана-2: молчание копится (спрос 2)",
           entry is not None and entry.get("asks") == 2,
           str(entry and entry.get("asks")))
    expect("429-рана-2: материал молчания жив (silences)",
           any(one == subject for one, _e in memory.silences())
           and bool(entry.get("examples")))


def check_restart() -> None:
    """4: перезапуск — молчание переживает старт (AGI_DATA)."""
    previous = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        from agi.core.state import AppState

        first = AppState()
        _say(X_TEACH, first)
        path = os.path.join(folder, "forge_memory.json")
        expect("429-перезапуск: файл памяти создан",
               os.path.exists(path))
        second = AppState()  # рестарт: новое состояние, тот же data
        start = time.perf_counter()
        answer = _say(X_TEACH, second)
        spent = time.perf_counter() - start
        expect("429-перезапуск: молчание из файла (текст памяти)",
               "не перебираю заново" in answer, answer[:80])
        expect("429-перезапуск: молчание из файла (время)",
               spent < 0.5, "{:.3f} с".format(spent))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if previous is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = previous


def check_mount_clears() -> None:
    """5+6: монтаж и «уже есть» стирают молчание."""
    from agi.core import forge_memory

    state = _fresh()
    _say(X_TEACH, state)  # молчание записано
    memory = forge_memory.load(state.sandbox)
    subject = X_TEACH.split(":")[0]
    # смонтируем способность руками (как нашедшую)
    from agi.core import forge, forge_make

    parsed = forge.parse(X_TEACH)
    program = (("слова", ()), ("длиннее", (1,)),
               ("перевёрнутые", ()), ("сортировка", ()), ("слитно", ()))
    made = state.sandbox.make(
        forge_make.build(subject, program, parsed[1]), state)
    expect("429-монтаж: способность смонтирована", made is not None)
    answer = _say(X_TEACH, state)  # «уже есть»
    entry = memory.get(subject, forge_grow.fingerprint(state.sandbox, state))
    expect("429-монтаж: «уже есть» отвечает",
           "уже есть" in answer, answer[:80])
    expect("429-монтаж: молчание стёрто",
           entry is None, str(entry))


def check_fingerprint_growth() -> None:
    """7: рост языка — запись слепа, поиск заново."""
    from agi.core import forge_memory

    state = _fresh()
    _say(X_TEACH, state)
    memory = forge_memory.load(state.sandbox)
    subject = X_TEACH.split(":")[0]
    grown = (99, 99)  # язык «вырос» (другой отпечаток)
    expect("429-рост языка: запись слепа (не читается)",
           memory.get(subject, grown) is None)


def check_pair_memory() -> None:
    """8: «пара» из памяти — имена правд той встречи.

    Материал спора выверен кодом ДО прогона (урок 421–422:
    «хвосты слов» — 5 живых правд на двух примерах, различитель
    честно просит пару; «произведение… или трёх» монтировалось
    бы — не спор).
    """
    from agi.core import forge_memory

    state = _fresh()
    pair_teach = "хвосты слов: а кот = кот, и ты = ты"
    first = _say(pair_teach, state)
    expect("429-пара: первая встреча просит пару",
           "подходят не одной моей догадке" in first, first[:90])
    second = _say(pair_teach, state)
    expect("429-пара: повтор из памяти (просьба пары)",
           "не перебираю заново" in second, second[:90])
    memory = forge_memory.load(state.sandbox)
    subject = pair_teach.split(":")[0]
    entry = memory.get(subject, forge_grow.fingerprint(state.sandbox, state))
    expect("429-пара: имена правд записаны",
           entry is not None and entry.get("truths"),
           str(entry and entry.get("truths"))[:80])


def check_soft_probes() -> None:
    """9: рана-4 — мягкие пробы: фильтр от обрезков монтируется.

    Живой оборот этой baterеи перехватывает синтез (граница-С:
    синтез главнее кузницы в порядке ветвей — его правда
    «сортировка» честна на его кирпичах), поэтому честность мягких
    проб мерится ПРЯМЫМ вызовом поиска кузницы (форма та же, что
    stage428_check.check_generator: поиск — орган кузницы).
    """
    from agi.core import forge_search

    # ЭТАП 431 (различитель судит все правды): «кот а дом = кот дом»
    # жила двойником «длиннее 1 -> сортировка -> обрат» (порядок
    # совпадал с обратным алфавитным); разведённый материал —
    # «ты мы дом» (сортировка меняет порядок) и «кот мы»
    # (не обратный алфавитный порядок) убивают двойника, живой
    # фильтр монтируется «ок» прежним смыслом.
    status, payload = forge_search.find(
        "слова длиннее одной буквы",
        [("а кот", "кот"), ("ты мы дом", "ты мы дом"),
         ("кот мы", "кот мы")])
    expect("429-рана-4: фильтр с обрезками в пробах ищется",
           status == "ок", str(status))
    if status != "ок":
        return
    expect("429-рана-4: программа — фильтр (слова -> длиннее 1)",
           "длиннее" in forge_search.describe(payload),
           forge_search.describe(payload))
    applied = forge_search.apply(payload, "о ты мы")
    from agi.core.forge_lang import to_text

    expect("429-рана-4: применение честно (о ты мы -> ты мы)",
           to_text(applied) == "ты мы", str(applied))


def check_flat_guard() -> None:
    """10: монтаж «ок» прежним текстом (память не трогает успех)."""
    state = _fresh()
    answer = _say(FLAT_TEACH, state)
    again = _say(FLAT_TEACH, state)
    expect("429-защита: монтаж прежний текст", "НАШЛА её сама поиском"
           in answer, answer[:90])
    expect("429-защита: повтор успеха — «уже есть»",
           "уже есть" in again, again[:90])


def check_question_guard() -> None:
    """11: составной вопрос жив — ворота батареи не рвут его."""
    state = _fresh()
    reply = _say("что такое москва и что такое париж", state)
    expect("429-защита: составной вопрос отвечает (не батарея)",
           "и" not in reply[:1] and bool(reply.strip()),
           reply[:60])
    from agi.core import composite

    parts = composite.split("что такое москва и что такое париж")
    expect("429-защита: деление составного вопроса живо",
           len(parts) == 2, str(len(parts)))


def check_refusal_guard() -> None:
    """12: первая встреча — прежний отказ (память пуста)."""
    state = _fresh()
    answer = _say(STARS_TEACH, state)
    expect("429-защита: отказ синтеза прежним текстом",
           "Я перебрала композиции своих кирпичей" in answer,
           answer[:80])


def check_module_size() -> None:
    """13: потолок кода — гигиена методики (файл <= 500)."""
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "agi" / "core" \
        / "forge_memory.py"
    lines = len(path.read_text(encoding="utf-8").splitlines())
    expect("429-гигиена: forge_memory.py <= 500 строк",
           lines <= 500, str(lines))


def run_all() -> None:
    """Все проверки этапа 429 (в порядке рана → лечение → защита)."""
    check_battery_gate()
    check_memory_speed()
    check_silences_data()
    check_restart()
    check_mount_clears()
    check_fingerprint_growth()
    check_pair_memory()
    check_soft_probes()
    check_flat_guard()
    check_question_guard()
    check_refusal_guard()
    check_module_size()
