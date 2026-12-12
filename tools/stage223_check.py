#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 223: проекция признаков в пространство смысла.

Ревизия 27 «Критического разбора» (живая проба ДО кода, принцип
«описывается ≠ есть»): материал этапа 204 из «Наработок» имел своё
условие возврата — «живой корпус речи развёл выходные векторы
класс-слов (взаимные косинусы заметно ниже 0.5)». Проба ревизии
на живом сценарии показала: КОРПУС РАЗВЕДЁН (худший косинус 0.35,
у пробы 204 было 0.6–0.87) — условие наступило, проекция возвращена
в программу (embedspace.py: обучаемая матрица «признаки -> скрытый
слой смысла», пиксели входят в предсказание слов тем же протоколом,
что и речь).

Что проверяется (живыми оборотами и прямой проверкой данных):

1. ПРОЕКЦИЯ УЧИТСЯ И РАЗЛИЧАЕТ: четыре класса однотонных картинок
   с разведённым корпусом речи — НОВЫЕ (не виденные) картинки
   узнаются верным словом по КОСИНУСУ спроецированного вектора
   с отличием выходного вектора от среднего (метрика пробы 223);
2. УСЛОВИЕ ВОЗВРАТА ЖИВО: косинусы выходных векторов класс-слов
   разведённого корпуса ниже 0.5 (проверка закона этапа 195:
   «потолок держит корпус» — правило работало в обе стороны);
3. ИЗОЛЯЦИЯ (урок ревизий 22–24): взгляды проекции не двигают
   векторы смысла — модели с одинаковым корпусом речи со взглядами
   и без совпадают ПОБИТОВО на общих словах; мера речи не растёт
   от взглядов (тихая учёба);
4. ХРАНЕНИЕ: проекция переживает перезапуск файлом embed.json
   (поле "space"), старый файл без поля читается свежей проекцией
   (эволюция формата, не слом);
5. ПОИСК ПО СМЫСЛУ: неназванная картинка в кросс-модальном поиске
   получает слово глазами ПРОЕКЦИИ («узнала в смысле») — пиксели
   впервые входят в поиск смыслом напрямую, мост этапа 204 остаётся
   запасным глазом;
6. ЧЕСТНОСТЬ ПОРОГОВ: меньше SPACE_MEET взглядов — тишина; пустые
   признаки — тишина; внутренние токены не служат кандидатами.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect, flat

# Картинки пробы: имя -> (r, g, b) — четыре класса по цвету
# (тот же состав, что у пробы этапа 204: классы — слова речи).
PICTURES = (
    ("море1.ppm", 60, 90, 255), ("море2.ppm", 70, 70, 220),
    ("снег1.ppm", 240, 240, 240), ("снег2.ppm", 250, 250, 250),
    ("закат1.ppm", 255, 90, 60), ("закат2.ppm", 255, 70, 70),
    ("ночь1.ppm", 10, 10, 30), ("ночь2.ppm", 5, 5, 15),
)

# Речь пробы: разведённый корпус (контексты класс-слов не пересекаются)
SPEECH = (
    "море это большая вода",
    "море шумит вечером",
    "волны на море",
    "море солёное",
    "шторм это сильное море",
    "шторм шумит громко",
    "снег это белая вода",
    "снег падает зимой",
    "снег скрипит",
    "зимой лежит снег",
    "закат это красное небо",
    "закат бывает вечером",
    "солнце садится в закат",
    "ночь это тёмное время",
    "ночь приходит после закат",
    "ночью видно звёзды",
    "море глубокое",
    "снег холодный",
    "закат красивый",
    "ночь тихая",
)

# Новые (не виденные) картинки: класс -> (r, g, b).
FRESH = (
    ("море", 80, 80, 240),
    ("снег", 250, 244, 244),
    ("закат", 255, 80, 80),
    ("ночь", 8, 8, 20),
)


def _ppm(path: Path, red: int, green: int, blue: int) -> None:
    """Однотонная картинка P6 (тот же строитель, что у этапов 181/201/204)."""
    path.write_bytes("P6\n8 8\n255\n".encode()
                     + bytes([red, green, blue]) * 64)


def _fresh(r: int, g: int, b: int) -> list:
    """Признаки новой картинки (не читая файл): цвет + форма."""
    from agi.perception import features, frame
    picture = frame.Image(8, 8, [(r, g, b)] * 64, 64, 64)
    return features.of_record(picture)


