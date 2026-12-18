# -*- coding: utf-8 -*-
"""Ёмкость символьного субстрата — данные модели, не константы кода
(этап 307, столп «Порождение смыслом», оставшийся шаг (5) «ЁМКОСТЬ
И ДАЛЬНИЙ ПЕРЕНОС» планов части 11; живая проба ДО кода — tools/
probe307_before.py, заморожена той же сессией).

ДО ЭТАПА ёмкость нейро-модели порождения была захардкожена в код
тремя числами — HIDDEN=40 (скрытый слой), EMB=10 (вложение позиции),
CONTEXT=12 (окно) — и читатель файла при любом несовпадении формы
весов честно выбрасывал модель ЦЕЛИКОМ (проба 307, сцена А: модель,
выучившая имя «мороз» и порождающая «моро» -> «з», после смены
HIDDEN 40 -> 64 читалась ПУСТОЙ — пары 240 -> 0). Практический
смысл: любой будущий подъём ёмкости (который требует столп: кривая
насыщения пробы 307, сцена Б — argmax переворачивается числом пар
на слово, при малом материале порождение молчит) стоил бы
пользователю ВСЕЙ выученной модели при первом же перезапуске. Тот
же разрыв, что у нейро-основы embed до этапа 239, тем же решением:
ЁМКОСТЬ — ДАННЫЕ, смена — МИГРАЦИЕЙ (прецедент embedsize.py).

Честность миграции (та же валюта, что у embedsize этапа 239):

- стартовые значения НЕНОСОВОДИМЫ: копия начала — точно, добор —
  малый симметричный шум (нулевое знание), укорачивание — начало;
- детерминизм: свой линейный конгруэнтный генератор — пересев
  не сдвигает последовательности сеяния новых символов;
- обратная совместимость: файл без полей ёмкости читается
  сегодняшними числами (40/10/12 — эволюция формата, не слом);
  миграция НЕ трогает словарь символов, счётчики и пары — опыт
  переживает подъём ёмкости целиком.

Кирпичики (по методике: вход, выход, функция):

- defaults() -> (hidden, emb, context): стартовая ёмкость НОВОЙ
  модели (сегодняшние числа — поведение до первого файла побитово
  прежнее; рост — решением владельца модели, переживается
  миграцией);
- widen(vector, size) -> вектор новой длины: пересев одного
  вектора (копия начала + малый шум; укорачивание — начало);
- migrate_table(table, emb) -> вложения позиций новой ширины;
- migrate_w1(w1, b1, hidden, emb, context) -> (w1, b1): скрытый
  слой новой ёмкости (строки = hidden, ширина = context * emb,
  разметка блоков — место за местом, как строит _input);
- migrate_w2(w2, hidden) -> выходы новой ширины (строка на символ);
- migrate_context(table, context) -> вложения новых дальних мест
  (ближние места — места 0..context-1 — прежние, дальние — новый
  малый шум, как у нового символа).
"""
from __future__ import annotations

from typing import List, Tuple

# Стартовая ёмкость новой модели — ДАННЫЕ, не константа чужого
# модуля: новые модели рождаются с прежней ёмкостью (поведение до
# первого файла — побитово прежнее), рост — решением владельца.
START_HIDDEN = 40
START_EMB = 10
START_CONTEXT = 12

# Масштаб шума пересева: тот же, каким двигатель сеет новые веса
# (seed_vector даёт [-0.08, 0.08]; пересев — симметричный малый шум
# той же ширины).
SEED_SCALE = 0.08

# Свой генератор миграции: пересев не сдвигает последовательности
# сеяния (тот же принцип, что у _MIGRATE_SEED embedsize). Засев
# сбрасывается на старте каждой миграции (reset) — один файл даёт
# одни мигрированные веса ВСЕГДА (детерминизм: повторная загрузка
# в том же процессе не наследует шум прошлой — та же честность,
# что у двигателя: один порядок опыта — одна модель).
_MIGRATE_SEED = 246801357
_MIGRATE_START = 246801357


def reset() -> None:
    """Сбрасывает засев миграции: каждая миграция — с одного начала."""
    global _MIGRATE_SEED
    _MIGRATE_SEED = _MIGRATE_START


def defaults() -> Tuple[int, int, int]:
    """Стартовая ёмкость новой модели: (hidden, emb, context)."""
    return START_HIDDEN, START_EMB, START_CONTEXT


def _migrate_random() -> float:
    """Малое случайное значение пересева (свой конгруэнтный)."""
    global _MIGRATE_SEED
    _MIGRATE_SEED = (_MIGRATE_SEED * 1103515245 + 12345) % 2147483648
    return (_MIGRATE_SEED / 1073741824.0 - 1.0) * SEED_SCALE


def widen(vector: List[float], size: int) -> List[float]:
    """Пересевает один вектор в новую длину: копия + малый шум."""
    length = len(vector)
    if length == size:
        return list(vector)
    if length > size:
        return list(vector[:size])
    return list(vector) + [_migrate_random()
                           for _ in range(size - length)]


def migrate_table(table: List[List[List[float]]], emb: int
                  ) -> List[List[List[float]]]:
    """Вложения позиций новой ширины (каждая строка — widen)."""
    return [[widen(row, emb) for row in place] for place in table]


def migrate_context(table: List[List[List[float]]], context: int
                    ) -> List[List[List[float]]]:
    """Вложения новых ДАЛЬНИХ мест: ближние — прежние, дальние — шум.

    Место 0 — символ прямо перед целью (ближнее); рост глубины
    добавляет места ВГЛУБЬ истории — новые строки сеются малым
    шумом, как вклад нового символа (нули знали бы слишком много:
    дальнее место молчит, пока опыта нет).
    """
    if len(table) == context:
        return [list(place) for place in table]
    if len(table) > context:
        return [list(place) for place in table[:context]]
    emb = len(table[0][0]) if table and table[0] else 0
    grown = [list(place) for place in table]
    for _ in range(context - len(table)):
        grown.append([[_migrate_random() for _ in range(emb)]
                      for _ in range(len(table[0]))] if table else [])
    return grown


def migrate_w1(w1: List[List[float]], b1: List[float], hidden: int,
               emb: int, context: int, old_emb: int, old_context: int
               ) -> Tuple[List[List[float]], List[float]]:
    """Скрытый слой новой ёмкости: строки = hidden, ширина = блоки.

    Ширина строки — сцепление вложений МЕСТ по порядку _input
    (место 0 — ближнее, блок за блоком; base = place*emb): смена
    emb пересеивает каждый блок (копия + малый шум), смена context
    добавляет новые дальние блоки малым шумом (нули знали бы
    меньше, чем новое место), укорачивание — ближние блоки.
    Рост hidden добавляет строки малым шумом (новые нейроны —
    как стартовые), сдвиги b1 добираются нулями. old_emb /
    old_context — прежняя ёмкость файла (без неё разметку блоков
    не прочитать).
    """
    width = emb * context
    rebuilt: List[List[float]] = []
    for row in w1[:hidden]:
        parts: List[float] = []
        for place in range(context):
            if place < old_context and old_emb:
                block = row[place * old_emb:(place + 1) * old_emb]
                parts += widen(block, emb)
            else:
                parts += [_migrate_random() for _ in range(emb)]
        rebuilt.append(parts)
    while len(rebuilt) < hidden:
        rebuilt.append([_migrate_random() for _ in range(width)])
    biases = list(b1[:hidden]) + [0.0] * max(0, hidden - len(b1))
    return rebuilt, biases[:hidden]
