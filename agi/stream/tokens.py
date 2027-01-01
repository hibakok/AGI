# -*- coding: utf-8 -*-
"""Словарь Потока и токенайзер: любой текст — номера токенов.

Вход — текст; выход — список номеров; функция — одна валюта для всего
опыта. Слова (буквы и цифры подряд) и одиночные знаки, нижний регистр.
Знаки — канал смысла (вопрос, тире, равенство), поэтому остаются токенами.
Новое слово получает номер, пока активных слов меньше vocab_max. Слово без
своего номера (этап 509) режется на ПОДСЛОВА — односимвольные куски и слияния,
выученные из опыта (subwords.py): никакое слово не теряется, а общие куски
разных редких слов несут общую статистику (прежде — корзина crc32). Словарь
растёт всю жизнь (этап 484): слово-кандидат,
повторившееся не меньше PROMOTE_MIN раз и чаще самого редкого активного
слова, получает СВОЙ номер, а редчайшее слово уступает место (счёт — в
корзину). Номера никогда не переиспользуются: прежние клетки знания не
приписываются новому слову. Служебные номера — маркеры говорящих и концовок.

Кирпичики: tokenize (текст -> слова), Vocab.id_of (слово -> номер, счёт
кандидата, повышение), Vocab.bucket_of (слово -> номер корзины),
Vocab.encode (текст -> номера), Vocab.word_of (номер -> слово или None),
Vocab.count (учёт встреч для негативного сэмплирования), Vocab.log_prior
(априорный логит частоты), to_json/from_json.
"""
from __future__ import annotations

import heapq
import re
import zlib
from math import log
from typing import Dict, List, Optional

from .config import Config
from .subwords import SUB_BASE, Subwords

PAD = "<пусто>"     # номер 0: никогда не порождается
USER = "<п>"        # говорит человек
AGENT = "<а>"       # говорит программа
END = "<к>"         # конец реплики
FILE = "<ф>"        # канал файла/книги
EVENT = "<с>"       # канал событий (миры, восприятие)
BEGIN = "<б>"       # начало фрагмента после разрыва окна
RESERVED = (PAD, USER, AGENT, END, FILE, EVENT, BEGIN)
COMMON_MIN = 16   # меньше посчитанных слов — «частых» нет: любой предмет в малом словаре част (этап 550)
PAD_ID, USER_ID, AGENT_ID, END_ID = 0, 1, 2, 3
FILE_ID, EVENT_ID, BEGIN_ID = 4, 5, 6

_WORD = re.compile(r"\w+|[^\w\s]")
BUCKET_BASE = 1 << 30   # номера корзин начинаются здесь: растущим номерам слов никогда не встретиться


def tokenize(text: str) -> List[str]:
    """Слова и одиночные знаки в нижнем регистре («Сколько? Будет» -> 3)."""
    return _WORD.findall(text.lower())


PROMOTE_MIN = 3       # столько встреч слову вне словаря, чтобы получить номер (этап 484)
WAITING_CAP = 20000   # потолок памяти слов-кандидатов (редчайшие забываются)


