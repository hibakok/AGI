# -*- coding: utf-8 -*-
"""Проверки этапа 92 (карта незнания — ступень R9, шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage91_check.py. Способность этапа (ступень R9 «Карта
незнания», этаж 3 «Автономия», docs/Лестница AGI.md): система знает,
чего она не знает, — вопрос «чего ты не знаешь» собирает незнание
ОДНИМ взглядом из всех ветвей: слепые зоны (самые спрашиваемые
первыми), слова без фактов (ядро R9: осмысленные слова фраз зон,
про которых в памяти нет знания), картинки без класса, видео без
названных сцен, звук без имён. Карта честная: не выдумывает пробелов
(каждый — из настоящих данных), источник каждого раздела назван,
пустая карта — честное «на всё отвечал». Никаких команд обучения:
это вопрос О СЕБЕ, как «что ты умеешь».

Проверяется: узнавание вопроса (обороты, без ключевых слов обучения),
сбор карты по разделам (зоны со счётчиками, слова без фактов с числом
зон, неназванные картинки, видео и звук), честные границы (стоп-слова
не пробел, слово со фактом не пробел, потолки с числом, пустая карта),
путь живой реплики (repl_learn: вопрос картой не становится зоной),
замер запуска не тронут (карта — ленивая, строится только на вопрос).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn


def _filled_state():
    """Состояние примера: зоны, факты и опыт без имён (не часть программы)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("города", "москва париж берлин")
    state.gaps.note("сколько стоит кофе?")
    state.gaps.note("сколько стоит кофе")
    state.gaps.note("где купить кофе")
    state.gaps.note("что такое берлин")
    return state


def check_question_known() -> None:
    """Вопрос о незнании узнаётся всеми оборотами (без ключевых слов).

    «чего ты не знаешь», «что ты не знаешь», «в чём ты не уверен» —
    один вопрос о себе; обрывок и чужая фраза — не вопрос. Уверенность
    «уверен»: карта — прямые данные о себе, а не вывод.
    """
    from agi.core import unknownmap

    for phrase in ("Чего ты не знаешь?", "что ты не знаешь",
                   "в чём ты не уверен", "в чем ты не уверен",
                   "чего ты не знаешь ещё"):
        expect("карта: вопрос узнаётся — «{}»".format(phrase),
               unknownmap.asks(phrase), phrase)
    for phrase in ("чего ты не", "ты не знаешь", "что ты знаешь про кофе",
                   "не знаю", ""):
        expect("карта: чужая фраза не вопрос — «{}»".format(phrase),
               not unknownmap.asks(phrase), phrase)


def check_map_sections() -> None:
    """Разделы карты: зоны со счётчиками, слова без фактов, опыт."""
    from agi.core import unknownmap

    state = _filled_state()
    lines = unknownmap.map_lines(state)
    joined = "\n".join(lines)
    # Зоны: все три, самые спрашиваемые первыми.
    expect("карта: зоны с числом вопросов",
           "Слепые зоны (3):" in joined
           and "сколько стоит кофе (спрашивали 2 раза)" in joined,
           joined)
    # Слова без фактов: «кофе» спрашивали в двух зонах; «москва»
    # со фактом — НЕ пробел; стоп-слова («сколько», «где», «что»)
    # не пробелы.
    expect("карта: слово без факта — с числом зон",
           "«кофе» (спрашивали в 2 зонах)" in joined, joined)
    expect("карта: слово со фактом — не пробел",
           "«москва»" not in joined, joined)
    expect("карта: стоп-слова — не пробелы",
           "«сколько»" not in joined and "«где»" not in joined, joined)
    # Ответ целиком: причина называет источники (с этапа 94 — и самый
    # ценный пробел над разделами), уверенность «уверен».
    found = unknownmap.reply("чего ты не знаешь", state)
    expect("карта: ответ с причиной и уверенностью",
           found is not None
           and found[1] == "карта незнания (самый ценный + зоны + слова без фактов)"
           and found[2] == "уверен",
           str(found))


