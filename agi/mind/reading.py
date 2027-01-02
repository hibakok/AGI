# -*- coding: utf-8 -*-
"""ЧТЕНИЕ: прочитанное становится знанием (этап 563).

Зачем: весь громоздкий опыт — статьи искателя, книги, чужие диалоги — слышали только
счётчик n-грамм и кольцо трансформера (mind.hear_items, ветка bulk); эпизоды, связи и
голограммы его не видели. Ни один путь ответа не мог достать факт из прочитанного,
пока трансформер не сделает ~10^9 шагов сна. Ум, не учащийся из прочитанного, не
станет AGI: почти всё знание приходит через текст.

Орган хранит каждое предложение громоздкого текста и файла опыта строкой чтения: текст,
роль, был ли вопрос и номер ответа на него. Обратный указатель «предмет -> строки»
построен по словам и началам слов (кусок «^кис» у «кислород», «кислорода»): формы одного
слова находят одну строку. Редкость предмета узнаётся из самого чтения — в скольких строках
он был; предмет из больше COMMON_MIN строк и больше COMMON_SHARE всех строк (частые «что»,
«и») темой не бывает: у него нет различающей силы, а его список перебирать дорого.
Никаких списков слов.

Вопросные слова («что», «кто», «такое») орган тоже узнаёт из опыта, двумя способами:
(1) из пары «вопрос -> ответ» (ответ учителя, ответ самого ума, чужой диалог искателя):
исчезнувшие между вопросом и ответом слова — вопросные, оставшиеся — тема (сравнение
по началам слов: «дышит» и «дышат» — одна тема);
(2) слово, стоявшее хотя бы в одном прочитанном вопросе (самочтение документации, чужие
вопросы) и хоть раз спрошенное живьём, — вопросное, если читано реже, чем в READ_ASK раз
чаще спрошено.
Одной редкости мало: на малом чтении «что» реже темы из файла, и якорем становилось
вопросное слово. Доля живых вопросов вопросным словом НЕ делает: тема, о которой спросили
повторно, так сама становилась вопросной и ум замолкал о ней (замер этапа 563).

Поиск: ЯКОРЬ — самый редкий знакомый предмет запроса — обязан быть в строке (и строки
других форм его слова); покрытие — доля веса запроса, найденная в строке. Слово, которого
нет в чтении вместе со всем своим началом, — тема, которой ум не читал: ум молчит (не
угадывает). Строка с наибольшим покрытием — ответ пути READ; если это вопрос, ответом
служит ответ на него; строка-вопрос без ответа знанием не считается.
Пороги (замер tools/stage563_check на документации репозитория, 5 552 предложений, и на
живой программе): READ_MIN = 0,5 — строка с темой покрывает 0,5–1,0, строка, где якорем
стал невиданный вопросный вопрос, — 0,45–0,5 и молчит; COMMON_MIN = 2000 — меньшее чтение
не считает слово частым.

Кирпичики: Reading(lex); items(pairs) -> предметы; add(pairs, role, text) -> номер строки;
note_ask(pairs) — живой вопрос; note_pair(q_pairs, a_pairs) — пара живого диалога;
find(cue, top) -> [(покрытие, номер)]; answer(cue) -> (текст, покрытие) или None; df(item);
to_lines()/load_lines() — текст и счётчики; to_index_bytes()/load_index_bytes() — указатель.
"""
from __future__ import annotations

import math
from array import array
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from . import text

READING_CAP = 1_000_000   # сколько строк чтения живёт в памяти (старейшие уходят)
READ_MIN = 0.5            # покрытие вопроса, с которого строка чтения — ответ
COMMON_MIN = 2000         # строк, с которых частое слово может перестать быть темой
COMMON_SHARE = 0.02       # доля строк: слово из большего числа строк — частое
READ_ASK = 4              # слово из прочитанного вопроса вопросно, лишь когда читано реже, чем во столько раз чаще спрошено


