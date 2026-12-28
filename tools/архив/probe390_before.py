# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 390 — «ПЕРЕХОД ОСТАЁТСЯ УТЕЧКОЙ: ОБУЧАЕМАЯ МАТРИЦА
ИЗМЕРЕНА И НЕ ОКУПАЕТСЯ» (шаг 4 задачи «рекуррентный субстрат» —
Наработки/ЗАДАЧА_рекуррентный_субстрат.md; фронт планов части 11).

КОНТЕКСТ ПО КОДУ И ЗАМЕРУ. Переход состояния субстрата —
ФИКСИРОВАННАЯ утечка: h_t = LEAK·h_(t-1) + (1-LEAK)·x_t (граница
шагов 1–3, «данные модели»): матрица перехода — диагональ LEAK·I,
все направления затухают одинаково. Шаг 4 предполагал обучить
переход (Эльман) с защитой от насыщения — находки 387: «матричная
рекуррентность с утечкой 0.9 на диагонали насыщалась, след
предмета раздавливался; лечится масштабом входа или слоем нормы».

ЗАМЕР ПРОБЫ (движок — свой класс Matrix поверх модели, BPTT сквозь
переход; численные проверки рёбер U/W сошлись до знака; чистый
замер foresee — правило 388):

- СЦЕНА А: база — живой код 0.379 (фиксированная утечка,
  обучаемые вложения), дальняя форма, 300 циклов: hit@1 12/12,
  зазор +0.99, норма состояния 0.12;
- СЦЕНА Б: НАИВНЫЙ ЭЛЬМАН (tanh(W·h + U·x), без нормы) — ВЗРЫВ:
  обучение уходит в NaN (рана 387 глубже описанного — не насыщение
  к потолку нормы, а числовой разнос неограниченных матриц);
- СЦЕНА В: МАТРИЦА УТЕЧКИ СО СПЕКТРАЛЬНОЙ НОРМОЙ (h_t = W·h +
  U·x; нормы ||W||_2 <= LEAK, ||U||_2 <= 1-LEAK заперты после
  каждого шага — насыщение исключено ПО ПОСТРОЕНИЮ, сумма
  геометрической прогрессии ограничена): стабильна, но ДЕГРАДИРУЕТ
  способность — hit@1 2/12; вариации НЕ ЛЕЧАТ (скорости 0.001–0.2,
  остывание по расписанию чтения, прогрев 100 циклов, широкие
  потолки W<=0.99/U<=0.5 — итог один: 1–2/12);
- СЦЕНА Г (КОНТРОЛЬ КОДА ПРОБЫ): ЗАМОРОЖЕННЫЕ матрицы W = LEAK·I,
  U = (1-LEAK)·I через ТОТ ЖЕ движок (учатся только вложения
  и чтение) — hit@1 12/12: код пробы верен, вред именно
  от ОБУЧЕНИЯ перехода;
- СЦЕНА Д: ЖЁСТКИЙ корпус (8 меняющихся наполнителей из пула 24,
  раскладка своя у каждого цикла, расстояние 9): база 0/12,
  матрица 0/12 — выигрыша нет ни на одном корпусе.

ПРИЧИНА (механизм, материал для будущих шагов): МЕЖПОЗИЦИОННЫЙ
КОНФЛИКТ общей матрицы — каждая позиция фразы требует от W свою
карту «прошлое -> цель» (пять позиций — пять конфликтующих карт),
усреднение ломает утечку; зажим к потолку добавляет коллапс ранга
(каждый шаг доминантного роста режет недоминантные направления:
σ(W) и σ(U) прибиты к потолкам, вложения компенсируют ростом
норм 0.586 -> 0.899). Обучаемый переход окупается на порядке
большем масштабе (больше данных на параметр) — на dim 16
и корпусе десятков фраз утечка ОПТИМАЛЬНА.

ВЫВОД (вердикт шага 4): переход остаётся фиксированной утечкой —
это ИЗМЕРЕННАЯ граница, а не отставание; субстрат развивается
шагами 5–7 (снятие замороженных границ, консолидация журнала,
монтаж порождения из состояния). Матрицы — материал будущего
(вернутся с ростом словаря/корпуса на порядки или как отдельный
субстрат с нелинейностью и большим dim).

МЕРА: hit@1 и топ-3 конечного слова (чистый foresee), зазор
косинусов «свой − чужой предмет», межпредметный косинус, норма
состояния до признака.

Запуск: python tools/probe390_before.py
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
from probe389_before import _geometry  # noqa: E402

