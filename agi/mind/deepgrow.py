# -*- coding: utf-8 -*-
"""РОСТ КОРЫ УМА ПО ОПЫТУ — примесь Deep (этап 559 — эксперты; этап 566 — лестница: ширина, затем эксперты).

Зачем: кора ума рождалась d128×4 (около 1 млн весов) и ВСЮ жизнь оставалась такой — перенос роста
ширины (agi/stream/transformer/grow.py, этап 512) был подключён только к Башне старого Потока
(agi/stream/towermix.py); в уме росло одно: 8 экспертов после 1 млн строк, и то лишь в сне одной нитью
(круг работников роста не зовёт). d128×4 насыщается на 2–4 млн строк (CHANGELOG 0.493.0), а жизнь без
человека (этап 564) подаёт миллиарды: кора часами училась выше потолка, голос оставался бессвязным
(«модель мала»). Теперь ум растёт по опыту лестницей:

    услышано строк   размер                     перенос
    4 млн            d256×6 (TOWER_MID)          grow.py: ширина, смешка и головы кратны прежним, новые слои — тождественные
    20 млн           d512×8 (TOWER_BIG)          тот же перенос
    100 млн          d512×8, смесь 8 экспертов  to_experts (experts.py): ширина разреженной коры не растёт — поэтому эксперты последними

Правило обучения (шаг Адама и расписание) при переносе — прежнее, коры: счётчик шагов продолжается.
Пороги — догадки до замера на большом опыте: 4 и 20 млн — измеренное насыщение d128×4, 100 млн —
за пределами насыщения d512×8. Кора, родившаяся разреженной до этапа (8 экспертов на d128×4), в ширину
расти не может: на отметке собирается в плотную (to_dense — среднее экспертов, приближение) и растёт.

Кирпичики: ripe() -> пора ли расти (сама не перестраивает: рост зовёт нить сна ДО шага и без круга
работников в полёте — deepsleep.Sleeper); grow() -> перестроена ли (один шаг лестницы за вызов, под
замком глубины); shape() -> «d128×4» / «d512×8, 8 экспертов» (для «статуса»).
"""
from __future__ import annotations

from typing import Optional

from ..stream.transformer import store as tower_store
from ..stream.transformer.config import TOWER_BIG, TOWER_MID, TowerConfig
from ..stream.transformer.experts import to_dense, to_experts
from ..stream.transformer.grow import grow

LADDER = ((4_000_000, TOWER_MID), (20_000_000, TOWER_BIG))   # (услышанных строк, размер): рост ширины переносом grow.py
EXPERTS_AT = 100_000_000   # услышанных строк, после которых плотная кора перестраивается в смесь из EXPERTS_TO экспертов
EXPERTS_TO = 8             # число экспертов после перестройки


def _rule(cfg: TowerConfig) -> dict:
    """Правило обучения коры: все поля настройки, кроме размеров сети и наклонов (наклоны переносит grow)."""
    skip = set(tower_store.SHAPE) | {"slopes"}
    return {name: value for name, value in cfg._asdict().items() if name not in skip}


class GrownCortex:
    """Примесь Deep: рост коры по опыту — лестница."""

    def shape(self) -> str:
        """Размер коры словами для «статуса»: «d128×4» или «d512×8, 8 экспертов»."""
        cfg = self.cfg
        text = "d{}×{}".format(cfg.d, cfg.layers)
        return text if cfg.experts == 1 else text + ", {} экспертов".format(cfg.experts)

    def ripe(self) -> bool:
        """Кора перешла отметку роста (ширина или эксперты) — пора перестроиться; сама не перестраивает:
        рост зовёт нить сна ДО шага и без круга работников в полёте (deepsleep.Sleeper)."""
        return self._next() is not None

    def _next(self) -> Optional[TowerConfig]:
        """Размер следующего шага лестницы по услышанному (None — расти нечего)."""
        tower = self.tower
        if tower is None:
            return None
        for mark, cfg in reversed(LADDER):
            if self.heard >= mark and tower.cfg.d < cfg.d:
                return cfg                       # ширина: самая большая пройденная отметка, одним прыжком
        if self.heard >= EXPERTS_AT and tower.cfg.experts == 1:
            return tower.cfg._replace(experts=EXPERTS_TO)   # эксперты: та же кора, слой смеси — разреженный
        return None

    def grow(self) -> bool:
        """Один шаг лестницы с сохранением функции (шум 1e-3·wscale разбивает симметрию копий): плотная
        кора растёт в ширину (grow.py), выросшая — в экспертов (to_experts); разреженная мельче лестницы
        сначала собирается в плотную (to_dense). Правило обучения коры — прежнее. -> перестроена ли."""
        with self.lock:
            cfg = self._next()
            if cfg is None:
                return False
            tower = self.tower
            if cfg.experts > 1:
                tower = to_experts(tower, cfg)
            else:
                if tower.cfg.experts != 1:
                    tower = to_dense(tower)
                tower = grow(tower, cfg._replace(**_rule(tower.cfg)), seed=self.heard)
            self.tower, self.cfg = tower, tower.cfg
            return True
