# -*- coding: utf-8 -*-
"""Чтение индексов модели из файла: лестница словарей (этап 300).

Вынесено из embedstore.py по потолку строк методики (гигиена этапа
300, прецедент — causetext.py этапа 274, twintail.py этапа 278):
валидаторы индексов — отдельная семья кирпичиков чтения, ей тесно
в хранилище, чей потолок 500 строк упёрся этапом 300 (поле
«qseams»). Все валидаторы живут здесь; embedstore зовёт их одним
списком импорта, договор прежний: чужой мусор и старый файл без
поля читаются честной пустотой (эволюция формата, не слом).

Кирпичики модуля (по методике: вход, выход, функция):

- pairs(raw) -> {слово: {слово: int}} — индекс продолжений/преемников
  (этапы 179/276) и ВОПРОСНОГО СЕМЕНИ (этап 285: та же лестница
  уровней — двухуровневый словарь встреч);
- pair_pairs(raw) -> трёхуровневый — ПАРНЫЕ преемники (этап 281)
  и ВОПРОСНЫЙ ШОВ конца вида (этап 300: {слово вопроса: {знак
  конца вида: {первое слово: встречи}}} — та же лестница, уровень
  в уровень);
- ask_pairs(raw) -> четырёхуровневый — ВОПРОСНЫЕ преемники (этап
  282, с DEEP-слотом четвёртого уровня внутри);
- first_pairs(raw) -> двухуровневый — ВОПРОСНЫЙ ВИД (этап 287)
  и ВОПРОСНАЯ ФОРМА (этап 295);
- vectors(source, size, dim) -> [номер][dim] / None — матрица
  векторов (чужой формат — пустая модель);
- measure(source) -> {hits, tried, total} — счётчики само-моделей
  (этапы 187–189);
- pair_value(value) — ведро пары: int ИЛИ словарь DEEP-слота
  (этап 293: ключ окна живёт внутри ведра тройного ключа).

Модуль знает только формат файла (чистые функции над словарями
json); ни про модель, ни про поведение, ни про пути он не знает —
хранилище решает, какие поля какому индексу принадлежат.
"""
from __future__ import annotations

from typing import Dict, List, Optional


def pair_value(value):
    """Честное значение ведра пары: int ИЛИ словарь DEEP-слота.

    ЭТАП 293 (ключ окна embedq3): ведро тройного ключа несёт
    {цель: int, DEEP: {ключ глубины: {цель: int}}} — глубокий ключ
    различает повторные окна четвёртым словом И предмет слова
    вопроса (починка этапа 293: развязка предмета живёт в ключе
    глубины). Валидация принимает оба вида: int — как прежде;
    словарь — двухуровневые {строка: {строка: int}} (цели
    с встречами), чужой мусор — не ведро вовсе.

    (Переехала из embedstore.py гигиеной этапа 300; переименована
    из _pair_value в публичное имя — семья чтения живёт здесь.)
    """
    if isinstance(value, int) and not isinstance(value, bool) \
            and value >= 0:
        return value
    if isinstance(value, dict):
        deep: Dict[str, Dict[str, int]] = {}
        for key, inner in value.items():
            if not isinstance(key, str) or not isinstance(inner, dict):
                continue
            clean: Dict[str, int] = {}
            for head, meet in inner.items():
                if isinstance(head, str) and isinstance(meet, int) \
                        and not isinstance(meet, bool) and meet >= 0:
                    clean[head] = meet
            if clean:
                deep[key] = clean
        return deep
    return None


def pairs(raw) -> Dict[str, Dict[str, int]]:
    """Индекс пар {слово: {слово: встречи}} из файла: продолжения
    (этап 179) и преемники (этап 276) — один формат, одна проверка.

    Целые неотрицательные встречи, строки-ключи; чужой мусор и
    старый файл без поля читаются честной пустотой (эволюция
    формата, не слом). ЭТАП 293: ведро несёт int ИЛИ DEEP-словарь
    (ключ окна embedq3 — глубокие ключи повторных окон) — значение
    валидирует pair_value (одна проверка на оба вида).

    (Переехала из embedstore.py гигиеной этапа 300; договор
    прежний — переименована из _pairs в публичное имя.)
    """
    result: Dict[str, Dict[str, int]] = {}
    if isinstance(raw, dict):
        for word, row in raw.items():
            if not isinstance(word, str) or not isinstance(row, dict):
                continue
            clean = {}
            for head, value in row.items():
                if not isinstance(head, str):
                    continue
                checked = pair_value(value)
                if checked is not None:
                    clean[head] = checked
            if clean:
                result[word] = clean
    return result


