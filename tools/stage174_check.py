# -*- coding: utf-8 -*-
"""Проверки этапа 174 (предсказатель восприятия) после слияния
в нейро-основу (этап 189).

Разрыв 7 разбора (docs/Критический разбор.md): все первые
предсказатели видели ТОЛЬКО ТЕКСТ — речь пользователя (этап 170,
слился этапом 185), собственные ответы (этап 172, слился этапом 187),
вид собственного ответа (этап 173, слился этапом 188). Восприятие
(картинки, видео, звук) СТАНОВИЛОСЬ опытом (общая книга фактов,
слова имён — embedsense, этап 181), но не участвовало в растущей
предсказательной способности — никто не предсказывал сам поток
чувств. А разум, не предвидящий свои ощущения, отличается от разума,
которому их пересказали (требования цели 5 и 1).

Этап 174 добавил предсказатель восприятия таблицей переходов
(sensepredict.py: «событие -> {следующее: вес}»). Этап 189 (завершение
шага 6в столпа «Обучаемая основа», ревизия 5 разбора: «таблица
запоминает, но не обобщает») слил его в нейро-основу — протокол
с мерой живёт в agi/core/eventmodel.py (embed.events), ученик один:
векторы, градиентный шаг, общий словарь с речью. Переучивать проверку
заставил не каприз — слияние ЧЕСТНО переносит протокол: таблица и была
цепочкой «событие -> событие» (контекст — только прошлое событие),
поэтому потерь контекста НЕТ; изменилось хранение (общий embed.json:
переходы — индекс продолжений, счётчики — поля «events»; своего
файла больше нет) и самопереход «картинка -> картинка» — серия,
которую речь не учит (тавтология разбора): поток чувств идёт
series=True (правило этапа 174 сохранено на новом субстрате).

Что проверяется:

1. ПРЕДСКАЗАНИЕ СОБЫТИЯ: серия одинаковых событий угадывается заранее
   (третья «картинка» серии — попадание; первые — честное молчание);
2. ЧЕРЕДОВАНИЕ: за «таблица» шёл «текст» — прогноз после серии
   называет продолжение потока;
3. ЧЕСТНОСТЬ СЧЁТЧИКОВ: первое событие — молчание, не промах;
4. ПОВТОР — СЕРИЯ: самопереход «картинка -> картинка» — настоящий
   порядок опыта (папка картинок), а не тавтология;
5. СОБЫТИЯ ВИДЕО: смена/продолжение по кадрам ПО ПОРЯДКУ — повторное
   видео той же структуры предсказано кадр за кадром (счётчики
   протокола совпадают с таблицей этапа 174 дословно);
6. СОБЫТИЯ ЗВУКА: громче/тише/ровно/тишина по границам отрезков
   (порог тишины — SILENCE_LEVEL живого разбора);
7. ИЗОЛЯЦИЯ ПРОСТРАНСТВА ИМЁН: токены «событие:…» не протекают
   в публичную поверхность — словарь, соседи, прогнозы речи;
8. ПЕРСИСТЕНТНОСТЬ: переходы и счётчики переживают перезапуск общим
   файлом embed.json; битый файл — пустая модель (тихие ошибки);
   хвост потока честно не хранится (прецедент хвостов этапа 187);
9. ПОТОЛОК ПОТОКА: EVENT_CAP событий источника — длинное видео честно
   ограничено числом; словарь событий не растёт с числом событий
   (событий десяток — токенов десяток);
10. БЕЗ КОНСОЛИДАЦИИ ЖУРНАЛА: события чувств в тексте диалога не
    живут — модель растёт живым опытом;
11. СТАТУС: строка «предсказание восприятия» после опыта, тишина до;
12. ДЕТЕРМИНИЗМ: два прогона одной серии — одна модель и одни
    счётчики;
13. ЖИВАЯ ПРОГРАММА: файлы опыта кормят модель; рост через рестарт;
    своего файла у предсказателя больше нет.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, flat, isolated_data_dir, repl_turn, run_program


def _embed():
    """Свежая нейро-основа в ОЗУ (проверкам не нужен файл)."""
    from agi.core.embed import Embed

    return Embed()


def check_event_forecast() -> None:
    """Предсказание события: обученная модель называет следующее."""
    one = _embed()
    for _ in range(3):
        one.events.note("картинка")
    ok = one.events.foresee() == ["картинка"]
    two = _embed()
    for event in ("текст", "таблица", "текст", "таблица"):
        two.events.note(event)
    ok = ok and two.events.foresee() == ["текст"]  # за «таблица» шёл «текст»
    expect("модель событий: предсказание события", ok,
           "серия картинок → «картинка»; текст → таблица")


def check_repeat_series() -> None:
    """Повторная серия: первое событие молчит, третье угадано."""
    one = _embed()
    one.events.note("картинка")
    one.events.note("картинка")
    ok = (one.events.total(), one.events.tried(),
          one.events.hits()) == (2, 0, 0)
    one.events.note("картинка")
    ok = ok and (one.events.total(), one.events.tried(),
                 one.events.hits()) == (3, 1, 1)
    expect("модель событий: повторная серия угадана", ok,
           "третья картинка серии — попадание заранее")


def check_counters_honesty() -> None:
    """Первое событие — молчание: не промах, не попытка."""
    one = _embed()
    one.events.note("видео")
    ok = (one.events.total(), one.events.tried(),
          one.events.hits()) == (1, 0, 0)
    expect("модель событий: честность счётчиков", ok,
           "молчание — не промах")


def check_repeat_is_series() -> None:
    """Повтор события — серия, не тавтология: самопереход учится."""
    one = _embed()
    for _ in range(3):
        one.events.note("картинка")
    # Прогноз после серии называет «картинку» — значит, самопереход
    # «картинка -> картинка» ВЫУЧЕН (речь такие пары не учит —
    # тавтология разбора; поток чувств — серия, правило этапа 174).
    ok = one.events.foresee() == ["картинка"]
    ok = ok and one.events.tried() == 1 and one.events.hits() == 1
    # Контроль: речь тот же повтор не учит (series=False у hear).
    two = _embed()
    two.hear("море море море")
    ok = ok and two.seen("море") == 0
    expect("модель событий: повтор — серия", ok,
           "папка картинок — настоящий порядок опыта")


def check_namespace_isolated() -> None:
    """Изоляция: токены «событие:…» не протекают наружу."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for event in ("картинка", "картинка", "текст", "видео"):
        state.embed.events.note(event)
    embed = state.embed
    ok = embed.events.total() == 4
    ok = ok and all(":" not in word for word in embed.all_words())
    for word in embed.all_words():
        row = embed.neighbors(word)
        ok = ok and (row is None or all(":" not in other for other in row))
    for other in embed.foresee(["картинка"]):
        ok = ok and ":" not in other
    expect("модель событий: пространство имён изолировано", ok,
           "«событие:…» не протекает в словарь и прогнозы")


