# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 389 ДО КОДА — «ЧАСТОТНЫЙ КОЛЛАПС ОБУЧАЕМЫХ ВЛОЖЕНИЙ»
(шаг 2 задачи «рекуррентный субстрат» — Наработки/ЗАДАЧА_
рекуррентный_субстрат.md; фронт планов части 11).

КОНТЕКСТ ПО КОДУ И ЗАМЕРУ. Шаг 1 (этап 387) заморозил вложения
слов субстрата резервуаром: случайные проекции НЕ УЧАТСЯ, обучается
только чтение состояния (выход). Находка живой отладки того же
шага: обучаемые вложения на повторяющемся корпусе КОЛЛАПСИРУЮТ
к общему направлению — общие слова корпуса тянут векторы в одну
сторону в разы чаще предметных; след предмета растворялся
(косинус ЧУЖОГО предмета с состоянием 0.389 против СВОЕГО
−0.004 — вектор предмета утратил собственное направление).

ЗАЧЕМ ШАГ. Резервуар держит дальнюю форму на удаче случайных
проекций: обучение вложений обязано вести СВОЙ предмет к своему
признаку (градиент течёт через состояние во входной вектор —
BPTT сквозь утечку), но без защиты геометрия хрупка (рана 387).

ЗАМЕР ПРОБЫ (материал для этапа 389; живой эксперимент пробы —
свой двигатель Bptt поверх модели этапа 388, чистый замер
foresee — правило пробы 388: замер не кормит модель):

- СЦЕНА А: база — резервуар (живой код, замороженные вложения),
  300 циклов: потолок шага 1 (hit@1 8/12, зазор косинусов
  «свой − чужой» +0.33);
- СЦЕНА Б: НАИВНОЕ BPTT в рабочем режиме (скорость входа 0.05,
  300 циклов): коллапс НЕ воспроизводится — 12/12, зазор +0.50.
  Честная находка: СОФТМАКС ПО НАСТОЯЩИМ КАНДИДАТАМ (этап 388),
  сняв пороговую часть раны, снял и частотный драйвер — позиции
  общих слов с предсказуемыми продолжениями НАСЫЩАЮТСЯ (доля
  цели -> 1, градиент -> 0), тянутся только живые конкуренты;
- СЦЕНА В: НАИВНОЕ BPTT в ПРЕДЕЛЬНОМ режиме (скорость 2.0,
  1000 циклов): рана жива — способность падает 12/12 -> 6/12,
  зазор проседает (+0.41): без защиты вложение рушится от
  крупного шага (хрупкость, а не частота);
- СЦЕНА Г: ЯКОРЬ в предельном режиме (пружина 0.02 к стартовому
  вектору): 12/12, зазор +0.97, межпредметный косинус 0.14 —
  защита держит и способность, и геометрию;
- СЦЕНА Д: ЯКОРЬ в рабочем режиме (скорость 0.1, пружина 0.005):
  30 циклов — 4/12 (рост честно с нуля), 100 циклов — 8/12
  (резервуар давал 5/12), 300 циклов — 12/12 (резервуар 8/12),
  зазор +0.66 — вложения УЧАТСЯ нести свой предмет, якорь не
  душит дрейф.

МЕРА (две половины, обе обязательны):

1. ПРИГОДНОСТЬ: hit@1 и топ-3 конечного слова из состояния
   полного префикса (12 фраз дальнего вида, расстояние 5),
   чистый foresee;
2. ГЕОМЕТРИЯ: зазор косинусов = средний cos(состояние, вложение
   СВОЕГО предмета) − средний по ЧУЖИМ предметам; межпредметный
   косинус = средняя пара |cos| вложений разных предметов
   (здоровая изотропия ~0, коллапс ~1).

ВЫВОД ПРОБЫ (материал для этапа 389): лечение — обучаемые
вложения (BPTT сквозь утечку) + ЯКОРЬ-пружина к стартовому
вектору; рабочая скорость входа 0.1 (как старт выхода), пружина
0.005 (не душит полезный дрейф, держит предельный режим). Якорь
стартового вектора вычисляется ДЕТЕРМИНЕННО из слова (без
хранения: новый сеется якорем, старый подтягивается к своему),
переживает перезапуск без смены формата файла.

