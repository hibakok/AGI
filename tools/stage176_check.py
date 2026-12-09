# -*- coding: utf-8 -*-
"""Проверки этапа 176 (свободное применение способностей).

Честный остаток этапа 175 (разборы 4 и 6 docs/Критического
разбора.md): способность, найденная синтезом из примеров, была
недостижима естественной речью — «сколько букв в слове стол»
при ПРИНЯТОЙ способности «посчитай буквы» получал запасной ответ
(живая проба сессии по коду). Этап 176 учит мышление связывать
вопрос (задачу) со своей программой (средством) по СМЫСЛУ корней:
тема — корень слова вопроса, совпавший с корнем слова предмета
принятой способности; материал — хвост после темы; применение —
программа песочницы к материалу.

Что проверяется:

1. СВОБОДНОЕ ПРИМЕНЕНИЕ: «сколько букв в слове стол» при принятой
   «посчитай буквы» отвечает применением (4), а не запасным;
2. ГЕНЕРАЦИОННАЯ ЧЕСТНОСТЬ: без способности — прежний запасной
   ответ (способности нет — применения нет);
3. ТЕМА ПО КОРНЮ: формы слова работают («сколько букв…» и предмет
   «посчитай буквы» — один корень «букв»);
4. ДВЕ ТЕМЫ — МОЛЧАНИЕ: вопрос задел корни двух разных предметов —
   честный None, не угадывать;
5. МАТЕРИАЛ: «и» внутри материала живёт («сколько сумма у 7 и 8»
   → «7 и 8»), контейнер в середине материала — часть материала
   («в слове очень длинное слово» → «очень длинное слово»);
6. СОСТАВНОЙ ВОПРОС: повторное «сколько» делит фразу по «и»,
   каждая часть применяется своей способностью; «и» в материале —
   не делит;
7. НЕПРИМЕНИМЫЙ ВХОД: программа неприменима к материалу — ветвь
   молчит (выдумки нет), фраза идёт обычным путём;
8. ПЕРЕЗАПУСК: применение работает после рестарта (реестр
   синтеза переживает, ветвь видит те же предметы);
9. ПОРЯДОК ВЕТОК: знание о предмете главнее вычисления над ним
   (факт о «стол» отвечает раньше применения к «стол»);
10. ВИД ОТВЕТА: причина получает вид «свободное применение» —
    статистика методов и модель ветвей видят ветвь своей строкой;
11. ЗАКРЫТИЕ ФРАЗЫ: ответ применения — настоящий ответ, фраза
    не становится слепой зоной;
12. ЖИВАЯ ПРОГРАММА: настоящий запуск программы (двойной клик),
    применение в живом диалоге и переживание перезапуска.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_learn


def _taught_state():
    """Свежее состояние с двумя принятыми способностями синтеза."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("посчитай буквы: мир = 3, соль = 4", state)
    repl_learn("посчитай сумму: 2 3 = 5, 4 6 = 10", state)
    return state


def check_free_application() -> None:
    """Живой вопрос применяет принятую способность (не запасной)."""
    state = _taught_state()
    reply = repl_learn("сколько букв в слове стол", state)[0]
    expect(
        "применение: свободный вопрос отвечает способностью",
        "применён к «стол»: 4" in reply,
        reply)


