# -*- coding: utf-8 -*-
"""Репетиция: пожизненный резервуар опыта для «сна» (этап 488).

Зачем: история сна — последние HISTORY токенов; при потоке текста из сети
она проходит меньше чем за минуту, и урок пользователя из диалога
перестаёт повторяться нейронным взглядом навсегда. Мозг решает это
репетицией: свежее повторяется часто, старое важное — реже, но пожизненно.
Резервуар хранит БЛОКИ прошлого опыта (lead — контекст span токенов перед
окном + окно block токенов) и отдаёт их сну по приоритету.

Приоритет блока — его УЧЕБНЫЙ ПРОГРЕСС: насколько репетиция снизила потерю на
блоке (потеря до учёбы − после), плюс надбавка за давность (блок без репетиции
постепенно догоняет — известное повторяется редко, но пожизненно, пока лежит
в резервуаре: естественные интервальные повторения). Непомеренный блок
получает высший приоритет (TOP): его обязаны повторить раз, чтобы измерить
прогресс. Шумный блок не даёт прогресса — и не монополизирует сон; забытый
урок даёт большой прогресс — и повторяется, пока не восстановится. Ни
ключевых слов, ни команд: что повторять, решает мера прогресса.

Полный резервуар: претендент занимает слот с НАИМЕНЬШИМ приоритетом среди
TOURN случайных (турнир), если он сам не ниже; иначе — с вероятностью TIE
(«шанс новичка»: резервуар никогда не замерзает).

Вход — блоки токенов (списки целых) и шаг сна; выход — блок для репетиции
(lead, окно, слот) или None; функция — долговременная память опыта для сна.

Кирпичики: Reservoir.add (блок -> принят ли), Reservoir.pick (турнир по
высшему приоритету -> (lead, окно, слот) или None), Reservoir.note (слот,
потеря до и после, шаг -> приоритет обновлён), Reservoir.lowest (турнир по
низшему), Reservoir.effective (слот, шаг -> приоритет с надбавкой за давность),
Reservoir.dumps/loads (байты <-> резервуар), Reservoir.size/tokens.
"""
from __future__ import annotations

import json
import zlib
from array import array
from typing import List, Optional, Tuple

TOP = 8.0          # приоритет непомеренного блока (нат): выше любой меры с потолком
CAP = 6.0          # потолок меры: шумный блок не монополизирует сон
STALE = 1e-5       # надбавка за шаг сна без репетиции: +1 нат за 100 тысяч шагов (~3 часа)
TOURN = 8          # претендентов в турнире
TIE = 0.1          # «шанс новичка»: с такой вероятностью блок входит, хоть и ниже претендента
MAGIC = "AGNIRSR1"


