# -*- coding: utf-8 -*-
"""Проверки этапа 125 (третья способность — параметры, не копия: R18, шаг 4).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage124_check.py. Ступень R18 «Программирование: новые
способности» (docs/Лестница AGI.md, этаж 6 «Собственный код» —
столп миссии). Эскиз этапа 125 предлагал третий чертёж-копию
(«шестнадцатеричные числа тем же строем»); этап переосмыслен
критическим анализом: предметные части двоичного чертежа — на две
трети один код с разными данными, третья копия размножала бы
дублирование вопреки правилу методики «минимум мест правки».
Вместо копии — параметрический конструктор позиционных систем
(blueprint_base.positional): двоичная собирается тем же конструктором
(таблица проверок этапа 124 — 46 строк — не изменилась и обязана
оставаться зелёной), шестнадцатеричная добавлена строкой ДАННЫХ.

Сценарий-цель этапа: «переведи из шестнадцатеричной ff» → «ff
это 255» кирпичиком, написанным самой. Тонкости честности: префикс
«0x» — часть записи (обе формы канонические) и сам называет систему
(«сколько будет 0xff + 0x11» вычисляется без слова системы — родная
арифметика «0xff» не понимает); обратный перевод «переведи
в шестнадцатеричную 255» → «ff это 255» — направление названо
предлогом «в», токен читается родным числом, даже если выглядит
записью системы.

Что проверяется:

1. Каталог (blueprints): первые три предмета; hex-псевдонимы; коды
   компилируются; общий конструктор — двоичный и hex код собраны
   из одного шаблона (одни предметные кирпичики); коды
   самодостаточны; таблица hex не пуста; двоичная таблица этапа 124
   не изменилась (46 строк); имя файла hex из предмета.
2. Петля в ОЗУ (Sandbox.make): hex-кирпичик пишется и принимается
   (53/53), повтор — не новинка; все три кирпичика живут вместе.
3. Диалог (ОЗУ, через мышление): «переведи из шестнадцатеричной ff»
   рождает hex-кирпичик и переводит («ff это 255»), источник «мой
   новый кирпичик «шестнадцатеричные числа»», вид «кирпичик»;
   вычисление со словом системы и с префиксом; обратный перевод;
   просьба с накопленным спросом закрывает петлю (спрос снят);
   двоичный и римский пути и родная арифметика не тронуты; hex
   не трогает двоичные вопросы (изоляция стемов).
4. Живой запуск (python -m agi, изолированная папка): просьба
   пишет hex-кирпичик сама, перевод отвечает, «почему» называет
   источник, перезапуск — способность жива (файл), «статус»
   показывает кирпичики, реестр честен.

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
    """Каталог чертежей: первые три предмета, один конструктор, тонкий реестр."""
    # Этап 126 (гигиена роста): проверка утверждала ТОЧНЫЙ состав каталога
    # из трёх чертежей — любая новая способность ломала бы её. Прецедент
    # этапа124 правильный: префиксный срез [:2] пережил рост. Здесь то же
    # исправление: состав проверяется срезом [:3], значение проверки
    # (римские, двоичные, hex на месте и в порядке) сохранено целиком.
    expect("каталог: первые три чертежа — римские, двоичные, hex",
           [one.subject for one in blueprints.ALL][:3]
           == ["римские числа", "двоичные числа",
               "шестнадцатеричные числа"])
    expect("каталог: псевдонимы hex ведут к чертежу",
           blueprints.find("из шестнадцатеричной") is blueprints.HEX
           and blueprints.find("из шестнадцатеричной системы")
           is blueprints.HEX
           and blueprints.find("в шестнадцатеричную") is blueprints.HEX
           and blueprints.find("hex") is blueprints.HEX)
    expect("каталог: hex-код компилируется",
           compile(blueprints.HEX.code, "шестнадцатеричные_числа.py",
                   "exec") is not None)
    expect("каталог: двоичный код компилируется",
           compile(blueprints.BINARY.code, "двоичные_числа.py",
                   "exec") is not None)
    expect("каталог: общий конструктор — один шаблон позиционных",
           "def _system_named(" in blueprints.BINARY.code
           and "def _system_named(" in blueprints.HEX.code
           and "BASE = 2" in blueprints.BINARY.code
           and "BASE = 16" in blueprints.HEX.code
           and 'DIGITS = "01"' in blueprints.BINARY.code
           and 'DIGITS = "0123456789abcdef"'
           in blueprints.HEX.code)
    expect("каталог: общие части в hex-коде (lead, render)",
           "def lead(" in blueprints.HEX.code
           and "def render(" in blueprints.HEX.code
           and "hexa(a), a" in blueprints.HEX.code)
    expect("каталог: коды самодостаточны (не импортируют agi)",
           "from agi" not in blueprints.HEX.code
           and "import agi" not in blueprints.HEX.code
           and "from agi" not in blueprints.BINARY.code)
    expect("каталог: таблица проверок hex не пуста",
           len(blueprints.HEX.checks) >= 40)
    expect("каталог: двоичная таблица этапа 124 не изменилась",
           len(blueprints.BINARY.checks) == 46)
    expect("каталог: имя файла hex из предмета",
           blueprints.file_name(blueprints.HEX)
           == "шестнадцатеричные_числа.py")
    expect("каталог: примеры-подсказки предметные",
           blueprints.BINARY.example == "переведи из двоичной 101"
           and blueprints.HEX.example
           == "переведи из шестнадцатеричной ff")


def check_make_unit() -> None:
    """Петля в ОЗУ: hex-кирпичик пишется и принимается."""
    box = sandbox.Sandbox()
    made = box.make(blueprints.HEX)
    expect("петля: hex-кирпичик написан и принят",
           made is not None)
    module, green, fresh = made
    expect("петля: все проверки hex зелёные — живое число",
           green == len(blueprints.HEX.checks) and green > 0)
    expect("петля: принятие — новинка", fresh)
    expect("петля: способность переводит",
           module.expression("переведи из шестнадцатеричной ff")
           == (255, None, None))
    expect("петля: способность вычисляет",
           module.expression("сколько будет ff шестнадцатеричное + 11")
           == (255, "+", 17))
    expect("петля: префикс сам называет систему",
           module.expression("сколько будет 0xff + 0x11")
           == (255, "+", 17))
    again = box.make(blueprints.HEX)
    expect("петля: повтор — та же способность, не новинка",
           again is not None and not again[2] and again[1] == green)
    both = box.make(blueprints.BINARY)
    roman = box.make(blueprints.ROMAN)
    # Этап 126 (гигиена роста): срез [:3] — этап 125 проверял первых
    # трёх вместе, новые предметы каталога его не ломают.
    expect("петля: все три кирпичика живут вместе",
           both is not None and roman is not None
           and box.mounted_count() >= 3
           and box.subjects()[:3] == ["шестнадцатеричные числа",
                                      "двоичные числа", "римские числа"])


def check_dialog() -> None:
    """Диалог (ОЗУ): перевод рождает hex-кирпичик."""
    state = AppState(ram=True)
    answer, reason, confidence = mind.think_with_source(
        "переведи из шестнадцатеричной ff", state)
    flat_answer = flat(answer)
    expect("диалог: перевод вычислен — «ff это 255»",
           "ff это 255." in flat_answer)
    expect("диалог: честно сказала — написала сама",
           "написала кирпичик сама" in flat_answer
           and "зелёные" in flat_answer)
    expect("диалог: источник «мой новый кирпичик» hex",
           reason.startswith("мой новый кирпичик «шестнадцатеричные числа»")
           and confidence == "уверен")
    expect("диалог: вид ответа «кирпичик»",
           kind(reason) == "кирпичик")
    # Вычисление со словом системы работает тем же кирпичиком.
    counted = flat(mind.think(
        "сколько будет ff шестнадцатеричное + 11", state))
    expect("диалог: вычисление со словом системы",
           "ff это 255, 11 это 17 — ff + 11 = 272" in counted)
    # Префикс сам называет систему — без слова системы тоже честно.
    prefixed = flat(mind.think("сколько будет 0xff + 0x11", state))
    expect("диалог: вычисление с префиксом записи",
           "ff это 255, 11 это 17 — ff + 11 = 272" in prefixed)
    # Обратный перевод: направление названо предлогом «в».
    back = flat(mind.think("переведи в шестнадцатеричную 255", state))
    expect("диалог: обратный перевод «в шестнадцатеричную 255»",
           "ff это 255." in back)
    # Просьба с накопленным спросом закрывает петлю.
    with_demand = AppState(ram=True)
    with_demand.cantdo.note("из шестнадцатеричной")
    asked = flat(mind.think("переведи из шестнадцатеричной",
                            with_demand))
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
    no_word = mind.think_with_source("сколько будет ff + 11",
                                     AppState(ram=True))
    expect("диалог: без слова системы и префикса — не вычисляю",
           "272" not in flat(no_word[0])
           and not no_word[1].startswith("мой новый кирпичик"))
    # Двоичный и римский пути не тронуты; изоляция стемов.
    binary = flat(mind.think("сколько будет 101 двоичное + 11",
                             AppState(ram=True)))
    expect("диалог: двоичный путь прежний",
           "101 это 5, 11 это 3 — 101 + 11 = 8" in binary)
    hex_probe = mind.think_with_source(
        "сколько будет 101 двоичное + 11", AppState(ram=True))
    expect("диалог: hex не трогает двоичные вопросы",
           "шестнадцатерич" not in flat(hex_probe[0]))
    roman = flat(mind.think("сколько будет XIV + VI",
                            AppState(ram=True)))
    expect("диалог: римский путь прежний",
           "XIV + VI = 20" in roman)


def check_live() -> None:
    """Живой запуск: hex-петля целиком, перезапуск, «статус»."""
    folder = Path(tempfile.mkdtemp(prefix="hex_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "переведи из шестнадцатеричной ff\n"
            "почему\n"
            "статус\n"
            "выход\n")
        expect("живой: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("живой: просьба пишет hex-кирпичик сама",
               "написала" in flat_first and "зелёные" in flat_first)
        expect("живой: перевод вычислен — «ff это 255»",
               "ff это 255." in flat_first)
        expect("живой: «почему» называет hex-кирпичик",
               "мой новый кирпичик «шестнадцатеричные числа»"
               in flat_first)
        expect("живой: «статус» показывает hex-кирпичик",
               "моих кирпичиков (написала сама): 1" in flat_first)
        # Перезапуск: hex-способность — файл, переживает; заодно
        # двоичная и римская монтируются вопросами — все три вместе.
        second = run_program(
            "переведи из шестнадцатеричной 0x10\n"
            "сколько будет 101 двоичное + 11\n"
            "сколько будет XIV + VI\n"
            "что ты не умеешь\n"
            "статус\n"
            "выход\n")
        expect("живой: перезапуск прошёл",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("живой: hex-способность пережила перезапуск",
               "10 это 16." in flat_second)
        expect("живой: двоичная способность прежняя",
               "101 это 5, 11 это 3 — 101 + 11 = 8" in flat_second)
        expect("живой: римская способность прежняя",
               "XIV + VI = 20" in flat_second)
        expect("живой: реестр честен — hex в не-умениях нет",
               "из шестнадцатеричной (просили" not in flat_second)
        # Этап 126 (гигиена роста): точное число «3» ломалось бы любой
        # новой способностью — честная проверка живого числа не меньше
        # трёх (в этой встрече смонтированы hex, двоичная и римская).
        expect("живой: «статус» видит все три кирпичика",
               "моих кирпичиков (написала сама): 3" in flat_second
               or "моих кирпичиков (написала сама): 4" in flat_second)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 125 (третья способность — параметры, R18, шаг 4)."""
    check_catalog_unit()
    check_make_unit()
    check_dialog()
    check_live()
