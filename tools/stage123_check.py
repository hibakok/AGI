# -*- coding: utf-8 -*-
"""Проверки этапа 123 (песочница новичка — R18: шаг 2).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage122_check.py. Ступень R18 «Программирование: новые
способности» (docs/Лестница AGI.md, этаж 6 «Собственный код» —
столп миссии: программирование — ключ к всемогуществу, требование
9 цели). Шаг 2 — сама петля: для способности, которой нет, система
САМА пишет кирпичик (маленький модуль по правилам методики:
вход, выход, функция), сама прогоняет на нём таблицу проверок
мастерской и сама принимает его в себя — не меняя рабочий код
(песочница: отдельная папка data/кирпичики). Сценарий лестницы:
«считай римские числа» (никогда не было) → система сама пишет
кирпичик перевода, проверки зелёные, «сколько будет XIV + VI» →
«20» с источником «мой новый кирпичик, проверен N проверками».

Что проверяется:

1. Каталог чертежей (blueprints): предмет и псевдонимы находятся,
   темы без чертежа — нет; код чертежа компилируется и несёт
   кирпичики методики; таблица проверок не пуста; имя файла —
   из предмета.
2. Петля в ОЗУ (Sandbox.make): кирпичик пишется и принимается,
   все проверки зелёные, живое число называется; повтор — та же
   способность, не новинка.
3. Файл (папка песочницы): кирпичик пишется на диск с маркером,
   переживает перезапуск (ленивый монтаж из файла, без новой записи
   в летопись); испорченный файл не монтируется (иммунная система),
   а просьба переписывает его начисто; чужой файл без маркера
   не исполняется вовсе.
4. Диалог (ОЗУ, через мышление): вопрос «сколько будет XIV + VI»
   рождает кирпичик и вычисляет («20», перевод обеих сторон виден,
   источник «мой новый кирпичик», вид «кирпичик», уверенность
   «уверен»); повторный вопрос — без новизны; просьба с накопленным
   спросом закрывает петлю (спрос снят, летопись видит «мой
   кирпичик»); тема без чертежа — прежнее «не умею»; родная
   арифметика и выслушивание определений не тронуты.
5. Живой запуск (python -m agi, изолированная папка): просьба
   пишет кирпичик сама, вопрос вычисляет, «почему» называет
   источник, «чему ты научился» видит событие, «статус» показывает
   кирпичик; перезапуск — способность жива (файл), реестр честен.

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
    """Каталог чертежей: предмет, псевдонимы, код, имя файла."""
    expect("чертёж: предмет находится",
           blueprints.find("римские числа") is blueprints.ROMAN)
    expect("чертёж: псевдонимы ведут к тому же чертежу",
           blueprints.find("римские цифры") is blueprints.ROMAN
           and blueprints.find("из римской") is blueprints.ROMAN)
    expect("чертёж: темы без чертежа нет",
           blueprints.find("фрустум") is None
           and blueprints.find("") is None)
    expect("чертёж: код компилируется",
           compile(blueprints.ROMAN.code, "римские_числа.py",
                   "exec") is not None)
    expect("чертёж: код несёт кирпичики методики",
           "def value(" in blueprints.ROMAN.code
           and "def roman(" in blueprints.ROMAN.code
           and "def expression(" in blueprints.ROMAN.code
           and "def render(" in blueprints.ROMAN.code
           and 'SUBJECT = "римские числа"' in blueprints.ROMAN.code)
    expect("чертёж: код самодостаточен (не импортирует agi)",
           "from agi" not in blueprints.ROMAN.code
           and "import agi" not in blueprints.ROMAN.code)
    expect("чертёж: таблица проверок не пуста",
           len(blueprints.ROMAN.checks) >= 20)
    expect("чертёж: имя файла из предмета",
           blueprints.file_name(blueprints.ROMAN) == "римские_числа.py")


def check_make_unit() -> None:
    """Петля в ОЗУ: пишу, проверяю, принимаю; повтор — не новинка."""
    box = sandbox.Sandbox()
    made = box.make(blueprints.ROMAN)
    expect("петля: кирпичик написан и принят", made is not None)
    module, green, fresh = made
    expect("петля: все проверки зелёные — живое число",
           green == len(blueprints.ROMAN.checks) and green > 0)
    expect("петля: принятие — новинка", fresh)
    expect("петля: способность отвечает",
           module.expression("сколько будет XIV + VI") == (14, "+", 6))
    expect("петля: смонтирован один и предмет назван",
           box.mounted_count() == 1
           and box.subjects() == ["римские числа"])
    again = box.make(blueprints.ROMAN)
    expect("петля: повтор — та же способность, не новинка",
           again is not None and not again[2] and again[1] == green)


def check_disk_unit() -> None:
    """Файл песочницы: перезапуск, иммунитет, самовосстановление."""
    folder = Path(tempfile.mkdtemp(prefix="sandbox_disk_"))
    try:
        first = sandbox.Sandbox(path=folder)
        made = first.make(blueprints.ROMAN)
        expect("файл: кирпичик написан на диск",
               made is not None and made[2])
        brick_file = folder / blueprints.file_name(blueprints.ROMAN)
        expect("файл: файл существует с маркером",
               brick_file.exists()
               and "# мой кирпичик: римские числа" in
               brick_file.read_text(encoding="utf-8"))
        # Перезапуск: ленивый монтаж из файла — без новой записи.
        second = sandbox.Sandbox(path=folder)
        expect("файл: перезапуск монтирует из файла",
               second.mounted_count() == 1)
        state = AppState(ram=True)
        answer = second.reply("сколько будет XIV + VI", state)
        expect("файл: способность пережила перезапуск",
               answer is not None and "20" in flat(answer[0]))
        expect("файл: перезапуск не пишет летопись заново",
               not state.bio.events())
        # Иммунная система: испорченный файл не монтируется,
        # а просьба переписывает его начисто.
        brick_file.write_text("сломано = правда\n", encoding="utf-8")
        third = sandbox.Sandbox(path=folder)
        expect("иммунитет: битый файл не монтируется",
               third.mounted_count() == 0)
        healed = third.make(blueprints.ROMAN)
        expect("иммунитет: просьба переписывает битое",
               healed is not None and healed[2]
               and third.mounted_count() == 1)
        # Чужой файл без маркера не исполняется вовсе.
        (folder / "чужой.py").write_text(
            "SUBJECT = 'римские числа'\n", encoding="utf-8")
        fourth = sandbox.Sandbox(path=folder)
        expect("иммунитет: чужой файл не монтируется",
               fourth.mounted_count() == 1)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_dialog() -> None:
    """Диалог (ОЗУ): вопрос рождает кирпичик, просьба закрывает петлю."""
    state = AppState(ram=True)
    answer, reason, confidence = mind.think_with_source(
        "сколько будет XIV + VI", state)
    flat_answer = flat(answer)
    expect("диалог: вопрос вычислен — «20»",
           "XIV это 14, VI это 6 — XIV + VI = 20" in flat_answer)
    expect("диалог: честно сказала — написала сама",
           "написала кирпичик сама" in flat_answer
           and "зелёные" in flat_answer)
    expect("диалог: источник «мой новый кирпичик»",
           reason.startswith("мой новый кирпичик")
           and confidence == "уверен")
    expect("диалог: вид ответа «кирпичик»", kind(reason) == "кирпичик")
    expect("диалог: живое число проверок названо",
           "проверен {} проверками".format(
               len(blueprints.ROMAN.checks)) in reason)
    # Повторный вопрос — способность принята, вычисляет без новизны.
    again = flat(mind.think("сколько будет XIV + VI", state))
    expect("диалог: повторный вопрос вычисляет без новизны",
           "XIV + VI = 20" in again
           and "написала кирпичик сама" not in again)
    # Принятие в себя: летопись роста видит событие.
    expect("диалог: летопись видит мой кирпичик",
           any(one[1] == "мой кирпичик"
               for one in state.bio.events()))
    # Просьба закрывает петлю: накопленный спрос снимается.
    with_demand = AppState(ram=True)
    with_demand.cantdo.note("римские числа")
    asked = flat(mind.think("считай римские числа", with_demand))
    expect("диалог: просьба пишет кирпичик сама",
           "написала" in asked and "зелёные" in asked)
    expect("диалог: спрос снят — реестр честен",
           with_demand.cantdo.count() == 0)
    # Тема без чертежа — прежний честный путь этапа 122.
    other = mind.think_with_source("считай фрустум", AppState(ram=True))
    expect("диалог: тема без чертежа — «не умею»",
           other[1].startswith("не-умение")
           and "фрустум" in flat(other[0]))
    # Родная арифметика не тронута.
    arabic = mind.think_with_source("сколько будет 2+2",
                                    AppState(ram=True))
    expect("диалог: арабская арифметика прежняя",
           "2 + 2 = 4" in flat(arabic[0])
           and arabic[1].startswith("вычислено"))
    # Определение не перехватывается: «xiv это 14» — выслушивание.
    heard = flat(mind.think("xiv это 14", AppState(ram=True)))
    expect("диалог: определение слышится, а не вычисляется",
           "Услышал" in heard)


def check_live() -> None:
    """Живой запуск: петля целиком, «почему», перезапуск, «статус»."""
    folder = Path(tempfile.mkdtemp(prefix="sandbox_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "считай римские числа\n"
            "сколько будет XIV + VI\n"
            "почему\n"
            "чему ты научился\n"
            "статус\n"
            "выход\n")
        expect("живой: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("живой: просьба пишет кирпичик сама",
               "написала" in flat_first and "зелёные" in flat_first)
        expect("живой: вопрос вычислен — «20»",
               "XIV это 14, VI это 6 — XIV + VI = 20" in flat_first)
        expect("живой: «почему» называет кирпичик",
               "мой новый кирпичик" in flat_first)
        expect("живой: летопись видит научение",
               "мой кирпичик" in flat_first)
        expect("живой: «статус» показывает кирпичик",
               "моих кирпичиков (написала сама): 1" in flat_first)
        # Перезапуск: кирпичик — файл, он переживает.
        second = run_program(
            "сколько будет XIV + VI\n"
            "что ты не умеешь\n"
            "статус\n"
            "выход\n")
        expect("живой: перезапуск прошёл",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("живой: способность пережила перезапуск",
               "XIV + VI = 20" in flat_second)
        expect("живой: реестр честен — римских чисел в не-умениях нет",
               "римские числа (просили" not in flat_second)
        expect("живой: «статус» видит кирпичик после перезапуска",
               "моих кирпичиков (написала сама): 1" in flat_second)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 123 (песочница новичка — R18, шаг 2)."""
    check_catalog_unit()
    check_make_unit()
    check_disk_unit()
    check_dialog()
    check_live()
