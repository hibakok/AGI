"""Правила пользователя: «когда слова — ответ» (мини-язык сценариев).

Кирпичик этапа 8 docs/ROADMAP.md. Правило хранится парой
«нормализованное условие -> ответ» в отдельном файле data/scripts.json
(формат — словарь, см. core/storage.py). Условие — набор слов: правило
срабатывает, если ВСЕ слова условия есть в речи пользователя. Так
правило «когда погода = …» отвечает и на «какая сегодня погода?».

Более длинные условия проверяются первыми: частное правило важнее
общего («когда сегодня погода» сработает раньше «когда погода»).
Без пути (path=None) правила живут только в ОЗУ — так работают проверки.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from ..system.files import PathLike
from . import storage, text


class Scripts:
    """Правила «условие -> ответ»: в ОЗУ, а при наличии пути — и в файле."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — правила только в ОЗУ (так работают проверки);
        иначе — правила долговременные: грузятся при старте, сохраняются
        при каждом изменении (см. agi/core/storage.py)."""
        self._path = path
        self._items = {}  # dict[str, str]: условие (нормализованное) -> ответ
        self._order: Optional[List[Tuple[str, str]]] = None  # кэш порядка проверки
        if self._path is not None:
            self._items = storage.load_facts(self._path)

    def add(self, condition: str, reply: str) -> bool:
        """Сохраняет правило: нормализует условие и привязывает ответ.

        Возвращает False, если условие или ответ пусты (нечему учить).
        """
        key = text.normalize(condition)
        if not key or not reply.strip():
            return False
        self._items[key] = reply.strip()
        self._order = None  # порядок проверки изменится — пересоберём лениво
        self._save()
        return True

    def lookup(self, phrase: str) -> Optional[Tuple[str, str]]:
        """Ищет первое подходящее правило: (ответ, условие) или None.

        Подходит правило, все слова условия которого есть во фразе;
        условия проверяются от длинных к коротким (частные важнее).
        """
        words = set(text.normalize(phrase).split())
        if not words:
            return None
        for condition, reply in self._ordered():
            if set(condition.split()) <= words:
                return reply, condition
        return None

    def forget(self, condition: str) -> bool:
        """Удаляет правило по условию. True — правило было, False — нет."""
        key = text.normalize(condition)
        if key not in self._items:
            return False
        del self._items[key]
        self._order = None
        self._save()
        return True

    def items(self) -> List[Tuple[str, str]]:
        """Все правила списком пар (условие, ответ), по алфавиту условий."""
        return sorted(self._items.items())

    def count(self) -> int:
        """Количество правил."""
        return len(self._items)

    def _ordered(self) -> List[Tuple[str, str]]:
        """Правила от длинных условий к коротким (частные важнее общих).

        Порядок собирается один раз и кэшируется: поиск по правилам
        остаётся быстрым, сколько бы их ни накопилось.
        """
        if self._order is None:
            self._order = sorted(
                self._items.items(),
                key=lambda item: len(item[0].split()),
                reverse=True,
            )
        return self._order

    def _save(self) -> None:
        """Сохраняет правила в файл, если они долговременные.

        Неудачное сохранение не роняет программу: правила остаются в ОЗУ.
        """
        if self._path is not None:
            storage.save_facts(self._path, self._items)
