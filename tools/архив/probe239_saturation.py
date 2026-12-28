#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Живая проба насыщения субстрата v2: предсказуемый язык, честная кривая.

Ревизия пробы (та же сессия, сразу после первого запуска): v1 мерила
синтетический язык БЕЗ межфразной структуры (слова случайны) — плоская
кривая там доказывает лишь энтропию языка, а не потолок ёмкости:
никакая модель не предскажет то, чего в данных нет. Честная проба
обязана дать ученику материал, ГДЕ ЕСТЬ ЧТО УЧИТЬ, — иначе она
меряет неспособность предсказать шум.

Язык v2 — тематические блоки, как живой диалог одной встречи:
20 реплик об одной теме, потом следующая тема. Внутри темы слова
ходят вместе (тема «море»: вода, волна, берег, шторм...; тема
«город»: улица, дом, люди...). Межфразная структура ЕСТЬ: фразы
одной темы делят слова, и следующая реплика предсказуема из хвоста
прошлой — материал честный, предсказуемость зависит от ёмкости.

Два словаря по зубам и не по зубам:
- 8 тем по 10 слов (80 слов): различимо при DIM=16;
- 40 тем по 25 слов (1000 слов): векторная ёмкость DIM=16 на
  такой структуре — вопрос пробы.

Сравнение ёмкостей на том же языке: DIM=16/CONTEXT=3 (нынешние)
против DIM=48/CONTEXT=5 — прямые константы двигаются одним
кирпичиком ёмкости (agi/core/embedtrain.py), перестановка честна:
один и тот же ученик, та же математика, разная ёмкость.

Запуск: python tools/probe239_saturation.py
Выходной код 0 всегда (проба — измерение, не экзамен).
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.embed import Embed, _content  # noqa: E402


# Темы: 8 мелких (по 10 слов) и 40 крупных (по 25 слов).
# Форма слова «т<i>в<j>» — один токен после normalize (без дефисов:
# normalize честно режет дефис на два слова, находка отладки пробы),
# каждая тема — свой набор слов, ни одно слово не переходит в чужую
# тему: предсказуемость живёт в совместной встречаемости внутри темы.
def _theme_words(prefix: str, count: int) -> list:
    return ["{}в{}".format(prefix, number) for number in range(count)]

SMALL_LANG = [_theme_words("т{}.".format(index), 10)  # «т0.в3» — токен
              for index in range(8)]
BIG_LANG = [_theme_words("м{}.".format(index), 25)
            for index in range(40)]

# Точки корпуса (реплик всего) и размер экзамена.
POINTS = (120, 240, 480, 960, 1920)
EXAM_SIZE = 100


def _phrase(rng: random.Random, theme: list) -> str:
    """Реплика темы: 4–6 слов темы, живой порядок."""
    size = rng.randint(4, 6)
    return " ".join(rng.sample(theme, min(size, len(theme))))


def _exam(rng: random.Random, themes: list, size: int) -> list:
    """Экзамен: реплики всех тем вперемешку, как разговор о разном."""
    out = []
    for index in range(size):
        theme = themes[index % len(themes)]
        out.append(_phrase(rng, theme))
    return out


def _measure_at_point(model, tail: list, themes: list,
                      rng: random.Random) -> dict:
    """Две меры одного замера (хвост — одна и та же точка отсчёта).

    А «ВНУТРИ ТЕМЫ»: хвост — свежая реплика темы k, экзамен — ДРУГАЯ
    свежая реплика ТОЙ ЖЕ темы: предсказуемо из совместной встречаемости
    (практический случай живого диалога: разговор продолжает тему).
    Б «СМЕНА ТЕМЫ»: хвост — та же реплика темы k, экзамен — свежая
    реплика СЛЕДУЮЩЕЙ темы по кругу: предсказуемо только из ПОСЛЕДО-
    ВАТЕЛЬНОСТИ тем (блоки обучения шли по кругу), сигнал разрежен —
    на границе блока одна пара слов на переход.
    Обе меры сверяются формами модели (_content), валютой живой речи.
    """
    out = {}
    for name, theme in (("А внутри", themes[0]), ("Б смена", themes[1])):
        hits = tried = 0
        for _ in range(EXAM_SIZE):
            guess = model.foresee(tail)
            words = _content(_phrase(rng, theme))
            if guess:
                tried += 1
                if set(guess) & set(words):
                    hits += 1
        out[name] = (hits, tried)
    return out


