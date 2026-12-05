# -*- coding: utf-8 -*-
"""Проверки этапа 121 (экзамен ступени R17 живым запуском — взятие R17).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage117_check.py (экзамен R16). Ступень R17 «Знание
собственного кода» (docs/Лестница AGI.md, этаж 6 «Собственный код»
— столп миссии, требование 8 цели: самоулучшение начинается со
знания себя). Шаги 1–3 (этапы 118–120) дали карту кода как данные,
связывание умений с носителями и прогноз по связям. Экзамен —
взятие ступени: ВЕСЬ сценарий R17 одним сквозным живым запуском
на свежей теме (правило свежей темы с R12 — слова темы нет ни
в данных, ни в проверках, ни в коде программы).

Свежая тема этапа — «гравицапа» (прибор из фантастических
рассказов): слово не встречается ни в коде, ни в данных, ни
в проверках — честное «не знаю» на него и есть часть экзамена.

Что проверяется (все три пункта сценария R17 одним запуском):

1. Живой запуск (встреча 1): «как ты сейчас ищешь факты» — ответ
   по карте кода с источником «мой код», названы модули фактов
   (wordfacts/facts) и кирпичики; «почему» называет источник
   «карта кода», уверенность «уверен».
2. Живой запуск (та же встреча): «чем ты слышишь мнения» —
   различение умения и носителя (opinion.py назван, умение названо
   способностью); «почему» — тот же источник семьи.
3. Живой запуск (та же встреча): «что изменится, если убрать
   модуль памяти» — прогноз по связям: memory.py и импортеры
   названы, пометка «Прогноз, не проверка», уверенность «скорее
   уверен» (честная — ниже цитаты карты).
4. Живой запуск (встреча 2, после перезапуска): те же вопросы
   работают после перезапуска — карта кода переживает встречи
   (читается из репозитория, не из памяти данных); «что изменится,
   если убрать модуль мнений» — opinion.py и его импортеры.
5. Свежая тема: «какой у тебя модуль гравицапа» — честный отказ
   «в моей карте кода нет модуля про это», без выдумки; «что
   изменится, если убрать модуль гравицапа» — честный отказ
   прогноза без выдумки.
6. Соседние ветви не тронуты: «что ты умеешь» несёт строку-связку
   к вопросу о носителе; «как ты играешь» не перехватывается
   семьёй кода (игровой опыт — своя ветвь; проверяется тем, что
   ответ НЕ называет карту кода).

Экзамен не добавляет нового кода программы — он доказывает, что
ступень взята целиком (ритуал направления, раздел 14 docs/
METHODOLOGY.md).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, run_program

# Свежая тема экзамена: слова нет ни в данных, ни в проверках,
# ни в коде программы (правило свежей темы с R12).
FRESH_THEME = "гравицапа"


def check_live_exam() -> None:
    """Встреча 1 живым запуском: все три пункта сценария R17."""
    folder = Path(tempfile.mkdtemp(prefix="r17_exam_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "как ты сейчас ищешь факты\n"
            "почему\n"
            "чем ты слышишь мнения\n"
            "что изменится, если убрать модуль памяти\n"
            "почему\n"
            "выход\n")
        expect("экзамен: встреча 1 прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        # Пункт 1 сценария: «как ты сейчас ищешь факты» — носитель
        # по карте кода, источник «мой код».
        expect("экзамен: умение названо способностью",
               "Умение" in flat_first and "способность" in flat_first)
        expect("экзамен: носитель фактов назван по карте",
               "wordfacts.py" in flat_first
               and "facts.py" in flat_first)
        expect("экзамен: источник «мой код» назван",
               "мой код" in flat_first)
        # Пункт 2 сценария: различение умения и носителя.
        expect("экзамен: носитель мнений назван (opinion.py)",
               "opinion.py" in flat_first)
        # Пункт 3 сценария: прогноз по связям — честная пометка.
        expect("экзамен: прогноз называет memory.py",
               "memory.py" in flat_first)
        expect("экзамен: импортеры памяти названы",
               "импортируют" in flat_first)
        expect("экзамен: пометка «Прогноз, не проверка»",
               "Прогноз, не проверка" in flat_first)
        # «почему» дважды: источник семьи — карта кода и прогноз.
        expect("экзамен: «почему» называет карту кода",
               "карта кода" in flat_first)
        expect("экзамен: «почему» называет прогноз по связям",
               "прогноз по связям кода" in flat_first)
        # Уверенность честна: цитата карты — «уверен».
        expect("экзамен: уверенность карты названа",
               "Уверенность: уверен" in flat_first)
        # Прогноз честно ниже цитаты: «скорее уверен».
        expect("экзамен: уверенность прогноза честно ниже",
               "Уверенность: скорее уверен" in flat_first)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_restart_exam() -> None:
    """Встреча 2 (после перезапуска): карта переживает встречи."""
    folder = Path(tempfile.mkdtemp(prefix="r17_restart_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program("выход\n")
        expect("экзамен: встреча-пустышка прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        second = run_program(
            "как ты сейчас ищешь факты\n"
            "что изменится, если убрать модуль мнений\n"
            "почему\n"
            "выход\n")
        expect("экзамен: встреча 2 после перезапуска прошла",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("экзамен: после перезапуска носитель назван",
               "wordfacts.py" in flat_second)
        expect("экзамен: после перезапуска прогноз работает",
               "opinion.py" in flat_second
               and "Прогноз, не проверка" in flat_second)
        expect("экзамен: после перезапуска импортеры мнений названы",
               "selfask.py" in flat_second)
        expect("экзамен: после перезапуска источник тот же",
               "прогноз по связям кода" in flat_second)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_fresh_theme() -> None:
    """Свежая тема: честные отказы без выдумки."""
    folder = Path(tempfile.mkdtemp(prefix="r17_fresh_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "какой у тебя модуль {}\n"
            "что изменится, если убрать модуль {}\n"
            "выход\n".format(FRESH_THEME, FRESH_THEME))
        expect("экзамен: встреча со свежей темой прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("экзамен: честный отказ по структуре — без выдумки",
               "нет модуля про это" in flat_first
               and FRESH_THEME in flat_first)
        expect("экзамен: честный отказ прогноза — без выдумки",
               "не могу предсказать" in flat_first)
        expect("экзамен: выдуманных модулей нет",
               "гравицапа.py" not in flat_first)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_neighbors() -> None:
    """Соседние ветви не тронуты: связка и игровой вопрос."""
    folder = Path(tempfile.mkdtemp(prefix="r17_neighbors_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "что ты умеешь\n"
            "как ты играешь\n"
            "выход\n")
        expect("соседи: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("соседи: «что ты умеешь» несёт строку-связку",
               "по моей карте кода" in flat_first
               and "чем ты" in flat_first)
        # «как ты играешь» — игровой опыт, не носитель умения:
        # белый список глаголов не пускает чужие ветви в семью кода
        # (игровой опыт — своя ветвь gameplay, ответ зовёт в мир-
        # испытатель, а НЕ называет носителя по карте кода).
        expect("соседи: «как ты играешь» ушёл в ветвь игры",
               "мире-испытателе" in flat_first
               and "поиграй" in flat_first)
        expect("соседи: «как ты играешь» не стал вопросом о носителе",
               "Умение «играешь" not in flat_first)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 121 одной функцией (правила мастерской)."""
    check_live_exam()
    check_restart_exam()
    check_fresh_theme()
    check_neighbors()
