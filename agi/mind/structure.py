# -*- coding: utf-8 -*-
"""Связи: что с чем бывает — состав смысла из опыта (этап 532).

Для эпизодов фраза — мешок предметов. Здесь она — СВЯЗИ: два слова фразы
связаны, если стоят недалеко друг от друга (не дальше GAP позиций). Связь
считается и знает направление (какое слово было раньше). Так ум узнаёт из
опыта, что «зовут» бывает рядом с «барсик», «кит» — со «зверь», а после
«дышат» идёт «лёгкими». Ни одного списка слов.

Вес связи приглушён для частых соседей: слово, связанное с тысячей других
(«это», «и»), мало говорит о том, с кем оно встретилось, — вес делится на
квадрат логарифма числа его связей (damp). Число связей взято из самого графа.

Похожесть двух слов — косинус их профилей связей: «кит» и «дельфин» похожи,
потому что оба связаны со «зверь». Слова одной семьи (общее начало «^кит»:
кит, киты, кита) считаются одним предметом. Это основа вывода по аналогии:
известное о похожем переносится на новое — «дельфин дышит чем?» ->
«лёгкими», потому что «кит» (похож на дельфина по «зверь») связан с
«лёгкими» через «дышат».

Вопрос — запрос, а не свидетельство: связи учатся только из фраз без знака
вопроса на конце (ум слышит знак «?» как интонацию, без списка вопросительных
слов), иначе вопрос «стол дышит чем?» сам создавал бы связь «стол—дышит».

Кирпичики: learn(ids) — связи одной фразы; family(item) -> {слово и его
формы}; profile(items) -> {другой: вес} — с чем бывает; alike(a_items,
b_items) -> похожесть 0..1; ask(known, exclude) -> [(слово, вес)] — что
связано с названным; analog(known, exclude) -> [(слово, вес, через)] —
перенос с похожего; neighbors(item, k) -> [(слово, вес)]; to_lines()/
load_lines() — диск.
"""
from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Set, Tuple

GAP = 5              # какие позиции фразы ещё считаются «рядом»
FAMILY_CAP = 30      # семья больше этого — слишком общее начало, не расширяет
RING_CAP = 60        # сколько кандидатов в «похожие» рассматривается
MIN_ALIKE = 0.3      # ниже этого слова не считаются похожими (одна общая частая связь меньше)
PIC_KINDS = ("p:", "q:", "s:", "u:")   # роды предметов картинки (sight.py) и звука (hearing.py)

def damp(degree: int) -> float:
    """Насколько приглушить слово с данным числом связей: частый сосед
    («это», «и») почти ничего не говорит о том, с кем встретился."""
    log = math.log(2.0 + degree)
    return log * log


