# -*- coding: utf-8 -*-
"""Память утверждений ума: голограммы фраз и слова пробела (этап 543).

Утверждение (фраза без знака вопроса) запоминается дважды: голограммой своих
слов (hphrase) — одна голограмма на фразу, — и мягкими кодами слов (слова
фразы учат контекст друг друга). По голограммам ум находит утверждение,
похожее на вопрос по структуре; по позиционному указателю — утверждения,
совпадающие с вопросом во всех позициях, кроме одной (рамка с другим словом).

Слово ПРОБЕЛА — слово, которое бывает в вопросах и не бывает в утверждениях
(«чем», «кто», «сколько» — без всякого списка): так ум узнаёт вопрос без
знака «?». Голограммы не пишутся на диск: после перезапуска память
восстанавливается из эпизодов (голограмма однозначно строится из предметов).

Кирпичики (вход -> выход):
- note(words, row, question) — фраза её словами: вопрос учит слова пробела,
  утверждение — голограмму, указатель позиций и контекст слов;
- gap(item) -> слово пробела?; gaps(words) -> слова пробела фразы;
- exact(words) -> номер утверждения, совпавшего слово в слово (-1 — нет);
- frame(words) -> {позиция расхождения -> [номера утверждений]} — рамки;
- text(idx) -> текст утверждения; live() -> сколько утверждений в памяти;
- rebuild(episodes) -> восстановить из эпизодов, возвращает число фраз.
"""
from __future__ import annotations

from typing import Callable, Dict, List, Sequence, Tuple

from . import text
from .hphrase import Phrases, Soft
from .lexicon import Lexicon

CAP = 20000          # сколько последних утверждений помнятся голограммами
GAP_MIN = 2          # слово пробела встретилось в вопросах не меньше стольких раз
WEIGHT_WITNESS = 4    # общих разрядов контекста у краёв фразы «X m Y», чтобы считать её подтверждением переноса (само m даёт 2)
GAP_RATIO = 6        # слово, бывающее и в утверждениях, — пробел, только если вопросов в столькие разы больше
                     # (проба: при переводе 3 слово «ворона» после одного факта и четырёх вопросов само становилось пробелом)


