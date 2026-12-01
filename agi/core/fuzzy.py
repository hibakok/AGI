"""Нечёткое совпадение фраз: расстояние Левенштейна (этап 11).

Кирпичик «лёгкого обобщения уроков» docs/ROADMAP.md. Урок «доброе утро»
должен сработать и на «доброе утро!» с опечаткой в одном-двух символах.
Расстояние Левенштейна — минимальное число правок (вставка, удаление,
замена), превращающее одну строку в другую; считаем его классическим
динамическим программированием с двумя строками буфера (лентой).

Модуль маленький и самостоятельный (как core/text.py): не знает ни про
консоль, ни про хранение — только про строки. Порог MAX_EDITS защищает
от ложных срабатываний: фразы из трёх букв не распознаются по опечатке
(порог для них строже), длинные фразы прощают до двух правок. Для поиска
«похожа ли фраза не дальше пары правок» есть быстрый кирпичик within
(этап 13): он не считает дальние таблицы целиком.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

# Сколько правок прощаем во фразе из 10 и больше символов.
MAX_EDITS = 2

# Сколько правок прощаем короткой фразе (меньше 10 символов): одну.
SHORT_EDITS = 1

# Граница «длинной» фразы (в символах, считая пробелы).
SHORT_LIMIT = 10


def distance(one: str, two: str) -> int:
    """Расстояние Левенштейна: сколько правок превращают one в two.

    Правка — вставка, удаление или замена одного символа. Пустые строки
    дают длину другой (всё вставить или всё удалить). Классический
    алгоритм Вагнера — Фишера с двумя строками буфера: память O(min(len)).
    """
    if one == two:
        return 0
    if not one:
        return len(two)
    if not two:
        return len(one)
    # shorter — внутренняя строка (столбцы), чтобы буфер был короче.
    if len(two) < len(one):
        one, two = two, one
    previous = list(range(len(two) + 1))
    for index, symbol in enumerate(one, start=1):
        current = [index]
        for other_index, other_symbol in enumerate(two, start=1):
            cost = 0 if symbol == other_symbol else 1
            best = min(
                current[-1] + 1,            # вставка
                previous[other_index] + 1,  # удаление
                previous[other_index - 1] + cost,  # замена или совпадение
            )
            current.append(best)
        previous = current
    return previous[-1]


def allowed_edits(length: int) -> int:
    """Сколько правок прощаем фразе такой длины: длиннее — снисходительнее.

    Короткие фразы (меньше SHORT_LIMIT символов) прощают одну правку:
    две правки в «привт» — это уже другое слово, а не опечатка. Длинные
    прощают две: «доброе утроо» остаётся «доброе утро». Фразы из трёх
    и меньше символов не прощают ничего: правка в «дом» даёт «дым».
    """
    if length <= 3:
        return 0
    if length < SHORT_LIMIT:
        return SHORT_EDITS
    return MAX_EDITS


def within(one: str, two: str, limit: int) -> int:
    """Расстояние Левенштейна с потолком: точное, если оно не больше limit.

    Кирпичик скорости (этап 13): когда важно только «похожи ли фразы
    не дальше limit» — так спрашивает best_match, которому достаточно
    MAX_EDITS, — полный счёт не нужен. Две экономии: разница длин больше
    limit означает расстояние заведомо больше (каждый лишний символ —
    минимум одна правка); а если минимум текущей строки таблицы уже
    превысил limit, итоговое расстояние только вырастет (любой путь
    через таблицу проходит каждую строку) — счёт обрывается. Дальше
    потолка возвращается limit + 1: точное число там вызывающему
    не нужно, а проверка «> limit» отличает «далеко» без сюрпризов.
    distance() остаётся точной всегда — ей считают проверок ради.
    """
    if abs(len(one) - len(two)) > limit:
        return limit + 1
    if one == two:
        return 0
    if not one:
        return len(two)
    if not two:
        return len(one)
    # shorter — внутренняя строка (столбцы), чтобы буфер был короче.
    if len(two) < len(one):
        one, two = two, one
    previous = list(range(len(two) + 1))
    for index, symbol in enumerate(one, start=1):
        current = [index]
        for other_index, other_symbol in enumerate(two, start=1):
            cost = 0 if symbol == other_symbol else 1
            best = min(
                current[-1] + 1,            # вставка
                previous[other_index] + 1,  # удаление
                previous[other_index - 1] + cost,  # замена или совпадение
            )
            current.append(best)
        if min(current) > limit:
            return limit + 1
        previous = current
    return previous[-1]


def _pair(key: str, reply: str, edits: int) -> Tuple[str, str, int]:
    """Сборка тройки (фраза урока, ответ, правки) — кирпичик читаемости."""
    return key, reply, edits


def best_match(phrase: str, lessons) -> Optional[Tuple[str, str, int]]:
    """Лучший нечёткий урок для фразы: (фраза урока, ответ, правки) или None.

    lessons — объект с методом items() (как Lessons): список пар
    (фраза, ответ). Фраза сравнивается как есть: и урок, и вопрос уже
    нормализованы (text.normalize). Побеждает урок с наименьшим числом
    правок; при равенстве — алфавитно первый (порядок устойчив, выбор
    не случаен). Уроки, чьи фразы дальше порога allowed_edits, не
    подходят: опечатка не обязана превращать вопрос в чужой урок.

    Правки считает within с потолком MAX_EDITS (этап 13, скорость):
    далёкие уроки отбрасываются после пары строк таблицы вместо
    полного счёта, а близкие получают то же точное число, что и
    раньше — порог allowed_edits никогда не больше MAX_EDITS.
    """
    key = phrase.strip()
    if not key:
        return None
    best: Optional[Tuple[str, str, int]] = None
    for lesson_key, lesson_reply in lessons.items():
        edits = within(key, lesson_key, MAX_EDITS)
        if edits > allowed_edits(len(lesson_key)):
            continue
        if best is None or edits < best[2]:
            best = _pair(lesson_key, lesson_reply, edits)
    return best
