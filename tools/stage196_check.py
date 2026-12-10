#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 196 (таблицы и структуры кормят ученика).

Шаг 8 столпа «Обучаемая основа» (Глобальные планы, уровень 10;
обещание этапа 195 — «заголовки и значения суть тоже слова опыта»).
Живая проба разрыва до этапа (она же — первая проверка ниже):
после чтения «города.csv» и «словарь.json» из папки опыта слова
модели — ПУСТОЙ СПИСОК: .csv/.tsv/.json писали только факты,
нейро-основа не получала НИ ОДНОГО слова. «Единый ученик» был глух
ко второму после текстов потоку знания — структурным файлам.

Этап 196 закрывает разрыв кирпичиком agi/core/embedfeed.py:
тройки ЛЮБОГО разборщика (таблицы absorb_table, структуры
jsonfeed.statements — один формат) переводятся в поток слов
«X это Y» без связки (та же чистка, что живая речь) и кормят
модель тихой учёбой (тот же протокол hear_words, что события
восприятия, умения и тексты — материал, не экзамен), слова
отмечаются живой речью пользователя (порождение может продолжать
мысль словами структурных файлов, как словами текстов).

Проверки честности:
- МЕРА не считается: файл — материал, не экзамен живой речи
  (total/tried не растут), счётчик событий растёт по потоку;
- связка «это» — служебное слово: тройка кормит ПОРЯДКОМ
  «субъект, значение», без выдуманных слов;
- битый JSON и не-UTF-8 файл ученика не трогают (разбор
  не состоялся — кормить нечем);
- детерминизм: один файл — один словарь;
- перечитывание только изменившегося файла (feed.note) —
  как у фактов.

Запускается отдельно:  python tools/stage196_check.py
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_turn

# Таблица городов: словарный стиль (мета-заголовки «термин,
# определение»), 4 строки данных.
CSV_TEXT = (
    "термин, определение\n"
    "москва, столица россии\n"
    "париж, столица франции\n"
    "берлин, столица германии\n"
    "рим, столица италии\n"
)

# Слова таблицы, которых без этапа в модели не было бы ВООБЩЕ
# (формы — как слышит модель).
CSV_WORDS = ("москва", "париж", "берлин", "рим", "столица")

# Структура: вложенность «имя — значение» (ключи и значения — слова).
JSON_TEXT = (
    '{"мадрид": "столица испании", '
    '"дельфин": "умное животное", '
    '"кит": "огромное животное океана"}'
)

# Слова структуры (ключи и значения; формы — как слышит модель).
JSON_WORDS = ("мадрид", "дельфин", "кит", "испании", "животное")

# Битый JSON: разбор не состоялся — кормить нечем.
BROKEN_JSON = '{"берлин": "столица'

# Атрибутивная таблица (без мета-заголовков): путь «ячейка ->
# заголовок» даёт «москва — это — город»; слова заголовков — тоже
# опыт (заголовок — слово столбца, честное слово разбора).
ATTR_TEXT = "город, страна\nмосква, россия\nпариж, франция\n"
ATTR_HEADER_WORD = "город"


def _fresh_state():
    """Живое состояние в изолированной папке данных (файлы не трогаем)."""
    from agi.core.state import AppState

    return AppState()


