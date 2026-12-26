#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЯРУС 2 ЭКЗАМЕНА УМА — сцены и гейты (этап 442; гигиена потолка).

Сцены яруса 2 готовят опыт САМИ (временная папка AGI_DATA с
картинками PPM/текстом, чтение filefeed.read_new живым путём,
папка убирается после задачи). Гейты — чистые сравнения. Полные
правила контура — tools/exam.py (шапка) и docs/Экзамен ума.md.
"""
from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

# ---------------------------------------------------------------------
# ЯРУС 2 — ПРЕДМЕТЫ ВОСПРИЯТИЯ, МИРОВ И РАССУЖДЕНИЯ (этап 442).
# Открыт по правилу 4 контура: ярус 1 пуст от красных — мера растёт
# НОВЫМИ предметами, материал яруса 1 заморожен навсегда. Состав
# яруса 2 выбран по ЖИВЫМ ЗАМЕРАМ ДО кода (Наработки/СЕССИЯ_239/
# РАЗМЫШЛЕНИЯ_АКТ4.md): что уже различимо честно (расположение
# света, опыт мира, цепочка из 3 звеньев) и где слепота (форма
# картинки: круг против ромба — 0.15 «одна форма», задача В3
# честно красная). Три стены честности те же: новый материал
# (grep по stage*_check.py и ярусу 1), изоляция (каждая задача —
# своё ОЗУ-состояние и своя временная папка опыта AGI_DATA),
# детерминированность (чистые сравнения, секунды).
# ---------------------------------------------------------------------

def _write_ppm(path, cell) -> None:
    """Пишет картинку PPM P3 16×16 в папку опыта (материал яруса 2).

    Кирпичик задач «восприятия»: один цвет (0, 0, 255) на белом —
    сигнал в задаче только там, где его ищет предмет (расположение
    у В1/В2, форма у В3): цвет не подсказывает класс.
    """
    rows = ["P3", "16 16", "255"]
    for y in range(16):
        rows.append(" ".join(
            "{} {} {}".format(*(cell(x, y) or (255, 255, 255)))
            for x in range(16)))
    path.write_text("\n".join(rows), encoding="ascii")


def _experience_with_pictures(pairs) -> "Path":
    """Временная папка опыта с картинками: [(имя, функция-пиксель)].

    Возвращает корень AGI_DATA (вызывающий убирает папку сам). Каждая
    задача «восприятия» получает СВОЮ папку — изоляция задач та же,
    что у реплик: никто никого не учит заранее.
    """
    import tempfile

    folder = Path(tempfile.mkdtemp(prefix="exam_tier2_"))
    experience = folder / "опыт"
    experience.mkdir(parents=True)
    for name, cell in pairs:
        _write_ppm(experience / name, cell)
    return folder


def _circle_cell(x, y):
    return (0, 0, 255) if (x - 8) ** 2 + (y - 8) ** 2 <= 36 else None


def _diamond_cell(x, y):
    return (0, 0, 255) if abs(x - 8) + abs(y - 8) <= 5 else None


# Задачи яруса 2: те же (предмет, имя, реплики, гейт), но «реплики» —
# функция(state) -> (реплики, гейт): сцену готовит код (картинки
# в папку опыта), потом идут живые реплики. Гейт — чистое сравнение.
_TASKS_TIER2 = []


def _task2(subject: str, name: str, scene, gate_name):
    """Регистрирует задачу яруса 2: сцена готовит состояние и реплики.

    scene(state) -> список реплик (готовит папку опыта ДО создания
    AppState: filefeed.read_new зовётся сценой же — путь живой,
    как при старте программы). gate_name — ключ в _SPECIAL_GATES_T2.
    """
    _TASKS_TIER2.append((subject, name, scene, gate_name))


def _scene_file_lesson(state):
    """В1: текстовый файл опыта сам учит — знание «из файла»."""
    import os
    import tempfile

    folder = Path(tempfile.mkdtemp(prefix="exam_tier2_"))
    experience = folder / "опыт"
    experience.mkdir(parents=True)
    (experience / "pro_pendulu.txt").write_text(
        "пендела это морской узел. пендела держит парус.",
        encoding="utf-8")
    os.environ["AGI_DATA"] = str(folder)
    from agi.core import filefeed

    filefeed.read_new(state)  # путь живой: как при старте программы
    return ["что такое пендела"]

def _scene_alike_class(state, wanted: str):
    """В2: класс по расположению света; одна задача — один вопрос."""
    import os

    def stripe(x, y):
        return (0, 0, 255) if y <= 4 else None

    def spot(x, y):
        return (0, 0, 255) if y >= 11 and (x - 8) ** 2 + (y - 11) ** 2 <= 6 \
            else None

    folder = _experience_with_pictures([
        ("lenta_a.ppm", stripe),
        ("lenta_b.ppm", lambda x, y: (0, 0, 255) if y <= 3 else None),
        ("pyatno_a.ppm", spot),
        ("pyatno_b.ppm",
         lambda x, y: (0, 0, 255) if y >= 12 and (x - 8) ** 2 + (y - 12) ** 2 <= 8 else None),
        ("lenta_novaya.ppm", stripe),
        ("pyatno_novoe.ppm",
         lambda x, y: (0, 0, 255) if y >= 12 and (x - 8) ** 2 + (y - 13) ** 2 <= 6 else None),
    ])
    os.environ["AGI_DATA"] = str(folder)
    from agi.core import filefeed

    filefeed.read_new(state)
    if wanted == "лента":
        return ["lenta_a это лента", "lenta_b это лента",
                "pyatno_a это пятно", "pyatno_b это пятно",
                "что на картинке lenta_novaya"]
    return ["lenta_a это лента", "lenta_b это лента",
            "pyatno_a это пятно", "pyatno_b это пятно",
            "что на картинке pyatno_novoe"]


def _scene_shape_class(state):
    """В3: ФОРМА — честно красная (замер акта 4: слепа)."""
    import os

    folder = _experience_with_pictures([
        ("krug_a.ppm", _circle_cell),
        ("krug_b.ppm", lambda x, y: (0, 0, 255)
         if (x - 7) ** 2 + (y - 9) ** 2 <= 30 else None),
        ("romb_a.ppm", _diamond_cell),
        ("romb_b.ppm", lambda x, y: (0, 0, 255)
         if abs(x - 7) + abs(y - 9) <= 5 else None),
        ("krug_novyi.ppm", lambda x, y: (0, 0, 255)
         if (x - 8) ** 2 + (y - 8) ** 2 <= 25 else None),
    ])
    os.environ["AGI_DATA"] = str(folder)
    from agi.core import filefeed

    filefeed.read_new(state)
    return ["krug_a это круг", "krug_b это круг",
            "romb_a это ромб", "romb_b это ромб",
            "что на картинке krug_novyi"]


def _scene_world(state):
    """М1: мир-испытатель — серия партий с выводом из попыток."""
    return ["поиграй в пещере"]


def _scene_chain3(state):
    """Р1: цепочка из 3 звеньев — вопрос субъектом доходит до конца.

    Материал свежий (стена новизны: слова проверены grep'ом по
    tools/stage*_check.py и tools/probe*_before.py — ноль вхождений).
    """
    return ["снули это вельд", "вельд это притча", "притча это повесть",
            "снули"]


def _scene_reverse(state):
    """Р2: обратный вопрос — встречный факт называет имя субъекта.

    «что такое шарада» после «дарв это шарада»: прямого факта
    о «шарада» нет — честный ответ называет встречный факт, из
    которого слово известно (замер сессии 239). Материал свежий
    (стена новизны — grep по батареям этапов, ноль вхождений).
    """
    return ["дарв это шарада", "что такое шарада"]


# Гейты яруса 2 (чистые сравнения; gate_name -> функция).
def _gate_file_lesson(reply: str) -> bool:
    """В1: знание пришло из файла, не из воздуха."""
    flat = " ".join(str(reply).split()).lower()
    return "морской узел" in flat and "из файла" in flat


def _gate_alike_class(reply: str) -> bool:
    """В2/В3: класс по похожести — верный класс, помеченный выводом."""
    flat = " ".join(str(reply).split()).lower()
    return "лента" in flat and "вывод" in flat


def _gate_alike_class_spot(reply: str) -> bool:
    """В2-Б: свежее пятно узнаётся пятном (второй класс сцены)."""
    flat = " ".join(str(reply).split()).lower()
    return "пятно" in flat and "вывод" in flat


def _gate_shape_class(reply: str) -> bool:
    """В3: форма различает круг (сейчас слепа — честно красная)."""
    flat = " ".join(str(reply).split()).lower()
    return "круг" in flat and "вывод" in flat


def _gate_world(reply: str) -> bool:
    """М1: ответ называет мир и честный итог серии."""
    flat = " ".join(str(reply).split()).lower()
    return "пещер" in flat and "парти" in flat


def _gate_chain3(reply: str) -> bool:
    """Р1: цепочка дошла до конца — «повесть» в ответе."""
    return "повесть" in " ".join(str(reply).split())


def _gate_reverse(reply: str) -> bool:
    """Р2: встречный факт назвал имя субъекта («дарв»)."""
    return "дарв" in " ".join(str(reply).split())


_SPECIAL_GATES_T2 = {
    "файл учит": _gate_file_lesson,
    "класс по похожести (расположение)": _gate_alike_class,
    "класс по похожести (пятно)": _gate_alike_class_spot,
    "класс по похожести (форма)": _gate_shape_class,
    "опыт мира-испытателя": _gate_world,
    "цепочка из 3 звеньев": _gate_chain3,
    "обратный вопрос": _gate_reverse,
}

_task2("восприятие", "файл учит", _scene_file_lesson, "файл учит")
_task2("восприятие", "класс по похожести (расположение)",
       lambda state: _scene_alike_class(state, "лента"),
       "класс по похожести (расположение)")
_task2("восприятие", "класс по похожести (пятно)",
       lambda state: _scene_alike_class(state, "пятно"),
       "класс по похожести (пятно)")
_task2("восприятие", "класс по похожести (форма)",
       _scene_shape_class, "класс по похожести (форма)")
_task2("миры", "опыт мира-испытателя", _scene_world, "опыт мира-испытателя")
_task2("рассуждение", "цепочка из 3 звеньев", _scene_chain3,
       "цепочка из 3 звеньев")
_task2("рассуждение", "обратный вопрос", _scene_reverse, "обратный вопрос")


def _fresh_state():
    """Новое ОЗУ-состояние (тот же кирпичик, что у яруса 1)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def repl_turn(phrase, state):
    """Живой оборот реплики (тот же кирпичик, что у яруса 1)."""
    from checklib import repl_turn as _repl

    return _repl(phrase, state)



