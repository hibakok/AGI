# -*- coding: utf-8 -*-
"""Сверка «по N»: размер групп против материала примеров (этап 424).

Гигиена потолка 500 строк synpipefit.py (сессия 221; прецедент —
synmake 158, synparse 174, synphantom этой сессии): сверка
«по N» раны 338-«по 3» красного хвоста (зона 3, замер — tools/
probe424_before.py, сцена Г) переехала сюда БЕЗ изменения смысла;
synpipefit зовёт кирпичики одним вызовом.

СУТЬ РАНЫ: «голова N» (захват первых N единиц ОДНОЙ группой)
ложно сходилась с «по N» (ГРУППЫ по N единиц) — на коротком
входе «дом» захват N = 3 равен всей строке, монтаж ложно
проживал и конвейером, и КАРТОЙ. Сверка живёт в fit — её
спрашивает ЛЮБОЙ потребитель (карты, достройки, бутстрапы),
а не только прямая fit_subject.

Кирпичики модуля (вход, выход, функция):

- po_checked(name, examples, subject) -> имя или None: сверка
  «по N» по примерам (группа короче названного размера —
  честный отказ);
- joiner_of_name(name) -> знак групп ответа: конвейер ИЛИ карта
  (знак ГРУПП у карты живёт в теле-конвейере).

Модуль знает только имена конвейеров/карт и их разбор; ни про
консоль, ни про хранение он не знает.
"""
from __future__ import annotations

from typing import List, Optional, Tuple


def po_checked(name: Optional[str],
                examples: List[Tuple[str, str]],
                subject: str) -> Optional[str]:
    """Сверка «по N» — размер групп против материала примеров (424).

    ЭТАП 424 (зона 3 раны 338-«по 3» красного хвоста; замер —
    tools/probe424_before.py, сцена Г): «голова N» (захват первых
    N единиц ОДНОЙ группой) ложно сходилась с «по N» (ГРУППЫ по
    N единиц) — на коротком входе «дом» захват N = 3 равен всей
    строке, монтаж ложно проживал и конвейером, и КАРТОЙ (дверь
    ПЕРЕД достройки: «повтор» удваивает вход, карта несёт тот же
    ложный конвейер внутри имени). Сверка живёт в fit — её
    спрашивает ЛЮБОЙ потребитель (карты, достройки, бутстрапы),
    а не только прямая fit_subject. Правило по ПРИМЕРАМ (материал
    человека, не имя): названо «по N», а какая-то полная группа
    ответа (кроме последней — она бывает короче) не несёт N
    единиц — работа противоречит материалу, честный None.
    Группы читает разбор ответа знаком склейки конвейера
    («д,о,м» -> [«д», «о», «м»]); чужое имя / не названо «по N» /
    ответ пуст — имя живёт прежним порядком.

    СЕССИЯ 222 — ДИАПАЗОН ≠ ГРУППЫ (рана лечения: «вырежи из
    каждого слова с 2 по 4» — «по» ДИАПАЗОНА среза, НЕ группы):
    сверка стреляла на диапазоне (max(2,4) = 4 против групп по 3
    символа — честная карта «карта слово срез символ 2 4 пробел»
    умирала ложным отказом, сцена 334-А). Критерий названности
    групп уточнён по материалу: «по N» — отдельное слово «по»,
    ЗА которым число, ПЕРЕД которым нет «с» и нет числа («с N
    по M» — границы среза, не размер группы; замер — tools/
    probe424_po_range.py).
    """
    if name is None or not _groups_named(subject):
        return name
    from . import numbers, synpipe

    named = numbers.named(subject)
    if not named:
        return name
    joiner = joiner_of_name(name)
    if joiner is None:
        return name  # имя без знака склейки — групп не бывает
    size = max(named)
    for _given, expected in examples:
        if not expected:
            continue
        groups = expected.split(joiner) if joiner else [expected]
        full = [g for g in groups if g]
        if full and any(len(g) < size for g in full[:-1]):
            return None  # группа короче названного размера — подмена
    return name


def _groups_named(subject: str) -> bool:
    """Названы ли ГРУППЫ «по N»: слово «по» + число за ним (424).

    Диапазон «с 2 по 4» исключён: слово «с» или число ПЕРЕД «по»
    — граница среза, не размер группы. Число-слово («по три») —
    материал будущих проб (замер — tools/probe424_po_range.py).
    """
    words = [one.rstrip(",;.") for one in subject.split()]
    for i, word in enumerate(words):
        if word.lower() != "по" or i + 1 >= len(words):
            continue
        if not words[i + 1].isdigit():
            continue  # за «по» не число — не размер группы
        before = words[i - 1].lower() if i > 0 else ""
        if before == "с" or before.isdigit():
            continue  # «с N по M» — диапазон среза, не группы
        return True
    return False


def joiner_of_name(name: str) -> Optional[str]:
    """Знак склейки ПО ПРИМЕНЕНИЮ: конвейер ИЛИ карта (ЭТАП 424).

    Конвейер («конвейер символ , …») — synpipe._parse; карта
    («карта слово … пробел») — synmap._parse, но знак ГРУПП
    ответа у карты живёт в ТЕЛЕ (конвейер применяет склейку
    к каждой единице: «д,о,м» режется запятой тела, не пробелом
    склейки слов карты). Тело карты из ОДНОГО конвейера — знак
    его склейки; тело из врождённых кирпичей — знак склейки
    карты (врождённые кирпичи не режут). Чужое имя — None:
    групп не бывает, сверке нечего сверять.
    """
    from . import synmap, synpipe

    if name.startswith("конвейер"):
        parsed = synpipe._parse(name)
        return None if parsed is None else parsed[2]
    if name.startswith("карта"):
        parsed = synmap._parse(name)
        if parsed is None:
            return None
        _selector, bricks, joiner = parsed
        if len(bricks) == 1 and bricks[0].startswith("конвейер"):
            inner = synpipe._parse(bricks[0])
            if inner is not None:
                return inner[2]  # группы режет тело-конвейер
        return joiner
    return None


def _joiner_of(name: str) -> Optional[str]:
    """Знак склейки конвейера по имени: «,» / None (чужое имя)."""
    from . import synpipe

    parsed = synpipe._parse(name)
    return None if parsed is None else parsed[2]
