# -*- coding: utf-8 -*-
"""Хранение нейро-основы опыта: файл data/embed.json (этап 179).

Вынесено из embed.py по потолку строк методики (гигиена этапа 179;
прецедент — storage.py, вынесенный из memory.py): модель живёт
в своём модуле, хранение — в своём, и они не знают внутренностей
друг друга — хранилищу передают данные и ОЖИДАЕМЫЕ параметры
(размерность, потолок словаря), чужой формат честно отбрасывается.

Формат файла: {"dim": D, "vocab": [слова], "in": [[векторы]],
"out": [[векторы]], "follows": {слово: {слово: встречи}},
счётчики (в том числе "sense" — события восприятия, этап 181;
"own" — {hits, tried, total} модель себя, этап 187: слияние
selfpredict в нейро-основу; старый файл с целым "own" читается
нулями — эволюция формата, не слом)}. Веса при записи квантуются
четырьмя знаками (честная потеря точности названа: файл — сотни
килобайт при полном словаре). Битый JSON, чужая размерность, чужой
формат — пустая модель: потеря файла не роняет программу, худшее —
нейро-основа выучится заново из живой речи (тихие ошибки, прецедент
— все хранилища). Отсутствующие счётчики старого файла читаются
нулями (эволюция формата, не слом).
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional

from ..system import files
from ..system.files import PathLike

# Потолок слов удивления, принимаемый из файла (этап 182): тот же
# потолок, что живой оборот модели (embed.EMBED_CURIOUS_CAP); число
# продублировано здесь, чтобы хранилище не лезло в модуль модели
# (изоляция ветвей: хранилище знает ФОРМАТ, модель — ПОВЕДЕНИЕ).
_CURIOUS_CAP = 256


def save(path: PathLike, words: List[str], vec_in: List[List[float]],
         vec_out: List[List[float]], follows: Dict[str, Dict[str, int]],
         hits: int, tried: int, total: int, pairs: int,
         sense: int = 0, own: Optional[Dict[str, int]] = None,
         curious: Optional[Dict[str, int]] = None) -> None:
    """Пишет модель атомарно (временный файл -> замена цели).

    Квантование четыре знака держит файл компактным; запись редко
    (лень FLUSH_EVERY в embed.py), и её стоимость не входит в живой
    оборот реплики. Неудача тихая: модель живёт дальше в ОЗУ.
    Поле "curious" — слова удивления нейро-основы (этап 182, шаг 4
    столпа «Обучаемая основа»: ошибка предсказания как голос
    любопытства); поле "own" — счётчики модели себя (этап 187):
    {hits, tried, total}; старый файл без полей читается пустым.
    """
    files.write_text(
        path,
        json.dumps({
            "dim": len(vec_in[0]) if vec_in else 0,
            "vocab": words,
            "in": [[round(value, 4) for value in row] for row in vec_in],
            "out": [[round(value, 4) for value in row] for row in vec_out],
            "follows": {word: dict(row) for word, row in follows.items()},
            "hits": hits, "tried": tried, "total": total, "pairs": pairs,
            "own": dict(own) if own else {"hits": 0, "tried": 0,
                                          "total": 0},
            "sense": sense,
            "curious": dict(curious) if curious else {}},
            ensure_ascii=False, sort_keys=True))


def load(path: PathLike, dim: int,
         vocab_cap: int) -> Dict:
    """Читает модель: слова, векторы, индекс продолжений, счётчики.

    Ожидаемые параметры передаёт модель (dim, vocab_cap): файл другой
    размерности или словарь сверх потолка — пустая модель (чужой
    формат честно отбрасывается, а не чинится наугад).
    """
    raw = files.read_text(path)
    if raw is None:
        return empty()
    try:
        data = json.loads(raw)
    except ValueError:  # битый JSON
        return empty()
    if not isinstance(data, dict) or data.get("dim") != dim:
        return empty()
    words = data.get("vocab")
    if not isinstance(words, list) or len(words) > vocab_cap:
        return empty()
    words = [word for word in words if isinstance(word, str)]
    vec_in = _vectors(data.get("in"), len(words), dim)
    vec_out = _vectors(data.get("out"), len(words), dim)
    if vec_in is None or vec_out is None:
        return empty()
    follows: Dict[str, Dict[str, int]] = {}
    raw_follows = data.get("follows")
    if isinstance(raw_follows, dict):
        for word, row in raw_follows.items():
            if isinstance(word, str) and isinstance(row, dict) and all(
                    isinstance(other, str)
                    and isinstance(count, int)
                    and not isinstance(count, bool) and count >= 0
                    for other, count in row.items()):
                follows[word] = dict(row)
    counters = {}
    for name in ("hits", "tried", "total", "pairs", "sense"):
        value = data.get(name)
        if isinstance(value, int) and not isinstance(value, bool) \
                and value >= 0:
            counters[name] = value
    # Счётчики модели себя (этап 187): {hits, tried, total} — целые
    # числа; старое поле-число (тихая учёба этапа 179) и чужой мусор
    # читаются нулями (эволюция формата, не слом).
    own = {"hits": 0, "tried": 0, "total": 0}
    raw_own = data.get("own")
    if isinstance(raw_own, dict):
        for name in ("hits", "tried", "total"):
            value = raw_own.get(name)
            if isinstance(value, int) and not isinstance(value, bool) \
                    and value >= 0:
                own[name] = value
    # Слова удивления (этап 182): {слово: промахов} — целые числа,
    # потолок EMBED_CURIOUS_CAP честен и файлу (чужой мусор
    # отбрасывается, как у curiosity таблиц этапа 171).
    curious: Dict[str, int] = {}
    raw_curious = data.get("curious")
    if (isinstance(raw_curious, dict)
            and len(raw_curious) <= _CURIOUS_CAP):
        for word, count in raw_curious.items():
            if (isinstance(word, str) and isinstance(count, int)
                    and not isinstance(count, bool) and count >= 0):
                curious[word] = count
    return {"words": words, "vec_in": vec_in, "vec_out": vec_out,
            "follows": follows,
            "hits": counters.get("hits", 0),
            "tried": counters.get("tried", 0),
            "total": counters.get("total", 0),
            "pairs": counters.get("pairs", 0),
            "own": own,
            "sense": counters.get("sense", 0),
            "curious": curious}


def empty() -> Dict:
    """Пустая модель (битый файл, первого запуска, чужого формата)."""
    return {"words": [], "vec_in": [], "vec_out": [], "follows": {},
            "hits": 0, "tried": 0, "total": 0, "pairs": 0,
            "own": {"hits": 0, "tried": 0, "total": 0},
            "sense": 0, "curious": {}}


def _vectors(source, size: int,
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