def check_growth() -> None:
    """Способность растёт от опыта: свежая молчит — обученная отвечает."""
    fresh = _embed()
    ok = fresh.events.foresee() == []
    trained = _embed()
    trained.events.note("текст")
    trained.events.note("текст")
    ok = ok and trained.events.foresee() == ["текст"]
    expect("модель событий: рост от опыта", ok,
           "свежая молчала — обученная назвала событие")


def check_video_events() -> None:
    """Сцены видео — события по порядку; повторное видео предсказано."""
    from agi.perception.video import Watched

    # Долгая одна сцена (10 кадров без смены): события — девять
    # «продолжение» подряд — серия, как папка картинок.
    watched = Watched(total=10, step=1, planned=10, watched=10, skipped=0,
                      stopped=False, vectors=[[0.1]] * 10, scenes=[0])
    one = _embed()
    one.events.note("видео")
    one.events.video_events(watched)
    # Первый просмотр: с третьего кадра серия продолжений предсказана
    # (первые два — честное молчание: контекст и модель пусты).
    # Счётчики протокола совпадают с таблицей этапа 174 ДОСЛОВНО.
    ok = (one.events.total(), one.events.tried(),
          one.events.hits()) == (10, 7, 7)
    # Повторное видео той же структуры: КАЖДЫЙ кадр предсказан заранее.
    # Единственный промах — само событие «видео» после «продолжение»
    # (модель ждала продолжения, а пришёл новый файл — честный промах
    # потока видов).
    one.events.note("видео")
    one.events.video_events(watched)
    ok = ok and one.events.total() == 20
    ok = ok and one.events.tried() == 17 and one.events.hits() == 16
    expect("модель событий: события видео", ok,
           "повторное видео предсказано кадр за кадром")


