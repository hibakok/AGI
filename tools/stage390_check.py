# -*- coding: utf-8 -*-
r"""Проверки этапа 390 — «ПЕРЕХОД ОСТАЁТСЯ УТЕЧКОЙ: ОБУЧАЕМАЯ
МАТРИЦА ИЗМЕРЕНА И НЕ ОКУПАЕТСЯ» (0.380.0).

Шаг 4 задачи «рекуррентный субстрат» (фронт планов части 11; живая
проба — tools/probe390_before.py, сцены А–Д) измерил гипотезу
«обучаемый переход (Эльман) с защитой от насыщения» и ОПРОВЕРГ
её на текущем масштабе субстрата:

- наивный Эльман без нормы ВЗРЫВАЕТСЯ (NaN — рана 387 глубже
  описанного насыщения);
- матрица утечки со спектральной нормой (||W||_2 <= LEAK,
  ||U||_2 <= 1-LEAK — насыщение исключено по построению)
  стабильна, но ДЕГРАДИРУЕТ способность (2/12 против 12/12) —
  во всех вариантах (скорости, остывание, прогрев, широкие
  потолки); причина — межпозиционный конфликт общей матрицы
  (каждая позиция фразы требует свою карту «прошлое -> цель»)
  плюс коллапс ранга от зажима к потолку;
- КОНТРОЛЬ: замороженные матрицы тем же движком дают 12/12 —
  код пробы верен, вред именно от ОБУЧЕНИЯ перехода.

Вердикт: переход остаётся фиксированной утечкой (это измеренная
граница, а не отставание); субстрат развивается шагами 5–7.
Проверки запирают границу (будущая сессия не повторит эксперимент
вслепую):

1. ЗАМОРОЖЕННЫЕ матрицы (контроль кода) — ≥ 10/12: движок пробы
   верен, отрицание не баг;
2. ОБУЧЕНИЕ МАТРИЦ ВРЕДИТ — обучаемая ≤ 6/12 и строго ниже
   замороженных;
3. ЭЛЬМАН ВЗРЫВАЕТСЯ — без нормы обучение уходит в не-числа
   (или способность мертва ≤ 3/12);
4. СПЕКТРАЛЬНЫЙ ЗАЖИМ ДЕРЖИТ — после обучения σ(W) <= LEAK,
   σ(U) <= 1-LEAK (насыщение исключено по построению);
5. ЧИСЛЕННОЕ РЕБРО — градиент U по BPTT совпадает с численным
   до знака (движок верен математически).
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
from probe387_before import far_phrases  # noqa: E402
from probe390_before import (  # noqa: E402
    Matrix, FrozenMatrix, _measure, _spectral, _train)
from tools.checklib import expect  # noqa: E402

# Циклы кормления: 150 достаточно для всех трёх фактов (замер:
# замороженные 12/12, обучаемая 2/12, эльман 1/12 + NaN).
CYCLES = 150


class _NoClamp(Matrix):
    """Матрица без спектрального зажима — для ЧИСТОЙ численной
    проверки градиента (зажим срабатывает с первого шага: σ
    стартует ровно на потолке и режет крошечный шаг замера)."""

    def _apply(self, model, grad_w, grad_u, grads_in) -> None:
        """Только шаг градиента, без нормы (замер ребра)."""
        dim = model.dim
        for i in range(dim):
            for j in range(dim):
                self.W[i][j] -= 0.02 * grad_w[i][j]
                self.U[i][j] -= 0.02 * grad_u[i][j]
        for word, grad in grads_in.items():
            row = model._e_in[model._vocab[word]]
            for j in range(dim):
                row[j] -= 0.1 * grad[j]


def _trained(trainer):
    """Модель, обученная движком пробы; возвращает (модель, движок)."""
    model = Recurrent()
    model._trainer = trainer
    _train(model, far_phrases(), CYCLES)
    return model, trainer


def frozen_control() -> tuple:
    """1: замороженные матрицы — код отрицания верен (>= 10/12)."""
    model, _trainer = _trained(FrozenMatrix("leak"))
    hit1, hit3 = _measure(model, far_phrases())
    expect("390-замороженные: движок пробы верен (>= 10/12)",
           hit1 >= 10, "hit@1 {}, топ-3 {}".format(hit1, hit3))
    return hit1


def training_hurts(frozen_hit: int) -> None:
    """2: обучение перехода деградирует способность."""
    model, _trainer = _trained(Matrix("leak"))
    hit1, hit3 = _measure(model, far_phrases())
    expect("390-обучение-вредит: обучаемая матрица <= 6/12",
           hit1 <= 6, "hit@1 {}, топ-3 {}".format(hit1, hit3))
    expect("390-обучение-вредит: строго ниже замороженных",
           hit1 < frozen_hit,
           "обучаемая {}, замороженные {}".format(hit1, frozen_hit))


def elman_explodes() -> None:
    """3: наивный Эльман без нормы — взрыв (не-числа)."""
    model, trainer = _trained(Matrix("elman"))
    hit1, _hit3 = _measure(model, far_phrases())
    dead = any(not math.isfinite(value)
               for row in trainer.W for value in row)
    expect("390-эльман-взрыв: без нормы умирает (NaN или <= 3/12)",
           dead or hit1 <= 3,
           "hit@1 {}, матрица конечна: {}".format(hit1, not dead))


def spectral_clamp_holds() -> None:
    """4: спектральный зажим держит нормы после обучения."""
    _model, trainer = _trained(Matrix("leak"))
    cap_w = recutrain.LEAK
    cap_u = 1.0 - recutrain.LEAK
    sigma_w = _spectral(trainer.W)
    sigma_u = _spectral(trainer.U)
    expect("390-зажим: σ(W) <= LEAK после обучения",
           sigma_w <= cap_w + 1e-9, "σ(W) {:.4f}".format(sigma_w))
    expect("390-зажим: σ(U) <= 1-LEAK после обучения",
           sigma_u <= cap_u + 1e-9, "σ(U) {:.4f}".format(sigma_u))


def numeric_edge() -> None:
    """5: градиент U по BPTT совпадает с численным до знака."""
    words = ["кит", "плывёт"]
    follows = {"кит": {"плывёт": 1, "молчит": 1, "рыбит": 1}}
    model = Recurrent()
    trainer = _NoClamp("leak")
    model._trainer = trainer
    for word in words + ["молчит", "рыбит"]:
        trainer.remember(model, word)
    model._follows = follows
    eps = 1e-4
    base = trainer.U[0][0]
    trainer.U[0][0] = base + eps
    plus = _position_loss(model, trainer, words)
    trainer.U[0][0] = base - eps
    minus = _position_loss(model, trainer, words)
    trainer.U[0][0] = base
    numeric = (plus - minus) / (2 * eps)
    before = trainer.U[0][0]
    trainer.learn(model, words)
    analytic = -(trainer.U[0][0] - before) / 0.02
    same_sign = numeric * analytic > 0.0
    close = abs(abs(numeric) - abs(analytic)) \
        <= 0.3 * max(abs(numeric), 1e-9) + 1e-6
    expect("390-численное-ребро: знак BPTT верен",
           same_sign and close,
           "численный {:+.6f} против BPTT {:+.6f}".format(
               numeric, analytic))


def _position_loss(model, trainer, words) -> float:
    """-log p(цель позиции 1) при текущих параметрах (для ребра)."""
    states = trainer.states(model, words)
    h = states[0]
    context = words[:1]
    target = words[1]
    rivals = recutrain.candidates(model, context, target)
    rows = [model._e_out[model._vocab[word]] for word in rivals]
    scores = [sum(one * two for one, two in zip(h, row))
              for row in rows]
    top = max(scores)
    exps = [math.exp(value - top) for value in scores]
    total = sum(exps)
    p = exps[rivals.index(target)] / total
    return -math.log(max(p, 1e-12))


def main() -> int:
    print("= Проверки этапа 390: переход остаётся утечкой =")
    frozen_hit = frozen_control()
    training_hurts(frozen_hit)
    elman_explodes()
    spectral_clamp_holds()
    numeric_edge()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 390 (машина ярусов зовёт без выхода)."""
    frozen_hit = frozen_control()
    training_hurts(frozen_hit)
    elman_explodes()
    spectral_clamp_holds()
    numeric_edge()


if __name__ == "__main__":
    sys.exit(main())
