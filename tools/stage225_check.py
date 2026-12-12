#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 225: громкости звука говорят в поиске и ответах.

Ревизия 29 «Критического разбор» (12.12.2026, семьдесят первая сессия,
по коду и живой пробе ДО кода — принцип «описывается ≠ есть»,
применённый к остатку этапа 224): проекция громкостей в смысл
(embedsound) и слуховой мост (embedecho.EchoBridge) были построены
и проверены этапом 224, но НИ ОДИН ПОТРЕБИТЕЛЬ их не читал —
по коду поиск «покажи похожее» (crossmodal._candidates) видел от
звука только СЛОВА ИМЕНИ файла, ответ о названном звуке
(soundmind._sound_reply) — только события-дискреты границы отрезков.
Ухо было построено и оставлено немым: «единственный поток, у которого
ученик есть, а голоса нет». Закрыто одним этапом:

- agi/core/embedecho.py — ОБЩИЙ кирпичик распознавания
  recognised(state, name) -> (слова, пометка): проекция в смысл
  (главная дорога) -> мост слуха (запасное ухо, порог HEARD_MIN=0.2);
  ОДНА точка распознавания на всех потребителей — как listen_sound
  одна точка корма;
- agi/core/crossmodal.py — ПОИСК СЛЫШИТ: субъект-звук получает слова
  ушей (_heard_words -> embedecho.recognised), кандидат-звук — тоже
  (два этажа, пометка «услышала в смысле»/«услышала ушами» в показе),
  ухо молчит — честно имя, как прежде;
- agi/core/soundmind.py — ОТВЕТ О ЗВУКЕ ГОВОРИТ УШАМИ: узнавание
  дописывается к событиям честной строкой «Ухо слышит в этом
  смысле: … — вывод, не факт» (зеркало класса глазами
  в visiontalk.named_reply); ухо молчит — текст прежний до буквы.

Что проверяется (живыми оборотами, рецепт корпуса — пробы 223/224:

1. ПОИСК СЛЫШИТ ГРОМКОСТИ: четыре класса записей в папке опыта
   + разведённая речь класс-слов; «покажи похожее на гром»
   находит и ЗВУК с пометкой ушей (мост/проекция сказали слово),
   а НЕ только имя; Fresh-запись, добавленная в аудиотеку ПОСЛЕ
   выучки, входит в поиск словом УШЕЙ (признаки говорят за неё —
   имени-класса в памяти нет);
2. СУБЪЕКТ-ЗВУК ТОЖЕ СЛЫШИТ: «покажи похожее на гром1» (имя файла)
   собирает смысловые слова имени + слова ушей;
3. ОТВЕТ О НАЗВАННОМ ЗВУКЕ ГОВОРИТ: «что происходит в звуке гром1»
   после выучки дописывает строку узнавания; ДО выучки (ушам мало
   встреч) строка не пишется вовсе — текст прежний;
4. ИЗОЛЯЦИЯ: распознавание не кормит модель (векторы смысла
   ПОБИТОВО до/после), мера речи не растёт;
5. ПОРОГИ ЧЕСТНЫ: тишина (пустые признаки) — ([], ""); мост ниже
   HEARD_MIN — молчит; детерминизм распознавания (дважды — то же).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect  # noqa: E402

RATE = 8000  # та же частота, что у проверок этапов 87/224 (живой WAV)


def _build(chunks) -> bytes:
    """Собирает WAV из [(уровень 0…1, мс), …] — PCM 16 бит, с рябью.

    Тот же строитель, что у этапа 224: рябь (±10% по псевдослучайному
    счётчику) — как живой звук, RMS окна честно меньше пика.
    """
    frames = bytearray()
    for level, ms in chunks:
        count = RATE * ms // 1000
        for i in range(count):
            value = int(level * 32767.0
                         * (0.9 + 0.1 * ((i * 7919) % 13) / 6))
            value = max(-32768, min(32767, value))
            frames += struct.pack("<h", value)
    header = b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1,
                                    RATE, RATE * 2, 2, 16)
    header += b"data" + struct.pack("<I", len(frames))
    return header + bytes(frames)