class Structure:
    """Граф связей слов внутри фраз."""

    def __init__(self, lex) -> None:
        self.lex = lex
        self.fwd: Dict[int, Dict[int, int]] = {}      # раньше -> {позже: счёт}
        self.bwd: Dict[int, Dict[int, int]] = {}      # позже -> {раньше: счёт}
        self.deg: Dict[int, int] = {}                 # скольких разных слов касается слово
        self.heads: Dict[int, List[int]] = {}         # начало слова -> [слова]
        self.head_of: Dict[int, int] = {}             # слово -> его начало
        self.phrases = 0                                # сколько фраз научило связям
        self._cache: Dict[int, Dict[int, float]] = {}  # профили отдельных слов (до следующей фразы)
        self.seen: Dict[int, int] = {}                # в скольких фразах слово было
        self.tails: Dict[int, int] = {}               # в скольких фразах слово было последним
        self.pairs = 0

    # --- учёт ----------------------------------------------------------------

    def _bump(self, table: Dict[int, Dict[int, int]], a: int, b: int) -> None:
        row = table.get(a)
        if row is None:
            row = table[a] = {}
            self.deg[a] = self.deg.get(a, 0)
        if b not in row:
            self.deg[a] = self.deg.get(a, 0) + 1
        row[b] = row.get(b, 0) + 1

    def _head(self, item: int) -> None:
        """Запомнить начало слова (первый кусочек «^…»), если он есть."""
        if item in self.head_of:
            return
        self.head_of[item] = -1
        if not self.lex.name(item).startswith("w:"):
            return                      # у кусочка картинки нет начал — его семья оно само
        for gram in _head_grams(self.lex.name(item)):
            g = self.lex.id(gram)
            self.heads.setdefault(g, []).append(item)
            self.head_of[item] = g
            break

    def learn(self, ids: Iterable[int]) -> None:
        """Связи одной фразы: каждое слово — с GAP словами после него; кусочки
        картинки (роды PIC_KINDS) — со всеми словами фразы (картинка
        одновременна: подпись называет её целиком), друг с другом — нет."""
        words = [i for i in ids if self.lex.name(i).startswith("w:")]
        pics = [i for i in ids if self.lex.name(i)[:2] in PIC_KINDS]
        for i in words:
            self._head(i)
        for pos, a in enumerate(words):
            for b in words[pos + 1:pos + 1 + GAP]:
                if a == b:
                    continue
                self._bump(self.fwd, a, b)
                self._bump(self.bwd, b, a)
                self.pairs += 1
        for a in words:
            for b in pics:
                self._bump(self.fwd, a, b)
                self._bump(self.bwd, b, a)
                self.pairs += 1
        for item in set(words) | set(pics):
            self.seen[item] = self.seen.get(item, 0) + 1
        self.phrases += 1
        self._cache.clear()
        if words:
            self.tails[words[-1]] = self.tails.get(words[-1], 0) + 1

    # --- профили и похожесть ---------------------------------------------------

    def family(self, item: int) -> Set[int]:
        """Слово и его формы (общее начало); у слова без начала — только оно само."""
        if item not in self.head_of:
            self._head(item)           # слово из вопроса ещё не встречалось во фразах
        g = self.head_of.get(item, -1)
        if g < 0:
            return {item}
        kin = self.heads.get(g, ())
        return set(kin) if len(kin) <= FAMILY_CAP else {item}

    def profile(self, items: Iterable[int]) -> Dict[int, float]:
        """С чем бывает набор слов: {другое слово: вес}, обе стороны, с приглушением
        частых. Профиль одного слова кэшиется до следующей выученной фразы."""
        out: Dict[int, float] = {}
        for item in items:
            one = self._cache.get(item)
            if one is None:
                one = self._profile(item)
                self._cache[item] = one
            for other, w in one.items():
                out[other] = out.get(other, 0.0) + w
        return out

    def _profile(self, item: int) -> Dict[int, float]:
        """Профиль одного слова (обе стороны, с приглушением частых соседей)."""
        out: Dict[int, float] = {}
        for table in (self.fwd.get(item), self.bwd.get(item)):
            if not table:
                continue
            for other, count in table.items():
                out[other] = out.get(other, 0.0) + count / damp(self.deg.get(other, 0))
        return out

    @staticmethod
    def cosine(a: Dict[int, float], b: Dict[int, float]) -> float:
        """Косинус двух профилей (похожесть 0..1)."""
        if len(a) > len(b):
            a, b = b, a
        dot = sum(w * b[k] for k, w in a.items() if k in b)
        if dot <= 0.0:
            return 0.0
        na = math.sqrt(sum(w * w for w in a.values()))
        nb = math.sqrt(sum(w * w for w in b.values()))
        return dot / (na * nb) if na and nb else 0.0

    def alike(self, a_items: Iterable[int], b_items: Iterable[int]) -> float:
        """Похожесть двух наборов слов по общим связям."""
        return self.cosine(self.profile(a_items), self.profile(b_items))

    def familiar(self, known: Iterable[int]) -> float:
        """Доля слов, которые ум слышал во фразах (в любой форме)."""
        items = list(known)
        if not items:
            return 0.0
        heard = sum(1 for item in items if any(self.seen.get(k, 0) for k in self.family(item)))
        return heard / len(items)

    def neighbors(self, item: int, k: int = 8) -> List[Tuple[int, float]]:
        """Самые сильные связи слова: [(другое слово, вес)]."""
        prof = self.profile(self.family(item))
        return sorted(prof.items(), key=lambda kv: -kv[1])[:k]

    # --- вопросы ---------------------------------------------------------------

    def _expand(self, known: Iterable[int]) -> Tuple[Set[int], Set[int]]:
        """Известные слова и все их формы."""
        direct = set(known)
        wide = set(direct)
        for item in direct:
            wide |= self.family(item)
        return direct, wide

    def anchor(self, known: List[int], pos: Optional[Dict[int, int]]) -> Dict[int, float]:
        """Вес каждого известного слова вопроса: сильнее то, что стоит рядом с
        местом ответа. Место ответа ум узнаёт без вопросительных слов: это слово,
        которого он никогда не слышал во фразах («чем», «кто»). Нет такого слова
        или нет порядка слов — все весят поровну."""
        if not pos:
            return {k: 1.0 for k in known}
        slots = [pos[k] for k in known if pos[k] >= 0 and not any(self.seen.get(f, 0) for f in self.family(k))]
        if not slots:
            return {k: 1.0 for k in known}
        raw = {k: 1.0 / (1.0 + 0.5 * min(abs(pos[k] - s) for s in slots))
               if pos[k] >= 0 and self.lex.name(k).startswith("w:") else 1.0 for k in known}
        heard = [v for k, v in raw.items() if any(self.seen.get(f, 0) for f in self.family(k))]
        top = min(heard) if heard else 1.0
        return {k: min(1.0, v / top) for k, v in raw.items()}

    def ask(self, known: Iterable[int], exclude: Set[int], top: int = 3,
            pos: Optional[Dict[int, int]] = None) -> List[Tuple[int, float]]:
        """Что связано с названным: [(слово, вес)] по убыванию. Вес — сумма долей
        по всем известным словам (доля — из профиля семьи слова, с весом anchor
        и редкости по фразам: кусочек, бывший на каждой картинке, не голосует),
        умноженная на КВАДРАТ числа слов, которые его поддерживают: два слова
        вопроса, сходящиеся на одном кандидате, — два независимых свидетеля.
        Слово, которым фразы часто заканчиваются, весит больше (ответ обычно —
        новое в конце фразы); названные и exclude — не кандидаты."""
        direct, wide = self._expand(known)
        weight = self.anchor(list(direct), pos)
        shares: Dict[int, float] = {}
        support: Dict[int, int] = {}
        for item in direct:
            prof = self.profile(self.family(item))
            total = sum(prof.values())
            if not total:
                continue
            pull = weight.get(item, 1.0) * (0.5 + self.rarity(item))
            for other, w in prof.items():
                if other in wide or other in exclude:
                    continue
                shares[other] = shares.get(other, 0.0) + pull * w / total
                support[other] = support.get(other, 0) + 1
        scores = {c: v * support[c] * support[c] * (1.0 + self._tail(c)) for c, v in shares.items()}
        return sorted(scores.items(), key=lambda kv: -kv[1])[:top]

    def rarity(self, item: int) -> float:
        """Редкость предмета по фразам: 0 — был в каждой фразе (яркий угол каждой
        картинки, «это» в каждом определении), больше — чем реже встречался."""
        count = sum(self.seen.get(k, 0) for k in self.family(item))
        return max(0.0, math.log((self.phrases + 1.0) / (count + 1.0)))

    def _tail(self, item: int) -> float:
        """Доля фраз, в которых слово было последним (0 — никогда)."""
        seen = self.seen.get(item, 0)
        return self.tails.get(item, 0) / seen if seen else 0.0

    def _ring(self, items: Set[int]) -> List[int]:
        """Кандидаты в «похожие»: то, что связано со связями набора (два шага)."""
        seen: Dict[int, float] = {}
        for other, w in self.profile(items).items():
            for far, v in self.profile((other,)).items():
                seen[far] = seen.get(far, 0.0) + w * v
        return [i for i, _ in sorted(seen.items(), key=lambda kv: -kv[1])[:RING_CAP]]

    def analog(self, known: Iterable[int], exclude: Set[int], top: int = 3,
               pos: Optional[Dict[int, int]] = None) -> List[Tuple[int, float, int]]:
        """Перенос с похожего: s ~ X (общие связи), X — Y (связь), Y — p (связь
        с другим известным словом вопроса). Возврат [(Y, вес, X)] по убыванию.
        Вес = похожесть × опора обеих связей (насколько каждая сильна в своём профиле)."""
        direct, wide = self._expand(known)
        blocked = wide | exclude
        weight = self.anchor(list(direct), pos)
        scores: Dict[int, float] = {}
        via: Dict[int, int] = {}
        for s in direct:
            s_fam = self.family(s)
            s_prof = self.profile(s_fam)
            if not s_prof:
                continue
            near = self.profile(s_fam)
            for X in self._ring(s_fam):
                if X in blocked or X in near:
                    continue               # напрямую связанное — не аналогия, а связь (путь ask)
                sim = self.cosine(s_prof, self.profile(self.family(X)))
                if sim < MIN_ALIKE:
                    continue
                scores = self._transfer(X, sim, s, direct, blocked, weight, scores, via)
        ranked = sorted(scores.items(), key=lambda kv: -kv[1])[:top]
        return [(y, w, via[y]) for y, w in ranked]

    def _transfer(self, x: int, sim: float, s: int, direct: Set[int], blocked: Set[int],
                  weight: Dict[int, float], scores: Dict[int, float], via: Dict[int, int]) -> Dict[int, float]:
        """Голоса кандидатов Y от одного похожего X: Y связано с X и с известным p."""
        x_prof = self.profile(self.family(x))
        x_top = max(x_prof.values())
        for p in direct:
            if p == s:
                continue
            p_prof = self.profile(self.family(p))
            p_top = max(p_prof.values()) if p_prof else 0.0
            if not p_top:
                continue
            for y, cx in x_prof.items():
                if y in blocked:
                    continue
                cp = p_prof.get(y)
                if not cp:
                    continue
                vote = sim * weight.get(p, 1.0) * math.sqrt((cx / x_top) * (cp / p_top))
                scores[y] = scores.get(y, 0.0) + vote
                via.setdefault(y, x)
        return scores

    # --- диск ------------------------------------------------------------------

    def to_lines(self) -> List[str]:
        """Состояние строками: по строке на слово — «слово позже:счёт …» (обратные связи восстанавливаются)."""
        lines = []
        for a, row in sorted(self.fwd.items()):
            lines.append("{} {}:{}".format(a, self.seen.get(a, 0), self.tails.get(a, 0))
                         + "".join(" {}:{}".format(b, c) for b, c in sorted(row.items())))
        seen_only = [i for i in self.seen if i not in self.fwd and self.seen[i]]
        for item in seen_only:
            lines.append("{} {}:{}".format(item, self.seen[item], self.tails.get(item, 0)))
        return lines + ["phrases {}".format(self.phrases)]

    def load_lines(self, lines: Iterable[str]) -> None:
        """Восстановить связи с диска."""
        self.fwd, self.bwd, self.deg, self.heads, self.head_of = {}, {}, {}, {}, {}
        self.seen, self.tails = {}, {}
        self._cache.clear()
        self.pairs = 0
        for line in lines:
            parts = line.split()
            if len(parts) < 2:
                continue
            if parts[0] == "phrases":
                self.phrases = int(parts[1])
                continue
            a = int(parts[0])
            self.seen[a], self.tails[a] = (int(x) for x in parts[1].split(":"))
            for token in parts[2:]:
                b, count = token.split(":")
                count = int(count)
                self.fwd.setdefault(a, {})[int(b)] = count
                self.bwd.setdefault(int(b), {})[a] = count
                self.pairs += count
        for item in set(list(self.fwd) + list(self.bwd) + list(self.seen)):
            self.deg[item] = len(self.fwd.get(item, ())) + len(self.bwd.get(item, ()))
            self._head(item)


def _head_grams(name: str) -> List[str]:
    """Начало слова — кусочек вида «g:^abc» (первые 3–4 знака с границей)."""
    from . import text
    body = name[2:]
    grams = text.grams(name)
    heads = [g for g in grams if g.startswith("g:^") and not g.endswith("$")]
    if not heads and "^" + body + "$" in [g[2:] for g in grams]:
        heads = ["g:" + "^" + body + "$"]
    return heads[:1]
