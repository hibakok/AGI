# -*- coding: utf-8 -*-
"""Проверки этапа 155 (выслушивание определений по смыслу).

Перевод ГЛАВНОЙ ветви обучения на смысл (продолжение столпа «Единое
семантическое пространство»): выслушивание определений (stated, R5)
слышало только фразы со связью «это»/«=»/«—» — «берлин столица
германии» (без связи) не выучивалась вовсе. Теперь опыт сам показывает
роли слов («столица» видела роль значения в «москва это столица
россии»), и фраза без связи понимается по смыслу: догадка слабее
связи («понял по смыслу — вывод, не факт», уверенность «не уверен»),
двусмысленность не угадывается, мнение остаётся мнением.

Правки этапа: agi/core/meaninglisten.py — новый модуль (склад ролей
role_counts по версии памяти, разбор guessed); agi/core/stated.py —
выслушивание пробует смысл после мнений (opinion.heard), _guess_reply
вписывает догадку видом «из разговора» с честной пометкой; identity —
версия 0.149.0; skills — умение расширено.

Что проверяется:

1. КИРПИЧИК: без опыта ролей — None; с опытом («москва это столица
   россии», «париж это столица франции») — «берлин столица германии»
   даёт («берлин», «столица германии»); двусмысленность (первое слово
   видело роль значения) — None; одно слово и длинная фраза — None;
   склад ролей пересобирается по версии памяти (новая тройка меняет
   разбор);
2. ЖИВОЙ ОБОРОТ: фраза без связи выучивается («Услышал…» нет —
   «Понял по смыслу»), знание отвечает («что такое берлин»), повтор
   подтверждается тем же текстом;
3. ЧЕСТНОСТЬ: без поддержки опыта — прежний запасной/ассоциативный
   ответ до буквы; мнение («кофе вкусный») не становится знанием;
   фраза со связью «это» разбирается прежним путём (связь главнее
   догадки); спор с готовым знанием называется сразу;
4. ЖИВАЯ ПРОГРАММА: двойной клик — догадка работает в живом диалоге,
   версия 0.149.0.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_turn


def _experience(state) -> None:
    """Опыт ролей: две столицы выучены связью «это»."""
    repl_turn("москва это столица россии", state)
    repl_turn("париж это столица франции", state)


def check_brick() -> None:
    """Кирпичик: роли из опыта, двусмысленность, потолки, пересбор."""
    from agi.core import meaninglisten
    from agi.core.state import AppState

    fresh = AppState(ram=True)
    expect("смысл выслушивания: без опыта ролей — None",
           meaninglisten.guessed("берлин столица германии", fresh) is None,
           "склад ролей пуст — догадке не на что опереться")
    _experience(fresh)
    got = meaninglisten.guessed("берлин столица германии", fresh)
    expect("смысл вылушивания: роли дают разбор",
           got == ("берлин", "столица германии"), str(got))
    # Двусмысленность: «столица» видела роль значения — не угадывать,
    # кто субъект во фразе «столица германии красива».
    expect("смысл выслушивания: двусмысленность — None",
           meaninglisten.guessed("столица германии красива", fresh) is None,
           "первое слово само видело роль значения")
    # Потолки: одно слово — не определение, длинная фраза — материал.
    expect("смысл выслушивания: одно слово — None",
           meaninglisten.guessed("берлин", fresh) is None)
    expect("смысл вылушивания: длинная фраза — None",
           meaninglisten.guessed("берлин столица германии город "
                                 "населения людей реки", fresh) is None,
           "длиннее MAX_WORDS — материал абзаца, не выслушивание")
    # Пересбор по версии памяти: новая тройка меняет склад ролей.
    before = meaninglisten.role_counts(fresh)
    repl_turn("гром это столица молнии", fresh)
    after = meaninglisten.role_counts(fresh)
    expect("смысл вылушивания: склад ролей живёт версией памяти",
           before is not after and after[0].get("гром") == 1,
           "новая тройка дала «гром» роль субъекта")


def check_live_turn() -> None:
    """Живой оборот: догадка выучивается, знание отвечает, повтор тот же."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _experience(state)
    answer = repl_turn("берлин столица германии", state)
    ok = "Понял по смыслу" in answer and "вывод, не факт" in answer
    ok = ok and state.last_confidence == "не уверен"
    ok = ok and state.last_reason.startswith("из разговора по смыслу")
    expect("смысл вылушивания: живой оборот — догадка честна", ok,
           "пометка, уверенность и причина названы")
    known = repl_turn("что такое берлин", state)
    expect("смысл вылушивания: выученное отвечает",
           "столица германии" in known, known)
    again = repl_turn("берлин столица германии", state)
    expect("смысл вылушивания: повтор — тот же текст",
           again == answer, "один текст на первое и повторное")


def check_honesty() -> None:
    """Честность: без поддержки прежний ответ; мнения и связи живы."""
    from agi.core.state import AppState

    # Без опыта ролей фраза без связи не выучивается.
    state = AppState(ram=True)
    repl_turn("зуквуф живёт в море", state)
    answer = repl_turn("слопс фуфло рядом", state)
    expect("смысл вылушивания: без поддержки — не знание",
           "Понял по смыслу" not in answer and
           state.memory.get_fact("слопс это фуфло рядом") is None,
           answer[:80])
    # Мнение остаётся мнением: оценочное слово не становится ролью.
    state2 = AppState(ram=True)
    _experience(state2)
    view = repl_turn("кофе вкусный", state2)
    expect("смысл вылушивания: мнение живо своим путём",
           "ваше мнение" in view and "вкусный" in view, view[:80])
    # Фраза со связью разбирается прежним путём (связь главнее догадки).
    state3 = AppState(ram=True)
    _experience(state3)
    linked = repl_turn("берлин это столица германии", state)
    expect("смысл вылушивания: связь главнее догадки",
           linked.startswith("Услышал и запомнил"), linked[:80])
    # Спор с готовым знанием называется сразу.
    state4 = AppState(ram=True)
    _experience(state4)
    repl_turn("берлин столица германии", state4)
    repl_turn("лондон это столица британии", state4)
    dispute = repl_turn("берлин столица британии", state4)
    expect("смысл вылушивания: спор назван",
           "спор" in dispute.lower() or "Мои факты спорят" in dispute,
           dispute[:120])


def check_live_program() -> None:
    """Живая программа: догадка работает двойным кликом."""
    from checklib import isolated_data_dir, run_program
    from agi.core import identity

    data = isolated_data_dir()
    try:
        run = run_program(
            "москва это столица россии\n"
            "париж это столица франции\n"
            "берлин столица германии\n"
            "что такое берлин\n"
            "выход\n")
        out = run.stdout
        ok = "Понял по смыслу" in out
        ok = ok and "вывод, не факт" in out
        ok = ok and "столица германии" in out
        ok = ok and identity.VERSION in out
        expect("смысл вылушивания: живая программа двойным кликом", ok,
               "догадка по смыслу в живом диалоге, версия {}".format(
                   identity.VERSION))
    finally:
        import shutil

        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 155 одним вызовом (для selfcheck)."""
    check_brick()
    check_live_turn()
    check_honesty()
    check_live_program()
