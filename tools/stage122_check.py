# -*- coding: utf-8 -*-
"""Проверки этапа 122 (честное «не умею» перед кирпичиком — R18: шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage121_check.py. Ступень R18 «Программирование: новые
способности» (docs/Лестница AGI.md, этаж 6 «Собственный код» —
столп миссии: требование 8 цели — самоулучшение структуры,
требование 9 — всемогущество, ключ к нему программирование).
Шаг 1 — честная точка отсчёта: система сама распознаёт просьбу
СПОСОБНОСТИ («считай римские числа»), которой у неё нет, и отвечает
честным «не умею» С ТОЧНЫМ названием пробела — не безликим запасным
отказом; спрос копится в реестре не-умений (data/cantdo.json) и
переживает перезапуск. Так рождается спрос на новую способность —
первый вход в петлю «пробел → сама пишу кирпичик → сама проверяю →
сама принимаю» (этап 123 — песочница новичка).

Что проверяется:

1. Разбор просьбы (cantdo.asking / ask_subject): глаголы
   повелительного наклонения узнаются с предметом; врождённые
   глаголы живых ветвей («поиграй») и вопросы («что такое…»)
   просьбами не становятся; глагол без предмета — не просьба.
2. Реестр (CantDo): спрос копится, повтор удваивает, потолок
   вытесняет неспрашиваемое, битый JSON молча отбрасывается,
   resolve убирает не-умение, top упорядочивает по спросу.
3. Диалог (ОЗУ, через мышление): «считай римские числа» отвечает
   честным «не умею» с точным названием и уверенностью «уверен»;
   «почему» называет причину «не-умение»; «считай 2+2» ВЫЧИСЛЯЕТСЯ
   (арифметика уже способность — пробелом не копится); «поиграй»
   уходит в ветвь игры, «что такое москва» — в запасной (не-умение
   чужие фразы не перехватывает).
4. Зоны: просьба способности не дублируется слепой зоной (включая
   старую зону от версии до этапа — живая гигиена); «что ты
   не умеешь» называет накопленные не-умения с числом просьб.
5. Живой запуск (python -m agi, изолированная папка): просьба
   отвечает «не умею», реестр переживает перезапуск (спрос второй
   встречи = 2), «почему» называет источник, «статус» показывает
   строку не-умений.
6. Статистика методов: ответ «не-умение» считается отдельным видом
   (answerkind.kind) — остывание видов (этап 96) работает и для него.

Эволюция (этап 123, песочница новичка): тема диалогов здесь — «считай
фрустум» (чертежа нет). Просьба «считай римские числа» с этапа 123
закрывает петлю — система сама пишет кирпичик римских чисел и снимает
не-умение из реестра (это проверяют tools/stage123_check.py и проверка
«песочница новичка» в checks_bricks.py): реестр честен только про то,
чего ДЕЙСТВИТЕЛЬНО нет. Разбор просьбы (check_subject_unit) остаётся
на теме «римские числа»: cantdo.asking — чистая функция разбора,
чертежей она не знает.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from checklib import ROOT, expect, flat, run_program

from agi.core import cantdo, mind, numbers
from agi.core.answerkind import kind
from agi.core.state import AppState


def check_subject_unit() -> None:
    """Разбор просьбы: глаголы, предмет, чужие фразы."""
    expect("разбор: «считай римские числа» — просьба",
           cantdo.asking("считай римские числа"))
    expect("разбор: предмет — хвост после глагола",
           cantdo.ask_subject("считай римские числа") == "римские числа")
    expect("разбор: «переведи из двоичной» — просьба",
           cantdo.ask_subject("переведи из двоичной") == "из двоичной")
    expect("разбор: заполнители в начале сняты",
           cantdo.ask_subject("а ну посчитай римские числа")
           == "римские числа")
    expect("разбор: «поиграй» — живая ветвь, не пробел",
           not cantdo.asking("поиграй"))
    expect("разбор: вопрос — не просьба",
           not cantdo.asking("что такое москва"))
    expect("разбор: глагол без предмета — не просьба",
           not cantdo.asking("считай"))
    expect("разбор: середина фразы — не просьба (только начало)",
           not cantdo.asking("москва это столица считай"))


def check_registry_unit() -> None:
    """Реестр: спрос, потолок, битый файл, resolve, порядок."""
    store = cantdo.CantDo()
    expect("реестр: первая просьба — спрос 1",
           store.note("римские числа") == 1)
    expect("реестр: повтор — спрос 2",
           store.note("римские числа") == 2)
    expect("реестр: другой предмет отдельно",
           store.note("из двоичной") == 1)
    expect("реестр: счёт и всего",
           store.count() == 2 and store.total() == 3)
    expect("реестр: top — частый первый",
           store.top(1) == [("римские числа", 2)])
    expect("реестр: resolve убирает не-умение",
           store.resolve("римские числа") and store.count() == 1)
    expect("реестр: повторный resolve — нечего убирать",
           not store.resolve("римские числа"))
    # Потолок: 50 не-умений, новая просьба вытесняет неспрашиваемую.
    big = cantdo.CantDo()
    for index in range(cantdo.MAX_MISSING):
        big.note("способность {}".format(index))
    big.note("новая способность")
    expect("реестр: потолок держится",
           big.count() == cantdo.MAX_MISSING)
    expect("реестр: вытеснена самая неспрашиваемая",
           "способность 0" not in big.items()
           and "новая способность" in big.items())
    # Битый файл молча отбрасывается (тихие ошибки, как у зон).
    folder = Path(tempfile.mkdtemp(prefix="cantdo_bad_"))
    try:
        bad = folder / "cantdo.json"
        bad.write_text("{не json", encoding="utf-8")
        store = cantdo.CantDo(path=bad)
        expect("реестр: битый JSON — пустой реестр",
               store.count() == 0)
        store.note("римские числа")
        raw = json.loads(bad.read_text(encoding="utf-8"))
        expect("реестр: долговременный пишется файлом",
               raw == {"римские числа": 1})
        again = cantdo.CantDo(path=bad)
        expect("реестр: перечитывается с диска",
               again.items() == {"римские числа": 1})
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_dialog() -> None:
    """Диалог (ОЗУ): честное «не умею», вычислимое вычисляется."""
    state = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source(
        "считай фрустум", state)
    flat_reply = flat(reply)
    expect("диалог: точное название пробела",
           "фрустум" in flat_reply and "не умею" in flat_reply)
    expect("диалог: спрос записан",
           "спрос: 1" in flat_reply)
    expect("диалог: причина «не-умение»",
           reason.startswith("не-умение"))
    expect("диалог: честность о себе — уверенность «уверен»",
           confidence == "уверен")
    expect("диалог: статистика методов видит вид",
           kind(reason) == "не-умение")
    # Повторная просьба удваивает спрос.
    mind.think("считай фрустум", state)
    expect("диалог: повтор удваивает спрос",
           state.cantdo.top(1) == [("фрустум", 2)])
    # Вычислимая просьба — уже способность: вычисляется, не копится.
    counted = mind.think("считай 2+2", state)
    expect("диалог: «считай 2+2» вычисляется",
           "2 + 2 = 4" in flat(counted))
    expect("диалог: вычислимое не копится пробелом",
           "2 2" not in state.cantdo.items())
    expect("диалог: словесная просьба тоже вычисляется",
           "5 + 3 = 8" in flat(mind.think("посчитай пять плюс три",
                                          state)))
    # Живые ветви не притворяются пробелом.
    played = mind.think_with_source("поиграй", state)
    expect("диалог: «поиграй» — ветвь игры, не не-умение",
           not played[1].startswith("не-умение"))
    # Чужая фраза не перехватывается.
    other = mind.think_with_source("что такое москва", state)
    expect("диалог: чужой вопрос — запасной, не не-умение",
           other[1].startswith("ничего не подошло"))
    # Пределы честности называют накопленное.
    limits_reply = mind.think("что ты не умеешь", state)
    expect("диалог: пределы называют не-умение с числом просьб",
           "фрустум (просили 2)" in flat(limits_reply))


def check_gaps() -> None:
    """Зоны: пробел умения — не слепая зона знания."""
    state = AppState(ram=True)
    mind.think("считай фрустум", state)
    expect("зоны: просьба не становится слепой зоной",
           state.gaps.count() == 0)
    # Старая зона от версии до этапа закрывается живой гигиеной.
    stale = AppState(ram=True)
    stale.gaps.note("считай фрустум")
    mind.think("считай фрустум", stale)
    expect("зоны: старая зона просьбы закрыта гигиеной",
           stale.gaps.count() == 0)
    # Пустая фраза-зона не трогается: пробелы знания живут своей жизнью.
    knower = AppState(ram=True)
    knower.gaps.note("что такое облако")
    mind.think("считай фрустум", knower)
    expect("зоны: зоны знания не тронуты",
           knower.gaps.count() == 1)


def check_live() -> None:
    """Живой запуск: просьба, «почему», перезапуск, «статус»."""
    folder = Path(tempfile.mkdtemp(prefix="cantdo_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "считай фрустум\n"
            "почему\n"
            "выход\n")
        expect("живой: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("живой: честное «не умею» с названием пробела",
               "фрустум" in flat_first
               and "не умею" in flat_first)
        expect("живой: «почему» называет не-умение",
               "не-умение" in flat_first)
        # Перезапуск: реестр пережил, спрос накопился.
        second = run_program(
            "считай фрустум\n"
            "статус\n"
            "выход\n")
        expect("живой: перезапуск прошёл",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("живой: спрос пережил перезапуск",
               "спрос: 2" in flat_second)
        expect("живой: «статус» показывает реестр",
               "не-умений в реестре: 1" in flat_second)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 122 (честное «не умею» — R18, шаг 1)."""
    check_subject_unit()
    check_registry_unit()
    check_dialog()
    check_gaps()
    check_live()
