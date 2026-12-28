# -*- coding: utf-8 -*-
"""Замер ДО кода этапа 430: раны разомкнутого контура памяти поиска.

Сцена A (РАНА-1 МАРШРУТ): батарея, которую разбирает ТОЛЬКО кузница
(синтезный разбор synparse.parse её отверг — спрягаемый глагол в теле
предмета), идёт прямой дорогой forge.reply -> try_subject. Быстрый
путь памяти (этап 429) живёт ТОЛЬКО в synthesis.reply — на этой дороге
его НЕТ: повторная встреча той же батареи снова делает полный перебор
(время повтора ~= времени первой встречи, текста памяти нет).

Сцена B (РАНА-2 ОТПЕЧАТОК): отпечаток языка = (len(PRIMITIVES),
len(COMPOSITE)), но словарь опор COMPOSITE пуст ВНЕ поиска (привязки
bind/unbind живут только внутри find). Монтаж новой кузничной
способности (опоры языка растут) НЕ меняет отпечаток — молчания
остаются «валидными» и память отвечает отказом из файла на батарею,
которую ВЫРОСШИЙ язык уже мог бы найти: рост языка невидим памяти.

Сцена C (РАНА-3 ПОТРЕБИТЕЛЬ): молчания копятся (forge_memory.Store.
silences), но их НИКТО не потребляет — контур «язык растёт сам»
(шаг 5 фронта «генеральный синтез») не имеет исполнителя: рост
способностей не возвращает кузницу к старым молчаниям.

Запуск:  python tools/probe430_before.py   (замер ДО правки кода)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn


# Батарея, которую синтезный разбор отвергает (спрягаемый глагол
# «живут» в теле предмета — narrated), а разбор кузницы берёт:
# двоеточие, предмет <= 6 слов, две пары «вход = ответ».
FORGE_ONLY_TEACH = ("слова которые живут тут: кот = дома, "
                    "дом = крыша")
# Батарея кузницы, честно не ищущаяся (произвольные пары — ни одна
# композиция их не воспроизводит): её молчание — материал сцен B/C.
X_TEACH = ("перевёрнутые слова без коротких слитно: "
           "а кот дом = модток, и ты мы = ымыт, о сын = ныс, "
           "о кот мы = токым")
# Батарея, монтирующаяся кузницей (программа «слова -> длиннее 2»,
# 2 шага <= потолка): монтаж = рост языка опорой.
FLAT_TEACH = ("слова длиннее двух букв: "
              "кот дом сыр = кот дом, а кот банан = кот банан")


def _fresh():
    """Свежее ОЗУ-состояние (изолированная песочница)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живой оборот одной репликой."""
    return repl_turn(phrase, state)


def scene_a() -> None:
    """РАНА-1: прямой дорогой кузницы память не отвечает."""
    state = _fresh()
    first_start = time.perf_counter()
    first = _say(FORGE_ONLY_TEACH, state)
    first_time = time.perf_counter() - first_start
    second_start = time.perf_counter()
    second = _say(FORGE_ONLY_TEACH, state)
    second_time = time.perf_counter() - second_start
    memory_route = "не перебираю заново" in second
    print("СЦЕНА A (дорога одной кузницы):")
    print("  первая встреча: {:.3f} с, отказ: {}".format(
        first_time, first[:70].replace("\n", " ")))
    print("  повтор:         {:.3f} с, память: {}".format(
        second_time, memory_route))
    print("  ВЫВОД: повтор {} полный перебор {}; отношение {:_.2f}"
          .format("НЕ использует память —" if not memory_route
                  else "использует память —",
                  "время повтора {:.3f} с против первой {:.3f} с"
                  .format(second_time, first_time)
                  if not memory_route else "маршрут памяти жив",
                  second_time / max(first_time, 1e-9)))


def scene_b() -> None:
    """РАНА-2: монтаж опоры не слепит молчание (отпечаток глух)."""
    state = _fresh()
    _say(X_TEACH, state)  # молчание записано (отпечаток языка)
    _say(FLAT_TEACH, state)  # кузница смонтировала ОПОРУ — язык вырос
    from agi.core import forge_memory

    memory = forge_memory.load(state.sandbox)
    subject = X_TEACH.split(":")[0]
    entry = memory.get(subject, forge_grow.fingerprint(state.sandbox, state))
    third = _say(X_TEACH, state)
    print("СЦЕНА B (рост языка против отпечатка):")
    print("  монтаж опоры: {}".format(
        "способность принята" if "слова длиннее двух букв"
        in state.sandbox.subjects() else "НЕ смонтирована"))
    print("  молчание X после роста: {}".format(
        "живо (валидно)" if entry is not None
        else "слепло (не читается)"))
    print("  третий оборот X: {}".format(
        "память ОТВЕЧАЕТ отказом — рост невидим" if entry is not None
        else "поиск заново"))
    print("  ответ: {}".format(third[:80].replace("\n", " ")))


def scene_c() -> None:
    """РАНА-3: молчания копятся, потребителя нет."""
    state = _fresh()
    _say(X_TEACH, state)
    from agi.core import forge_memory

    memory = forge_memory.load(state.sandbox)
    silences = memory.silences()
    print("СЦЕНА C (потребитель молчаний):")
    print("  молчания копятся: {} (материал жив)".format(
        len(silences)))
    print("  потребитель: код молчаний никто не читает —"
          " рост языка не возвращает поиск к старым молчаниям;"
          "silences() зовётся только проверками")


def main() -> None:
    """Три сцены раны ДО правки кода."""
    print("ЗАМЕР ДО КОДА ЭТАПА 430 (раны контура памяти)")
    print("=" * 60)
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    print("=" * 60)
    print("ДИАГНОЗ: контур памяти разомкнут — быстрый путь живёт")
    print("только на синтезной дороге, отпечаток глух к опорам,")
    print("молчания без потребителя. Лечение — этап 430.")


if __name__ == "__main__":
    main()
