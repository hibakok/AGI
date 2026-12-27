"""Долговременное хранение фактов: словарь ↔ файл JSON.

Чтение и запись идут только через system/files. При любой неприятности
(нет файла, нет прав, битый JSON, не тот формат) функции возвращают
пустую память или False — программа не падает.
"""
from __future__ import annotations

import json
from typing import Dict, List, Tuple

from ..system import files
from ..system.files import PathLike
from . import factkind


def load_facts(path: PathLike) -> Dict[str, str]:
    """Читает факты из JSON-файла.

    Возвращает словарь «ключ = значение» (виды знания отбрасываются —
    уроках и правилах их нет, а памяти достаточно значений; полный
    формат с видами — load_facts_kinds). Пустой словарь — если файла
    нет, читать нельзя, содержимое — не JSON или не словарь строк.
    Никогда не бросает исключений.
    """
    facts: Dict[str, str] = {}
    for key, (value, _kind) in load_facts_kinds(path).items():
        facts[key] = value
    return facts


def save_facts(path: PathLike, facts: Dict[str, str]) -> bool:
    """Сохраняет факты в JSON-файл (без видов знания).

    Совместимость: старый формат «ключ = значение» (все факты —
    факты пользователя). Пишет этап 49 только для мест, где выводов
    нет (например, правила); память фактов пишет save_facts_kinds.
    Ключи сортируются по алфавиту, кириллица пишется как есть (файл
    можно читать человеку). True — удалось, False — нет.
    """
    text = json.dumps(facts, ensure_ascii=False, sort_keys=True, indent=2)
    return files.write_text(path, text)


def load_facts_kinds(path: PathLike) -> Dict[str, Tuple[str, str]]:
    """Читает факты с видами знания: «ключ -> (значение, вид)» (этап 49).

    Вид знания — «факт» (пользователь), «вывод» (сам Агни, ступень R1)
    или «из разговора» (обычное высказывание, этап 57 — ступень R5):
    в данных вид помечен и честно отличается от остальных. Формат
    файла — словарь «ключ -> значение» (старый, весь — факты) или
    «ключ -> {"значение": …, "вид": …}» (новый; вид пишется только
    у не-фактов, факты остаются строками — файлы пользователя
    не меняются без нужды). Чужой вид читается как «факт» (factkind.
    normalize): битая или чужая строка не превращает память
    пользователя в вывод. Пустой словарь — файла нет / читать нельзя /
    не JSON / не словарь. Никогда не бросает исключений.
    """
    raw = files.read_text(path)
    if raw is None:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:  # битый JSON
        return {}
    if not isinstance(data, dict):
        return {}
    facts: Dict[str, Tuple[str, str]] = {}
    for key, entry in data.items():
        if not isinstance(key, str):
            continue
        if isinstance(entry, str):
            # Старый формат: строка — факт пользователя.
            facts[key] = (entry, factkind.FACT)
            continue
        if (isinstance(entry, dict) and isinstance(entry.get("значение"), str)
                and isinstance(entry.get("вид"), str)):
            # Новый формат: словарь со значением и видом знания.
            facts[key] = (entry["значение"], factkind.normalize(entry["вид"]))
    return facts


def save_facts_kinds(path: PathLike,
                     facts: Dict[str, Tuple[str, str]]) -> bool:
    """Сохраняет факты с видами знания (этап 49): не-факт помечен, факт — строка.

    Зеркало load_facts_kinds: факт пользователя пишется строкой (как
    раньше — старая версия программы прочитает его как факт), вывод
    Агни и знание «из разговора» (этап 57) — словарем «{"значение": …,
    "вид": …}». Ключи сортируются по алфавиту, кириллица пишется как
    есть. True — удалось, False — нет (нет прав на запись).
    """
    data = {}
    for key, (value, kind) in facts.items():
        if factkind.normalize(kind) != factkind.FACT:
            data[key] = {"значение": value, "вид": factkind.normalize(kind)}
        else:
            data[key] = value
    text = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2)
    return files.write_text(path, text)


def load_records(path: PathLike) -> List[list]:
    """Читает из JSON-файла список записей (например, целей).

    Возвращает список списков. Пустой список — если файла нет, читать
    нельзя, содержимое — не JSON или не список. Элементы не проверяются:
    их разбор — дело вызывающего (см. core/goals.py, _parse_record).
    Никогда не бросает исключений.
    """
    text = files.read_text(path)
    if text is None:
        return []
    try:
        data = json.loads(text)
    except ValueError:  # битый JSON
        return []
    if not isinstance(data, list):
        return []
    # В дело идут только сами записи-списки; остальное молча отбрасывается.
    return [record for record in data if isinstance(record, list)]


