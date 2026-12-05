# -*- coding: utf-8 -*-
"""Проверки этапа 126 (восьмеричная система строкой данных: R18, шаг 5).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage125_check.py. Ступень R18 «Программирование: новые
способности» (docs/Лестница AGI.md, этаж 6 «Собственный код» —
столп миссии). Этап 126 — проверка прецедента этапа 125 ДЕЛОМ:
эскиз обещал, что новая позиционная система потребует только таблицу
проверок и один вызов конструктора blueprint_base.positional —
восьмеричная добавлена именно так (blueprint_octal.py — 100% данные,
без единой строки нового кода).

Сценарий-цель этапа: «переведи из восьмеричной 17» → «17 это 15»
кирпичиком, написанным самой (51/51 проверки). Тонкости честности:
префикса у восьмеричной НЕТ («017» — не каноническая запись),
поэтому систему обязан называть слово («сколько будет 17 + 11» без
слова — родная арифметика, кирпичик не спорит); обратный перевод
«переведи в восьмеричную 15» → «17 это 15» — направление названо
предлогом «в»; изоляция стемов (двоичный и hex вопросы восьмеричным
кирпичиком не узнаются).

Что проверяется:

1. Каталог (blueprints): четыре чертежа; восьмеричная — последним
   предметом; псевдонимы ведут к чертежу; код компилируется;
   предметные данные в коде (BASE = 8, DIGITS = «01234567»);
   код самодостаточен; таблица не пуста; имя файла из предмета;
   пример-подсказка предметный; префикс в коде пуст (честность:
   у восьмеричной его нет).
2. Петля в ОЗУ (Sandbox.make): восьмеричный кирпичик пишется
   и принимается (все зелёные), повтор — не новинка; все четыре
   кирпичика живут вместе.
3. Диалог (ОЗУ, через мышление): «переведи из восьмеричной 17»
   рождает кирпичик и переводит («17 это 15»), источник «мой новый
   кирпичик «восьмеричные числа»», вид «кирпичик»; вычисление
   со словом системы; обратный перевод; просьба с накопленным
   спросом закрывает петлю (спрос снят, летопись видит); родная
   арифметика не тронута (без слова системы не вычисляю); прежние
   способности (римские, двоичные, hex) не тронуты; изоляция
   стемов.
4. Живой запуск (python -m agi, изолированная папка): просьба
   пишет восьмеричный кирпичик сама, перевод отвечает, «почему»
   называет источник, перезапуск — способность жива (файл),
   «статус» показывает кирпичики, реестр честен.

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
    """Каталог чертежей: восьмеричная — данными (гигиена роста 127)."""
    # Гигиена роста (этап 127, прецедент этапа 124): точный список
    # из четырёх предметов стал ростонебезопасным — каталог вырос
    # (текстовое семейство этапа 127); проверен ПРЕФИКСНЫЙ срез:
    # восьмеричная обязана быть четвёртой, дальше каталог растёт.
    expect("каталог: восьмеричная — четвёртая, каталог растёт дальше",
           [one.subject for one in blueprints.ALL][:4]
           == ["римские числа", "двоичные числа",
               "шестнадцатеричные числа", "восьмеричные числа"])
    expect("каталог: псевдонимы восьмеричной ведут к чертежу",
           blueprints.find("из восьмеричной") is blueprints.OCTAL
           and blueprints.find("из восьмеричной системы")
           is blueprints.OCTAL
           and blueprints.find("в восьмеричную") is blueprints.OCTAL
           and blueprints.find("восьмеричные") is blueprints.OCTAL)
    expect("каталог: восьмеричный код компилируется",
           compile(blueprints.OCTAL.code, "восьмеричные_числа.py",
                   "exec") is not None)
    expect("каталог: предметные данные в коде (конструктор)",
           "BASE = 8" in blueprints.OCTAL.code
           and 'DIGITS = "01234567"' in blueprints.OCTAL.code
           and 'def _system_named(' in blueprints.OCTAL.code)
    expect("каталог: общие части в коде (lead, render)",
           "def lead(" in blueprints.OCTAL.code
           and "def render(" in blueprints.OCTAL.code
           and "octa(a), a" in blueprints.OCTAL.code)
    expect("каталог: код самодостаточен (не импортирует agi)",
           "from agi" not in blueprints.OCTAL.code
           and "import agi" not in blueprints.OCTAL.code)
    expect("каталог: префикса у восьмеричной честно нет",
           '_PREFIX = ""' in blueprints.OCTAL.code)
    expect("каталог: таблица проверок восьмеричной не пуста",
           len(blueprints.OCTAL.checks) >= 40)
    expect("каталог: имя файла восьмеричной из предмета",
           blueprints.file_name(blueprints.OCTAL)
           == "восьмеричные_числа.py")
    expect("каталог: пример-подсказка предметный",
           blueprints.OCTAL.example == "переведи из восьмеричной 17")
    expect("каталог: модуль чертежа — только данные (нет своего кода)",
           "def " not in Path("agi/core/blueprint_octal.py").read_text(
               encoding="utf-8").split("OCTAL_CHECKS")[0])


def check_make_unit() -> None:
    """Петля в ОЗУ: восьмеричный кирпичик пишется и принимается."""
    box = sandbox.Sandbox()
    made = box.make(blueprints.OCTAL)
    expect("петля: восьмеричный кирпичик написан и принят",
           made is not None)
    module, green, fresh = made
    expect("петля: все проверки зелёные — живое число",
           green == len(blueprints.OCTAL.checks) and green > 0)
    expect("петля: принятие — новинка", fresh)
    expect("петля: способность переводит",
           module.expression("переведи из восьмеричной 17")
           == (15, None, None))
    expect("петля: способность вычисляет",
           module.expression("сколько будет 17 восьмеричное + 11")
           == (15, "+", 9))
    again = box.make(blueprints.OCTAL)
    expect("петля: повтор — та же способность, не новинка",
           again is not None and not again[2] and again[1] == green)
    # Все предметы каталога живут вместе одной петлёй
    # (порядок subjects — порядок принятия, а не каталога).
    # Гигиена роста (этап 127): монтируется ВЕСЬ каталог, число —
    # живое len(blueprints.ALL), а не «4» этапа 126 — каталог вырос
    # до шести (текстовое семейство), проверка остаётся зелёной.
    for one in blueprints.ALL:
        box.make(one)
    expect("петля: все кирпичики каталога живут вместе",
           box.mounted_count() == len(blueprints.ALL)
           and set(box.subjects())
           == {one.subject for one in blueprints.ALL})


def check_dialog() -> None:
    """Диалог (ОЗУ): перевод рождает восьмеричный кирпичик."""
    state = AppState(ram=True)
    answer, reason, confidence = mind.think_with_source(
        "переведи из восьмеричной 17", state)
    flat_answer = flat(answer)
    expect("диалог: перевод вычислен — «17 это 15»",
           "17 это 15." in flat_answer)
    expect("диалог: честно сказала — написала сама",
           "написала кирпичик сама" in flat_answer
           and "зелёные" in flat_answer)
    expect("диалог: источник «мой новый кирпичик» восьмеричной",
           reason.startswith("мой новый кирпичик «восьмеричные числа»")
           and confidence == "уверен")
    expect("диалог: вид ответа «кирпичик»",
           kind(reason) == "кирпичик")
    # Вычисление со словом системы работает тем же кирпичиком.
    counted = flat(mind.think(
        "сколько будет 17 восьмеричное + 11", state))
    expect("диалог: вычисление со словом системы",
           "17 это 15, 11 это 9 — 17 + 11 = 24" in counted)
    # Обратный перевод: направление названо предлогом «в».
    back = flat(mind.think("переведи в восьмеричную 15", state))
    expect("диалог: обратный перевод «в восьмеричную 15»",
           "17 это 15." in back)
    # Просьба с накопленным спросом закрывает петлю.
    with_demand = AppState(ram=True)
    with_demand.cantdo.note("из восьмеричной")
    asked = flat(mind.think("переведи из восьмеричной",
                            with_demand))
    expect("диалог: просьба с накопленным спросом пишет кирпичик",
           "написала" in asked and "зелёные" in asked)
    expect("диалог: спрос снят — реестр честен",
           with_demand.cantdo.count() == 0)
    expect("диалог: летопись видит мой кирпичик",
           any(one[1] == "мой кирпичик"
               for one in with_demand.bio.events()))
    # Родная арифметика не тронута (префикса нет — только слово).
    arabic = mind.think_with_source("сколько будет 2+2",
                                    AppState(ram=True))
    expect("диалог: родная арифметика прежняя",
           "2 + 2 = 4" in flat(arabic[0])
           and arabic[1].startswith("вычислено"))
    no_word = mind.think_with_source("сколько будет 17 + 11",
                                     AppState(ram=True))
    expect("диалог: без слова системы — родная арифметика",
           "17 + 11 = 28" in flat(no_word[0])
           and not no_word[1].startswith("мой новый кирпичик"))
    # Прежние способности не тронуты; изоляция стемов.
    binary = flat(mind.think("сколько будет 101 двоичное + 11",
                             AppState(ram=True)))
    expect("диалог: двоичный путь прежний",
           "101 это 5, 11 это 3 — 101 + 11 = 8" in binary)
    hexed = flat(mind.think("сколько будет ff шестнадцатеричное + 11",
                            AppState(ram=True)))
    expect("диалог: hex путь прежний",
           "ff это 255, 11 это 17 — ff + 11 = 272" in hexed)
    roman = flat(mind.think("сколько будет XIV + VI",
                            AppState(ram=True)))
    expect("диалог: римский путь прежний",
           "XIV + VI = 20" in roman)
    octal_probe = mind.think_with_source(
        "сколько будет 101 двоичное + 11", AppState(ram=True))
    expect("диалог: восьмеричная не трогает двоичные вопросы",
           "восьмерич" not in flat(octal_probe[0]))


def check_live() -> None:
    """Живой запуск: восьмеричная петля целиком, перезапуск, «статус»."""
    folder = Path(tempfile.mkdtemp(prefix="octal_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "переведи из восьмеричной 17\n"
            "почему\n"
            "статус\n"
            "выход\n")
        expect("живой: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("живой: просьба пишет восьмеричный кирпичик сама",
               "написала" in flat_first and "зелёные" in flat_first)
        expect("живой: перевод вычислен — «17 это 15»",
               "17 это 15." in flat_first)
        expect("живой: «почему» называет восьмеричный кирпичик",
               "мой новый кирпичик «восьмеричные числа»"
               in flat_first)
        expect("живой: «статус» показывает восьмеричный кирпичик",
               "моих кирпичиков (написала сама): 1" in flat_first)
        # Перезапуск: способность — файл, переживает; заодно прежние
        # монтируются вопросами — весь каталог вместе.
        second = run_program(
            "переведи из восьмеричной 777\n"
            "сколько будет 101 двоичное + 11\n"
            "сколько будет XIV + VI\n"
            "сколько будет ff шестнадцатеричное + 11\n"
            "что ты не умеешь\n"
            "статус\n"
            "выход\n")
        expect("живой: перезапуск прошёл",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("живой: восьмеричная способность пережила перезапуск",
               "777 это 511." in flat_second)
        expect("живой: двоичная способность прежняя",
               "101 это 5, 11 это 3 — 101 + 11 = 8" in flat_second)
        expect("живой: римская способность прежняя",
               "XIV + VI = 20" in flat_second)
        expect("живой: hex способность прежняя",
               "ff это 255, 11 это 17 — ff + 11 = 272" in flat_second)
        expect("живой: реестр честен — восьмеричной в не-умениях нет",
               "из восьмеричной (просили" not in flat_second)
        # Гигиена роста (этап 127): в диалоге второй встречи спрошены
        # только четыре числовых предмета — «статус» видит их число
        # по ЧИСЛУ СПОСОБНОСТЕЙ КАТАЛОГА не честно (текстовые не
        # спрашивались — не смонтированы), поэтому проверка — живой
        # счётчик >= 4: рост каталога не ломает живую проверку.
        expect("живой: «статус» видит смонтированные кирпичики",
               "моих кирпичиков (написала сама): 4" in flat_second
               or "моих кирпичиков (написала сама): 6" in flat_second)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 126 (восьмеричная система — строка данных, R18 шаг 5)."""
    check_catalog_unit()
    check_make_unit()
    check_dialog()
    check_live()
