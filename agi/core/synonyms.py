"""Синонимы пользователя: «столица» и «главный город» — одно и то же.

Кирпичик этапа 9 docs/ROADMAP.md. Синонимы хранятся парами слов в
отдельном файле data/synonyms.json — списком записей [слово1, слово2]
(формат storage.load_records, как у целей). Пара симметрична: если
«столица» — синоним «главного города», то и наоборот. Слова пишутся
в той форме, в какой их будут спрашивать (то же правило, что у ключей
фактов): «синоним столица = главный город» поможет и вопросу
«что такое столица», и вопросу «что такое главный город».

Зачем это памяти: если о «столице» факт есть, а о «главном городе»
нет — мышление всё равно найдёт факт через словарь синонимов
(см. core/mind.py, _fact_lookup). Синонимы не выдумывают: без факта
ответа не будет, будет честный запасной ответ.

Словарь знает только прямые пары: транзитивность («а = б, б = в» —
значит «а = в») оставлена будущим этапам, чтобы шаг оставался малым.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from ..system.files import PathLike
from . import storage, text


class Synonyms:
    """Синонимы пользователя: пары слов. В ОЗУ, а при наличии пути — и в файле."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — синонимы только в ОЗУ (так работают проверки);
        иначе — словарь долговременный: грузится при старте, сохраняется
        при каждом изменении (см. agi/core/storage.py)."""
        self._path = path
        self._pairs: List[Tuple[str, str]] = []
        if self._path is not None:
            self._pairs = self._parse(storage.load_records(self._path))

    def add(self, word: str, other: str) -> bool:
        """Запоминает пару синонимов: оба слова нормализуются.

        Пара хранится один раз в обе стороны. True — пара есть (в том
        числе если она уже была: повтор не ошибка). False — пустое слово
        или слово, названное синонимом самого себя.
        """
        one = text.normalize(word)
        two = text.normalize(other)
        if not one or not two or one == two:
            return False
        # Пара хранится в том порядке, в каком её назвали (так её покажет
        # список); повтор в любую сторону не дублируется.
        if (one, two) not in self._pairs and (two, one) not in self._pairs:
            self._pairs.append((one, two))
            self._save()
        return True

    def lookup(self, word: str) -> List[str]:
        """Синонимы слова (в обе стороны) или пустой список.

        Слово нормализуется: «Главный город!» найдёт пару «столица».
        Порядок — как пары записывались, без повторов.
        """
        key = text.normalize(word)
        result: List[str] = []
        for one, two in self._pairs:
            if one == key and two not in result:
                result.append(two)
            elif two == key and one not in result:
                result.append(one)
        return result

    def forget(self, word: str) -> bool:
        """Удаляет все пары, в которых слово участвует.

        True — хоть одна пара ушла, False — синонимов с этим словом не было.
        """
        key = text.normalize(word)
        kept = [pair for pair in self._pairs if key not in pair]
        if len(kept) == len(self._pairs):
            return False
        self._pairs = kept
        self._save()
        return True

    def items(self) -> List[Tuple[str, str]]:
        """Все пары списком (слово1, слово2), по алфавиту."""
        return sorted(self._pairs)

    def count(self) -> int:
        """Сколько пар в словаре."""
        return len(self._pairs)

    @staticmethod
    def _parse(records: List[list]) -> List[Tuple[str, str]]:
        """Записи из файла -> пары синонимов: только [строка, строка].

        Чужой формат молча отбрасывается, дубликаты (в обе стороны)
        не допускаются — словарь в файле остаётся чистым, даже если файл
        правили руками.
        """
        pairs: List[Tuple[str, str]] = []
        for record in records:
            if len(record) != 2:
                continue
            one, two = text.normalize(record[0]), text.normalize(record[1])
            if not one or not two or one == two:
                continue
            if (one, two) not in pairs and (two, one) not in pairs:
                pairs.append((one, two))
        return pairs

    def _save(self) -> None:
        """Сохраняет пары в файл, если словарь долговременный.

        Неудачное сохранение не роняет программу: синонимы остаются в ОЗУ.
        """
        if self._path is not None:
            storage.save_records(self._path, [list(pair) for pair in self._pairs])