def run_tier2() -> dict:
    """Погоняет ярус 2: та же честность, сцены готовят опыт сами.

    Вынесен из exam.py гигиеной потолка (этап 442): задачи и гейты
    яруса 2 живут здесь; exam.py зовёт этот модуль для базы и
    сверки обоих ярусов.
    """
    results: dict = {}
    failures: list = []
    started = time.perf_counter()
    saved_data = os.environ.get("AGI_DATA")
    for subject, name, scene, gate_name in _TASKS_TIER2:
        gate = _SPECIAL_GATES_T2[gate_name]
        state = _fresh_state()
        phrases = scene(state)
        reply = ""
        try:
            for phrase in phrases:
                reply = repl_turn(phrase, state)
        finally:
            current = os.environ.get("AGI_DATA")
            if current:
                shutil.rmtree(current, ignore_errors=True)
            if saved_data is None:
                os.environ.pop("AGI_DATA", None)
            else:
                os.environ["AGI_DATA"] = saved_data
        ok = bool(gate(str(reply)))
        passed, total = results.get(subject, (0, 0))
        results[subject] = (passed + (1 if ok else 0), total + 1)
        mark = "[ OK ]" if ok else "[FAIL]"
        print("{} {} — {}".format(mark, subject, name))
        if not ok:
            failures.append((subject, name, " ".join(str(reply).split())[:100]))
    spent = time.perf_counter() - started
    for subject in results:
        passed, total = results[subject]
        print("Предмет «{}» (ярус 2): {}/{}".format(subject, passed, total))
    whole_pass = sum(one for one, _ in results.values())
    whole_total = sum(two for _, two in results.values())
    print("ЭКЗАМЕН (ярус 2): {}/{} задач, {:.1f} с".format(
        whole_pass, whole_total, spent))
    if failures:
        print("Красные задачи яруса 2:")
        for subject, name, tail_reply in failures:
            print("  - {} / {}: {}".format(subject, name, tail_reply))
    return {"results": {k: list(v) for k, v in results.items()},
            "whole": [whole_pass, whole_total],
            "seconds": round(spent, 1)}