# Скорости обучения пробы: вложения — валюта 389, матрицы —
# осторожнее (общие параметры всех фраз). MAT_DECAY — вариант
# остывания скорости матриц по расписанию чтения.
IN_LR = 0.1
MAT_LR = 0.02
MAT_DECAY = False
# Циклы кормления.
CYCLES = 300
# Пул наполнителей жёсткого корпуса (24 слова; без дефисов —
# text.normalize рвёт их на части, а «по» — стоп-слово).
FILLERS = ("тихим", "утром", "вечером", "зимой", "медленно", "плавно",
           "глубоко", "смело", "долго", "мимо", "вдоль", "близко",
           "редко", "часто", "вновь", "опять", "почти", "снова",
           "весною", "осенью", "нынче", "давеча", "шёпотом", "наголо")
FILLER_COUNT = 8


def _rng(seed: int):
    """Детерминированный генератор раскладок жёсткого корпуса."""
    state = seed

    def _next() -> int:
        nonlocal state
        state = (state * 1103515245 + 12345) % 2147483648
        return state

    return _next


def hard_phrases(cycle: int) -> list:
    """Жёсткий корпус: предмет + 8 МЕНЯЮЩИХСЯ наполнителей + признак.

    Наполнители — шум из пула; раскладка своя у каждого цикла
    (детерминированный LCG): фиксированная утечка копит их всех,
    предмет тонет в накоплении. Расстояние до признака — 9.
    """
    pick = _rng(987654321 + cycle * 7919)
    phrases = []
    for subject, tail in PAIRS:
        chosen = []
        while len(chosen) < FILLER_COUNT:
            filler = FILLERS[pick() % len(FILLERS)]
            if filler not in chosen:
                chosen.append(filler)
        phrases.append("{} {} {}".format(
            subject, " ".join(chosen), tail))
    return phrases


def _norm(row) -> float:
    """Евклидова норма вектора."""
    return math.sqrt(sum(value * value for value in row))


def _spectral(matrix, turns: int = 24) -> float:
    """Оценка спектральной нормы матрицы (итерация степени).

    Спектральная норма — наибольшее сингулярное число: степенная
    итерация сходится к нему (детерминированный старт). Именно она
    решает насыщение: h_t = W·h_(t-1) + U·x_t ограничена, когда
    ||W||_2 < 1 (норма Фробениуса слабее: допускает ||W||_2 до
    самой себя — 3.6 при dim 16 — и насыщение ВОЗМОЖНО)."""
    if not matrix:
        return 0.0
    dim = len(matrix)
    vec = [1.0] * dim
    for _ in range(turns):
        step = [sum(matrix[i][j] * vec[j] for j in range(dim))
                for i in range(dim)]
        size = _norm(step)
        if size == 0.0:
            return 0.0
        vec = [value / size for value in step]
        step2 = [sum(matrix[j][i] * vec[j] for j in range(dim))
                 for i in range(dim)]
        size2 = _norm(step2)
        if size2 == 0.0:
            return 0.0
        vec = [value / size2 for value in step2]
    return _norm([sum(matrix[i][j] * vec[j] for j in range(dim))
                  for i in range(dim)])


