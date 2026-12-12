# -*- coding: utf-8 -*-
"""Проверки этапа 186 (глубокие контексты и фразовые пары нейро-основы).

Шаг 6б столпа «Обучаемая основа» (Глобальные планы, уровень 10):
единственный ученик порядка речи (этап 185) был слеп к структуре
длиннее ПАРЫ слов — контекст пары обучения держали два слова.
Этап 186 углубляет окно до ТРЁХ: контекст пары видит подлежащее
и сказуемое вместе, межфразовые переходы («фразовые пары») тянутся
на три слова назад. Два честных попутных исправления, найденные
живыми пробами глубины 3:

- ЦЕЛЬ исключена из собственного контекста (правило центра word2vec):
  самопара тянула бы выходной вектор слова к его же входному и
  позволяла «предсказывать» слово, только что виденное в контексте —
  вырожденное попадание, гасившее удивление любопытства;
- порог встреч MEANING_MEET пересчитан 6 -> 9: на глубине 3 каждое
  слово участвует контекстом в полтора раза больше пар, и прежние
  6 событий набирались уже двумя фразами («тюлень» двух реплик
  выдавал соседей — смысл из двух встреч не закономерность);
  9 событий — как раньше, «около трёх фраз опыта».

Что проверяется (живыми пробами по коду):

1. ГЛУБОКАЯ ПАРА: слово в трёх позициях до цели связано с ней
   (follows), и пара через ГРАНИЦУ фраз (фразовая пара глубины 3:
   хвост прошлой фразы -> первое слово новой) живёт в модели;
   на глубине 2 такой пары быть не может (проба паритета:
   embedtrain.CONTEXT подменяется и ВОССТАНАВЛИВАЕТСЯ);
2. ВЫБОР ГЛУБИНЫ ЧЕСТЕН: одинаковые модели глубины 2/3/4 на одном
   фиксированном корпусе — доля попаданий прогноза у тройки ВЫШЕ,
   чем у двойки (эксперимент выбора этапа воспроизводим проверкой;
   глубина 4 разжижает среднее — отвергнута тем же экспериментом);
3. САМОПАРЫ НЕТ: слово на расстоянии CONTEXT от себя не становится
   своей парой (follows без петель) — «предсказать себя» нельзя;
4. ПОРОГ ВСТРЕЧ ЧЕСТЕН: слово двух фраз — «смысла ещё мало»
   (соседей нет), слово многих фраз — соседи есть;
5. ДЕТЕРМИНИЗМ: одна и та же речь строит одну модель (соседи
   и счётчики двух прогонов равны);
6. ПЕРЕЗАПУСК: глубокие пары и счётчики переживают save/load;
7. КОНСОЛИДАЦИЯ: журнал 1000 фраз учится при старте в честном
   лимите времени (замер печатается; щедрый потолок — медленные
   машины CI);
8. ЖИВАЯ ПРОГРАММА: настоящий запуск — глубокие контексты учатся
   в диалоге, «нейро-предсказание» виден в статусе.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil
import time

from checklib import expect, isolated_data_dir

# Фразовая пара глубины 3: «долго» — третье с конца слово фразы А,
# «утром» — первое слово фразы Б; на глубине 2 «долго» не дотягивается
# до границы фразы (контекст пары для «утром» — только [пили, чай]).
PAIR_FIRST = "вечером мы долго пили чай"
PAIR_SECOND = "утром была роса"

# Корпус выбора глубины (сокращённая живая речь: повторы порядка,
# межфразовые переходы, две темы в перекрывающихся контекстах).
DEPTH_CORPUS = (
    "привет я рад тебя видеть",
    "как твои дела сегодня",
    "мои дела хорошо спасибо",
    "я каждый день гуляю у моря",
    "море сегодня спокойное и тёплое",
    "дельфин умное животное живёт в океане",
    "дельфин плавает быстро и играет волнами",
    "акула хищная рыба живёт в океане",
    "акула плавает быстро и охотится в темноте",
    "кит огромное животное живёт в океане",
    "кит плавает медленно и поёт песни",
    "москва большой город столица россии",
    "париж большой город столица франции",
    "берлин большой город столица германии",
    "лондон большой город столица англии",
    "я люблю гулять по городу вечером",
    "город вечером светится огнями",
    "река течёт спокойно через город",
    "я видел дельфина в море",
    "дельфин прыгал над волнами",
    "я видел акулу в океане",
    "акула плыла в глубине воды",
    "море спокойное сегодня",
    "город большой и шумный",
    "я рад тебя видеть снова",
    "как твои дела снова",
    "опять мы говорим про море",
    "опять мы говорим про город",
    "дельфин плавает быстро",
    "акула плавает быстро",
    "москва столица россии",
    "париж столица франции",
    "реки текут к морю",
    "море соединяется с океаном",
    "я гуляю у моря каждый день",
    "я гуляю по городу каждый вечер",
    "зимой море холодное",
    "летом море тёплое",
    "город зимой снежный",
    "город летом зелёный",
    "пока мой друг до встречи",
    "до встречи в городе у моря",
)


def _fresh_model():
    """Свежая модель в ОЗУ (файлов нет — проверки не трогают данные)."""
    from agi.core.embed import Embed

    return Embed()


def _with_depth(depth, action):
    """Запускает действие с подменённой глубиной контекста.

    До этапа 239 глубина была константой модуля двигателя; теперь
    глубина — ДАННЫЕ модели (model.context, embedsize.defaults),
    и подмена обязана писать атрибут МОДЕЛИ. Проба заворачивает
    _fresh_model() и восстанавливает глубину после (изоляция
    проверок: чужая глубина не протекает в остальные пробы);
    константа модуля синхронизируется для старых читателей
    (двух мест правки нет — глубина одна, у модели).
    """
    from agi.core import embedsize, embedtrain

    saved = embedtrain.CONTEXT
    embedsize.START_CONTEXT = depth
    embedtrain.CONTEXT = depth
    try:
        return action()
    finally:
        embedsize.START_CONTEXT = saved
        embedtrain.CONTEXT = saved


def _hits_share(model) -> float:
    """Доля попаданий прогноза (0.0, если прогнозов не было)."""
    return model.hits() / model.tried() if model.tried() else 0.0


def check_deep_pair() -> None:
    """Глубокая пара (расстояние 3) живёт в модели; на двойке её нет."""
    from agi.core import embedtrain

    def probe():
        model = _fresh_model()
        model.hear(PAIR_FIRST)
        model.hear(PAIR_SECOND)
        return model

    deep = _with_depth(3, probe)
    follows_deep = deep._follows.get("долго", {})
    expect(
        "глубина: пара на расстоянии 3 живёт (фразовая через границу)",
        follows_deep.get("утром", 0) >= 1,
        str(follows_deep))
    shallow = _with_depth(2, probe)
    follows_shallow = shallow._follows.get("долго", {})
    expect(
        "глубина: на двойке той же пары нет (окно не дотягивается)",
        "утром" not in follows_shallow,
        str(follows_shallow))
    # Глубина после проб осталась прежней (изоляция проверок).
    expect(
        "глубина: подмена глубины не протекает в остальные проверки",
        embedtrain.CONTEXT == 3,
        str(embedtrain.CONTEXT))


def check_depth_choice() -> None:
    """Эксперимент выбора глубины: тройка сильнее двойки на одном корпусе."""
    def probe():
        model = _fresh_model()
        for phrase in DEPTH_CORPUS:
            model.hear(phrase)
        return _hits_share(model), model.tried(), model.hits()

    deep_share, deep_tried, deep_hits = _with_depth(3, probe)
    shallow_share, shallow_tried, shallow_hits = _with_depth(2, probe)
    expect(
        "глубина: выбор честен — тройка сильнее двойки",
        deep_share > shallow_share,
        "глубина 3: {}/{} ({}), глубина 2: {}/{} ({})".format(
            deep_hits, deep_tried, round(deep_share, 3),
            shallow_hits, shallow_tried, round(shallow_share, 3)))


def check_no_self_pair() -> None:
    """Самопары нет: цель исключена из собственного контекста."""
    model = _fresh_model()
    model.hear("флейта играет музыку")
    model.hear("флейта играет ноты")
    own = model._follows.get("флейта", {})
    expect(
        "глубина: слово не следует за собой (петли в follows нет)",
        "флейта" not in own,
        str(own))


def check_meet_threshold() -> None:
    """Порог встреч на новой глубине: две фразы — мало, много — достаточно."""
    model = _fresh_model()
    for phrase in ("дельфин плавает в море", "акула плавает в море") * 6:
        model.hear(phrase)
    model.hear("тюлень ныряет глубоко")
    model.hear("тюлень ныряет быстро")
    expect(
        "глубина: слово двух фраз — смысла ещё мало (порог честен)",
        model.neighbors("тюлень") is None,
        "встреч: {}".format(model.seen("тюлень")))
    expect(
        "глубина: слово многих фраз — соседи есть",
        model.neighbors("дельфин") is not None,
        "встреч: {}".format(model.seen("дельфин")))


def check_determinism() -> None:
    """Одна речь — одна модель (соседи и счётчики равны)."""
    one = _fresh_model()
    two = _fresh_model()
    for model in (one, two):
        for phrase in DEPTH_CORPUS:
            model.hear(phrase)
    expect(
        "глубина: детерминизм — одна учеба, одна модель",
        one.neighbors("дельфин") == two.neighbors("дельфин")
        and (one.tried(), one.hits()) == (two.tried(), two.hits()),
        "{} против {}".format(one.neighbors("дельфин"),
                              two.neighbors("дельфин")))


def check_persistence() -> None:
    """Перезапуск: глубокие пары и счётчики переживают save/load."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        state.embed.hear(PAIR_FIRST)
        state.embed.hear(PAIR_SECOND)
        follows_before = state.embed._follows.get("долго", {})
        counters_before = (state.embed.total(), state.embed.tried(),
                           state.embed.hits())
        state.embed.flush()
        del state
        restarted = AppState()
        follows_after = restarted.embed._follows.get("долго", {})
        counters_after = (restarted.embed.total(),
                          restarted.embed.tried(),
                          restarted.embed.hits())
        expect(
            "глубина: перезапуск — фразовая пара пережила рестарт",
            follows_after.get("утром", 0) >= 1,
            str(follows_after))
        expect(
            "глубина: перезапуск — счётчики пережили рестарт",
            counters_before == counters_after,
            "{} против {}".format(counters_before, counters_after))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_consolidation_time() -> None:
    """Консолидация журнала 1000 фраз — время в честном лимите."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        state.journal.start_session()
        phrase = "слово0 слово1 слово2 слово3 слово4 слово5"
        for _ in range(1000):
            state.journal.write_user(phrase)
        del state
        restarted = AppState()
        start = time.perf_counter()
        restarted.embed.learn_history(restarted.journal)
        elapsed = time.perf_counter() - start
        # Щедрый потолок (медленные машины CI): замер этой машины
        # печатается рядом; регресс ловится трендом запуска (perftrend).
        expect(
            "глубина: консолидация 1000 фраз в лимите времени",
            elapsed < 5.0,
            "{:.2f} с (потолок 5.0 с)".format(elapsed))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_live_program() -> None:
    """Живой запуск: глубокие контексты учатся, мера видна в статусе."""
    from checklib import run_program

    data = isolated_data_dir()
    try:
        speech = "".join(phrase + "\n" for phrase in (
            PAIR_FIRST, PAIR_SECOND) * 3)
        output = run_program(speech + "статус\nвыход\n").stdout
        expect(
            "глубина: живой запуск — мера предсказания видна",
            "нейро-предсказание" in output
            and "предсказал заранее" in output,
            output[-200:])
        second = run_program("статус\nвыход\n").stdout
        expect(
            "глубина: живой перезапуск — модель пережила рестарт",
            "нейро-предсказание" in second,
            second[-200:])
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 186 — одной строкой для tools/selfcheck.py."""
    check_deep_pair()
    check_depth_choice()
    check_no_self_pair()
    check_meet_threshold()
    check_determinism()
    check_persistence()
    check_consolidation_time()
    check_live_program()


if __name__ == "__main__":
    run_all()
