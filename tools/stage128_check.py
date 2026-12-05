# -*- coding: utf-8 -*-
"""Проверки этапа 128 (шифр Цезаря: параметрическая просьба — R18, шаг 7).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage127_check.py. Ступень R18 «Программирование: новые
способности» (docs/Лестница AGI.md, этаж 6 «Собственный код» —
столп миссии). Этап 128 — первый предмет с ЧИСЛОВЫМ параметром
в самой просьбе: «зашифруй цезарем 3 слово мир» (сдвиг назван
числом, способ «цезарем»). Конструктор blueprint_text.text_transform
вырос параметрической веткой (param_word + decode_doers + data_code),
разбор «способ N» — общий кирпичик brickparts.PARAM_ASK_CODE,
расшифровка — глагол обратного действия переворачивает знак сдвига
(«расшифруй цезарем 3 слово плу» → «Плу цезарем 3 — мир»), 29/29.

Попутно закрыт живой дефект каталога (критический анализ этапа 128):
прямой импорт модуля конструктора чертежей (import agi.core.
blueprint_text) падал циклом импортов через реестр blueprints —
класс Blueprint берётся в момент вызова конструктора, не при
импорте модуля (гигиена та же в blueprint_base). Проверка этапа
127 «глагол в не умею» (шифра в каталоге нет) уступила место
способности по прецеденту «римские не умею» (этап 122 → 123):
теперь проверка держит «нарисуй гравицапу».

Что проверяется:

1. Каталог (blueprints): семь чертежей, шифр — седьмым; псевдонимы
   ведут к чертежу; код компилируется; предметные данные в коде
   (глаголы, стем, азбуки, декодеры); код самодостаточен; таблица
   не пуста; имя файла из предмета; пример-подсказка предметный;
   модуль чертежа — только данные.
2. Петля в ОЗУ (Sandbox.make): шифр пишется и принимается со всеми
   зелёными; весь каталог (7) живёт вместе; песочница понимает все
   три протокола семейств (expression / ask-строка / ask-кортеж).
3. Диалог (ОЗУ, через мышление): просьба шифра рождает кирпичик
   и шифрует; расшифровка — обратный сдвиг тем же кирпичиком;
   носитель «слово» снимается; заполнители в начале; повторные
   просьбы — ответом способности без новинки; caps/flip/числа
   не тронуты (изоляция семейств); реестр честен (принятые
   не копятся); «почему» называет источник кирпичиком.
4. Честность параметра: без числа кирпичик не узнаётся («зашифруй
   цезарем слово мир» — не просьба шифра: сдвиг не назван), 0/33/
   минус — честный отказ; буква вне азбук — без сдвига; регистр
   сохраняется; круг азбуки честен.
5. Гигиена каталога: прямой импорт модулей конструкторов не падает
   циклом (дефект этапа 128); проверка этапа 127 «глагол в не умею»
   жива на новом предмете без чертежа.
6. Живой запуск (python -m agi, изолированная папка): просьба
   пишет параметрический кирпичик сама, «почему» называет источник,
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

from agi.core import blueprints, cantdo, mind, sandbox
from agi.core.state import AppState


def check_catalog_unit() -> None:
    """Каталог: семь чертежей, шифр — параметрическим седьмым."""
    # Префиксный срез (гигиена этапов 124–127): шесть прежних,
    # шифр следует — каталог растёт, не ломая историю.
    expect("каталог: шесть прежних, шифр седьмым",
           [one.subject for one in blueprints.ALL][:6]
           == ["римские числа", "двоичные числа",
               "шестнадцатеричные числа", "восьмеричные числа",
               "заглавные буквы", "перевёрнутые слова"]
           and blueprints.ALL[6].subject == "шифр цезаря")
    expect("каталог: псевдонимы шифра ведут к чертежу",
           blueprints.find("цезарем") is blueprints.CAESAR
           and blueprints.find("цезарь") is blueprints.CAESAR)
    expect("каталог: код шифра компилируется",
           compile(blueprints.CAESAR.code,
                   blueprints.file_name(blueprints.CAESAR),
                   "exec") is not None)
    expect("каталог: предметные данные в коде шифра",
           '"зашифруй", "расшифруй"' in blueprints.CAESAR.code
           and '_PARAM = "цезарем"' in blueprints.CAESAR.code
           and '_STEM = "цезар"' in blueprints.CAESAR.code
           and '_DECODE = ("расшифруй",)' in blueprints.CAESAR.code
           and "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
           in blueprints.CAESAR.code)
    expect("каталог: код самодостаточен (не импортирует agi)",
           "from agi" not in blueprints.CAESAR.code
           and "import agi" not in blueprints.CAESAR.code)
    expect("каталог: таблица проверок шифра не пуста",
           len(blueprints.CAESAR.checks) >= 28)
    expect("каталог: имя файла из предмета",
           blueprints.file_name(blueprints.CAESAR)
           == "шифр_цезаря.py")
    expect("каталог: пример-подсказка предметный",
           blueprints.CAESAR.example
           == "зашифруй цезарем 3 слово мир")
    expect("каталог: модуль чертежа — только данные (нет кода)",
           "def " not in Path(
               "agi/core/blueprint_caesar.py").read_text(
                   encoding="utf-8").split("CAESAR_CHECKS")[0])
    expect("каталог: маркер первой строки — свой кирпичик",
           any(line.startswith("# мой кирпичик:")
               for line in blueprints.CAESAR.code.splitlines()[:2]))
    # Параметр конструктора: разбор «способ N» — общий кирпичик
    # brickparts (один разбор на все параметрические предметы).
    expect("каталог: разбор параметра — общий кирпичик",
           "brickparts" in Path(
               "agi/core/blueprint_caesar.py").read_text(
                   encoding="utf-8"))


def check_make_unit() -> None:
    """Петля в ОЗУ: параметрический кирпичик пишется и принимается."""
    box = sandbox.Sandbox()
    made = box.make(blueprints.CAESAR)
    expect("петля: шифр пишется и принимается",
           made is not None and made[1] == len(blueprints.CAESAR.checks)
           and made[1] > 0)
    again = box.make(blueprints.CAESAR)
    expect("петля: повтор — та же способность, не новинка",
           again is not None and not again[2])
    # Весь каталог вместе: числа, текст, параметрический текст.
    for one in blueprints.ALL:
        box.make(one)
    expect("петля: весь каталог (7 способностей) вместе",
           box.mounted_count() == len(blueprints.ALL)
           and "шифр цезаря" in box.subjects())
    # Все три протокола семейств видны песочнице: числа —
    # expression, текст — ask-строка, шифр — ask-кортеж.
    caesar = box._mounted["шифр цезаря"][0]
    caps = box._mounted["заглавные буквы"][0]
    roman = box._mounted["римские числа"][0]
    expect("петля: песочница понимает три протокола семейств",
           hasattr(roman, "expression")
           and not hasattr(caps, "expression")
           and not hasattr(caesar, "expression")
           and isinstance(caesar.ask("зашифруй цезарем 3 слово мир"),
                          tuple))


def check_dialog() -> None:
    """Диалог (ОЗУ): параметрическая просьба рождает кирпичик."""
    state = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source(
        "зашифруй цезарем 3 слово мир", state)
    flat_reply = flat(reply)
    expect("диалог: просьба шифра рождает кирпичик",
           "написала кирпичик сама: «шифр цезаря»" in flat_reply)
    expect("диалог: шифр показан с предметом и сдвигом",
           "Мир цезарем 3 — плу." in flat_reply)
    expect("диалог: уверенность честная (все зелёные)",
           confidence == "уверен")
    expect("диалог: вид ответа «кирпичик»",
           reason.startswith("мой новый кирпичик «шифр цезаря»"))
    # Расшифровка — обратный сдвиг тем же кирпичиком (глагол
    # «расшифруй» перевернул знак: направление задал глагол).
    decoded = flat(mind.think("расшифруй цезарем 3 слово плу", state))
    expect("диалог: расшифровка — обратный сдвиг",
           "Плу цезарем 3 — мир." in decoded)
    # Повтор — способность принята, ответ без новинки.
    again = flat(mind.think("зашифруй цезарем 3 слово мир", state))
    expect("диалог: повтор — ответ способности без новинки",
           "Мир цезарем 3 — плу." in again
           and "написала кирпичик сама" not in again)
    # Носитель «слово» снимается — та же просьба.
    bare = flat(mind.think("зашифруй цезарем 5 мир", state))
    expect("диалог: носитель «слово» снимается",
           "Мир цезарем 5 —" in bare)
    # Заполнители в начале — та же просьба.
    filled = flat(mind.think("а ну зашифруй цезарем 5 слово кот",
                             state))
    expect("диалог: заполнители в начале снимаются",
           "Кот цезарем 5 —" in filled)
    # Числовые и текстовые способности не тронуты (изоляция).
    caps_reply = flat(mind.think("напиши заглавными мир", state))
    expect("диалог: текстовые способности прежние",
           "Мир заглавными — МИР." in caps_reply)
    numbers_reply = flat(mind.think("сколько будет XIV + VI", state))
    expect("диалог: числовые способности прежние",
           "XIV + VI = 20" in numbers_reply)
    # Реестр честен: принятые способности не копятся.
    expect("диалог: реестр честен — принятых нет в не-умениях",
           "цезарем" not in state.cantdo.items()
           and "шифр цезаря" not in state.cantdo.items())
    # «почему» (команда консоли) проверяется живым запуском ниже —
    # check_live: после просьбы шифра «почему» называет кирпичик.


def check_param_honesty() -> None:
    """Честность параметра: число — часть просьбы способа."""
    state = AppState(ram=True)
    module = state.sandbox.make(blueprints.CAESAR)[0]
    # Без числа кирпичик не узнаёт просьбу: сдвиг не назван,
    # выдумывать его нечестно.
    expect("параметр: без числа — не просьба шифра",
           module.ask("зашифруй цезарем слово мир") is None)
    # Вне диапазона 1..32 — честный отказ.
    expect("параметр: 0 — вне диапазона",
           module.ask("зашифруй цезарем 0 слово мир") is None)
    expect("параметр: 33 — вне диапазона",
           module.ask("зашифруй цезарем 33 слово мир") is None)
    expect("параметр: отрицательное — вне диапазона",
           module.ask("зашифруй цезарем -3 слово мир") is None)
    # Число обязано стоять сразу за словом способа.
    expect("параметр: число не сразу за способом — не просьба",
           module.ask("зашифруй 3 цезарем слово мир") is None)
    # Расшифровка переворачивает знак: направление задал глагол.
    expect("параметр: расшифровка переворачивает знак",
           module.ask("расшифруй цезарем 3 слово плу") == ("плу", -3))
    # Буква вне азбук — без сдвига; регистр сохраняется; круг
    # азбуки честен (границы проверены таблицей чертежа).
    expect("параметр: вне азбук — без сдвига",
           module.make("мир2", 3) == "плу2"
           and module.make("м-и-р", 3) == "п-л-у")
    expect("параметр: регистр сохраняется",
           module.make("Мир", 3) == "Плу")


def check_catalog_hygiene() -> None:
    """Гигиена каталога: цикл импортов починен, проверка 127 жива."""
    # Живой дефект этапа 128: прямой импорт модуля конструктора
    # падал циклом (import agi.core.blueprint_text) — класс
    # Blueprint берётся в момент вызова конструктора.
    import agi.core.blueprint_text  # noqa: F401
    import agi.core.blueprint_base  # noqa: F401
    expect("гигиена: прямой импорт конструкторов не цикличен", True)
    # Проверка этапа 127 «глагол в не умею» жива на новом предмете
    # без чертежа («нарисуй гравицапу» — рисования в каталоге нет;
    # «зашифруй» закрыт кирпичиком этапа 128 — прецедент уступки).
    state = AppState(ram=True)
    gap = flat(mind.think_with_source("нарисуй гравицапу", state)[0])
    expect("гигиена: «не умею» живо для предметов без чертежей",
           "Рисовать гравицапу я не умею" in gap
           and state.cantdo.count() == 1)
    # HOW_DOERS знает глаголы шифра: предмет просьбы — слово
    # способа, число не съедает материал просьбы.
    expect("путь: предмет «зашифруй цезарем 3 …» — способ",
           cantdo.ask_subject("зашифруй цезарем 3 слово мир")
           == "цезарем")


def check_live() -> None:
    """Живой запуск: параметрический кирпичик пишется сам."""
    folder = Path(tempfile.mkdtemp(prefix="caesar_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "зашифруй цезарем 3 слово мир\n"
            "почему\n"
            "статус\n"
            "выход\n")
        expect("живой: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("живой: кирпичик написан и шифрует",
               "Мир цезарем 3 — плу." in flat_first)
        expect("живой: «почему» называет кирпичик шифра",
               "мой новый кирпичик «шифр цезаря»" in flat_first)
        expect("живой: «статус» показывает кирпичик",
               "моих кирпичиков (написала сама): 1" in flat_first)
        second = run_program(
            "зашифруй цезарем 3 слово привет\n"
            "расшифруй цезарем 3 слово тулезх\n"
            "статус\n"
            "выход\n")
        expect("живой: перезапуск прошёл",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("живой: шифр пережил перезапуск",
               "Привет цезарем 3 — тулезх." in flat_second)
        expect("живой: расшифровка работает после перезапуска",
               "Тулезх цезарем 3 — привет." in flat_second)
        expect("живой: «статус» видит кирпичик шифра",
               "моих кирпичиков (написала сама): 1" in flat_second)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 128 (шифр Цезаря — R18 шаг 7)."""
    check_catalog_unit()
    check_make_unit()
    check_dialog()
    check_param_honesty()
    check_catalog_hygiene()
    check_live()
