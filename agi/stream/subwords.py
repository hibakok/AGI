# -*- coding: utf-8 -*-
"""ОТКРЫТЫЙ СЛОВАРЬ: слово без своего номера -> подслова (граница + символы + выученные слияния). Этап 509.

Вход — слово (строка без пробелов, нижний регистр) или таблица «редкое слово ->
встречи»; выход — номера кусков (SUB_BASE + k) или слова; функция — чтобы Поток
и Башня слышали ЛЮБОЙ текст без потерь: имя, термин, редкую форму слова,
идентификатор кода. Прежде слово сверх vocab_max сливалось в корзину crc32 (512
корзин на все редкие слова; для Башни — одна строка «редкое»), и само слово в
истории терялось. Теперь оно режется на куски, и общие куски разных редких слов
несут общую статистику.

Устройство:
- БАЗА — односимвольные куски в фиксированном порядке (строки BASE + ESCAPE +
  MARK): латиница, цифры, «_», кириллица. Знак слова вне базы — escape: ESCAPE
  («~») и ровно 6 шестнадцатеричных цифр кодовой точки — кодируется любой Юникод.
- ГРАНИЦА: слово без номера начинается куском MARK («▁», как в SentencePiece):
  соседние редкие слова не сливаются — граница видна и модели, и чтению. Слияния
  могут поглотить границу («▁un»): кусок, чей текст начинается с «▁», открывает слово.
- СПОСОБ attached (этап 555, ум): граница НИКОГДА не бывает голой — первый кусок слова несёт
  её внутри («▁в», «▁во»): слово начинается одним куском, поток короче на четверть, а копирование
  слова из контекста — один шаг внимания, а два (проверено: 0/8 -> см. tools/stage555_check.py).
- СЛИЯНИЯ — кусок из двух соседних кусков, выученный из опыта (BPE, Sennrich и
  др., 2016): номера продолжают базу, приписываются и никогда не переиспользуются
  — прежняя выучка модели остаётся верной. Потолок — cap (config.pieces_max).
- РАЗРЕЗКА: слово режется жадно — сперва слияние с наименьшим номером (выучено
  раньше), до отказа.
- ВЫУЧКА: пересчёт пар соседних кусков во всех редких словах с весом встреч; в
  словарь уходят самые частые пары (не меньше MERGE_MIN), до BATCH за проход.
  Слова со знаками вне базы в выучке не участвуют (escape не сливается).
- ПОРОГ ВЫУЧКИ: проход, когда услышано редких слов больше порога; порог растёт с
  опытом (max(LEARN_FIRST, услышано / LEARN_DIV)) — выучка дешева на любой длине жизни.

Кирпичики: Subwords.encode (слово -> номера кусков; кэш), Subwords.words (номера
кусков -> слова), Subwords.text (номера кусков ОДНОГО слова -> слово),
Subwords.piece (номер -> кусок), Subwords.hear («услышано редкое слово» -> пора
учить), Subwords.learn (таблица редких слов -> сколько новых слияний),
Subwords.total (сколько номеров кусков предусмотрено — база + потолок),
to_json/from_json (хранение).
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

SUB_BASE = 1 << 29        # номера кусков начинаются здесь: выше номеров слов, ниже корзин (1 << 30)
ESCAPE = "~"              # знак слова вне базового алфавита: ESCAPE + ровно 6 шестнадцатеричных цифр кодовой точки
MARK = "▁"                # начало слова без номера: граница между соседними редкими словами
HEX = "0123456789abcdef"
BASE = "abcdefghijklmnopqrstuvwxyz0123456789_" + "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
ALPHABET = BASE + ESCAPE + MARK
OPEN = "".join(MARK + ch for ch in BASE)   # куски «▁знак» — граница внутри первого куска (attached, этап 555)
MERGE_MIN = 5             # сколько встреч пары кусков нужно, чтобы родилось слияние (одиночные — опечатки и шум)
BATCH = 64                # слияний за один проход выучки
LEARN_FIRST = 2000        # редких слов услышано до первого прохода выучки
LEARN_DIV = 4             # дальше порог — услышано / LEARN_DIV (не меньше LEARN_FIRST)
CACHE_CAP = 50_000        # память кэша «слово -> куски» (очищается при выучке)


class Subwords:
    """Подслова: база, граница слова, выученные слияния, разрезка слов и выучка из опыта."""

    def __init__(self, cap: int, attached: bool = False) -> None:
        self.cap = max(0, int(cap))
        self.attached = bool(attached)       # True: граница слова ВНУТРИ первого куска («▁в») — ум (этап 555); False: голая граница + знаки — прежний поток (этап 509)
        self.learned = 0                     # сколько слияний выучено
        self.heard = 0                       # сколько редких слов услышано
        self._next = LEARN_FIRST             # услышано редких слов к следующему проходу выучки
        self._pair: Dict[Tuple[int, int], int] = {}   # слияние (левый, правый) -> номер куска
        self._cache: Dict[str, Tuple[int, ...]] = {}
        self._reset(self._base_pieces())

    def _base_pieces(self) -> List[str]:
        """Базовые куски в порядке номеров: знаки алфавита; attached — ещё куски «▁знак» (граница внутри)."""
        pieces = list(ALPHABET)
        if self.attached:
            pieces.extend(MARK + ch for ch in BASE)
        return pieces

    # ---- рождение ----
    def _reset(self, base: Iterable[str]) -> None:
        """Задать базовые куски (каждый — целиком; «▁в» — два знака) в порядке номеров 0…"""
        self._text: List[str] = []
        self._by_text: Dict[str, int] = {}    # текст куска -> номер (первый рождённый; для чтения строк после загрузки файла)
        self._single: Dict[str, int] = {}
        for piece in base:
            self._single[piece] = self._born(piece)
        self.base = len(self._text)          # сколько базовых кусков (выученные — после)
        self.escape, self.mark = self._single[ESCAPE], self._single[MARK]
        self._hex = [self._single[c] for c in HEX]

    def _born(self, text: str) -> int:
        """Новый кусок приписывается в конец: номер — прежние номера не меняются."""
        self._text.append(text)
        self._by_text.setdefault(text, len(self._text) - 1)
        return len(self._text) - 1

    def index(self, text: str):
        """Текст куска -> номер (None — такого куска нет)."""
        return self._by_text.get(text)

    # ---- разрезка ----
    def _chars(self, word: str) -> List[int]:
        """Слово -> номера кусков: граница и односимвольные куски; знак вне базы — escape (~ + 6 цифр).
        attached (этап 555): граница — ВНУТРИ первого куска («▁в»), голой границы в разрезке нет; слово,
        начавшееся знаком вне базы, держит голую границу перед escape-блоком."""
        single, out = self._single, []
        first = True
        for ch in word:
            k = single.get(ch)
            if first and not self.attached:
                out.append(self.mark)          # прежний поток: голая граница перед словом
            if k is None or ch == ESCAPE:   # этап 550: сам знак ~ кодируется escape — иначе читался как начало кода
                if first and self.attached:
                    out.append(self.mark)          # слово началось знаком вне базы: границу держит голый кусок
                out.append(self.escape)
                out.extend(self._hex[int(h, 16)] for h in format(ord(ch), "06x"))
            else:
                out.append(single[MARK + ch] if (first and self.attached) else k)
            first = False
        return out

    def _split(self, word: str) -> List[int]:
        """Слово -> номера кусков (без SUB_BASE): жадно от слияния с наименьшим номером, до отказа.
        Этап 550: блоки escape (знак ~ и его 6 цифр) заморожены — слияние, выученное на других
        словах (цифры и буквы hex — знаки базы), не рвёт их; иначе чтение рвалось с
        ValueError (живой корм искателя, сессия 313)."""
        parts = self._chars(word)
        pair, n = self._pair, len(parts)
        frozen = [0] * n
        at = 0
        while at < n:
            if parts[at] == self.escape:
                for j in range(at, min(n, at + 7)):
                    frozen[j] = 1
                at += 7
            else:
                at += 1
        while n > 1:
            best, at = None, -1
            for i in range(n - 1):
                if frozen[i] or frozen[i + 1]:
                    continue
                k = pair.get((parts[i], parts[i + 1]))
                if k is not None and (best is None or k < best):
                    best, at = k, i
            if best is None:
                break
            parts[at:at + 2] = [best]
            frozen[at:at + 2] = [0]
            n -= 1
        return parts

    def encode(self, word: str) -> Tuple[int, ...]:
        """Слово -> номера кусков (SUB_BASE + k): граница и куски. Кэш: повторное слово режется мгновенно."""
        hit = self._cache.get(word)
        if hit is not None:
            return hit
        out = tuple(SUB_BASE + k for k in self._split(word))
        if len(self._cache) < CACHE_CAP:
            self._cache[word] = out
        return out

    def piece(self, index: int) -> str:
        """Номер куска -> его текст."""
        return self._text[index - SUB_BASE]

    def words(self, ids: Iterable[int]) -> List[str]:
        """Номера кусков -> слова: кусок с текстом от «▁» (или голая граница) открывает слово, escape ->
        знак по коду. Точное обращение encode; куски перед первой границей (обрывок окна) — тоже слово."""
        out: List[str] = []
        cur: List[str] = []
        it = iter(ids)
        while True:
            try:
                k = next(it) - SUB_BASE
            except StopIteration:
                break
            if k == self.escape:
                code = ""                 # этап 550: читаются ТОЛЬКО односимвольные куски; многосимвольный
                broken = False            # кусок внутри блока (старые данные, рваные слиянием) — знак ~ как есть
                while len(code) < 6:
                    try:
                        piece = self._text[next(it) - SUB_BASE]
                    except StopIteration:
                        break
                    if len(piece) != 1 or piece not in HEX:   # не шестнадцатеричная цифра — не код
                        cur.append(ESCAPE)
                        cur.append(piece)
                        broken = True
                        break
                    code += piece
                if broken:
                    continue
                cur.append(chr(int(code, 16)) if len(code) == 6 else ESCAPE)
                continue
            t = self._text[k]
            if k == self.mark or t.startswith(MARK):
                if cur:
                    out.append("".join(cur))
                cur = [t[1:]]
            else:
                cur.append(t)
        if cur:
            out.append("".join(cur))
        return out

    def text(self, ids: Iterable[int]) -> str:
        """Номера кусков ОДНОГО слова -> слово (без границы)."""
        return "".join(self.words(ids))

    # ---- выучка ----
    def hear(self) -> bool:
        """Услышано редкое слово. -> пора ли учить слияния (порог растёт с опытом)."""
        self.heard += 1
        if self.heard < self._next:
            return False
        self._next = self.heard + max(LEARN_FIRST, self.heard // LEARN_DIV)
        return True

    def learn(self, table: Dict[str, int]) -> int:
        """Таблица «редкое слово -> встречи» -> выучить до BATCH слияний (самые частые пары кусков,
        не меньше MERGE_MIN). Слова со знаками вне базы не участвуют. -> сколько новых слияний."""
        room = self.cap - self.learned
        if room <= 0 or not table:
            return 0
        pairs: Dict[Tuple[int, int], int] = {}
        for word, seen in table.items():
            if any(ch not in self._single for ch in word):   # знак вне базы: escape не сливается
                continue
            parts = self._split(word)
            for at in range(len(parts) - 1):
                key = (parts[at], parts[at + 1])
                pairs[key] = pairs.get(key, 0) + seen
        order = sorted(pairs.items(), key=lambda kv: (-kv[1], self._text[kv[0][0]], self._text[kv[0][1]]))
        made = 0
        for (a, b), seen in order[:min(BATCH, room)]:
            if seen < MERGE_MIN:
                break
            self._pair[(a, b)] = self._born(self._text[a] + self._text[b])
            made += 1
        self.learned += made
        if made:
            self._cache.clear()
        return made

    def total(self) -> int:
        """Сколько номеров кусков предусмотрено: база + потолок слияний (не меньше уже рождённых)."""
        return max(self.base + self.cap, len(self._text))

    # ---- хранение ------------------------------------------------------------
    def to_json(self) -> dict:
        """Куски как данные файла: база (список кусков), слияния парами номеров, счётчики опыта."""
        return {"base": list(self._text[:self.base]),
                "merges": [list(p) for p in sorted(self._pair, key=self._pair.get)],
                "heard": self.heard, "next": self._next}

    @classmethod
    def from_json(cls, data, cap: int, attached: bool = False) -> "Subwords":
        """Куски из данных файла (чужой формат — база без слияний). База — список (этап 555) или прежняя
        строка односимвольных кусков; недостающие знаки этой версии (и куски «▁знак» при attached)
        приписываются — номера прежних кусков не меняются, старые слияния живы."""
        sw = cls(cap, attached)
        try:
            base = data.get("base", "")
            pieces = [str(p) for p in base] if isinstance(base, (list, tuple)) else list(str(base))
            if not pieces or not all(len(p) == 1 or (len(p) == 2 and p.startswith(MARK) and p[1] in BASE)
                                     for p in pieces) or ESCAPE not in pieces or MARK not in pieces:
                return cls(cap, attached)
            sw._reset(pieces)
            for piece in sw._base_pieces():                   # знаки базы этой версии, которых нет в файле
                if piece not in sw._single:
                    sw._single[piece] = sw._born(piece)
            sw.base = len(sw._text)
            sw._hex = [sw._single[c] for c in HEX]
            for a, b in data.get("merges", []):
                a, b = int(a), int(b)
                if (a, b) in sw._pair or not (0 <= a < len(sw._text) and 0 <= b < len(sw._text)):
                    break
                sw._pair[(a, b)] = sw._born(sw._text[a] + sw._text[b])
            sw.learned = len(sw._pair)
            sw.heard = int(data.get("heard", 0))
            sw._next = int(data.get("next", LEARN_FIRST))
        except (AttributeError, TypeError, ValueError, KeyError, IndexError):
            return cls(cap, attached)
        return sw
