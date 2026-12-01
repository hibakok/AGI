"""Уроки пользователя: «фраза -> ответ» — простое обучение.

Уроки хранятся в отдельном файле data/lessons.json и живут между
запусками. Формат хранения (см. core/storage.py):
    {"фраза (нормализованная)": "ответ", ...}
Ключ — нормализованная фраза (text.normalize), поэтому «Привет!!»
и «привет» находят один и тот же урок. Значение — ответ программы.

Этап 11 (лёгкое обобщение): урок срабатывает и на фразу с опечаткой —
«доброе утроо» получает ответ урока «доброе утро» (lookup_similar +
core/fuzzy.py, расстояние Левенштейна; прямое совпадение важнее).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from ..system.files import PathLike
from . import fuzzy, storage, text


class Lessons:
    """Уроки: нормализованная фраза -> ответ. В ОЗУ, а при наличии пути — и в файле."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — уроки только в ОЗУ (так работают проверки);
        иначе — уроки долговременные: грузятся при старте, сохраняются
        при каждом изменении (см. agi/core/storage.py)."""
        self._path = path
        self._items = {}  # dict[str, str]: нормализованная фраза -> ответ
        if self._path is not None:
            self._items = storage.load_facts(self._path)

    def teach(self, phrase: str, reply: str) -> bool:
        """Сохраняет урок: нормализует фразу и привязывает к ней ответ.

        Возвращает False, если фраза или ответ пусты (нечему учить).
        """
        key = text.normalize(phrase)
        if not key or not reply.strip():
            return False
        self._items[key] = reply.strip()
        self._save()
        return True

    def lookup(self, phrase: str) -> Optional[str]:
        """Отвечает, если такой урок есть: фраза нормализуется тем же правилом.

        Возвращает ответ или None, если фразе не учили.
        """
        return self._items.get(text.normalize(phrase))

    def lookup_similar(self, phrase: str) -> Optional[Tuple[str, str, int]]:
        """Похожий урок для фразы с опечаткой: (фраза урока, ответ, правки) / None.

        Этап 11 (лёгкое обобщение): прямой lookup не нашёл — пробуем уроки,
        отличающиеся на 1–2 правки (расстояние Левенштейна, core/fuzzy.py).
        Порог правок зависит от длины фразы урока: короткие фразы не
        узнаются по опечатке вовсе, чтобы «дом» не превращался в «дым».
        Вызов идёт только после прямого miss: точное совпадение всегда
        важнее нечёткого.
        """
        return fuzzy.best_match(text.normalize(phrase), self)

    def forget(self, phrase: str) -> bool:
        """Удаляет урок по фразе. True — урок был, False — такого урока нет."""
        return self._forget_key(text.normalize(phrase))

    def items(self) -> List[Tuple[str, str]]:
        """Все уроки списком пар (фраза, ответ), по алфавиту фраз."""
        return sorted(self._items.items())

    def count(self) -> int:
        """Количество уроков."""
        return len(self._items)

    def _forget_key(self, key: str) -> bool:
        """Удаляет ключ из ОЗУ и обновляет файл. True — ключ был."""
        if key not in self._items:
            return False
        del self._items[key]
        self._save()
        return True

    def _save(self) -> None:
        """Сохраняет уроки в файл, если они долговременные.

        Неудачное сохранение не роняет программу: уроки остаются в ОЗУ.
        """
        if self._path is not None:
            storage.save_facts(self._path, self._items)
