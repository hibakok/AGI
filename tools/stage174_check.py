# -*- coding: utf-8 -*-
"""Проверки этапа 174 (предсказатель восприятия: поток событий чувств).

Разрыв 7 разбора (docs/Критический разбор.md), честный остаток трёх
первых предсказателей: все они видели ТОЛЬКО ТЕКСТ — речь, свои
ответы, вид ответа. Восприятие становилось опытом (общая книга
фактов), но не участвовало в растущей предсказательной способности:
никто не предсказывал сам поток чувств.

Этап 174 добавляет четвёртый предсказатель опыта (agi/core/
sensepredict.py) с предметом — ПОТОК ВОСПРИЯТИЯ: события файлов
опыта («текст», «картинка», …), кадры видео («смена»/«продолжение»)
и отрезки звука («громче»/«тише»/«ровно»/«тишина») — один поток
единого опыта, одна модель порядка (с этапа 185 она осталась
последней табличной из четырёх: порядок РЕЧИ перешёл нейро-основе).
Валюта та же: порядок, выученный из опыта, ни одного ключевого
слова, потолки памяти, честные счётчики (молчание — не промах),
тихие ошибки, переживание
перезапуска.

Что проверяется:

1. ПРЕДСКАЗАНИЕ СОБЫТИЯ: обученная модель называет следующее
   событие потока по прошлому;
2. ПОВТОРНАЯ СЕРИЯ УГАДЫВАЕТСЯ: та же серия файлов второй раз —
   попадание заранее, первый — молчанием;
3. ЧЕСТНОСТЬ СЧЁТЧИКОВ: первое событие — молчание (не промах);
4. ПОВТОР — СЕРИЯ, НЕ ТАВТОЛОГИЯ: «картинка → картинка» — настоящий
   порядок опыта (папка картинок), переход события в себя учится;
5. РОСТ ОТ ОПЫТА: свежая модель молчит, обученная предсказывает —
   «прошлая версия этого не решала» в масштабе рантайма;
6. СОБЫТИЯ ВИДЕО: сцены разворачиваются в «смена»/«продолжение»
   по порядку кадров; ПОВТОРНОЕ видео той же структуры предсказано
   кадр за кадром (рост на глазах);
7. СОБЫТИЯ ЗВУКА: отрезки дают «громче»/«тише»/«ровно»/«тишина»
   (порог тишины — тот же SILENCE_LEVEL слуха);
8. ПЕРСИСТЕНТНОСТЬ: модель и счётчики переживают перезапуск
   файлом; битый файл и чужой формат читаются пустыми; КОНСОЛИДАЦИИ
   ЖУРНАЛА НЕТ (журнал — текст диалога, события чувств в нём
   не живут);
9. ПОТОЛКИ: MODEL_CAP событий словаря, EVENT_CAP событий одного
   источника (длинное видео честно ограничено);
10. СТАТУС: строка «предсказание восприятия» после опыта, тишина
    до него;
11. ДЕТЕРМИНИЗМ: два прогона одной серии — одна модель;
12. ЖИВАЯ ПРОГРАММА: файлы опыта настоящей встречи пишут
    sensepredict.json; ВТОРАЯ встреча с новыми текстами даёт
    живое попадание («1 из 1 … всего: 4») — рост через перезапуск.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from checklib import expect, flat, isolated_data_dir, repl_turn, run_program


def check_event_forecast() -> None:
    """Предсказание события: обученная модель называет следующее."""
    from agi.core.sensepredict import SensePredictor

    one = SensePredictor()
    for _ in range(3):
        one.note("картинка")
    ok = one.foresee() == ["картинка"]
    two = SensePredictor()
    two.note("текст")
    two.note("таблица")
    two.note("текст")
    two.note("таблица")
    ok = ok and two.foresee() == ["текст"]  # за «таблица» шёл «текст»
    expect("предсказатель восприятия: предсказание события", ok,
           "серия картинок → «картинка»; текст → таблица")


def check_repeat_series() -> None:
    """Повторная серия: первое событие молчит, третье угадано."""
    from agi.core.sensepredict import SensePredictor

    one = SensePredictor()
    one.note("картинка")
    one.note("картинка")
    ok = (one.total(), one.tried(), one.hits()) == (2, 0, 0)
    one.note("картинка")
    ok = ok and (one.total(), one.tried(), one.hits()) == (3, 1, 1)
    expect("предсказатель восприятия: повторная серия угадана", ok,
           "третья картинка серии — попадание заранее")


def check_counters_honesty() -> None:
    """Первое событие — молчание: не промах, не попытка."""
    from agi.core.sensepredict import SensePredictor

    one = SensePredictor()
    one.note("видео")
    ok = (one.total(), one.tried(), one.hits()) == (1, 0, 0)
    expect("предсказатель восприятия: честность счётчиков", ok,
           "молчание — не промах")


def check_repeat_is_series() -> None:
    """Повтор события — серия, не тавтология: переход учится."""
    from agi.core.sensepredict import SensePredictor

    one = SensePredictor()
    for _ in range(3):
        one.note("картинка")
    ok = one.foresee() == ["картинка"]
    ok = ok and one.words() == 1  # один переход «картинка → картинка»
    expect("предсказатель восприятия: повтор — серия", ok,
           "папка картинок — настоящий порядок опыта")


def check_growth() -> None:
    """Способность растёт от опыта: свежая молчит — обученная отвечает."""
    from agi.core.sensepredict import SensePredictor

    fresh = SensePredictor()
    ok = fresh.foresee() == []
    trained = SensePredictor()
    trained.note("текст")
    trained.note("текст")
    ok = ok and trained.foresee() == ["текст"]
    expect("предсказатель восприятия: рост от опыта", ok,
           "свежая молчала — обученная назвала событие")


def check_video_events() -> None:
    """Сцены видео — события по порядку; повторное видео предсказано."""
    from agi.core.sensepredict import SensePredictor
    from agi.perception.video import Watched

    # Долгая одна сцена (10 кадров без смены): события — девять
    # «продолжение» подряд — серия, как папка картинок.
    watched = Watched(total=10, step=1, planned=10, watched=10, skipped=0,
                      stopped=False, vectors=[[0.1]] * 10, scenes=[0])
    one = SensePredictor()
    one.note("видео")
    one.video_events(watched)
    # Первый просмотр: с третьего кадра серия продолжений предсказана
    # (первые два — честное молчание: контекст и модель пусты).
    ok = (one.total(), one.tried(), one.hits()) == (10, 7, 7)
    # Повторное видео той же структуры: КАЖДЫЙ кадр предсказан заранее.
    # Единственный промах — само событие «видео» после «продолжение»
    # (модель ждала продолжения, а пришёл новый файл — честный промах
    # потока видов).
    one.note("видео")
    one.video_events(watched)
    ok = ok and one.total() == 20
    ok = ok and one.tried() == 17 and one.hits() == 16
    expect("предсказатель восприятия: события видео", ok,
           "повторное видео предсказано кадр за кадром")


def check_sound_events() -> None:
    """Отрезки звука — «громче»/«тише»/«ровно»/«тишина»."""
    from agi.core.sensepredict import SensePredictor
    from agi.perception.wav import Listened

    def heard(levels, segments):
        return Listened(total_ms=400, heard_ms=400, windows=len(levels),
                        levels=levels, segments=segments, pauses=[])

    one = SensePredictor()
    one.note("звук")
    one.sound_events(heard([0.5, 0.5, 0.8, 0.8], [0, 2]))
    one.note("звук")
    one.sound_events(heard([0.8, 0.8, 0.5, 0.5], [0, 2]))
    ok = one.total() == 4  # звук, громче, звук, тише
    two = SensePredictor()
    two.note("звук")
    two.sound_events(heard([0.5, 0.5, 0.01, 0.01], [0, 2]))
    ok = ok and two.total() == 2  # звук, тишина (ниже порога слуха)
    three = SensePredictor()
    three.note("звук")
    # Отрезки с равным средним: [0.8, 0.6]=0.7 и [0.8, 0.6]=0.7
    # (первый 0.5) — события «громче», потом честное «ровно».
    three.sound_events(heard([0.5, 0.8, 0.6, 0.8, 0.6], [0, 1, 3]))
    ok = ok and three.total() == 3  # звук, громче, ровно
    expect("предсказатель восприятия: события звука", ok,
           "громче/тише/ровно/тишина по границам отрезков")


def check_persistence() -> None:
    """Модель и счётчики переживают перезапуск; битый файл — пустой."""
    from agi.core.sensepredict import SensePredictor
    from agi.system import paths

    data = isolated_data_dir()
    try:
        path = paths.sensepredict_path()
        one = SensePredictor(path=path)
        one.note("картинка")
        one.note("картинка")
        one.note("картинка")
        two = SensePredictor(path=path)
        # Контекст потока (последнее событие) — ОЗУ, честно теряется
        # при рестарте: прогноз требует живого события. Счётчики
        # и модель пережили перезапуск файлом.
        ok = (two.total(), two.tried(), two.hits()) == (3, 1, 1)
        two.note("картинка")
        ok = ok and two.foresee() == ["картинка"]
        # Битый файл — пустая модель, не падение (тихие ошибки).
        path.write_text("{битый json", encoding="utf-8")
        three = SensePredictor(path=path)
        ok = ok and three.foresee() == []
        ok = ok and three.total() == 0
        # Чужой формат — тоже тихо пустой.
        path.write_text(json.dumps(["не", "словарь"]), encoding="utf-8")
        four = SensePredictor(path=path)
        ok = ok and four.words() == 0
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("предсказатель восприятия: перезапуск и битый файл", ok,
           "модель пережила рестарт; мусор — пуст")


def check_no_journal_consolidation() -> None:
    """Консолидации журнала НЕТ: события чувств в тексте не живут."""
    from agi.core.sensepredict import SensePredictor

    # Журнал хранит текст диалога; события чувств — не слова реплик.
    # У предсказателя восприятия метода learn_history нет: модель
    # переживает перезапуск своим файлом, растёт живым опытом.
    one = SensePredictor()
    ok = not hasattr(one, "learn_history")
    expect("предсказатель восприятия: без консолидации журнала", ok,
           "события чувств живут только в живом обороте")


def check_caps() -> None:
    """Потолки: MODEL_CAP словаря, EVENT_CAP событий источника."""
    from agi.core import sensepredict as module
    from agi.core.sensepredict import SensePredictor
    from agi.perception.video import Watched

    one = SensePredictor()
    for num in range(module.MODEL_CAP + 10):
        one.note("событие{}".format(num))
    ok = one.words() == module.MODEL_CAP
    # Длинное видео (100 кадров одной сцены) — честный потолок событий.
    watched = Watched(total=100, step=1, planned=100, watched=100,
                      skipped=0, stopped=False,
                      vectors=[[0.1]] * 100, scenes=[0])
    two = SensePredictor()
    two.video_events(watched)
    ok = ok and two.total() == module.EVENT_CAP
    expect("предсказатель восприятия: потолки памяти", ok,
           "словарь {} событий; поток источника — {} событий".format(
               module.MODEL_CAP, module.EVENT_CAP))


def check_status_line() -> None:
    """Строка «предсказание восприятия» в статусе: после опыта, не до."""
    from agi.core.state import AppState
    from agi.console import status

    empty = AppState(ram=True)
    ok = empty.sensepredict.status_line() == ""
    state = AppState(ram=True)
    state.sensepredict.note("картинка")
    state.sensepredict.note("картинка")
    state.sensepredict.note("картинка")
    ok = ok and state.sensepredict.status_line() == \
        "1 из 1 событий восприятия предсказал заранее (событий всего: 3)"
    report = status.cmd_status("", state)
    ok = ok and "предсказание восприятия" in report
    fresh_report = status.cmd_status("", empty)
    ok = ok and "предсказание восприятия" not in fresh_report
    expect("предсказатель восприятия: строка статуса честна", ok,
           "три числа после опыта, тишина до него")


def check_determinism() -> None:
    """Одна серия событий — одна модель и одни счётчики."""
    from agi.core.sensepredict import SensePredictor

    series = ("картинка", "картинка", "текст", "таблица", "текст")

    def play() -> SensePredictor:
        one = SensePredictor()
        for event in series:
            one.note(event)
        return one

    one = play()
    two = play()
    ok = one.foresee() == two.foresee()
    ok = ok and (one.total(), one.tried(), one.hits()) == \
        (two.total(), two.tried(), two.hits())
    # Прогнозы по каждому знакомому событию серии совпадают.
    ok = ok and one.words() == two.words()
    expect("предсказатель восприятия: детерминизм", ok,
           "два прогона одной серии — одна модель")


def check_live_turn_events() -> None:
    """Живой оборот: фоновый файл опыта — событие на настоящем пути."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    before = state.sensepredict.total()
    # Реплика без файлов опыта событий чувств не рождает: поток —
    # только восприятие (речь живёт своими предсказателями).
    repl_turn("что такое москва", state)
    ok = state.sensepredict.total() == before
    expect("предсказатель восприятия: речь событием не шумит", ok,
           "реплики не считаются событиями чувств")


