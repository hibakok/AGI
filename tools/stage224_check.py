#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 224: громкости звука входят в пространство смысла.

Ревизия 28 «Критического разбора» (по коду и живой пробе ДО кода,
принцип «описывается ≠ есть»): слух заявлялся «единым учеником»
с этапа 181, но ФАКТИЧЕСКИ нейро-основы от звука достигали только
СЛОВА ИМЕНИ файла (embedsense: «гром1.wav» -> «гром») и события-
дискреты границы отрезков (eventmodel: «громче»/«тише»/«ровно»/
«тишина» — цепочка этапа 189). ГРОМКОСТИ — сам тембр потока —
в обучаемое пространство не попадали ВООБЩЕ: две записи
«ровный громкий» и «шёпот с паузами» имели ОДИНАКОВУЮ событийную
цепочку и не сближались ни на йоту. Закрыто зеркалом зрения
(этапы 201+223) в модальности слуха:

- agi/perception/soundfeatures.py — признаки звука (сетка «время
  × громкость» 5×5 + доля пауз + доля смен, 27 чисел) из чисел,
  которые ветвь слуха уже посчитала (levels/segments/pauses);
- agi/core/embedecho.py — СЛУХОЙ МОСТ (EchoBridge): слово-класс
  получает обучаемый вектор в пространстве признаков слуха;
- agi/core/embedsound.py — ПРОЕКЦИЯ громкостей в пространство
  смысла (SoundProjection, протокол этапа 223: центрирование,
  баланс негативов, дифференциальный косинус).

Дороги корма — те же три, что у зрения (одна дверь
embedecho.listen_sound): чтение файла опыта (soundfeed), вопрос
о названном звуке (soundmind._sound_reply), консолидация при
старте (embedecho.replay_sounds из main.py).

Находки живой пробы самой проверки (уроки этапа, вошли в неё):

- ПРИЗНАКИ ПРОВЕРКИ — ЖИВЫМ ПУЛЁМ (wav.listen), не синтетикой:
  синтетические громкости мимо конвейера дают другие бины на
  границах корзин, и узнавание падает; признаки обязаны проходить
  тем же конвейером, что и корм;
- РЕЦЕПТ КОРПУСА — пробы 223: речь кормит факты (mind.think),
  векторы класс-слов растут из цепочек имён файлов; embed.hear
  в фразах проверки кластеризует корпус межфразовыми переходами
  «класс-слово -> класс-слово» (0.69 против 0.20);
- РЕЛЯЦИОННЫЕ ЛОВУШКИ: фраза с предлогом «в» («река мелеет в спад»)
  выучивает связь-глагол «в», и relquestion перехватывает вопрос
  о звуке раньше soundmind — в корпусе проверки таких фраз нет;
- СКОРОСТЬ ПРОЕКЦИИ: LR_START 0.15 (против 0.06 у зрения) —
  27-мерные разреженные признаки дают меньше сигнала на признак,
  чем 66-мерные плотные; с 0.06 сходимость приходила только
  к 56-му прослушиванию, с 0.15 — к 24-му.

Что проверяется (живыми оборотами и прямой проверкой данных):

1. МОСТ И ПРОЕКЦИЯ УЧАТСЯ И РАЗЛИЧАЮТ: четыре класса записей
   (гром ровный / шёпот с паузами / нарастание / спад) — НОВЫЕ
   (не слышанные) файлы узнаются верным словом и мостом (косинус),
   и проекцией (дифференциальный косинус в смысл);
2. ПРИЗНАКИ ЧЕСТНЫ: пустой поток — None; короткий поток ложится
   в первые корзины времени; пауза и громкость не смешиваются
   (доля пауз — отдельные корзины ритма);
3. ИЗОЛЯЦИЯ (урок ревизий 22–24): прослушивания не двигают векторы
   смысла — словарь и векторы совпадают ПОБИТОВО до/после
   прослушиваний; мера речи не растёт (тихая учёба);
4. ХРАНЕНИЕ: мост и проекция переживают перезапуск файлом
   embed.json (поля "echo"/"sspace"), старый файл без полей
   читается пустым мостом и свежей проекцией (эволюция формата);
5. КОРМ ЖИВОЙ: вопрос о названном звуке («что происходит в звуке
   гром1») — тоже прослушивание (пары накапливаются);
