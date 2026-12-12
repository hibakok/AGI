#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 226: сцены видео говорят смыслом (ревизия 30).

Ревизия 30 «Критического разбора» (12.12.2026, семьдесят вторая
сессия, по коду и живым пробам ДО кода — принцип «описывается
≠ есть», применённый к ПОСЛЕДНЕЙ модальности): ВИДЕО — единственный
поток восприятия, чьи пиксели немы для обучаемых пространств.
Что было по коду до этапа:

1. РАСПОЗНАВАНИЕ НЕ ЧИТАЛОСЬ: сцены сравнивались с названными
   картинками СЫРОЙ метрикой (nearest_vector), а проекция (223)
   и мост (201) от кадра видео не читались НИ ОДНИМ потребителем —
   живая проба: guess_word на векторе сцены отвечал «море», но ни
   поиск, ни ответ не несли ни слова от этого узнавания.
2. КОРМА НЕ БЫЛО: дверей listen_* у видео не существовало — кадры
   видео никогда не кормили ни мост, ни проекцию.
3. ПЕРЕХВАТ: оборот «что происходит в видео X» перехватывался
   ветвью связей (relquestion) через выученный предлог «в» —
   ветвь видео не получала вопрос вовсе.

Что проверяется (живыми оборотами, рецепт корпуса — пробы 223/224):

1. КОРМ: после чтения папки опыта мост и проекция выучили слова
   сцены (listen_video кормится чтением файла — град/туман в словаре
   моста после первого же чтения);
2. ПОИСК ВИДИТ СЦЕНЫ СМЫСЛОМ: «покажи похожее на X» находит ВИДЕО
   со словами ушей-глаз сцены (пометка «увидела в смысле»), не
   только имя папки;
3. ОТВЕТ О ВИДЕО ГОВОРИТ: «что происходит в видео X» — сцены
   названы СМЫСЛОМ с честным временем («кадры 0–3»); ДО выучки
   (мало смотрений) узнавание молчит — текст прежний;
4. ПЕРЕХВАТ СНЯТ: «что происходит в видео X» доходит до ветви
   видео при выученной связи «в» (ветвь связей не глушит оборот);
5. ИЗОЛЯЦИЯ: распознавание не кормит модель (векторы смысла
   ПОБИТОВО до/после), мера речи не растёт;
6. КОНСОЛИДАЦИЯ: replay_videos при старте накапливает взглядов
   (число растёт между вызовами).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect, repl_learn  # noqa: E402

# Два класса пробы (узоры stage86 — ЧЁТКИЕ сцены: alike 1.0 > 0.3):
# «град» — светлые точки на тёмном, «туман» — ровный серый.
def _zarya(size: int, phase: int = 0) -> list:
    return [((240, 240, 250) if (r * 5 + c * 3 + phase) % 9 < 2
             else (70, 70, 90))
            for r in range(size) for c in range(size)]


def _moroz(size: int, phase: int = 0) -> list:
    return [((160 + (r + phase) % 3 * 10, 160, 150))
            for r in range(size) for c in range(size)]


# РАЗВЕДЁННЫЙ корпус речи (рецепт пробы 223): по 5 фраз на класс,
# контексты класс-слов не пересекаются — закон этапа 195: потолок
# узнавания держит корпус.
SPEECH = (
    "град это лёд шара,",
    "град бьёт по крышам",
    "град идёт с неба",
    "небо роняет град",
    "шар из льда это град",
    "туман это дым низа",
    "туман плывёт низко",
    "туман прячет город",
    "город в дымке тумана",
    "низ дымки туман",
)