def load_pairs(path: PathLike) -> Dict[str, Dict[str, int]]:
    """Читает взвешенные пары понятий: «слово -> {слово: вес}» (этап 150).

    Формат ассоциативного поля (core/field.py): часть речи живёт
    в файле как словарь словарей целых весов. Пустой словарь — файла
    нет / читать нельзя / не JSON / не словарь / не целые веса: битое
    не превращается в выдуманные связи. Никогда не бросает исключений.
    """
    raw = files.read_text(path)
    if raw is None:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:  # битый JSON
        return {}
    if not isinstance(data, dict):
        return {}
    pairs: Dict[str, Dict[str, int]] = {}
    for key, row in data.items():
        if not isinstance(key, str) or not isinstance(row, dict):
            continue
        clean = {}
        for other, weight in row.items():
            if isinstance(other, str) and isinstance(weight, int):
                clean[other] = weight
        if clean:
            pairs[key] = clean
    return pairs


def save_pairs(path: PathLike, pairs: Dict[str, Dict[str, int]]) -> bool:
    """Сохраняет взвешенные пары понятий в JSON-файл (этап 150).

    Зеркало load_pairs: ключи и вложенные слова сортируются по алфавиту
    (детерминизм файла — один опыт даёт один файл), кириллица пишется
    как есть, отступ 2 — файл можно читать человеку. True — удалось,
    False — нет.
    """
    data = {key: dict(sorted(row.items()))
            for key, row in sorted(pairs.items()) if row}
    text = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2)
    return files.write_text(path, text)


def load_facts_stamped(path: PathLike) -> Dict[str, Tuple[str, str, int]]:
    """Читает факты с видами и номерами встреч: «ключ -> (значение,
    вид, порядок)» (этап 451).

    Номер встречи — целое число, которое память штампует каждой
    не-факт записи («порядок»: 1, 2, … — номер услышанного события);
    его читает хронология рассказа (storytell сортирует события
    героя по номерам). Формат файла — прежние два («ключ -> строка»
    и «ключ -> {"значение": …, "вид": …}») плюс третий: не-факт
    запись может нести «порядок». Честная эволюция: поле «порядок»
    отсутствует — номер 0 («неизвестен», старый файл до этапа 451);
    чужое значение (не число) — тем же честным 0. Пустой словарь —
    файла нет / читать нельзя / не JSON / не словарь. Никогда не
    бросает исключений.
    """
    raw = files.read_text(path)
    if raw is None:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:  # битый JSON
        return {}
    if not isinstance(data, dict):
        return {}
    facts: Dict[str, Tuple[str, str, int]] = {}
    for key, entry in data.items():
        if not isinstance(key, str):
            continue
        if isinstance(entry, str):
            # Старый формат: строка — факт пользователя (номера нет).
            facts[key] = (entry, factkind.FACT, 0)
            continue
        if (isinstance(entry, dict) and isinstance(entry.get("значение"), str)
                and isinstance(entry.get("вид"), str)):
            order = entry.get("порядок", 0)
            if not isinstance(order, int) or isinstance(order, bool) \
                    or order < 0:
                order = 0  # чужое значение — «неизвестен», не слом
            facts[key] = (entry["значение"],
                          factkind.normalize(entry["вид"]), order)
    return facts


def save_facts_stamped(path: PathLike,
                       facts: Dict[str, Tuple[str, str, int]]) -> bool:
    """Сохраняет факты с номерами встреч (этап 451): не-факт несёт
    «порядок», факт — строка, как раньше.

    Зеркало load_facts_stamped: вид «факт» пишется строкой (старая
    версия программы прочитает его фактом), не-факт — словарём
    «{"значение": …, "вид": …, "порядок": N}» (старая версия молча
    не заметит нового поля — эволюция, не слом). Номер 0 (неизвестен)
    честно НЕ пишется: старый файл не обрезается под новый формат.
    Ключи сортируются по алфавиту (детерминизм файла), кириллица —
    как есть. True — удалось, False — нет.
    """
    data = {}
    for key, (value, kind, order) in facts.items():
        if factkind.normalize(kind) != factkind.FACT:
            entry = {"значение": value, "вид": factkind.normalize(kind)}
            if order > 0:
                entry["порядок"] = order
            data[key] = entry
        else:
            data[key] = value
    text = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2)
    return files.write_text(path, text)


def save_records(path: PathLike, records: List[list]) -> bool:
    """Сохраняет список записей в JSON-файл (по одному на строке).

    Кириллица пишется как есть, отступ 2 — файл можно читать человеку.
    True — удалось, False — нет. Импортируется вместе с load_records
    (см. core/goals.py).
    """
    text = json.dumps(records, ensure_ascii=False, indent=2)
    return files.write_text(path, text)
