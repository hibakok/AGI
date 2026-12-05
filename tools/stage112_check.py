# -*- coding: utf-8 -*-
"""Проверки этапа 112 (собственное мнение — R16: шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage111_check.py. Способность ступени R16 (docs/Лестница
AGI.md, этаж 5 «Личность») — «полноценная личность», шаг 1: честное
различение своего мнения и мнения пользователя (не поддакивание).
До этапа оценочные фразы («мёд вкусный») падали в слепые зоны,
вопрос «что ты думаешь про мёд» получал запасной ответ. Теперь:
мнение пользователя слышится без команды и живёт отдельно от
знания (data/views.json), а вопрос о мнении отвечает различением
«вы считаете … — я думаю …», без поддакивания.

Что проверяется (свежая тема «мёд»/«пихта»/«вереск» — слов нет
ни в данных, ни в проверках, правило свежей темы с R12):

1. Ядро (opinion.hearing): «X вкусный» (оценочное слово в конце,
   формы ловятся корнем: «красивая» — та же оценка), «мне не
   нравится X» (отрицание входит в оценку), «я люблю X», «X люблю»;
   не мнение — None. Склад Views: новая оценка/повтор, потолки,
   переживание перезапуска (файл), битый файл молча пуст.
2. Разбор вопроса (opinion.asking): «что ты думаешь про X»,
   «какое твоё мнение о X», «нравится ли тебе X» — предмет;
   чужие вопросы — «». Форма предмета: точная, по корню
   («столицу»/«столица») и беглая гласная («о чае» -> «чай»);
   «море» не притворяется мнением о «мороз».
3. Диалог (ОЗУ, через mind): подтверждение услышанного мнения
   с различением; повтор мнения — «уже звучало»; вопрос о мнении
   различает «ваши слова (мнение, не факт)» и «моё — интерес
   из реплик» (число живое); пусто и пусто — честное «ни вашего,
   ни моего»; мнение НЕ знание — «что такое X» мнением не
   отвечает; определение главнее («X это Y» — знание, не мнение).
4. Живой запуск: встреча 1 говорит мнения (без команды) — встреча 2
   спрашивает о мнении: различение «вы считаете — я думаю», интерес
   живым числом (журнал обеих встреч), «без поддакивания»; тема,
   о которой не говорили, — честное «ни вашего, ни моего».

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, run_program

from agi.core import opinion
from agi.core.state import AppState


def check_hearing_unit() -> None:
    """Ядро hearing: оценочные фразы разбираются, чужие — None."""
    expect("мнение: «X вкусный» слышится",
           opinion.hearing("мёд вкусный") == ("мёд", "вкусный"))
    expect("мнение: форма слова — та же оценка",
           opinion.hearing("москва красивая") == ("москва", "красивая"))
    expect("мнение: «мне не нравится» — отрицание в оценке",
           opinion.hearing("мне не нравится пихта") == ("пихта",
                                                         "не нравится"))
    expect("мнение: «я люблю»",
           opinion.hearing("я люблю кофе") == ("кофе", "люблю"))
    expect("мнение: глагол в конце",
           opinion.hearing("москву люблю") == ("москву", "люблю"))
    expect("мнение: «не» перед глаголом в конце",
           opinion.hearing("пихта не нравится") == ("пихта",
                                                     "не нравится"))
    expect("мнение: вопрос — не мнение",
           opinion.hearing("что такое мёд") is None)
    expect("мнение: определение — не мнение",
           opinion.hearing("мёд это сладость") is None)
    expect("мнение: имя без оценки — не мнение",
           opinion.hearing("москва столица россии") is None)


def check_views_store() -> None:
    """Склад мнений: новая/повтор, потолок, перезапуск, битый файл."""
    state = AppState(ram=True)
    expect("мнение: новая оценка пишется",
           state.views.note("мёд", "вкусный") is True)
    expect("мнение: повтор — не новость",
           state.views.note("мёд", "вкусный") is False)
    expect("мнение: вторая оценка о предмете пишется",
           state.views.note("мёд", "полезный") is True)
    expect("мнение: оценки читаются",
           state.views.items("мёд") == ["вкусный", "полезный"])
    expect("мнение: потолок оценок честен",
           all(state.views.note("мёд", "оценка {}".format(one))
               for one in range(1, 5))
           and len(state.views.items("мёд")) == opinion.MAX_EVALS)
    folder = Path(tempfile.mkdtemp(prefix="views_store_"))
    try:
        path = folder / "views.json"
        keep = opinion.Views(path=path)
        keep.note("пихта", "не нравится")
        fresh = opinion.Views(path=path)
        expect("мнение: склад переживает перезапуск",
               fresh.items("пихта") == ["не нравится"])
        path.write_text("{битый", encoding="utf-8")
        broken = opinion.Views(path=path)
        expect("мнение: битый файл молча пуст",
               broken.subjects() == [])
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_asking_unit() -> None:
    """Разбор вопроса о мнении: предмет, формы, чужие вопросы."""
    expect("мнение: «что ты думаешь про X»",
           opinion.asking("что ты думаешь про мёд") == "мёд")
    expect("мнение: «какое твоё мнение о X»",
           opinion.asking("какое твоё мнение о пихте") == "пихте")
    expect("мнение: «нравится ли тебе X»",
           opinion.asking("нравится ли тебе вереск") == "вереск")
    expect("мнение: «как ты относишься к X»",
           opinion.asking("как ты относишься к мёду") == "мёду")
    expect("мнение: сводка о слове — не мнение",
           opinion.asking("что ты знаешь про мёд") == "")
    expect("мнение: вопрос о пределах — не мнение",
           opinion.asking("что ты не умеешь") == "")
    state = AppState(ram=True)
    state.views.note("чай", "не люблю")
    state.views.note("москва", "красивая")
    state.views.note("мороз", "красивый")
    expect("мнение: форма предмета по корню",
           state.views.subject_by_form("столицу") == "")
    expect("мнение: беглая гласная «о чае» -> «чай»",
           state.views.subject_by_form("чае") == "чай")
    expect("мнение: «море» — не «мороз»",
           state.views.subject_by_form("море") == "")


def check_opinion_dialog() -> None:
    """Диалог: различение мнений, число живое, мнение — не знание."""
    from agi.core import mind

    state = AppState(ram=True)
    confirm, reason, confidence = mind.think_with_source("мёд вкусный",
                                                          state)
    expect("мнение: подтверждение слышанного",
           "Услышал ваше мнение" in confirm and "мёд — вкусный" in confirm)
    expect("мнение: подтверждение честно называет, чьё",
           "Это ваше, не моё" in confirm and "не поддакиваю" in confirm)
    expect("мнение: причина подтверждения",
           reason.startswith("ваше мнение"))
    expect("мнение: уверенность подтверждения",
           confidence == "скорее уверен")
    repeat = mind.think("мёд вкусный", state)
    expect("мнение: повтор — «уже звучало»",
           "уже звучало" in repeat)
    state.journal.write_user("что такое мёд")
    answer, reason, confidence = mind.think_with_source(
        "что ты думаешь про мёд", state)
    flat_answer = flat(answer)
    expect("мнение: различение — ваше названо",
           "Ваше мнение" in answer and "вкусный" in flat_answer
           and "мнение, не факт" in flat_answer)
    expect("мнение: различение — моё отдельно",
           "без поддакивания" in flat_answer and "интерес" in flat_answer)
    expect("мнение: интерес живым числом",
           "вы говорили 1 раз" in flat_answer)
    expect("мнение: причина вопроса",
           reason.startswith("мнение о «мёд»"))
    expect("мнение: уверенность вопроса",
           confidence == "скорее уверен")
    # Мнение — НЕ знание: «что такое X» мнением не отвечает.
    unknown = mind.think("что такое пихта", state)
    expect("мнение: мнение не притворяется знанием",
           "не нравится" not in flat(unknown))
    # Пусто и пусто — честное «ни вашего, ни моего».
    empty = mind.think("что ты думаешь про вереск", state)
    expect("мнение: пусто и пусто — честно",
           "не слышал" in flat(empty) and "Моего мнения тоже нет" in empty)
    # Определение главнее: «X это Y» — знание, не мнение.
    definition = mind.think("мёд это сладость пчёл", state)
    expect("мнение: определение — знание, не мнение",
           "Услышал и запомнил" in definition
           and "мнение" not in definition)


def check_opinion_live() -> None:
    """Живой запуск: мнение живёт между встречами и различается."""
    folder = Path(tempfile.mkdtemp(prefix="opinion_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        # Встреча 1: мнения сказаны обычными фразами, без команды.
        first = run_program(
            "мёд вкусный\n"
            "мне не нравится пихта\n"
            "выход\n")
        expect("живое мнение: встреча 1 прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        expect("живое мнение: подтверждение встрече 1",
               "Услышал ваше мнение" in flat(first.stdout))
        import time

        time.sleep(1.1)
        # Встреча 2: вопрос о мнении — различение и живое число.
        second = run_program(
            "что ты думаешь про мёд\n"
            "какое твоё мнение о пихте\n"
            "что ты думаешь про вереск\n"
            "выход\n")
        expect("живое мнение: встреча 2 прошла",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("живое мнение: ваше мнение названо",
               "Ваше мнение" in flat_second
               and "вкусный" in flat_second)
        expect("живое мнение: моё — без поддакивания",
               "без поддакивания" in flat_second
               and "интерес" in flat_second)
        expect("живое мнение: интерес живым числом",
               "вы говорили 2 раза" in flat_second)
        expect("живое мнение: отрицание в мнении пихты",
               "не нравится" in flat_second)
        # Пустая тема: вашего мнения нет — честно сказано (сам вопрос
        # уже упоминание, поэтому «мне любопытно» с числом 1 — честно).
        expect("живое мнение: пустая тема честно пуста",
               "не слышал" in flat_second)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 112 одной функцией (правила мастерской)."""
    check_hearing_unit()
    check_views_store()
    check_asking_unit()
    check_opinion_dialog()
    check_opinion_live()
