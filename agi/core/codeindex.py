# -*- coding: utf-8 -*-
"""Инвертированный индекс корней → карточки/кирпичики карты кода.

Этап 149 (петля R20 — шаг 6, второй оборот по указателю): после
выноса корней из цикла (topic_stems, этап 148) в подборе модулей
и кирпичиков остался полный проход — КАЖДЫЙ вопрос о коде (даже
со стороной-носителем carriers и прогнозом codelinks) перебирал
все карточки и все строки кирпичиков карты (218 × 1600 на вопрос,
десятки тысяч сравнений same_root). Указатель петли живого роста
(slowmap.pointer, этап 147) снова назвал ветвь «мышление» — этот
модуль снимает оставшийся квадрат: подбор отвечает пересечением
по индексу, полный проход остаётся страховкой чужих списков.

Индекс — производная разобранной карты (как индекс фактов —
производная памяти, этап 136; как кэш разбора cached_cards, этап
146): строится один раз на текст карты и живёт с его кэшем
(codemap.card_index).

Почему ТРИ корзины, а не словарь «корень → карточки»: same_root —
нечёткое сравнение (равные основы; общее начало от 4 знаков
с гласным хвостом-окончанием; согласный скелет с чередованиями),
одним точным словарём его не заменить — «мыслишь» перестал бы
находить «мышление». Корзины дают НАДМНОЖЕСТВО кандидатов для
каждой ветви same_root:

- точная корзина: ключ — сама основа (равенство основ);
- корзина начала: ключ — первые 4 знака (общее начало от 4);
- корзина скелета: ключ — (первая согласная, длина скелета)
  (скелетные ветви требуют равной длины и первой согласной).

Кандидат проверяется ТЕМ ЖЕ same_root дословно — надмножество
плюс точная проверка равны полному проходу: доказано проверками
этапа (дословная сверка на настоящей карте и хитрых корнях).

Кирпичики модуля (строит — build, спрашивает — module_cards /
brick_rows, корзины — skeleton): модуль не знает про консоль
и хранение; same_root и VOWELS приходят из codemap лениво
(импорт в момент вызова, прецедент — map_text), цикла импортов
нет: codemap импортирует этот модуль сверху, этот модуль codemap
изнутри функций.
"""
from __future__ import annotations

from typing import Callable, Dict, List, Set, Tuple

# Индекс: половина для карточек (заголовки) и половина для
# кирпичиков (строки таблиц), в каждой — три корзины. Корзина —
# словарь «ключ → {основа → позиции}»: позиция карточки — номер
# в списке карточек, позиция кирпичика — пара (карточка, строка).
# Порядок ответу даёт сортировка позиций — тот же, что у полного
# прохода (карточки по порядку, строки внутри по порядку).
Index = Tuple[Dict[str, Dict[str, Set[int]]],
              Dict[str, Dict[str, Set[int]]],
              Dict[Tuple[str, int], Dict[str, Set[int]]],
              Dict[str, Dict[str, Set[Tuple[int, int]]]],
              Dict[str, Dict[str, Set[Tuple[int, int]]]],
              Dict[Tuple[str, int], Dict[str, Set[Tuple[int, int]]]]]


def skeleton(stem: str) -> str:
    """Согласный скелет основы — как у same_root (одни гласные)."""
    from .codemap import VOWELS

    return "".join(one for one in stem if one not in VOWELS)


def _put(bucket: dict, key, root: str, position) -> None:
    """Положить позицию в корзину индекса (кирпичик-запись)."""
    bucket.setdefault(key, {}).setdefault(root, set()).add(position)


def _add_side(side: List[dict], root: str, position) -> None:
    """Записать одну основу в три корзины стороны индекса.

    Сторона — три корзины: точная (ключ — основа), начала (ключ —
    первые 4 знака), скелета (ключ — первая согласная и длина
    скелета; скелет короче 4 знаков ветвь скелета same_root не
    удовлетворяет никогда — в корзину не попадает). Основы короче
    4 знаков в корзину начала не попадают по той же причине:
    общее начало от 4 знаков требует основы не короче.
    """
    exact, prefix, skel = side
    _put(exact, root, root, position)
    if len(root) >= 4:
        _put(prefix, root[:4], root, position)
        bones = skeleton(root)
        if len(bones) >= 4:
            _put(skel, (bones[0], len(bones)), root, position)


def build(cards: List[tuple]) -> Index:
    """Индекс по разобранным карточкам карты (cached_cards, 4-формат).

    Корни уже посчитаны при разборе карты (этап 146) — построение
    один раз на текст карты читает готовые корни заголовков
    и строк, без новых вызовов морфологии.
    """
    head: List[dict] = [{}, {}, {}]
    brick: List[dict] = [{}, {}, {}]
    for card_pos, card in enumerate(cards):
        for one in card[2]:  # корни заголовка карточки
            _add_side(head, one, card_pos)
        for brick_pos, row in enumerate(card[3]):  # строки-кирпичики
            pair = (card_pos, brick_pos)
            for one in row[2]:  # корни описания функции
                _add_side(brick, one, pair)
    return (head[0], head[1], head[2],
            brick[0], brick[1], brick[2])


def _bucket_hits(bucket: dict, key, stem: str,
                  same_root: Callable[[str, str], bool]) -> set:
    """Позиции корзины по ключу: кандидаты, прошедшие same_root."""
    found: set = set()
    for root, positions in bucket.get(key, {}).items():
        if same_root(stem, root):
            found |= positions
    return found


def _side_hits(side, stem: str,
               same_root: Callable[[str, str], bool]) -> set:
    """Позиции одной стороны индекса по одному корню темы.

    Надмножество кандидатов всех трёх ветвей same_root (равенство —
    точная корзина, общее начало от 4 знаков — корзина начала,
    скелет — корзина скелета), каждый проверен тем же same_root
    дословно: что прошло полный проход, то проходит и индекс,
    и наоборот. Корень темы короче 4 знаков не бывает — topic_stems
    отбрасывает короткие (этап 148).
    """
    exact, prefix, skel = side
    found = _bucket_hits(exact, stem, stem, same_root)
    found |= _bucket_hits(prefix, stem[:4], stem, same_root)
    bones = skeleton(stem)
    if len(bones) >= 4:
        found |= _bucket_hits(skel, (bones[0], len(bones)), stem,
                              same_root)
    return found


def module_cards(stems: List[str], index: Index,
                 same_root: Callable[[str, str], bool]) -> List[int]:
    """Позиции карточек по корням темы — в порядке полного прохода."""
    found: Set[int] = set()
    for stem in stems:
        found |= _side_hits(index[0:3], stem, same_root)
    return sorted(found)


def brick_rows(stems: List[str], index: Index,
               same_root: Callable[[str, str], bool]
               ) -> List[Tuple[int, int]]:
    """Позиции строк-кирпичиков по корням темы — в порядке прохода.

    Пары (карточка, строка) отсортированы лексикографически — тот
    же порядок, что у полного прохода по карточкам и строкам;
    потолок показа (SHOWN_BRICKS) накладывает вызывающий.
    """
    found: Set[Tuple[int, int]] = set()
    for stem in stems:
        found |= _side_hits(index[3:6], stem, same_root)
    return sorted(found)
