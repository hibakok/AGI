# -*- coding: utf-8 -*-
"""Проверки этапа 153 (кросс-модальный поиск по смыслу).

Шаг 3 столпа «Единое семантическое пространство» (ревизия направления
07.12.2026, docs/Критический разбор.md, разрыв 2): до этапа картинки,
видео и звук жили каждый в своём хранилище, «похожесть» была метрикой
пикселей, и «покажи похожее на кот3» отвечало классом самой картинки —
похожего не показывало вовсе. Этап закрывает разрыв механизмом:
сущности ВСЕХ модальностей ищутся связями ассоциативного поля,
выученными из опыта, — «покажи похожее на океан» находит и картинку
класса «океан», и звук «шум волн» одним ответом через общее «вода»:
одна сущность во всех модальностях — не декларация, а поиск.

Правки этапа: agi/core/crossmodal.py — новая ветвь мышления (обороты
«покажи/найди похожее на X», смысловые слова сущностей, поиск связями
поля с честными исключениями); agi/core/field.py — SEARCH_LEADS (один
источник правды: поле не учится запросам поиска); agi/core/mind.py —
ветвь после выслушивания, до звука и зрения (спрос о похожем главнее
вопроса о самой сущности), защита от деления составного вопроса;
agi/core/answerkind.py — вид ответа для статистики методов;
identity — 0.146.0.

Что проверяется:

1. КИРПИЧИК: чужая фраза — None (ветвь молчит); все четыре оборота
   узнаются; пустой опыт — честное «искать не в чем»;
2. ЖИВОЙ ОБОРОТ: слово находит сущности РАЗНЫХ модальностей одним
   ответом (картинка + звук через общее «вода»); порядок детерминирован
   (сильная связь раньше слабой); причина и уверенность честны
   («вывод, не факт», «не уверен»); поле запросом поиска не учится
   (защита SEARCH_LEADS);
3. ЧЕСТНОСТЬ И ПРИОРИТЕТ: сама сущность и одноимённые ей не выдаются
   за похожее; прежние ответы восприятия живы («покажи кот1» —
   по-прежнему класс картинки); незнакомое слово — честное «не
   нашлось» с картой опыта, без выдумок;
4. ЖИВАЯ ПРОГРАММА: двойной клик — поиск по смыслу отвечает в живом
   диалоге, версия 0.146.0.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import struct
import tempfile
from pathlib import Path

from checklib import expect, isolated_data_dir, repl_turn, run_program

RATE = 8000


def _folder() -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage153_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


def _solid(size: int, red: int, green: int, blue: int) -> list:
    """Однотонная картинка size×size — класс без шума."""
    return [(red, green, blue)] * (size * size)


def _wav(chunks) -> bytes:
    """Собирает WAV из [(уровень 0…1, мс), …] — PCM 16 бит, с рябью.

    Тот же строитель, что у этапов 87–88: рябь (±10% по псевдослучай-
    ному счётчику) — как живой звук, RMS окна честно меньше пика.
    """
    frames = bytearray()
    for level, ms in chunks:
        for i in range(RATE * ms // 1000):
            value = int(level * 32767.0
                        * (0.9 + 0.1 * ((i * 7919) % 13) / 6))
            frames += struct.pack("<h", max(-32768, min(32767, value)))
    header = b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, RATE,
                                    RATE * 2, 2, 16)
    header += b"data" + struct.pack("<I", len(frames))
    return header + bytes(frames)


def _experience(root: Path):
    """Папка опыта: два кота, собака, океан и звук шумных волн."""
    from agi.perception import ppm

    (root / "опыт" / "кот1.ppm").write_bytes(
        ppm.build(16, 16, _solid(16, 200, 30, 30)))
    (root / "опыт" / "кот2.ppm").write_bytes(
        ppm.build(16, 16, _solid(16, 190, 40, 40)))
    (root / "опыт" / "собака1.ppm").write_bytes(
        ppm.build(16, 16, _solid(16, 30, 30, 200)))
    (root / "опыт" / "океан1.ppm").write_bytes(
        ppm.build(16, 16, _solid(16, 30, 120, 200)))
    (root / "опыт" / "шум волн.wav").write_bytes(
        _wav([(0.5, 800), (0.0, 400), (0.4, 800)]))


def check_brick() -> None:
    """Кирпичик: обороты узнаются, чужие молчат, пустой опыт честен."""
    from agi.core import crossmodal
    from agi.core.state import AppState

    fresh = AppState(ram=True)
    ok = crossmodal.reply("что такое море", fresh) is None
    ok = ok and crossmodal.reply("покажи кота", fresh) is None
    ok = ok and crossmodal.reply("покажи похожее", fresh) is None
    ok = ok and crossmodal.reply("покажи похожее на и на", fresh) is None
    for phrase in ("покажи похожее на кот1", "покажите похожее на кот1",
                   "найди похожее на кот1", "найдите похожее на кот1"):
        ok = ok and crossmodal.is_question(phrase)
    ok = ok and not crossmodal.is_question("покажи кот1")
    # Пустой опыт — честное «искать не в чем», а не выдуманный список.
    answer = crossmodal.reply("покажи похожее на море", fresh)
    ok = ok and answer is not None
    if answer is not None:
        reply, reason, confidence = answer
        ok = ok and "Искать похожее мне пока не в чем" in reply
        ok = ok and "data/опыт" in reply
        ok = ok and reason == "кросс-модальный поиск: опыта восприятия нет"
        ok = ok and confidence == "не уверен"
    expect("похожее: кирпичик оборотов и пустого опыта", ok,
           "четыре оборота узнаются; чужие молчат; пустота честна")


def check_live_cross() -> None:
    """Живой оборот: слово находит сущности разных модальностей."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _experience(root)
        state = AppState(ram=True)
        filefeed.read_new(state)
        for line in ("кот1 это кот", "кот2 это кот", "собака1 это собака",
                     "океан1 это океан", "кот это животное",
                     "собака это животное", "океан это вода",
                     "шум это вода"):
            repl_turn(line, state)
        # Слово «океан» находит РАЗНЫЕ модальности одним ответом:
        # картинку класса «океан» и звук «шум волн» — обе через «вода».
        answer = repl_turn("покажи похожее на океан", state)
        ok = "картинка «океан1.ppm»" in answer
        ok = ok and "звук «шум волн.wav»" in answer
        ok = ok and 'общее «вода»' in answer
        ok = ok and "вывод, не факт" in answer
        ok = ok and state.last_reason.startswith(
            "кросс-модальный поиск по смыслу")
        ok = ok and state.last_confidence == "не уверен"
        # Порядок детерминирован: сильная связь (прямой класс, счёт
        # выше) раньше слабой — кот2 прежде собаки при спросе о кот1.
        by_cat = repl_turn("покажи похожее на кот1", state)
        ok = ok and by_cat.index("кот2.ppm") < by_cat.index("собака1.ppm")
        # Запрос поиска полем не учится: слово «похожее» не стало
        # понятием поля (защита SEARCH_LEADS: спрос — не опыт смысла).
        ok = ok and not state.field.knows("похожее")
        expect("похожее: живой оборот через модальности", ok,
               "картинка и звук одним ответом; порядок честен; поле чисто")
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(root, ignore_errors=True)


