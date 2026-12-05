# -*- coding: utf-8 -*-
"""Проверки этапа 124 (второй чертёж «из двоичной» — R18: шаг 3).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage123_check.py. Ступень R18 «Программирование: новые
способности» (docs/Лестница AGI.md, этаж 6 «Собственный код» —
столп миссии). Шаг 3 — рост каталога чертежей: способность
«переведи из двоичной» (спрос копится в реестре не-умений с этапа
122 — «из двоичной» звучала в живом сценарии этапа) пишется той
же петлёй «пробел → сама пишу кирпичик → сама проверяю → сама
принимаю»; заодно прецедент сборки чертежей из общих кирпичиков
(brickparts.py: разбор вопроса, показ перевода) и гигиена лимита
строк: каждый чертёж — свой модуль blueprint_<предмет>.py, реестр
blueprints.py — тонкий.

Сценарий-цель этапа: «переведи из двоичной 101» → «101 это 5»
кирпичиком, написанным самой. Тонкость честности: арабские цифры —
родная арифметика (numbers отвечает раньше), вопрос двоичного
кирпичика обязан называть систему явно; родная арифметика
(«сколько будет 2+2», «сколько будет 101 + 11» без слова системы)
не тронута.

Что проверяется:

1. Каталог (blueprints): два чертежа, псевдонимы, код компилируется,
   общие части реально в коде (lead, render), имя файла — из
   предмета; реестр тонкий (класс, поиск, имя файла).
2. Петля в ОЗУ (Sandbox.make): двоичный кирпичик пишется
   и принимается, все проверки зелёные (46/46), повтор — не новинка;
   оба кирпичика живут вместе.
3. Диалог (ОЗУ, через мышление): «переведи из двоичной 101»
   рождает двоичный кирпичик и переводит («101 это 5»), источник
   «мой новый кирпичик «двоичные числа»», вид «кирпичик»; просьба
   «переведи из двоичной» с накопленным спросом закрывает петлю
   (спрос снят); вычисление «сколько будет 101 двоичное + 11»
   работает; родная арифметика и римский путь не тронуты.
4. Живой запуск (python -m agi, изолированная папка): просьба
   пишет двоичный кирпичик сама, перевод отвечает, «почему»
   называет источник, перезапуск — способность жива (файл),
   реестр честен; «статус» показывает 2 кирпичика.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, run_program

from agi.core import blueprints, mind, sandbox
from agi.core.answerkind import kind
from agi.core.state import AppState


def check_catalog_unit() -> None:
    """Каталог чертежей: два первых предмета, общие части, тонкий реестр."""
    expect("каталог: первые два чертежа — римские и двоичные",
           [one.subject for one in blueprints.ALL][:2]
           == ["римские числа", "двоичные числа"])
    expect("каталог: псевдонимы двоичного ведут к чертежу",
           blueprints.find("из двоичной") is blueprints.BINARY
           and blueprints.find("из двоичной системы") is blueprints.BINARY
           and blueprints.find("в двоичную") is blueprints.BINARY
           and blueprints.find("двоичные") is blueprints.BINARY)
    expect("каталог: двоичный код компилируется",
           compile(blueprints.BINARY.code, "двоичные_числа.py",
                   "exec") is not None)
    expect("каталог: общие части в двоичном коде (lead)",
           "def lead(" in blueprints.BINARY.code)
    expect("каталог: общие части в двоичном коде (render)",
           "def render(" in blueprints.BINARY.code
           and "binary(a), a" in blueprints.BINARY.code)
    expect("каталог: код самодостаточен (не импортирует agi)",
           "from agi" not in blueprints.BINARY.code
           and "import agi" not in blueprints.BINARY.code)
    expect("каталог: таблица проверок двоичного не пуста",
           len(blueprints.BINARY.checks) >= 30)
    expect("каталог: имя файла двоичного из предмета",
           blueprints.file_name(blueprints.BINARY)
           == "двоичные_числа.py")
    expect("каталог: пример-подсказка предметная (этап 124)",
           blueprints.ROMAN.example == "сколько будет XIV + VI"
           and blueprints.BINARY.example
           == "переведи из двоичной 101")


def check_make_unit() -> None:
    """Петля в ОЗУ: двоичный кирпичик пишется и принимается."""
    box = sandbox.Sandbox()
    made = box.make(blueprints.BINARY)
    expect("петля: двоичный кирпичик написан и принят",
           made is not None)
    module, green, fresh = made
    expect("петля: все проверки двоичного зелёные — живое число",
           green == len(blueprints.BINARY.checks) and green > 0)
    expect("петля: принятие — новинка", fresh)
    expect("петля: способность переводит",
           module.expression("переведи из двоичной 101") == (5, None, None))
    expect("петля: способность вычисляет",
           module.expression("сколько будет 101 двоичное + 11")
           == (5, "+", 3))
    again = box.make(blueprints.BINARY)
    expect("петля: повтор — та же способность, не новинка",
           again is not None and not again[2] and again[1] == green)
    both = box.make(blueprints.ROMAN)
    expect("петля: оба кирпичика живут вместе",
           both is not None and box.mounted_count() == 2
           and box.subjects() == ["двоичные числа", "римские числа"])


def check_dialog() -> None:
    """Диалог (ОЗУ): перевод рождает двоичный кирпичик."""
    state = AppState(ram=True)
    answer, reason, confidence = mind.think_with_source(
        "переведи из двоичной 101", state)
    flat_answer = flat(answer)
    expect("диалог: перевод вычислен — «101 это 5»",
           "101 это 5." in flat_answer)
    expect("диалог: честно сказала — написала сама",
           "написала кирпичик сама" in flat_answer
           and "зелёные" in flat_answer)
    expect("диалог: источник «мой новый кирпичик» двоичный",
           reason.startswith("мой новый кирпичик «двоичные числа»")
           and confidence == "уверен")
    expect("диалог: вид ответа «кирпичик»",
           kind(reason) == "кирпичик")
    # Вычисление со словом системы работает тем же кирпичиком.
    counted = flat(mind.think("сколько будет 101 двоичное + 11", state))
    expect("диалог: вычисление со словом системы",
           "101 это 5, 11 это 3 — 101 + 11 = 8" in counted)
    # Просьба с накопленным спросом закрывает петлю.
    with_demand = AppState(ram=True)
    with_demand.cantdo.note("из двоичной")
    asked = flat(mind.think("переведи из двоичной", with_demand))
    expect("диалог: просьба с накопленным спросом пишет кирпичик",
           "написала" in asked and "зелёные" in asked)
    expect("диалог: спрос снят — реестр честен",
           with_demand.cantdo.count() == 0)
    expect("диалог: летопись видит мой кирпичик",
           any(one[1] == "мой кирпичик"
               for one in with_demand.bio.events()))
    # Родная арифметика не тронута (честность о родной ветви).
    arabic = mind.think_with_source("сколько будет 2+2",
                                    AppState(ram=True))
    expect("диалог: родная арифметика прежняя",
           "2 + 2 = 4" in flat(arabic[0])
           and arabic[1].startswith("вычислено"))
    no_word = mind.think_with_source("сколько будет 101 + 11",
                                     AppState(ram=True))
    expect("диалог: без слова системы — родная ветвь молчит честно",
           no_word[1].startswith("не-умение")
           or no_word[1].startswith("вычислено")
           or no_word[1].startswith("запасной"))
    # Римский путь не тронут.
    roman = flat(mind.think("сколько будет XIV + VI",
                            AppState(ram=True)))
    expect("диалог: римский путь прежний",
           "XIV + VI = 20" in roman)


def check_live() -> None:
    """Живой запуск: двоичная петля целиком, перезапуск, «статус»."""
    folder = Path(tempfile.mkdtemp(prefix="binary_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "переведи из двоичной 101\n"
            "почему\n"
            "считай римские числа\n"
            "статус\n"
            "выход\n")
        expect("живой: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("живой: просьба пишет двоичный кирпичик сама",
               "написала" in flat_first and "зелёные" in flat_first)
        expect("живой: перевод вычислен — «101 это 5»",
               "101 это 5." in flat_first)
        expect("живой: «почему» называет двоичный кирпичик",
               "мой новый кирпичик «двоичные числа»" in flat_first)
        expect("живой: «статус» показывает оба кирпичика",
               "моих кирпичиков (написала сама): 2" in flat_first)
        # Перезапуск: оба кирпичика — файлы, они переживают.
        second = run_program(
            "переведи из двоичной 1111\n"
            "сколько будет XIV + VI\n"
            "что ты не умеешь\n"
            "статус\n"
            "выход\n")
        expect("живой: перезапуск прошёл",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("живой: двоичная способность пережила перезапуск",
               "1111 это 15." in flat_second)
        expect("живой: римская способность пережила перезапуск",
               "XIV + VI = 20" in flat_second)
        expect("живой: реестр честен — двоичных в не-умениях нет",
               "из двоичной (просили" not in flat_second)
        expect("живой: «статус» видит оба кирпичика после перезапуска",
               "моих кирпичиков (написала сама): 2" in flat_second)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 124 (второй чертёж — R18, шаг 3)."""
    check_catalog_unit()
    check_make_unit()
    check_dialog()
    check_live()
