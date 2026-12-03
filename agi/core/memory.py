"""Память: пары «ключ = значение» с видом знания (этап 49).

Если при создании указать путь к файлу — память долговременная: факты
загружаются при старте и сохраняются при каждом изменении (см.
agi/core/storage.py). Без пути память живёт только в ОЗУ — так работают
проверки. Вызывающий код одинаков в обоих случаях: методы те же.

Этап 49 (ступень R1 — автономное обучение): у факта появился вид
знания — «факт» (вписал пользователь командой «запомни») или «вывод»
(Агни вписал сам по закономерности соседей, analogy.commit). Вид живёт
в данных рядом со значением (storage.load_facts_kinds), а наружу память
по-прежнему отдаёт значение (get_fact) — вид спрашивают отдельным
методом kind, когда он нужен (ответ, «почему», «статус»). Старые файлы
данных без вида читаются как «факт» — эволюция формата, не слом.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from ..system.files import PathLike
from . import factkind, storage


class Memory:
    """Хранилище фактов: в ОЗУ, а при наличии пути — и в файле."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — память только в ОЗУ; иначе — долговременная."""
        self._path = path  # путь к файлу или None
        # dict[str, (str, str)]: ключ -> (значение, вид знания)
        self._items = {}
        # Растёт при каждом изменении фактов (set_fact / forget). Индексы
        # и кэши над памятью (например, субъекты троек — triples.
        # _subject_index, этап 62) сравнивают версию и перечитываются,
        # только когда память менялась: сотни фактов — мгновенно,
        # без просмотра всех фактов на каждое слово.
        self.version = 0
        if self._path is not None:
            self._items = storage.load_facts_kinds(self._path)

    def set_fact(self, key: str, value: str,
                 kind: str = factkind.FACT) -> None:
        """Сохраняет факт (или перезаписывает существующий ключ).

        kind — вид знания (factkind: «факт» пользователя или «вывод»
        Агни, этап 49). Перезапись заменяет и вид: пользователь,
        научивший слову заново («запомни берлин = столица россии»),
        делает знание фактом — последнее слово за человеком.
        """
        self._items[key] = (value, factkind.normalize(kind))
        self.version += 1
        self._save()

    def get_fact(self, key: str) -> Optional[str]:
        """Возвращает значение по ключу или None, если ключа нет."""
        entry = self._items.get(key)
        return entry[0] if entry is not None else None

    def kind(self, key: str) -> Optional[str]:
        """Вид знания по ключу: «факт» / «вывод» / None (ключа нет).

        Кирпичик этапа 49: ответ и «почему» честно различают факт
        пользователя и вывод Агни — вид спрашивают отдельно от значения.
        """
        entry = self._items.get(key)
        return entry[1] if entry is not None else None

    def forget(self, key: str) -> bool:
        """Удаляет ключ. True — если ключ был, False — если его не было."""
        if key not in self._items:
            return False
        del self._items[key]
        self.version += 1
        self._save()
        return True

    def items(self) -> List[Tuple[str, str]]:
        """Все факты списком пар (ключ, значение), по алфавиту ключей."""
        return sorted((key, entry[0]) for key, entry in self._items.items())

    def count(self) -> int:
        """Количество фактов в памяти."""
        return len(self._items)

    def count_kind(self, kind: str) -> int:
        """Сколько фактов данного вида знания (этап 49, «статус»).

        «Статус» честно называет число своих выводов — автономное
        обучение видно как число, а не как ощущение.
        """
        wanted = factkind.normalize(kind)
        return sum(1 for _key, (_value, one) in self._items.items()
                   if one == wanted)

    def _save(self) -> None:
        """Сохраняет факты в файл, если память долговременная.

        Неудачное сохранение не роняет программу: память продолжает
        работать в ОЗУ.
        """
        if self._path is not None:
            storage.save_facts_kinds(self._path, self._items)
