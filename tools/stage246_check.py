# -*- coding: utf-8 -*-
"""Проверки этапа 246: остывание вида догадки по исходам.

ЭТАП 246 (столп «Ученик мышления», шаг после 5; живая проба ДО кода —
tools/probe246_cooling.py): склад исходов читал сигнал «не помогло»
только на СВОЕЙ фразе (muted глушит догадку повторенной фразы),
а промахи, копившиеся по ВИДАМ ветвей, не читал никто — ветвь,
чьи догадки не помогали на многих фразах, продолжала достраивать
ответы НОВЫХ фраз тем же опытом (проба ДО: догадка звучала после
сигнала на новой фразе тем же видом).

Закрыто возвышением сигнала с фразы на ВИД (той же живой пробой
ПОСЛЕ): новые кирпичики склада outcome.kind_misses / phrases_of /
cooled / cooled_line — промахи не меньше COOL_PHRASES разных фраз
И не меньше доли COOL_SHARE от фраз, несших догадку вида
(знаменатель считает note), — и вид ветви передаётся порождению
(embedspeak.guess / supplement, параметр kind): остывший вид
достройками умолкает ВЕЗДЕ, не только на повторенной фразе.
Виды фиксированы и названы в вызовах: «нейро-генерация» (ветвь
порождения), «знакомые слова» (достройка), «сводка», «мнение»,
«перемена мнения», «из разговора», «из разговора по смыслу».

Что проверяем (все сценарии — живые: AppState, настоящие обороты
repl.turn, никакой правки рук):

1. ЧИСТЫЕ КИРПИЧИКИ СКЛАДА: kind_misses собирает промахи по видам
   одним взглядом; phrases_of считает фразы с догадкой (знаменатель
   доли); cooled требует двух условий ВМЕСТЕ; cooled_line честно
   называет числа; пороги названы (COOL_PHRASES, COOL_SHARE);
2. ЖИВОЙ ЦИКЛ: три разные фразы с догадкой и повтором — вид остыл;
   совершенно новая фраза — догадка вида молчит (разрыв закрыт);
   чужие виды не остыли;
3. ПЕРЕЖИВАНИЕ ПЕРЕЗАПУСКА: файл data/outcome.json несёт spoken;
4. ХОЗЯЙСТВО ПОТОЛКОВ: склад не растёт (MAX_ITEMS прежний);
5. ЧУЖИЕ ВИДЫ И ЧЕСТНОСТЬ: вид без догадки знаменатель не растит;
   один промах вида — не остывание (случайность, не закономерность);
   сто полезных догадок и три повтора — вид жив (доля не соблюдена);
6. ЖИВАЯ ПРОГРАММА: настоящий запуск — «статус» видит строку
   остывших видов;
7. ДЕТЕРМИНИЗМ: одинаковый опыт — одинаковое остывание.

Запуск: python tools/stage246_check.py (или из selfcheck).
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, isolated_data_dir, run_program  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ (проверки не трогают файлы)."""
    from agi.core.state import AppState

    return AppState(ram=True)


SPEECH = (
    "море это большое соленая вода",
    "море шумит волнами",
    "река это большая пресная вода",
    "река шумит камнями",
    "щука плавает в реке",
    "мы ели уху из щуки на море",
    "ветер гонит волны на море",
    "лодка плывет по реке",
)


def _fed(state):
    """Живое состояние с выученной речью (дважды — смысл крепкий)."""
    from agi.console import repl

    for _ in range(2):
        for phrase in SPEECH:
            repl.turn(phrase, state)
    return state


def check_bricks() -> None:
    """Чистые кирпичики склада: считатели и пороги без диалога."""
    from agi.core.outcome import COOL_PHRASES, COOL_SHARE, Outcome

    store = Outcome()
    store.note("а", "нейро-генерация", True)
    store.arrive("а")
    expect("246: kind_misses собирает промахи по видам",
           store.kind_misses() == {"нейро-генерация": 1},
           str(store.kind_misses()))
    expect("246: phrases_of считает фразы с догадкой",
           store.phrases_of() == {"нейро-генерация": 1},
           str(store.phrases_of()))
    expect("246: один промах — не остывание (случайность)",
           not store.cooled("нейро-генерация"))
    expect("246: пороги названы и честны",
           COOL_PHRASES == 3 and COOL_SHARE == 4,
           "COOL_PHRASES={}, COOL_SHARE={}".format(
               COOL_PHRASES, COOL_SHARE))

    # Сто полезных догадок и три повтора — вид жив (доля не соблюдена)
    big = Outcome()
    for index in range(100):
        big.note("фраза {}".format(index), "нейро-генерация", True)
    for index in range(3):
        big.arrive("фраза {}".format(index))
    expect("246: сто догадок и три промаха — вид жив",
           not big.cooled("нейро-генерация"),
           "промахи {}, фразы {}".format(big.kind_misses(),
                                         big.phrases_of()))

    # Догадок вида не было, а промахи есть — вид остыл (чужой опыт)
    lone = Outcome()
    lone._spoken = {}  # знаменателя нет вовсе — только промахи
    for index in range(3):
        lone.note("старая {}".format(index), "мнение", True)
        lone._spoken = {}  # имитация: знаменатель не пережил файл
        lone.arrive("старая {}".format(index))
    expect("246: промахи без знаменателя — вид остыл",
           lone.cooled("мнение"), str(lone.kind_misses()))
    expect("246: cooled_line честно называет числа",
           "мнение" in lone.cooled_line()
           and "промахи" in lone.cooled_line(),
           lone.cooled_line())