class Holo:
    """Голограммы утверждений и выученные слова пробела."""

    def __init__(self, lex: Lexicon) -> None:
        self.lex = lex
        self.phrases = Phrases(lex)
        self.soft = Soft(lex)
        self.rows: List[Tuple[int, Tuple[int, ...], int]] = []     # (голограмма, слова, номер эпизода)
        self.start = 0
        self.at_pos: Dict[Tuple[int, int], List[int]] = {}         # (позиция, слово) -> номера строк
        self.questions: Dict[int, int] = {}                        # в скольких вопросах встретился предмет
        self.statements: Dict[int, int] = {}                       # в скольких утверждениях
        self.degree: Callable[[int], int] = lambda item: 0         # сколько раз предмет встречался (для мягких кодов)

    def note(self, words: Sequence[int], row: int, question: bool) -> None:
        """Услышать фразу её словами."""
        if not words:
            return
        if question:
            for w in set(words):
                self.questions[w] = self.questions.get(w, 0) + 1
            return
        for w in set(words):
            for form in [w] + self.soft.heads(w):        # начала слова считаются тоже: «откладывает» и «откладывают» — одна семья
                self.statements[form] = self.statements.get(form, 0) + 1
        self.soft.learn(words, self.degree)
        if len(words) < 2:
            return
        idx = len(self.rows)
        self.rows.append((self.phrases.encode(words), tuple(words), row))
        for pos, w in enumerate(words):
            for form in [w] + self.soft.heads(w):
                self.at_pos.setdefault((pos, form), []).append(idx)
        while len(self.rows) - self.start > CAP:
            self.start += 1

    def gap(self, item: int) -> bool:
        """Слово пробела: бывающее в вопросах и не бывающее в утверждениях (выучено, без списка)."""
        asked = self.questions.get(item, 0)
        told = max([self.statements.get(item, 0)] + [self.statements.get(h, 0) for h in self.soft.heads(item)])
        if told:
            return asked >= GAP_MIN and asked >= GAP_RATIO * told     # слово или его форма бывают в утверждениях — пробел только по перевесу вопросов
        return asked >= 1                                          # слово встречалось только в вопросах — слово пробела с первого раза

    def middles(self, a: int, b: int) -> List[int]:
        """Средние слова услышанных фраз из трёх слов, связывающих a и b по краям."""
        out = []
        for form in [a] + self.soft.heads(a):
            for pos in (0, 2):
                for idx in self.at_pos.get((pos, form), ()):
                    stored = self.rows[idx][1]
                    if len(stored) == 3 and self.alike(stored[2 - pos], b) and stored[1] not in out:
                        out.append(stored[1])
        return out

    def weight(self, middle: int) -> float:
        """Переносит ли слово связи свойства с одного края на другой — из опыта: доля фраз «X m Y»,
        у которых X и Y похожи и без m (ещё один свидетель сверх самого слова связи).
        До опыта 3/4; одна-две неподтверждённые фразы ещё переносит (0,6; 0,5), третья без подтверждения — уже нет (0,43); подтверждённая фраза вес поднимает."""
        rows = set()
        for form in [middle] + self.soft.heads(middle):
            rows.update(self.at_pos.get((1, form), ()))
        pairs = consistent = 0
        for idx in rows:
            stored = self.rows[idx][1]
            if len(stored) != 3 or not self.alike(stored[1], middle):
                continue
            pairs += 1
            consistent += self.soft.shared(stored[0], stored[2]) >= WEIGHT_WITNESS
        return (3.0 + consistent) / (4.0 + pairs)

    def linked(self, a: int, b: int) -> int:
        """Сколько услышанных утверждений из трёх слов связывают слова a и b по краям («ворона это птица»
        связывает ворону и птицу; любое среднее слово — без знаний о языке). Формы слов считаются одним словом."""
        count = 0
        for form in [a] + self.soft.heads(a):
            for pos in (0, 2):
                for idx in self.at_pos.get((pos, form), ()):
                    stored = self.rows[idx][1]
                    if len(stored) == 3 and self.alike(stored[2 - pos], b):
                        count += 1
        return count

    def gaps(self, words: Sequence[int]) -> List[int]:
        """Слова пробела во фразе."""
        return [w for w in words if self.gap(w)]

    def live(self) -> int:
        """Сколько утверждений в памяти."""
        return len(self.rows) - self.start

    def text(self, idx: int) -> str:
        """Текст утверждения по номеру строки памяти."""
        return text.join([self.lex.name(i) for i in self.rows[idx][1]])

    def exact(self, words: Sequence[int]) -> int:
        """Утверждение, совпадающее с фразой слово в слово (-1 — такого не слышали)."""
        wanted = tuple(words)
        for idx in self.at_pos.get((0, wanted[0]), ()):
            if idx >= self.start and self.rows[idx][1] == wanted:
                return idx
        return -1

    def frame(self, words: Sequence[int]) -> Dict[int, List[int]]:
        """Утверждения той же длины, совпадающие с фразой во всех позициях, кроме одной:
        {позиция расхождения -> номера строк}."""
        size = len(words)
        seen: Dict[int, int] = {}
        for pos, w in enumerate(words):
            for form in [w] + self.soft.heads(w):
                for idx in self.at_pos.get((pos, form), ()):
                    if idx >= self.start and len(self.rows[idx][1]) == size:
                        seen[idx] = seen.get(idx, 0) + 1
        out: Dict[int, List[int]] = {}
        for idx in seen:
            stored = self.rows[idx][1]
            off = [p for p in range(size) if not self.alike(words[p], stored[p])]   # позиции, где слова не одной формы
            if len(off) == 1:
                out.setdefault(off[0], []).append(idx)
        return out

    def alike(self, a: int, b: int) -> bool:
        """Слова одной формы: совпадают или делят начало («птица» и «птицы» делят «^пти»)."""
        if a == b:
            return True
        heads_a = set(self.soft.heads(a))
        return any(head in heads_a for head in self.soft.heads(b))

    def rebuild(self, episodes) -> int:
        """Восстановить память из эпизодов после перезапуска. Возвращает число фраз."""
        count = 0
        for row in range(episodes.start, len(episodes.rows)):
            words, question = [], False
            for item in episodes.rows[row][0]:
                name = self.lex.name(item)
                if name == "e:?":
                    question = True
                elif name.startswith("w:"):
                    words.append(item)
            self.note(words, row, question)
            count += 1
        return count
