# -*- coding: utf-8 -*-
"""Двигатель символьной нейро-модели: градиентные шаги по окну
символов (этап 302, столп «Порождение смыслом»).

Вынесен из neurogen.py по методике (двигатель — МАТЕМАТИКА, модель —
ДАННЫЕ и протоколы честности; прецедент — embedtrain.py этапа 179):
модель neurogen.py хранит словарь символов и веса, двигатель здесь
учит цепочку символов градиентным спуском. Про файлы, статусы
и вопросы двигатель не знает ничего.

АРХИТЕКТУРА (выбор — живой замер ДО кода, прототипы сессии этапа
302; «мешок символов» билинейной модели embed на корпусе форм дал
точность 0.5–0.7 и перенос форм НЕ дал вовсе — усреднение окна
стирает позицию, а форма слова — свойство ПОЗИЦИЙ символов):

    окно CONTEXT последних символов
      -> вложения позиций (таблица [позиция][символ] -> EMB чисел;
         позиция 0 — символ прямо перед целью)
      -> скрытый слой HID нейронов (relu) от конкатенации вложений
      -> счёты всех символов (softmax)
      -> шаг градиента ошибкой предсказания следующего символа

Порядок живёт во входе: у КАЖДОЙ позиции окна своё вложение
(«мурена плыв» и «плыв мурена» — разные входы), потому модель
различает конец основы и предлог вплотную к ней.

Честные границы (всё — данными модели, числа в neurogen.py):

- softmax ПОЛНЫЙ по словарю символов: словарь мал (буквы, цифры,
  пробел; потолок у модели), отрицательные примеры не нужны;
- шаг затухает с числом пар (первые встречи двигают веса сильно,
  поздние — точно; та же честная аналогия, что у embedtrain);
- детерминизм: свой линейный конгруэнтный генератор на стартовые
  веса — один порядок опыта строит одну модель (никакой системной
  случайности), а выбор пар живого оборота — шагом по цепи (stride),
  не срезанием начала: длинный ответ учится ВСЕМ словом, не головой.

Протокол: модель передаётся объектом с атрибутами _chars, _codes,
_table, _w1, _b1, _w2, _b2, _steps (утённая типизация — импорта
neurogen здесь нет, ветвь не лезет в соседнюю, только в её данные).
"""
from __future__ import annotations

import math
from operator import mul
from typing import List, Optional, Tuple

# Сколько последних символов образуют контекст пары: 12 — замер
# прототипа сессии этапа 302 (окно 8 не вмещает рамку падежа
# «доволен » + основу — сигнал обрезался и перенос форм умирал;
# 12 — полная рамка + основа живёт с запасом, точность корпуса 0.95).
CONTEXT = 12

# Размер вложения позиции символа: 10 (замер прототипа: 8 — уже,
# 12 — тяжелее без прироста точности).
EMB = 10

# Нейронов скрытого слоя: 40 (замер прототипа: 24 — мало для
# разделения падежных рамок, 48 — тяжелее без прироста).
HIDDEN = 40

# Скорость обучения в начале и её затухание (та же шкала, что
# у embedtrain: шаг уменьшается с числом пар — опыт накапливается,
# поздние встречи двигают веса точнее).
LR_START = 0.15
LR_DECAY = 0.0002


def _softmax(scores: List[float]) -> List[float]:
    """Вероятности из счётов (без переполнения: сдвиг на максимум)."""
    top = max(scores)
    exps = [math.exp(value - top) for value in scores]
    total = sum(exps)
    return [value / total for value in exps]


def _context(model) -> int:
    """Глубина окна модели (ЭТАП 307: ёмкость — данные модели,
    не константа; прямые вызовы без поля — стартовая, как раньше)."""
    return getattr(model, "_context", CONTEXT)


def _emb(model) -> int:
    """Ширина вложения позиции модели (ЭТАП 307: данные модели)."""
    return getattr(model, "_emb", EMB)