def check_live_program() -> None:
    """Живая программа: файлы опыта пишут модель; рост через рестарт."""
    data = isolated_data_dir()
    try:
        folder = Path(data) / "опыт"
        folder.mkdir(parents=True)
        (folder / "a.txt").write_text(
            "москва это столица россии\n", encoding="utf-8")
        (folder / "b.txt").write_text(
            "париж это столица франции\n", encoding="utf-8")
        first = run_program("выход\n").stdout
        ok = "выучил" in flat(first)
        ok = ok and (Path(data) / "sensepredict.json").exists()
        # Вторая встреча: ещё два текста — серия «текст → текст»
        # уже выучена, четвёртое событие угадано заранее ДО чтения
        # (прогноз построен по прошлому событию потока).
        (folder / "c.txt").write_text(
            "берлин это столица германии\n", encoding="utf-8")
        (folder / "d.txt").write_text(
            "рим это столица италии\n", encoding="utf-8")
        second = run_program("статус\nвыход\n").stdout
        ok = ok and "предсказание восприятия" in flat(second)
        ok = ok and ("1 из 1 событий восприятия предсказал заранее "
                     "(событий всего: 4)") in flat(second)
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("предсказатель восприятия: живая программа и рестарт", ok,
           "модель из файлов опыта, попадание через перезапуск")


def run_all() -> None:
    """Все проверки этапа 174 — одной строкой для tools/selfcheck.py."""
    check_event_forecast()
    check_repeat_series()
    check_counters_honesty()
    check_repeat_is_series()
    check_growth()
    check_video_events()
    check_sound_events()
    check_persistence()
    check_no_journal_consolidation()
    check_caps()
    check_status_line()
    check_determinism()
    check_live_turn_events()
    check_live_program()
