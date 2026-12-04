# -*- coding: utf-8 -*-
"""Проверки этапа 95 (самопроверка покрытия — ВЗЯТИЕ ступени R9).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage91_check.py (взятие R8). Способность ступени R9 «Карта
незнания» (docs/Лестница AGI.md, этаж 3 «Автономия»): структурированная
карта собственного незнания; система сама выбирает, что ценнее
узнать, и сама задаёт пользователю точный вопрос по делу;
самопроверка покрывает новую ступень. Сценарий: после диалога система
сама называет самый важный пробел (по числу вопросов и связности)
и задаёт по нему один точный вопрос.

Что осталось до взятия (по ROADMAP этапа 94): «самопроверка покрытия
сценария ступени». Этот этап закрывает её тремя частями:

1. Аудит покрытия: каждый пункт «умеет» R9 перепроверен поведением
   (не только проверками этапов 92/94):
   | Пункт R9 | Чем покрыт |
   |---|---|
   | карта незнания одним взглядом | этап 92 check_map_sections |
   | какие слова без фактов | этап 92 check_word_counter + checks_self |
   | какие тройки без продолжения | ЭТОТ этап check_dead_ends + checks_self |
   | сама выбирает, что ценнее | этап 94 check_score_measure |
   | сама задаёт один точный вопрос | этап 94 check_question_kinds |
   | самопроверка покрывает ступень | ЭТОТ этап check_builtin (checks_self) |
   | сценарий: после диалога — вопрос | ЭТОТ этап check_scenario_live |
2. Встроенная самопроверка: команда «статус» видит умение «знать,
   чего не знаю» (новая ветвь agi/core/checks_self.py) — программа
   сама проверяет свою ступень, как проверяет память.
3. Сценарий живым запуском (правило 1 лестницы) на свежей теме
   («фарфор»/«кварц» — слов, которых система не учила, ни в проверках,
   ни в данных): диалог создаёт спрос → перезапуск → баннер сам
   называет самый важный пробел и задаёт один точный вопрос →
   сказанное определение становится знанием и закрывает пробел.

Попутно закрыт живой дефект: версия этапа 94 (0.88.0) вошла в CHANGELOG,
но не в agi/core/identity.py (README «что умеет» остался на 0.86.0) —
класс «забыл поднять версию». Новая постоянная проверка сверяет
identity.VERSION с верхней версией CHANGELOG и заголовком README.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import re
import shutil
import tempfile
from pathlib import Path

from checklib import ROOT, expect, flat, run_program


def check_dead_ends() -> None:
    """Тройки без продолжения: вторая половина ядра R9 в карте.

    «X — это — Y», про чей Y нет факта — знание есть, продолжения
    нет; слово Y со фактом продолжает тройку; карта живая (факт
    закрывает обрыв); причина называет источник раздела.
    """
    from agi.core import triples, unknownmap
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("столица", "главный город")
    triples.set_triple(state.memory, "москва", "город")
    triples.set_triple(state.memory, "париж", "город")
    triples.set_triple(state.memory, "берлин", "столица германии")
    state.gaps.note("что такое облако")
    # Одна группа: «город» без факта — 2 тройки; «столица германии»
    # не пробел (слово «столица» со фактом продолжает тройку).
    expect("продолжения: обрыв сгруппирован и посчитан",
           unknownmap.dead_ends(state)
           == [("город", 2, ["москва это город", "париж это город"])],
           str(unknownmap.dead_ends(state)))
    lines = "\n".join(unknownmap.map_lines(state))
    expect("продолжения: раздел карты с примерами",
           "Тройки без продолжения" in lines
           and "«город» (2 тройки: «москва это город», "
               "«париж это город»)" in lines, lines)
    reply, reason, _confidence = unknownmap.reply("чего ты не знаешь", state)
    expect("продолжения: причина называет источник",
           "тройки без продолжения" in reason, reason)
    # Карта живая: факт о «город» закрывает обрыв.
    state.memory.set_fact("город", "крупный населённый пункт")
    expect("продолжения: факт закрыл обрыв",
           unknownmap.dead_ends(state) == [], str(unknownmap.dead_ends(state)))


def check_builtin() -> None:
    """«Самопроверка покрывает новую ступень»: R9 — в самой программе.

    Требование лестницы для R9: не только мастерская (tools/), но
    и команда «статус» проверяет умение «знать, чего не знаю» —
    ветвь agi/core/checks_self.py (прецедент — checks_think этапа 11).
    """
    from agi.core import selfcheck

    results = selfcheck.run_checks()
    names = {one.name: one.ok for one in results}
    expect("самопроверка: программа сама проверяет карту незнания",
           names.get("карта незнания") is True, str(sorted(names)))
    expect("самопроверка: программа сама проверяет ценность пробела",
           names.get("ценность пробела") is True, str(sorted(names)))


def check_version_marks() -> None:
    """Версия одна везде: identity, CHANGELOG и README не расходятся.

    Живой дефект этапа 95: версия 0.88.0 вошла в CHANGELOG, но не была
    задана в agi/core/identity.py (осталась 0.87.0), а заголовок
    README «Что умеет прямо сейчас» отстал вовсе (0.86.0). Постоянная
    проверка ловит весь класс «забыл поднять версию»: верхняя версия
    CHANGELOG и версия README обязаны совпадать с identity.VERSION.
    """
    from agi.core import identity

    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    top = re.search(r"^## (\d+\.\d+\.\d+)", changelog, re.MULTILINE)
    expect("версия: CHANGELOG сверху — как identity",
           top is not None and top.group(1) == identity.VERSION,
           "CHANGELOG: {} / identity: {}".format(
               top.group(1) if top else "нет", identity.VERSION))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    header = re.search(r"## Что умеет прямо сейчас \(версия (\d+\.\d+\.\d+)\)",
                       readme)
    expect("версия: README «что умеет» — как identity",
           header is not None and header.group(1) == identity.VERSION,
           "README: {} / identity: {}".format(
               header.group(1) if header else "нет", identity.VERSION))


def check_scenario_live() -> None:
    """Сценарий R9 живым запуском на свежей теме: спрос → вопрос → знание.

    Правило 1 лестницы: ступень взята, только когда её сценарий
    проходит живым запуском. Тема свежая («фарфор»/«кварц» — этих
    слов нет ни в данных, ни в других проверках). Встреча 1: четыре
    вопроса без ответа создают спрос (3 зоны про «фарфор», 1 про
    «кварц»). Встреча 2 (перезапуск): баннер САМ называет самый
    важный пробел («фарфор», спрос: 3 зоны) и задаёт по нему ОДИН
    точный вопрос; карта незнания показывает спрос; сказанное
    определение становится знанием «из разговора», закрывает зоны —
    и фарфор исчезает из карты. Встреча 3: «статус» показывает
    встроенную самопроверку R9.
    """
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage95_"))
    os.environ["AGI_DATA"] = str(root)
    try:
        first = run_program(
            "что такое фарфор\nгде добывают фарфор\nфарфор какой он\n"
            "что такое кварц\nвыход\n")
        expect("сценарий: встреча 1 чиста (спрос накоплен)",
               first.returncode == 0, first.stderr.strip()[:200])
        second = run_program(
            "чего ты не знаешь\nфарфор это обожжённая керамика\n"
            "чего ты не знаешь\nвыход\n")
        expect("сценарий: встреча 2 чиста",
               second.returncode == 0, second.stderr.strip()[:200])
        # Баннер встречи 2: Агни сам открыл встречу деловым вопросом.
        # Этап 98 (R11): спрос «фарфора» достиг двух зон — пробел стал
        # ЦЕЛЬЮ Агни («Моя цель — узнать…»): та же суть (пробел назван,
        # точный вопрос задан), формулировка — обязательство до закрытия.
        banner = flat(second.stdout.split("\nВы>")[0])
        expect("сценарий: баннер сам называет самый важный пробел",
               "Моя цель — узнать, что такое «фарфор»" in banner
               and "спрашивали в 3 зонах" in banner, banner[:300])
        expect("сценарий: по пробелу — один точный вопрос",
               "Что такое «фарфор»?" in banner, banner[:300])
        # Карта до знания: спрос честно посчитан; после — пробел закрыт.
        # Разделитель — подтверждение знания: «Услышал и запомнил».
        before, after = second.stdout.split("Услышал и запомнил")
        expect("сценарий: карта показывает спрос свежей темы",
               "самый ценный: «фарфор»" in flat(before)
               and "Слепые зоны (4):" in flat(before)
               and "«фарфор» (спрашивали в 3 зонах)" in flat(before),
               flat(before)[-300:])
        expect("сценарий: сказанное стало знанием из разговора",
               "«фарфор» — это — «обожжённая керамика»" in flat(after)
               and "Новое знание закрыло" in flat(after), flat(after)[:300])
        expect("сценарий: знание закрыло пробел карты",
               "самый ценный: «фарфор»" not in flat(after)
               and "«фарфор» (спрашивали в" not in flat(after),
               flat(after)[-300:])
        # Честность карты: новое знание само открывает свой пробел —
        # тройка «фарфор это обожжённая керамика» без продолжения
        # честно показана, карта не молчит о новом незнании.
        expect("сценарий: новое знание честно открывает свой пробел",
               "«обожжённая керамика» (1 тройка:" in flat(after),
               flat(after)[-300:])
        # Встреча 3: встроенная самопроверка видит ступень R9.
        third = run_program("статус\nвыход\n")
        found = re.search(r"самопроверка: (\d+)/(\d+) пройдено",
                          flat(third.stdout))
        expect("сценарий: «статус» — самопроверка со ступенью R9",
               third.returncode == 0 and found is not None
               and found.group(1) == found.group(2)
               and int(found.group(1)) >= 25,
               flat(third.stdout)[:200])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 95 (см. докстринг модуля)."""
    check_dead_ends()
    check_builtin()
    check_version_marks()
    check_scenario_live()
