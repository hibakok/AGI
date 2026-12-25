# -*- coding: utf-8 -*-
"""Проверки этапа 132 (страховка R19 — шаг 1: генератор случайных диалогов).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage131_check.py. Ступень R19 «Самомодификация структуры»
(docs/Лестница AGI.md, этаж 6 — столп миссии): прежде чем система
получит право править свой код, мастерская усиливается как иммунная
система («Глобальные планы», уровень 5 — страховка прежде всего).
Этап 132 — первый шаг страховки: СЛУЧАЙНЫЕ ДИАЛОГИ.

Что проверяется:

1. ЖИВОЙ ОБОРОТ: оборот реплики — один кирпичик repl.turn (вынесен
   из цикла repl.run в этом же этапе): фаззинг и золотые диалоги
   гоняют настоящий путь реплики, а не его копию — правка цикла
   и правка мастерской не могут разойтись;
2. БЫСТРЫЙ ФАЗЗИНГ: FUZZ_QUICK случайных реплик (зерно фиксировано)
   через живой оборот — ни одного падения, ответ всегда строка
   с текстом, ни одна реплика не виснет дольше потолка;
3. ДЕТЕРМИНИЗМ: два прогона с одним зерном дают одинаковые ответы
   (кроме честной строки времени работы «статуса») — воспроизводимость
   падений и опора для золотых диалогов этапа 133;
4. ЖИВОЙ ПРОЦЕСС: случайные реплики через настоящий запуск программы
   (python -m agi с текстом на входе) — полный конвейер с журналом
   и показом не падает и доходит до прощания.

Запускается всё вместе:  python tools/selfcheck.py
Полный стресс (FUZZ_FULL реплик) — только CI: дольше пары секунд.
"""
from __future__ import annotations

import random
import re

from checklib import expect, flat, repl_turn, run_program
import fuzz

# Строки живых часов — единственные честно меняющиеся части ответов
# (часы идут): «время работы» и «начата/длится» (статус и дневник),
# «самая медленная ветвь ответа» (этап 135, R19 — узкое место
# собственных часов: миллисекунды замера меняются от прогона
# к прогону по своей природе). Сверка детерминизма сравнивает
# поведение, а не скорость.
_LIVE_CLOCK = re.compile(
    r"— (время работы: [0-9:]+"
    r"|начата: [0-9.: ]+"
    r"|длится: [0-9:]+"
    r"|самая медленная ветвь ответа: .+)")


def _stable(reply: str) -> str:
    """Ответ без строк живых часов — для сверки детерминизма."""
    return "\n".join(line for line in reply.splitlines()
                     if not _LIVE_CLOCK.search(line))


def check_turn_brick() -> None:
    """Живой оборот: repl.turn — тот же путь, что крутит цикл диалога."""
    import os
    import tempfile

    from agi.console import commands, repl
    from agi.core.state import AppState

    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = tempfile.mkdtemp(prefix="r132_turn_")
    try:
        state = AppState(ram=True)
        # Команда через оборот — как в живом цикле.
        command = repl.turn("цели", state)
        expect("оборот: команда через оборот как в цикле",
               command == commands.try_handle("цели", state))
        # Мышление через оборот — как в живом цикле.
        thought = repl.turn("привет", state)
        expect("оборот: мышление через оборот отвечает",
               isinstance(thought, str) and thought.strip() != "",
               str(thought)[:80])
        # «выход» — сигнал завершения, живой цикл на нём возвращается.
        expect("оборот: «выход» — сигнал завершения",
               repl.turn("выход", state) is commands.EXIT_REPLY)
        # Мастерская гоняет тот же путь (repl_turn), «выход» — строкой.
        expect("оборот: repl_turn зовёт repl.turn",
               repl_turn("выход", state) == "выход")
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved


def check_quick_fuzz() -> None:
    """Быстрый фаззинг: FUZZ_QUICK случайных реплик — ни одного падения."""
    result = fuzz.run()
    expect("фаззинг: {} реплик без падений (зерно {})".format(
        fuzz.FUZZ_QUICK, fuzz.DEFAULT_SEED), result.ok,
        result.failures[0][2].splitlines()[-1] if result.failures else "")
    expect("фаззинг: все реплик отвечены строкой",
           result.phrases == fuzz.FUZZ_QUICK, str(result.phrases))
    # ЧЕСТНОСТЬ ТАЙМИНГА ПОД ПАРАЛЛЕЛЬНОСТЬЮ (сессия 222): четыре
    # воркера полного яруса делят процессор — реплика «поиграй»
    # стоит ~480 мс на холостом ядре и до ~1280 мс под пулом;
    # лимит расширяется на долю ядра (AGI_PARALLEL_JOBS ставит
    # tools/parallel.py); одиночный прогон держит абсолютный
    # предел в одну секунду.
    import os as _os

    share = max(1, int(_os.environ.get("AGI_PARALLEL_JOBS", "0") or 0))
    limit = 1.0 * share
    expect("фаззинг: самый долгий ответ быстрее секунды "
           "(лимит x{} {})".format(share, "— пул" if share > 1 else ""),
           result.slowest < limit,
           "{:.0f} мс — «{}»".format(result.slowest * 1000,
                                     result.slowest_phrase[:60]))


def check_determinism() -> None:
    """Детерминизм: одно зерно — одинаковые ответы двух прогонов."""
    first = fuzz.run(count=60, seed=7)
    second = fuzz.run(count=60, seed=7)
    expect("фаззинг: зерно 7 — оба прогона живы",
           first.ok and second.ok)
    same = [_stable(one) == _stable(two)
            for one, two in zip(first.replies, second.replies)]
    expect("фаззинг: одно зерно — одинаковые ответы (кроме часов)",
           all(same) and len(same) == 60,
           "разошлись на реплике {}".format(
               same.index(False) + 1 if not all(same) else 0))
    # Другое зерно — другой диалог: генератор честно множит опыт.
    third = fuzz.run(count=60, seed=8)
    expect("фаззинг: другое зерно — другой диалог",
           any(_stable(one) != _stable(two)
               for one, two in zip(first.replies, third.replies)))


def check_live_fuzz() -> None:
    """Живой процесс: случайные реплики не роняют настоящий запуск."""
    rng = random.Random(132)
    lines = [phrase for _, phrase in fuzz.phrases(rng, 40)]
    run = run_program("\n".join(lines) + "\nвыход\n")
    expect("фаззинг: живой процесс проглотил 40 случайных реплик",
           run.returncode == 0 and "До встречи!" in run.stdout,
           run.stderr.strip()[:200])
    # Каждый ответ дошёл: подсказки живого цикла (если были) не рвут
    # показ — проверяем пару реплик, что они действительно отвечены.
    answered = "Агни>" in run.stdout
    expect("фаззинг: живой процесс отвечает репликами", answered)


def run_all() -> None:
    """Все проверки этапа 132 (страховка R19 — случайные диалоги)."""
    check_turn_brick()
    check_quick_fuzz()
    check_determinism()
    check_live_fuzz()
