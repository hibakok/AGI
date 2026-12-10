# -*- coding: utf-8 -*-
"""Проверки этапа 198 (потолок книги: длинный текст ест порциями).

Шаг 9 столпа «Обучаемая основа» (уровень 10 «Глобальных планов»,
обещание ревизии 8 — «тексты длиннее потолка съедаются частично,
честно»): до этапа книга длиннее SENTENCE_CAP=128 предложений кормила
ученика ТОЛЬКО первыми 128 предложениями — навсегда (файл помечался
прочитанным, хвост не попадал в пространство смысла ВООБЩЕ). Факты
при этом писались целиком — «любые данные как опыт» был правдой
для памяти фактов и ЛОЖЬЮ для обучаемого субстрата: самый богатый
корм (длинный текст) терялся молча.

Этап 198 закрывает разрыв порциями: позиция книги (сколько смысловых
предложений съедено) живёт в списке прочитанных (data/feed.json,
четвёртое поле записи); недочитанная книга — «новая» на каждом
чтении папки опыта, пока не дочитана (прецедент MAX_FILES: встреча
не тяжелеет, остаток честно обещан «в следующие встречи»).

Что проверяется (живыми пробами по коду):

1. КИРПИЧИК ПОРЦИИ: feed_portion кормит с позиции, пустые предложения
   не считаются, потолок честен («ещё есть» — книга продолжится);
2. РЕЕСТР ПОЗИЦИЙ: note_portion/is_pending/position — договор честен
   (правленный файл — книга с нуля), старый формат без позиции
   читается как дочитанный, битая позиция — книга заново;
3. ФАКТЫ ЦЕЛИКОМ: первая встреча книги пишет ВСЕ знания (разбор
   не режется порциями), ученик ест смысл порциями;
4. ПРОДОЛЖЕНИЕ: вторая встреча продолжает с позиции — без повторного
   разбора фактов («уже знал» не шумит), слова хвоста входят в модель;
5. ДОЧИТАЛ: последняя порция снимает позицию — четвёртая встреча
   молчит (баннер не шумит прочитанной книгой, модель не меняется);
6. СОБЫТИЯ ЧЕСТНЫ: порция — живой корм (счётчик событий растёт),
   консолидация журнала по-прежнему БЕЗ счётчика (регресс этапа 195);
7. ЖИВАЯ ПРОГРАММА: настоящий запуск — книга 300 предложений ест
   три встречи (128+128+44), факт из хвоста отвечает с ПЕРВОЙ встречи.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil

from checklib import expect, isolated_data_dir

# Книга пробы: 300 фактосных предложений по два уникальных слова —
# «абзацN это пунктN» (фактами и смыслом одновременно; «это» —
# служебное слово модели, пары обучения чисты).
BOOK_LEN = 300


def book_text(count: int = BOOK_LEN) -> str:
    """Книга пробы: count предложений с уникальными словами."""
    return "\n".join("абзац{} это пункт{}.".format(i, i)
                     for i in range(1, count + 1))


def _fresh_state():
    """Живое состояние в изолированной папке данных (файлы не трогаем)."""
    from agi.core.state import AppState

    return AppState()


def check_portion_brick() -> None:
    """Кирпичик порции: позиция, пустые предложения, потолок честен."""
    from agi.core import embedtext
    from agi.core.state import AppState

    state = AppState(ram=True)
    # 130 смысловых предложений + пустые между ними (не опыт и не позиция).
    sents = ["абзац{} это пункт{}.".format(i, i)
             for i in range(1, 131)]
    for i in range(0, 10):
        sents.insert(i * 3, "…")
    first = embedtext.feed_portion(state.embed, sents, 0)
    expect("порция: первая встреча — потолок предложений",
           first == (embedtext.SENTENCE_CAP,
                     embedtext.SENTENCE_CAP, True), str(first))
    second = embedtext.feed_portion(state.embed, sents, first[1])
    expect("порция: продолжение — остаток без потолка",
           second == (130 - embedtext.SENTENCE_CAP, 130, False),
           str(second))
    tail = embedtext.feed_portion(state.embed, sents, 130)
    expect("порция: дочитанная книга — тишина",
           tail == (0, 130, False), str(tail))
    expect("порция: события — живой корм по числу съеденных",
           state.embed.sense_count() == 130,
           str(state.embed.sense_count()))


def check_feed_positions() -> None:
    """Реестр позиций: договор честен, старый формат совместим."""
    from agi.core.feed import Feed

    feed = Feed()
    feed.note_portion("книга.txt", 100, 1.0, 128)
    expect("реестр: недочитанная книга — продолжение ждёт",
           feed.is_pending("книга.txt", 100, 1.0)
           and not feed.is_new("книга.txt", 100, 1.0),
           "pending/new")
    expect("реестр: позиция читается по меткам",
           feed.position("книга.txt", 100, 1.0) == 128,
           str(feed.position("книга.txt", 100, 1.0)))
    expect("реестр: правленный файл — книги нет (с нуля)",
           not feed.is_pending("книга.txt", 100, 2.0)
           and feed.is_new("книга.txt", 100, 2.0)
           and feed.position("книга.txt", 100, 2.0) == 0,
           "правленный файл")
    feed.note("книга.txt", 100, 1.0)
    expect("реестр: дочитанная книга — обычная запись",
           not feed.is_pending("книга.txt", 100, 1.0)
           and not feed.is_new("книга.txt", 100, 1.0))
    # Старый формат без позиции (до этапа 198) — дочитанный файл.
    feed._items = [("старый.txt", 50, 3.0)]
    expect("реестр: старый формат — не продолжение",
           not feed.is_pending("старый.txt", 50, 3.0)
           and feed.position("старый.txt", 50, 3.0) == 0)
    # Битая позиция в ФАЙЛЕ — запись отбрасывается, книга читается
    # заново честно (входная точка — _parse, не внутренний список).
    expect("реестр: битая позиция — запись отброшена",
           Feed._parse([["битый.txt", 50, 3.0, -1]]) == [],
           str(Feed._parse([["битый.txt", 50, 3.0, -1]])))
    feed._items = [("битый.txt", 50, 3.0, 128)]
    expect("реестр: позиция без записи о файле — не продолжение",
           not feed.is_pending("битый.txt", 50, 4.0))


def check_book_meetings() -> None:
    """Книга встречами: факты целиком, смысл порциями, тишина в конце."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        from agi.system import files, paths
        folder = paths.experience_dir()
        files.ensure_dir(folder)
        (folder / "книга.txt").write_text(book_text(), encoding="utf-8")
        from agi.core import filefeed
        # Первая встреча: факты — ВСЕ 300, смысл — 128 предложений.
        first = filefeed.read_new(state)
        expect("встреча 1: факты целиком (300 знаний)",
               "выучил 300" in first, first[:200])
        expect("встреча 1: книга обещана по частям",
               "Книга длинная" in first, first[:300])
        words = state.embed.all_words()
        head = [i for i in range(1, BOOK_LEN + 1)
                if "абзац{}".format(i) in words]
        expect("встреча 1: смысл — только первая порция",
               len(head) == filefeed.embedtext.SENTENCE_CAP,
               "абзацев в модели: {}".format(len(head)))
        # Факт из хвоста отвечает С ПЕРВОЙ встречи (факты не режутся).
        from checklib import mind_reply
        tail_fact = mind_reply(state, "что такое абзац300")
        expect("встреча 1: факт хвоста отвечает (факты целиком)",
               "пункт300" in tail_fact, tail_fact[:120])
        # Вторая встреча: продолжение — без повторного разбора фактов.
        second = filefeed.read_new(state)
        expect("встреча 2: баннер — продолжение книги",
               "продолжил книгу" in second, second[:300])
        expect("встреча 2: повторного разбора фактов нет",
               "выучил" not in second, second[:300])
        words = state.embed.all_words()
        head = [i for i in range(1, BOOK_LEN + 1)
                if "абзац{}".format(i) in words]
        expect("встреча 2: смысл — две порции",
               len(head) == 2 * filefeed.embedtext.SENTENCE_CAP,
               "абзацев в модели: {}".format(len(head)))
        # Третья встреча: дочитал — позиция снята.
        third = filefeed.read_new(state)
        expect("встреча 3: баннер — дочитал",
               "дочитал книгу" in third, third[:300])
        words = state.embed.all_words()
        head = [i for i in range(1, BOOK_LEN + 1)
                if "абзац{}".format(i) in words]
        expect("встреча 3: смысл — вся книга",
               len(head) == BOOK_LEN,
               "абзацев в модели: {}".format(len(head)))
        # Четвёртая встреча: тишина — прочитанная книга не шумит.
        fourth = filefeed.read_new(state)
        expect("встреча 4: прочитанная книга молчит",
               fourth == "", repr(fourth[:120]))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def check_replay_without_counter() -> None:
    """Консолидация журнала — без счётчика событий (регресс этапа 195)."""
    from agi.core import embedtext
    from agi.core.state import AppState

    state = AppState(ram=True)
    sents = ["абзац{} это пункт{}.".format(i, i) for i in range(1, 200)]
    fed = embedtext.replay_sents(state.embed, sents)
    expect("консолидация: потолок прежний",
           fed == embedtext.SENTENCE_CAP, str(fed))
    expect("консолидация: событий не прибавилось",
           state.embed.sense_count() == 0, str(state.embed.sense_count()))