def check_sound_events() -> None:
    """Отрезки звука — «громче»/«тише»/«ровно»/«тишина»."""
    from agi.perception.wav import Listened

    def heard(levels, segments):
        return Listened(total_ms=400, heard_ms=400, windows=len(levels),
                        levels=levels, segments=segments, pauses=[])

    one = _embed()
    one.events.note("звук")
    one.events.sound_events(heard([0.5, 0.5, 0.8, 0.8], [0, 2]))
    one.events.note("звук")
    one.events.sound_events(heard([0.8, 0.8, 0.5, 0.5], [0, 2]))
    ok = one.events.total() == 4  # звук, громче, звук, тише
    two = _embed()
    two.events.note("звук")
    two.events.sound_events(heard([0.5, 0.5, 0.01, 0.01], [0, 2]))
    ok = ok and two.events.total() == 2  # звук, тишина (ниже порога слуха)
    three = _embed()
    three.events.note("звук")
    # Отрезки с равным средним: [0.8, 0.6]=0.7 и [0.8, 0.6]=0.7
    # (первый 0.5) — события «громче», потом честное «ровно».
    three.events.sound_events(heard([0.5, 0.8, 0.6, 0.8, 0.6], [0, 1, 3]))
    ok = ok and three.events.total() == 3  # звук, громче, ровно
    expect("модель событий: события звука", ok,
           "громче/тише/ровно/тишина по границам отрезков")


def check_persistence() -> None:
    """Переходы и счётчики переживают перезапуск; битый файл — пустой."""
    from agi.core.embed import Embed
    from agi.system import paths

    data = isolated_data_dir()
    try:
        path = paths.embed_path()
        one = Embed(path=path)
        for _ in range(3):
            one.events.note("картинка")
        one.flush()
        two = Embed(path=path)
        # Счётчики пережили рестарт; хвост потока честно не хранится
        # (прецедент хвостов модели себя, этап 187): прогноз требует
        # живого события — первое после рестарта молчит, второе
        # угадывает: ПЕРЕХОДЫ пережили рестарт сами (индекс
        # продолжений общий, embed.json).
        ok = (two.events.total(), two.events.tried(),
              two.events.hits()) == (3, 1, 1)
        two.events.note("картинка")
        ok = ok and two.events.foresee() == ["картинка"]
        two.events.note("картинка")
        ok = ok and (two.events.total(), two.events.tried(),
                     two.events.hits()) == (5, 2, 2)
        # Битый файл — пустая модель, не падение (тихие ошибки).
        path.write_text("{битый json", encoding="utf-8")
        three = Embed(path=path)
        ok = ok and three.events.foresee() == []
        ok = ok and three.events.total() == 0
        ok = ok and three.words() == 0
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("модель событий: перезапуск и битый файл", ok,
           "переходы пережили рестарт; мусор — пуст")