def _state_with_folder():
    """Состояние с папкой опыта и разведённым корпусом речи.

    Картинки читаются папкой (имена дают классы), затем речь, затем
    ДВЕ консолидации альбома (те же дороги корма, что у моста; вторая
    — то же «повторение накапливает различение», что у пробы 201:
    гистограмма цвета груба, одному проходу матрице мало). Вызывающий
    чистит папку.
    """
    root = Path(tempfile.mkdtemp(prefix="agi_stage223_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    for name, r, g, b in PICTURES:
        _ppm(root / "опыт" / name, r, g, b)
    from agi.core.state import AppState
    from agi.core import embedvision, filefeed, mind

    state = AppState()
    filefeed.read_new(state)
    for phrase in SPEECH:
        mind.think(phrase, state)
    embedvision.replay_album(state)
    embedvision.replay_album(state)
    return root, state


def _cos(one, two) -> float:
    """Косинус двух векторов (для проверки разведённости корпуса)."""
    num = sum(a * b for a, b in zip(one, two))
    da = sum(a * a for a in a_list(one)) ** 0.5 if False else \
        sum(a * a for a in one) ** 0.5
    db = sum(b * b for b in two) ** 0.5
    return num / (da * db) if da and db else 0.0


def a_list(v):
    return v


def check_corps_ready() -> None:
    """Условие возврата материала живо: корпус разведён (косинусы < 0.5)."""
    root, state = _state_with_folder()
    try:
        targets = ["море", "снег", "закат", "ночь"]
        vectors = {}
        for word in targets:
            found = state.embed.resolve(word)
            if found is not None and found in state.embed._vocab:
                vectors[word] = state.embed._vec_out[
                    state.embed._vocab[found]]
        expect("223: класс-слова живут в словаре смысла",
               len(vectors) == 4, str(sorted(vectors)))
        worst = 0.0
        keys = sorted(vectors)
        for i, one in enumerate(keys):
            for two in keys[i + 1:]:
                worst = max(worst, _cos(vectors[one], vectors[two]))
        expect("223: корпус разведён (худший косинус < 0.5, у пробы 204"
               " было 0.6–0.87)", worst < 0.5, "{:.2f}".format(worst))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_projection_learns() -> None:
    """ГЛАВНОЕ: новые картинки узнаются словом смысла."""
    root, state = _state_with_folder()
    try:
        from agi.core import embedspace
        looks = state.embed.space.looks()
        expect("223: проекция набрала взгляды (консолидация + чтение)",
               looks >= 16, str(looks))
        good = 0
        for klass, r, g, b in FRESH:
            found = embedspace.guess_word(state.embed, _fresh(r, g, b))
            ok = found == klass
            good += ok
            expect("223: новая картинка «{}» — верное слово смысла".format(
                klass), ok, str(found))
        expect("223: все четыре класса узнаны проекцией (4/4)",
               good == len(FRESH), "{}/{}".format(good, len(FRESH)))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_isolation() -> None:
    """Изоляция (урок ревизий 22–24): смысл не двигается от взглядов.

    Одна модель: речь выучена, векторы смысла сняты ДО взглядов
    проекции — затем взгляды (watch напрямую, без читателей опыта:
    имя картинки «событие:картинка» — СВОЙ поток этапа 181 и кормит
    модель по своим правилам, он не предмет этой проверки) — затем
    векторы сняты СНОВА. Шаг проекции пишет только матрицу: векторы
    смысла всех слов, бывших ДО взглядов, обязаны совпасть ПОБИТОВО,
    а новые слова с взглядов честно НЕ появляются (слова взгляда —
    слова-классы из речи, словарь не растёт от взглядов). Мера речи
    не растёт от взглядов (тихая учёба).
    """
    root_plain = Path(tempfile.mkdtemp(prefix="agi_stage223p_"))
    os.environ["AGI_DATA"] = str(root_plain)
    from agi.core.state import AppState
    from agi.core import mind

    state = AppState()
    try:
        for phrase in SPEECH:
            state.embed.hear(phrase)
            mind.think(phrase, state)
        before_words = list(state.embed._words)
        before_in = [list(row) for row in state.embed._vec_in]
        before_out = [list(row) for row in state.embed._vec_out]
        before_vocab = dict(state.embed._vocab)
        total = state.embed.total()
        tried = state.embed.tried()
        hits = state.embed.hits()
        # Взгляды проекции: те же пары, что в живой пробе. Класс —
        # чистое слово (без нумерации имени файла: «море1.ppm» ->
        # «море» — тот же кирпичик, что embedsense.image_words).
        from agi.core import embedsense
        for name, r, g, b in PICTURES:
            for klass in embedsense.image_words(name):
                state.embed.space.watch(state.embed, klass,
                                        _fresh(r, g, b))
        expect("223: взгляды проекции живы", state.embed.space.looks() == 8,
               str(state.embed.space.looks()))
        expect("223: словарь смысла не растёт от взглядов",
               list(state.embed._words) == before_words,
               "слова появились: {}".format(
                   [w for w in state.embed._words
                    if w not in before_vocab][:5]))
        diffs = sum(
            1 for index in range(len(before_words))
            if state.embed._vec_in[index] != before_in[index]
            or state.embed._vec_out[index] != before_out[index])
        expect("223: векторы смысла совпали ПОБИТОВО после взглядов"
               " (шаг пишет только матрицу)", diffs == 0, str(diffs))
        expect("223: мера речи не растёт от взглядов (тихая учёба)",
               (state.embed.total(), state.embed.tried(),
                state.embed.hits()) == (total, tried, hits),
               "{} -> {}".format((total, tried, hits),
                                (state.embed.total(),
                                 state.embed.tried(),
                                 state.embed.hits())))
    finally:
        shutil.rmtree(root_plain, ignore_errors=True)


def check_storage() -> None:
    """Проекция переживает перезапуск; старый файл — свежей проекцией."""
    root, state = _state_with_folder()
    try:
        state.embed.flush()
        data = json.loads((root / "embed.json").read_text(
            encoding="utf-8"))
        expect("223: поле space в файле модели",
               isinstance(data.get("space"), dict)
               and "matrix" in data["space"], str(data.get("space"))[:80])
        from agi.core.state import AppState
        second = AppState()
        expect("223: проекция пережила перезапуск (взгляды восстановлены)",
               second.embed.space.looks() == state.embed.space.looks(),
               "{} -> {}".format(state.embed.space.looks(),
                                 second.embed.space.looks()))
        found = second.embed.space.guess_word(second.embed, _fresh(80, 80, 240))
        expect("223: узнавание живо после перезапуска", found == "море",
               str(found))
        # Старый файл без поля "space" — свежая проекция (эволюция).
        data.pop("space")
        (root / "embed.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")
        third = AppState()
        expect("223: старый файл — свежая проекция (эволюция, не слом)",
               third.embed.space.looks() == 0,
               str(third.embed.space.looks()))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_unnamed_in_search() -> None:
    """Поиск по смыслу: неназванная картинка — глазами проекции."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage223s_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    for name, r, g, b in PICTURES:
        _ppm(root / "опыт" / name, r, g, b)
    # Безымянная картинка «9.ppm» (имя без слов: только пиксели).
    _ppm(root / "опыт" / "9.ppm", 70, 70, 230)
    from agi.core.state import AppState
    from agi.core import embedvision, filefeed, mind

    state = AppState()
    filefeed.read_new(state)
    for phrase in SPEECH:
        mind.think(phrase, state)
    embedvision.replay_album(state)
    try:
        reply = mind.think("покажи похожее на шторм", state)
        # «шторм» связан со «море» речью; безымянная голубая картинка
        # узнана проекцией словом «море» — поиск по смыслу находит её.
        expect("223: безымянная картинка найдена поиском по смыслу",
               "9.ppm" in reply, flat(reply))
        expect("223: узнавание помечено честно (в смысле)",
               "в смысле" in reply, flat(reply))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_thresholds() -> None:
    """Честность порогов: один взгляд — случай, пустые признаки — тишина."""
    from agi.core import embedspace
    from agi.core.embed import Embed

    model = Embed()  # ОЗУ-модель без файла
    model.space.watch(model, "море", _fresh(60, 90, 255))
    expect("223: один взгляд — не ответ (SPACE_MEET)",
           embedspace.view(model, _fresh(60, 90, 255)) == [],
           "после одного взгляда не молчит")
    expect("223: пустые признаки — тишина",
           model.space.view(model, [0.0] * 66) == [],
           "пустой кадр виден")
    # Внутренние токены не служат кандидатами: слово с двоеточием
    # не появляется в ответах проекции.
    root, state = _state_with_folder()
    try:
        for klass, r, g, b in FRESH:
            seen = state.embed.space.view(state.embed, _fresh(r, g, b))
            marks = [word for word, _score in seen if ":" in word]
            expect("223: внутренние токены не кандидаты («{}»)".format(
                klass), not marks, str(marks))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 223 (запускается из selfcheck)."""
    check_corps_ready()
    check_projection_learns()
    check_isolation()
    check_storage()
    check_unnamed_in_search()
    check_thresholds()


if __name__ == "__main__":
    run_all()
    print("Этап 223: все проверки пройдены.")