class Matrix(recutrain.Trainer):
    """Движок пробы: переход состояния — обучаемая матрица.

    Режимы (проба перебирает):
    - "elman": h_t = tanh(W·h_(t-1) + U·x_t) — наивный Эльман
      (рана взрыва 387), W/U обучаются, нормы НЕ заперты;
    - "leak": h_t = W·h_(t-1) + U·x_t — матрица утечки, W стартует
      LEAK·I, U — (1-LEAK)·I; после каждого шага спектральные
      нормы заперты (||W||_2 <= LEAK, ||U||_2 <= 1-LEAK —
      насыщение исключено по построению).

    BPTT: градиент позиции течёт назад по цепочке переходов (W^T),
    копится в W, U и вложения слов; выход — софтмакс 388 (как
    в живом коде), шаг один на фразу. Рёбра проверены численно
    (знак и величина сошлись).
    """

    def __init__(self, mode: str = "leak") -> None:
        super().__init__()
        self._mode = mode
        dim = recutrain.DIM
        # W: старт — утечка на диагонали; U: старт — свежая доля.
        self.W = [[(recutrain.LEAK if i == j else 0.0)
                   for j in range(dim)] for i in range(dim)]
        self.U = [[((1.0 - recutrain.LEAK) if i == j else 0.0)
                   for j in range(dim)] for i in range(dim)]

    # ---- прямой проход (переход пробы) ----

    def states(self, model, words, h0=None) -> list:
        """Состояния по ходу фразы с МАТРИЧНЫМ переходом пробы."""
        dim = model.dim
        h = [0.0] * dim if h0 is None else list(h0)
        result = []
        for word in words:
            x = model._e_in[model._vocab[word]]
            fresh = [sum(self.U[i][j] * x[j] for j in range(dim))
                     for i in range(dim)]
            mixed = [self.W[i][i] * h[i] for i in range(dim)]
            for i in range(dim):
                for j in range(dim):
                    if j != i:
                        mixed[i] += self.W[i][j] * h[j]
            if self._mode == "elman":
                h = [math.tanh(mixed[k] + fresh[k])
                     for k in range(dim)]
            else:
                h = [mixed[k] + fresh[k] for k in range(dim)]
            result.append(h)
        return result

    # ---- обучение: BPTT сквозь переход ----

    def learn(self, model, words, h0=None, prev_word=None) -> None:
        """Позиции фразы: выход — софтмакс 388, градиент — назад
        по цепочке переходов (W, U, вложения)."""
        if not words:
            return
        dim = model.dim
        states = self.states(model, words, h0)
        chain = [list(h0) if h0 is not None else [0.0] * dim] \
            + states
        start = 0 if h0 is not None else 1
        carry_tail = model._carry_words[-model.cand_window:] \
            if model._carry_words else []
        # Прямые градиенты позиций по состояниям (индекс = позиция).
        direct: dict = {}
        for i in range(start, len(words)):
            if i > 0 and words[i] == words[i - 1]:
                continue
            if i == 0 and prev_word is not None \
                    and words[0] == prev_word:
                continue
            context = (words[max(0, i - model.cand_window):i]
                       if i > 0 else carry_tail)
            g_h = self._position(model, chain[i], words[i], context)
            if g_h is not None:
                bucket = direct.setdefault(i, [0.0] * dim)
                for j in range(dim):
                    bucket[j] += g_h[j]
        if not direct:
            return
        # Обратный проход по цепочке: g_k = direct_k + W^T·g_(k+1).
        grads_h = [[0.0] * dim for _ in range(len(chain))]
        for i in sorted(direct):
            for j in range(dim):
                grads_h[i][j] += direct[i][j]
        for k in range(len(chain) - 2, -1, -1):
            nxt = grads_h[k + 1]
            if not any(nxt):
                continue
            row = [0.0] * dim
            for j in range(dim):
                total = 0.0
                for i in range(dim):
                    total += self.W[i][j] * nxt[i]
                row[j] = total
            for j in range(dim):
                grads_h[k][j] += row[j]
        # Градиенты параметров: ребро цепи k — chain[k+1] =
        # W·chain[k] + U·x_k, градиент берётся от grads_h[k+1].
        grad_w = [[0.0] * dim for _ in range(dim)]
        grad_u = [[0.0] * dim for _ in range(dim)]
        grads_in: dict = {}
        for k in range(len(chain) - 1):
            g = grads_h[k + 1]
            if not any(g):
                continue
            prior = chain[k]
            x = model._e_in[model._vocab[words[k]]]
            for i in range(dim):
                if g[i] == 0.0:
                    continue
                gi = g[i]
                for j in range(dim):
                    grad_w[i][j] += gi * prior[j]
                    grad_u[i][j] += gi * x[j]
            bucket = grads_in.setdefault(words[k], [0.0] * dim)
            for i in range(dim):
                total = 0.0
                for j in range(dim):
                    total += self.U[j][i] * g[j]
                bucket[i] += total
        self._apply(model, grad_w, grad_u, grads_in)

    def _position(self, model, h, target, context):
        """Софтмакс по конкурентам (как живой код 389): шагает
        выходные строки, возвращает градиент по состоянию."""
        if target not in model._vocab:
            return None
        rivals = recutrain.candidates(model, context, target)
        if len(rivals) < 2:
            return None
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
        g_h = [0.0] * model.dim
        for index, row in enumerate(rows):
            share = exps[index] / total \
                - (1.0 if index == target_at else 0.0)
            if share == 0.0:
                continue
            for j in range(model.dim):
                g_h[j] += share * row[j]
            scaled = rate * share
            for j in range(model.dim):
                row[j] -= scaled * h[j]
        return g_h

    def _apply(self, model, grad_w, grad_u, grads_in) -> None:
        """Шаг матриц и вложений; режим "leak" — спектральные нормы
        заперты (||W||_2 <= LEAK, ||U||_2 <= 1-LEAK — насыщение
        исключено по построению, сумма геометрической прогрессии
        ограничена). MAT_DECAY — остывание скорости матриц по
        расписанию чтения (вариант пробы)."""
        dim = model.dim
        mat_rate = MAT_LR
        if MAT_DECAY:
            mat_rate = MAT_LR / (1.0 + recutrain.LR_DECAY
                                 * self.pairs)
        for i in range(dim):
            for j in range(dim):
                self.W[i][j] -= mat_rate * grad_w[i][j]
                self.U[i][j] -= mat_rate * grad_u[i][j]
        if self._mode == "leak":
            for matrix, cap in ((self.W, recutrain.LEAK),
                                (self.U, 1.0 - recutrain.LEAK)):
                size = _spectral(matrix)
                if size > cap:
                    scale = cap / size
                    for i in range(dim):
                        for j in range(dim):
                            matrix[i][j] *= scale
        for word, grad in grads_in.items():
            row = model._e_in[model._vocab[word]]
            for j in range(dim):
                row[j] -= IN_LR * grad[j]