class Vocab:
    """Словарь, растущий всю жизнь: слово -> номер, счётчики встреч, таблица частот.

    Активные слова (не больше vocab_max) имеют собственные номера; слово
    сверх потолка попадает в корзину по crc32 и считается кандидатом. Когда
    кандидат встретился не меньше PROMOTE_MIN раз и чаще самого редкого
    активного слова — он получает СВОЙ номер (новый, никогда не занятый:
    старое знание не приписывается новому слову), а редчайшее слово уступает
    место и его счёт переходит в корзину. Так словарь не замерзает после
    первых vocab_max слов: любое слово, которое пользователь повторяет,
    Поток рано или поздно выучивает.
    """

    def __init__(self, config: Config) -> None:
        self.config = config
        self._ids: Dict[str, int] = {}       # активное слово -> номер
        self._words: Dict[int, str] = {}     # номер активного слова -> слово
        self._counts: Dict[int, int] = {}
        self._floor_key, self._floor_value = -1, 0   # кэш common_floor (этап 550)
        self.total = 0
        self._table: List[int] = []
        self._table_at = 0
        self._pow: Dict[int, float] = {}   # номер -> счёт^0.75 (веса сэмплирования)
        self._logn: Dict[int, float] = {}  # номер -> ln(счёт + 1/2) для априорной частоты
        self.pow_total = 0.0
        self._top: List[int] = []          # самые частые номера (кэш)
        self._top_at = 0                   # total на момент сортировки
        self._marks: Optional[frozenset] = None   # номера, начинающие фразу
        self._marks_at = 0
        self._waiting: Dict[str, int] = {} # слово вне словаря -> встречи (кандидаты)
        self._waiting_at = WAITING_CAP   # память кандидатов, при превышении которой — просмотр забвения (этап 507)
        self._heap: list = []            # ленивая куча (счёт, номер) активных слов: редчайшее — без просмотра всех
        self._queue: set = set()          # кандидаты, ждущие решения в count()
        self.next_id = len(RESERVED)       # следующий свободный номер
        self.promoted = 0                  # сколько слов получили номер повышением
        self.pieces = Subwords(getattr(config, "pieces_max", 0))   # подслова открытого словаря (этап 509; чужой конфиг без поля — только база)

    def size(self) -> int:
        """Полное число номеров (служебные + активные слова + корзины + куски подслов)."""
        return len(RESERVED) + len(self._words) + self.config.buckets + self.pieces.total()

    def speakable(self) -> int:
        """Сколько номеров можно произнести (служебные и слова)."""
        return len(RESERVED) + len(self._words)

    def words(self) -> int:
        """Сколько разных слов имеют собственный номер."""
        return len(self._words)

    def word_of(self, index: int) -> Optional[str]:
        """Слово по номеру; корзина редких или уступивший номер — None."""
        if index < len(RESERVED):
            return RESERVED[index]
        return self._words.get(index)

    def bucket_of(self, word: str) -> int:
        """Номер корзины слова сверх потолка словаря (crc32)."""
        return BUCKET_BASE + zlib.crc32(word.encode("utf-8")) % self.config.buckets

    def id_of(self, word: str) -> int:
        """Номер слова: активное — свой номер; новое — номер или корзина и счёт кандидата."""
        index = self._ids.get(word)
        if index is not None:
            return index
        if len(self._words) < self.config.vocab_max:
            index = self._born(word)
        else:
            index = self.bucket_of(word)
            seen = self._waiting.get(word, 0) + 1
            self._waiting[word] = seen
            if len(self._waiting) > self._waiting_at:     # этап 507: просмотр забвения — раз на WAITING_CAP новых слов
                self._forget_rare()
            if seen >= PROMOTE_MIN:
                self._queue.add(word)      # повышение решится в count(): по свежим счётам
        return index

    def _born(self, word: str) -> int:
        """Новое слово получает свободный номер."""
        index = self.next_id
        self.next_id += 1
        self._ids[word] = index
        self._words[index] = word
        return index

    def _promote(self, word: str, seen: int) -> bool:
        """Кандидат чаще редчайшего активного слова: занять его место. -> удалось ли."""
        counts = self._counts
        victim = self._rarest()
        if counts.get(victim, 0) >= seen:
            return False
        old = self._words.pop(victim)
        del self._ids[old]
        moved = counts.get(victim, 0)
        self._set_count(victim, 0)                # счёт уступившего переходит в его корзину
        counts.pop(victim, None)
        self._pow.pop(victim, None)
        self._logn.pop(victim, None)
        self._set_count(self.bucket_of(old), counts.get(self.bucket_of(old), 0) + moved)
        index = self._born(word)
        bucket = self.bucket_of(word)
        moved = min(seen, counts.get(bucket, 0))    # прошлые встречи слова жили в корзине
        self._set_count(index, moved)
        if moved:
            self._set_count(bucket, counts[bucket] - moved)
        self._waiting.pop(word, None)
        self.promoted += 1
        self._table, self._top, self._table_at = [], [], 0
        return True

    def _rarest(self) -> int:
        """Редчайшее активное слово (при равном счёте — младший номер) из ленивой кучи. Этап 507: прежде
        кандидат на повышение просматривал все активные слова (тысячи кандидатов в большой порции
        богатого текста держали счёт словаря секундами). Вершина с устаревшим счётом или уступленным
        номером сбрасывается; куча пуста или разрослась — строится из счётов."""
        counts = self._counts
        while self._heap:
            count, index = self._heap[0]
            if index in self._words and counts.get(index, 0) == count:
                return index
            heapq.heappop(self._heap)
        self._rebuild_heap()
        return self._heap[0][1]

    def _rebuild_heap(self) -> None:
        """Куча редкости из текущих счётов активных слов (пустая или вчетверо разросшаяся)."""
        self._heap = [(count, index) for index, count in self._counts.items() if index in self._words]
        heapq.heapify(self._heap)

    def _forget_rare(self) -> None:
        """Память кандидатов полна: забыть встреченных один раз, затем дважды, затем лишние сверх
        потолка (редчайшие). Просмотр — раз на WAITING_CAP новых слов (этап 507: прежде каждое новое
        слово сверх потолка стоило полный просмотр 20 тысяч — кодирование 800 тыс. токенов Википедии
        замедлялось в 7 раз)."""
        for word in [w for w, n in self._waiting.items() if n <= 1]:
            del self._waiting[word]
        if len(self._waiting) > WAITING_CAP:
            for word in [w for w, n in self._waiting.items() if n <= 2]:
                del self._waiting[word]
        for word in sorted(self._waiting, key=self._waiting.get)[:len(self._waiting) - WAITING_CAP]:
            del self._waiting[word]
        self._waiting_at = len(self._waiting) + WAITING_CAP

    def _set_count(self, index: int, count: int) -> None:
        """Задать счёт номера, обновив веса сэмплирования."""
        before = self._counts.get(index, 0)
        self.total += count - before
        was = self._pow.get(index, 0.0)
        self._logn.pop(index, None)
        if count <= 0:                 # пустой номер исчезает из счёта и сэмплирования
            self._counts.pop(index, None)
            self._pow.pop(index, None)
            self.pow_total -= was
            return
        self._counts[index] = count
        now = count ** 0.75
        self._pow[index] = now
        self.pow_total += now - was
        if index in self._words:
            heapq.heappush(self._heap, (count, index))    # активное слово изменило счёт — новая вершина

    def encode(self, text: str) -> List[int]:
        """Текст -> номера (встречи не считаются; кандидаты — считаются). Активное слово — один
        номер; слово без своего номера — куски подслов (этап 509: открытое словарное пространство)."""
        out: List[int] = []
        words = self._words
        for word in tokenize(text):
            index = self._ids.get(word)
            if index is None:
                index = self.id_of(word)
            if index in words:
                out.append(index)
            else:
                out.extend(self.pieces.encode(word))
                if self.pieces.hear():
                    self.pieces.learn(self._waiting)      # редких слов накопилось — выучить слияния
        return out

    def decode(self, ids: List[int]) -> List[str]:
        """Номера -> слова (куски режутся по границам-«▁»; служебные и чужие номера пропускаются) —
        точное обращение encode для любого текста."""
        out, glue = [], []
        for index in ids:
            if index >= SUB_BASE:
                glue.append(index)
                continue
            if glue:
                out.extend(self.pieces.words(glue))
                glue = []
            word = self.word_of(index) if index >= len(RESERVED) else None
            if word is not None:
                out.append(word)
        if glue:
            out.extend(self.pieces.words(glue))
        return out

    def count(self, ids: List[int]) -> None:
        """Учесть встречи номеров и поднять таблицу частот."""
        counts = self._counts
        powers = self._pow
        touched = set()                      # активные слова этой порции: их новые счёты — в кучу редкости
        for index in ids:
            before = counts.get(index, 0)
            counts[index] = before + 1
            was = powers.get(index, 0.0)
            now = (before + 1) ** 0.75
            powers[index] = now
            self.pow_total += now - was
            self._logn.pop(index, None)
            if index in self._words:
                touched.add(index)
        self.total += len(ids)
        for index in touched:
            heapq.heappush(self._heap, (counts[index], index))
        if len(self._heap) > 4 * len(self._words) + 64:
            self._rebuild_heap()
        if self._queue:
            self._promote_queued()
        if self.total >= self._table_at:
            self._rebuild_table()

    def _promote_queued(self) -> None:
        """Решить судьбу кандидатов: чаще редчайшего активного слова — получить номер."""
        for word in sorted(self._queue, key=lambda w: (-self._waiting.get(w, 0), w)):
            if word not in self._ids:
                self._promote(word, self._waiting.get(word, 0))
        self._queue.clear()

    def _rebuild_table(self) -> None:
        """Таблица частот (степень 0,75 — как word2vec): частые чуть реже."""
        table: List[int] = []
        powers = self._pow
        for index, weight in powers.items():
            if weight <= 0:
                continue
            reps = max(1, int(weight))
            table.extend([index] * reps)
        self._table = table or [PAD_ID]
        self._table_at = max(64, int(self.total * 1.3))

    def log_prior(self, index: int) -> float:
        """Априорный логит номера: ln частоты со сглаживанием (этап 477).

        Частота берётся из счётчиков встреч (те же данные, что и сэмплы
        негативов), поэтому модель начинает с базовой линии частот слов
        и учится отклонению от неё — контексту. Счёт нулевой — как
        половина встречи.
        """
        value = self._logn.get(index)
        if value is None:
            value = self._logn[index] = log(self._counts.get(index, 0) + 0.5)
        return value - log(self.total + 0.5 * self.size())

    def frequency(self, word: str) -> int:
        """Сколько раз активное слово встречалось в потоке (0 — слова нет в активных). Этап 550:
        заземление узнаёт частые слова («это») из самого опыта, без словаря служебных слов."""
        index = self._ids.get(word)
        if index is None or index >= self.config.vocab_max:
            return 0
        return self._counts.get(index, 0)

    def common_floor(self, top: int = 200) -> int:
        """Счёт top-го по частоте активного слова (0 — словарь мал, частых нет); кэш по размеру таблицы.
        Слова с не меньшим счётом — частые: темы, не предметы."""
        counts = self._counts
        if self._floor_key == len(counts):
            return self._floor_value
        values = sorted(counts.values(), reverse=True)
        rank = min(top, max(1, len(values) // 8))   # малый словарь: верхняя восьмёрка; большой — top слов
        floor = values[rank] if len(values) >= COMMON_MIN and len(values) > rank else 0
        self._floor_key, self._floor_value = len(counts), floor
        return floor

    def weight_of(self, index: int) -> float:
        """Вероятность номера в таблице сэмплирования (счёт^0.75 / сумма)."""
        total = self.pow_total
        if total <= 0.0:
            return 1.0
        return self._pow.get(index, 0.0) / total

    def table(self) -> List[int]:
        """Таблица для негативного сэмплирования (номера по частоте)."""
        if not self._table:
            self._rebuild_table()
        return self._table

    def freq(self, index: int) -> float:
        """Априорная вероятность номера — доля встреч (до первого опыта — 0)."""
        return self._counts.get(index, 0) / self.total if self.total else 0.0

    def smooth(self, index: int) -> float:
        """Доля номера со сглаживанием «половина встречи»: невстреченный — не ноль."""
        return (self._counts.get(index, 0) + 0.5) / (self.total + 0.5 * self.size())

    def top(self, need: int) -> List[int]:
        """Самые частые номера (кэш пересортировывается при росте опыта на четверть)."""
        if not self._top or self.total > self._top_at * 1.25:
            self._top = [index for index, _ in sorted(self._counts.items(),
                                                      key=_second, reverse=True)[:max(need, 64)]]
            self._top_at = self.total
        return self._top[:need]

    def counts(self) -> Dict[int, int]:
        """Счётчики встреч номеров (только чтение — для классов слов)."""
        return self._counts

    def sentence_marks(self) -> frozenset:
        """Номера, начинающие фразу: служебные маркеры и концы предложений (. ! ?)."""
        if self._marks is None or len(self._words) > self._marks_at * 1.25 + 64:
            marks = {USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID}
            for sign in (".", "!", "?"):
                index = self._ids.get(sign)
                if index is not None:
                    marks.add(index)
            self._marks = frozenset(marks)
            self._marks_at = len(self._words)
        return self._marks

    def to_json(self) -> dict:
        """Словарь как данные файла."""
        waiting = {w: n for w, n in self._waiting.items() if n >= 2}
        return {"words": [[i, w] for i, w in self._words.items()],
                "counts": {str(k): v for k, v in self._counts.items()},
                "total": self.total, "next_id": self.next_id,
                "promoted": self.promoted, "waiting": waiting, "pieces": self.pieces.to_json()}

    @classmethod
    def from_json(cls, data: dict, config: Config) -> "Vocab":
        """Словарь из данных файла (чужой формат — пустой словарь)."""
        vocab = cls(config)
        try:
            for at, item in enumerate(data["words"]):
                index, word = ((len(RESERVED) + at, str(item)) if isinstance(item, str)
                               else (int(item[0]), str(item[1])))
                vocab._words[index] = word
                vocab._ids[word] = index
            vocab._counts = {int(k): int(v) for k, v in data["counts"].items()}
            vocab.total = int(data["total"])
            vocab._pow = {k: v ** 0.75 for k, v in vocab._counts.items()}
            vocab.pow_total = sum(vocab._pow.values())
            vocab.next_id = int(data.get("next_id") or (max(vocab._words) + 1 if vocab._words else len(RESERVED)))
            vocab.promoted = int(data.get("promoted", 0))
            vocab._waiting = {str(w): int(n) for w, n in data.get("waiting", {}).items()}
            vocab._queue = {w for w, n in vocab._waiting.items() if n >= PROMOTE_MIN}
            vocab.pieces = Subwords.from_json(data.get("pieces"), config.pieces_max)   # этап 509
        except (KeyError, TypeError, ValueError, IndexError):
            return cls(config)
        return vocab


def _second(item) -> int:
    """Второй элемент пары (ключ сортировки частот)."""
    return item[1]
