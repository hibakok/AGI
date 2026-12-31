# -*- coding: utf-8 -*-
"""БАНДИТ UCB1: попытки, удачи и оценка руки с бонусом за редкость (этап 521).

Кирпичик: вход — имена рук; note(рука, победа) — исход попытки; mean / bonus /
prior — числа оценки голоса; share — доля голоса руки в оборотах; line — «статус»; to_json / from_json — файл.
Функция — дать политике голоса (core/voicepolicy.py) честную арифметику обучения
с подкреплением: оценка голоса = среднее + sqrt(2·ln(N+1)/(n+1)), где n — попытки
руки, N — все попытки. Среднее — точная оценка пары «фраза + ответ» (судья исхода),
а без неё — сглаженная доля удач руки prior = (удачи + 1) / (попытки + 2)
(Лаплас: без проб — 0,5, «ни хорошо ни плохо»; одна неудача — 0,33, не 0 —
одна проба ещё не приговор). Бонус велик у редко пробованной руки — её стоит
проверить — и падает с числом проб: дальше решает среднее. Никаких порогов.

ПОЧЕМУ НЕ «БЕСКОНЕЧНОСТЬ У НЕИСПЫТАННОЙ РУКИ» (учок золота, сессия 303): учебниковый
UCB1 играет неиспытанную руку прежде всех — это верно, когда качество руки не
зависит от ситуации. В диалоге зависит: у счёта без опыта пары откат на короткий
контекст даёт ЧУЖОЙ ответ с высокой уверенностью («14 + 6» -> «я вычислил:
2 × 2 = 4»). Поэтому рука ученика допускается к голосу лишь при доказательствах
(пару судили исходами, либо учитель на этой фразе судим неудачей), а бонус конечен.
Гарантия UCB1 (Auer, Cesa-Bianchi, Fischer, 2002) о проигрыше O(ln N) — ориентир:
худшая рука пробуется всё реже, но не перестаёт проверяться (среда меняется —
модель учится).
"""
from __future__ import annotations

import math
from typing import Dict, Optional, Sequence


class Bandit:
    """Многорукий бандит с наградой 0/1 (неудача/удача): счёт рук и их оценки."""

    def __init__(self, names: Sequence[str]) -> None:
        """names — имена рук; порядок — как в политике голоса (учитель первой)."""
        self.names = tuple(names)
        self.tries = [0] * len(self.names)
        self.wins = [0] * len(self.names)
        self.total = 0

    def note(self, arm: int, won: bool) -> None:
        """Попытка руки arm завершена: won — успех (награда 1) или неудача (0)."""
        self.tries[arm] += 1
        self.wins[arm] += 1 if won else 0
        self.total += 1

    def rate(self, arm: int) -> Optional[float]:
        """Доля удач руки или None — руку ещё не пробовали."""
        if not self.tries[arm]:
            return None
        return self.wins[arm] / self.tries[arm]

    def prior(self, arm: int) -> float:
        """Сглаженная доля удач руки (удачи + 1) / (попытки + 2): без проб — 0,5."""
        return (self.wins[arm] + 1) / (self.tries[arm] + 2)

    def bonus(self, arm: int) -> float:
        """Бонус руки за редкость попытки: sqrt(2·ln(N+1)/(n+1)); конечен и у неиспытанной."""
        return math.sqrt(2.0 * math.log(self.total + 1) / (self.tries[arm] + 1))

    def share(self, arm: int) -> float:
        """Доля попыток руки среди всех попыток (0 — без проб): чьим голосом жила встреча."""
        return self.tries[arm] / self.total if self.total else 0.0

    def mean(self, arm: int, value: Optional[float]) -> float:
        """Среднее голоса руки: точная оценка пары value, а без неё — сглаженная доля удач руки."""
        return self.prior(arm) if value is None else value

    def line(self) -> str:
        """Строка «статуса»: по каждой руке — попытки и доля удач."""
        parts = []
        for arm, name in enumerate(self.names):
            rate = self.rate(arm)
            parts.append("{}: проб {}, удач {}".format(
                name, self.tries[arm], "—" if rate is None else "{:.0%}".format(rate)))
        return "; ".join(parts)

    def to_json(self) -> Dict:
        """Числа для файла: имена, попытки, удачи, все попытки."""
        return {"names": list(self.names), "tries": list(self.tries),
                "wins": list(self.wins), "total": self.total}

    @classmethod
    def from_json(cls, data: Dict, names: Sequence[str]) -> "Bandit":
        """Бандит из файла; чужой состав, длины или чудесные числа — новый (опыт рук не переносится)."""
        bandit = cls(names)
        if (not isinstance(data, dict) or tuple(data.get("names", ())) != tuple(names)
                or len(data.get("tries", ())) != len(names) or len(data.get("wins", ())) != len(names)):
            return bandit
        tries, wins = list(data["tries"]), list(data["wins"])
        if (any(not isinstance(one, int) or one < 0 for one in tries + wins)
                or any(w > t for t, w in zip(tries, wins))):
            return bandit
        bandit.tries, bandit.wins, bandit.total = tries, wins, max(0, int(data.get("total", sum(tries))))
        return bandit
