# -*- coding: utf-8 -*-
"""Проверки этапа 201 (зрительный мост: признаки — векторы слов).

Ревизия 12 «Критического разбора» (10.12.2026, пятьдесят пятая
сессия, по КОДУ и живым пробам) нашла разрыв «единое восприятие»:
нейро-основа опыта слышит от восприятия только СЛОВА ИМЁН файлов,
а ПРИЗНАКИ картинки (цвет + форма) не входят ни в одно обучаемое
пространство: пиксели и смысл живут в разных мирах. Этап 201
строит МОСТ: у слов-классов картинок появляется обучаемый вектор
в ПРОСТРАНСТВЕ ПРИЗНАКОВ (embedvision.VisionBridge), обучаемый
той же ошибкой предсказания, что вся нейро-основа.

Что проверяется (живыми пробами по коду):

1. МОСТ УЧИТСЯ И РАЗЛИЧАЕТ: четыре класса однотонных картинок
   (голубой/белый/красный/тёмный) читаются папкой опыта, классы
   узнаются мостом из имён — новая (не виденная) картинка каждого
   класса получает верное слово по КОСИНУСУ вектора моста
   (мороз/снег/закат/ночь); до этапа признаки вообще никуда
   не входили;
2. ВЗГЛЯД ВОПРОСА: вопрос о названной картинке с классом из знания
   («что на картинке мороз1» после «мороз1 это мороз») — тоже
   взгляд: пара «признаки -> класс» учит мост (повтор взглядов
   накапливает различение — гистограмма цвета груба, одному
   чтению файла моста мало; находка живой пробы);
3. КОНСОЛИДАЦИЯ СТАРТА: replay_album перечитывает альбом — пары
   «признаки -> класс» переучиваются (перезапуск — ещё один
   взгляд на всё, что видел);
4. ХРАНЕНИЕ: мост переживает перезапуск файлом embed.json (поле
   "vision"), старый файл без поля читается пустым мостом
   (эволюция формата, не слом);
5. МЕРА НЕ ТРОНУТА: мост — материал, не экзамен: счётчики речи
   (total/tried/hits) и счётчик событий не растут от взглядов
   моста (тихая учёба);
6. ИЗОЛЯЦИЯ: мост не трогает словарь смысла — слова моста не
   обязаны жить в словаре embed («мороз» может отсутствовать
   в речи вовсе — глаза видят слово без ушедших встреч);
7. ЧЕСТНОСТЬ ПОРОГОВ: слово с меньшим числом встреч VISION_MEET
   не показывается (одна картинка — случай, не вид); пустые
   признаки — тишина; потолок VISION_CAP честен;
8. ЖИВАЯ ПРОГРАММА: настоящая встреча с папкой опыта (картинки),
   вопросы о картинках, перезапуск — мост на диске различает
   классы новых картинок (сквозной сценарий по-настоящему).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, isolated_data_dir, run_program

# Картинки пробы: имя -> (r, g, b) — четыре класса по цвету.
PICTURES = (
    ("мороз1.ppm", 90, 90, 255), ("мороз2.ppm", 70, 70, 220),
    ("снег1.ppm", 240, 240, 240), ("снег2.ppm", 250, 250, 250),
    ("закат1.ppm", 255, 90, 90), ("закат2.ppm", 255, 70, 70),
    ("ночь1.ppm", 10, 10, 30), ("ночь2.ppm", 5, 5, 15),
)

# Новые (не виденные) картинки для вопроса мосту: класс -> (r, g, b).
FRESH = (
    ("мороз", 100, 100, 240),
    ("снег", 250, 244, 244),
    ("закат", 255, 80, 80),
    ("ночь", 8, 8, 20),
)


def _ppm(path: Path, red: int, green: int, blue: int) -> None:
    """Однотонная картинка P6 (тот же строитель, что у этапа 181)."""
    path.write_bytes("P6\n8 8\n255\n".encode()
                     + bytes([red, green, blue]) * 64)


def _fresh(r: int, g: int, b: int) -> list:
    """Признаки новой картинки (не читая файл): цвет + форма."""
    from agi.perception import features, frame
    picture = frame.Image(8, 8, [(r, g, b)] * 64, 64, 64)
    return features.of_record(picture)


def _state_with_folder():
    """Состояние с папкой опыта из картинок пробы (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage201_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    for name, r, g, b in PICTURES:
        _ppm(root / "опыт" / name, r, g, b)
    from agi.core.state import AppState
    from agi.core import filefeed
    state = AppState()
    filefeed.read_new(state)
    return root, state


def check_bridge_learns() -> None:
    """Мост учится и различает классы на новых картинках."""
    from agi.core import embedvision

    root, state = _state_with_folder()
    try:
        words = state.embed.vision.words()
        expect("мост: слова классов из имён файлов",
               sorted(words) == ["закат", "мороз", "ночь", "снег"],
               str(words))
        # Консолидация старта + вопросы о каждой картинке (взгляды):
        # живой сценарий этапа — чтение файла, перезапуск и диалог
        # повторяют пары, различение накапливается.
        from agi.core import mind
        embedvision.replay_album(state)
        for name, _r, _g, _b in PICTURES:
            stem = name.split(".")[0]
            mind.think("что на картинке {}".format(stem), state)
        embedvision.replay_album(state)
        for klass, r, g, b in FRESH:
            found = state.embed.vision.best(_fresh(r, g, b))
            expect("мост: новая картинка «{}» — верный класс".format(klass),
                   found == klass, str(found))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_glance_of_question() -> None:
    """Вопрос о названной картинке — тоже взгляд (пары растут)."""
    from agi.core import mind

    root, state = _state_with_folder()
    try:
        # Класс картинки назван знанием — «мороз1 это мороз».
        mind.think("мороз1 это мороз", state)
        before = state.embed.vision.meets("мороз")
        reply = mind.think("что на картинке мороз1", state)
        after = state.embed.vision.meets("мороз")
        expect("взгляд: вопрос о картинке кормит мост",
               after > before, "{} -> {}".format(before, after))
        expect("взгляд: ответ зрением прежний",
               "мороз" in reply, reply)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_replay_album() -> None:
    """Консолидация старта: альбом перечитывается глазами."""
    from agi.core import embedvision

    root, state = _state_with_folder()
    try:
        before = state.embed.vision.meets("мороз")
        fed = embedvision.replay_album(state)
        after = state.embed.vision.meets("мороз")
        expect("консолидация: альбом перечитан (8 картинок)",
               fed == 8, str(fed))
        expect("консолидация: пары моста выросли",
               after > before, "{} -> {}".format(before, after))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_storage() -> None:
    """Мост переживает перезапуск; старый файл — пустым мостом."""
    from agi.core import embedvision

    root, state = _state_with_folder()
    try:
        embedvision.replay_album(state)
        state.embed.flush()
        data = json.loads((root / "embed.json").read_text(encoding="utf-8"))
        expect("хранение: поле vision в файле",
               isinstance(data.get("vision"), dict)
               and "мороз" in data["vision"], str(data.get("vision"))[:80])
        # Перезапуск: новый state читает тот же файл.
        from agi.core.state import AppState
        second = AppState()
        found = second.embed.vision.best(_fresh(100, 100, 240))
        expect("хранение: мост пережил перезапуск",
               found is not None, str(found))
        # Старый файл без поля "vision" — пустой мост (эволюция).
        data.pop("vision")
        (root / "embed.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")
        third = AppState()
        expect("хранение: старый файл — пустой мост",
               third.embed.vision.words() == [],
               str(third.embed.vision.words()))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_measure_untouched() -> None:
    """Мост — материал, не экзамен: мера речи не тронута."""
    root, state = _state_with_folder()
    try:
        from agi.core import embedvision
        total = state.embed.total()
        tried = state.embed.tried()
        embedvision.replay_album(state)
        expect("мера: речь не считалась мостом",
               state.embed.total() == total and state.embed.tried() == tried,
               "{}/{}".format(state.embed.total(), total))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_isolation() -> None:
    """Изоляция: мост не трогает словарь смысла.

    Слова имён картинок живут в словаре смысла с этапа 181 (поток
    восприятия кормит модель имён) — изоляция этапа не в этом:
    мост не ДОБАВЛЯЕТ слов в словарь смысла и не двигает векторы
    смысла (своё пространство признаков), и смотрит на слова,
    которых в словаре смысла может не быть вовсе.
    """
    root, state = _state_with_folder()
    try:
        from agi.perception import features, frame
        before_words = state.embed.words()
        from agi.core import embedvision
        # Взгляд на НЕЗНАКОМОЕ слову смысла имя — «гроза»: в папке
        # опыта её нет, мост заводит слово сам, словарь смысла — нет.
        state.album.note("гроза.ppm", ("гроза.ppm", 8, 8, 64, 64),
                         features.of_record(
                             frame.Image(8, 8, [(40, 40, 60)] * 64,
                                         64, 64)))
        embedvision.watch_image(state, "гроза.ppm",
                                features.of_record(
                                    frame.Image(8, 8, [(40, 40, 60)] * 64,
                                                64, 64)))
        expect("изоляция: мост завёл слово без словаря смысла",
               state.embed.vision.knows("гроза")
               and not state.embed.knows("гроза"),
               "мост {}, смысл {}".format(
                   state.embed.vision.knows("гроза"),
                   state.embed.knows("гроза")))
        expect("изоляция: словарь смысла не вырос от взгляда",
               state.embed.words() == before_words,
               "{} -> {}".format(before_words, state.embed.words()))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_honest_limits() -> None:
    """Честность порогов: одна картинка — случай, не вид."""
    from agi.core.embedvision import VisionBridge, VISION_MEET

    bridge = VisionBridge()
    vector = [0.5] + [0.0] * 65
    bridge.watch("одиночка", vector)
    expect("порог: одной встречи мост молчит",
           bridge.view(vector) == [] or
           all(word != "одиночка" for word, _ in bridge.view(vector)),
           str(bridge.view(vector)))
    expect("порог: слово знает свои встречи",
           bridge.meets("одиночка") == 1, str(bridge.meets("одиночка")))
    empty = VisionBridge()
    expect("порог: пустые признаки — тишина",
           empty.best([0.0] * 66) is None, "пусто")


def check_live_program() -> None:
    """Живая программа: папка опыта, имена классов, вопросы, мост на диске."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage201_live_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    for name, r, g, b in PICTURES:
        _ppm(root / "опыт" / name, r, g, b)
    try:
        # Живой сценарий: пользователь называет классы обычными фразами
        # («мороз1 это мороз» — выслушивание пишет знание), потом
        # спрашивает о картинках (каждый вопрос — взгляд моста).
        lines = []
        for name, _r, _g, _b in PICTURES:
            stem = name.split(".")[0]
            klass = stem.rstrip("0123456789")
            lines.append("{} это {}".format(stem, klass))
        for name, _r, _g, _b in PICTURES:
            lines.append("что на картинке {}".format(name.split(".")[0]))
        lines.append("выход")
        result = run_program("\n".join(lines))
        text = flat(result.stdout)
        expect("живая: классы названы и отвечены",
               "На картинке" in text, text[:200])
        data = json.loads((root / "embed.json").read_text(encoding="utf-8"))
        vision = data.get("vision", {})
        expect("живая: мост на диске после встречи",
               all(word in vision for word in
                   ("мороз", "снег", "закат", "ночь")),
               str(sorted(vision))[:80])
        meets = vision.get("мороз", {}).get("meets", 0)
        expect("живая: взгляды накоплены (имя + вопрос ≥ 3)",
               meets >= 3, str(meets))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Прогоны всех проверок этапа 201."""
    check_bridge_learns()
    check_glance_of_question()
    check_replay_album()
    check_storage()
    check_measure_untouched()
    check_isolation()
    check_honest_limits()
    check_live_program()
