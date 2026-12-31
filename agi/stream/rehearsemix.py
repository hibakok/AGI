# -*- coding: utf-8 -*-
"""Шов репетиции в Поток (этап 488; свой резервуар Башни — этап 501): уходящие из истории
токены -> резервуары; сон берёт блоки.

Фасад Stream наследует эти методы. Состояние: rehearse (резервуар Коры, rehearse.py),
trehearse (резервуар Башни, этап 501 — у взгляда своя мера того, что повторять ЕМУ;
кормятся оба из одних уходящих токенов). Абсолютный номер history[i] — self.tokens −
len(history) + i (история хранится хвостом всего услышанного).

Этап 505 — ПАМЯТЬ О ЧЕЛОВЕКЕ: блок оборота с человеком (в нём есть маркер его
речи, ответа программы или его события чувств `<с>`) входит в резервуары с важностью rehearse.DIALOGUE,
остальной опыт — 1; сон Башни отдаёт таким блокам гарантированную долю
репетиций (towermix._tower_recall): с этапа 504 сеть течёт в полном темпе, и
без доли обороты с человеком тонут в потоке Википедии.

Кирпичики: _rehearse_init, _rehearse_feed (ушедшие из истории токены -> блоки в ОБА
резервуара), _blocks_feed (один резервуар: токены -> блоки), _block_lead (lead блока),
_block_worth (важность блока — оборот с человеком или нет; этап 505),
_rehearse_lead (то же — прежнее имя), _rehearse_block (блок для репетиции Коры или
None — доля шагов сна), _rehearse_propose (кандидаты репетиции: цель + живые
кандидаты — редкое слово урока тоже учится), _rehearse_save/_rehearse_load и
_trehearse_save/_trehearse_load (файлы stream.rehearse, stream.trehearse),
_rehearse_line (строка «статуса»).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from .rehearse import DIALOGUE, Reservoir, TOP
from .tokens import AGENT_ID, EVENT_ID, USER_ID

TALK = (USER_ID, AGENT_ID, EVENT_ID)   # маркеры диалога: говорит человек, отвечает программа или пришли его чувства (`<с>`)


class RehearseMix:
    """Примесь фасада: всё, что соединяет резервуар с потоком опыта."""

    def _rehearse_init(self) -> None:
        """Создать пустые резервуары заданного бюджета: Коры и — этап 501 — свой у Башни."""
        cfg = self.config
        self.rehearse = Reservoir(cfg.rehearse_tokens, self.neuro.span, cfg.neuro.batch, self.rng)
        self.rcarry: List[int] = []   # неполный блок прошлого среза: каждый ушедший токен — в резервуар ровно раз
        self.rlead: List[int] = []     # последние span скормленных токенов — lead первого блока следующего среза
        self.trehearse = Reservoir(cfg.tower_rehearse_tokens, self.neuro.span, cfg.neuro.batch, self.rng)
        self.trcarry: List[int] = []   # то же — для резервуара Башни
        self.trlead: List[int] = []

    def _rehearse_feed(self, gone: List[int]) -> int:
        """Токены, покидающие историю (список gone), — целыми блоками (с полным lead) в ОБА резервуара
        (Коры и Башни; этап 501). Каждый блок входит непомеренным (высший приоритет — его повторят,
        чтобы измерить прогресс). -> принято блоков в резервуар Коры."""
        step = self.background_steps
        _taken, self.trcarry, self.trlead = self._blocks_feed(self.trehearse, self.trcarry, self.trlead, gone, step)
        taken, self.rcarry, self.rlead = self._blocks_feed(self.rehearse, self.rcarry, self.rlead, gone, step)
        return taken

    def _blocks_feed(self, res: Reservoir, carry: List[int], lead: List[int], gone: List[int],
                     step: int) -> Tuple[int, List[int], List[int]]:
        """Один резервуар: токены, покидающие историю, — целыми блоками с полным lead.
        -> (принято блоков, неполный хвост, последние span скормленных токенов)."""
        span, block = res.span, res.block
        ext = carry + list(gone)                 # неполный хвост прошлого среза — первым
        at, taken = 0, 0
        while at + block <= len(ext):
            if res.add(self._block_lead(lead, ext, at, span), ext[at:at + block], TOP, step,
                       self._block_worth(ext, at, block)):
                taken += 1
            at += block
        return taken, ext[at:], (lead + ext[:at])[-span:]   # последние span скормленных токенов

    def _block_worth(self, ext: List[int], at: int, block: int) -> float:
        """Важность блока ext[at:at+block] (этап 505): оборот с человеком или его событие чувств
        (`<с>` — картинка, звук из его папки опыта) — DIALOGUE, прочий опыт — 1."""
        return DIALOGUE if any(t in TALK for t in ext[at:at + block]) else 1.0

    def _block_lead(self, lead: List[int], ext: List[int], at: int, span: int) -> List[int]:
        """Lead блока ext[at:]: span токенов перед ним — из прошлого среза и начала ext."""
        if at >= span:
            return ext[at - span:at]
        return (lead[-(span - at):] if lead else []) + ext[:at]

    def _rehearse_lead(self, ext: List[int], at: int) -> List[int]:
        """Lead блока ext[at:] для резервуара Коры (прежнее имя кирпичика, этап 488)."""
        return self._block_lead(self.rlead, ext, at, self.rehearse.span)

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
        """Записать оба резервуара (авария диска не рвёт запись остального)."""
        try:
            (self.folder / "stream.rehearse").write_bytes(self.rehearse.dumps())
        except OSError:
            pass
        self._trehearse_save()

    def _rehearse_load(self) -> None:
        """Прочитать оба резервуара; нет файла, чужой блок или контекст — резервуар остаётся новым."""
        try:
            raw = (self.folder / "stream.rehearse").read_bytes()
            res = Reservoir.loads(raw, self.neuro.span, self.config.neuro.batch, self.rng)
            if res is not None:
                res.rooms = max(1, self.config.rehearse_tokens // res.block)   # бюджет — по настройке
                self.rehearse = res
        except OSError:
            pass
        self._trehearse_load()

    def _trehearse_save(self) -> None:
        """Записать резервуар Башни (авария диска не рвёт запись остального)."""
        try:
            with self._tlock:   # этап 504: нить круга Башни заносит прогресс блоков — снимок одним махом
                (self.folder / "stream.trehearse").write_bytes(self.trehearse.dumps())
        except OSError:
            pass

    def _trehearse_load(self) -> None:
        """Прочитать резервуар Башни; нет файла, чужой блок или контекст — остаётся новым."""
        try:
            raw = (self.folder / "stream.trehearse").read_bytes()
        except OSError:
            return
        res = Reservoir.loads(raw, self.neuro.span, self.config.neuro.batch, self.rng)
        if res is None:
            return
        res.rooms = max(1, self.config.tower_rehearse_tokens // res.block)   # бюджет — по настройке
        self.trehearse = res