def pair_pairs(raw) -> Dict[str, Dict[str, Dict[str, int]]]:
    """Индекс ПАРНЫХ преемников из файла (этап 281, развязка повторов).

    {предшественник: {слово: {СЛЕДУЮЩЕЕ: встречи}}} — трёхуровневый
    словарь, каждая встреча — целое неотрицательное число, ключи —
    строки; чужой мусор и старый файл без поля читаются честной
    пустотой (эволюция формата, не слом — тот же договор, что у
    pairs, на уровень глубже). ЭТАП 300: той же лестницей читается
    ВОПРОСНЫЙ ШОВ конца вида — {слово вопроса: {знак конца вида:
    {первое слово: встречи}}} (embedqfirst, поле «qseams»).
    """
    pair_pairs_map: Dict[str, Dict[str, Dict[str, int]]] = {}
    if isinstance(raw, dict):
        for word, part in raw.items():
            if not isinstance(word, str) or not isinstance(part, dict):
                continue
            inner = pairs(part)
            if inner:
                pair_pairs_map[word] = inner
    return pair_pairs_map


def ask_pairs(raw) -> Dict[str, Dict[str, Dict[str, Dict[str, int]]]]:
    """Индекс ВОПРОСНЫХ преемников из файла (этап 282, связь с вопросом).

    {слово вопроса: {предшественник: {слово: {СЛЕДУЮЩЕЕ: встречи}}}}
    — четырёхуровневый словарь, каждая встреча — целое
    неотрицательное число, ключи — строки; чужой мусор и старый
    файл без поля читаются честной пустотой (эволюция формата,
    не слом — тот же договор, что у pair_pairs, на уровень глубже).
    """
    ask_pairs_map: Dict[str, Dict[str, Dict[str, Dict[str, int]]]] = {}
    if isinstance(raw, dict):
        for ask, part in raw.items():
            if not isinstance(ask, str) or not isinstance(part, dict):
                continue
            inner = pair_pairs(part)
            if inner:
                ask_pairs_map[ask] = inner
    return ask_pairs_map


def first_pairs(raw) -> Dict[str, Dict[str, int]]:
    """Индекс ВОПРОСНОГО СЕМЕНИ из файла (этап 285, стык вида).

    {слово вопроса: {первое слово ответа: встречи}} — двухуровневый
    словарь, каждая встреча — целое неотрицательное число, ключи —
    строки; чужой мусор и старый файл без поля читаются честной
    пустотой (эволюция формата, не слом — тот же договор, что у
    pairs, уровень в уровень). ЭТАП 300: той же лестницей читаются
    ВОПРОСНЫЙ ВИД (этап 287, поле «qkinds») и ВОПРОСНАЯ ФОРМА
    (этап 295, поле «fforms»).
    """
    first_pairs_map: Dict[str, Dict[str, int]] = {}
    if isinstance(raw, dict):
        for ask, row in raw.items():
            if not isinstance(ask, str) or not isinstance(row, dict):
                continue
            clean: Dict[str, int] = {}
            for head, meet in row.items():
                if isinstance(head, str) and isinstance(meet, int) \
                        and not isinstance(meet, bool) and meet >= 0:
                    clean[head] = meet
            if clean:
                first_pairs_map[ask] = clean
    return first_pairs_map


def measure(source) -> Dict[str, int]:
    """Счётчики меры само-модели из файла: {hits, tried, total}.

    Целые неотрицательные числа; чужой мусор и старые форматы
    читаются нулями (тихие ошибки, прецедент — все хранилища).
    """
    counters = {"hits": 0, "tried": 0, "total": 0}
    if isinstance(source, dict):
        for name in ("hits", "tried", "total"):
            value = source.get(name)
            if isinstance(value, int) and not isinstance(value, bool) \
                    and value >= 0:
                counters[name] = value
    return counters


def vectors(source, size: int,
            dim: int) -> Optional[List[List[float]]]:
    """Матрица векторов из файла: [номер][dim] или None (чужой формат)."""
    if not isinstance(source, list) or len(source) != size:
        return None
    rows = []
    for row in source:
        if not isinstance(row, list) or len(row) != dim:
            return None
        if not all(isinstance(value, (int, float))
                   and not isinstance(value, bool) for value in row):
            return None
        rows.append([float(value) for value in row])
    return rows
