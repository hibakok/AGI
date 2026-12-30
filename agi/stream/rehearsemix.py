# -*- coding: utf-8 -*-
"""Шов репетиции в Поток (этап 488): уходящие из истории токены -> резервуар; сон берёт блоки.

Фасад Stream наследует эти методы. Состояние: rehearse (резервуар,
rehearse.py). Абсолютный номер history[i] — self.tokens − len(history) + i
(история хранится хвостом всего услышанного).

Кирпичики: _rehearse_init, _rehearse_feed (ушедшие из истории токены ->
блоки в резервуар), _rehearse_block (блок для репетиции или None — доля
шагов сна Коры), _rehearse_propose (кандидаты репетиции: цель + живые
кандидаты — редкое слово урока тоже учится), _rehearse_save/_rehearse_load
(файл stream.rehearse), _rehearse_line (строка «статуса»).
"""
from __future__ import annotations

from typing import List

from .rehearse import Reservoir, TOP


class RehearseMix:
    """Примесь фасада: всё, что соединяет резервуар с потоком опыта."""

    def _rehearse_init(self) -> None:
        """Создать пустой резервуар заданного бюджета."""
        cfg = self.config
        self.rehearse = Reservoir(cfg.rehearse_tokens, self.neuro.span, cfg.neuro.batch, self.rng)
        self.rcarry: List[int] = []   # неполный блок прошлого среза: каждый ушедший токен — в резервуар ровно раз
        self.rlead: List[int] = []     # последние span скормленных токенов — lead первого блока следующего среза

    def _rehearse_feed(self, gone: List[int]) -> int:
        """Токены, покидающие историю (список gone), — целыми блоками (с полным lead) в резервуар.
        Каждый блок входит непомеренным (высший приоритет — его повторят, чтобы измерить
        прогресс). -> принято блоков."""
        res, span, block = self.rehearse, self.rehearse.span, self.rehearse.block
        ext = self.rcarry + list(gone)                 # неполный хвост прошлого среза — первым
        at, taken = 0, 0
        while at + block <= len(ext):
            if res.add(self._rehearse_lead(ext, at), ext[at:at + block], TOP, self.background_steps):
                taken += 1
            at += block
        self.rlead = (self.rlead + ext[:at])[-span:]   # последние span скормленных токенов
        self.rcarry = ext[at:]                          # неполный блок ждёт следующего среза
        return taken

    def _rehearse_lead(self, ext: List[int], at: int) -> List[int]:
        """Lead блока ext[at:]: span токенов перед ним — из прошлого среза и начала ext."""
        span = self.rehearse.span
        if at >= span:
            return ext[at - span:at]
        return (self.rlead[-(span - at):] if self.rlead else []) + ext[:at]

    def _rehearse_block(self):
        """Блок для репетиции: с долей rehearse_share шагов сна Коры — из резервуара. -> блок или None."""
        res = self.rehearse
        if not res.size() or self.rng.random() >= self.config.rehearse_share:
            return None
        return res.pick(self.background_steps)

    def _rehearse_propose(self, ctx: List[int], target: int) -> List[int]:
        """Кандидаты репетиции: цель первой + живые кандидаты (счёт, веса, частые)."""
        return [target] + self._neuro_propose(ctx, target)

    def _rehearse_line(self) -> str:
        """Часть строки состояния: репетиции и резервуар."""
        if not self.rehearse.size():
            return ""
        return ", репетиций {}, в резервуаре {} блоков".format(self.rehearse.rehearsed, self.rehearse.size())

    def _rehearse_save(self) -> None:
        """Записать резервуар (авария диска не рвёт запись остального)."""
        try:
            (self.folder / "stream.rehearse").write_bytes(self.rehearse.dumps())
        except OSError:
            pass

    def _rehearse_load(self) -> None:
        """Прочитать резервуар; нет файла, чужой блок или контекст — резервуар остаётся новым."""
        try:
            raw = (self.folder / "stream.rehearse").read_bytes()
        except OSError:
            return
        res = Reservoir.loads(raw, self.neuro.span, self.config.neuro.batch, self.rng)
        if res is None:
            return
        res.rooms = max(1, self.config.rehearse_tokens // res.block)   # бюджет — по настройке
        self.rehearse = res
