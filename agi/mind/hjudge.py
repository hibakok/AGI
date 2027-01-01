# -*- coding: utf-8 -*-
"""Оценка утверждения по опыту: да / вероятно / скорее нет / не знаю (этап 543).

Вопрос «ворона откладывает яйца?» не просит назвать слово — он просит оценить
фразу. Ум ищет в памяти утверждений (holo.py) свидетельства:
- фраза слышана слово в слово — «да» (уверенность 1);
- известна рамка — утверждение, совпадающее с фразой во всех позициях, кроме
  одной. Заменяющее слово сравнивается по КОНТЕКСТУ со словами, бывшими на его
  месте: общие соседи (ворона и птицы обе бывают рядом с «это») — «вероятно»;
  общих соседей нет — «скорее нет», и тем увереннее, чем больше разных слов
  бывали в этой рамке;
- рамки нет — честное «не знаю».
Никаких знаний о языке: только позиции слов и выученный контекст.

Кирпичик: Judge(holo).verdict(words, text_of) -> (вердикт, уверенность 0..1, свидетельство).
"""
from __future__ import annotations

from typing import Callable, Sequence, Tuple

PROBABLE = 3        # общих разрядов контекста, чтобы считать заменяющее слово похожим на бывшее здесь
# «скорее нет»: 0,4 при одном известном слове в рамке (ум молчит — порог голоса 0,5: один пример — слабое
# свидетельство против нового слова), +0,1 за каждое следующее, потолок 0,8.
YES, LIKELY, UNLIKELY, UNKNOWN = "да", "вероятно", "скорее нет", "не знаю"
LINK_MIN = 0.5         # минимальный выученный вес слова связи для переноса: ниже — «скорее нет»
LINKED_BASE, LINKED_SPAN = 0.3, 0.45  # уверенность аналогии по СВЯЗИ = 0,3 + 0,45·веса слова связи: вес 0,5 (две неподтверждённые фразы) -> 0,53 (ум говорит), 0,43 (три) -> молчит


class Judge:
    """Оценка утверждения по памяти утверждений ума."""

    def __init__(self, holo) -> None:
        self.holo = holo

    def verdict(self, words: Sequence[int], text_of: Callable[[int], str]) -> Tuple[str, float, str]:
        """words — слова фразы; text_of(номер строки памяти) -> текст свидетельства."""
        if len(words) < 2:
            return (UNKNOWN, 0.0, "")
        found = self.holo.exact(words)
        if found >= 0:
            return (YES, 1.0, text_of(found))
        best = (UNKNOWN, 0.0, "")
        for pos, rows in self.holo.frame(words).items():
            fillers = {self.holo.rows[r][1][pos] for r in rows}
            shared = max(self.holo.soft.shared(words[pos], f) for f in fillers)
            middles = [m for f in fillers for m in self.holo.middles(words[pos], f)]      # слышанные фразы «X m Y» связывают заменяющее слово с бывшим здесь
            weight = max([self.holo.weight(m) for m in middles] or [0.0])
            if shared >= PROBABLE:
                cand = (LIKELY, 0.5 + min(0.45, 0.05 * shared), text_of(rows[0]))
            elif weight >= LINK_MIN:      # слово связи переносит свойства (вес выучен: holo.weight)
                cand = (LIKELY, LINKED_BASE + LINKED_SPAN * weight, text_of(rows[0]))
            else:
                cand = (UNLIKELY, 0.4 + min(0.4, 0.1 * (len(fillers) - 1)), text_of(rows[0]))
            if cand[1] > best[1]:
                best = cand
        return best
