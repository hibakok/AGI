# -*- coding: utf-8 -*-
r"""ПАРА ЗАМЕНЫ — ворота слов и списки единиц (гигиена потолка 500
строк этапа 351: кирпичики пары вынесены из agi/core/synpipe.py
без изменения смысла; прецедент — synpipeaxes.py: одна валюта —
один модуль).

Кирпичики (по методике: вход, выход, функция):

- _pair_words(source, target) -> bool — ворота одиночной пары:
  \w-слова длиннее одной буквы, не цифры (одиночные буквы —
  валюта семьи synreplace 315);
- _literal(word) -> str — литерал код-ЛЯМБДЫ (ворота гарантируют
  безопасность строки);
- _pairs_code(sources, targets) -> str — словарь пар литералами;
- _pair_parts(parts) -> (списки) / None — разбор токенов «замена …»
  имени точки (зеркало сборки _op_tokens);
- _split_units(words) -> список — связка «и» режет список единиц.

Модуль — чистые строки: ни про консоль, ни про состояние, ни
про соседние модули он не знает (MAX_LIST/LINK_WORD берёт
у осей synpipeaxes).
"""
from __future__ import annotations

from .synpipeaxes import LINK_WORD, MAX_LIST


def _pair_words(source: str, target: str) -> bool:
    r"""Пара замены — два \w-СЛОВА из БОЛЬШЕЙ одной буквы (этап 348).

    Ворота пары единиц: только \w-токены (буквы/цифры/подчёрк —
    слова единиц разреза), НЕ одиночные буквы (одиночная буква —
    валюта семьи synreplace «замени {буква} на {буква}», этап
    315: роды не спорят), НЕ цифры-токены (число — валюта
    операций «голова/повтор», грамматика имени читается
    человеком). Кавычки/слэш не проходят в код-ЛЯМБДУ, но
    \w-ворота их отсекают сами (не \w — не пара). ЭТАП 351:
    ворота работают на КАЖДОЙ единице списков пары — одиночная
    буква «и» связкой жива в ИМЕНИ, единицей списка не бывает.
    """
    return all(one and len(one) >= 2 and not one.isdigit()
               and all(char.isalnum() or char == "_"
                       for char in one)
               for one in (source, target))


def _literal(word: str) -> str:
    r"""Слово пары -> литерал кода-ЛЯМБДЫ (этап 348).

    \w-ворота _pair_words гарантируют, что кавычка/слэш в слово
    не попадут (код строится строкой); литерал — просто в кавычках.
    """
    return "'{}'".format(word)


def _pairs_code(sources, targets) -> str:
    r"""СПИСОК пар замены -> литерал словаря код-ЛЯМБДЫ (этап 351).

    Пара замены несёт СПИСКИ единиц («замена дом и кот на лес
    и пёс»): словарь {что: на-что} строится теми же литералами
    _literal (ворота _pair_words уже отсекли кавычки/слэш —
    код-ЛЯМБДА собирается строкой). Повторы-что в списках
    допустимы (дубликат по ключу словарём молча берёт последнюю).
    """
    return "{{{}}}".format(", ".join(
        "{}: {}".format(_literal(one), _literal(two))
        for one, two in zip(sources, targets)))


def _pair_parts(parts):
    r"""Токены «замена …» -> (список-что, список-на-что) / None.

    ЭТАП 348: одиночная пара — «замена дом лес», списки по ОДНОЙ
    единице, БЕЗ связок (имя побитово прежнее). ЭТАП 351: списки
    НЕСКОЛЬКИХ единиц — «замена дом и кот на лес и пёс»:
    разделитель единиц — LINK_WORD («и»), списки делит «на».
    Списки ОБЯЗАНЫ быть одной длины (единице-что_i нужна
    единица-на-что_i), каждая единица — \w-слово длиннее одной
    буквы, не цифра-токен (ворота _pair_words на каждый
    элемент); потолок MAX_LIST на каждый список. Разбор —
    ЗЕРКАЛО сборки (_op_tokens строит те же списки теми же
    разделителями; у одиночной пары связок нет — и в имени нет).
    """
    if "на" in parts:
        cut = parts.index("на")
        sources, targets = parts[:cut], parts[cut + 1:]
        if len(sources) < 2 or len(targets) < 2:
            return None  # «на» живёт только у списков (348 — слитно)
    else:
        if len(parts) != 2:
            return None  # одиночная пара 348 — ровно два слова
        sources, targets = parts[:1], parts[1:]
    if not sources or not targets \
            or len(sources) != len(targets) \
            or len(sources) > MAX_LIST:
        return None
    sources = _split_units(sources)
    targets = _split_units(targets)
    for one in sources + targets:
        if not _pair_words(one, "дом"):  # ворота на каждый элемент
            return None
    return sources, targets


def _split_units(words) -> list:
    r"""Слова с разделителем «и» -> единицы списка (этап 351).

    «дом и кот» -> [дом, кот]: связка LINK_WORD режет список
    единиц; одиночная часть без связки — список одной единицы.
    «и» на краю — не список (граница): возвращает пустоту.
    """
    units = []
    for word in words:
        if word == LINK_WORD:
            if not units:
                return []  # «и» на краю — не список (граница)
            units.append(None)  # разделитель — заглушка, ниже режется
        else:
            units.append(word)
    out: list = []
    chunk: list = []
    for one in units:
        if one is None:
            out.extend(chunk)
            chunk = []
        else:
            chunk.append(one)
    out.extend(chunk)
    return out