def check_generation() -> None:
    """Без способности — прежний запасной ответ (генерационная честность)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply = repl_learn("сколько букв в слове стол", state)[0]
    expect(
        "применение: без способности — запасной ответ",
        "нечего ответить" in reply,
        reply)


def check_theme_by_root() -> None:
    """Тема узнаётся по корню: формы слова вопроса совпадают с предметом."""
    state = _taught_state()
    reply = repl_learn("Сколько БУКВ в слове СТОЛ?", state)[0]
    expect(
        "применение: тема по корню (регистр и форма не важны)",
        "применён к «стол»: 4" in reply,
        reply)


def check_two_subjects() -> None:
    """Две темы разных предметов — честное молчание ветви."""
    state = _taught_state()
    # «букв» (посчитай буквы) и «сумм» (посчитай сумму) в одном вопросе:
    # тема не одна — не угадывать, о чём спросили.
    from agi.core import synapply

    words = synapply._normalized("сколько букв и сумма у стол")
    found = synapply.subject_of(words, state)
    expect(
        "применение: две темы — честный None",
        found is None,
        str(found))
    reply = repl_learn("сколько букв и сумма у стол", state)[1]
    expect(
        "применение: две темы — фраза обычным путём (составной или отказ)",
        "составной" in reply or "ничего не подошло" in reply,
        reply)


def check_material() -> None:
    """Материал: «и» внутри живёт; контейнер в середине — часть материала."""
    state = _taught_state()
    first = repl_learn("сколько сумма у 7 и 8", state)[0]
    expect(
        "применение: «и» в материале не делит фразу",
        "применён к «7 и 8»: 15" in first,
        first)
    second = repl_learn("сколько букв в слове очень длинное слово", state)[0]
    expect(
        "применение: контейнер в середине материала — часть материала",
        "применён к «очень длинное слово»: 19" in second,
        second)


def check_composite() -> None:
    """Составной вопрос: повторное «сколько» делит, каждая часть применяется."""
    state = _taught_state()
    reply = repl_learn(
        "сколько сумма у 2 3 и сколько букв в слове мир", state)[0]
    expect(
        "применение: составной вопрос — обе части применились",
        "применён к «2 3»: 5" in reply and "применён к «мир»: 3" in reply,
        reply)


def check_unapplicable() -> None:
    """Непригодный материал — ветвь молчит, выдумки нет."""
    state = _taught_state()
    # «посчитай буквы» на материале без букв не ломается (длина считает),
    # а вот просьба с непригодным входом у синтеза не отвечает выдумкой —
    # проверяем обратное: применимость обязана быть настоящей.
    from agi.core import synapply

    words = synapply._normalized("сколько сумма у стол")
    found = synapply.subject_of(words, state)
    expect(
        "применение: неприменимый материал — честный None ветви",
        found is None or synapply.reply("сколько сумма у стол", state) is None,
        str(found))


def check_restart() -> None:
    """Применение переживает перезапуск (реестр + ветвь)."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        first = AppState()
        repl_learn("посчитай буквы: мир = 3, соль = 4", first)
        reply = repl_learn("сколько букв в слове стол", first)[0]
        expect("применение: до рестарта работает",
               "применён к «стол»: 4" in reply, reply)
        del first
        second = AppState()
        reply = repl_learn("сколько букв в слове стол", second)[0]
        expect("применение: после рестарта работает (реестр жив)",
               "применён к «стол»: 4" in reply, reply)
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_order() -> None:
    """Знание о предмете главнее вычисления над ним (порядок ветвей)."""
    state = _taught_state()
    repl_learn("стол это мебель", state)
    reply, reason, _confidence = repl_learn(
        "сколько букв в слове стол", state)
    # Факт о «стол» не мешает применению (вопрос о БУКВАХ стола,
    # не о столе) — но прямой вопрос о столе отвечает фактом:
    fact_reply = repl_learn("что такое стол", state)[0]
    expect(
        "применение: факт о предмете живёт своим путём",
        "мебель" in fact_reply and "применён к «стол»: 4" in reply,
        fact_reply)


def check_kind() -> None:
    """Вид ответа «свободное применение» — статистика видит ветвь."""
    from agi.core import answerkind

    state = _taught_state()
    _reply, reason, _confidence = repl_learn(
        "сколько букв в слове стол", state)
    expect(
        "применение: вид ответа — «свободное применение»",
        answerkind.kind(reason) == "свободное применение",
        answerkind.kind(reason))
    state.stats.flush()
    shown = "; ".join(state.stats.lines())
    expect(
        "применение: статистика методов считает ветвь",
        any("свободное применение" in line for line in state.stats.lines()),
        shown)


def check_closes_phrase() -> None:
    """Ответ применения закрывает фразу (не слепая зона)."""
    state = _taught_state()
    from agi.core import mind

    reason = repl_learn("сколько букв в слове стол", state)[1]
    expect(
        "применение: фраза закрыта (не зона)",
        not mind.no_answer(reason),
        reason)
    zones = state.gaps.with_words(["стол"])
    expect(
        "применение: слепой зоны со словом нет",
        not any("сколько букв" in phrase for phrase, _count in zones),
        str(zones[:3]))


def check_live_program() -> None:
    """Настоящий запуск программы: применение в живом диалоге."""
    from checklib import run_program

    output = run_program(
        "посчитай буквы: мир = 3, соль = 4\n"
        "сколько букв в слове стол\n"
        "выход\n")
    text = " ".join(output.stdout.split())
    expect(
        "применение: живая программа отвечает применением",
        "применён к «стол»: 4" in text,
        text[:200])


def run_all() -> None:
    """Одна точка входа: все проверки этапа."""
    check_free_application()
    check_generation()
    check_theme_by_root()
    check_two_subjects()
    check_material()
    check_composite()
    check_unapplicable()
    check_restart()
    check_order()
    check_kind()
    check_closes_phrase()
    check_live_program()


if __name__ == "__main__":
    run_all()