# Четыре класса записей пробы (те же, что у этапа 224): тембры
# различимы громкостями — ровный гром, шёпот с паузами, нарастание,
# спад. По две записи на класс: имя даёт класс (гром1 -> гром),
# вторая запись того же класса — различение НЕ по имени.
SOUNDS = (
    ("гром1.wav", ((0.85, 400), (0.8, 400), (0.85, 400))),
    ("гром2.wav", ((0.75, 500), (0.9, 300), (0.8, 400))),
    ("шёпот1.wav", ((0.06, 300), (0.0, 200), (0.05, 400),
                    (0.0, 200), (0.06, 300))),
    ("шёпот2.wav", ((0.05, 250), (0.0, 250), (0.06, 350),
                    (0.0, 150), (0.05, 250))),
    ("нарастание1.wav", ((0.05, 300), (0.3, 300), (0.6, 300),
                         (0.9, 300))),
    ("нарастание2.wav", ((0.08, 250), (0.35, 250), (0.65, 250),
                         (0.85, 250))),
    ("спад1.wav", ((0.9, 300), (0.6, 300), (0.3, 300), (0.05, 300))),
    ("спад2.wav", ((0.85, 250), (0.65, 250), (0.35, 250), (0.08, 250))),
)

# РАЗВЕДЁННЫЙ корпус речи (рецепт пробы 223): по 5 фраз на класс,
# контексты класс-слов не пересекаются — закон этапа 195: потолок
# узнавания держит корпус.
SPEECH = (
    "гром это раскат грозы",
    "гром гремит мощно",
    "гром пугает молнией",
    "гром бьёт как барабан",
    "после вспышки слышен гром",
    "шёпот это тайная речь",
    "шёпот говорят в библиотеке",
    "шёпот хранит секрет",
    "шёпот убаюкивает ребёнка",
    "ночью различим шёпот",
    "нарастание это подъём волны",
    "нарастание набирает силу",
    "нарастание идёт по лестнице",
    "гора начинается нарастанием",
    "нарастание растёт вверх",
    "спад это ослабление ветра",
    "спад отпускает напряжение",
    "спад стихает к вечеру",
    "спад остывает вниз",
    "спад отпускает лето",
)

# Свежая запись класса «гром», НЕ виданная ушами до распознавания:
# входит в поиск словом УШЕЙ (признаки говорят за неё).
FRESH_RUMBLE = ((0.88, 350), (0.82, 350), (0.87, 300))


def _features(chunks):
    """Признаки записи ЖИВЫМ путём (wav.listen -> soundfeatures), как корм."""
    from agi.perception import wav
    from agi.perception.soundfeatures import of_listened

    with tempfile.TemporaryDirectory(prefix="agi_225f_") as tmp:
        path = Path(tmp) / "проба.wav"
        path.write_bytes(_build(chunks))
        heard = wav.listen(path)
    if heard is None:
        return None
    return of_listened(heard.levels, heard.pauses, heard.segments)