def check_live_program() -> None:
    """Живая программа: книга 300 предложений ест три встречи."""
    data = isolated_data_dir()
    try:
        from agi.system import files, paths
        folder = paths.experience_dir()
        files.ensure_dir(folder)
        (folder / "книга.txt").write_text(book_text(), encoding="utf-8")
        from checklib import run_program
        first = run_program("что такое абзац300\nвыход\n").stdout
        expect("живой запуск: факты хвоста с первой встречи",
               "пункт300" in first, first[-300:])
        expect("живой запуск: договор о частях назван",
               "Книга длинная" in first, first[:400])
        second = run_program("выход\n").stdout
        expect("живой запуск: вторая встреча — продолжение",
               "продолжил книгу" in second, second[:400])
        third = run_program("выход\n").stdout
        expect("живой запуск: третья встреча — дочитал",
               "дочитал книгу" in third, third[:400])
        fourth = run_program("выход\n").stdout
        banner = fourth.split("\nВы>")[0]
        expect("живой запуск: четвёртая встреча молчит",
               "книга" not in banner, banner[:300])
        # Позиция книги пережила перезапуски в data/feed.json.
        feed_path = paths.feed_path()
        raw = files.read_text(feed_path)
        records = json.loads(raw) if raw else []
        expect("живой запуск: позиция снята (книга дочитана)",
               all(len(record) == 3 for record in records)
               if records else False, str(records))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 198 одной командой."""
    check_portion_brick()
    check_feed_positions()
    check_book_meetings()
    check_replay_without_counter()
    check_live_program()


if __name__ == "__main__":
    run_all()
