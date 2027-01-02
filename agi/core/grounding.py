# -*- coding: utf-8 -*-
"""ЗАЗЕМЛЕНИЕ: знание программы по теме фразы — в контекст голоса обучаемой модели (этап 550).

Зачем: голос Башни (apprentice.tower_propose) строился только по памяти
разговора — последние 127 токенов журнала. Факты, выученные рукописной памятью
(«ворона это птица»), и обороты диалога недельной давности оставались вне её
окна: мозг не мог ответить тем, что программа «знает». Копирование из контекста
даётся даже слабой модели легче припоминания из весов, — поэтому знание
показывается ей в окне, как шпаргалка. Никаких ключевых слов: тема фразы —
её слова, знание — строки, где есть сходные по основе слова.

Вход — фраза человека и состояние; выход — строки знаний и номера токенов
конекста голоса «<ф> факты <п> вопрос <к> <а> ответ <к> … <п> фраза <к> <а>»
поверх памяти разговора. Функция — один источник заземления для всех голосов
обучаемой модели.

Кирпичики:
- Grounding(memory, episodes, vocab, mind) — индекс «ключ основы -> строки знаний»;
  перестраивается сам, когда память меняется (версия) или эпизодов стало больше; строки
  чтения (этап 563, mind.reading) не индексируются — ищутся по теме фразы при каждом запросе;
- Grounding.lines(phrase) -> [(вид, текст, ответ)] — до LINES строк: прочитанные
  предложения по теме (вид «прочитано», ближе всех к фразе), факты памяти (вид «факт»)
  и пары «вопрос -> ответ» эпизодов ума (вид «пара»), по убыванию числа слов фразы в строке;
- context(phrase, state, limit) -> номера токенов — заземление не длиннее
  TOKENS токенов, затем память разговора и фраза (talkmem.context).

Правила честности: строка знания — только то, что программа слышала (факты
памяти, эпизоды); заземление не выдумывает. Фраза без знакомых программе слов
заземления не получает — мозг отвечает тем, что выучил сам.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from ..mind.deep import AGENT_ROLE, FILE_ROLE, USER_ROLE
from ..stream import stems
from ..stream.tokens import AGENT_ID, END_ID, FILE_ID, USER_ID

LINES = 6         # строк знаний в контексте — не больше
TOKENS = 48       # и не длиннее этого числа токенов (остальное окно — разговор)
CHARS = 160       # строка длиннее обрезается по слову
MIN_WORD = 3      # короче — не тема (предлоги, союзы)
COMMON_TOP = 200     # слово из TOP частых слов опыта — служебное, темой не бывает (словарь потока)
FACT, PAIR, READ = "факт", "пара", "прочитано"
USER = "пользователь"   # роль фраз человека в эпизодах ума (agi/mind/hmind.USER)

Entry = Tuple[int, str, str, str]   # (номер порядка, вид, текст, ответ)
_GROUNDINGS: Dict[int, "Grounding"] = {}


def _words(text_in: str) -> List[str]:
    """Слова текста темами: буквы, «ё» = «е», нижний регистр, от MIN_WORD знаков, без повторов."""
    out: List[str] = []
    for raw in text_in.lower().replace("ё", "е").replace("-", " ").split():
        word = "".join(ch for ch in raw if ch.isalpha())
        if len(word) >= MIN_WORD and word not in out:
            out.append(word)
    return out


def _cut(text_in: str) -> str:
    """Строка не длиннее CHARS знаков — обрезка по границе слова."""
    if len(text_in) <= CHARS:
        return text_in
    return text_in[:CHARS].rsplit(" ", 1)[0] + "…"


class Grounding:
    """Индекс знаний программы по основам слов — заземление фразы."""

    def __init__(self, memory, episodes, vocab=None, mind=None) -> None:
        self.memory = memory
        self.episodes = episodes
        self.vocab = vocab          # словарь потока: частые слова узнаются из опыта (frequency), без словаря
        self.mind = mind            # ум с органом чтения (этап 563); None — прочитанного в заземлении нет
        self._index: Dict[str, List[Entry]] = {}
        self._entries: List[Entry] = []
        self._version = -1
        self._rows = -1
        self.hits = 0            # сколько фраз получили заземление (мера «статуса»)
        self.rebuild()

    def rebuild(self) -> None:
        """Перестроить индекс: факты памяти (ключи фактов) и пары «вопрос -> ответ» эпизодов ума."""
        self._index = {}
        self._entries = []
        self._common: Dict[str, int] = {}
        self._version = getattr(self.memory, "version", 0)
        self._rows = len(self.episodes.rows)
        index, entries = self._index, self._entries

        common: Dict[str, int] = {}   # слово -> в скольких строках оно есть (частые — не темы)

        def add(kind: str, text_in: str, answer: str = "") -> None:
            entry = (len(entries), kind, _cut(text_in), _cut(answer))
            entries.append(entry)
            for word in set(_words(text_in + " " + answer)):
                index.setdefault(stems.stem(word), []).append(entry)
                common[word] = common.get(word, 0) + 1
        self._common = common

        items = self.memory.items() if hasattr(self.memory, "items") else []
        for key, _value in items:
            add(FACT, key)
        rows = self.episodes.rows
        for row in range(self.episodes.start, len(rows)):
            record = rows[row]
            if record[1] != USER or record[3] < 0 or "?" not in record[2]:
                continue
            add(PAIR, record[2], rows[record[3]][2])

    def _fresh(self) -> None:
        if self._version != getattr(self.memory, "version", 0) or self._rows != len(self.episodes.rows):
            self.rebuild()

    def lines(self, phrase: str) -> List[Entry]:
        """Строки знаний по теме фразы, не больше LINES: по убыванию числа слов фразы
        в строке (слова сходны по основе — stems.alike), при равенстве — свежие раньше."""
        self._fresh()
        words = self._topics(_words(phrase))
        if not words:
            return []
        votes: Dict[int, int] = {}
        for word in words:
            for entry in self._index.get(stems.stem(word), ()):
                if any(stems.alike(word, other) for other in self._topics(_words(entry[2] + " " + entry[3]))):
                    votes[entry[0]] = votes.get(entry[0], 0) + 1
        if votes:
            self.hits += 1
        top = sorted(votes.items(), key=lambda item: (-item[1], -item[0]))[:LINES]
        return self._read(words) + [self._entries[number] for number, _count in top][:LINES]

    def _read(self, words: List[str]) -> List[Entry]:
        """Прочитанные предложения по теме фразы (этап 563): орган чтения сам отбрасывает частые
        и вопросные слова; строки идут первыми — в заземлении они окажутся ближе всех к фразе."""
        reading = getattr(self.mind, "reading", None)
        if reading is None or not len(reading):
            return []
        lex = self.mind.lex
        cue = reading.items([(lex.id("w:" + word), "w:" + word) for word in words])
        found = reading.find(cue, LINES)
        return [(number, READ, _cut(reading.texts[row]), "") for number, (_coverage, row) in enumerate(found)]


    def _topics(self, words: List[str]) -> List[str]:
        """Темы — не частые слова, и список выучен, а не вписан: (1) слово из большей половины
        строк знания («это» в «X это Y»), когда строк не меньше четырёх; (2) слово из числа
        COMMON_TOP частых слов опыта (словарь потока: частые «это», «что», «и» — служебные)."""
        total = len(self._entries)
        out = []
        for w in words:
            if total >= 4 and self._common.get(w, 0) * 2 > total:
                continue
            if self.vocab is not None and hasattr(self.vocab, "common_floor") and total >= 1:
                floor = self.vocab.common_floor()
                if floor and self.vocab.frequency(w) >= floor:
                    continue
            out.append(w)
        return out


class _Nothing:
    """Пустые источники знания: у состояния проверки нет памяти или ума — заземления нет."""
    version = 0
    rows: List = []
    start = 0

    def items(self) -> List:
        return []


_NOTHING = _Nothing()
_EMPTY: Optional[Grounding] = None


def grounding(state) -> Grounding:
    """Заземление состояния: одно на состояние (память и эпизоды — те же объекты).
    Состояния проверок без памяти или ума получают пустое заземление (не ломаются)."""
    memory = getattr(state, "memory", None)
    episodes = getattr(getattr(state, "mind", None), "episodes", None)
    if memory is None or episodes is None:
        global _EMPTY
        if _EMPTY is None:
            _EMPTY = Grounding(_NOTHING, _NOTHING)
        return _EMPTY
    key = id(state)
    found = _GROUNDINGS.get(key)
    if found is None:
        found = Grounding(memory, episodes, getattr(getattr(state, "stream", None), "vocab", None),
                          getattr(state, "mind", None))
        _GROUNDINGS[key] = found
        if len(_GROUNDINGS) > 64:
            _GROUNDINGS.pop(next(iter(_GROUNDINGS)))
    return found


def lines(phrase: str, state) -> List[Entry]:
    """Строки знаний по теме фразы — кирпичик проверок и статуса."""
    return grounding(state).lines(phrase)


def _pair_ids(vocab, text_in: str, answer: str) -> List[int]:
    """Номера оборота пары: <п> вопрос <к> <а> ответ <к>."""
    return [USER_ID] + vocab.encode(text_in) + [END_ID, AGENT_ID] + vocab.encode(answer) + [END_ID]


def related(phrase: str, words: List[str], state) -> bool:
    """Опирается ли ответ на знание по теме фразы: если заземление нашлось, ответ обязан делить
    тему с ним или с фразой (хотя бы одно слово сходно по основе); нет заземления — не судим.
    Так пустое «Агни.» на вопрос о вороне — не голос, а «это птица» — голос."""
    found = lines(phrase, state)
    if not found:
        return True
    mine = _words(" ".join(words))
    if not mine:
        return False
    for word in mine:
        for entry in found:
            if any(stems.alike(word, other) for other in _words(entry[2] + " " + entry[3])):
                return True
        if any(stems.alike(word, other) for other in _words(phrase)):
            return True
    return False


def ids(phrase: str, state) -> List[int]:
    """Заземление фразы номерами токенов (без памяти разговора): факты — одним файлом
    опыта (<ф> …), пары «вопрос -> ответ» — оборотами (<п> вопрос <к> <а> ответ <к>);
    всё вместе — не длиннее TOKENS токенов. Пусто — знакомых программе слов нет."""
    vocab = state.stream.vocab
    ground: List[int] = []
    facts: List[str] = []
    for _number, kind, text_in, answer in reversed(lines(phrase, state)):   # свежие — ближе к фразе
        if kind in (FACT, READ):                 # этап 563: прочитанное звучит файлом опыта, как факты
            facts.append(text_in)
            continue
        part = _pair_ids(vocab, text_in, answer)
        if len(ground) + len(part) <= TOKENS:
            ground = part + ground
    if facts:
        part = [FILE_ID] + vocab.encode(". ".join(reversed(facts)))
        if len(part) <= TOKENS - len(ground):
            ground = part + ground
    return ground


def facts(phrase: str, state) -> List[int]:
    """Заземление одними фактами памяти (без пар — в парах есть концы реплики, они мешают
    школьной паре разрезаться на вопрос и ответ): <ф> факты; пусто — фактов нет."""
    vocab = state.stream.vocab
    found = [text_in for _number, kind, text_in, _answer in lines(phrase, state) if kind == FACT]
    if not found:
        return []
    part = [FILE_ID] + vocab.encode(". ".join(reversed(found)))
    return part if len(part) <= TOKENS else []


def context(phrase: str, state, limit: int) -> List[int]:
    """Контекст голоса: заземление + память разговора + фраза (<п> фраза <к> <а>).
    Окно limit — ширина Башни; заземление идёт ВПЕРЕДИ памяти, чтобы стоять рядом
    с фразой (ALiBi гасит дальнее)."""
    stream = state.stream
    tail = [USER_ID] + stream.vocab.encode(phrase) + [END_ID, AGENT_ID]
    ground = ids(phrase, state)
    room = max(limit - len(ground), len(tail))
    return ground + stream.talk.context(tail, room)


def fact_text(phrase: str, state) -> str:
    """Факты памяти по теме фразы одной строкой (школьная пара Башни ума, этап 553); пусто — фактов нет."""
    found = [text_in for _number, kind, text_in, _answer in lines(phrase, state) if kind == FACT]
    return ". ".join(found) if found else ""


def pairs(phrase: str, state, facts_only: bool = False) -> List[Tuple[str, str]]:
    """Заземление фразы парами «знак роли, текст» для Башни ума (этап 553): факты памяти —
    одним файлом, пары «вопрос -> ответ» эпизодов — оборотами (человек, Агни); свежие пары —
    ближе к фразе. facts_only — одни факты. Пусто — знакомых программе слов нет."""
    out: List[Tuple[str, str]] = []
    if not facts_only:
        for _number, kind, text_in, answer in reversed(lines(phrase, state)):
            if kind == READ:                     # этап 563: прочитанное — файлом опыта, парой не станет
                out.append((FILE_ROLE, text_in))
            elif kind != FACT:
                out.append((USER_ROLE, text_in))
                out.append((AGENT_ROLE, answer))
    fact = fact_text(phrase, state)
    if fact:
        out.insert(0, (FILE_ROLE, fact))
    return out
