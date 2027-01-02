# -*- coding: utf-8 -*-
"""ШКОЛА ЧТЕНИЯ: ум сам учит кору отвечать из прочитанного — выбором (этап 565).

Зачем: кора (Башня, deep.py) знает, как предсказывать поток, но не умеет ПОЛЬЗОВАТЬСЯ
прочитанным. В естественном потоке схема «найти факт об ЭТОМ предмете и прочитать его»
не рождается (0/5 на 45 тыс. шагов, этап 560), а из чистых уроков «факты -> вопрос ->
ответ», которые нельзя заучить, — рождается (5/5 к 6000 уроков). Прежде такие уроки строил
только замер, из выдуманных предметов. Теперь их строит сам ум из СВОЕГО опыта: пара
«вопрос -> ответ» памяти чтения (строка с «?» и следующая строка другого говорящего —
структура ролей, не список слов; так в чтение попадают чужие диалоги искателя и живой
диалог) даёт вопрос и верный ответ; отвлекающие строки — найденные чтением по словам вопроса
(трудные: о том же предмете) и случайные. Верный ответ стоит на случайном месте: заучить
«первую строку» нельзя — урок читает вопрос. Форма урока = форма живого голоса коры
(deepvoice._voice_context: заземление знаком файла, знак человека, вопрос, знак Агни),
поэтому школа тренирует ровно то, что зовёт оборот. Никакого рукописного знания о языке:
только роли, память чтения и случайность.

Урок шагается ЧИСТЫМ окном (deep.lesson с replay=False, как в пробе 560) и НЕ идёт в кольцо
повтора: история впереди урока убивает копирование (6/6 -> 1/6, этап 553). Учит школа во
время жизни (agi/life.py, доля LIFE_SHARE такта) и в паузе диалога (mind.rehearse, доля
SHARE сна), пока в чтении есть пары. Состояния своего нет — материал весь в памяти чтения.

Отвергнуто замером (docs/METHODOLOGY.md, раздел 17): уроки-факты с вопросом, синтезированным
по форме настоящего вопроса. Форма не знает, о чём факт: «что делает X?» с ответом-определением
учит кору НЕ читать вопрос — 11/32 верных против 26/32 у одних пар при том же потоке. Школе
нужны настоящие пары; текст без диалогов школа не читает — открытый пункт планов.

Кирпичики: School(mind); ready() -> в чтении хватает пар; build() -> (заземление «знак роли,
текст», вопрос, ответ) или None; lesson() -> True, если урок шагнут; teach(budget) -> сколько
уроков за budget секунд; lessons — сколько уроков за жизнь. Пороги — константы модуля.
"""
from __future__ import annotations

import random
import time
from typing import List, Optional, Tuple

from . import text
from .roles import FILE_ROLE

GROUND_LINES = 4      # строк в заземлении урока: верный ответ и три отвлекающих
HARD_SHARE = 0.5      # доля отвлекающих строк, найденных чтением по словам вопроса (остальные — случайные)
LINE_MAX = 40         # предметов в строке урока: длинные не берутся (урок обязан вмещаться в окно коры)
ASK_MAX = 24          # предметов в вопросе урока
MIN_PAIRS = 8         # пар «вопрос -> ответ» в чтении, с которых школа начинает учить
TRIES = 8             # сколько пар перебрать, чтобы найти вмещающуюся в окно
SHARE = 0.2           # доля сна паузы диалога на школу (остальное — естественный поток и эпизоды)
LIFE_SHARE = 0.5      # доля такта жизни на школу (остальное — слух и хлопоты кольца)
SEED = 565            # случайность школы — своя: уроки воспроизводимы при том же чтении


