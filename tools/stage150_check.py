# -*- coding: utf-8 -*-
"""Проверки этапа 150 (ревизия направления: ассоциативное поле).

Ревизия 07.12.2026 (третья, сессия 07.12.2026 — четырнадцатая)
задала главный вопрос: почему программа ещё не AGI, и нашла
корень в коде — знание живёт символьными записями с точными
совпадениями строк, а единого пространства, где смысл слова —
его связи из опыта, нет (полный разбор — docs/Критический
разбор.md). Ассоциативное поле — первый кирпич такого
пространства: взвешенная сеть совместной встречаемости понятий,
выучиваемая из ВСЕГО опыта. С R6–R8 все модальности сводятся
в общую книгу фактов памяти — поле учится прямо из неё, поэтому
связи между модальностями («кот3» из зрения ↔ «кот» из речи)
рождаются сами; второй источник — живая речь (употребление —
опыт, как у человека: значение слова из того, рядом с чем оно
встречалось).

Что даёт поле сегодня: вопросы «чем похожи X и Y» / «с чем
связано X» отвечаются выученными связями — «москва» и «париж»
дают «столица», вывод, которого не даёт ни одна строковая
ветвь (аналогия требует списков, факт — точного совпадения).

Правки этапа:

1. agi/core/field.py — поле: части фактов (производная памяти,
   ленивая инкрементальная синхронизация) и речи (переживает
   перезапуск); потолки понятий и слов фразы; корень морфологии
   для незнакомой формы слова; is_question — обороты вопроса
   живут здесь, поле своим вопросам не учится;
2. agi/core/fieldmind.py — ветвь мышления над полем: разбор двух
   оборотов, честные ответы с числом встреч и пометкой
   «вывод, не факт»;
3. agi/core/storage.py — load_pairs / save_pairs (формат файла
   data/field.json, битый файл читается пустым);
4. mind.py — источник после рефлексов, до знакомых слов; вопрос
   поля не делится на составные части (прецедент этапа 106);
5. repl.py — наблюдение каждой реплики; answerkind — вид
   «ассоциации»; skills — умение; state/paths — компонент
   и путь.

Что проверяется (быстро, без долгих прогонов — потолок сессии):

1. ОБУЧЕНИЕ ИЗ ФАКТОВ КРОСС-МОДАЛЬНО: текстовые факты дают общее
   («столица» для москва/париж), зрение+текст дают общего соседа
   («кот3» ↔ «животное» через «кот») — связи между модальствами
   без новых правил на каждый формат;
2. ОБУЧЕНИЕ ИЗ РЕЧИ: реплики связывают слова; вопрос поля не
   учит поле самому себе («связано» не ассоциируется с предметами);
3. СИНХРОНИЗАЦИЯ ЧЕСТНА: новые факты дают пары, изменённый факт
   снимает старые пары и ставит новые, забытый — снимает свои;
   детерминизм — одни факты дают одно и то же поле;
4. ПЕРСИСТЕНТНОСТЬ: часть речи переживает перезапуск файлом,
   битый файл читается пустым полем, а не падением;
5. ПОТОЛКИ: служебные слова не связываются, фраза учится по
   потолку слов (длинный абзац не рвёт память);
6. ФОРМЫ СЛОВ: вопрос в падеже («москвы») находит ассоциаты
   «москва» по корню — понимание форм без обучения;
7. ЖИВОЙ ОБОРОТ: «чем похожи москва и париж» отвечает «столица»
   с пометкой «вывод, не факт», причина — «ассоциативное поле»,
   незнакомое слово — честное «нет ассоциаций», чужие фразы
   («что такое москва») поле не перехватывает;
8. ЦЕПОЧКИ АССОЦИАЦИЙ (шаг 4 столпа): «как связаны X и Y» — путь
   по графу поля до трёх шагов («москва—берлин через столица»,
   кросс-модальная цепочка кот3→кот→животное), прямая встреча —
   своими словами, пустое поле — честное «пути не нашлось»;
9. ЖИВАЯ ПРОГРАММА: сказанные определения дают похожесть «столица»
   двойным кликом, поле переживает перезапуск.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, isolated_data_dir, mind_reply, repl_turn, run_program


def check_fact_learning() -> None:
    """Поле учится из фактов: общее двух предметов и кросс-модальность."""
    from agi.core.field import Field

    field = Field()
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    field.sync(state.memory)
    common = field.common(["москва"], ["париж"])
    ok = common and common[0] == ("столица", 1)
    # Кросс-модальность: имя картинки (зрение) и факт из текста дают
    # общего соседа без всяких правил про форматы — «кот3 = кот» пишут
    # и называния картинок (этап 74), и разговор.
    state.memory.set_fact("кот3", "кот")
    state.memory.set_fact("кот", "животное")
    field.sync(state.memory)
    cross = field.common(["кот3"], ["животное"])
    ok = ok and cross and cross[0][0] == "кот"
    # Детерминизм: та же память — то же поле.
    again = Field()
    again.sync(state.memory)
    ok = ok and again.common(["москва"], ["париж"]) == common
    expect("поле: обучение из фактов кросс-модально", ok,
           "москва/париж -> столица; кот3/животное -> кот")


def check_speech_learning() -> None:
    """Поле учится из живой речи; вопросы поля поле не учат."""
    from agi.core.field import Field

    field = Field()
    field.observe_phrase("я люблю мороженое с шоколадом")
    field.observe_phrase("мороженое со вкусом ванили")
    ok = dict(field.associates("мороженое")).get("шоколадом") == 1
    ok = ok and dict(field.associates("шоколадом")).get("мороженое") == 1
    # Повторное упоминание растит вес — употребление копится.
    field.observe_phrase("мороженое с шоколадом")
    ok = ok and dict(field.associates("мороженое")).get("шоколадом") == 2
    # Вопрос поля — не опыт: слова спроса не связываются с предметами.
    field.observe_phrase("с чем связано зуквуф")
    ok = ok and not field.associates("зуквуф")
    ok = ok and not field.associates("связано")
    # Служебные слова не образуют пар — «и в на» не учится.
    field.observe_phrase("и в на")
    ok = ok and not field.associates("и")
    expect("поле: обучение из речи, вопросы не учат", ok,
           "мороженое — шоколад (2); спрос — не опыт")


def check_sync() -> None:
    """Синхронизация честна: новые, изменённые и забытые факты."""
    from agi.core.field import Field
    from agi.core.state import AppState

    field = Field()
    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    field.sync(state.memory)
    ok = dict(field.associates("москва")).get("столица") == 1
    # Новый факт — новые пары, без пересборки старых.
    state.memory.set_fact("москва", "столица россии и город героев")
    field.sync(state.memory)
    ok = ok and dict(field.associates("москва")).get("героев") == 1
    # Изменённый факт снимает старые пары и ставит новые.
    state.memory.set_fact("москва", "город героев")
    field.sync(state.memory)
    ok = ok and dict(field.associates("москва")).get("столица") is None
    ok = ok and dict(field.associates("москва")).get("героев") == 1
    # Забытый факт снимает свои пары.
    state.memory.forget("москва")
    field.sync(state.memory)
    ok = ok and not field.associates("москва")
    expect("поле: синхронизация с памятью честна", ok,
           "новое, изменённое и забытое — по правилам")


def check_persistence() -> None:
    """Часть речи переживает перезапуск файлом; битый файл — пустое поле."""
    from agi.core.field import Field

    folder = tempfile.mkdtemp(prefix="agi_field_")
    try:
        path = Path(folder) / "field.json"
        first = Field(path=path)
        first.observe_phrase("море шумит волны")
        second = Field(path=path)
        ok = dict(second.associates("море")).get("волны") == 1
        # Битый файл — пустое поле, а не падение (честность границ).
        path.write_text("{не json", encoding="utf-8")
        third = Field(path=path)
        ok = ok and not third.associates("море")
        # Формат файла — словарь словарей целых весов.
        path.write_text(json.dumps({"море": {"волны": 2}}), encoding="utf-8")
        fourth = Field(path=path)
        ok = ok and dict(fourth.associates("море")).get("волны") == 2
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    expect("поле: персистентность и битые границы", ok,
           "речь переживает файл; битое — пусто, не падение")


def check_caps() -> None:
    """Потолки: длинная фраза учится по потолку слов, не рвя память."""
    from agi.core.field import CONCEPT_CAP, PHRASE_WORD_CAP, Field

    field = Field()
    words = ["слово{}".format(i) for i in range(PHRASE_WORD_CAP + 5)]
    field.observe_phrase(" ".join(words))
    ok = not field.associates("слово{}".format(PHRASE_WORD_CAP + 4))
    ok = ok and dict(field.associates("слово0")).get("слово1") == 1
    # Потолок понятий существует и назван числом (методика, раздел 11).
    ok = ok and CONCEPT_CAP > 0
    expect("поле: потолки честны", ok,
           "фраза — {} слов, понятия — {} максимум".format(
               PHRASE_WORD_CAP, CONCEPT_CAP))


def check_forms() -> None:
    """Незнакомая форма слова находит ассоциаты по корню."""
    from agi.core.field import Field
    from agi.core.state import AppState

    field = Field()
    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    field.sync(state.memory)
    # Точного понятия «москвы» в поле нет — корень находит «москва».
    ok = dict(field.associates("москвы")).get("столица") == 1
    expect("поле: формы слова по корню", ok,
           "«москвы» нашло ассоциаты «москва»")


def check_live_reply() -> None:
    """Живой оборот: поле отвечает, чужие фразы не перехватывает."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("москва это столица россии", state)
    repl_turn("париж это столица франции", state)
    answer = repl_turn("чем похожи москва и париж", state)
    ok = "столица" in answer and "вывод, не факт" in answer
    # Одна реплика — одна встреча: сказанное определение учит полю
    # своим фактом, двойного счёта (речь + факт) нет.
    ok = ok and "столица (1 встреча рядом)" in answer
    # Причина ответа — поле; вид ответа считает статистика методов.
    ok = ok and state.last_reason.startswith("ассоциативное поле")
    ok = ok and state.last_confidence == "не уверен"
    # Незнакомое слово — честное «нет ассоциаций», не выдумка.
    unknown = repl_turn("с чем связано зуквуф", state)
    ok = ok and "нет ассоциаций" in unknown
    # Связи предмета — с числом встреч рядом.
    links = repl_turn("с чем связано москва", state)
    ok = ok and "столица" in links and "встреч" in links
    # Чужая фраза живёт прежним путём: факт отвечает, поле молчит.
    fact = repl_turn("что такое москва", state)
    ok = ok and "столица россии" in fact and "ассоциац" not in fact
    # Вопрос о поле не рвётся на составные части по «и» (этап 106).
    expect("поле: живой оборот диалога", ok,
           "похожесть, связи, честное незнание, чужие — прежним путём")


