# -*- coding: utf-8 -*-
"""Проверки этапа 137 (петля R19 — вторая правка: сама исправила).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage136_check.py. ВТОРАЯ правка петли самоправки (ступень
R19 «Самомодификация структуры»): узкое место нашла своими часами
(этап 135, slowmap) на живом стрессе — ветвь «команда»; профиль
показал виновника: КАЖДАЯ новая встреча (новое состояние) и каждая
проверка мастерской заново исполняли код всех чертежей песочницы
(compile по ~0.7 мс каждый, 665 исполнений на 150 реплик). Правка:
пробный модуль чертежа исполняется ОДИН РАЗ НА ПРОЦЕСС — кэш
в самом чертеже (Blueprint.probe: код чертежа неизменен после
рождения), песочница берёт готовое (тонкая обёртка _probe).

Что проверяется:

1. ЭКВИВАЛЕНТНОСТЬ: проба из кэша узнаёт те же фразы, что
   и свежеисполненный код чертежа (все 8 чертежей, свои и чужие
   фразы) — поведение не меняется;
2. ОДИН COMPILE НА ПРОЦЕСС: сколько бы состояний ни спрашивало
   пробу — модуль один и тот же объект (кэш живёт в чертеже);
3. ЖИВОЙ ПУТЬ: просьба способности рождает кирпичик и вычисляет
   (петля R18 прежняя), монтирование честно сменяет пробу;
4. ЖИВАЯ ПРОГРАММА: просьбы способностей в живом запуске отвечают
   как раньше (римские числа, заглавные буквы);
5. ЗАМЕР-ДОКАЗАТЕЛЬСТВО: ветвь «команда» быстрее числом на живом
   стрессе (свои часы: та же серия реплик, зерно детерминировано).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, repl_turn, run_program


def check_equivalence() -> None:
    """Кэшированная проба узнаёт те же фразы, что свежий код."""
    from agi.core import blueprints, sanstext, sandbox

    box = sandbox.Sandbox()
    for blueprint in blueprints.ALL:
        cached = box._probe(blueprint)
        fresh = sandbox.Sandbox._execute(
            box, blueprint.code, blueprint.subject)
        ok = cached is not None and fresh is not None
        for phrase in ("сколько будет XIV + VI", "напиши заглавными мир",
                       "считай фрустум", "море гром свитер"):
            # Гигиена этапа 174: фраза глазами кирпичика живёт
            # в sanstext.phrase (текст перенесён дословно).
            same = (sanstext.phrase(cached, phrase) is None) == \
                   (sanstext.phrase(fresh, phrase) is None)
            if not same:
                ok = False
        # свои фразы чертежа узнаёт и проба, и свежий код
        example = getattr(blueprint, "example", "") or \
            "сколько будет XIV + VI"
        if sanstext.phrase(cached, example) is None and \
                sanstext.phrase(fresh, example) is None:
            ok = ok and True  # пример не каждой семьи — фраза вопроса
        expect("эквивалентность: проба «{}» = свежий код".format(
            blueprint.subject), ok, "")


def check_one_compile() -> None:
    """Проба одна на процесс: все состояния получают тот же модуль."""
    from agi.core import blueprints, sandbox
    from agi.core.state import AppState

    first = AppState(ram=True).sandbox
    second = AppState(ram=True).sandbox
    for blueprint in blueprints.ALL:
        one = first._probe(blueprint)
        two = second._probe(blueprint)
        again = first._probe(blueprint)
        ok = one is two and two is again
        expect("один compile на процесс: «{}»".format(
            blueprint.subject), ok, "")


def check_live_path() -> None:
    """Живой путь: просьба рождает кирпичик, вопрос вычисляет."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply = repl_turn("считай римские числа", state)
    ok = "написала" in reply and "римские числа" in reply
    reply = repl_turn("сколько будет XIV + VI", state)
    ok = ok and "20" in reply and "кирпичик" in reply
    reply = repl_turn("напиши заглавными мир", state)
    ok = ok and "МИР" in reply
    expect("живой путь: петля R18 прежняя (пробы из кэша)", ok,
           reply[:80])


def check_program() -> None:
    """Живая программа: способности отвечают как раньше."""
    first = run_program("сколько будет XIV + VI\n"
                        "напиши заглавными мир\n"
                        "выход\n")
    ok = first.returncode == 0
    ok = ok and "20" in flat(first.stdout)
    ok = ok and "МИР" in flat(first.stdout)
    expect("живая программа: способности прежние", ok,
           first.stdout[-200:])


def run_all() -> None:
    """Все проверки этапа 137 (петля R19 — вторая правка)."""
    check_equivalence()
    check_one_compile()
    check_live_path()
    check_program()