class Reservoir:
    """Резервуар блоков прошлого опыта с приоритетом по учебному прогрессу."""

    def __init__(self, capacity: int, span: int, block: int, rng) -> None:
        self.rooms = max(1, capacity // block)     # слотов (бюджет в токенах — целым числом блоков)
        self.span, self.block = span, block
        self.stride = span + block
        self.rng = rng
        self.data = array('i')                      # плоско: слот × (lead + окно)
        self.prio = array('d')                      # приоритет слота (без надбавки за давность)
        self.seen = array('q')                      # шаг последней репетиции (отсчёт давности)
        self.rehearsed = 0                          # репетиций всего
        self.dropped = 0                            # блоков, не принятых в полный резервуар

    def size(self) -> int:
        """Блоков в резервуаре."""
        return len(self.prio)

    def tokens(self) -> int:
        """Токенов опыта в резервуаре."""
        return self.size() * self.block

    def add(self, lead: List[int], window: List[int], priority: float, step: int) -> bool:
        """Блок (lead, окно) с приоритетом -> в резервуар. -> принят ли.

        Полный резервуар: слот с наименьшим приоритетом среди TOURN случайных; претендент
        не ниже — занимает его; ниже — входит лишь с «шансом новичка» (TIE).
        """
        if len(window) != self.block:
            return False                            # хвост истории короче блока не хранится
        pad = self.span - min(self.span, len(lead))
        row = array('i', [0] * pad + list(lead[-self.span:]) + list(window))
        if self.size() < self.rooms:
            self.data.extend(row)
            self.prio.append(priority)
            self.seen.append(step)
            return True
        slot = self.lowest(step)
        if self.effective(slot, step) > priority and self.rng.random() >= TIE:
            self.dropped += 1
            return False
        self._write(slot, row, priority, step)
        return True

    def _write(self, slot: int, row: array, priority: float, step: int) -> None:
        """Занять слот блоком (замена на месте)."""
        self.data[slot * self.stride:(slot + 1) * self.stride] = row
        self.prio[slot] = priority
        self.seen[slot] = step

    def effective(self, slot: int, step: int) -> float:
        """Приоритет слота с надбавкой за давность."""
        return self.prio[slot] + STALE * (step - self.seen[slot])

    def lowest(self, step: int) -> int:
        """Слот с наименьшим приоритетом среди TOURN случайных (пусто — −1)."""
        if not self.size():
            return -1
        rand, chosen = self.rng.randrange, self.rng.randrange(self.size())
        for _ in range(TOURN - 1):
            other = rand(self.size())
            if self.effective(other, step) < self.effective(chosen, step):
                chosen = other
        return chosen

    def pick(self, step: int) -> Optional[Tuple[List[int], List[int], int]]:
        """Турнир по высшему приоритету -> (lead, окно, слот) или None (пусто)."""
        if not self.size():
            return None
        rand, chosen = self.rng.randrange, self.rng.randrange(self.size())
        for _ in range(TOURN - 1):
            other = rand(self.size())
            if self.effective(other, step) > self.effective(chosen, step):
                chosen = other
        at = chosen * self.stride
        return (list(self.data[at:at + self.span]),
                list(self.data[at + self.span:at + self.stride]), chosen)

    def note(self, slot: int, before: float, after: float, step: int) -> None:
        """После репетиции: приоритет — УЧЕБНЫЙ ПРОГРЕСС (потеря до учёбы − после; шум не даёт
        прогресса и не монополизирует сон, забытый урок даёт большой прогресс и повторяется,
        известный — редко, по давности). Первая репетиция задаёт приоритет, дальше — среднее.
        Отсчёт давности заново."""
        gain = min(CAP, max(0.0, before - after))
        old = self.prio[slot]
        self.prio[slot] = gain if old >= TOP else 0.5 * old + 0.5 * gain
        self.seen[slot] = step
        self.rehearsed += 1

    def dumps(self) -> bytes:
        """Резервуар -> байты (магия; приоритеты и шаги — json; блоки — сырые array; всё сжато)."""
        head = json.dumps([self.span, self.block, self.rooms, list(self.prio),
                           list(self.seen), self.rehearsed, self.dropped]).encode("utf-8")
        return MAGIC.encode("ascii") + len(head).to_bytes(4, "little") + zlib.compress(head + self.data.tobytes(), 1)   # уровень 1: втрое быстрее, файл чуть больше (резервуар Башни — десятки МБ)

    @classmethod
    def loads(cls, raw: bytes, span: int, block: int, rng) -> Optional["Reservoir"]:
        """Байты -> резервуар; чужая магия, другой размер блока или контекста — None."""
        if len(raw) < 12 or not raw.startswith(MAGIC.encode("ascii")):
            return None
        blob = zlib.decompress(raw[12:])
        head = blob[:int.from_bytes(raw[8:12], "little")]
        span_, block_, rooms, prio, seen, rehearsed, dropped = json.loads(head)
        if span_ != span or block_ != block:
            return None
        res = cls(rooms * block, span, block, rng)
        res.prio = array('d', prio)
        res.seen = array('q', seen)
        res.data = array('i')
        res.data.frombytes(blob[len(head):])
        res.rehearsed, res.dropped = rehearsed, dropped
        return res