def check_paths() -> None:
    """Цепочки ассоциаций: путь по графу поля длиннее двух фактов."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("москва это столица россии", state)
    repl_turn("париж это столица франции", state)
    repl_turn("берлин это столица германии", state)
    answer = repl_turn("как связаны москва и берлин", state)
    # Путь через «столица»: у обоих слово встречается рядом — цепочка
    # длиннее соединения двух фактов (разрыв 6 разбора).
    ok = "связаны через: столица" in answer and "2 шага" in answer
    ok = ok and "вывод, не факт" in answer
    ok = ok and state.last_reason.startswith("ассоциативное поле")
    # Кросс-модальная цепочка: имя картинки (зрение) → класс → текст.
    repl_turn("кот3 это кот", state)
    repl_turn("кот это животное", state)
    cross = repl_turn("как связаны кот3 и животное", state)
    ok = ok and "связаны через: кот" in cross
    # Прямая встреча (один шаг) названа своими словами: члены одного
    # списка встретились рядом в одном факте.
    repl_turn("города это москва париж берлин", state)
    direct = repl_turn("как связаны москва и париж", state)
    ok = ok and "встречались рядом" in direct
    # Пустое поле — честное «пути не нашлось», не выдумка.
    fresh = AppState(ram=True)
    none = repl_turn("как связаны зуквуф и слопс", fresh)
    ok = ok and "не нашлось" in none
    expect("поле: цепочки ассоциаций (шаг 4 столпа)", ok,
           "москва—берлин через столица; кот3—животное; честное незнание")


def check_live_program() -> None:
    """Живая программа: определения дают похожесть, поле переживает рестарт."""
    data = isolated_data_dir()
    try:
        first = run_program(
            "москва это столица россии\nпариж это столица франции\n"
            "чем похожи москва и париж\nя люблю мороженое с шоколадом\n"
            "выход\n").stdout
        ok = "Похожи через: столица" in first and "вывод, не факт" in first
        # Файл поля появляется от речи, не ставшей знанием (определения
        # учат поле своими фактами — двойного счёта нет).
        ok = ok and (Path(data) / "field.json").exists()
        # Перезапуск: факт-часть пересобирается из памяти (ленивая
        # синхронизация), часть речи — читается из field.json.
        second = run_program(
            "с чем связано москва\nс чем связано мороженое\nвыход\n").stdout
        ok = ok and "столица" in second and "встреч" in second
        ok = ok and "шоколадом" in second
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("поле: живая программа и перезапуск", ok,
           "похожесть из сказанного, речь пережила рестарт")


def run_all() -> None:
    """Открывает проверки этапа 150 одной функцией (прецедент — этапы)."""
    check_fact_learning()
    check_speech_learning()
    check_sync()
    check_persistence()
    check_caps()
    check_forms()
    check_live_reply()
    check_paths()
    check_live_program()