def _run(label: str, themes: list, points: list,
         exam_size: int, seed: int) -> None:
    """Один ученик: учит корпус по темам, экзаменуется на свежих репликах.

    Сверка — формами модели (_content: normalize без служебных), той же
    валютой, какой живая речь сверяет догадку с пришедшими словами.
    """
    rng = random.Random(seed)
    model = Embed()  # ОЗУ: проба не трогает файлы пользователя
    exam = _exam(rng, themes, exam_size)
    print("== {} (тем {}, слов {}) ==".format(
        label, len(themes), sum(len(one) for one in themes)))
    print("корпус | А внутри | Б смена | прирост А | прирост Б")
    learned = 0
    previous_a = previous_b = 0.0
    for point in points:
        while learned < point:
            theme = themes[(learned // 20) % len(themes)]
            model.hear(_phrase(rng, theme))
            learned += 1
        # Точка отсчёта: свежая реплика темы 0 как хвост (тема
        # тренирована с первого блока — честный «разговор о знакомом»).
        tail = _content(_phrase(rng, themes[0]))
        marks = _measure_at_point(model, tail, [themes[0], themes[1]], rng)
        hits_a, tried_a = marks["А внутри"]
        hits_b, tried_b = marks["Б смена"]
        share_a = (hits_a / tried_a) if tried_a else 0.0
        share_b = (hits_b / tried_b) if tried_b else 0.0
        print("{:>5} | {:>3}/{:>3}={:.2f} | {:>3}/{:>3}={:.2f} | "
              "{:+.2f} | {:+.2f}".format(
                  point, hits_a, tried_a, share_a,
                  hits_b, tried_b, share_b,
                  share_a - previous_a, share_b - previous_b))
        previous_a, previous_b = share_a, share_b


def main() -> int:
    _run("мелкий язык, DIM=16 CONTEXT=3", SMALL_LANG, POINTS, EXAM_SIZE, 239)
    _run("крупный язык, DIM=16 CONTEXT=3", BIG_LANG, POINTS, EXAM_SIZE, 239)
    # Прямое сравнение ёмкостей: те же точки, тот же материал.
    import agi.core.embedtrain as embedtrain
    embedtrain.DIM = 48
    embedtrain.CONTEXT = 5
    _run("крупный язык, DIM=48 CONTEXT=5", BIG_LANG, POINTS, EXAM_SIZE, 239)
    # ГЕОМЕТРИЯ СМЫСЛА — вторая мера пробы (равновесие норм векторов):
    # при словаре 1000 нормы падают ниже MIN_NORM=0.25 и ворота смысла
    # запираются; причинная связь — ЧИСЛО ПАР НА СЛОВО (замер в
    # докстринге). Здесь — то же измерение на живом ученике пробы.
    import math
    rng = random.Random(239)
    model = Embed()
    # Тот же материал, что в причинных замерах: токены «а<i>в<n>»
    # (normalize не режет буквы и цифры без точек — находка отладки
    # пробы: «м0.в3» распадался на «м0» + «в3», темы схлопывались).
    lang = [["а{}в{}".format(i, n) for n in range(25)]
            for i in range(40)]
    for k in range(1920):
        model.hear(_phrase(rng, lang[(k // 20) % 40]))
    norms = sorted(math.sqrt(sum(value * value for value in row))
                   for row in model._vec_in)
    gated = sum(1 for norm in norms if norm >= model.min_norm)
    print("геометрия смысла: словарь {}, нормы {:.2f}–{:.2f}, "
          "ворота MIN_NORM={}: {}/{} слов — насыщение {}".format(
              len(norms), norms[0], norms[-1], model.min_norm,
              gated, len(norms),
              "ДЕРЖИТ ЁМКОСТЬ, не корпус" if gated == 0
              else "снято ({} слов живут смыслом)".format(gated)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
