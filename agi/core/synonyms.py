"""Синонимы пользователя: «столица» и «главный город» — одно и то же.

Кирпичик этапа 9 docs/ROADMAP.md. Синонимы хранятся парами слов в
отдельном файле data/synonyms.json — списком записей [слово1, слово2]
(формат storage.load_records, как у целей). Пара симметрична: если
«столица» — синоним «главного города», то и наоборот. Слова пишутся
в той форме, в какой их будут спрашивать (то же правило, что у ключей
фактов): «синоним столица = главный город» поможет и вопросу
«что такое столица», и вопросу «что такое главный город».

Этап 39 (морфология — шаг 4): словарь узнаёт и форму своего слова —
«столицей» найдёт пару со словом «столица» по общему корню
(кирпичик form_pair, морфология core/morph.py), а дальше работает
обычный поиск синонимов. Форма — догадка, поэтому честный путь
с ней всегда с оговоркой (см. facts.synonym_form_reply).
Этап 48 (морфология — шаг 8): и форму многословной стороны —
«главному городу» найдёт сторону «главный город» пословно по корню
(общий кирпичик morph.match_words, тот же, что у уроков и фактов):
стороны пар бывают многословными («столица = главный город»), и их
формы честно подбираются тоже.

Зачем это памяти: если о «столице» факт есть, а о «главном городе»
нет — мышление всё равно найдёт факт через словарь синонимов
(см. core/facts.py, fact_lookup). Синонимы не выдумывают: без факта
ответа не будет, будет честный запасной ответ.

Словарь транзитивен (этап 10 docs/ROADMAP.md): если «а = б» и «б = в»,
то «а» и «в» — тоже синонимы; поиск идёт по графу пар в ширину и
никогда не ходит по кругу («в = а» его просто замкнёт). Прямые пары
в ответе первыми, дальние (через цепочку пар) — за ними.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from ..system.files import PathLike
from . import morph, storage, text


def _side_matches(pair_word: str, key: str, words: List[str]) -> bool:
    """Правда ли, что сторона пары — форма слова запроса (этапы 39+48).

    Одно слово — общий корень (morph.alike): «столицей» найдёт сторону
    «столица». Несколько слов — пословно по корню (общий кирпичик
    morph.match_words, тот же, что у уроков и фактов): «главному
    городу» найдёт сторону «главный город». Ровное совпадение
    не считается — и у alike, и у match_words: точное слово — дело
    точного поиска (lookup), форма — только догадка о нём.
    """
    if pair_word == key:
        return False
    if len(words) == 1:
        return morph.alike(pair_word, key)
    return morph.match_words(words, pair_word.split()) is not None


class Synonyms:
    """Синонимы пользователя: пары слов. В ОЗУ, а при наличии пути — и в файле."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — синонимы только в ОЗУ (так работают проверки);
        иначе — словарь долговременный: грузится при старте, сохраняется
        при каждом изменении (см. agi/core/storage.py)."""
        self._path = path
        self._pairs: List[Tuple[str, str]] = []
        # Кэш соседей по графу пар (слово -> синонимы): строится лениво
        # при первом поиске, сбрасывается при изменении словаря — так же,
        # как кэш _ordered у правил (core/scripts.py).
        self._neighbors_cache: Optional[Dict[str, List[str]]] = None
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
            self._neighbors_cache = None  # словарь изменился — кэш соседей устарел
            self._save()
        return True

    def lookup(self, word: str) -> List[str]:
        """Синонимы слова (в обе стороны) или пустой список.

        Слово нормализуется: «Главный город!» найдёт пару «столица».
        Поиск транзитивен (этап 10): пары «а = б» и «б = в» дают и «а = в».
        Прямые синонимы идут первыми, дальние — за ними; по кругу поиск
        не ходит: каждое слово посещается один раз.
        """
        key = text.normalize(word)
        if not key:
            return []
        neighbors = self._neighbors()
        result: List[str] = []
        frontier = [key]          # слова, чьих соседей проверяем сейчас
        visited = {key}           # слова, которые уже в ответе или в очереди
        while frontier:
            current = frontier.pop(0)
            for neighbor in neighbors.get(current, []):
                if neighbor in visited:
                    continue  # уже видели — цикл в словаре замыкается здесь
                visited.add(neighbor)
                result.append(neighbor)
                frontier.append(neighbor)
        return result

    def form_pair(self, word: str) -> Optional[str]:
        """Слово словаря с тем же корнем, что у слова / None (этапы 39+48).

        «столицей» найдёт «столица» (один корень, этап 39), «главному
        городу» — «главный город» (пословно по корню, этап 48: общий
        кирпичик morph.match_words, тот же, что у уроков и фактов),
        если та сторона стоит в какой-нибудь паре синонимов: форма
        слова приводит к словарному слову, а дальше — обычный поиск
        синонимов (lookup, транзитивность в подарок). Кандидат должен
        быть ровно один: два и больше словарных слов с тем же корнем
        — честно None (не угадать, какое из них «то самое», — то же
        правило, что у фактов по форме, facts.form_key). Ровное
        совпадение не считается: точное слово — дело точного поиска
        (lookup), форма — только догадка о нём.
        """
        key = text.normalize(word)
        if not key:
            return None
        words = key.split()
        candidates: List[str] = []
        for one, two in self._pairs:
            for pair_word in (one, two):
                if _side_matches(pair_word, key, words) \
                        and pair_word not in candidates:
                    candidates.append(pair_word)
        return candidates[0] if len(candidates) == 1 else None

    def _neighbors(self) -> Dict[str, List[str]]:
        """Индекс «слово -> его прямые синонимы» по всем парам (кэш).

        Кирпичик транзитивного поиска: строится один раз и переиспользуется,
        пока словарь не изменится (add/forget сбрасывают кэш).
        """
        if self._neighbors_cache is None:
            index: Dict[str, List[str]] = {}
            for one, two in self._pairs:
                index.setdefault(one, []).append(two)
                index.setdefault(two, []).append(one)
            self._neighbors_cache = index
        return self._neighbors_cache

    def forget(self, word: str) -> bool:
        """Удаляет все пары, в которых слово участвует.

        True — хоть одна пара ушла, False — синонимов с этим словом не было.
        """
        key = text.normalize(word)
        kept = [pair for pair in self._pairs if key not in pair]
        if len(kept) == len(self._pairs):
            return False
        self._pairs = kept
        self._neighbors_cache = None  # словарь изменился — кэш соседей устарел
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
