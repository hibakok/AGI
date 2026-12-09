# -*- coding: utf-8 -*-
"""Двигатель обучения нейро-основы: градиентные шаги опыта (этап 179).

Вынесен из embed.py по потолку строк методики (гигиена этапа 179,
вторая правка; прецедент — blueprints.py, вынесенный из sandbox.py):
модель (embed.py) хранит ДАННЫЕ и протоколы честности (прогноз ДО
реплики, сверка, счётчики), двигатель — МАТЕМАТИКУ обучения: скрытый
слой, ошибку пары, шаг градиента, отрицательные примеры, стартовые
векторы. Двигатель ничего не знает про файлы, статусы и вопросы —
он умеет только менять векторы по ошибке предсказания.

Протокол: двигатель получает МОДЕЛЬ (объект с атрибутами _vocab,
_words, _vec_in, _vec_out, _follows — утённая типизация, импорта
embed нет: ветвь не лезет в соседнюю, только в её данные) и учит
поток слов тем же кирпичиком learn_stream, каким училась бы модель
сама. Детерминизм: свой линейный конгруэнтный генератор (один
порядок опыта — одна модель; никакой системной случайности).
"""
from __future__ import annotations

import math
from typing import List, Optional

# Размерность векторов: та же константа, что у модели (embed.DIM);
# двигатель — единственный потребитель математикой, размерность
# передаётся моделью при создании шага (число хранится в одном
# месте — правило методики: изменил — обнови одно место).
DIM = 16

# Отрицательных примеров на одну пару обучения: сколько СЛУЧАЙНЫХ слов
# пример учит отталкивать от контекста. 12 — баланс точности и времени
# (каждый пример — DIM умножений; чистый Python честно медленнее
# библиотек, и живой оборот реплики обязан оставаться быстрым).
NEGATIVES = 12

# Скорость обучения в начале и её затухание: шаг ошибки уменьшается
# с числом пар (первые встречи двигают векторы сильно, поздние —
# точно; честная аналогия остывания статистики методов, этап 96).
LR_START = 0.06
LR_DECAY = 0.0005

# Сколько последних слов образуют контекст пары: два слова — баланс
# свежести и охвата (тот же CONTEXT, что у предсказателя этапа 170).
CONTEXT = 2


def _sigmoid(value: float) -> float:
    """Сигмоида: число -> вероятность (0..1), без переполнения."""
    if value > 30.0:
        return 1.0
    if value < -30.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-value))