def check_honesty() -> None:
    """Честность: исключения, прежние ответы живы, незнакомое честно."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _experience(root)
        state = AppState(ram=True)
        filefeed.read_new(state)
        for line in ("кот1 это кот", "кот2 это кот", "собака1 это собака",
                     "океан1 это океан", "кот это животное",
                     "собака это животное", "океан это вода",
                     "шум это вода"):
            repl_turn(line, state)
        ok = True
        # Субъект не выдаётся за похожее на себя: сама картинка кот1
        # в списке находок отсутствует (в подписи — только устное имя).
        self_reply = repl_turn("покажи похожее на кот1", state)
        ok = ok and "кот1.ppm" not in self_reply
        ok = ok and "Похожее на «кот1»" in self_reply \
            and "кот2.ppm" in self_reply
        # Одноимённая сущность не похожа сама на себя: звук «шум волн»
        # не показывается при спросе о нём, показывается чужое.
        sound_reply = repl_turn("покажи похожее на шум волн", state)
        ok = ok and "океан1.ppm" in sound_reply
        ok = ok and "звук «шум волн.wav» —" not in sound_reply
        # Прежние ответы живы: «покажи кот1» (без оборота поиска)
        # по-прежнему отвечает классом картинки знанием из разговора
        # (ветвь ролей — порядок мышления прежний), не поиском похожего.
        plain = repl_turn("покажи кот1", state)
        ok = ok and "Похожее" not in plain
        ok = ok and "«кот1»" in plain and "«кот»" in plain
        # Незнакомое слово — честное «не нашлось» с картой опыта.
        unknown = repl_turn("покажи похожее на зуквуф", state)
        ok = ok and unknown.startswith("Похожего на «зуквуф»")
        ok = ok and "не нашлось" in unknown
        ok = ok and "классы картинок" in unknown
        expect("похожее: честность и прежние ответы", ok,
               "исключения честны; зрение живо; незнакомое без выдумок")
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(root, ignore_errors=True)


def check_live_program() -> None:
    """Живая программа: поиск по смыслу отвечает двойным кликом."""
    from agi.core import identity

    data = isolated_data_dir()
    try:
        from agi.perception import ppm

        experience = Path(data) / "опыт"
        experience.mkdir()
        (experience / "кот1.ppm").write_bytes(
            ppm.build(16, 16, _solid(16, 200, 30, 30)))
        (experience / "собака1.ppm").write_bytes(
            ppm.build(16, 16, _solid(16, 30, 30, 200)))
        (experience / "шум волн.wav").write_bytes(
            _wav([(0.5, 800), (0.0, 400), (0.4, 800)]))
        run = run_program(
            "кот1 это кот\n"
            "собака1 это собака\n"
            "кот это животное\n"
            "собака это животное\n"
            "покажи похожее на кот\n"
            "выход\n")
        out = run.stdout
        ok = "Похожее на «кот»" in out
        ok = ok and "кот1.ppm" in out and "собака1.ppm" in out
        ok = ok and "вывод, не факт" in out
        ok = ok and identity.VERSION in out
        expect("похожее: живая программа двойным кликом", ok,
               "поиск по смыслу в живом диалоге, версия {}".format(
                   identity.VERSION))
    finally:
        import shutil

        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 153 одним вызовом (для selfcheck)."""
    check_brick()
    check_live_cross()
    check_honesty()
    check_live_program()