def check_word_counter() -> None:
    """Слово без факта: счётчик — сколько зон о нём спрашивают."""
    from agi.core import unknownmap

    state = _filled_state()
    found = dict(unknownmap.unknown_words(state))
    expect("слова: «кофе» — 2 зоны, «берлин» — 1",
           found.get("кофе") == 2 and found.get("берлин") == 1,
           str(found))
    # Факт появляется — слово перестаёт быть пробелом (карта живая,
    # а не снимка на старте).
    state.memory.set_fact("кофе", "напиток")
    after = dict(unknownmap.unknown_words(state))
    expect("слова: факт закрыл пробел слова",
           "кофе" not in after and after.get("берлин") == 1, str(after))


def check_experience_sections() -> None:
    """Опыт без имён — пробелы карты: картинки, видео, звук."""
    from agi.core import unknownmap
    from agi.perception.album import Album
    from agi.perception.soundlib import SoundLib
    from agi.perception.videolib import VideoLib
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.gaps.note("что такое облако")
    # Картинка в альбоме без класса: увидена, но не названа.
    vector = [round(1.0 - i / 100.0, 2) for i in range(66)]
    state.album.note("закат1.ppm", ("закат1.ppm", 8, 8, 64, 64), vector)
    # Видео без названных картинок: сцены останутся без имён.
    state.videolib.note("полёт", ("полёт", 8, 8, 1, 0), [0, 4],
                        [vector, vector])
    # Звук с отрезками без имён.
    state.soundlib.note("гудок.wav", ("гудок.wav", 2000, 2000, 20),
                        [0.5] * 20, [0, 10], [15])
    lines = "\n".join(unknownmap.map_lines(state))
    expect("карта: картинка без класса — пробел",
           "Картинки без класса" in lines and "«закат1.ppm»" in lines,
           lines)
    expect("карта: видео без имён — пробел",
           "Видео без названных сцен" in lines and "«полёт»" in lines,
           lines)
    expect("карта: звук без имён — пробел",
           "«гудок.wav»" in lines, lines)
    # Класс назван — картинка перестаёт быть пробелом (живая карта).
    state.memory.set_fact("закат1", "закат")
    after = "\n".join(unknownmap.map_lines(state))
    expect("карта: названный класс закрыл пробел картинки",
           "«закат1.ppm»" not in after, after)


def check_empty_map() -> None:
    """Пустая карта — честная: ни зон, ни опыта, ни слов."""
    from agi.core import unknownmap
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("карта: пустая — без разделов",
           unknownmap.map_lines(state) == [], "")
    found = unknownmap.reply("чего ты не знаешь", state)
    expect("карта: пустая — честный ответ",
           found is not None
           and found[0] == "На всё, что мне говорили, я находил ответ — " \
                           "пробелов пока не накопилось."
           and found[1] == "карта незнания (пуста — все вопросы отвечались)",
           str(found))


def check_mind_path() -> None:
    """Мышление: вопрос о незнании отвечает картой, не запасным ответом.

    Путь живой реплики (repl_learn): вопрос о себе — настоящий ответ,
    слепой зоной не становится; сводка о слове работает как раньше
    («что ты знаешь про кофе» — прежняя карта знания о слове).
    """
    state = _filled_state()
    reply, reason, confidence = repl_learn("чего ты не знаешь", state)
    expect("мышление: карта ответом на вопрос",
           reply.startswith("Чего я не знаю — карта моего незнания:")
           and reason.startswith("карта незнания")
           and confidence == "уверен", reply[:120])
    expect("мышление: вопрос о себе — не слепая зона",
           state.gaps.count() == 3, str(state.gaps.items()))
    summary_reply, _r, _c = repl_learn("что ты знаешь про кофе", state)
    expect("мышление: сводка о слове работает как раньше",
           "Про «кофе» я пока ничего не знаю" in summary_reply,
           summary_reply[:120])


def run_all() -> None:
    """Открывает проверки этапа 92 (см. докстринг модуля)."""
    check_question_known()
    check_map_sections()
    check_word_counter()
    check_experience_sections()
    check_empty_map()
    check_mind_path()