Запуск: python tools/probe389_before.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import recutrain  # noqa: E402
from agi.core.recurrent import Recurrent  # noqa: E402
from probe387_before import PAIRS, far_phrases  # noqa: E402

# Скорость обучения ВХОДНЫХ векторов в рабочем режиме пробы.
IN_LR = 0.1
# Пружина якоря в рабочем режиме пробы (доля возврата за шаг).
ANCHOR = 0.005
# Циклы кормления (валюта проб 387/388).
CYCLES = 300


def _cos(one, two) -> float:
    """Косинус двух векторов (мера геометрии — по направлению)."""
    dot = sum(a * b for a, b in zip(one, two))
    norm = math.sqrt(sum(a * a for a in one)) \
        * math.sqrt(sum(b * b for b in two))
    return dot / norm if norm else 0.0


class Bptt(recutrain.Trainer):
    """Двигатель пробы: learn с градиентом ВЛОЖЕНИЙ сквозь утечку.

    Дублирует математику выхода этапа 388 (софтмакс по настоящим
    кандидатам) и ДОБАВЛЯЕТ BPTT во входные векторы: вклад слова k
    в состояние позиции i весит (1-LEAK)·LEAK^(i-1-k) — градиент
    позиции течёт в каждое слово фразы. Защита — параметры
    конструктора: anchor — пружина к стартовому вектору слова
    (снимок при первом обновлении), in_lr — скорость входа.
    """

    def __init__(self, in_lr: float = IN_LR,
                 anchor: float = ANCHOR) -> None:
        super().__init__()
        self._in_lr = in_lr
        self._anchor_k = anchor
        self._anchors: dict = {}

    def learn(self, model, words, h0=None, prev_word=None) -> None:
        """Позиции фразы: выход — как в 388, вход — BPTT-градиент."""
        if not words:
            return
        states = self.states(model, words, h0)
        start = 0 if h0 is not None else 1
        carry_tail = model._carry_words[-model.cand_window:] \
            if model._carry_words else []
        grads: dict = {}
        for i in range(start, len(words)):
            if i > 0 and words[i] == words[i - 1]:
                continue
            if i == 0 and prev_word is not None \
                    and words[0] == prev_word:
                continue
            context = (words[max(0, i - model.cand_window):i]
                       if i > 0 else carry_tail)
            h = h0 if i == 0 else states[i - 1]
            self._position(model, h, words[i], context, words, i,
                           grads)
        self._apply_inputs(model, grads)

    def _position(self, model, h, target, context, words, i,
                  grads) -> None:
        """Один шаг: softmax по конкурентам (выход — как 388),
        градиент состояния копится во входные слова (BPTT)."""
        if target not in model._vocab:
            return
        rivals = recutrain.candidates(model, context, target)
        if len(rivals) < 2:
            return
        rate = recutrain.LR_START / (1.0 + recutrain.LR_DECAY
                                      * self.pairs)
        self.pairs += 1
        rows = [model._e_out[model._vocab[word]] for word in rivals]
        scores = [sum(one * two for one, two in zip(h, row))
                  for row in rows]
        top = max(scores)
        exps = [math.exp(value - top) for value in scores]
        total = sum(exps)
        target_at = rivals.index(target)
        # Градиент по состоянию: сумма долей·выходных строк
        # (считается по строкам ДО их шага — честный градиент).
        g_h = [0.0] * model.dim
        for index, row in enumerate(rows):
            share = exps[index] / total \
                - (1.0 if index == target_at else 0.0)
            if share != 0.0:
                for j in range(model.dim):
                    g_h[j] += share * row[j]
        for index, row in enumerate(rows):
            share = exps[index] / total \
                - (1.0 if index == target_at else 0.0)
            if share == 0.0:
                continue
            scaled = rate * share
            for j in range(model.dim):
                row[j] -= scaled * h[j]
        # BPTT сквозь утечку: вклад слова k в h_(i-1) затухает
        # (1-LEAK)·LEAK^(i-1-k); позиция i выше нуля — окно слов.
        fresh = 1.0 - model.leak
        for k in range(i):
            weight = fresh * (model.leak ** (i - 1 - k))
            word = words[k]
            bucket = grads.setdefault(word, [0.0] * model.dim)
            for j in range(model.dim):
                bucket[j] += weight * g_h[j]

    def _apply_inputs(self, model, grads) -> None:
        """Шаг входных векторов с пружиной якоря (вариант пробы)."""
        for word, grad in grads.items():
            index = model._vocab[word]
            row = model._e_in[index]
            if word not in self._anchors:
                self._anchors[word] = list(row)
            anchor = self._anchors[word]
            for j in range(model.dim):
                step = self._in_lr * grad[j] \
                    + self._anchor_k * (row[j] - anchor[j])
                row[j] -= step


