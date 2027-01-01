# -*- coding: utf-8 -*-
"""РОСТ КОРЫ УМА В ЭКСПЕРТЫ ПО ОПЫТУ — примесь Deep (этап 559).

Зачем: разреженная кора (agi/stream/transformer/moe.py) даёт ёмкость, но при малом
опыте проигрывает плотной при равном времени (замер живого ума — docs/Разреженная
кора.md). Поэтому ум рождается плотным, а услышав EXPERTS_AT строк, перестраивается
в смесь из EXPERTS_TO экспертов с сохранением функции (experts.to_experts).

Кирпичик: вход — ум с Башней и счётчиком услышанного heard; выход — та же Башня,
перестроенная в разреженную (или прежняя); функция — в начале шага сна решить,
пора ли расти, и перестроить один раз (потом cfg уже разреженный).
"""
from __future__ import annotations

from ..stream.transformer.experts import to_experts

EXPERTS_AT = 1_000_000   # услышанных строк, после которых кора перестраивается (порог — догадка до замера на большом опыте)
EXPERTS_TO = 8           # число экспертов после перестройки


class GrownCortex:
    """Примесь Deep: рост коры в эксперты по опыту."""

    def _grow_experts(self) -> bool:
        """Плотная кора, услышавшая EXPERTS_AT строк, перестраивается в смесь из EXPERTS_TO экспертов
        с сохранением функции; повторно — никогда. -> перестроена ли."""
        if self.tower is None or self.cfg.experts != 1 or self.heard < EXPERTS_AT:
            return False
        self.tower = to_experts(self.tower, self.cfg._replace(experts=EXPERTS_TO))
        self.cfg = self.tower.cfg
        return True
