# -*- coding: utf-8 -*-
"""Проверки этапа 306 (0.297.0): ПОТОК ВОСПРИЯТИЯ — субстрат слышит
увиденное и услышанное.

Столп «Порождение смыслом» (уровень 10 «Глобальных планов», монтаж
(3) планов части 11; живая проба ДО кода — tools/probe306_before.py,
заморожена той же сессией, сцена Д: картинка кормила нейро-основу
embed (этап 181), а СИМВОЛЬНАЯ модель порождения была глуха к потоку
чувств — пары 439 -> 439, символов 28 -> 28; единое восприятие
требования 5 цели на новом субстрате не жило). Этап 306 замыкает
контур: НОВЫЙ кирпичик neurogen.hear_stream (та же математика пар,
ЧЕТЫРЕ честные валюты оборота — речь, ответы, восприятие; отдельный
счётчик «реплик восприятия») + провод в ОДНОМ месте всех трёх
читателей опыта (embedsense._feed: imagefeed, soundfeed, videofeed).

Честная граница пробы (замер кривой сессии): порождение увиденного
имени требует материала — 8 и 20 картинок «мороз» argmax не
переворачивают («моро» -> «ооооо»), 40 (240 пар) — переворачивают
(«моро» -> «з»): субстрат учится встречами, как вся программа;
граница ёмкости — материал шага (5) столпа.

Что проверяется:

1. ПОТОК КОРМИТ СУБСТРАТ: картинки растят пары и счётчик «реплик
   восприятия»; реплики РЕЧИ и ответов не тронуты (картинка — не
   речь, как события чувств у embed.events).
2. НОВЫЕ СИМВОЛЫ: имя с буквами вне словаря («фьорд») заводится
   — субстрат узнаёт даже новые символы из увиденного.
3. ЗВУК И ВИДЕО ТОЖЕ: имена звуков и повтор имени видео по сценам
   (серия — не тавтология) кормят модель.
4. ПУСТОЕ ИМЯ — ТИШИНА: голый номер файла ученика не будит.
5. ВИДЕННОЕ ПОРОЖДАЕТСЯ: 40 картинок «мороз» — порождение
   продолжает имя («моро» -> «з»), целое имя кончается границей
   слова (честное None); до порога (8 картинок) порождение argmax
   не держит — граница ёмкости честна.
6. СТАТУС ЧЕСТЕН: строка «символьная модель» называет восприятие
   своей валютой; реплик речи — ноль.
7. РЕСТАРТ: счётчик «реплик восприятия» переживает перезапуск
   файлом neurogen.json (поле «streamed»); старый файл без поля
   читается нулём — эволюция формата, не слом.
8. ЖИВАЯ ПРОГРАММА: настоящая встреча с папкой опыта (40 картинок)
   — «статус» называет восприятие, файл на диске держит счётчик.

Запуск: python tools/stage306_check.py (или из selfcheck).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from checklib import expect, flat, isolated_data_dir, run_program

# Сколько картинок кормят порождение имени (замер кривой сессии:
# 8/20 — argmax не перевернулся, 40 — перевернулся; честная граница
# материала — в докстринге этапа).
LEARN_MEETS = 40


def check_stream_feeds_substrate() -> None:
    """1–2: картинки кормят субстрат; новые символы заводятся."""
    from agi.core import embedsense
    from agi.core.state import AppState

    state = AppState(ram=True)
    pairs0 = state.neurogen.pairs()
    chars0 = state.neurogen.chars()
    for i in range(3):
        embedsense.hear_image(state, "мороз{}.ppm".format(i))
    expect("306-поток: картинки кормят субстрат (пары растут)",
           state.neurogen.pairs() > pairs0
           and state.neurogen.streamed() == 3,
           "пары {}->{}, восприятия {}".format(
               pairs0, state.neurogen.pairs(),
               state.neurogen.streamed()))
    expect("306-поток: реплики речи и ответов не тронуты",
           state.neurogen.heard() == 0
           and state.neurogen.answered() == 0,
           "речь {}/ответы {}".format(
               state.neurogen.heard(), state.neurogen.answered()))
    embedsense.hear_image(state, "фьорд.ppm")
    expect("306-символы: новые буквы увиденного заводятся",
           state.neurogen.chars() > chars0,
           "символов {}->{}".format(chars0, state.neurogen.chars()))


def check_sound_video_stream() -> None:
    """3–4: звук и видео кормят модель; пустое имя — тишина."""
    from agi.core import embedsense
    from agi.core.state import AppState

    state = AppState(ram=True)
    pairs0 = state.neurogen.pairs()
    embedsense.hear_sound(state, "шум волн.wav")
    sound_pairs = state.neurogen.pairs() - pairs0
    expect("306-звук: имя звука кормит субстрат",
           sound_pairs > 0 and state.neurogen.streamed() == 1,
           "пары {}, восприятия {}".format(
               sound_pairs, state.neurogen.streamed()))
    embedsense.hear_video(state, "гроза-заря", [0, 4, 9])
    video_pairs = state.neurogen.pairs() - pairs0 - sound_pairs
    # Серия видео (имя повторено сценами) длиннее одиночного имени —
    # потолок пар PAIR_CAP держит цену, но материал серии честно
    # больше одного повтора имени звука.
    expect("306-видео: серия сцен кормит длиннее имени звука",
           video_pairs >= sound_pairs and state.neurogen.streamed() == 2,
           "звук {}, видео {}, восприятия {}".format(
               sound_pairs, video_pairs, state.neurogen.streamed()))
    # Пустое имя (голый номер) — тишина: ученика не будит.
    embedsense.hear_image(state, "007.png")
    expect("306-тишина: имя без слов ученика не будит",
           state.neurogen.streamed() == 2
           and state.neurogen.pairs() == pairs0 + sound_pairs + video_pairs,
           "восприятия {}, пары {}".format(
               state.neurogen.streamed(), state.neurogen.pairs()))


def check_seen_name_generated() -> None:
    """5: виденное имя живёт в порождении (граница материала честна)."""
    from agi.core import embedsense
    from agi.core.state import AppState
    from agi.core import neurospeak

    # До порога материала argmax не держит (замер кривой: 8 картинок
    # — «ооооо») — честная граница ёмкости, не дефект провода.
    thin = AppState(ram=True)
    for i in range(8):
        embedsense.hear_image(thin, "мороз{}.ppm".format(i))
    expect("306-граница: 8 картинок — порождение ещё не держит имя",
           neurospeak.generate("моро", thin) != "з",
           str(neurospeak.generate("моро", thin)))
    # Материал собрался (40 картинок — замер сессии) — имя звучит
    # из распределения увиденного: «моро» -> «з».
    state = AppState(ram=True)
    for i in range(LEARN_MEETS):
        embedsense.hear_image(state, "мороз{}.ppm".format(i))
    made = neurospeak.generate("моро", state)
    expect("306-порождение: увиденное имя продолжается («моро» -> «з»)",
           made == "з", str(made))
    # Целое имя кончается границей слова — порождение молчит
    # (пробел — честный стоп, как у neurospeak).
    expect("306-порождение: целое имя — граница слова (None)",
           neurospeak.generate("мороз", state) is None,
           str(neurospeak.generate("мороз", state)))


def check_status_honest() -> None:
    """6: статус называет восприятие своей валютой."""
    from agi.core import embedsense
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Свежая модель честно называет нули всех четырёх валют (тишина
    # в «статусе» держится слоем показа — pairs()==0, статус.py;
    # живая проверка ниже видит её в настоящем выводе).
    expect("306-статус: свежая модель — честные нули",
           "пар 0" in state.neurogen.status_line()
           and "восприятия 0" in state.neurogen.status_line(),
           state.neurogen.status_line())
    for i in range(3):
        embedsense.hear_image(state, "мороз{}.ppm".format(i))
    line = state.neurogen.status_line()
    expect("306-статус: восприятие названо своей валютой",
           "восприятия 3" in line and "реплик речи 0" in line, line)


def check_persistence() -> None:
    """7: счётчик восприятия переживает рестарт; старый файл — ноль."""
    from agi.core import embedsense
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        for i in range(3):
            embedsense.hear_image(state, "мороз{}.ppm".format(i))
        state.neurogen.flush()
        del state
        restarted = AppState()
        expect("306-рестарт: счётчик восприятия пережил рестарт",
               restarted.neurogen.streamed() == 3
               and restarted.neurogen.pairs() > 0,
               "восприятия {}, пары {}".format(
                   restarted.neurogen.streamed(),
                   restarted.neurogen.pairs()))
        # Старый файл без поля «streamed» читается нулём — эволюция
        # формата, не слом (прецедент own_hits у модели себя).
        path = Path(data) / "neurogen.json"
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw.pop("streamed", None)
        path.write_text(json.dumps(raw, ensure_ascii=False),
                        encoding="utf-8")
        del restarted
        old = AppState()
        expect("306-рестарт: старый файл без «streamed» — ноль",
               old.neurogen.streamed() == 0, str(old.neurogen.streamed()))
        expect("306-рестарт: материал пар прежним жив",
               old.neurogen.pairs() > 0 and old.neurogen.chars() > 0,
               "пары {}, символов {}".format(
                   old.neurogen.pairs(), old.neurogen.chars()))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_live_program() -> None:
    """8: живая встреча — картинки опыта кормят субстрат на диске."""
    data = isolated_data_dir()
    try:
        folder = Path(data) / "опыт"
        folder.mkdir(parents=True)
        for i in range(LEARN_MEETS):
            (folder / "{}_мороз.ppm".format(i)).write_bytes(
                "P6\n8 8\n255\n".encode() + bytes([200, 220, 255]) * 64)
        first = run_program("статус\nвыход\n")
        text = flat(first.stdout)
        expect("живая: статус называет реплики восприятия",
               "восприятия {}".format(LEARN_MEETS) in text,
               first.stdout[-400:])
        # Файл на диске держит счётчик (прощание пишет модель — flush).
        raw = json.loads((Path(data) / "neurogen.json").read_text(
            encoding="utf-8"))
        expect("живая: файл модели держит счётчик восприятия",
               raw.get("streamed") == LEARN_MEETS, str(raw.get("streamed")))
        # Перезапуск: счётчик и материал пережили рестарт.
        second = run_program("статус\nвыход\n")
        text2 = flat(second.stdout)
        expect("живая: перезапуск — восприятие прежним числом",
               "восприятия {}".format(LEARN_MEETS) in text2,
               second.stdout[-400:])
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 306 (порядок — как в докстринге модуля)."""
    check_stream_feeds_substrate()
    check_sound_video_stream()
    check_seen_name_generated()
    check_status_honest()
    check_persistence()
    check_live_program()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    import sys

    sys.exit(1 if FAIL else 0)