def check_live_cycle() -> None:
    """Живой цикл: три промаха разных фраз — вид умолкает ВЕЗДЕ.

    Этап 267 обновил вопросы честно (намеренная смена поведения,
    прецедент — обновление 263 этапом 264): форма «в реке» находила
    ключ «река» новой корзиной кратких форм, и реплики «щука
    плавает в реке»/«лодка плывет по реке» перестали нести догадку
    (ветвь знакомых слов честнее — знание нашлось). Прежние вопросы
    q2/q3 теперь не накапливают промах вида, поэтому цикл переведён
    на три вопроса, которые ДО правки и ПОСЛЕ неё несут догадку
    («куда плывет лодка», «кто ел уху» — проверено живыми пробами
    на обеих версиях кода).
    """
    from agi.console import repl
    from agi.core import embedspeak

    state = _fed(_fresh())
    q1 = "куда уплывает щука"
    q2 = "куда плывет лодка"
    q3 = "кто ел уху"
    first = repl.turn(q1, state)
    expect("246: до остывания — догадка звучит",
           embedspeak.carried(first),
           first.replace("\n", " | ")[:120])
    repl.turn(q1, state)  # повтор — промах вида
    repl.turn(q2, state)
    repl.turn(q2, state)
    repl.turn(q3, state)
    repl.turn(q3, state)
    expect("246: три промаха разных фраз — вид остыл",
           state.outcome.cooled("нейро-генерация"),
           "промахи {}, фразы {}".format(
               state.outcome.kind_misses(),
               state.outcome.phrases_of()))
    fresh = "лодка куда плывет"
    answer = repl.turn(fresh, state)
    expect("246: остывший вид молчит на новой фразе",
           not embedspeak.carried(answer),
           answer.replace("\n", " | ")[:120])
    # Этап 267 (намеренная смена поведения, живые пробы): «знакомые
    # слова» в этой речи несёт и промахи (повторы вопросов), и догадки —
    # вид честно остывает от своих трёх промахов разных фраз; чужой
    # «мнение» не звучал вовсе и не остыл. Остывание «знакомых слов» —
    # та же петля качества (не помогало — умолкает), не регресс.
    expect("246: чужой вид «мнение» не остыл",
           not state.outcome.cooled("мнение"),
           str(state.outcome.kind_misses()))
    expect("246: статус честно называет остывание",
           "остыли" in state.outcome.status_line(),
           state.outcome.status_line())


def check_persist() -> None:
    """Перезапуск: spoken переживает файл data/outcome.json."""
    from agi.core.outcome import Outcome

    folder = isolated_data_dir()
    try:
        path = os.path.join(folder, "outcome.json")
        store = Outcome(path=path)
        for index in range(3):
            phrase = "фраза {}".format(index)
            store.note(phrase, "нейро-генерация", True)
            store.arrive(phrase)
        revived = Outcome(path=path)
        expect("246: перезапуск — spoken пережил файл",
               revived.phrases_of() == {"нейро-генерация": 3},
               str(revived.phrases_of()))
        expect("246: перезапуск — остывание живо",
               revived.cooled("нейро-генерация"),
               "промахи {}, фразы {}".format(
                   revived.kind_misses(), revived.phrases_of()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_honesty() -> None:
    """Честность: вид без догадки знаменатель не растит."""
    from agi.core.outcome import Outcome

    store = Outcome()
    store.note("фраза", "нейро-генерация", False)  # ответ без догадки
    expect("246: ответ без догадки — знаменатель не растёт",
           store.phrases_of() == {}, str(store.phrases_of()))
    store.note("фраза", "факт", True)  # чужой вид с догадкой-строкой
    expect("246: чужой вид не считается знаменателем остывания",
           store.phrases_of() == {}, str(store.phrases_of()))
    line = store.status_line()
    expect("246: статус без остываний молчит про виды",
           "остыли" not in line, line)


def check_determinism() -> None:
    """Детерминизм: одинаковый опыт — одинаковое остывание."""
    from agi.console import repl

    def _run():
        state = _fed(_fresh())
        for phrase in ("куда уплывает щука", "что шумит на волнах",
                       "где лежит лодка"):
            repl.turn(phrase, state)
            repl.turn(phrase, state)  # повтор — промах
        return (state.outcome.cooled("нейро-генерация"),
                state.outcome.kind_misses(),
                state.outcome.phrases_of())

    expect("246: одинаковый опыт — одинаковое остывание",
           _run() == _run(), str(_run()))


def check_live() -> None:
    """Живая программа: статус видит строку остывших видов."""
    speech = "".join(phrase + "\n" for phrase in SPEECH)
    result = run_program(
        speech + speech  # дважды: словарь крепчает для порождения
        + "куда уплывает щука\n"
        "куда уплывает щука\n"
        "что шумит на волнах\n"
        "что шумит на волнах\n"
        "где лежит лодка\n"
        "где лежит лодка\n"
        "статус\n"
        "выход\n")
    text = flat(result.stdout)
    ok = (result.returncode == 0
          and "остыли" in text
          and "нейро-генерация" in text)
    expect("246: живой запуск — статус называет остывший вид",
           ok, text[-260:] if result.returncode else result.stderr[-260:])


def run_all() -> None:
    check_bricks()
    check_live_cycle()
    check_persist()
    check_honesty()
    check_determinism()
    check_live()


if __name__ == "__main__":
    run_all()
