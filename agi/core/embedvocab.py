# -*- coding: utf-8 -*-
"""Словарь и жеребьёвка нейро-основы: завод слов, генераторы (этап 179).

Вынесено из embedtrain.Trainer по потолку строк методики (гигиена
этапа 281 — прецедент embednext, вынесенный из step тем же столпом):
ДИСКРЕТНАЯ часть двигателя — словарь и детерминированные генераторы
пространств имён — живёт здесь, градиентная математика — в двигателе.

Кирпичики модуля (по методике: вход, выход, функция):

- remember(trainer, model, word) — заводит слово малыми случайными
  векторами; False — потолок словаря. Векторы НЕ нулевые: при нулевой
  инициализации градиент пары нулев всюду (холодный старт, находка
  smoke-пробы этапа 179). Внутреннее слово сеется ВНУТРЕННИМ
  генератором (изоляция пространств имён, этап 188).
- random_index(trainer, model, internal) — номер случайного слова
  СВОЕГО пространства имён (None — слов нет); детерминизм — свой
  конгруэнтный генератор (никакого системного random: один порядок
  опыта — одно обучение).

Тренер (embedtrain.Trainer) передаётся утённой типизацией: атрибуты
_rng, _internal_rng, _cache_size, _public_idx, _internal_idx и методы
_seed_vector/_next_random/_refresh. Модуль не знает ни консоли,
ни файлов.
"""
from __future__ import annotations

from typing import List, Optional




def remember(trainer, model, word: str) -> bool:
        """Заводит слово малыми случайными векторами; False — потолок.

        Векторы НЕ нулевые: при нулевой инициализации градиент пары
        нулев всюду (скрытый слой и выходной вектор гасят друг друга —
        холодный старт, находка smoke-пробы этапа). Малые значения даёт
        свой детерминированный генератор — внутреннее слово сеется
        ВНУТРЕННИМ генератором (публичная последовательность примеров
        не расходуется — изоляция пространств имён, этап 188).
        """
        from .embedtrain import _dim, _is_internal  # поздний: без цикла
        if word in model._vocab:
            return True
        dim = _dim(model)
        if len(model._words) >= model.vocab_cap:
            return False
        model._vocab[word] = len(model._words)
        model._words.append(word)
        internal = _is_internal(word)
        model._vec_in.append(trainer._seed_vector(dim, internal))
        model._vec_out.append(trainer._seed_vector(dim, internal))
        return True

def _seed_vector(trainer, dim: int,
                     internal: bool = False) -> List[float]:
        """Малый стартовый вектор (равномерно в [-SCALE, SCALE]) —
        своим генератором пространства имён."""
        scale = 0.5 / dim
        row = []
        for _ in range(dim):
            row.append((trainer._next_random(internal) / 1073741824.0
                        - 1.0) * scale)
        return row

def _next_random(trainer, internal: bool = False) -> int:
        """Следующее число своего конгруэнтного генератора (состояние
        живёт в атрибуте — генераторы пространств имён независимы)."""
        if internal:
            trainer._internal_rng = (trainer._internal_rng * 1103515245
                                  + 12345) % 2147483648
            return trainer._internal_rng
        trainer._rng = (trainer._rng * 1103515245 + 12345) % 2147483648
        return trainer._rng

def random_index(trainer, model,
                      internal: bool = False) -> Optional[int]:
        """Номер случайного слова СВОЕГО пространства имён (свой
        конгруэнтный генератор).

        None — слов этого пространства нет. Публичная последователь-
        ность примеров не расходуется внутренними парами (и наоборот):
        пространства имён не вмешиваются в чужое обучение (гигиена
        этапа 188). Детерминизм: один и тот же порядок опыта даёт одно
        и то же обучение (никакого системного random — проверки и
        золото не должны дрожать). Публичная жеребьёвка идёт
        по числу публичных слов — как до слияния само-моделей:
        речь и ответы учатся прежней траекторией.
        """
        trainer._refresh(model)
        if internal:
            if not trainer._internal_idx:
                return None
            return trainer._internal_idx[
                trainer._next_random(True) % len(trainer._internal_idx)]
        if not trainer._public_idx:
            return None
        return trainer._public_idx[trainer._next_random(False)
                                % len(trainer._public_idx)]

def _refresh(trainer, model) -> None:
        """Перестраивает кэши индексов слов, если словарь вырос.

        Словарь только растёт (remember дописывает) — сверка размера
        дешевле пересборки; перестройка O(словарь) случается раз
        на новое слово, не раз на пару.
        """
        from .embedtrain import _is_internal  # поздний: без цикла
        if len(model._words) == trainer._cache_size:
            return
        trainer._cache_size = len(model._words)
        trainer._public_idx = [index for index, word in enumerate(model._words)
                            if not _is_internal(word)]
        trainer._internal_idx = [index for index, word
                              in enumerate(model._words)
                              if _is_internal(word)]

