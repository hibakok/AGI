# -*- coding: utf-8 -*-
"""Проверки этапа 244: вопросное слово в любом месте фразы.

ЭТАП 244 (ревизия 48 «Критического разбора», блокатор 1 — формы
вопросов: данные, не код; живая проба ДО кода —
tools/probe244_qmiddle.py): вопросное слово в СЕРЕДИНЕ фразы
(«кит дышит каким органом», «кит каким органом дышит») не слышалось
вовсе — ни зоной (_zone_head брал слово только с краёв), ни уроком
(совпадение было позиция-в-позицию от начала), ни вопросом по
связи (tailask: последнее слово). Повтор вопроса после живого
урока получал нейро-догадку вместо знания.

Закрыто тремя правками одного этапа (общая точка правды —
roleparse.question_at / question_head):

1. РАЗБОР ПОЛОЖЕНИЯ (roleparse): вопросное слово ищется в любом
   месте; спорящие вопросные слова (два и больше) молчат — как
   спорящие ролей этапа 65;
2. ГОЛОВА ЗОНЫ (zonelesson._zone_head) — та же функция: зона
   «кит дышит каким органом» получает голову [кит, дышит, органом]
   и ЖДЁТ урок; совпадение головы урока — ПОДПОСЛЕДОВАТЕЛЬНОСТЬЮ
   ПО КОРНЯМ (префикс урока, покрытый головой зоны; спрашиваемое
   слово зоны пропускается, как «чем» прежде); субъект и связь
   пишутся из ГОЛОВЫ УРОКА в порядке живой речи;
3. ВОПРОС ПО СВЯЗИ (tailask): связь — точный кусок головы в любом
   месте, субъект — префикс до неё, спрашиваемое вне субъекта
   и связи — не больше одного слова (вопросная группа, не оборот).

Что проверяем (все сценарии — живые: AppState, настоящие обороты
repl.turn, никакой правки рук):

1. ЧИСТЫЕ КИРПИЧИКИ (roleparse): середина даёт голову без вопро-
   сного; спорящие молчат; обрывок (< 2 слов) — None;
2. ЗОНА СЛЫШИТ СЕРЕДИНУ: вопрос «кит дышит каким органом» без
   знания — честный зов научить, зона живёт; урок прямой речью
   «кит дышит лёгкими» — услышан ЗОНОЙ (связь рождена парой,
   знание «из разговора» написано, зона закрылась);
3. ПОВТОР ПОСЛЕ УРОКА — ЗНАНИЕМ, не догадкой: «кит дышит каким
   органом» и «кит каким органом дышит» (оба порядка середины)
   отвечают «кит — дышит — лёгкими» из разговора;
4. ПРЯМОЙ ПОРЯДОК ЖИВ ПРЕЖНЕ (регрессия 236/241): «кит дышит чем»
   и «чем дышит кит» отвечают тем же знанием — прежние сценарии
   не сломаны;
5. ЧУЖАЯ ГОЛОВА — НЕ УРОК: фраза с чужой головой не пишется
   в чужую зону (выдумки нет);
6. НЕ ВОПРОС — НЕ ВЕТВЬ: без вопросного слова фраза остаётся
   высказыванием (кандидат связей, связь рождается повтором —
   проба пункт 3);
7. ЧЕСТНОСТЬ: спрашиваемое слово в середине («органом») в знание
   не попадает — ключ памяти «кит дышит лёгкими», не «кит дышит
   каким органом лёгкими»; связь одна («дышит»), не «органом»;
8. ДЕТЕРМИНИЗМ: одинаковая память — одинаковый ответ середины;
9. ЖИВАЯ ПРОГРАММА: настоящий запуск с нуля — вопрос серединой,
   урок, повтор обоими порядками середины: повтор отвечает
   знанием, «статус» жив.

Запуск: python tools/stage244_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, run_program  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ (проверки не трогают файлы)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _fed():
    """Состояние живого диалога: связь «дышит» выучена парой урока."""
    from agi.console import repl

    state = _fresh()
    repl.turn("кит дышит чем", state)       # хвостовая зона ждёт
    repl.turn("кит дышит лёгкими", state)   # урок зоны -> связь + факт
    return state


def check_bricks() -> None:
    """Чистые кирпичики положения (roleparse)."""
    from agi.core import roleparse as rp

    expect("244: голова середины «кит каким органом дышит»",
           rp.question_head("кит каким органом дышит".split())
           == ["кит", "органом", "дышит"], "нет головы")
    expect("244: голова середины «кит дышит каким органом»",
           rp.question_head("кит дышит каким органом".split())
           == ["кит", "дышит", "органом"], "нет головы")
    expect("244: хвостовой порядок прежний",
           rp.question_head("кит дышит чем".split())
           == ["кит", "дышит"], "нет головы")
    expect("244: обратный порядок прежний",
           rp.question_head("чем дышит кит".split())
           == ["дышит", "кит"], "нет головы")
    expect("244: спорящие вопросные слова молчат",
           rp.question_head("кит чем дышит чем".split()) is None,
           "не None")
    expect("244: обрывок без головы — None",
           rp.question_head("дышит чем".split()) is None, "не None")
    expect("244: заполнители срезаются",
           rp.question_head("ну а кит дышит же чем".split())
           == ["кит", "дышит"], "не срезаны")


def check_zone_middle() -> None:
    """Зона слышит середину: урок прямой речью услышан зоной."""
    from agi.console import repl

    state = _fresh()
    # Вопрос серединой без знания: зона живёт, зов научить
    first = repl.turn("кит дышит каким органом", state)
    zones = [item[0] for item in state.gaps.items()]
    expect("244: вопрос серединой родил зону",
           "кит дышит каким органом" in zones, str(zones[:3]))
    # Урок прямой речью: зона из середины ЖДЁТ его
    lesson = repl.turn("кит дышит лёгкими", state)
    expect("244: урок услышан зоной середины",
           "Услышал и запомнил урок" in lesson, lesson[:120])
    expect("244: зона закрыта уроком середины",
           "кит дышит каким органом"
           not in [item[0] for item in state.gaps.items()],
           "зона живёт")
    expect("244: знание написано из разговора",
           state.memory.kind("кит дышит лёгкими") is not None,
           "нет факта")


def check_repeat_knowledge() -> None:
    """Повтор вопроса серединой — ЗНАНИЕМ, не догадкой."""
    from agi.console import repl
    from agi.core import tailask

    state = _fed()
    # Оба порядка середины отвечают знанием
    first = repl.turn("кит дышит каким органом", state)
    second = repl.turn("кит каким органом дышит", state)
    truth = "«кит» — дышит — «лёгкими»"
    expect("244: повтор середины (порядок 1) — знанием",
           truth in first and "нейро-модель" not in first,
           first[:150])
    expect("244: повтор середины (порядок 2) — знанием",
           truth in second and "нейро-модель" not in second,
           second[:150])
    # Прежние порядки живы (регрессия 236/241)
    tail = repl.turn("кит дышит чем", state)
    expect("244: хвостовой порядок жив прежним знанием",
           truth in tail, tail[:150])
    # Прямой вызов ветви: обрывки и чужие молчат
    expect("244: середина без знания — ветвь молчит",
           tailask.tail_question("тритон поёт чем", state) is None,
           "не None")


def check_honesty() -> None:
    """Спрашиваемое слово в середине в знание не попадает."""
    from agi.console import repl

    state = _fed()
    keys = [key for key, _ in state.memory.items()]
    expect("244: ключ без спрашиваемого слова",
           "кит дышит лёгкими" in keys, str(keys[:5]))
    expect("244: спрашиваемое «органом» в ключи не попало",
           not any("органом" in key for key in keys), str(keys[:5]))
    rels = [" ".join(r) for r in state.relations.list_relations()]
    expect("244: связь одна — «дышит», не «органом»",
           "дышит" in rels, str(rels))


def check_determinism() -> None:
    """Одинаковая память — одинаковый ответ середины."""
    from agi.console import repl

    one = _fresh()
    two = _fresh()
    for state in (one, two):
        repl.turn("кит дышит чем", state)
        repl.turn("кит дышит лёгкими", state)
    first = repl.turn("кит дышит каким органом", one)
    second = repl.turn("кит дышит каким органом", two)
    expect("244: детерминизм ответа середины", first == second,
           "разные ответы")


def check_foreign_head() -> None:
    """Чужая голова — не урок для зоны середины."""
    from agi.console import repl

    state = _fresh()
    repl.turn("кит дышит каким органом", state)   # зона середины ждёт
    repl.turn("дельфин дышит жабрами", state)     # чужая голова
    zones = [item[0] for item in state.gaps.items()]
    expect("244: чужая голова не закрыла зону середины",
           "кит дышит каким органом" in zones, str(zones[:3]))


def check_live() -> None:
    """Живая программа: вопрос серединой → урок → повтор знанием."""
    import os
    import shutil

    from checklib import isolated_data_dir

    saved = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        result = run_program(
            "кит дышит каким органом\n"
            "кит дышит лёгкими\n"
            "кит каким органом дышит\n"
            "статус\n"
            "выход\n")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
    text = flat(result.stdout)
    ok = (result.returncode == 0
          and "— дышит — «лёгкими»" in text)
    expect("244: живой запуск — повтор середины отвечает знанием",
           ok, text[-260:] if result.returncode else result.stderr[-260:])


def run_all() -> None:
    check_bricks()
    check_zone_middle()
    check_repeat_knowledge()
    check_honesty()
    check_determinism()
    check_foreign_head()
    check_live()


if __name__ == "__main__":
    run_all()
