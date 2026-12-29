# -*- coding: utf-8 -*-
"""Эпизоды: быстрая память услышанных предложений.

Медленные взгляды Потока (счёт, веса, глубина) учатся повторением.
Эпизоды — вторая память, быстрая: каждое предложение без вопроса
запоминается ЦЕЛИКОМ после первого услышания. Обратный индекс (номер
токена и основа слова -> эпизоды) за одну операцию словаря называет
кандидатов для согласки (align.py, recall.py).

Вход — текст реплики и словарь; выход — список эпизодов-кандидатов,
статистика вопросов (какие слова живут в вопросах — «кто», «что» —
выучивается счётом, без списков) и данные файла.

Кирпичики: Episodes.sentences (текст -> предложения и признак вопроса),
Episodes.hear (текст -> запомненные предложения и рамки frames.py),
Episodes.remember (предложение -> эпизод, повторы — счётчиком), Episodes.candidates
(вопрос -> эпизоды-кандидаты), Episodes.heard_in_statements /
heard_in_questions (слово -> сколько раз слышано в утверждениях /
вопросах), Episodes.ask_like (слово -> слово ли
вопроса), Episodes.to_json/from_json.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

from .frames import Frames
from .stems import RESERVED_WORDS, alike, key_of

USER = 0             # сказал человек
AGENT = 1            # сказала программа
MAX_EPISODES = 20000  # потолок памяти; старее десятой части — забываются
AGENT_LIMIT = 12     # реплика программы длиннее — не эпизод (это отчёт, не знание)
MIN_WORDS = 2        # одно слово — не предложение
BOUNDARIES = (".", "!", "?")
SOFT = (",", ";", ":", "(", ")")   # знаки, не несущие содержания; «—» с этапа 483 — слово (связка «ворона — птица»)
QUOTES = ("«", "»", '"', "'")           # кавычки: предложение цитирует чужие слова


class Episode:
    """Одно услышанное предложение: номера слов, кто сказал, сколько раз."""

    __slots__ = ("ids", "source", "count", "serial")

    def __init__(self, ids: Tuple[int, ...], source: int, serial: int) -> None:
        self.ids = ids
        self.source = source
        self.count = 1
        self.serial = serial


def _asks(words: List[int], vocab, question_word) -> bool:
    """Есть ли в предложении вопросное слово ядра (без словаря — только знак «?»)."""
    if question_word is None:
        return False
    return any(vocab.word_of(one) in question_word for one in words)


class Episodes:
    """Память предложений с обратным индексом и счётом слов вопросов."""

    def __init__(self) -> None:
        self._items: List[Episode] = []
        self._slots: Dict[Tuple[int, ...], int] = {}
        self._by_token: Dict[int, List[int]] = {}
        self._by_stem: Dict[str, set] = {}
        self._in_questions: Dict[int, int] = {}   # слово -> встреч в вопросах
        self._in_statements: Dict[int, int] = {}  # слово -> встреч в утверждениях
        self._stem_heard: Dict[str, set] = {}     # ключ основы -> слова утверждений (этап 483: «киты» -> «китов»)
        self.serial = 0
        self.forgot = 0
        self.frames = Frames()      # рамки с заполнителями — классы из эпизодов

    def __len__(self) -> int:
        return len(self._items)

    @staticmethod
    def sentences(text: str, vocab, question_word=None) -> List[Tuple[List[int], bool, bool]]:
        """Текст -> [(слова предложения, это вопрос, внутри кавычки)]: границы — точка, !, ?.

        question_word (этап 483) — словарь вопросных слов ядра: предложение
        с вопросным словом — вопрос и без знака «?» («сколько стоит кофе!»),
        оно не становится знанием и не цитируется как услышанное.
        """
        out: List[Tuple[List[int], bool, bool]] = []
        current: List[int] = []
        quoted = False
        for one in vocab.encode(text):
            word = vocab.word_of(one)
            if word in BOUNDARIES:
                if current:
                    out.append((current, word == "?" or _asks(current, vocab, question_word), quoted))
                current, quoted = [], False
            elif word in QUOTES:
                quoted = True
            elif word not in SOFT:
                current.append(one)
        if current:
            out.append((current, _asks(current, vocab, question_word), quoted))
        return [(words, asked, inside) for words, asked, inside in out if len(words) >= MIN_WORDS]

    def hear(self, text: str, source: int, vocab, matcher=None, question_word=None) -> int:
        """Услышать текст: утверждения запомнить, вопросы сосчитать. -> сколько запомнено."""
        done = 0
        for words, asked, quoted in self.sentences(text, vocab, question_word):
            if source == USER:   # слова вопроса — по речи человека; реплики программы не считают
                tally = self._in_questions if asked else self._in_statements
                for one in words:
                    tally[one] = tally.get(one, 0) + 1
                    if not asked:
                        word = vocab.word_of(one)
                        if word is not None:
                            self._stem_heard.setdefault(key_of(word), set()).add(one)
            if asked or (source == AGENT and (len(words) > AGENT_LIMIT or quoted)):
                continue         # вопросы — не знания; реплика-цитата — эхо чужих слов
            done += self.remember(words, source, vocab, matcher)
        return done

    def remember(self, words: Iterable[int], source: int, vocab, matcher=None) -> int:
        """Запомнить предложение (повтор — счётчик); новое — сравнить с похожими -> рамки.

        -> 1, если новое. matcher (сверка слов по основе) нужен для рамок; без него
        рамки не растут (чтение файла — рамки читаются отдельно).
        """
        ids = tuple(words)
        slot = self._slots.get(ids)
        if slot is not None:
            self._items[slot].count += 1
            return 0
        self.serial += 1
        episode = Episode(ids, source, self.serial)
        self._items.append(episode)
        slot = len(self._items) - 1
        self._slots[ids] = slot
        self._index(slot, vocab)
        if matcher is not None:
            self.frames.absorb(ids, self, vocab, matcher)
        if len(self._items) > MAX_EPISODES:
            self._forget_oldest(vocab)
        return 1

    def _index(self, slot: int, vocab) -> None:
        by_token, by_stem = self._by_token, self._by_stem
        for one in self._items[slot].ids:
            if vocab.word_of(one) is None or vocab.word_of(one) in RESERVED_WORDS:
                continue              # корзины редких слов и маркеры — не слова для поиска
            by_token.setdefault(one, []).append(slot)
            key = key_of(vocab.word_of(one))
            if key is not None:
                by_stem.setdefault(key, set()).add(slot)

    def _forget_oldest(self, vocab) -> None:
        """Сверх потолка: забыть старую десятую часть и собрать индекс заново."""
        cut = max(1, MAX_EPISODES // 10)
        del self._items[:cut]
        self.forgot += cut
        self._by_token, self._by_stem = {}, {}
        self._slots = {item.ids: at for at, item in enumerate(self._items)}
        for slot in range(len(self._items)):
            self._index(slot, vocab)

    def at(self, slot: int) -> Episode:
        return self._items[slot]

    def candidates(self, asked: List[int], vocab, limit: int) -> List[int]:
        """Эпизоды, делящие с вопросом слово или основу: больше общих — первыми, при равенстве — услышанные раньше."""
        hits: Dict[int, int] = {}
        for one in asked:
            if vocab.word_of(one) is None or vocab.word_of(one) in RESERVED_WORDS:
                continue
            for slot in self._by_token.get(one, ()):
                hits[slot] = hits.get(slot, 0) + 2
            key = key_of(vocab.word_of(one))
            for slot in self._by_stem.get(key, ()) if key is not None else ():
                hits[slot] = hits.get(slot, 0) + 1
        ranked = sorted(hits.items(), key=lambda item: (-item[1], self._items[item[0]].serial))
        return [slot for slot, _ in ranked[:limit]]

    def items(self) -> List[Episode]:
        """Все эпизоды в порядке услышанного (читать; менять — только remember)."""
        return list(self._items)

    def heard_in_statements(self, one: int, vocab=None) -> int:
        """Сколько раз слово слышалось в утверждениях: само или (с этапа 483) слово с той же основой.

        «киты» услышано — «китов» уже не слово вопроса (прежде считалось
        только точное равенство номеров, и любая новая форма слова
        превращала утверждение «у китов есть плавники» в вопрос).
        """
        exact = self._in_statements.get(one, 0)
        if vocab is None:
            return exact
        word = vocab.word_of(one)
        key = key_of(word)
        if word is None or key is None:
            return exact
        for other in self._stem_heard.get(key, ()):
            if other != one and alike(word, vocab.word_of(other)):
                return max(exact, 1)
        return exact

    def tally_json(self) -> list:
        """Счёт слов вопросов и утверждений как данные файла: [[номер, в вопросах, в утверждениях], ...]."""
        rows = [[one, self._in_questions.get(one, 0), self._in_statements.get(one, 0)]
                for one in set(self._in_questions) | set(self._in_statements)]
        return sorted(rows)

    def load_tally(self, rows) -> None:
        """Прочитать счёт СЛОВ ВОПРОСОВ (утверждения пересчитаны из эпизодов в from_json).

        С этапа 483 счёт вопросов хранится в файле: прежде после каждого
        перезапуска слова вопросов («кто», «что») выучивались заново —
        две встречи нужны было прожить снова. Чужой формат — пустой счёт.
        """
        self._in_questions = {}
        if not isinstance(rows, list):
            return
        for row in rows:
            try:
                one, asked = int(row[0]), int(row[1])
            except (TypeError, ValueError, IndexError):
                continue
            if asked:
                self._in_questions[one] = asked

    def heard_in_questions(self, one: int) -> int:
        """Сколько раз слово слышалось в вопросах."""
        return self._in_questions.get(one, 0)

    def knows_ask_words(self) -> bool:
        """Знает ли память хоть одно слово вопроса (по речи человека)."""
        return any(self.ask_like(one) for one in self._in_questions)

    def ask_like(self, one: int) -> bool:
        """Слово — слово вопроса (по речи человека): не меньше двух встреч в вопросах и втрое чаще, чем в утверждениях.

        Запас нужен, чтобы содержание, о котором спросили дважды («жабрами»), не стало словом вопроса.
        """
        asked = self._in_questions.get(one, 0)
        return asked >= 2 and asked >= 3 * self._in_statements.get(one, 0)

    def to_json(self) -> list:
        """Память как данные файла: [кто сказал, сколько раз, номера слов]."""
        return [[item.source, item.count, list(item.ids)] for item in self._items]

    @classmethod
    def from_json(cls, data, vocab) -> "Episodes":
        """Память из данных файла (чужой формат — пустая)."""
        fresh = cls()
        if not isinstance(data, list):
            return fresh
        for row in data:
            try:
                source, count, ids = int(row[0]), int(row[1]), [int(one) for one in row[2]]
            except (TypeError, ValueError, IndexError):
                continue
            if source not in (USER, AGENT) or len(ids) < MIN_WORDS:
                continue
            fresh.remember(ids, source, vocab)
            fresh._items[-1].count = max(1, count)
            if source == USER:
                for one in ids:
                    word = vocab.word_of(one)
                    if word is None:
                        continue
                    fresh._in_statements[one] = fresh._in_statements.get(one, 0) + fresh._items[-1].count
                    fresh._stem_heard.setdefault(key_of(word), set()).add(one)
        return fresh

