# -*- coding: utf-8 -*-
"""РОСТ КОРЫ В ЭКСПЕРТАХ: плотная Башня -> разреженная с СОХРАНЕНИЕМ ФУНКЦИИ (этап 559).

Зачем: разреженная кора (moe.py) даёт ёмкость, но на малом опыте проигрывает плотной
при равном времени — замер живого ума (docs/Разреженная кора.md): шаг вдвое дороже,
и на первых тысячах шагов эксперты недоучены. Как и рост ширины Башни (grow.py),
смесь экспертов надо ВКЛЮЧАТЬ ПО ОПЫТУ, а не с рождения: ум рождается плотным
(быстро учится в первые минуты), а услышав достаточно строк, перестраивается в
разреженную, продолжая с того же места.

Кирпичик: вход — плотная Башня (cfg.experts = 1), новая TowerConfig того же размера
с experts = K > 1, зерно шума; выход — новая разреженная Башня с теми же строками
словаря и счётчиком шагов; функция — перенести веса так, чтобы новая сеть давала
ТЕ ЖЕ вероятности, что прежняя.

Правило переноса: каждый из K экспертов слоя — копия плотного слоя смеси этого
слоя (весы и моменты Адама); маршрутизатор — нули: логиты всех экспертов равны,
веса пары 1/2 и 1/2, выход = ½·e + ½·e = W2·relu(W1·x) — тот же. Шум ±noise·wscale
на копии экспертов разбивает их симметрию (без него копии получали бы равные
градиенты и остались близнецами); поведение — в пределах шума. Остальные веса,
моменты и счётчик шагов — прежние.

Обратный перенос to_dense (этап 566): разреженная кора -> плотная того же размера — среднее
экспертов слоя (веса и моменты), маршрутизатор отброшен. Функцию сохраняет лишь приближённо
(пара экспертов выбирается нелинейно): им только возвращают в лестницу роста старую разреженную
кору (grow.py не переносит разреженную в ширину); у свежей (нулевой маршрутизатор) — совпадение
в пределах шума.
"""
from __future__ import annotations

import random

from ..motor.net import _random
from ..motor.ref import zero
from .config import TowerConfig
from .model import Tower
from .view import View


def to_experts(tw: Tower, cfg: TowerConfig, seed: int = 0, noise: float = 1e-3) -> Tower:
    """Плотная Башня -> разреженная (cfg.experts = K > 1) того же размера, повторяющая её поведение.
    -> новая Башня (строки словаря и счётчик шагов — прежние)."""
    old = tw.cfg
    same = ("d", "dff", "layers", "heads", "ctx")
    if old.experts != 1 or cfg.experts <= 1 or any(getattr(cfg, k) != getattr(old, k) for k in same):
        raise ValueError("to_experts: из плотной Башни (experts = 1) в разреженную того же размера")
    new = Tower(tw.rows, cfg._replace(slopes=old.slopes))
    rng, K = random.Random(seed), cfg.experts
    for name in tw.p:
        if name.endswith(".W1") or name.endswith(".W2"):
            src, n0 = tw.p[name], len(tw.p[name]) // 3     # массив Башни: три секции подряд — весы, m, v
            n = K * n0                                       # в разреженной Башни каждая секция — K экспертов подряд
            for s in range(3):
                for k in range(K):
                    new.p[name][s * n + k * n0:s * n + (k + 1) * n0] = src[s * n0:(s + 1) * n0]
            if noise > 0.0:                                  # шум — только весам каждой копии (моменты — как были)
                for k in range(K):
                    new._addv(View(new.p[name], k * n0), _random(n0, rng, noise * cfg.wscale * 3 ** 0.5), n0)
        else:
            new.p[name][:] = tw.p[name]
    for name in new.p:                                             # маршрутизаторов в плотной Башне нет — обнуляются здесь
        if name.endswith(".Wr"):
            zero(new.p[name])                                      # логиты равны: веса пары по ½
    new.t = tw.t
    return new


def to_dense(tw: Tower) -> Tower:
    """Разреженная Башня -> плотная того же размера: слой смеси — СРЕДНЕЕ экспертов (веса и моменты
    Адама), маршрутизатор отброшен. Функцию сохраняет лишь приближённо: перенос только для возврата
    в лестницу роста старой разреженной коры (этап 566); у коры с нулевым маршрутизатором (свежей)
    совпадение в пределах шума. -> новая плотная Башня (строки словаря и счётчик шагов — прежние)."""
    old = tw.cfg
    if old.experts <= 1:
        raise ValueError("to_dense: из разреженной Башни (experts > 1)")
    new = Tower(tw.rows, old._replace(experts=1, slopes=old.slopes))
    count = old.experts
    for name in new.p:
        if name.endswith(".W1") or name.endswith(".W2"):
            zero(new.p[name])                          # новая Башня рождена случайной: среднее копится с нуля
            one = len(tw.p[name]) // (3 * count)          # три секции подряд (весы, m, v), в каждой — count экспертов
            for part in range(3):
                for k in range(count):
                    new._addv(View(new.p[name], part * one), View(tw.p[name], part * count * one + k * one), one)
                new._mulv(View(new.p[name], part * one), one, 1.0 / count)
        else:
            new.p[name][:] = tw.p[name]
    new.t = tw.t
    return new
