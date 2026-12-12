#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Живая проба ДО правки (этап 240, ревизия 44): ЧЕМ заперта геометрия.

Проба этапа 239 измерила СИМПТОМ: на словаре 1000 нормы векторов
0.04–0.26, ворота MIN_NORM=0.25 проходит 1 слово из 1000 — но
НЕ измерила причину. Кандидаты причины (план шага 2 столпа
«Ёмкость субстрата», docs/части/Глобальные_планы_8.md):
  (а) масштаб негативов привязан к СЛОВАМЮ, а не к ПАРАМ на слово;
  (б) шаг не нормирован на норму вектора;
  (в) расписание шага едино для частых и редких слов.

Эта проба разбирает симптом по слоям на ТОМ ЖЕ материале, что проба
239 (токены «а<i>в<n>», 40 тем по 25 слов, 1920 реплик), и меряет:

1. НОРМЫ ВХОДНЫХ vs ВЫХОДНЫХ векторов — где живёт дефицит нормы.
2. НОРМА как функция ЧИСЛА ПАР НА СЛОВО (вход и выход): если норма
   растёт с парами равномерно — дефицит это расписание (в), если
   входная норма срезана при любых парах — шаг (б) или негативы (а).
3. ПОПЫТКИ НА СЛОВО: сколько шагов получила каждая роль слова —
   целью (позитивный пример) и контекстом (доля шага).
4. СИЛА ПАРАЗИТНОГО ОТТАЛКИВАНИЯ: сколько раз слово вытягивалось
   негативом чужой пары (частота негативов против частоты целей).
5. ДИНАМИКА: норма одного слова по мере корпуса (где выходит
   на плато, либо сжимается).

Выходной код 0 всегда: проба — измерение, не экзамен.
Запуск: python tools/probe240_cause.py
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.embed import Embed  # noqa: E402


def _phrase(rng: random.Random, theme: list) -> str:
    """Реплика темы: 4–6 слов темы, живой порядок (как проба 239)."""
    size = rng.randint(4, 6)
    return " ".join(rng.sample(theme, min(size, len(theme))))


def _norm(row: list) -> float:
    return math.sqrt(sum(value * value for value in row))


def main() -> int:
    rng = random.Random(240)
    model = Embed()
    lang = [["а{}в{}".format(i, n) for n in range(25)]
            for i in range(40)]

    # ---- динамика одного слова: нормы по ходу корпуса ----
    probe_word = "а0в0"
    checkpoints = (120, 480, 960, 1920)
    seen = set()
    dynamics = []
    for k in range(1, 1921):
        model.hear(_phrase(rng, lang[(k // 20) % 40]))
        if k in checkpoints:
            index = model._vocab.get(probe_word, -1)
            if index >= 0:
                dynamics.append((
                    k,
                    _norm(model._vec_in[index]),
                    _norm(model._vec_out[index])))
            # считаем пары на слово в индексе продолжений
            pairs_total = sum(len(row) for row in model._follows.values())
            seen.add(k)

    print("== ДИНАМИКА слова «{}» (нормы по ходу корпуса) ==".format(
        probe_word))
    print("реплик | норма ВХОДА | норма ВЫХОДА")
    for point, norm_in, norm_out in dynamics:
        print("{:>6} | {:>10.3f} | {:>12.3f}".format(
            point, norm_in, norm_out))

    # ---- слои симптома на финальной модели ----
    vocab_size = len(model._words)
    norms_in = [(_norm(row), word)
                for word, row in zip(model._words, model._vec_in)]
    norms_out = [(_norm(row), word)
                 for word, row in zip(model._words, model._vec_out)]
    norms_in.sort()
    norms_out.sort()
    print("\n== СЛОИ СИМПТОМА (словарь {}) ==".format(vocab_size))
    print("входные:  min {:.3f} медиана {:.3f} max {:.3f}".format(
        norms_in[0][0],
        norms_in[vocab_size // 2][0], norms_in[-1][0]))
    print("выходные: min {:.3f} медиана {:.3f} max {:.3f}".format(
        norms_out[0][0],
        norms_out[vocab_size // 2][0], norms_out[-1][0]))

    # ---- норма как функция числа пар индекса (роль КОНТЕКСТА) ----
    print("\n== НОРМА ВХОДА от пар индекса (слово как контекст) ==")
    buckets = {}
    for word in model._words:
        pairs = len(model._follows.get(word, {}))
        index = model._vocab[word]
        buckets.setdefault(pairs, []).append(_norm(model._vec_in[index]))
    for pairs in sorted(buckets)[:12]:
        rows = buckets[pairs]
        print("пар {:>3}: слов {:>3}, средняя норма {:.3f}".format(
            pairs, len(rows), sum(rows) / len(rows)))

    # ---- норма ВЫХОДА от числа целей (слово как ЦЕЛЬ) ----
    print("\n== НОРМА ВЫХОДА от встреч как цели ==")
    target_meets = {}
    for word in model._words:
        meets = sum(row.get(word, 0) for row in model._follows.values())
        target_meets[word] = meets
    buckets_out = {}
    for word in model._words:
        meets = target_meets[word]
        index = model._vocab[word]
        buckets_out.setdefault(meets, []).append(
            _norm(model._vec_out[index]))
    keys = sorted(buckets_out)[:12]
    for meets in keys:
        rows = buckets_out[meets]
        print("целей {:>3}: слов {:>3}, средняя норма {:.3f}".format(
            meets, len(rows), sum(rows) / len(rows)))

    # ---- сила паразитного отталкивания ----
    # Каждая пара делает neg=12 отталкиваний случайных слов. Считаем,
    # сколько отталкиваний в среднем пришлось на слово (по словарю
    # публичных слов), против сколько притяжений как цель.
    public_pairs = model._trainer.pairs
    negatives_used = 0
    # пересчёт по фактическому правилу ревизии 33: neg = min(12, сл/25)
    for size in range(1, vocab_size + 1):
        pass  # словарь рос по-разному; грубая оценка: финальное правило
    neg_final = max(1, min(12, vocab_size // 25))
    print("\n== ПАРАЗИТНОЕ ДАВЛЕНИЕ (грубая оценка) ==")
    print("публичных пар обучения: {}".format(public_pairs))
    print("негативов на пару (финальное правило): {}".format(neg_final))
    print("средний масштаб шага (LR_START с затуханием на парах): "
          "{:.4f}".format(0.06 / (1.0 + 0.0005 * public_pairs)))
    print("итог: на слово приходится ~{:.0f} отталкиваний и "
          "~{:.1f} притяжений".format(
              public_pairs * neg_final / vocab_size,
              2 * public_pairs / vocab_size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