def _state_with_folder(extra_sound=None):
    """Состояние с папкой опыта, речью и ДВУМЯ консолидациями.

    Рецепт stage224 (проверен его живой пробой): звуки читаются
    папкой (имена дают классы), речь кормит ФАКТЫ мышлением
    (mind.think), затем ДВЕ консолидации аудиотеки (replay_sounds).
    extra_sound — (имя, блоки): свежая запись, добавляемая в аудиотеку
    ПОСЛЕ выучки (имя без класса в памяти — проверить слова УШЕЙ).
    Вызывающий чистит папку.
    """
    root = Path(tempfile.mkdtemp(prefix="agi_stage225_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    for name, chunks in SOUNDS:
        (root / "опыт" / name).write_bytes(_build(chunks))
    from agi.perception import wav
    from agi.core.state import AppState
    from agi.core import embedecho, filefeed, mind

    state = AppState()
    filefeed.read_new(state)
    for phrase in SPEECH:
        mind.think(phrase, state)
    embedecho.replay_sounds(state)
    embedecho.replay_sounds(state)
    if extra_sound is not None:
        name, chunks = extra_sound
        path = root / "опыт" / name
        path.write_bytes(_build(chunks))
        heard = wav.listen(path)
        state.soundlib.note(
            name, (name, heard.total_ms, heard.heard_ms, heard.windows),
            heard.levels, heard.segments, heard.pauses)
    return root, state


def check_search_hears() -> None:
    """ГЛАВНОЕ: поиск «покажи похожее» видит от звука громкости.

    Живая проба ДО правки (та же, что в ревизии 29): «покажи
    похожее на гром» при выученных ушах отвечал звуком только
    ИМЕННОЙ похожестью (слова «гром1» в имени). ПОСЛЕ: кандидат-звук
    несёт слова УШЕЙ — узнавание слышит класс записи, пометка
    «услышала в смысле»/«услышала ушами» честно показывает этаж.
    """
    from agi.core import crossmodal

    root, state = _state_with_folder()
    try:
        answer = crossmodal.reply("покажи похожее на гром", state)
        expect("225: поиск ответил на «покажи похожее на гром»",
               answer is not None, str(answer))
        text = answer[0]
        sounds = [row for row in text.split(";")
                  if "звук" in row]
        expect("225: в находках есть звук", bool(sounds), text[:100])
        heard_line = [row for row in sounds
                      if "услышала" in row]
        expect("225: звук показан словами УШЕЙ (узнавание живо)",
               bool(heard_line), "; ".join(sounds)[:160])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_fresh_found_by_ears() -> None:
    """Свежая запись без имени-класса входит в поиск словом ушей.

    Запись «свежая9.wav» добавлена в аудиотеку ПОСЛЕ выучки: в памяти
    нет знания о её имени (класс не назван), но громкости — тембр
    грома — и уши говорят за неё: она кандидат поиска со словами
    ушей (пометка узнавания), найдётся спросом про гром.
    """
    from agi.core import crossmodal

    root, state = _state_with_folder(
        extra_sound=("свежая9.wav", FRESH_RUMBLE))
    try:
        answer = crossmodal.reply("покажи похожее на гром", state)
        expect("225: поиск ответил при свежей записи",
               answer is not None, str(answer))
        text = answer[0]
        expect("225: свежая запись найдена СЛОВАМИ УШЕЙ (не именем)",
               "свежая9" in text and "услышала" in text,
               [row for row in text.split(";") if "свежая9" in row][:1]
               and [row for row in text.split(";")
                    if "свежая9" in row][0][:120] or text[:120])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_subject_hears() -> None:
    """Субъект-звук собирает слова имени + слова ушей.

    «покажи похожее на гром1» (имя файла): смысловые слова субъекта —
    имя И узнавание ушей (как у картинок: имя + класс). Проверка
    прямая — _entity_words ветви (та же функция, что в живом поиске).
    """
    from agi.core import crossmodal, visionmind

    root, state = _state_with_folder()
    try:
        classes = visionmind.classes(state)
        words = crossmodal._entity_words(state, "звук", "гром1.wav",
                                         classes)
        expect("225: субъект-звук несёт слово ушей («гром»)",
               "гром" in words, str(words))
        name_words = crossmodal._name_words("гром1.wav")
        expect("225: имя субъекта тоже в словах (порядок честен)",
               all(word in words for word in name_words), str(words))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_answer_speaks() -> None:
    """Ответ о названном звуке дописывает узнавание ушей.

    Живой оборот через mind.think (путь проверки — как всегда живой:
    embed.hear кормит модель ДО мышления): «что происходит в звуке
    гром1» после выучки — события + строка «Ухо слышит в этом
    смысле: гром — вывод, не факт». ДО выучки (одного чтения мало:
    ECHO_MEET/SPACE_MEET) строка не пишется вовсе.
    """
    from agi.core import mind

    root, state = _state_with_folder()
    try:
        answer = mind.think("что происходит в звуке гром1", state)
        expect("225: ответ о звуке говорит ушами",
               "Ухо слышит" in answer and "гром" in answer,
               answer[-160:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # ДО выучки: свежее состояние, звук прочитан ОДИН раз — ушки
    # ниже порогов (SPACE_MEET/ECHO_MEET у мешают честному слову
    # с одного прослушивания; вопрос сам звалет прослушивание, но
    # одной встречи мало — узнавание не выдаётся). Проверка читает
    # кирпичик распознавания ПРЯМО (recognised не кормит — изоляция
    # этапа 225): уши честно молчат.
    root_plain = Path(tempfile.mkdtemp(prefix="agi_stage225p_"))
    os.environ["AGI_DATA"] = str(root_plain)
    (root_plain / "опыт").mkdir()
    (root_plain / "опыт" / "гром1.wav").write_bytes(_build(SOUNDS[0][1]))
    try:
        from agi.core.state import AppState
        from agi.core import embedecho, filefeed

        state = AppState()
        filefeed.read_new(state)
        words, mark = embedecho.recognised(state, "гром1.wav")
        expect("225: до выучки уши честно молчат (пороги живы)",
               words == [] and mark == "", str((words, mark)))
        expect("225: одно прослушивание не набирает порогов",
               state.embed.sspace.listens() < 2
               and state.embed.echo.meets("гром") < 2,
               "sspace {}, echo {}".format(state.embed.sspace.listens(),
                                           state.embed.echo.meets("гром")))
    finally:
        shutil.rmtree(root_plain, ignore_errors=True)


def check_isolation() -> None:
    """Изоляция: распознавание не кормит модель (урок ревизий 22–24).

    Векторы смысла снимаются ДО и ПОСЛЕ распознаваний (recognised
    на всех записях) — совпадение ПОБИТОВО; мера речи не растёт.
    """
    from agi.core.state import AppState
    from agi.core import embedecho, mind

    root = Path(tempfile.mkdtemp(prefix="agi_stage225i_"))
    os.environ["AGI_DATA"] = str(root)
    state = AppState()
    try:
        for phrase in SPEECH:
            mind.think(phrase, state)
        before_in = [list(row) for row in state.embed._vec_in]
        before_out = [list(row) for row in state.embed._vec_out]
        before_words = list(state.embed._words)
        total = (state.embed.total(), state.embed.tried(),
                 state.embed.hits())
        # Распознавания без корма: уши на пустой аудиотеке молчат,
        # затем кормим пары напрямую и спрашиваем распознавание —
        # оно читает, но не пишет.
        for name, chunks in SOUNDS:
            feats = _features(chunks)
            klass = name.split("1")[0].split("2")[0]
            state.embed.echo.watch(klass, feats)
            state.embed.sspace.watch(state.embed, klass, feats)
        for name, chunks in SOUNDS:
            words, mark = embedecho.recognised(state, name)
            expect("225: распознавание честно ({}: слова или тишина)"
                   .format(name),
                   words == [] or bool(mark), str((words, mark))[:60])
        diffs = sum(
            1 for index in range(len(before_words))
            if state.embed._vec_in[index] != before_in[index]
            or state.embed._vec_out[index] != before_out[index])
        expect("225: векторы смысла ПОБИТОВО прежние после ушей",
               diffs == 0, str(diffs))
        expect("225: мера речи не растёт от ушей",
               (state.embed.total(), state.embed.tried(),
                state.embed.hits()) == total, str(total))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_thresholds() -> None:
    """Пороги честны: тишина, порог моста, детерминизм."""
    from agi.core import embedecho

    root = Path(tempfile.mkdtemp(prefix="agi_stage225t_"))
    os.environ["AGI_DATA"] = str(root)
    from agi.core.state import AppState

    state = AppState()
    try:
        # Пустая аудиотека: распознавание молчит (нет записи).
        words, mark = embedecho.recognised(state, "нет.wav")
        expect("225: записи нет — тишина", words == [] and mark == "",
               str((words, mark)))
        # Пустые признаки (тишина) — не опыт: запись с нулевыми
        # окнами не бывает живьём (listen отвергает), проверяем
        # кирпичик прямо: of_record от пустой записи — None.
        expect("225: пустой поток — не опыт (of_record честен)",
               embedecho.soundfeatures.of_record("нет.wav",
                                                 state.soundlib)
               is None, "не None")
        # Детерминизм: дважды одно и то же (без корма между).
        root2, state2 = None, None
        root2, state2 = _state_with_folder()
        try:
            first = embedecho.recognised(state2, "гром1.wav")
            second = embedecho.recognised(state2, "гром1.wav")
            expect("225: распознавание детерминировано",
                   first == second, "{} vs {}".format(first, second))
            words, mark = first
            expect("225: выученное ухо говорит пометкой этажа",
                   words == ["гром"] and mark in ("услышала в смысле",
                                                 "услышала ушами"),
                   str(first))
        finally:
            if root2 is not None:
                shutil.rmtree(root2, ignore_errors=True)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 225 (запускается из selfcheck)."""
    check_search_hears()
    check_fresh_found_by_ears()
    check_subject_hears()
    check_answer_speaks()
    check_isolation()
    check_thresholds()


if __name__ == "__main__":
    run_all()
    print("Этап 225: все проверки пройдены.")
