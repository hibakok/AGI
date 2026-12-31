# -*- coding: utf-8 -*-
"""Словарь предметов опыта.

Любая сущность опыта — слово, кусочек слова, кусочек картинки, звук, действие,
исход, знак конца предложения — это «предмет»: строка с префиксом рода.
Словарь даёт каждому предмету номер (по порядку первого появления) и
разреженный код, порождённый устойчивым хэшем строки. Коды не хранятся на
диске: они всегда одинаковые для одной и той же строки.

Кирпичики: id(item) -> номер (создаёт при первом появлении); has(item) ->
был ли предмет; code(item) -> код предмета; code_of(number) -> код по номеру;
name(number) -> строка предмета; to_json()/load_json() -> список строк.
"""
from __future__ import annotations

import hashlib
from typing import Iterable, List

from . import bits


def stable_hash(text: str) -> int:
    """Устойчивый (одинаковый во всех запусках) 64-битный хэш строки."""
    return int.from_bytes(hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest(), "little")


class Lexicon:
    """Номера и коды предметов опыта."""

    def __init__(self, k: int = bits.K, d: int = bits.D) -> None:
        self._ids = {}
        self._names: List[str] = []
        self._codes: List[int] = []
        self.k = k
        self.d = d

    def __len__(self) -> int:
        """Сколько разных предметов встречалось."""
        return len(self._names)

    def has(self, item: str) -> bool:
        """Был ли предмет раньше."""
        return item in self._ids

    def id(self, item: str) -> int:
        """Номер предмета; при первом появлении предмет получает новый номер и код."""
        found = self._ids.get(item)
        if found is None:
            found = len(self._names)
            self._ids[item] = found
            self._names.append(item)
            self._codes.append(bits.sparse(stable_hash(item), self.k, self.d))
        return found

    def code(self, item: str) -> int:
        """Код предмета по строке."""
        return self._codes[self.id(item)]

    def code_of(self, number: int) -> int:
        """Код предмета по номеру."""
        return self._codes[number]

    def name(self, number: int) -> str:
        """Строка предмета по номеру."""
        return self._names[number]

    def items(self) -> List[str]:
        """Все строки предметов по порядку номеров."""
        return list(self._names)

    def to_json(self) -> List[str]:
        """Состояние для записи на диск."""
        return self._names

    def load_json(self, names: Iterable[str]) -> None:
        """Восстановить состояние с диска."""
        self._ids = {}
        self._names = []
        self._codes = []
        for item in names:
            self.id(item)