def _state_with_folder():
    """Состояние с папкой опыта (картинки + видео) и речью классов.

    Рецепт stage86/91: два класса по две картинки, видео из двух
    сцен тех же узоров, речь кормит ФАКТЫ мышлением (mind.think),
    затем ДВЕ консолидации альбома (replay_album) — мост и проекция
    выучили слова. Вызывающий чистит папку.
    """
    root = Path(tempfile.mkdtemp(prefix="agi_stage226_"))
    (root / "опыт").mkdir()
    op = root / "опыт"
    from agi.perception import ppm
    (op / "град1.ppm").write_bytes(ppm.build(16, 16, _zarya(16)))
    (op / "град2.ppm").write_bytes(ppm.build(16, 16, _zarya(16, phase=2)))
    (op / "туман1.ppm").write_bytes(ppm.build(16, 16, _moroz(16)))
    (op / "туман2.ppm").write_bytes(ppm.build(16, 16, _moroz(16, phase=1)))
    video = op / "полёт"
    video.mkdir()
    for i in range(4):  # сцена 1: град
        (video / "00{}.ppm".format(i)).write_bytes(
            ppm.build(16, 16, _zarya(16, phase=i % 2)))
    for i in range(4):  # сцена 2: туман
        (video / "0{}.ppm".format(4 + i)).write_bytes(
            ppm.build(16, 16, _moroz(16, phase=i % 2)))
    os.environ["AGI_DATA"] = str(root)
    from agi.core.state import AppState
    from agi.core import embedvision, filefeed, mind

    state = AppState()
    filefeed.read_new(state)
    for phrase in SPEECH:
        mind.think(phrase, state)
    embedvision.replay_album(state)
    embedvision.replay_album(state)
    return root, state


