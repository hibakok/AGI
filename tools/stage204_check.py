# -*- coding: utf-8 -*-
"""Проверки этапа 204 (неназванные картинки в поиске по смыслу).

Честный остаток разрыва 2 «Критического разбора» (ревизия 07.12.2026,
подтверждена по коду): «неназванные картинки в поиске по смыслу
не участвуют (без класса нет смысла, только пиксели)». До этапа
кандидатами кросс-модального поиска были только НАЗВАННЫЕ сущности
(класс из памяти): положи в папку опыта сколько угодно картинок —
вопрос «покажи похожее на X» их не видел вовсе. Этап 204 закрыл
остаток ГЛАЗАМИ МОСТА (этап 201): неназванная картинка узнаётся
по ПРИЗНАКАМ — мост называет её класс, и она входит в поиск по
смыслу наравне с названными, честно помеченная «узнала глазами».

Что проверяется (живыми пробами по коду):

1. ГЛАВНОЕ — неназванная картинка находится поиском: «покажи похожее
   на шторм» находит безымянную «9.ppm», которую глаз назвал
   «море» (мост), а поле связало шторм↔море речью («шторм это
   сильное море»); слово «шторм» НИ РАЗУ не было классом картинки —
   глаза его не видели, поиск по смыслу перевёл слово в картинку;
2. ДО ЭТАПА ЭТОГО НЕ БЫЛО: без моста-узнавания (мало встреч класса)
   картинка — не кандидат: честная тишина прежнего ответа;
3. ТО ЖЕ САМОЕ — НЕ ПОХОЖЕЕ: «покажи похожее на море» не возвращает
   морские картинки (узнанные «море» не дают нового слова против
   субъекта — прежнее правило поиска живо);
4. ПОРОГ УВЕРЕННОСТИ: узнаванием считается косинус признаков
   с классом не ниже ALIKE_MIN (0.2 — откалиброван живой пробой
   этапа 201: свой класс 0.25–0.48, чужие до −0.5);
5. ЖИВАЯ ПРОГРАММА: настоящая встреча с папкой опыта (восемь
   названных по имени файлов картинок + безымянная «9.ppm»), речь
   о шторме и море, вопрос «покажи похожее на шторм» — безымянная
   картинка в ответе живого диалога, узнавание помечено.

Параллельная находка этапа (живая проба, НЕ вошедшая в программу):
прямая проекция признаков в пространство смысла (матрица 66 -> 16,
обучаемая ошибкой предсказания) — ОТВЕРГНУТА честной пробой:
выходные векторы классов малого корпуса кластеризованы (0.6–0.87
взаимных косинусов), а центрированные признаки классов
анти-коррелированы (снег/ночь: −0.82) — ограничения конфликтуют
через общую матрицу, и SGD качелями уходит в минус собственному
классу (живой след: «снег» при 40 раундах обучения). Материал
пробы сохранён в Наработки/embedspace_проекция.py — вернуться,
когда корпус речи разведёт векторы. По прецеденту шага 6г
(этап 195): когда ручки на плато, потолок держит корпус данных.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, run_program

# Картинки пробы: имя -> (r, g, b) — четыре класса по цвету,
# классы узнаются мостом из слов имён файлов (этап 201).
PICTURES = (
    ("море1.ppm", 60, 90, 255), ("море2.ppm", 70, 70, 220),
    ("снег1.ppm", 240, 240, 240), ("снег2.ppm", 250, 250, 250),
    ("закат1.ppm", 255, 90, 60), ("закат2.ppm", 255, 70, 70),
    ("ночь1.ppm", 10, 10, 30), ("ночь2.ppm", 5, 5, 15),
)

# Речь пробы: связывает «шторм» со «море» (факт кормит поле),
# темы разделены контекстами. «шторм» — слово БЕЗ картинок.
SPEECH = (
    "море это вода",
    "море шумит",
    "волны на море",
    "море солёное",
    "в море плавают рыбы",
    "рыбы живут в море",
    "шторм это сильное море",
    "шторм шумит",
    "море шумит",
    "шторм это море",
    "море это шторм",
    "снег это зима",
    "снег белый",
    "снег скрипит",
    "зимой лежит снег",
    "снег холодный",
    "закат это вечер",
    "закат красный",
    "солнце садится в закат",
    "вечером бывает закат",
    "ночь это звёзды",
    "ночь тёмная",
    "ночью темно",
    "звёзды видны ночью",
)


def _ppm(path: Path, red: int, green: int, blue: int) -> None:
    """Однотонная картинка P6 (тот же строитель, что у этапов 181/201)."""
    path.write_bytes("P6\n8 8\n255\n".encode()
                     + bytes([red, green, blue]) * 64)


def _fresh(r: int, g: int, b: int) -> list:
    """Признаки новой картинки (не читая файл): цвет + форма."""
    from agi.perception import features, frame
    picture = frame.Image(8, 8, [(r, g, b)] * 64, 64, 64)
    return features.of_record(picture)


def _state_with_folder(extra_unnamed: bool = True):
    """Состояние с папкой опыта, речью о шторме и взглядами моста.

    Картинки читаются папкой (имена дают мосту классы), речь связывает
    шторм с морем (факт кормит поле — до этапа 153 поле растёт само),
    консолидация и вопросы кормят мост взглядами (протокол 201).
    extra_unnamed — добавить БЕЗЫМЯННУЮ картинку «9.ppm» (имя без
    слов: у моста нет её класса, только пиксели).
    """
    root = Path(tempfile.mkdtemp(prefix="agi_stage204_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    for name, r, g, b in PICTURES:
        _ppm(root / "опыт" / name, r, g, b)
    if extra_unnamed:
        _ppm(root / "опыт" / "9.ppm", 80, 80, 240)
    from agi.core.state import AppState
    from agi.core import filefeed, embedvision, mind

    state = AppState()
    filefeed.read_new(state)
    embedvision.replay_album(state)
    for phrase in SPEECH:
        state.embed.hear(phrase)
        mind.think(phrase, state)
    embedvision.replay_album(state)
    return root, state


def check_unnamed_in_search() -> None:
    """ГЛАВНОЕ: безымянная картинка найдена поиском по смыслу."""
    root, state = _state_with_folder()
    try:
        from agi.core import mind
        # Глаз никогда не видел «шторм» классом — слова моста только
        # классы имён файлов (узнавание шторма из признаков невозможно
        # в принципе: у моста нет такого слова).
        expect("проба: шторм не был классом глаз",
               "шторм" not in state.embed.vision.words(),
               str(state.embed.vision.words()))
        # Мост узнаёт безымянную картинку по признакам.
        feats = state.album.features("9.ppm")
        rows = state.embed.vision.view(feats)
        expect("проба: глаз назвал безымянную — море, косинус ≥ порога",
               rows and rows[0][0] == "море" and rows[0][1] >= 0.2,
               str(rows))
        reply = mind.think("покажи похожее на шторм", state)
        expect("поиск: безымянная картинка найдена",
               "9.ppm" in reply, reply[:200])
        expect("поиск: узнавание помечено честно",
               "узнала глазами" in reply, reply[:200])
        expect("поиск: источник назван (по смыслу)",
               "поиск по смыслу" in reply, reply[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_eye_needs_meets() -> None:
    """Без узнавания мостом картинка — не кандидат (прежняя тишина)."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage204_meet_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    # Одна картинка класса: мост получил одну встречу — порог
    # VISION_MEET (2) не набран, узнавание честно молчит.
    _ppm(root / "опыт" / "море1.ppm", 60, 90, 255)
    _ppm(root / "опыт" / "9.ppm", 80, 80, 240)
    try:
        from agi.core.state import AppState
        from agi.core import filefeed, mind

        state = AppState()
        filefeed.read_new(state)
        for phrase in SPEECH[:6]:
            mind.think(phrase, state)
        reply = mind.think("покажи похожее на шторм", state)
        expect("порог: без узнавания картинка — не кандидат",
               "9.ppm" not in reply, reply[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_same_word_not_similar() -> None:
    """То же самое — не похожее: морские картинки на «похожее на море»."""
    root, state = _state_with_folder()
    try:
        from agi.core import mind
        reply = mind.think("покажи похожее на море", state)
        expect("исключение: морские картинки — не похожее на себя",
               "9.ppm" not in reply and "море1" not in reply
               and "море2" not in reply, reply[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_alike_floor() -> None:
    """Порог уверенности узнавания — именованная константа этапа."""
    from agi.core import crossmodal

    expect("порог: ALIKE_MIN ниже слабейшего своего класса "
           "(живая проба 201: свой 0.25–0.48)",
           crossmodal.ALIKE_MIN == 0.2, str(crossmodal.ALIKE_MIN))
    expect("порог: положительный (нулевой принимал бы мусор)",
           crossmodal.ALIKE_MIN > 0.0, str(crossmodal.ALIKE_MIN))


def check_live_program() -> None:
    """Живая программа: папка опыта с безымянной картинкой, вопрос."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage204_live_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    for name, r, g, b in PICTURES:
        _ppm(root / "опыт" / name, r, g, b)
    _ppm(root / "опыт" / "9.ppm", 80, 80, 240)
    try:
        lines = list(SPEECH)
        lines.append("покажи похожее на шторм")
        lines.append("выход")
        result = run_program("\n".join(lines))
        text = flat(result.stdout)
        expect("живая: безымянная картинка в ответе",
               "9.ppm" in text, text[-400:])
        expect("живая: узнавание помечено",
               "узнала глазами" in text, text[-400:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Прогоны всех проверок этапа 204."""
    check_unnamed_in_search()
    check_eye_needs_meets()
    check_same_word_not_similar()
    check_alike_floor()
    check_live_program()