class School:
    """Школа чтения ума: уроки «заземление, вопрос, ответ» из пар памяти чтения."""

    def __init__(self, mind) -> None:
        self.mind = mind
        self.rng = random.Random(SEED)
        self.lessons = 0                     # уроков за жизнь (мера «статус», итог жизни)
        self._keys: List[int] = []           # номера строк-вопросов с ответом (кэш)
        self._seen = -1                      # размер чтения, при котором кэш собран

    def ready(self) -> bool:
        """В чтении хватает пар «вопрос -> ответ» — школе есть чему учить."""
        return len(self.mind.reading.replies) >= MIN_PAIRS

    def _pairs(self) -> List[int]:
        """Живые строки-вопросы, у которых есть ответ (кэш пересобирается при росте чтения)."""
        reading = self.mind.reading
        if len(reading.replies) != self._seen:
            self._seen = len(reading.replies)
            self._keys = [q for q in reading.replies if q >= reading.start and reading.replies[q] >= reading.start]
        return self._keys

    def _fit(self, text_in: str, cap: int) -> Optional[List[Tuple[str, str]]]:
        """Предметы строки, если она не пуста и не длиннее cap."""
        items = text.tokens(text_in)
        return items if 0 < len(items) <= cap else None

    def _cost(self, row: int) -> Optional[Tuple[str, int]]:
        """(текст строки чтения, её цена строками потока) — если строка годится отвлекающей."""
        reading = self.mind.reading
        if row < reading.start:
            return None
        items = self._fit(reading.texts[row], LINE_MAX)
        return (reading.texts[row], len(items) + 2) if items else None      # + конец и знак роли

    def _distractors(self, cue: List[int], skip: set, want: int, room: int) -> List[Tuple[str, int]]:
        """Отвлекающие строки урока (не длиннее room строк потока): сперва найденные чтением по
        словам вопроса — о том же предмете, прочесть вопрос необходимо; затем случайные."""
        reading = self.mind.reading
        out: List[Tuple[str, int]] = []
        hard = [r for _coverage, r in reading.find(cue, 12) if r not in skip][:max(1, int(round(want * HARD_SHARE)))]
        for row in hard + [-1] * want:
            if len(out) >= want or room < 6:
                break
            if row < 0:                                       # случайная строка чтения
                for _ in range(6):
                    row = self.rng.randrange(reading.start, len(reading.texts))
                    if row not in skip:
                        break
                else:
                    continue
            skip.add(row)
            got = self._cost(row)
            if got is None or got[1] > room:
                continue
            out.append(got)
            room -= got[1]
        return out

    def build(self) -> Optional[Tuple[List[Tuple[str, str]], str, str]]:
        """Собрать урок из одной пары чтения: (заземление «знак роли, текст» — верный ответ на
        случайном месте среди отвлекающих, вопрос, ответ) или None — пар мало либо ни одна
        не вмещается в окно коры."""
        reading, deep = self.mind.reading, self.mind.deep
        keys = self._pairs()
        if not keys:
            return None
        for _ in range(TRIES):
            q = self.rng.choice(keys)
            a = reading.replies[q]
            question = self._fit(reading.texts[q], ASK_MAX)
            answer = self._cost(a)
            if question is None or answer is None:
                continue
            room = deep.cfg.ctx + 1 - len(question) - answer[1] - 6     # вопрос, знаки ролей и концов
            ground = [answer[0]]
            ground.extend(text_in for text_in, _cost in self._distractors(reading.cue(q), {q, a}, GROUND_LINES - 1, room))
            self.rng.shuffle(ground)
            return [(FILE_ROLE, text_in) for text_in in ground], reading.texts[q], reading.texts[a]
        return None

    def lesson(self) -> bool:
        """Один урок чистым окном коры (без кольца повтора). True — шагнут."""
        built = self.build()
        if built is None:
            return False
        ground, question, answer = built
        if not self.mind.deep.lesson(ground, question, answer, replay=False):
            return False
        self.lessons += 1
        return True

    def teach(self, budget: float) -> int:
        """Учить уроками, пока не истёк budget секунд (или пары кончились). -> сколько уроков."""
        end = time.monotonic() + budget
        done = 0
        while time.monotonic() < end and self.lesson():
            done += 1
        return done