def check_feed() -> None:
    """КОРМ: чтение папки опыта накормило мост и проекцию сцена­ми.

    Живая проба ДО правки: после чтения видео «полёт» словарь моста
    не содержал НИ ОДНОГО слова сцены — кадры видео не кормили
    никакое обучаемое пространство. ПОСЛЕ: listen_video вызван
    читателем (videofeed.read_video), слова узоров сцены — в словаре
    моста с встречами.
    """
    root, state = _state_with_folder()
    try:
        from agi.core import embedvideo

        expect("226: мост выучил слово сцены («град»)",
               state.embed.vision.knows("град"), str(state.embed.vision.words()))
        expect("226: мост выучил слово сцены («туман»)",
               state.embed.vision.knows("туман"), str(state.embed.vision.words()))
        expect("226: проекция набрала взглядов от сцен",
               state.embed.space.looks() >= 4,
               "looks = {}".format(state.embed.space.looks()))
        # Кадры-представители: две сцены — два взгляда на слово.
        frames = embedvideo.scene_frames(state, "полёт")
        expect("226: представители сцен — два кадра",
               len(frames) == 2, str(len(frames)))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_search_sees() -> None:
    """ПОИСК: «покажи похожее» видит от видео слова сцены смыслом.

    Живая проба ДО правки: поиск видел от видео только ИМЯ папки
    («полёт»). ПОСЛЕ: кандидат-видео несёт слова узоров сцены
    с пометкой этажа «увидела в смысле» — сцены говорят в поиске.
    """
    from agi.core import crossmodal

    root, state = _state_with_folder()
    try:
        answer = crossmodal.reply("покажи похожее на град", state)
        expect("226: поиск ответил на «покажи похожее на град»",
               answer is not None, str(answer))
        text = answer[0]
        videos = [row for row in text.split(";") if "видео" in row]
        expect("226: в находках есть видео", bool(videos), text[:150])
        seen_line = [row for row in videos if "увидела" in row]
        expect("226: видео показано СЛОВАМИ сцены (не только имя)",
               bool(seen_line), "; ".join(videos)[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_answer_speaks() -> None:
    """ОТВЕТ: «что происходит в видео X» называет сцены смыслом.

    Живой оборот через repl_learn (embed.hear кормит модель ДО
    мышления): сцены названы СМЫСЛОМ с честным временем сцены
    («кадры 0–3»), пометка «вывод, не факт»; ПЕРЕХВАТ снят — ветвь
    видео получает вопрос при выученной связи «в» (проба ДО правки
    отвечала «связи нет» через relquestion).
    """
    root, state = _state_with_folder()
    try:
        reply, reason, _conf = repl_learn(
            "что происходит в видео полёт", state)
        expect("226: сцены названы смыслом («град» и «туман»)",
               "град" in reply and "туман" in reply, reply[:200])
        expect("226: узнавание помечено честно",
               "увидела в смысле" in reply and "вывод, не факт" in reply,
               reply[:200])
        expect("226: время сцены честно (кадры 0–3 и 4–7)",
               "кадры 0–3" in reply and "кадры 4–7" in reply, reply[:200])
        expect("226: перехват связей снят (причина — из видео)",
               "из видео" in reason and "связи нет" not in reason,
               reason[:120])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_no_intercept() -> None:
    """ПЕРЕХВАТ: оборот событий уходит ветви видео при связи «в».

    Проба ДО правки: после речи с предлогом «в» («в море плавают
    корабли») relquestion перехватывал «что происходит в видео
    полёт» и отвечал «связи нет: кто в …» — ветвь видео не получала
    вопрос. ПОСЛЕ: обороты событий восприятия («в видео», «в звуке»)
    — дело своих ветвей (relquestion молчит).
    """
    from agi.core import relquestion

    root, state = _state_with_folder()
    try:
        result = relquestion.question_reply(
            "что происходит в видео полёт", state)
        expect("226: ветвь связей молчит на оборот событий видео",
               result is None, str(result))
        result2 = relquestion.question_reply(
            "что происходит в звуке риф", state)
        expect("226: ветвь связей молчит на оборот событий звука",
               result2 is None, str(result2))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_isolation() -> None:
    """ИЗОЛЯЦИЯ: распознавание не кормит модель (урок ревизий 22–24).

    Векторы смысла снимаются ДО и ПОСЛЕ распознаваний (recognised
    на видео) — совпадение ПОБИТОВО; мера речи не растёт. Корм
    (listen_video) меняет мост/проекцию, но не векторы смысла.
    """
    from agi.core import embedvideo

    root, state = _state_with_folder()
    try:
        before_in = [list(row) for row in state.embed._vec_in]
        before_out = [list(row) for row in state.embed._vec_out]
        before_words = list(state.embed._words)
        total = (state.embed.total(), state.embed.tried(),
                 state.embed.hits())
        # Распознавание без корма: читает, но не пишет.
        for _row in embedvideo.recognised(state, "полёт"):
            pass
        diffs = sum(
            1 for index in range(len(before_words))
            if state.embed._vec_in[index] != before_in[index]
            or state.embed._vec_out[index] != before_out[index])
        expect("226: векторы смысла ПОБИТОВО прежние после распознавания",
               diffs == 0, str(diffs))
        expect("226: мера речи не растёт от распознавания",
               (state.embed.total(), state.embed.tried(),
                state.embed.hits()) == total, str(total))
        # Корм сцены тоже не трогает векторы смысла (пишет мост/матрицу).
        embedvideo.listen_video(state, "полёт")
        diffs2 = sum(
            1 for index in range(len(before_words))
            if state.embed._vec_in[index] != before_in[index]
            or state.embed._vec_out[index] != before_out[index])
        expect("226: корм сцены пишет мост, не векторы смысла",
               diffs2 == 0, str(diffs2))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_consolidation() -> None:
    """КОНСОЛИДАЦИЯ: replay_videos при старте накапливает взглядов.

    Две консолидации подряд — число взглядов проекции растёт
    (перезапуск — ещё одно смотрение, тот же принцип, что
    replay_album/replay_sounds). Ревизия 33 (намеренная смена
    поведения, ритуал этапа 220): многосценное видео без класса
    больше НЕ кормится именем папки — имя с двумя сценами не класс
    ни для одной из них. Корм жив у видео С классом: проверка
    добавляет знание «полёт = полёт птицы» до консолидации —
    сцены кормятся классом из знания, взгляды растут.
    """
    from agi.core import embedvideo, triples

    root, state = _state_with_folder()
    try:
        # Класс из знания: до консолидации говорим определение.
        # Класс — слово словаря смысла («град» из SPEECH): проекция
        # встречает слово вектором смысла (watch честно пропускает
        # слово без вектора), мост учится на любом слове.
        triples.set_triple(state.memory, "полёт", "град")
        before = state.embed.space.looks()
        fed = embedvideo.replay_videos(state)
        after = state.embed.space.looks()
        expect("226: консолидация кормит (fed > 0)", fed > 0, str(fed))
        expect("226: взгляды проекции растут от консолидации",
               after > before, "{} -> {}".format(before, after))
        # Детерминизм: повторное распознавание без корма — то же.
        first = embedvideo.recognised(state, "полёт")
        second = embedvideo.recognised(state, "полёт")
        expect("226: распознавание детерминировано",
               first == second, "{} vs {}".format(first, second))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 226 (запускается из selfcheck)."""
    check_feed()
    check_search_sees()
    check_answer_speaks()
    check_no_intercept()
    check_isolation()
    check_consolidation()
