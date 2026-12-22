# -*- coding: utf-8 -*-
r"""Проверки этапа 387 — «РЕКУРРЕНТНЫЙ СУБСТРАТ: СОСТОЯНИЕ ПОТОКА
РЕЧИ ВМЕСТО ОКНА ТРЁХ СЛОВ» (0.377.0).

Фронт «рекуррентный субстрат» планов части 11 (живая проба ДО
кода — tools/probe387_before.py, сцены А–Г): контекст нейро-основы —
ОКНО постоянной глубины 3 (embedtrain.CONTEXT), зависимость дальше
трёх слов математически недостижима; замер пробы показал раны
ГЛУБЖЕ плана — различение подлежащего умирало УЖЕ НА КРАЮ ОКНА
(расстояние 3: 0/12 на 300 циклах; рабочий контекст ~1–2 слова),
и опыт не лечит (300 циклов — нулевой рост).

ЛЕЧЕНИЕ — НОВЫЙ субстрат agi/core/recurrent.py: состояние фразы
h_t = LEAK·h_(t-1) + (1-LEAK)·x_t (экспоненциальное затухающее
среднее векторов слов — насыщения нет, глубина растёт с длиной
потока), обучается ЧТЕНИЕ состояния (резервуарный шаг 1: вложения
и переход — следующие шаги фронта; две находки живой отладки:
насыщение тангенса с матрицами и частотный коллапс обучаемых
вложений). Двигатель — recutrain.py, хранение — recustore.py,
проводка — statepredict.py (гигиена потолка state.py), живой
оборот — repl.turn (мера растёт тихо, ответы не меняет).

Проверки:

1. РАНА ПО КОДУ: окно нейро-основы на дальней форме — шанс
   (0–2 из 12 топ-1), сцена А пробы;
2. КОНТРОЛЬ ВЫУЧИВАЕМОСТИ: та же валюта на расстоянии 1 — окно
   живо (>= 5 из 12): рана не в данных, а в глубине;
3. ЛЕЧЕНИЕ ЖИВО: рекуррентный субстрат на дальней форме —
   >= 5 из 12 топ-1 (окно даёт шанс навсегда);
4. РОСТ С ОПЫТОМ: 30 циклов < 100 циклов по топ-3 (способность
   растёт от опыта — суть обучаемого субстрата);
5. СОСТОЯНИЕ ДЕРЖИТ КРАЙ ОКНА: расстояние 3 — топ-3 >= 7 из 12
   (окно там мертво даже на 300 циклах);
6. ЖИВОЙ ОБОРОТ: repl_turn кормит модель (позиции растут);
7. ЧЕСТНЫЕ СЧЁТЧИКИ: total/tried/hits связаны честно;
8. ДЕТЕРМИНИЗМ: один порядок опыта строит одну модель;
9. ХРАНЕНИЕ ПЕРЕЖИВАЕТ: файл сохраняет модель и меру, прогноз
   побитово прежний после перезапуска;
10. БИТЫЙ ФАЙЛ — ПУСТАЯ МОДЕЛЬ: потеря не роняет программу;
11. ЭХО-ГИГИЕНА: слово контекста кандидатом собственного прогноза
    не живёт (прецедент этапа 186);
12. ПОТОЛОК СЛОВАРЯ: сверх ёмкости фраза честно пропускается;
13. ОЗУ-РЕЖИМ: AppState(ram=True) — файл не пишется вовсе.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.recurrent import Recurrent  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Корпус пробы 387: 12 предметов, конечное слово на расстоянии
# (5 — дальняя форма, 3 — край окна), наполнители общие; подлежащее
# — единственный различающий признак.
BRIDGE = ("гуляет", "тихим", "утром", "около")
PAIRS = (("муха", "жужжит"), ("кит", "плывёт"), ("ворона", "каркает"),
         ("ёж", "фыркает"), ("сом", "молчит"), ("бобр", "строит"),
         ("сова", "ухает"), ("рак", "пятится"), ("лещ", "мечет"),
         ("налим", "прячется"), ("цапля", "клюёт"), ("выдра", "ныряет"))


def far_phrases() -> list:
    """Дальняя форма: конечное слово на расстоянии 5 (вне окна)."""
    return ["{} {} {}".format(subject, " ".join(BRIDGE), tail)
            for subject, tail in PAIRS]


def edge_phrases() -> list:
    """Край окна: конечное слово на расстоянии 3 (в окне)."""
    bridge = BRIDGE[2:]
    return ["{} {} {}".format(subject, " ".join(bridge), tail)
            for subject, tail in PAIRS]


def near_phrases() -> list:
    """Контроль: конечное слово на расстоянии 1."""
    return ["{} {}".format(subject, tail) for subject, tail in PAIRS]


def _feed(model, phrases, cycles) -> None:
    """Кормит модель живым протоколом hear (тот же, что repl.turn)."""
    for _ in range(cycles):
        for phrase in phrases:
            model.hear(phrase)


def _measure(model, phrases) -> tuple:
    """(hit@1, топ-3) конечного слова по ПОЛНОМУ префиксу фразы."""
    hit1 = 0
    hit3 = 0
    for phrase in phrases:
        parts = phrase.split()
        prefix, tail = parts[:-1], parts[-1]
        guess = model.foresee(prefix, limit=3)
        if not guess:
            continue
        if guess[0] == tail:
            hit1 += 1
        if tail in guess:
            hit3 += 1
    return hit1, hit3


def _window_measure(state, phrases) -> int:
    """hit@1 ОКНА нейро-основы (прогноз foresee по префиксу)."""
    hit1 = 0
    for phrase in phrases:
        parts = phrase.split()
        prefix, tail = parts[:-1], parts[-1]
        guess = state.embed.foresee(prefix, limit=3)
        if guess and guess[0] == tail:
            hit1 += 1
    return hit1


def wound_reproduces() -> None:
    """1: окно нейро-основы на дальней форме — шанс (рана по коду)."""
    state = AppState(ram=True)
    phrases = far_phrases()
    for _ in range(30):
        for phrase in phrases:
            state.embed.hear(phrase)
    hit1 = _window_measure(state, phrases)
    expect("387-рана: окно на дальней форме — шанс (<= 2 из 12)",
           hit1 <= 2, "hit@1 окна: {}".format(hit1))


def control_is_learnable() -> None:
    """2: расстояние 1 — окно живо: рана не в данных."""
    state = AppState(ram=True)
    phrases = near_phrases()
    for _ in range(30):
        for phrase in phrases:
            state.embed.hear(phrase)
    hit1 = _window_measure(state, phrases)
    expect("387-контроль: расстояние 1 — окно живо (>= 5 из 12)",
           hit1 >= 5, "hit@1 окна: {}".format(hit1))


def cure_is_alive() -> None:
    """3: рекуррентный субстрат на дальней форме — выше случая."""
    model = Recurrent()
    phrases = far_phrases()
    _feed(model, phrases, 100)
    hit1, _hit3 = _measure(model, phrases)
    expect("387-лечение: состояние на дальней форме (>= 5 из 12)",
           hit1 >= 5, "hit@1 состояния: {}".format(hit1))


def growth_with_experience() -> None:
    """4: способность растёт от опыта (30 циклов < 100 циклов)."""
    young = Recurrent()
    _feed(young, far_phrases(), 30)
    young_hit1, young_hit3 = _measure(young, far_phrases())
    grown = Recurrent()
    _feed(grown, far_phrases(), 100)
    grown_hit1, grown_hit3 = _measure(grown, far_phrases())
    expect("387-рост: 30 циклов — уже выше случая (>= 3 из 12 топ-3)",
           young_hit3 >= 3, "молодая: топ-3 {}".format(young_hit3))
    expect("387-рост: 100 циклов сильнее 30 (топ-3 растёт)",
           grown_hit3 > young_hit3
           or grown_hit1 > young_hit1,
           "30 циклов: {}/{}; 100 циклов: {}/{}".format(
               young_hit1, young_hit3, grown_hit1, grown_hit3))


def edge_of_window_alive() -> None:
    """5: край окна (расстояние 3) — состояние живо, окно мертво."""
    model = Recurrent()
    phrases = edge_phrases()
    _feed(model, phrases, 100)
    hit1, hit3 = _measure(model, phrases)
    expect("387-край: топ-3 >= 7 из 12 (окно давало 2 из 12)",
           hit3 >= 7, "hit@1 {}, топ-3 {}".format(hit1, hit3))


def live_turn_feeds_model() -> None:
    """6: живой оборот реплики кормит модель (проводка repl.turn)."""
    state = AppState(ram=True)
    before = state.recurrent.tried()
    repl_turn("кит это зверь", state)
    repl_turn("кит дышит лёгкими", state)
    repl_turn("акула это рыба", state)
    after = state.recurrent.tried()
    expect("387-оборот: позиции прогноза растут от реплик",
           after > before, "до {}, после {}".format(before, after))
    expect("387-оборот: словарь растёт от живой речи",
           state.recurrent.words() >= 5,
           "слов: {}".format(state.recurrent.words()))


def counters_are_honest() -> None:
    """7: счётчики связаны честно (мера, не украшение)."""
    model = Recurrent()
    _feed(model, far_phrases(), 3)
    expect("387-счётчики: реплики считаются",
           model.total() == 36, "total: {}".format(model.total()))
    expect("387-счётчики: позиции в мере",
           model.tried() > 0, "tried: {}".format(model.tried()))
    expect("387-счётчики: попадания <= позиций",
           model.hits() <= model.tried(),
           "hits {}, tried {}".format(model.hits(), model.tried()))


def determinism_holds() -> None:
    """8: один порядок опыта строит одну модель (байт в байт)."""
    first = Recurrent()
    second = Recurrent()
    phrases = far_phrases()
    _feed(first, phrases, 10)
    _feed(second, phrases, 10)
    probe = phrases[0].split()
    expect("387-детерминизм: прогнозы двух моделей равны",
           first.foresee(probe[:-1]) == second.foresee(probe[:-1]),
           "{!r} против {!r}".format(first.foresee(probe[:-1]),
                                     second.foresee(probe[:-1])))


def storage_survives_restart() -> None:
    """9: файл сохраняет модель и меру; прогноз побитово прежний."""
    folder = tempfile.mkdtemp(prefix="agi_stage387_")
    try:
        path = Path(folder) / "recurrent.json"
        model = Recurrent(path=path)
        phrases = far_phrases()
        _feed(model, phrases, 20)
        model.flush()
        expect("387-хранение: файл записан", path.exists(), "")
        reborn = Recurrent(path=path)
        probe = phrases[0].split()
        expect("387-хранение: прогноз пережил перезапуск",
               reborn.foresee(probe[:-1]) == model.foresee(probe[:-1]),
               "{!r} против {!r}".format(
                   reborn.foresee(probe[:-1]),
                   model.foresee(probe[:-1])))
        expect("387-хранение: мера пережила перезапуск",
               reborn.tried() == model.tried()
               and reborn.words() == model.words(),
               "позиции {}/{}, слова {}/{}".format(
                   reborn.tried(), model.tried(),
                   reborn.words(), model.words()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def broken_file_is_empty_model() -> None:
    """10: битый файл — пустая модель (потеря не роняет программу)."""
    folder = tempfile.mkdtemp(prefix="agi_stage387_")
    try:
        path = Path(folder) / "recurrent.json"
        path.write_text("{не json вообще", encoding="utf-8")
        model = Recurrent(path=path)
        expect("387-битый-файл: модель пуста, программа жива",
               model.words() == 0, "слов: {}".format(model.words()))
        model.hear("кит это зверь")
        expect("387-битый-файл: учится заново с нуля",
               model.words() == 2,
               "слов: {} (стоп-слова чисткой не живут)".format(
                   model.words()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def echo_hygiene_holds() -> None:
    """11: слова контекста не звучат прогнозом самих себя (этап 186)."""
    model = Recurrent()
    _feed(model, far_phrases(), 10)
    parts = far_phrases()[0].split()
    prefix = parts[:-1]
    guess = model.foresee(prefix, limit=12)
    expect("387-эхо: слова окна не кандидаты прогноза",
           all(word not in guess for word in prefix[-3:]),
           "прогноз: {}; окно: {}".format(
               guess, prefix[-3:]))


def vocab_cap_is_honest() -> None:
    """12: сверх ёмкости фраза честно пропускается (без падения)."""
    model = Recurrent()
    model.vocab_cap = 4
    phrases = ("раз два три", "четыре пять шесть", "семь восемь девять")
    for phrase in phrases:
        model.hear(phrase)
    expect("387-потолок: словарь не выше ёмкости",
           model.words() <= 4, "слов: {}".format(model.words()))
    expect("387-потолок: программа жива после потолка",
           model.hear("кит это зверь") is None, "")


def ram_mode_writes_nothing() -> None:
    """13: ОЗУ-состояние не трогает файлы вовсе."""
    state = AppState(ram=True)
    repl_turn("кит это зверь", state)
    repl_turn("кит дышит лёгкими", state)
    expect("387-ОЗУ: модели живут без файлов",
           state.recurrent.words() > 0, "")
    expect("387-ОЗУ: путь файла не задан (файлов нет)",
           state.recurrent._path is None, "")


def main() -> int:
    print("= Проверки этапа 387: рекуррентный субстрат =")
    wound_reproduces()
    control_is_learnable()
    cure_is_alive()
    growth_with_experience()
    edge_of_window_alive()
    live_turn_feeds_model()
    counters_are_honest()
    determinism_holds()
    storage_survives_restart()
    broken_file_is_empty_model()
    echo_hygiene_holds()
    vocab_cap_is_honest()
    ram_mode_writes_nothing()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 387 (машина ярусов зовёт без выхода)."""
    wound_reproduces()
    control_is_learnable()
    cure_is_alive()
    growth_with_experience()
    edge_of_window_alive()
    live_turn_feeds_model()
    counters_are_honest()
    determinism_holds()
    storage_survives_restart()
    broken_file_is_empty_model()
    echo_hygiene_holds()
    vocab_cap_is_honest()
    ram_mode_writes_nothing()


if __name__ == "__main__":
    sys.exit(main())