def _train(model, phrases, cycles) -> None:
    """Кормит модель живым оборотом hear (та же пища, что 387)."""
    for _ in range(cycles):
        for phrase in phrases:
            model.hear(phrase)


def _measure(model, phrases) -> tuple:
    """(hit@1, топ-3) конечного слова чистым foresee (правило 388)."""
    hit1 = 0
    hit3 = 0
    for phrase in phrases:
        parts = phrase.split()
        guess = model.foresee(parts[:-1], limit=3)
        if not guess:
            continue
        if guess[0] == parts[-1]:
            hit1 += 1
        if parts[-1] in guess:
            hit3 += 1
    return hit1, hit3


def _geometry(model, phrases) -> tuple:
    """(зазор свой−чужой, межпредметный косинус) — геометрия.

    Зазор: средний cos(состояние до признака, вложение СВОЕГО
    предмета) минус средний по ЧУЖИМ предметам — коллапс
    убивает разницу. Межпредметный косинус: средняя пара |cos|
    вложений разных предметов — здоровая изотропия ~0, коллапс ~1.
    Состояние строится по префиксу СВОЕЙ фразы корпуса (все слова
    кроме конечного).
    """
    subjects = [subject for subject, _tail in PAIRS]
    own_sum = 0.0
    foreign_sum = 0.0
    for phrase in phrases:
        parts = phrase.split()
        states = model._trainer.states(model, parts[:-1])
        h = states[-1]
        own_sum += _cos(h, model._e_in[model._vocab[parts[0]]])
        for other in subjects:
            if other != parts[0]:
                foreign_sum += _cos(h,
                                    model._e_in[model._vocab[other]])
    gap = own_sum / len(subjects) \
        - foreign_sum / (len(subjects) * (len(subjects) - 1))
    pair_sum = 0.0
    pair_count = 0
    for one in range(len(subjects)):
        for two in range(one + 1, len(subjects)):
            first = model._e_in[model._vocab[subjects[one]]]
            second = model._e_in[model._vocab[subjects[two]]]
            pair_sum += abs(_cos(first, second))
            pair_count += 1
    return gap, pair_sum / pair_count


def _scene(name: str, title: str, trainer=None, cycles: int = CYCLES,
           quiet: bool = False) -> None:
    """Одна сцена: живой код или вариант пробы; печать меры."""
    print("СЦЕНА {}: {}".format(name, title))
    model = Recurrent()
    if trainer is not None:
        model._trainer = trainer
    phrases = far_phrases()
    _train(model, phrases, cycles)
    hit1, hit3 = _measure(model, phrases)
    gap, inter = _geometry(model, phrases)
    print("  циклов: {}; hit@1: {}/12; топ-3: {}/12; "
          "зазор косинусов: {:+.3f}; межпредметный: {:.3f}"
          .format(cycles, hit1, hit3, gap, inter))


def main() -> int:
    _scene("А", "база — резервуар (замороженные вложения, живой код)")
    print()
    _scene("Б", "наивное BPTT в рабочем режиме (вход 0.05, без "
          "защиты)", Bptt(in_lr=0.05, anchor=0.0))
    print()
    _scene("В", "наивное BPTT в ПРЕДЕЛЬНОМ режиме (вход 2.0)",
           Bptt(in_lr=2.0, anchor=0.0), cycles=1000)
    print()
    _scene("Г", "ЯКОРЬ в предельном режиме (вход 2.0, пружина 0.02)",
           Bptt(in_lr=2.0, anchor=0.02), cycles=1000)
    print()
    _scene("Д", "ЯКОРЬ в рабочем режиме (вход 0.1, пружина 0.005), "
          "точка 30 циклов", Bptt(), cycles=30)
    _scene("Д", "ЯКОРЬ в рабочем режиме, точка 100 циклов",
           Bptt(), cycles=100)
    _scene("Д", "ЯКОРЬ в рабочем режиме, точка 300 циклов",
           Bptt(), cycles=300)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