def _heads(name: str) -> List[str]:
    """Начало слова — самый длинный кусочек с границей начала и без границы конца («^кис» у
    «кислород»); трёхбуквенного начала мало: «^ки» делит кит и кислород (замер этапа 563)."""
    grams = text.grams(name)
    heads = [g for g in grams if g.startswith("g:^") and not g.endswith("$")]
    return heads[-1:] or heads or grams[:1]


class Reading:
    """Память прочитанного: предложения с обратным указателем предметов."""

    def __init__(self, lex) -> None:
        self.lex = lex
        self.texts: List[str] = []
        self.roles: List[str] = []
        self.questions: List[bool] = []       # была ли строка вопросом
        self.index: Dict[int, array] = {}
        self.replies: Dict[int, int] = {}     # вопрос -> номер строки-ответа
        self.start = 0                        # первая живая строка (старшие ушли)
        self._pending = -1                    # строка вопроса, ждущая ответа другого говорящего
        self.dropped = 0                      # сколько строк вытеснено потолком
        self.asked: Dict[int, int] = {}       # предмет -> в скольких живых вопросах он был
        self.asked_total = 0                  # сколько живых вопросов услышано (мера)
        self.qrows: Dict[int, int] = {}       # предмет -> в скольких прочитанных вопросах он был
        self.gaps: Dict[int, int] = {}        # предмет -> в скольких парах он был в вопросе, но не в ответе
        self.paired: Dict[int, int] = {}      # предмет -> в скольких парах «вопрос -> ответ» он был в вопросе

    def __len__(self) -> int:
        """Число живых строк."""
        return len(self.texts) - self.start

    def items(self, pairs: Sequence[Tuple[int, str]]) -> List[int]:
        """Предметы строки или запроса: слова и начала слов; pairs — (номер, имя предмета)."""
        out: List[int] = []
        for number, name in pairs:
            if not name.startswith("w:"):
                continue
            out.append(number)
            out.extend(self.lex.id(g) for g in _heads(name))
        return out

    # --- учёт ------------------------------------------------------------------

    def add(self, pairs: Sequence[Tuple[int, str]], role: str, text_in: str) -> int:
        """Запомнить предложение чтения; вопрос связывается со следующим предложением другого
        говорящего — это пара «вопрос -> ответ». -> номер строки."""
        row = len(self.texts)
        self.texts.append(text_in)
        self.roles.append(role)
        question = any(name == "e:?" for _n, name in pairs)
        self.questions.append(question)
        if self._pending >= 0 and self.roles[self._pending] != role:
            self.replies[self._pending] = row
            self.note_pair(self._pairs_of(self._pending), pairs)
            self._pending = -1
        if question:
            self._pending = row
        for item in set(self.items(pairs)):
            postings = self.index.get(item)
            if postings is None:
                postings = self.index[item] = array("q")
            postings.append(row)
            if question:
                self.qrows[item] = self.qrows.get(item, 0) + 1
        while len(self.texts) - self.start > READING_CAP:
            self.start += 1
            self.dropped += 1
        if self.start > 1000 and self.start * 2 > len(self.texts):
            self._rebuild()
        return row

    def _pairs_of(self, row: int) -> List[Tuple[int, str]]:
        """Предметы сохранённой строки: текст — через тот же токенизатор, что и слух ума."""
        names = [name for name, _kind in text.tokens(self.texts[row])]
        return [(self.lex.id(name), name) for name in names]

    def cue(self, row: int) -> List[int]:
        """Предметы сохранённой строки чтения — запрос для поиска строк о том же (школа чтения, этап 565)."""
        return self.items(self._pairs_of(row))

    def note_ask(self, pairs: Sequence[Tuple[int, str]]) -> None:
        """Услышан живой вопрос человека: сосчитать его слова и их начала (прочитанные
        вопросы считает add — живая мера «доля вопросов» строится только по живым)."""
        self.asked_total += 1
        for item in set(self.items(pairs)):
            self.asked[item] = self.asked.get(item, 0) + 1

    def note_pair(self, question: Sequence[Tuple[int, str]], answer: Sequence[Tuple[int, str]]) -> None:
        """Пара «вопрос -> ответ»: слова вопроса, которых нет в ответе (ни самим словом, ни
        своим началом), — вопросные."""
        given = set(self.items(answer))
        for number, name in question:
            if not name.startswith("w:"):
                continue
            heads = [self.lex.id(g) for g in _heads(name)]
            self._tally(number, number not in given and not any(h in given for h in heads))
            for head in heads:
                self._tally(head, head not in given)

    def _tally(self, item: int, gap: bool) -> None:
        """Счёт пары для предмета: был в вопросе; gap — в ответе его не оказалось."""
        self.paired[item] = self.paired.get(item, 0) + 1
        if gap:
            self.gaps[item] = self.gaps.get(item, 0) + 1

    def marker(self, item: int) -> bool:
        """Вопросное ли слово (два способа — докстринг модуля)."""
        paired = self.paired.get(item, 0)
        if paired and 2 * self.gaps.get(item, 0) >= paired:
            return True
        if paired and 2 * self.gaps.get(item, 0) < paired:
            return False                       # слово бывшее в ответах чаще, чем исчезало, — тема
        asked = self.asked.get(item, 0)
        return asked > 0 and self.qrows.get(item, 0) > 0 and self.df(item) < READ_ASK * asked   # живьём спрошено, стояло в прочитанном вопросе, читано редко

    def _rebuild(self) -> None:
        """Выбросить из указателя номера ушедших строк."""
        for item, postings in list(self.index.items()):
            kept = array("q", (r for r in postings if r >= self.start))
            if kept:
                self.index[item] = kept
            else:
                del self.index[item]

    # --- поиск -----------------------------------------------------------------

    def df(self, item: int) -> int:
        """В скольких строках предмет встречался (включая уже ушедшие до перестройки)."""
        return len(self.index.get(item, ()))

    def _weight(self, item: int) -> float:
        """Различающая сила предмета: вопросный — 0; редкий весит больше; частый — 0;
        незнакомый — 0 (его оценивает якорь в find, а не вес)."""
        if self.marker(item):
            return 0.0
        df = self.df(item)
        if not df:
            return 0.0
        if df >= COMMON_MIN and df > COMMON_SHARE * max(1, len(self)):
            return 0.0
        return math.log((len(self) + 2.0) / (df + 1.0))    # слово каждой строки весит чуть выше нуля

    def find(self, cue: Iterable[int], top: int = 3) -> List[Tuple[float, int]]:
        """Строки с предметами запроса: [(покрытие 0..1, номер)] по убыванию покрытия,
        при равенстве — прочитанные раньше (первое упоминание в тексте). ЯКОРЬ: самый редкий
        знакомый предмет запроса обязан быть в строке — иначе на малом чтении «что такое»
        весит как тему и строка без неё побеждает (замер этапа 563). Единственное слово,
        которого нет в чтении вместе со своим началом, — непрочитанная тема: []."""
        weights = {item: self._weight(item) for item in set(cue) if isinstance(item, int) and 0 <= item < len(self.lex)}
        known = {item: w for item, w in weights.items() if w > 0.0}
        strange = [item for item in weights if self.lex.name(item).startswith("w:") and not self.marker(item)
                   and not self.df(item)
                   and not any(self.df(self.lex.id(g)) for g in _heads(self.lex.name(item)))]
        if strange or not known:
            return []                           # слово, которого ум не читал (с его началом), — непрочитанная тема: не угадывает
        anchor = self._anchor(known)
        anchored = set(self.index.get(anchor, ()))      # строки, где есть самый редкий предмет запроса
        if self.lex.name(anchor).startswith("w:"):      # ...и строки других его форм (то же начало слова)
            for head in _heads(self.lex.name(anchor)):
                anchored.update(self.index.get(self.lex.id(head), ()))
        hits: Dict[int, float] = {}
        for item, w in known.items():
            for row in self.index.get(item, ()):
                if row >= self.start and row in anchored:
                    hits[row] = hits.get(row, 0.0) + w
        total = sum(known.values())
        ranked = sorted(((s / total, r) for r, s in hits.items()), key=lambda t: (-t[0], t[1]))
        return ranked[:top]

    def _anchor(self, known: Dict[int, float]) -> int:
        """Самый редкий знакомый предмет запроса; при равной редкости — тот, чья лучшая строка
        содержит больше других предметов запроса (тема сходится с другими словами вопроса,
        предлог «в» — нет; замер этапа 563)."""
        best = max(known.values())
        tied = [i for i, w in known.items() if w >= best - 1e-9]
        if len(tied) == 1:
            return tied[0]
        rows = {i: set(self.index.get(i, ())) for i in known}
        return max(tied, key=lambda i: (max((sum(1 for j in known if r in rows[j]) for r in rows[i]), default=0), -i))

    def answer(self, cue: Iterable[int]) -> Optional[Tuple[str, float]]:
        """Ответ чтением: (текст строки или ответа на неё, покрытие) или None — ниже READ_MIN.
        Строка-вопрос без ответа знанием не считается."""
        for coverage, row in self.find(cue, 5):
            if coverage < READ_MIN:
                return None
            if not self.questions[row] or row in self.replies:
                return self.texts[self.replies.get(row, row)], coverage
        return None

    # --- диск ------------------------------------------------------------------

    def to_lines(self) -> List[str]:
        """Строки текста: роль, признак вопроса, номер вопроса (у ответа) или −1, текст;
        в конце — живые вопросы «a», прочитанные вопросы «q», пары «p», исчезнувшие «g»."""
        questions = {answer: ask for ask, answer in self.replies.items()}
        lines = ["{}\t{}\t{}\t{}".format(role, "1" if self.questions[r] else "0", questions.get(r, -1), body)
                 for r, (role, body) in enumerate(zip(self.roles, self.texts))]
        for mark, table in (("a", self.asked), ("q", self.qrows), ("p", self.paired), ("g", self.gaps)):
            lines += ["{}\t{}\t{}".format(mark, item, n) for item, n in sorted(table.items())]
        return lines + ["a\t-1\t{}".format(self.asked_total)]

    def load_lines(self, lines: Iterable[str]) -> None:
        """Восстановить строки текста, связи и счётчики; указатель предметов читается отдельно
        (load_index_bytes) — без него чтение молчит, тексты сохранены."""
        for line in lines:
            parts = line.split("\t", 3)
            if len(parts) < 3:
                continue
            role, key, count = parts[0], parts[1], parts[2]
            if role in ("a", "q", "p", "g"):
                table = {"a": self.asked, "q": self.qrows, "p": self.paired, "g": self.gaps}[role]
                if int(key) < 0:
                    self.asked_total = int(count)
                else:
                    table[int(key)] = int(count)
                continue
            if len(parts) != 4:
                continue
            row = len(self.texts)
            self.texts.append(parts[3])
            self.roles.append(role)
            self.questions.append(key == "1")
            if int(count) >= 0:
                self.replies[int(count)] = row

    def to_index_bytes(self) -> bytes:
        """Указатель одним массивом целых: предмет, число строк, номера строк — подряд."""
        out = array("q")
        for item, postings in sorted(self.index.items()):
            out.append(item)
            out.append(len(postings))
            out.extend(postings)
        return out.tobytes()

    def load_index_bytes(self, data: bytes) -> None:
        """Восстановить указатель из массива целых; чужой формат — указатель пуст."""
        flat = array("q")
        try:
            flat.frombytes(data)
        except ValueError:
            return
        at = 0
        while at + 1 < len(flat):
            item, count = flat[at], flat[at + 1]
            self.index[item] = flat[at + 2:at + 2 + count]
            at += 2 + count
