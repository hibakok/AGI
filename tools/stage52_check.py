# -*- coding: utf-8 -*-
"""Проверки этапа 52 (короткое «кто ты»): видимый дефект интерфейса.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage51_check.py. Способность этапа: ответ «кто ты» — короткий
абзац (2–3 предложения, меньше 300 знаков), а не стена текста;
полный список умений — отдельная команда «что ты умеешь», читаемая
построчно. Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def check_short_brick() -> None:
    """Кирпичик identity.short: короткое описание (меньше 300 знаков)."""
    from agi.core import identity

    short = identity.short()
    expect("короткий «кто ты»: меньше 300 знаков",
           0 < len(short) < 300, str(len(short)))
    expect("короткий «кто ты»: называет имя и стадию",
           identity.NAME in short and "ранней стадии" in short, short[:80])
    expect("короткий «кто ты»: путь назван",
           "цифровому сознанию" in short, short[-80:])


def check_about_reply() -> None:
    """«кто ты» отвечает коротко и подсказывает «что ты умеешь»."""
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply = commands.try_handle("кто ты", state)
    expect("«кто ты»: ответ короткий (не стена текста)",
           0 < len(reply) < 400, str(len(reply)))
    expect("«кто ты»: подсказывает полный список",
           "что ты умеешь" in reply, reply[-80:])


def check_skills_command() -> None:
    """Команда «что ты умеешь»: полный список умений построчно."""
    from agi.core import identity
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply = commands.try_handle("что ты умеешь", state)
    lines = reply.splitlines()
    expect("«что ты умеешь»: команда отвечает списком",
           reply.startswith("Что я уже умею"), lines[0][:50])
    # Этап 119 (R17 — шаг 2): последняя строка — связка с носителями
    # умений («чем ты <умение>» — по карте кода), умения выше неё.
    expect("«что ты умеешь»: умений столько же, сколько в abilities",
           len(lines) - 2 == len(identity.abilities()),
           "{} vs {}".format(len(lines) - 2, len(identity.abilities())))
    expect("«что ты умеешь»: каждая строка со своим умением",
           all(line.startswith("— ") for line in lines[1:-1]), lines[1][:40])
    expect("«что ты умеешь»: строка-связка зовёт спросить носителя "
           "(этап 119)",
           "чем ты" in lines[-1] and "карте кода" in lines[-1],
           lines[-1][:60])
    expect("«что ты умеешь»: способность троек названа (этап 53)",
           any("тройки" in line for line in lines[1:-1]), "")
    expect("«что ты умеешь»: команда в справке",
           "умеешь" in commands.help_text())


def check_whoami_e2e() -> None:
    """Сквозная проверка (этап 52): живой запуск без стены текста."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage52_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program("кто ты\nчто ты умеешь\nвыход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        # Стена текста исчезла: ответ «кто ты» — короткий абзац.
        # Ввод пользователя в пайпе не эхируется (строка ответа начинается
        # с «Вы> Агни> …»), поэтому ответ ищется по содержимому и считается
        # до строки с новым приглашением «Вы> » в начале.
        lines = live.stdout.splitlines()
        starts = [index for index, line in enumerate(lines)
                  if "Агни> Я — Агни" in line]
        expect("сквозная: ответ «кто ты» найден", bool(starts), "")
        if starts:
            answer_lines = []
            for line in lines[starts[0]:]:
                if line.startswith("Вы>"):
                    break
                answer_lines.append(line)
            joined = "\n".join(answer_lines)
            expect("сквозная: ответ «кто ты» — абзац, а не список",
                   len(answer_lines) <= 3 and len(joined) < 400,
                   str(len(answer_lines)) + " строк")
        expect("сквозная: «что ты умеешь» печатает список",
               "Что я уже умею" in live.stdout, live.stdout[-300:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 52 — одной строкой для tools/selfcheck.py."""
    check_short_brick()
    check_about_reply()
    check_skills_command()
    check_whoami_e2e()