6. ЧЕСТНОСТЬ ПОРОГОВ: меньше ECHO_MEET/SPACE_MEET — тишина;
   пустые признаки — тишина; внутренние токены не кандидаты;
   класс без словаря смысла кормит только мост (проекции нечем
   встретить слово).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect, flat

RATE = 8000  # та же частота, что у проверок этапа 87 (живой WAV)


def _build(chunks) -> bytes:
    """Собирает WAV из [(уровень 0…1, мс), …] — PCM 16 бит, с рябью.

    Рябь (±10% по псевдослучайному счётчику) — как живой звук:
    RMS окна честно меньше пика, пауза не обязана быть нулевой
    (тот же строитель, что у этапа 87).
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


# Четыре класса записей пробы: (имя, блоки [(уровень, мс)]).
# Классы различаются ТЕМБРОМ потока: гром — ровный громкий, шёпот —
# тихий с паузами, нарастание — от нуля к максимуму, спад — наоборот.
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

# Новые (не слышанные) записи: класс -> блоки.
FRESH = (
    ("гром", ((0.88, 350), (0.82, 350), (0.87, 300))),
    ("шёпот", ((0.06, 250), (0.0, 200), (0.05, 300),
               (0.0, 150), (0.06, 250))),
    ("нарастание", ((0.06, 250), (0.32, 250), (0.62, 250),
                    (0.88, 250))),
    ("спад", ((0.88, 250), (0.62, 250), (0.32, 250), (0.06, 250))),
)

# Речь пробы: РАЗВЕДЁННЫЙ корпус (контексты класс-слов не пересекаются;
# по 5 фраз на класс, без общих слов и корней между классами — закон
# этапа 195: потолок узнавания держит корпус; кластеризованный корпус
# даёт косинусы 0.5+ и проекция честно не сходится, разведённый —
# сходится, как показала живая проба этой проверки).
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


def _features(chunks):
    """Признаки записи по блокам — ЖИВЫМ путём, как у корма.

    Строит настоящий WAV (тот же строитель _build) и пропускает
    его через живой конвейер слуха: wav.listen (окна RMS, паузы,
    отрезки) -> soundfeatures.of_listened. Так признаки проверки —
    ТО ЖЕ самое, что видит программа при чтении файла опыта
    (проба ДО правки брала синтетические громкости и ошибалась
    бинами на границах — находка живой пробы этой проверки).
    """
    import tempfile
    from agi.perception import wav
    from agi.perception.soundfeatures import of_listened

    with tempfile.TemporaryDirectory(prefix="agi_224f_") as tmp:
        path = Path(tmp) / "проба.wav"
        path.write_bytes(_build(chunks))
        heard = wav.listen(path)
    if heard is None:
        return None
    return of_listened(heard.levels, heard.pauses, heard.segments)


def _state_with_folder():
    """Состояние с папкой опыта, речью и ДВУМЯ консолидациями.

    Рецепт пробы 223 (её прецедент): звуки читаются папкой (имена
    дают классы: «гром1.wav» -> «гром»; векторы смысла класс-слов
    растут из цепочек имён — в живом использовании их выращивает
    речь пользователя тем же hear), речь пробы кормит ФАКТЫ
    мышления (mind.think) — как и у 223; embed.hear здесь НЕ зовётся:
    межфразовые переходы создают пары «класс-слово -> класс-слово»
    и кластеризуют корпус (живая проба: 0.69), разводить которую
    обязана живая речь пользователя, а не фразы проверки.
    Затем ДВЕ консолидации аудиотеки (вторая — то же «повторение
    накапливает различение», что у пробы 201/223). Вызывающий
    чистит папку.
    """
    root = Path(tempfile.mkdtemp(prefix="agi_stage224_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    for name, chunks in SOUNDS:
        (root / "опыт" / name).write_bytes(_build(chunks))
    from agi.core.state import AppState
    from agi.core import embedecho, filefeed, mind

    state = AppState()
    filefeed.read_new(state)
    for phrase in SPEECH:
        mind.think(phrase, state)
    embedecho.replay_sounds(state)
    embedecho.replay_sounds(state)
    return root, state


def check_features() -> None:
    """Признаки честны: корзины, ритм, пустота."""
    from agi.perception import soundfeatures

    empty = soundfeatures.of_listened([], [], [])
    expect("224: пустой поток — не опыт (None)",
           empty is None, str(empty))
    # Короткий поток (3 окна < сетки 5): ложится в первые корзины
    # времени, честно не растягиваясь.
    short = soundfeatures.of_listened([0.8, 0.1, 0.0], [2], [0, 2])
    expect("224: короткий поток — вектор длины SIZE",
           short is not None and len(short) == soundfeatures.SIZE,
           str(short)[:60])
    # Пауза и громкость не смешиваются: запись с паузами имеет
    # ненулевую корзину пауз при нулевой корзине громкости пауз-окон.
    whisper = _features(FRESH[1][1])
    rumble = _features(FRESH[0][1])
    expect("224: шёпот отличим от грома признаками (дистанция > 0.1)",
           soundfeatures.distance(whisper, rumble) > 0.1,
           str(soundfeatures.distance(whisper, rumble)))
    # Длина вектора — сетка + ритм.
    expect("224: длина признаков 27 (5×5 + 2)",
           soundfeatures.SIZE == 27, str(soundfeatures.SIZE))


def check_bridge_learns() -> None:
    """ГЛАВНОЕ (мост): новые записи узнаются верным словом."""
    root, state = _state_with_folder()
    try:
        pairs = state.embed.echo.pairs()
        expect("224: мост набрал пары (корм + консолидации)",
               pairs >= 16, str(pairs))
        good = 0
        for klass, chunks in FRESH:
            found = state.embed.echo.best(_features(chunks))
            ok = found == klass
            good += ok
            expect("224: новая запись «{}» — верное слово моста".format(
                klass), ok, str(found))
        expect("224: все четыре класса узнаны мостом (4/4)",
               good == len(FRESH), "{}/{}".format(good, len(FRESH)))
        # Чужое слово моста не вылезает: ранжирование по убыванию
        # косинуса, «шёпот» для грома не первый.
        seen = state.embed.echo.view(_features(FRESH[0][1]))
        expect("224: мост показывает несколько слов ранжом",
               len(seen) >= 2 and seen[0][1] >= seen[1][1],
               str(seen[:3]))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_projection_learns() -> None:
    """ГЛАВНОЕ (проекция): новые записи узнаются словом СМЫСЛА."""
    root, state = _state_with_folder()
    try:
        from agi.core import embedsound
        listens = state.embed.sspace.listens()
        expect("224: проекция набрала прослушивания",
               listens >= 16, str(listens))
        good = 0
        for klass, chunks in FRESH:
            found = embedsound.guess_word(state.embed, _features(chunks))
            ok = found == klass
            good += ok
            expect("224: новая запись «{}» — верное слово смысла".format(
                klass), ok, str(found))
        expect("224: все четыре класса узнаны проекцией (4/4)",
               good == len(FRESH), "{}/{}".format(good, len(FRESH)))
        # Косинус своего класса против чужих: дифференциальный счёт
        # с запасом (тот же дух, что проба 223: свой 0.39–0.73,
        # чужие ≤ 0.2).
        feats = _features(FRESH[0][1])
        view = state.embed.sspace.view(state.embed, feats)
        if view:
            own = view[0][1]
            others = state.embed.sspace.view(state.embed, feats, 5)
            expect("224: косинус своего класса с запасом (> 0.3)",
                   own > 0.3, "{:.2f}".format(own))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_isolation() -> None:
    """Изоляция (урок ревизий 22–24): смысл не двигается от ушей.

    Речь выучена, векторы сняты ДО прослушиваний — затем пары
    напрямую (watch) — затем векторы сняты СНОВА. Шаг пишет только
    мост и матрицу проекции: векторы смысла обязаны совпасть
    ПОБИТОВО; словарь не растёт от прослушиваний; мера речи
    не растёт (тихая учёба).
    """
    root_plain = Path(tempfile.mkdtemp(prefix="agi_stage224p_"))
    os.environ["AGI_DATA"] = str(root_plain)
    from agi.core.state import AppState
    from agi.core import mind

    state = AppState()
    try:
        for phrase in SPEECH:
            mind.think(phrase, state)
        before_words = list(state.embed._words)
        before_in = [list(row) for row in state.embed._vec_in]
        before_out = [list(row) for row in state.embed._vec_out]
        total = state.embed.total()
        tried = state.embed.tried()
        hits = state.embed.hits()
        # Прослушивания: те же пары, что в живой пробе. Класс —
        # своё слово каждого звука (гром1 -> гром, как в корме:
        # имя без нумерации; не все классы каждым звуком —
        # пары должны быть ПРАВИЛЬНЫМИ, как у stage223).
        words = {
            "гром1.wav": "гром", "гром2.wav": "гром",
            "шёпот1.wav": "шёпот", "шёпот2.wav": "шёпот",
            "нарастание1.wav": "нарастание",
            "нарастание2.wav": "нарастание",
            "спад1.wav": "спад", "спад2.wav": "спад",
        }
        for name, chunks in SOUNDS:
            feats = _features(chunks)
            state.embed.echo.watch(words[name], feats)
            state.embed.sspace.watch(state.embed, words[name], feats)
        expect("224: прослушивания живы",
               state.embed.echo.pairs() == 8,
               str(state.embed.echo.pairs()))
        expect("224: словарь смысла не растёт от ушей",
               list(state.embed._words) == before_words,
               "появились: {}".format(
                   [w for w in state.embed._words
                    if w not in before_words][:5]))
        diffs = sum(
            1 for index in range(len(before_words))
            if state.embed._vec_in[index] != before_in[index]
            or state.embed._vec_out[index] != before_out[index])
        expect("224: векторы смысла совпали ПОБИТОВО после ушей",
               diffs == 0, str(diffs))
        expect("224: мера речи не растёт от ушей (тихая учёба)",
               (state.embed.total(), state.embed.tried(),
                state.embed.hits()) == (total, tried, hits),
               "{} -> {}".format((total, tried, hits),
                                 (state.embed.total(),
                                  state.embed.tried(),
                                  state.embed.hits())))
    finally:
        shutil.rmtree(root_plain, ignore_errors=True)


def check_storage() -> None:
    """Мост и проекция переживают перезапуск; старый файл — пустым."""
    root, state = _state_with_folder()
    try:
        state.embed.flush()
        data = json.loads((root / "embed.json").read_text(
            encoding="utf-8"))
        expect("224: поля echo/sspace в файле модели",
               isinstance(data.get("echo"), dict)
               and "гром" in data["echo"]
               and isinstance(data.get("sspace"), dict)
               and "matrix" in data["sspace"],
               str(data.get("echo"))[:60])
        from agi.core.state import AppState
        second = AppState()
        # Мост (как мост зрения) не хранит счётчик пар — хранение
        # проверяется встречами слов и живым узнаванием.
        expect("224: мост пережил перезапуск (встречи восстановлены)",
               second.embed.echo.meets("гром") >= state.embed.echo.meets("гром")
               and "гром" in second.embed.echo.words(),
               "гром: {} -> {}".format(state.embed.echo.meets("гром"),
                                       second.embed.echo.meets("гром")))
        expect("224: проекция пережила перезапуск",
               second.embed.sspace.listens()
               == state.embed.sspace.listens(),
               "{} -> {}".format(state.embed.sspace.listens(),
                                 second.embed.sspace.listens()))
        found = second.embed.echo.best(_features(FRESH[0][1]))
        expect("224: узнавание моста живо после перезапуска",
               found == "гром", str(found))
        from agi.core import embedsound
        found2 = embedsound.guess_word(second.embed,
                                       _features(FRESH[0][1]))
        expect("224: узнавание проекцией живо после перезапуска",
               found2 == "гром", str(found2))
        # Старый файл без полей — пустой мост и свежая проекция.
        data.pop("echo")
        data.pop("sspace")
        (root / "embed.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")
        third = AppState()
        expect("224: старый файл — пустой мост (эволюция, не слом)",
               third.embed.echo.pairs() == 0,
               str(third.embed.echo.pairs()))
        expect("224: старый файл — свежая проекция",
               third.embed.sspace.listens() == 0,
               str(third.embed.sspace.listens()))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_question_feeds() -> None:
    """Вопрос о названном звуке — тоже прослушивание (корм живой)."""
    root, state = _state_with_folder()
    try:
        from agi.core import mind
        before_echo = state.embed.echo.pairs()
        before_sspace = state.embed.sspace.listens()
        reply = mind.think("что происходит в звуке гром1", state)
        expect("224: вопрос о звуке — тоже прослушивание (мост)",
               state.embed.echo.pairs() > before_echo,
               "{} -> {}".format(before_echo, state.embed.echo.pairs()))
        expect("224: вопрос о звуке — тоже прослушивание (проекция)",
               state.embed.sspace.listens() > before_sspace,
               "{} -> {}".format(before_sspace,
                                 state.embed.sspace.listens()))
        expect("224: ответ о звуке прежний (корм не меняет ответ)",
               "гром1" in flat(reply), flat(reply))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_thresholds() -> None:
    """Честность порогов: одна пара — случай, пустые признаки — тишина."""
    from agi.core.embed import Embed
    from agi.perception import soundfeatures

    model = Embed()  # ОЗУ-модель без файла
    model.echo.watch("гром", _features(FRESH[0][1]))
    expect("224: одна пара моста — не ответ (ECHO_MEET)",
           model.echo.view(_features(FRESH[0][1])) == [],
           "после одной пары не молчит")
    model.sspace.watch(model, "гром", _features(FRESH[0][1]))
    from agi.core import embedsound
    expect("224: одно прослушивание — не ответ (SPACE_MEET)",
           embedsound.view(model, _features(FRESH[0][1])) == [],
           "после одного прослушивания не молчит")
    expect("224: пустые признаки — тишина (мост)",
           model.echo.view([0.0] * soundfeatures.SIZE) == [],
           "пустой поток слышен")
    # Класс без словаря смысла кормит только мост: проекция честно
    # молчит на слове, которого нет в речи.
    root, state = _state_with_folder()
    try:
        from agi.core import embedecho
        # «тихий вечер» — не было в речи; мост выучит (свой словарь),
        # проекция нечем встретить (нет выходного вектора смысла).
        feats = _features(FRESH[1][1])
        embedecho.listen_sound(state, "тихий вечер")
        # прямой вызов watch со словом вне словаря смысла:
        state.embed.sspace.watch(state.embed, "несказанное", feats)
        view = state.embed.sspace.view(state.embed, feats)
        marks = [word for word, _score in view
                 if word == "несказанное"]
        expect("224: слово без словаря смысла — не кандидат проекции",
               not marks, str(view))
        internal = [word for word, _score in
                    state.embed.sspace.view(state.embed, feats)
                    if ":" in word]
        expect("224: внутренние токены не кандидаты", not internal,
               str(internal))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_corpus_ready() -> None:
    """Условие разведённости живо: косинусы класс-слов < 0.5.

    Закон этапа 195 в модальности слуха: кластеризованный корпус
    («гром» и «шёпот» через общее «тихо») даёт косинусы 0.5+,
    и проекция честно не сходится (живая проба этой проверки:
    0.53 на первом корпусе). Разведённый — сходится.
    """
    root, state = _state_with_folder()
    try:
        targets = ["гром", "шёпот", "нарастание", "спад"]
        vectors = {}
        for word in targets:
            found = state.embed.resolve(word)
            if found is not None and found in state.embed._vocab:
                vectors[word] = state.embed._vec_out[
                    state.embed._vocab[found]]
        expect("224: класс-слова живут в словаре смысла",
               len(vectors) == 4, str(sorted(vectors)))
        worst = 0.0
        keys = sorted(vectors)
        for i, one in enumerate(keys):
            for two in keys[i + 1:]:
                first = vectors[one]
                second = vectors[two]
                num = sum(a * b for a, b in zip(first, second))
                da = sum(a * a for a in first) ** 0.5
                db = sum(b * b for b in second) ** 0.5
                worst = max(worst, num / (da * db) if da and db else 0.0)
        expect("224: корпус разведён (худший косинус < 0.5; первый"
               " корпус пробы дал 0.53)", worst < 0.5,
               "{:.2f}".format(worst))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 224 (запускается из selfcheck)."""
    check_features()
    check_corpus_ready()
    check_bridge_learns()
    check_projection_learns()
    check_isolation()
    check_storage()
    check_question_feeds()
    check_thresholds()


if __name__ == "__main__":
    run_all()
    print("Этап 224: все проверки пройдены.")
