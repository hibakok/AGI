# -*- coding: utf-8 -*-
"""ГОЛОС БАШНИ УМА: примесь Deep (deep.py) — заземлённый контекст, живой шаг оборота и порождение
ответа (этап 553).

Зачем: без голоса обучаемая модель только «мерит»; голос — её действие в обороте. Формат
окна тот, каким учит школа (deep.lesson): заземление (факты памяти и пары эпизодов — парами
«знак роли, текст»), последние строки потока со знаками ролей (в конце — вопрос человека),
знак Агни, ответ. Голосом распоряжается оборот (agi/core/apprentice.mind_propose): эхо фразы
и ответ мимо знания — не голос; порог и бандит — прежние, выученные исходами.

Кирпичики: top_rows(probs, top) — самые вероятные строки; Voice.practise(ground, текст) —
живой шаг оборота учителя окном с фактами впереди (False — без ролей, авария);
Voice.speak(ground) -> (слова, вероятности, был ли конец) / None — жадное продолжение после
знака Агни; конец — знак конца фразы или чужой роли, граница слова завершает слово.
"""
from __future__ import annotations

from array import array
from typing import List, Optional, Sequence, Tuple

from ..stream.subwords import MARK
from . import text as mind_text
from .roles import AGENT_ROLE, END, ROLES, SPEAK_ROWS, USER_ROLE
from .speller import MARK_NAME, NAME


def top_rows(probs: Sequence[float], top: int) -> List[Tuple[int, float]]:
    """Самые вероятные строки: максимум и его номер ищутся C-проходами по списку."""
    work = list(probs)
    out: List[Tuple[int, float]] = []
    for _ in range(top):
        best = max(work) if work else 0.0
        if best <= 0.0:
            break
        at = work.index(best)
        out.append((at, best))
        work[at] = -1.0
    return out


class Voice:
    """Примесь Deep: контекст голоса, живой шаг оборота и порождение ответа Башни ума."""

    def _ground_rows(self, ground: Sequence[Tuple[str, str]], room: int) -> List[int]:
        """Заземление строками Башни не длиннее room: не влезшие с конца строки опускаются."""
        rows: List[int] = []
        for mark, text_in in ground:
            part: List[int] = []
            self._mark(part, mark, False)
            part.extend(self._rows_of_text(text_in, False))
            if len(rows) + len(part) > room:
                break
            rows.extend(part)
        return rows

    def _voice_context(self, ground: Sequence[Tuple[str, str]], limit: int, history: bool = False) -> List[int]:
        """Контекст голоса — ТЕМ ЖЕ ВИДОМ, каким учит школа (deep.lesson): заземление (факты перед
        вопросом), знак конца, строки вопроса из потока (со знаками ролей), знак Агни; limit — сколько
        строк ответа после него остаётся. История (history=True — живой шаг, факты истинны) — хвост
        потока до фактов; в голосе её нет: прошлые обороты о тех же предметах с другими ответами
        мешают копированию (замер: 6/6 без истории, 1/6 с ней, tools/stage553_check)."""
        room = self.cfg.ctx - limit - 1
        recent = list(self.recent)
        asked = len(recent)
        for at in range(len(recent) - 1, -1, -1):          # вопрос человека — от последнего его знака роли
            if self.names[recent[at]] == USER_ROLE:
                asked = at
                break
        question = recent[asked:][-16:]
        facts = self._ground_rows(ground, room - len(question) - (1 if history else 0))
        older = recent[:asked][-(room - len(question) - len(facts)):] if history else []
        rows = older + facts
        self._mark(rows, USER_ROLE, False)                  # после фактов — знак конца, как в окне урока
        rows.extend(question)
        self._mark(rows, AGENT_ROLE, False)
        return rows

    def practise(self, ground: Sequence[Tuple[str, str]], text_in: str) -> bool:
        """Живой шаг оборота (этап 553; параллель stream.turn прежнего Потока): окно «заземление,
        последние строки потока, знак Агни, ответ учителя, конец» шагается СИНХРОННО в момент
        оборота — ум учится отвечать на вопрос тем, что знает программа. False — без ролей, авария."""
        if not self.roles:
            return False
        with self.lock:
            rows = self._voice_context(ground, min(SPEAK_ROWS, self.cfg.ctx // 2 - 1), history=True)
            rows.extend(self._rows_of_text(text_in, False))
            rows.append(self._row(END, False))
            return self._step_turn(rows, history=True)

    def _flush_word(self, pieces: List[str], words: List[str]) -> None:
        """Накопленные куски одного слова — слово (точное обращение произношения)."""
        if pieces:
            words.append(mind_text.plain(self.speller.word(pieces)))

    def speak(self, ground: Sequence[Tuple[str, str]]) -> Optional[Tuple[List[str], List[float], bool]]:
        """Голос Башни ума (этап 553): жадное продолжение после заземления ground («знак роли,
        текст»), последних строк потока (со знаками ролей) и знака Агни — до limit строк (не более
        SPEAK_ROWS и половины окна). -> (слова, вероятность каждой выбранной строки, был ли конец)
        или None (молода, без ролей, авария, пусто). Конец — знак конца фразы или чужой роли;
        граница слова (своя строка или впереди куска) завершает слово. Голосом распоряжается
        оборот (apprentice.mind_propose). После первой строки голос идёт по кэшу ключей
        (Tower.decode, этап 566): полный ход — лишь на первой строке, не на каждой."""
        if not self.roles or not self.ready():
            return None
        limit = min(SPEAK_ROWS, self.cfg.ctx // 2 - 1)   # узкое окно — короткий голос: урок обязан вмещаться (урок 526)
        try:
            with self.lock:
                rows = self._voice_context(ground, limit)
                live = min(len(self.names), self.engine().live)
                words: List[str] = []
                probs: List[float] = []
                pieces: List[str] = []
                ended = False
                tower = self.engine()
                each = tower.probs_last(array("q", rows))   # первая строка — полный ход, он заполняет кэш ключей (этап 566)
                for _ in range(2 * limit):              # границы слова в ответ не считаются
                    if len(rows) >= self.cfg.ctx:
                        break
                    ranked = top_rows(each[:live], 2)
                    if not ranked:
                        break
                    row, top = ranked[0]
                    name = self.names[row]
                    rows.append(row)
                    each = tower.decode(row, len(rows) - 1)   # следующие строки — одна позиция поверх кэша (как speak.py Потока)
                    boundary = name == MARK_NAME or (name.startswith(NAME) and name[len(NAME):].startswith(MARK))
                    if boundary:                   # граница слова: накопленные куски — слово
                        self._flush_word(pieces, words)
                        pieces = []
                        if name == MARK_NAME:
                            continue
                    probs.append(float(top))          # из того же хода, что выбрал строку (не из следующего)
                    if name in ROLES or name.startswith("e:"):
                        ended = True
                        break
                    if name.startswith(NAME):
                        pieces.append(name)
                        continue
                    self._flush_word(pieces, words)
                    pieces = []
                    words.append(mind_text.plain(name))
                self._flush_word(pieces, words)
        except (FloatingPointError, OverflowError, ZeroDivisionError, ValueError, MemoryError):
            return None
        if not words:
            return None
        self.spoken += 1
        return words, probs, ended
