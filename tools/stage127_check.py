# -*- coding: utf-8 -*-
"""Проверки этапа 127 (текстовые способности: R18, шаг 6).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage126_check.py. Ступень R18 «Программирование: новые
способности» (docs/Лестница AGI.md, этаж 6 «Собственный код» —
столп миссии). Этап 127 — словарь конструкторов растёт за пределы
числовых записей: второй конструктор СЕМЕЙСТВА (blueprint_text.
text_transform — «преобразование текста», этап 125 собрал
«запись числа»), первый предмет «заглавные буквы» и проверка
прецедента делом — второй предмет «перевёрнутые слова» только
данными (таблица проверок, тело make, один вызов). Живые сценарии:
«напиши заглавными мир» → «Мир заглавными — МИР» (21/21),
«переверни слово мир» → «Мир наоборот — рим» (19/19).

Попутно закрыты живые дефекты пути просьбы (критический анализ
этапа 127, cantdo): глагол «переверни» не входил в CANT_DOERS —
просьба уходила в безликий запасной ответ и НЕ копила спрос;
«напиши» съедал слово способа («напиши заглавными мир» копил
выдуманное не-умение «заглавными мир»); глагол просьбы в ответе
подменялся словом «считать» («Писать мир я не умею» о просьбе
«напиши» — выдумка о смысле); KeyError answerwhy при конфликте
«не-умения» с уроками/фактами (незнакомый вид источника ронял
мышление целиком).

Что проверяется:

1. Каталог (blueprints): шесть чертежей; текстовое семейство —
   после числовых; псевдонимы ведут к чертежам; код обоих
   компилируется; предметные данные в коде (глаголы, стем,
   носитель); код самодостаточен; таблицы не пусты; имена файлов
   из предметов; примеры-подсказки предметные; модули чертежей —
   только данные (нет своего кода); песочница понимает оба
   протокола семейств (expression у чисел, ask у текста).
2. Петля в ОЗУ (Sandbox.make): оба текстовых кирпичика пишутся
   и принимаются со всеми зелёными; повтор — не новинка; весь
   каталог (6) живёт вместе.
3. Диалог (ОЗУ, через мышление): «напиши заглавными мир» рождает
   кирпичик и преобразует; носитель «слово» снимается; чужой
   способ («напиши строчными») — честное «не умею» с ПРЕДМЕТОМ
   «строчными» (не «строчными мир»); «переверни слово мир» —
   переворот; повторные просьбы — ответом способности без
   новинки; числовые способности не тронуты; реестр честен
   (принятые не копятся); глагол в «не умею» честный (писать/
   переворачивать, не «считать»); изоляция (текстовые просьбы
   числовыми не узнаются).
4. Гигиена пути просьбы (cantdo + answerwhy): «переверни фразу
   мир» копит спрос (глагол в CANT_DOERS); конфликт «не-умения»
   с уроком не роняет мышление (priority_note с новым видом).
5. Живой запуск (python -m agi, изолированная папка): просьба
   пишет текстовый кирпичик сама, «почему» называет источник,
   перезапуск — способность жива (файл), «статус» показывает,
   реестр честен.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, run_program

from agi.core import answerwhy, blueprints, cantdo, mind, sandbox
from agi.core.state import AppState


def check_catalog_unit() -> None:
    """Каталог: шесть чертежей, текстовое семейство — данными."""
    # Префиксный срез (гигиена этапов 124–126): числовые четыре
    # прежние, текстовые следуют — каталог растёт, не ломая историю.
    expect("каталог: числовые четыре прежние, текстовые следуют",
           [one.subject for one in blueprints.ALL][:4]
           == ["римские числа", "двоичные числа",
               "шестнадцатеричные числа", "восьмеричные числа"]
           and blueprints.ALL[4].subject == "заглавные буквы"
           and blueprints.ALL[5].subject == "перевёрнутые слова")
    expect("каталог: псевдонимы текстовых ведут к чертежам",
           blueprints.find("заглавными") is blueprints.CAPS
           and blueprints.find("верхний регистр") is blueprints.CAPS
           and blueprints.find("наоборот") is blueprints.FLIP
           and blueprints.find("задом наперёд") is blueprints.FLIP)
    for one in (blueprints.CAPS, blueprints.FLIP):
        expect("каталог: код «{}» компилируется".format(one.subject),
               compile(one.code, blueprints.file_name(one), "exec")
               is not None)
    expect("каталог: предметные данные в коде (глаголы, стем)",
           '"напиши", "перепиши"' in blueprints.CAPS.code
           and '_WAY = "заглавными"' in blueprints.CAPS.code
           and '_STEM = "заглавн"' in blueprints.CAPS.code
           and '"переверни",' in blueprints.FLIP.code)
    expect("каталог: носитель «слово» в коде обоих",
           '_CARRIER = "слово"' in blueprints.CAPS.code
           and '_CARRIER = "слово"' in blueprints.FLIP.code)
    expect("каталог: код самодостаточен (не импортирует agi)",
           all("from agi" not in one.code
               and "import agi" not in one.code
               for one in (blueprints.CAPS, blueprints.FLIP)))
    expect("каталог: таблицы проверок не пусты",
           len(blueprints.CAPS.checks) >= 20
           and len(blueprints.FLIP.checks) >= 18)
    expect("каталог: имена файлов из предметов",
           blueprints.file_name(blueprints.CAPS)
           == "заглавные_буквы.py"
           and blueprints.file_name(blueprints.FLIP)
           == "перевёрнутые_слова.py")
    expect("каталог: примеры-подсказки предметные",
           blueprints.CAPS.example == "напиши заглавными мир"
           and blueprints.FLIP.example == "переверни слово мир")
    expect("каталог: модули чертежей — только данные (нет кода)",
           "def " not in Path(
               "agi/core/blueprint_caps.py").read_text(
                   encoding="utf-8").split("CAPS_CHECKS")[0]
           and "def " not in Path(
               "agi/core/blueprint_flip.py").read_text(
                   encoding="utf-8").split("FLIP_CHECKS")[0])
    expect("каталог: маркер первой строки — свой кирпичик",
           any(line.startswith("# мой кирпичик:")
               for line in blueprints.CAPS.code.splitlines()[:2])
           and any(line.startswith("# мой кирпичик:")
                   for line in blueprints.FLIP.code.splitlines()[:2]))


def check_make_unit() -> None:
    """Петля в ОЗУ: текстовые кирпичики пишутся и принимаются."""
    box = sandbox.Sandbox()
    made = box.make(blueprints.CAPS)
    expect("петля: заглавные пишутся и принимаются",
           made is not None and made[1] == len(blueprints.CAPS.checks)
           and made[1] > 0)
    expect("петля: переворот пишется и принимается",
           box.make(blueprints.FLIP) is not None)
    again = box.make(blueprints.CAPS)
    expect("петля: повтор — та же способность, не новинка",
           again is not None and not again[2])
    # Весь каталог вместе: числовые и текстовые одной петлёй.
    for one in blueprints.ALL:
        box.make(one)
    expect("петля: весь каталог (числа и текст) вместе",
           box.mounted_count() == len(blueprints.ALL)
           and set(box.subjects())
           == {one.subject for one in blueprints.ALL})
    # Оба протокола семейств видны песочнице: числовые узнают
    # expression, текстовые — ask (кирпичик _phrase).
    caps = box._mounted["заглавные буквы"][0]
    flip = box._mounted["перевёрнутые слова"][0]
    roman = box._mounted["римские числа"][0]
    expect("петля: песочница понимает оба протокола семейств",
           not hasattr(caps, "expression") and hasattr(caps, "ask")
           and not hasattr(flip, "expression") and hasattr(flip, "ask")
           and hasattr(roman, "expression"))


def check_dialog() -> None:
    """Диалог (ОЗУ): просьба рождает кирпичик, честность жива."""
    state = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source(
        "напиши заглавными мир", state)
    flat_reply = flat(reply)
    expect("диалог: «напиши заглавными мир» рождает кирпичик",
           "написала кирпичик сама: «заглавные буквы»" in flat_reply)
    expect("диалог: преобразование показано",
           "Мир заглавными — МИР." in flat_reply)
    expect("диалог: уверенность честная (все зелёные)",
           confidence == "уверен")
    expect("диалог: вид ответа «кирпичик»",
           reason.startswith("мой новый кирпичик «заглавные буквы»"))
    # Носитель «слово» снимается — та же просьба.
    again = flat(mind.think("напиши заглавными слово привет", state))
    expect("диалог: носитель «слово» снимается",
           "Привет заглавными — ПРИВЕТ." in again)
    # Переворот — второй предмет, тоже петлёй.
    flipped = flat(mind.think("переверни слово мир", state))
    expect("диалог: «переверни слово мир» рождает кирпичик",
           "«перевёрнутые слова»" in flipped
           and "Мир наоборот — рим." in flipped)
    once = flat(mind.think("переверни привет", state))
    expect("диалог: переворот без носителя — тот же предмет",
           "Привет наоборот — тевирп." in once)
    # Чужой способ — честное «не умею» с честным ПРЕМЕТОМ
    # (слово способа, не «способ + материал»: дефект этапа 127).
    stranger = flat(mind.think_with_source(
        "напиши строчными мир", state)[0])
    expect("диалог: чужой способ — честное «не умею»",
           "Писать строчными я не умею" in stranger
           and "строчными мир" not in stranger)
    # Глагол в «не умею» честный (не «считать» обо всём): просьба
    # БЕЗ чертежа — «нарисуй…» (рисования в каталоге нет, глагол
    # в CANT_DOERS с этапа 122; «зашифруй» с этапа 128 закрыт
    # кирпичиком шифра Цезаря — проверка уступает место этапу 128
    # по прецеденту «римские не умею» этапа 122 → песочница 123;
    # «переверни» узнаётся кирпичиком раньше).
    paint_gap = flat(mind.think_with_source(
        "нарисуй гравицапу", state)[0])
    expect("диалог: глагол просьбы в «не умею» честный",
           "Рисовать гравицапу я не умею" in paint_gap)
    # Принятые способности не копятся в реестре (снимаются).
    expect("диалог: реестр честен — принятых нет в не-умениях",
           "заглавными" not in state.cantdo.items()
           and "наоборот" not in state.cantdo.items()
           and "заглавные буквы" not in state.cantdo.items())
    # Числовые способности не тронуты (изоляция семейств).
    numbers_reply = flat(mind.think(
        "сколько будет XIV + VI", state))
    expect("диалог: числовые способности прежние",
           "XIV + VI = 20" in numbers_reply)
    # Текстовые просьбы числовыми кирпичиками не узнаются.
    caps_module = state.sandbox._mounted["заглавные буквы"][0]
    expect("диалог: изоляция — числа не узнают текстовые просьбы",
           caps_module.ask("сколько будет XIV + VI") is None)
    # Конфликт «не-умения» с уроком не роняет мышление
    # (KeyError answerwhy, дефект этапа 127): урок на ту же фразу
    # побеждает, пояснение приоритета называет оба вида.
    state.lessons.teach("напиши кольцо", "пишу кольцо")
    mixed = mind.think_with_source("напиши кольцо", state)
    expect("диалог: конфликт видов не роняет мышление",
           isinstance(mixed[0], str) and bool(mixed[0]))


def check_path_unit() -> None:
    """Путь просьбы: глаголы текстовых способов копят спрос."""
    # «переверни» в CANT_DOERS (дефект этапа 127: не входил).
    expect("путь: «переверни» — глагол просьбы",
           cantdo.asking("переверни слово мир"))
    expect("путь: предмет просьбы переворота",
           cantdo.ask_subject("переверни слово мир") == "слово мир")
    # «напиши» со способом: предмет — слово способа (не съедает
    # материал просьбы).
    expect("путь: предмет «напиши заглавными мир» — способ",
           cantdo.ask_subject("напиши заглавными мир") == "заглавными")
    # Инфинитивы глаголов честные (не «считать» обо всём).
    expect("путь: глагол в ответе — инфинитив",
           cantdo.doing_word("напиши заглавными мир") == "писать"
           and cantdo.doing_word("переверни слово мир")
           == "переворачивать"
           and cantdo.doing_word("считай фрустум") == "считать")
    # Новый вид в пояснении приоритета не роняет мышление.
    note = answerwhy.priority_note(
        "не-умение", [("урок", "ваш урок «напиши»")])
    expect("путь: пояснение приоритета знает новые виды",
           "главнее" in note and "уроков" in note)


def check_live() -> None:
    """Живой запуск: просьба пишет кирпичик, перезапуск жив."""
    folder = Path(tempfile.mkdtemp(prefix="text_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "напиши заглавными мир\n"
            "почему\n"
            "статус\n"
            "выход\n")
        expect("живой: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("живой: кирпичик написан и преобразовал",
               "Мир заглавными — МИР." in flat_first)
        expect("живой: «почему» называет кирпичик",
               "мой новый кирпичик «заглавные буквы»" in flat_first)
        expect("живой: «статус» показывает кирпичик",
               "моих кирпичиков (написала сама): 1" in flat_first)
        second = run_program(
            "напиши заглавными слово привет\n"
            "переверни слово кот\n"
            "статус\n"
            "выход\n")
        expect("живой: перезапуск прошёл",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("живой: заглавные пережили перезапуск",
               "Привет заглавными — ПРИВЕТ." in flat_second)
        expect("живой: переворот пишется и работает",
               "Кот наоборот — ток." in flat_second)
        expect("живой: «статус» видит оба текстовых кирпичика",
               "моих кирпичиков (написала сама): 2" in flat_second)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 127 (текстовые способности — R18 шаг 6)."""
    check_catalog_unit()
    check_make_unit()
    check_dialog()
    check_path_unit()
    check_live()
