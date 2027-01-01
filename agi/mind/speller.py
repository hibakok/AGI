# -*- coding: utf-8 -*-
"""ПРОИЗНОШЕНИЕ предметов для Башни: слово -> куски, прочий предмет -> сам (этап 551).

Зачем: Башня ума слышала целые слова, и «ворона», «ворону», «вороной» были для
неё тремя несвязанными строками. Теперь слово режется на куски BPE
(agi/stream/subwords.py: база знаков + слияния, выученные из услышанных слов);
частые слова сами становятся одним куском. Так опыт одной формы слова помогает
всем формам того же корня, а словарь Башни — тысячи строк вместо десятков тысяч.

Имена строк Башни: кусок — «b:» + текст куска (граница слова «▁» ВНУТРИ первого куска слова —
subwords.attached, этап 555; голой границы перед словом нет);
знак конца, кусочек картинки или звука, ход, исход — своё имя предмета.

Вход — имя предмета ума (строка с префиксом рода); выход — список имён строк
Башни; функция — единственное место, где решается, как предмет звучит для
Башни. Слияния учатся только из услышанного: каждое слово идёт в таблицу «слово
-> встречи», порог выучки растёт с опытом (правила subwords.py). Таблица
держит только слова, слышанные дважды и более (одиночки слияний не дают).

Кирпичики: Speller(cap, pieces=True); spell(name) -> [имя строки]; word(rows) -> имя слова
(точное обращение spell); key(rows) -> имя первого значащего куска;
hear(word) -> пора ли учить слияния; learn() -> сколько новых слияний;
to_json()/from_json — хранение (куски, таблица слов, счётчики).
"""
from __future__ import annotations

from typing import Dict, List, Tuple

from ..stream.subwords import MARK, SUB_BASE, Subwords

PIECES_MAX = 2000        # потолок выученных слияний (кусков сверх базы знаков)
TABLE_CAP = 200_000      # сколько разных слов помнит таблица выучки
NAME = "b:"              # префикс имени куска в словаре строк Башни
MARK_NAME = NAME + MARK  # голая граница слова — отдельная строка


class Speller:
    """Слово -> куски BPE; слияния выучены из услышанных слов."""

    def __init__(self, cap: int = PIECES_MAX, pieces: bool = True) -> None:
        self.sw = Subwords(cap, attached=True)   # граница внутри первого куска (этап 555)
        self.pieces = pieces                    # False — слова звучат целиком (режим замера 551; живой ум — куски)
        self.table: Dict[str, int] = {}          # слово -> встречи (материал выучки слияний)
        self._cache: Dict[str, Tuple[str, ...]] = {}
        self._piece: Dict[str, int] = {}         # имя строки куска -> номер куска (для точного чтения)
        self.learned = 0                         # сколько слияний выучено за жизнь

    def spell(self, name: str) -> List[str]:
        """Имя предмета -> имена строк Башни (слово — куски, прочее — само). Кэш по имени."""
        hit = self._cache.get(name)
        if hit is not None:
            return list(hit)
        if name.startswith("w:") and self.pieces:
            rows = []
            for k in self.sw.encode(name[2:]):
                row = NAME + self.sw.piece(k)
                self._piece.setdefault(row, k)
                rows.append(row)
        else:
            rows = [name]
        self._cache[name] = tuple(rows)
        return rows

    def word(self, rows: List[str]) -> str:
        """Имена строк ОДНОГО слова -> имя предмета «w:слово» (точное обращение spell)."""
        ids = []
        for row in rows:                      # после чтения файла кэш пуст — номер куска берётся по тексту (этап 555)
            piece = self._piece.get(row)
            if piece is None:
                piece = self.sw.index(row[len(NAME):])
                if piece is None:
                    continue
                self._piece[row] = piece = SUB_BASE + piece
            ids.append(piece)
        return "w:" + self.sw.text(ids)

    def key(self, rows: List[str]) -> str:
        """Имя первого куска слова (кусок с границей внутри; голая граница — только у слова со знаком вне базы)."""
        for r in rows:
            if r != MARK_NAME:
                return r
        return rows[0] if rows else ""

    def hear(self, word: str) -> bool:
        """Услышано слово. -> пора ли учить слияния (порог растёт с опытом)."""
        self.table[word] = self.table.get(word, 0) + 1
        if len(self.table) > TABLE_CAP:
            self.table = {w: c for w, c in self.table.items() if c > 1}
        return self.sw.hear()

    def learn(self) -> int:
        """Выучить слияния из услышанных слов (пакет за проход). -> сколько новых."""
        made = self.sw.learn(self.table)
        if made:
            self.learned += made
            self._cache.clear()                  # слова режутся иначе — кэш устарел (номера кусков не меняются)
        return made

    # ---- хранение ------------------------------------------------------------

    def to_json(self) -> dict:
        """Куски, таблица слов и счётчики — словарь для файла."""
        return {"pieces": self.sw.to_json(), "words": [[w, c] for w, c in self.table.items()],
                "learned": self.learned, "mode": self.pieces}

    @classmethod
    def from_json(cls, data, cap: int = PIECES_MAX) -> "Speller":
        """Из словаря файла; чужой формат — новые куски без слияний."""
        sp = cls(cap)
        try:
            sp.sw = Subwords.from_json(data["pieces"], cap, attached=True)
            sp.table = {str(w): int(c) for w, c in data.get("words", []) if int(c) > 0}
            sp.learned = int(data.get("learned", 0))
            sp.pieces = bool(data.get("mode", True))
        except (TypeError, KeyError, ValueError, AttributeError):
            return cls(cap)
        return sp