class FrozenMatrix(Matrix):
    """КОНТРОЛЬ КОДА ПРОБЫ: матрицы НЕ учатся вовсе (W = LEAK·I,
    U = (1-LEAK)·I заморожены), учатся только вложения и чтение —
    математически идентично живому движку 0.389, но через переход
    пробы. 12/12 здесь доказывают: код пробы верен, вред именно
    от ОБУЧЕНИЯ перехода."""

    def learn(self, model, words, h0=None, prev_word=None) -> None:
        """Живое обучение без шага матриц (снимок-возврат)."""
        keep_w = [row[:] for row in self.W]
        keep_u = [row[:] for row in self.U]
        Matrix.learn(self, model, words, h0, prev_word)
        self.W = keep_w
        self.U = keep_u


def _train(model, phrases, cycles, hard: bool = False) -> None:
    """Кормит модель живым оборотом hear (жёсткий корпус меняет
    раскладку наполнителей по циклам)."""
    for cycle in range(cycles):
        batch = hard_phrases(cycle) if hard else phrases
        for phrase in batch:
            model.hear(phrase)


def _measure(model, phrases, hard: bool = False) -> tuple:
    """(hit@1, топ-3) чистым foresee; жёсткий корпус меряется своей
    свежей раскладкой (модель её не видела обучением)."""
    batch = hard_phrases(999999) if hard else phrases
    hit1 = 0
    hit3 = 0
    for phrase in batch:
        parts = phrase.split()
        guess = model.foresee(parts[:-1], limit=3)
        if not guess:
            continue
        if guess[0] == parts[-1]:
            hit1 += 1
        if parts[-1] in guess:
            hit3 += 1
    return hit1, hit3


def _state_norm(model, phrases) -> float:
    """Средняя норма состояния до признака (мера насыщения)."""
    total = 0.0
    for phrase in phrases:
        parts = phrase.split()
        states = model._trainer.states(model, parts[:-1])
        total += _norm(states[-1])
    return total / len(phrases)


def _scene(name: str, title: str, trainer=None, cycles: int = CYCLES,
           hard: bool = False) -> None:
    """Одна сцена: живой код или движок пробы; печать меры."""
    print("СЦЕНА {}: {}".format(name, title))
    model = Recurrent()
    if trainer is not None:
        model._trainer = trainer
    phrases = hard_phrases(0) if hard else far_phrases()
    _train(model, phrases, cycles, hard=hard)
    hit1, hit3 = _measure(model, phrases, hard=hard)
    geo = hard_phrases(0) if hard else phrases
    gap, inter = _geometry(model, geo)
    norm = _state_norm(model, geo)
    print("  hit@1: {}/12; топ-3: {}/12; зазор: {:+.3f}; "
          "межпредметный: {:.3f}; норма состояния: {:.2f}".format(
              hit1, hit3, gap, inter, norm))


def main() -> int:
    _scene("А", "база — живой код 0.379 (утечка фиксирована), "
          "дальняя форма")
    print()
    _scene("Б", "НАИВНЫЙ ЭЛЬМАН (tanh, без нормы) — взрыв 387",
           Matrix("elman"))
    print()
    _scene("В", "МАТРИЦА УТЕЧКИ СО СПЕКТРАЛЬНОЙ НОРМОЙ — "
          "стабильна, но деградирует", Matrix("leak"))
    print()
    _scene("Г", "КОНТРОЛЬ: ЗАМОРОЖЕННЫЕ матрицы тем же движком — "
          "код пробы верен", FrozenMatrix("leak"))
    print()
    _scene("Д", "ЖЁСТКИЙ корпус (8 меняющихся наполнителей, "
          "расстояние 9) — база", hard=True)
    _scene("Д", "ЖЁСТКИЙ корпус — матрица утечки", Matrix("leak"),
           hard=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
