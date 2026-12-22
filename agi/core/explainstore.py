# -*- coding: utf-8 -*-
r"""СКЛАД ПРИМЕРОВ ОБЪЯСНЕНИЙ: пары «предмет -> слова» (этап 367).

Задача «новый род — программы над знанием» (Наработки/ЗАДАЧА_новый_
род_программы_над_знанием.md, шаг 2; живая проба ДО кода — tools/
probe367_before.py, сцена А замерила пустоту: примеры жили только
в обороте диалога и умирали с ним). Род «программы над знанием»
учится примерами-объяснениями «объясни X = <слова>»: тело учит
дороги знания (этап 366), а ПАРА примера — материал выравнивания
(скелет + слоты) — обязана переживать оборот: выравнивание собирает
примеры ДВУХ+ предметов, сказанные в РАЗНЫЕ реплики.

Формат файла data/explain.json — плоский список пар в порядке
научения:

    [["кит", "зверь который дышит лёгкими"],
     ["тюлень", "зверь который питается рыбой"]]

Файл читается глазами и правится руками. Запись — при каждом новом
примере (или перемене слов уже известного предмета); неудачная
запись не роняет программу (склад остаётся в ОЗУ).

Правила честности:

- один предмет — ОДНИ слова (последнее научение главнее: перемена
  объяснения не копит черновики, как перемена мнения у views);
- потолок MAX_SUBJECTS: склад не растёт бесконечно — уходят самые
  старые предметы (как MAX_ROOTS у nounwords, MAX_SIGNS у знаков);
- битый файл молча отбрасывается: потеря примеров не роняет
  программу — худшее, что случится, примеры снова накопятся;
- склад — только материал: РОЖДЕНИЕ программы (выравнивание,
  подгонка запросов) — дело explainalign/explainmake, не склада.

Кирпичики (по методике: вход, выход, функция):

- note(subject, words) -> bool — запомнить пару (перемена слов
  известного предмета честно перезаписывает); True — этот вызов
  изменил склад;
- words(subject) -> str / None — слова предмета (None — не учили);
- subjects() -> (предмет, ...) — предметы в порядке научения;
- items() -> ((предмет, слова), ...) — все пары по порядку;
- count() -> int — сколько предметов (для проверок и показа).

Модуль маленький и самостоятельный: знает только system/files;
ни про память чужих ветвей, ни про консоль, ни про мышление.
"""
from __future__ import annotations

import json
from typing import List, Optional, Tuple

from ..system import files
from ..system.files import PathLike

# Сколько предметов со словами помнить: склад не растёт бесконечно —
# уходят самые старые (как MAX_ROOTS у nounwords этапа 364).
MAX_SUBJECTS = 50


class ExplainStore:
    """Примеры объяснений: «предмет -> слова»."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — склад только в ОЗУ (так работают проверки);
        иначе — долговременный: грузится при старте, сохраняется
        при каждой перемене.
        """
        self._path = path
        self._items: List[Tuple[str, str]] = []
        if self._path is not None:
            self._items = self._parse(files.read_text(self._path))

    def note(self, subject: str, words: str) -> bool:
        """Запомнить пару «предмет -> слова»: True, если изменил.

        Перемена слов известного предмета перезаписывает пару
        (последнее объяснение главнее черновиков — как перемена
        мнения у views) и поднимает предмет в конец порядка
        научения (свежий материал — свежее место). Тот же предмет
        теми же словами — тишина (склад не шумит). Новое —
        сохранение; потолок уносит самые старые предметы.
        """
        subject, words = (subject or "").strip(), (words or "").strip()
        if not subject or not words:
            return False
        if self.words(subject) == words:
            return False  # тот же предмет теми же словами — тишина
        self._items = [pair for pair in self._items
                       if pair[0] != subject]
        self._items.append((subject, words))
        del self._items[:-MAX_SUBJECTS]
        self._save()
        return True

    def words(self, subject: str) -> Optional[str]:
        """Слова предмета / None (предмет не учили)."""
        for known, words in self._items:
            if known == subject:
                return words
        return None

    def subjects(self) -> Tuple[str, ...]:
        """Предметы в порядке научения (первый — первый)."""
        return tuple(pair[0] for pair in self._items)

    def items(self) -> Tuple[Tuple[str, str], ...]:
        """Все пары по порядку научения (для выравнивания)."""
        return tuple(self._items)

    def count(self) -> int:
        """Сколько предметов в складе (для проверок и показа)."""
        return len(self._items)

    def _save(self) -> None:
        """Сохраняет пары в файл, если склад долговременный.

        Запись плоская: [[предмет, слова], ...] — файл читается
        глазами и правится руками. Неудачное сохранение не роняет
        программу: склад остаётся в ОЗУ.
        """
        if self._path is not None:
            files.write_text(
                self._path,
                json.dumps([list(pair) for pair in self._items],
                           ensure_ascii=False, indent=2))

    @staticmethod
    def _parse(raw: Optional[str]) -> List[Tuple[str, str]]:
        """Текст файла -> пары: только непустые строки-пары.

        Чужой формат (не список пар строк, битый JSON) молча
        отбрасывается — потеря примеров не роняет программу.
        """
        if raw is None:
            return []
        try:
            data = json.loads(raw)
        except ValueError:  # битый JSON
            return []
        if not isinstance(data, list):
            return []
        pairs: List[Tuple[str, str]] = []
        for item in data:
            if isinstance(item, list) and len(item) == 2 \
                    and all(isinstance(one, str) for one in item) \
                    and item[0].strip() and item[1].strip():
                pairs.append((item[0].strip(), item[1].strip()))
        return pairs