def check_no_journal_consolidation() -> None:
    """Консолидации журнала НЕТ: события чувств в тексте не живут."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    ok = not hasattr(state.embed.events, "learn_history")
    expect("модель событий: без консолидации журнала", ok,
           "события чувств живут только в живом обороте")


def check_caps() -> None:
    """Потолки: EVENT_CAP событий источника; словарь не растёт серией."""
    from agi.core import eventmodel
    from agi.perception.video import Watched

    # Длинное видео (100 кадров одной сцены) — честный потолок событий.
    watched = Watched(total=100, step=1, planned=100, watched=100,
                      skipped=0, stopped=False,
                      vectors=[[0.1]] * 100, scenes=[0])
    two = _embed()
    two.events.video_events(watched)
    ok = two.events.total() == eventmodel.EVENT_CAP
    # Словарь событий мал и не растёт с числом событий: событий
    # в потоке сколько угодно, ВИДОВ событий — десяток (токены
    # пространства имён; общий словарь не раздувается серией).
    ok = ok and two.words() <= 2  # «видео» не было: только «продолжение»
    expect("модель событий: потолки памяти", ok,
           "поток источника — {} событий; словарь мал".format(
               eventmodel.EVENT_CAP))


def check_status_line() -> None:
    """Строка «предсказание восприятия» в статусе: после опыта, не до."""
    from agi.core.state import AppState
    from agi.console import status

    empty = AppState(ram=True)
    ok = empty.embed.events.status_line() == ""
    state = AppState(ram=True)
    for _ in range(3):
        state.embed.events.note("картинка")
    ok = ok and state.embed.events.status_line() == \
        "1 из 1 событий восприятия предсказал заранее (событий всего: 3)"
    report = status.cmd_status("", state)
    ok = ok and "предсказание восприятия" in report
    fresh_report = status.cmd_status("", empty)
    ok = ok and "предсказание восприятия" not in fresh_report
    expect("модель событий: строка статуса честна", ok,
           "три числа после опыта, тишина до него")


def check_determinism() -> None:
    """Одна серия событий — одна модель и одни счётчики."""
    series = ("картинка", "картинка", "текст", "таблица", "текст")

    def play():
        one = _embed()
        for event in series:
            one.events.note(event)
        return one

    one = play()
    two = play()
    ok = one.events.foresee() == two.events.foresee()
    ok = ok and (one.events.total(), one.events.tried(),
                 one.events.hits()) == \
        (two.events.total(), two.events.tried(), two.events.hits())
    ok = ok and one.words() == two.words()
    expect("модель событий: детерминизм", ok,
           "два прогона одной серии — одна модель")


def check_live_turn_events() -> None:
    """Живой оборот: фоновый файл опыта — событие на настоящем пути."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    before = state.embed.events.total()
    # Реплика без файлов опыта событий чувств не рождает: поток —
    # только восприятие (речь живёт своими предсказателями).
    repl_turn("что такое москва", state)
    ok = state.embed.events.total() == before
    expect("модель событий: речь событием не шумит", ok,
           "реплики не считаются событиями чувств")


def check_live_program() -> None:
    """Живая программа: файлы опыта пишут модель; рост через рестарт."""
    from pathlib import Path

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
        # Своего файла у предсказателя больше нет: события живут
        # в общем embed.json (поля «events»); старый файл таблицы
        # не создаётся.
        ok = ok and not (Path(data) / "sensepredict.json").exists()
        # Вторая встреча: ещё два текста — серия «текст → текст»
        # уже выучена, четвёртое событие угадано заранее ДО чтения
        # (прогноз построен по прошлому событию потока; хвост после
        # рестарта строит первое событие — переходы пережили файл).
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
    expect("модель событий: живая программа и рестарт", ok,
           "модель из файлов опыта, попадание через перезапуск")


def run_all() -> None:
    """Все проверки этапа 174 — одной строкой для tools/selfcheck.py."""
    check_event_forecast()
    check_repeat_series()
    check_counters_honesty()
    check_repeat_is_series()
    check_namespace_isolated()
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