class Trainer:
    """Двигатель SGD символьной модели: меняет веса ошибкой предсказания."""

    def __init__(self) -> None:
        """Двигатель свеж: пар ноль, генератор засеян."""
        # Сколько пар пережил двигатель (для затухания шага;
        # переживает рестарт файлом модели — поле «steps»).
        self.pairs = 0
        # Детерминированный генератор стартовых весов (свой LCG —
        # один порядок опыта строит одну модель; прецедент embedvocab).
        self._rng = 123456789

    # ---- стартовые веса ----

    def seed_vector(self, size: int) -> List[float]:
        """Малый стартовый вектор — детерминированный LCG."""
        vector = []
        for _ in range(size):
            self._rng = (self._rng * 1103515245 + 12345) % (2 ** 31)
            value = (self._rng / (2 ** 31)) * 0.16 - 0.08
            vector.append(value)
        return vector    # ---- поток обучения ----

    def learn_chain(self, model, chain: str, cap: Optional[int]) -> None:
        """Учит цепочку символов парами «окно -> следующий символ».

        Цепь — нормализованный текст с пробелами-границами (« фраза »).
        Пара строится на каждой позиции от 1 до конца: контекст —
        последние CONTEXT символов до цели, цель — символ позиции.
        Символ вне словаря модели (потолок CHAR_CAP исчерпан) — пара
        пропускается честно (модель перестала учить НОВОЕ, прежнее
        живёт). cap — потолок пар одного вызова (живой оборот платит
        миллисекунды; None — без потолка, так учатся проверки и
        пробы): пары выбираются ШАГОМ по цепи (каждая len//cap-я
        позиция) — длинный ответ учится всем словом, не головой.

        ЭТАП 355 (голос символьной модели; находка пробы глубже
        плана — tools/probe355_before.py): фаза шага обязана
        ЧЕРЕДОВАТЬСЯ по счётчику реплик модели (_heard, виден как
        phase). ДО этапа шаг всегда начинался от первой позиции:
        повтор одной и той же фразы (живая речь повторяет!) учил
        ВСЕГДА одни и те же пары — дыры половины позиций не
        закрывались повторами вовсе, и жадный argmax порождал смеси
        («кыстромб» из «быстро»+«осётр» при 30 повторах; пробы
        302–308 этого не видели — их корпус учился full=True, без
        потолка). Фаза = счётчик реплик по модулю шага — тот же
        детерминизм (один порядок опыта — одна модель), но позиции
        покрываются равномерно: каждый повтор учит НОВЫЕ пары, пока
        цепь не пройдёт вся. Фаза живёт у модели (не у двигателя),
        чтобы файл её переживал и два вызова hear подряд не давали
        одну и ту же фазу.
        """
        positions = list(range(1, len(chain)))
        if cap is not None and len(positions) > cap:
            stride = (len(positions) + cap - 1) // cap
            phase = getattr(model, "_heard", 0) % stride
            positions = positions[phase::stride]
        for position in positions:
            target = chain[position]
            # Незнакомые символы заводятся честным путём remember
            # (прецедент — embedtrain.step: слово вне словаря заводится
            # малым вектором; потолок у модели — remember вернул False,
            # пара пропущена: модель перестала учить НОВОЕ, прежнее живёт).
            if target not in model._codes:
                if not model.remember(target):
                    continue
            context = chain[max(0, position - _context(model)):position]
            known = True
            for char in context:
                if char not in model._codes:
                    if not model.remember(char):
                        known = False
                        break
            if not known:
                continue
            self.step(model, context, target)

    def step(self, model, context: str, target: str) -> None:
        """Один шаг градиентного спуска: окно -> целевой символ.

        Прямой проход: вложения позиций (пустые позиции окна — нули;
        в начале цепи окно короче — честно, модель учится и на коротком
        контексте), скрытый слой relu, счёты всех символов, softmax.
        Обратный проход: ошибка цели раскладывается по выходным весам,
        скрытому слою и вложениям позиций окна. Шаг затухает с числом
        пар. Веса w1 хранятся транспонированно ([скрытый][вход]) —
        столбец на нейрон, обновление без обхода всей матрицы.
        Производительность (замер сессии этапа 302): горячие точки —
        сборки на C-уровне (списковые включения и sum(map(mul, …)) —
        ручной цикл с индексами вдвое медленнее); буфер градиента
        входа переиспользуется (одна аллокация на шаг, не на нейрон).
        """
        window = self._input(model, context)
        hidden = self._hidden(model, window)
        scores = self._scores(model, hidden)
        probs = _softmax(scores)
        truth = model._codes[target]
        rate = LR_START / (1.0 + LR_DECAY * self.pairs)
        # Ошибки выхода: вероятность минус истина (цель — 1,
        # остальные — 0; softmax честен на всём словаре). Вклад в dh —
        # по СТАРОЙ строке выходов, шаг строки — после (сборки C-уровня:
        # ручной цикл с ветвлением вдвое медленней, замер этапа 302).
        dh = [0.0] * len(model._w1)
        for index, chance in enumerate(probs):
            error = chance - (1.0 if index == truth else 0.0)
            if error == 0.0:
                continue
            row = model._w2[index]
            dh = [d + error * r for d, r in zip(dh, row)]
            row[:] = [r - rate * error * a
                      for r, a in zip(row, hidden)]
            model._b2[index] -= rate * error
        # Скрытый слой: только АКТИВНЫЕ нейроны (relu) — неактивные
        # не имеют градиента. Вклад dx — по СТАРОМУ столбцу, шаг
        # столбца — после (тот же порядок, что у выходов).
        dx = [0.0] * len(window)
        for j, active in enumerate(hidden):
            if not active:
                continue
            column = model._w1[j]
            grad = dh[j]
            moved = rate * grad
            dx = [d + grad * c for d, c in zip(dx, column)]
            column[:] = [c - moved * v for c, v in zip(column, window)]
            model._b1[j] -= moved
        # Вложения позиций: позиция берёт свой градиент из своего
        # куска входа (позиция 0 — последний символ контекста).
        for place, char in enumerate(reversed(context)):
            if place >= _context(model):
                break
            row = model._table[place][model._codes[char]]
            base = place * _emb(model)
            for i, value in enumerate(dx[base:base + _emb(model)]):
                row[i] -= rate * value
        self.pairs += 1

    def unlearn(self, model, context: str, char: str) -> bool:
        """Один ОТРИЦАТЕЛЬНЫЙ шаг: окно -> символ, счёты вниз (ЭТАП 359).

        Столп «Самоулучшение структуры» (проба ДО кода — tools/
        probe359_before.py): ДО этапа модель знала только «шаг вверх» —
        hear/hear_own шагали к услышанному, а приговор сверки догадок
        ПРОМАХ не передавался модели ВООБЩЕ (правда «ж» после цикла
        «вопрос -> догадка -> урок» — ранг 13, счёт -0.188: один урок
        почти не двигает правду, опровергнутые кандидаты живут
        прежними счётами). Порог уверенности невозможен без «неправильно»
        в математике (замкнутый круг 357/358), этап размыкает его:
        производная softmax симметрична — поднимая цель, шаг опускает
        всех остальных; здесь ШАГ НАОБОРОТ: «цель» — ОПРОВЕРГНУТЫЙ
        кандидат (error = chance - 0), все остальные поднимаются,
        кандидат опускается. Скорость и затухание — те же, что у step
        (один ученик, одна валюта шага; противника не победить второй
        математикой). Незнакомый символ/контекст — False (модель его
        не порождала: шаг по чужому — отравление, не учение).
        Вызов — только с хвоста приговора (neurofail.unlearn_words),
        не из живой речи: позитивная учёба (hear/hear_own/teach_text)
        НЕ ЗНАЕТ про этот кирпичик вовсе.
        """
        if char not in model._codes:
            return False
        if any(one not in model._codes for one in context):
            return False
        window = self._input(model, context)
        hidden = self._hidden(model, window)
        scores = self._scores(model, hidden)
        probs = _softmax(scores)
        wrong = model._codes[char]
        rate = LR_START / (1.0 + LR_DECAY * self.pairs)
        # Ошибки выхода: error = chance - 0 у опровергнутого
        # (симметричный шаг step: там error = chance - 1 у правды).
        # Вклад в dh — по СТАРОЙ строке выходов, шаг строки — после
        # (тот же порядок, что у step — честный унисон математики).
        dh = [0.0] * len(model._w1)
        for index, chance in enumerate(probs):
            error = chance if index == wrong else 0.0
            if error == 0.0:
                continue
            row = model._w2[index]
            dh = [d + error * r for d, r in zip(dh, row)]
            row[:] = [r - rate * error * a
                      for r, a in zip(row, hidden)]
            model._b2[index] -= rate * error
        # Скрытый слой: только АКТИВНЫЕ нейроны (relu) — неактивные
        # не имеют градиента; вклад dx — по СТАРОМУ столбцу (как step).
        dx = [0.0] * len(window)
        for j, active in enumerate(hidden):
            if not active:
                continue
            column = model._w1[j]
            grad = dh[j]
            moved = rate * grad
            dx = [d + grad * c for d, c in zip(dx, column)]
            column[:] = [c - moved * v
                         for c, v in zip(column, window)]
            model._b1[j] -= moved
        # Вложения позиций окна: позиция берёт свой градиент из
        # своего куска входа (тот же обход, что у step).
        for place, one in enumerate(reversed(context)):
            if place >= _context(model):
                break
            row = model._table[place][model._codes[one]]
            base = place * _emb(model)
            for i, value in enumerate(dx[base:base + _emb(model)]):
                row[i] -= rate * value
        self.pairs += 1
        return True

    def _input(self, model, context: str) -> List[float]:
        """Вход пары: конкатенация вложений позиций окна.

        Позиция 0 — символ прямо перед целью (самая близкая), позиция
        растёт вглубь истории. Окно короче CONTEXT (начало цепи) —
        дальние позиции нули: короткий контекст честен, вкладов нет.
        Копия куска — срезом (C-уровень; замер сессии этапа 302).
        ЭТАП 307: размеры окна — ДАННЫЕ модели (ёмкость файла),
        не константы: мигрированная модель учится своей глубиной.
        """
        window = [0.0] * (_context(model) * _emb(model))
        for place, char in enumerate(reversed(context)):
            if place >= _context(model):
                break
            base = place * _emb(model)
            window[base:base + _emb(model)] = model._table[place][
                model._codes[char]]
        return window

    def _hidden(self, model, window: List[float]) -> List[float]:
        """Скрытый слой: relu от входного слоя (w1 [скрытый][вход]).

        Скалярные произведения — sum(map(mul, …)) уровня C: ручной
        цикл с индексами вдвое медленнее (замер сессии этапа 302).
        """
        hidden = []
        for column, bias in zip(model._w1, model._b1):
            total = bias + sum(map(mul, window, column))
            hidden.append(total if total > 0.0 else 0.0)
        return hidden

    def _scores(self, model, hidden: List[float]) -> List[float]:
        """Счёты всех символов словаря (dot скрытого слоя и выходов)."""
        scores = [bias + sum(map(mul, row, hidden))
                  for row, bias in zip(model._w2, model._b2)]
        return scores

    # ---- порождение ----

    def best_char(self, model, context: str) -> Optional[str]:
        """Лучший следующий символ контекста: argmax счётов.

        Развязка равных — ПОРЯДОК СЛОВАРЯ (детерминизм: один опыт — одно
        порождение; прецедент — ранжирование кандидатов embedwords).
        Символа из контекста нет в словаре — None: модель честно
        молчит про то, чего не слышала.
        """
        top = self.ranked_chars(model, context, 1)
        return top[0][0] if top else None

    def ranked_chars(self, model, context: str,
                     width: int) -> List[Tuple[str, float]]:
        """Топ-width символов распределения: [(символ, счёт), …] / [].

        ЭТАП 357 (столп «Самоулучшение структуры», хвост ревизии 151
        «сэмплирование вместо argmax»; живая проба ДО кода — tools/
        probe357_before.py, разведки explore357_rank.py): жадный
        argmax порождает мусор ДО сходимости (замер: 30 повторов
        «акула дышит жабрами» — argmax «ааа», а правда «ж» живёт
        на ранге 4 уже с 10 повторов). Луч шириной width читает
        РАСПРЕДЕЛЕНИЕ, а не один его максимум: порождение связки
        (neurovoice._word) обходит кандидатов луча в порядке словаря
        (детерминизм прежний: один опыт — одно порождение), и слова-
        кандидаты решают воротами (резолв/эхо), не счётом — счёт
        НЕРАЗЛИЧИМ до сходимости (замер: счёт правды −0.10 против
        мусора 0.21 на 30 повторах). Пустой словарь / незнакомый
        символ контекста — пустой список (модель молчит про то,
        чего не слышала). Счёты НЕ сортируются обратно: порядок
        словаря — единственная развязка (никакой скрытой
        случайности, прецедент best_char).
        """
        if not model._chars:
            return []
        if any(char not in model._codes for char in context):
            return []
        window = self._input(model, context)
        hidden = self._hidden(model, window)
        scores = self._scores(model, hidden)
        order = sorted(range(len(scores)), key=scores.__getitem__,
                       reverse=True)
        return [(model._chars[index], scores[index])
                for index in order[:width]]