def check_gap() -> None:
    """Разрыв показан: слова таблицы и структуры живут в модели."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        from agi.system import files, paths
        folder = paths.experience_dir()
        files.ensure_dir(folder)
        (folder / "города.csv").write_text(CSV_TEXT, encoding="utf-8")
        (folder / "словарь.json").write_text(JSON_TEXT, encoding="utf-8")
        from agi.core import filefeed
        report = filefeed.read_new(state)
        expect("разрыв закрыт: оба файла прочитаны",
               "города.csv" in report and "словарь.json" in report,
               report)
        words = state.embed.all_words()
        missed_csv = [word for word in CSV_WORDS if word not in words]
        missed_json = [word for word in JSON_WORDS if word not in words]
        expect("разрыв закрыт: слова таблицы в модели",
               not missed_csv,
               "нет слов: {}".format(", ".join(missed_csv)) if missed_csv
               else "{} слов в словаре".format(len(words)))
        expect("разрыв закрыт: слова структуры в модели",
               not missed_json,
               "нет слов: {}".format(", ".join(missed_json)) if missed_json
               else "{} слов в словаре".format(len(words)))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def check_quiet_protocol() -> None:
    """Протокол честен: мера не считается, слова — живая речь."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        from agi.system import files, paths
        folder = paths.experience_dir()
        files.ensure_dir(folder)
        (folder / "города.csv").write_text(CSV_TEXT, encoding="utf-8")
        from agi.core import filefeed
        filefeed.read_new(state)
        expect("мера живой речи на файле не считается",
               state.embed.total() == 0 and state.embed.tried() == 0,
               "реплик-меры: {}, прогнозов: {}".format(
                   state.embed.total(), state.embed.tried()))
        expect("события тихого потока копятся",
               state.embed.sense_count() > 0,
               "событий: {}".format(state.embed.sense_count()))
        from agi.core import embedwords
        expect("слова таблицы — живая речь пользователя",
               all(embedwords.heard_user(state.embed, word)
                   for word in CSV_WORDS),
               "слова в книге живой речи")
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def check_broken_files() -> None:
    """Битый JSON и не-UTF-8 ученика не трогают."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        from agi.system import files, paths
        folder = paths.experience_dir()
        files.ensure_dir(folder)
        (folder / "битый.json").write_text(BROKEN_JSON, encoding="utf-8")
        (folder / "кривая.csv").write_bytes(b"\xff\xfe\x00bad")
        from agi.core import filefeed
        filefeed.read_new(state)
        expect("битые файлы не кормят модель",
               state.embed.all_words() == [],
               "слов в модели: {}".format(len(state.embed.all_words())))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def check_words_of_triple() -> None:
    """Кирпичик перевода: тройка -> поток слов без связки и шума."""
    from agi.core import embedfeed
    from agi.core.embed import Embed

    model = Embed()
    words = embedfeed.triple_words(model, "москва это столица россии")
    expect("тройка кормит порядком без связки",
           words == ["москва", "столица", "россии"],
           "поток: {}".format(words))
    # Чистка честна: служебные слова (STOP) — не смысл; связка «это»
    # исчезла, как во фразе без связки.
    fed = embedfeed.feed_triples(model, [
        ("москва", "столица россии", "строка"),
        ("париж", "столица франции", "строка"),
    ])
    expect("счётчик честен: каждая непустая тройка скормлена",
           fed == 2, "скормлено: {}".format(fed))
    expect("слова троек в модели",
           all(word in model.all_words()
               for word in ("москва", "столица", "париж")),
           "слова: {}".format(sorted(model.all_words())))


def check_attribute_headers() -> None:
    """Атрибутивная таблица: слова заголовков — тоже опыт."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        from agi.system import files, paths
        folder = paths.experience_dir()
        files.ensure_dir(folder)
        (folder / "атрибуты.csv").write_text(ATTR_TEXT, encoding="utf-8")
        from agi.core import filefeed
        filefeed.read_new(state)
        expect("слово заголовка — опыт ученика",
               ATTR_HEADER_WORD in state.embed.all_words(),
               "слова: {}".format(sorted(state.embed.all_words())))
        from agi.core import triples
        expect("факт по заголовку написан",
               state.memory.get_fact(
                   triples.triple_key("москва", ATTR_HEADER_WORD))
               == ATTR_HEADER_WORD,
               "факт москва: {}".format(state.memory.get_fact(
                   triples.triple_key("москва", ATTR_HEADER_WORD))))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def check_determinism() -> None:
    """Детерминизм: одна таблица — один словарь."""
    from agi.core import embedfeed
    from agi.core import tabfeed
    from agi.core.embed import Embed

    found, _rows, _mismatched, _truncated = tabfeed.absorb_table(
        CSV_TEXT, ",")
    one = Embed()
    two = Embed()
    embedfeed.feed_table(one, found)
    embedfeed.feed_table(two, found)
    expect("детерминизм: один файл — один словарь",
           one.all_words() == two.all_words()
           and one.sense_count() == two.sense_count(),
           "{} и {} слов".format(len(one.all_words()),
                                 len(two.all_words())))


def check_reread() -> None:
    """Перечитывается только изменившийся файл — события не двоятся."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        from agi.system import files, paths
        folder = paths.experience_dir()
        files.ensure_dir(folder)
        (folder / "города.csv").write_text(CSV_TEXT, encoding="utf-8")
        from agi.core import filefeed
        filefeed.read_new(state)
        first_events = state.embed.sense_count()
        first_words = len(state.embed.all_words())
        expect("первое чтение накормило ученика",
               first_events > 0 and first_words > 0,
               "событий: {}, слов: {}".format(first_events, first_words))
        filefeed.read_new(state)  # файл не менялся — тишина
        expect("неизменный файл не кормит второй раз",
               state.embed.sense_count() == first_events
               and len(state.embed.all_words()) == first_words,
               "событий: {} (было {}), слов: {} (было {})".format(
                   state.embed.sense_count(), first_events,
                   len(state.embed.all_words()), first_words))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def check_live_dialog() -> None:
    """Живая программа: настоящий оборот с файлами кормит ученика."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        from agi.system import files, paths
        folder = paths.experience_dir()
        files.ensure_dir(folder)
        (folder / "города.csv").write_text(CSV_TEXT, encoding="utf-8")
        # Фоновый опрос (этап 73): файл подхватывается во время диалога.
        from agi.core import filefeed
        for _turn in range(filefeed.POLL_EVERY):
            repl_turn("мы говорили о городах", state)
        expect("живой оборот: файл прочитан фоновым опросом",
               "москва" in state.embed.all_words(),
               "слова: {}".format(sorted(state.embed.all_words())))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 196 (структурный корм ученика)."""
    check_gap()
    check_quiet_protocol()
    check_broken_files()
    check_words_of_triple()
    check_attribute_headers()
    check_determinism()
    check_reread()
    check_live_dialog()


if __name__ == "__main__":
    run_all()
    print("Проверки этапа 196 пройдены.")