class Trainer:
    """Двигатель SGD нейро-основы: меняет векторы ошибкой предсказания."""

    def __init__(self) -> None:
        """Двигатель свеж: счётчик пар ноль, генератор засеян."""
        # Сколько пар обучения пережил двигатель (для затухания шага).
        self.pairs = 0
        # Детерминированный генератор (отрицательные примеры и стартовые
        # векторы): свой линейный конгруэнтный метод — один порядок
        # опыта строит одну модель (правило детерминизма методики).
        self._rng = 123456789

    # ---- поток обучения ----

    def learn_stream(self, model, tail: List[str],
                     words: List[str]) -> None:
        """Учит поток речи: пары «контекст -> следующее слово».

        Цепочка — последние слова прошлой речи + все слова реплики
        (переход «реплика -> реплика» и порядок внутри фразы, как
        у предсказателя этапа 170). Контекст пары — последние
        CONTEXT слов до цели. Повтор слова подряд — тавтология,
        не порядок смысла (тот же честный запрет, что у предсказателя).
        Одиночное слово без контекста (первая реплика разговора,
        имя картинки в потоке восприятия — этап 181) пару не строит,
        но ЗАВОДИТСЯ в словаре: услышанное слово живёт в модели, даже
        если порядка рядом ещё нет (без этого имя «мороз.ppm» не
        попадало в модель вовсе — сколько картинок ни клади).
        """
        chain = (tail[-CONTEXT:] if tail else []) + words
        if len(chain) == 1:
            self.remember(model, chain[0])
            return
        for position in range(1, len(chain)):
            target = chain[position]
            if target == chain[position - 1]:
                continue
            context = [word for word in chain[max(0, position - CONTEXT):
                                              position]]
            self.step(model, context, target)

    def step(self, model, context: List[str], target: str) -> None:
        """Один шаг градиентного спуска: контекст -> целевое слово.

        Скрытый слой h — среднее входных векторов контекста; ошибка
        пары — сигмоида счёта минус истина (1 для цели, 0 для
        отталкиваемых случайных слов); шаг ошибки обновляет выходной
        вектор цели, случайных слов и входные векторы контекста.
        Отрицательные примеры детерминированы своим генератором
        (один опыт — одно обучение). Слова вне словаря заводятся
        малыми случайными векторами (потолок словаря — дело модели,
        remember возвращает False — пару честно пропускаем).
        """
        known = [word for word in context if word in model._vocab]
        if not known:
            self.remember(model, target)
            return
        if target not in model._vocab \
                and not self.remember(model, target):
            return  # потолок словаря: слово не завелось — пара
            # пропущена честно (модель перестала учить НОВОЕ)
        hidden = self.hidden(model, known)
        if hidden is None:
            return
        rate = LR_START / (1.0 + LR_DECAY * self.pairs)
        self.pairs += 1
        grad_hidden = [0.0] * DIM
        # Положительный пример: притянуть цель к контексту.
        self._pull(model, hidden, grad_hidden, model._vocab[target],
                   1.0, rate)
        # Отрицательные примеры: оттолкнуть случайные слова от
        # контекста (случайность — детерминированный генератор).
        for _ in range(NEGATIVES):
            other = self._random_index(model)
            if other is None or other == model._vocab[target]:
                continue
            self._pull(model, hidden, grad_hidden, other, 0.0, rate)
        # Ошибка возвращается контексту: входные векторы его слов
        # (h — среднее, шаг делится на число слов контекста).
        share = rate / len(known)
        for word in known:
            row = model._vec_in[model._vocab[word]]
            for j in range(DIM):
                row[j] -= share * grad_hidden[j]
        # Индекс продолжений: кандидаты прогноза из реальной речи.
        for word in known:
            row = model._follows.setdefault(word, {})
            row[target] = row.get(target, 0) + 1

    def hidden(self, model, context: List[str]) -> Optional[List[float]]:
        """Скрытый слой: среднее ВХОДНЫХ векторов слов контекста.

        None — контекста нет или ни одно слово не в словаре: модель
        честно молчит про то, чего не видела.
        """
        rows = [model._vec_in[model._vocab[word]]
                for word in context[-CONTEXT:]
                if word in model._vocab]
        if not rows:
            return None
        return [sum(row[j] for row in rows) / len(rows)
                for j in range(DIM)]

    # ---- слова и векторы ----

    def remember(self, model, word: str) -> bool:
        """Заводит слово малыми случайными векторами; False — потолок.

        Векторы НЕ нулевые: при нулевой инициализации градиент пары
        нулев всюду (скрытый слой и выходной вектор гасят друг друга —
        холодный старт, находка smoke-пробы этапа). Малые значения даёт
        свой детерминированный генератор.
        """
        if word in model._vocab:
            return True
        if len(model._words) >= model.vocab_cap:
            return False
        model._vocab[word] = len(model._words)
        model._words.append(word)
        model._vec_in.append(self._seed_vector())
        model._vec_out.append(self._seed_vector())
        return True

    def _seed_vector(self) -> List[float]:
        """Малый стартовый вектор (равномерно в [-SCALE, SCALE])."""
        scale = 0.5 / DIM
        row = []
        for _ in range(DIM):
            self._rng = (self._rng * 1103515245 + 12345) % 2147483648
            row.append((self._rng / 1073741824.0 - 1.0) * scale)
        return row

    def _random_index(self, model) -> Optional[int]:
        """Номер случайного слова словаря (свой конгруэнтный генератор).

        None — словарь пуст. Детерминизм: один и тот же порядок опыта
        даёт одно и то же обучение (никакого системного random —
        проверки и золото не должны дрожать).
        """
        if not model._words:
            return None
        self._rng = (self._rng * 1103515245 + 12345) % 2147483648
        return self._rng % len(model._words)

    def _pull(self, model, hidden: List[float],
              grad_hidden: List[float], index: int, truth: float,
              rate: float) -> None:
        """Обновляет один выходной вектор ошибкой пары (и копит градиент
        скрытого слоя): сигмоида счёта минус истина; шаг обучения rate
        применяется к вектору слова, градиент скрытого слоя копится БЕЗ
        шага (шаг он получит один раз, от входных векторов контекста)."""
        row = model._vec_out[index]
        score = sum(one * two for one, two in zip(hidden, row))
        error = _sigmoid(score) - truth
        if error == 0.0:
            return
        scaled = error * rate
        for j in range(DIM):
            grad_hidden[j] += error * row[j]
            row[j] -= scaled * hidden[j]
