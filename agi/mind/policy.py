# -*- coding: utf-8 -*-
"""Политика выбора ответа по исходам оборотов (этап 545).

Органы ума предлагают кандидатов, но их уверенность говорит о качестве извлечения,
а не о пользе ответа человеку. Политика учится на фактическом исходе показанного
оборота. До первого исхода сохраняется прежний порядок кандидатов.

Ценность складывается из оценки способа-поставщика и, если эта пара уже судима,
точной оценки пары «вопрос + ответ». Добавка за малоизученность даёт новым
кандидатам шанс, но уменьшается с опытом. Ответ с ценностью ниже MIN_VALUE молчит:
одна явная неудача не даёт повторять опровергнутое с высокой уверенностью органа.

Кирпичики: Candidate — (ответ, уверенность, причина, способ); Policy.assess —
ценность; Policy.choose — кандидат или None; Policy.note — исход; to_json/load_json —
сохранение. Исходы не выдумываются: их ставит только следующий живой оборот.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Dict, List, Optional, Sequence, Tuple

from . import text

Candidate = Tuple[str, float, str, str]
MEMORY, JUDGE, LINK, ANALOG, EPISODE, READ, ORDER, MEANING = (
    "memory", "judge", "link", "analogy", "episode", "read", "order", "meaning")
MIN_VALUE = 0.35       # ниже — молчать; после одной неудачи точная пара даёт около 0,19
EXPLORE = 0.05         # вес исследования: новый способ получает около 0,53, не больше
PAIR_CAP = 4000        # потолок памяти точных пар; старейшая вытесняется


def pair_key(question: str, answer: str) -> str:
    """Устойчивый адрес пары: регистр и знаки препинания не создают новую пару."""
    body = " ".join(text.words(question)) + "\x00" + " ".join(text.words(answer))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:24]


def _mean(good: int, total: int) -> float:
    """Доля удач со сглаживанием одной удачи и одной неудачи заранее."""
    return (good + 1.0) / (total + 2.0)


def _bonus(good: int, total: int, all_outcomes: int) -> float:
    """Надбавка за малоизученность: убывает с числом исходов этой группы."""
    return EXPLORE * math.sqrt(math.log(all_outcomes + 1.0) / (total + 2.0))


class Policy:
    """Оценки способов и точных пар по показанным исходам."""

    def __init__(self) -> None:
        self.sources: Dict[str, List[int]] = {}
        self.pairs: Dict[str, List[int]] = {}
        self.total = 0       # закрыто исходами
        self.choices = 0     # сколько раз выбирала политика
        self.changed = 0     # сколько раз опыт переставил первого кандидата

    def assess(self, question: str, candidate: Candidate) -> float:
        """Ожидаемая полезность кандидата (0..1 с небольшой надбавкой)."""
        source = self.sources.get(candidate[3], [0, 0])
        value = _mean(*source) + _bonus(source[0], source[1], self.total)
        pair = self.pairs.get(pair_key(question, candidate[0]))
        if pair:
            # Точное свидетельство сильнее: одна неудача даёт (0 + оценка способа) / 2.
            value = (pair[0] + _mean(*source)) / (pair[1] + 1.0)
            value += _bonus(pair[0], pair[1], self.total) * 0.5
        return value

    def choose(self, question: str, candidates: Sequence[Candidate], record: bool = True) -> Optional[Candidate]:
        """Выбрать кандидата; record=False — самопроверка во сне не меняет живые меры."""
        if not candidates:
            return None
        if not self.total:
            return candidates[0]
        values = [self.assess(question, one) for one in candidates]
        best = max(range(len(candidates)), key=lambda i: values[i])
        if record:
            self.choices += 1
        if values[best] < MIN_VALUE:
            return None
        if best and record:
            self.changed += 1
        return candidates[best]

    def proven(self, question: str, candidate: Candidate) -> bool:
        """Новый источник может говорить: >=2 исходов, >=75 % удач и оценка >=0,5."""
        pair = self.pairs.get(pair_key(question, candidate[0]))
        return bool(pair and pair[1] >= 2 and pair[0] * 4 >= pair[1] * 3
                    and self.assess(question, candidate) >= 0.5)

    def note(self, question: str, answer: str, source: str, good: bool) -> None:
        """Записать исход показанного ответа в способ и точную пару."""
        if not answer:
            return
        won = 1 if good else 0
        row = self.sources.setdefault(source, [0, 0])
        row[0] += won
        row[1] += 1
        key = pair_key(question, answer)
        pair = self.pairs.setdefault(key, [0, 0])
        pair[0] += won
        pair[1] += 1
        self.pairs[key] = self.pairs.pop(key)   # свежее остаётся, старейшее вытесняется
        if len(self.pairs) > PAIR_CAP:
            del self.pairs[next(iter(self.pairs))]
        self.total += 1

    def to_json(self) -> dict:
        """Числа для data/ум/policy.json."""
        return {"sources": [[name, row[0], row[1]] for name, row in self.sources.items()],
                "pairs": [[key, row[0], row[1]] for key, row in self.pairs.items()],
                "total": self.total, "choices": self.choices, "changed": self.changed}

    def load_json(self, data) -> None:
        """Восстановить оценки; повреждённые и чужие поля пропускаются."""
        if not isinstance(data, dict):
            return
        for name, rows in (("sources", data.get("sources")), ("pairs", data.get("pairs"))):
            target = self.sources if name == "sources" else self.pairs
            target.clear()
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, list) or len(row) != 3:
                    continue
                key, good, total = row
                if not isinstance(key, str) or not isinstance(good, int) or isinstance(good, bool) \
                        or not isinstance(total, int) or isinstance(total, bool) \
                        or good < 0 or total < good:
                    continue
                target[key] = [good, total]
        for name in ("total", "choices", "changed"):
            value = data.get(name)
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                setattr(self, name, value)

    def line(self) -> str:
        """Мера политики для команды «ум»."""
        if not self.total:
            return "Политика ответа: исходов пока нет; порядок кандидатов прежний."
        return "Политика ответа: исходов {}, выборов {}, переставлено опытом {}.".format(
            self.total, self.choices, self.changed)
