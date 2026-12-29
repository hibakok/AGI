# -*- coding: utf-8 -*-
"""Рамки: классы, выращенные из эпизодов, и вывод через общий пример.

Два предложения одной длины, совпадающие во всех словах, кроме ОДНИХ И ТЕХ
ЖЕ позиций, образуют РАМКУ: «киты дышат лёгкими» + «люди дышат лёгкими» ->
рамка «_ дышат лёгкими» с заполнителями {киты, люди}. Опорные слова рамки
сравниваются по основе (stems.stem), поэтому «дышит»/«дышат» — одна рамка.
Заполнители рамки — готовый КЛАСС, выученный из опыта без правил языка.

ВЫВОД через общий пример: «киты это звери» + «киты дышат лёгкими» +
«дельфины дышат лёгкими» -> вероятно, «дельфины это звери»: рамка
«_ дышат лёгкими» делит член («киты») с рамкой «_ это звери», а новый член
первой («дельфины») — кандидат во вторую. Это гипотеза (вывод, не факт):
поддержка = число общих членов, текст называет примеры.

Вход — новые эпизоды и память; выход — рамки и гипотезы.
Кирпичики: Frames.absorb (эпизод -> рамки), Frames.fit (предложение ->
рамки, которым оно соответствует), Frames.bridge (слово + множество
членов -> рамка-источник, общие члены, чужие), Frames.phrase (рамка +
член -> фраза), Frames.to_json/from_json, Frames.__len__.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Set, Tuple

from .align import pair
from .stems import Matcher, stem

CANDIDATES = 24      # сколько похожих эпизодов сравнивать с новым
MIN_FIXED = 2       # опорных слов в рамке не меньше — рамка «киты _ _» не класс
MAX_FILLERS = 64     # сколько разных заполнителей помнит одна позиция


class Frame:
    """Рамка: опорные слова по позициям и заполнители свободных позиций."""

    __slots__ = ("length", "fixed", "stems", "slots", "fillers")

    def __init__(self, length: int, fixed: Tuple[Tuple[int, int], ...],
                 stems: Tuple[Tuple[int, str], ...], slots: Tuple[int, ...]) -> None:
        self.length = length
        self.fixed = fixed           # ((позиция, номер слова-образца), ...) — для текста
        self.stems = stems           # ((позиция, основа), ...) — ключ и сверка
        self.slots = slots           # свободные позиции
        self.fillers: List[Set[int]] = [set() for _ in slots]

    def words(self, vocab) -> str:
        """Шаблон рамки словами: «_ дышат лёгкими»."""
        cells: List[str] = ["_"] * self.length
        for at, one in self.fixed:
            cells[at] = vocab.word_of(one) or ""
        return " ".join(cells)

    def key(self) -> Tuple:
        return self.length, self.stems, self.slots


class Frames:
    """Память рамок: словарь по ключу, индекс основ опорных слов и индекс заполнителей."""

    def __init__(self) -> None:
        self._items: List[Frame] = []
        self._by_key: Dict[Tuple, int] = {}
        self._by_stem: Dict[str, Set[int]] = {}
        self._by_word: Dict[int, Set[int]] = {}

    def __len__(self) -> int:
        return len(self._items)

    def all(self) -> List[Frame]:
        return list(self._items)

    def _link(self, frame: Frame, index: int) -> None:
        for _, key in frame.stems:
            self._by_stem.setdefault(key, set()).add(index)
        for group in frame.fillers:
            for one in group:
                self._by_word.setdefault(one, set()).add(index)

    def absorb(self, words: Sequence[int], episodes, vocab, matcher: Matcher) -> int:
        """Новый эпизод: сравнить с похожими эпизодами -> рамки. -> сколько рамок родилось."""
        born = 0
        for slot in episodes.candidates(list(words), vocab, CANDIDATES):
            old = episodes.at(slot).ids
            if len(old) == len(words):
                born += self._try(words, old, vocab, matcher)
        return born

    def _try(self, new: Sequence[int], old: Sequence[int], vocab, matcher: Matcher) -> int:
        """Один эпизод против другого: та же длина, свободные позиции совпали -> рамка."""
        found = pair(new, old, matcher)
        pairs = [(i, j) for i, j, _ in found.pairs if i == j]
        if not pairs:
            return 0
        left = sorted(i for i, _ in pairs)
        right = sorted(j for _, j in pairs)
        gaps = [at for at in range(len(new)) if at not in set(left)]
        if not gaps or gaps != [at for at in range(len(old)) if at not in set(right)]:
            return 0
        if len(left) < MIN_FIXED or len(left) < len(gaps):
            return 0            # опор должно быть больше, чем свободных, — иначе это не рамка
        stems = tuple((at, stem(vocab.word_of(new[at]) or "")) for at in left)
        key = (len(new), stems, tuple(gaps))
        index = self._by_key.get(key)
        if index is None:
            frame = Frame(len(new), tuple((at, new[at]) for at in left), stems, tuple(gaps))
            self._items.append(frame)
            index = len(self._items) - 1
            self._by_key[key] = index
            born = 1
        else:
            frame, born = self._items[index], 0
        for position, at in enumerate(gaps):
            group = frame.fillers[position]
            for one in (new[at], old[at]):
                if len(group) < MAX_FILLERS:
                    group.add(one)
                    self._by_word.setdefault(one, set()).add(index)
        self._link(frame, index)
        return born

    def fit(self, words: Sequence[int], vocab) -> List[Frame]:
        """Рамки, которым соответствует предложение: опорные основы на своих местах, та же длина."""
        out: List[Frame] = []
        seen: Set[int] = set()
        keys = [stem(vocab.word_of(one) or "") for one in words]
        for key in keys:
            for index in self._by_stem.get(key, ()):
                if index in seen:
                    continue
                seen.add(index)
                frame = self._items[index]
                if frame.length == len(words) and all(keys[at] == fixed for at, fixed in frame.stems):
                    out.append(frame)
        return out

    def bridge(self, one: int, members: Set[int]) -> Optional[Tuple["Frame", Set[int], int]]:
        """Гипотеза для слова one против множества членов.

        -> (рамка-источник, общие члены, число членов источника вне множества) или None:
        ни одна рамка с одним в заполнителях не делит член с members.
        """
        best: Optional[Tuple[Frame, Set[int], int]] = None
        for index in self._by_word.get(one, ()):
            frame = self._items[index]
            if len(frame.slots) != 1:
                continue             # класс — рамка с ОДНОЙ свободной позицией
            group = frame.fillers[0]
            if one not in group:
                continue
            shared = group & members
            extra = len(group - members - {one})
            if shared and (best is None or (len(shared), -extra) > (len(best[1]), -best[2])):
                best = (frame, shared, extra)
        return best

    def phrase(self, frame: Frame, member: int, vocab) -> str:
        """Шаблон рамки с подставленным членом: «киты дышат лёгкими»."""
        cells = frame.words(vocab).split(" ")
        for at in frame.slots:
            if at < len(cells):
                cells[at] = vocab.word_of(member) or ""
        return " ".join(cells)

    def to_json(self) -> list:
        """Рамки как данные файла."""
        return [[frame.length, [list(pair_) for pair_ in frame.fixed],
                 [[at, key] for at, key in frame.stems], list(frame.slots),
                 [sorted(group) for group in frame.fillers]] for frame in self._items]

    @classmethod
    def from_json(cls, data) -> "Frames":
        """Рамки из данных файла (чужой формат — пусто)."""
        fresh = cls()
        if not isinstance(data, list):
            return fresh
        for row in data:
            try:
                frame = Frame(int(row[0]), tuple((int(at), int(one)) for at, one in row[1]),
                              tuple((int(at), str(key)) for at, key in row[2]),
                              tuple(int(at) for at in row[3]))
                groups = [set(int(one) for one in group) for group in row[4]]
            except (TypeError, ValueError, IndexError):
                continue
            if len(groups) != len(frame.slots):
                continue
            frame.fillers = groups
            fresh._items.append(frame)
            fresh._by_key[frame.key()] = len(fresh._items) - 1
            fresh._link(frame, len(fresh._items) - 1)
        return fresh
