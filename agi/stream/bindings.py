# -*- coding: utf-8 -*-
"""Связи: быстрая память «какие слова сказаны вместе» — знание из одного услышанного предложения.

ДО (сессия 302, живая проба программы 0.502.0): «мой котика зовут барсик» программа
слышала и запоминала, а на «как зовут моего кота?» отвечала «нечего ответить».
Эпизоды (episodes.py) помнят предложение ЦЕЛИКОМ и ищут по слову или основе, рамки
(frames.py) рождаются лишь из предложений одной длины, а рукописные ветви фактов
знают свои формы речи («X живут в Y») — формы «зовут» среди них нет. Услышанное
не связывалось со смыслом: главная причина, по которой программа не AGI.

ТЕПЕРЬ каждое услышанное утверждение (человека, файл, книга, короткий ответ
программы) разбирается на значимые слова (bindkeys), и каждая пара значимых слов,
стоящих недалеко друг от друга, запоминается с КОНТЕКСТОМ — остальными значимыми
словами того же предложения. Ни одно имя отношения не вписано руками: «зовут»,
«живут», «написал», «—» — просто слова контекста, выученные из опыта.

Вопрос (с вопросным словом — «да/нет» память не разбирает) — тоже набор значимых
слов. Пара отвечает, когда один её член есть в
вопросе, а другого в вопросе НЕТ (по ключу и по общей основе), а её контекст
пересекается с вопросом. Голоса складываются по слову ответа; побеждает слово,
набравшее не меньше MIN_SCORE и в MARGIN раз больше второго, иначе память честно
молчит. Предложение, из которого взят ответ, стоит в причине ответа.

ДВА ПРАВИЛА, ВЫУЧЕННЫЕ ИЗ ОПЫТА (без ключевых слов):
- КЛАСС ОТВЕТА: если сразу за вопросом человек СКАЗАЛ утверждение о том же
  (так отвечают на «не знаю»), слова, которых в вопросе не было, запоминаются как
  ответы на вопросные слова этого вопроса и при таком же вопросе получают
  приоритет; новое научение вдвое ослабляет прежнее (поправка побеждает).
- ТЕМА ВОПРОСА: значимые слова вопроса, кроме слова при вопросном слове, должны
  быть в предложении-источнике («как зовут КОТА» не отвечают предложением о собаке).
- СЛОВО ВОПРОСА: вопросное слово («как», «где», «кто») спрашивает о соседнем
  значимом слове; ответ в услышанном предложении чаще всего стоит рядом с ним
  («как ЗОВУТ кота» -> «зовут БАРСИК»), такая пара получает приоритет.
- СЛУЖЕБНЫЕ И КОРОТКИЕ СЛОВА: вес совпадения зависит от того, как часто слово
  встречается (bindkeys.Functions — выучено счётом, не списком); служебное слово
  ответом почти не бывает, короткое («мой», «его») весит меньше длинного.

Вход — слова предложения или вопроса; выход — Found (ответ, предложение, счёт) или None.
Кирпичики: Bindings.hear (слова + вопрос ли -> сколько пар родилось), Bindings.ask
(слова вопроса -> Found или None), Bindings.forget_question (отменить ожидание научения),
Bindings.line (строка «статуса»), Pair (пара ключей: счёт, контекст, формы слов,
предложение). Строки файла — bindrows.py (rows_of, load_rows), сжатие — bindstore.py.
"""
from __future__ import annotations

import threading
from typing import Dict, FrozenSet, List, Optional, Sequence, Tuple

from .bindkeys import FUNCTION_WEIGHT, MIN_LEN, Functions, content_of, is_word, key, novel

MAX_PAIRS = 250_000     # потолок памяти пар; сверх — редчайшие забываются
PRUNE_EVERY = 25_000    # каждые столько рождений пар — проверка потолка
KEEP_SHARE = 0.8        # после проверки остаётся эта доля потолка
MAX_CONTENT = 24        # значимых слов одного предложения (длиннее — первые)
WINDOW = 6              # пара — значимые слова не дальше друг от друга (по счёту значимых)
CTX_CAP, CTX_CUT = 12, 8   # контекст пары: сверх CTX_CAP ключей остаётся CTX_CUT частых
FORMS_CAP = 6           # сколько форм слова помнит каждый член пары
QUOTE_MAX = 14          # слов предложения в памяти пары (для причины ответа)
MIN_SCORE = 1.0         # ниже — память молчит
MARGIN = 1.6            # победитель обязан набрать во столько раз больше второго
CTX_WEIGHT, CTX_CAP_SCORE = 0.5, 1.5    # за каждое слово контекста, есть и в вопросе
COUNT_WEIGHT, COUNT_CAP = 0.05, 10      # опора: сколько раз пару слышали
EXTRA_WEIGHT, EXTRA_CAP = 0.25, 1.0     # за каждую дополнительную пару за тот же ответ
CLASS_WEIGHT = 3.0      # приоритет слова, которому человек научил на такой вопрос
SOFT_MARGIN = 1.0       # преимущество по структуре (соседство со словом вопроса) или научению решает без запаса
CLASS_DECAY = 0.5       # новое научение гасит прежнее
CLASS_CAP = 64          # сколько ответов помнит одно вопросное слово
FOCUS_WEIGHT = 1.0      # ответ соседствует в предложении со словом, к которому относится вопросное слово
SPAN_MAX = 3             # ответ — не длиннее стольких значимых слов подряд
SHORT_LEN, SHORT_PRIOR = 3, 0.5   # ответ коротким словом (местоимение, «нет») весит вдвое меньше
SURE_SCORE, SURE_MARGIN = 2.5, 3.0      # когда ответ «уверен»


class Pair:
    """Пара ключей, сказанных вместе: счёт, контекст, формы слов, последнее предложение."""

    __slots__ = ("a", "b", "count", "serial", "ctx", "forms", "quote", "close")

    def __init__(self, a: str, b: str) -> None:
        self.a, self.b = a, b
        self.count = 0
        self.serial = 0
        self.close = False   # слышано в живом разговоре — не вытесняется чтением корпусов
        self.ctx: Dict[str, int] = {}
        self.forms: Dict[str, Dict[str, int]] = {}
        self.quote: Tuple[str, ...] = ()

    def surface(self, one: str) -> Optional[str]:
        """Самая частая форма слова с ключом one, как она звучала («коты»)."""
        forms = self.forms.get(one)
        if not forms:
            return None
        return max(forms, key=forms.get)


class Found:
    """Ответ памяти связей: слово (с предлогом), предложение-источник, счёт победителя и второго."""

    __slots__ = ("answer", "quote", "score", "second", "inferred")

    def __init__(self, answer: str, quote: Sequence[str], score: float, second: float) -> None:
        self.answer = answer
        self.quote = quote
        self.score = score
        self.second = second
        self.inferred = None   # (сосед, признак, предложение с общим признаком) — вывод по схеме

    def text(self) -> str:
        """Текст ответа."""
        if self.inferred is not None:
            return "вероятно, {}.".format(self.answer)
        return self.answer + "."

    def reason(self) -> str:
        """Причина ответа: откуда взято знание."""
        if self.inferred is not None:
            mate, _, shared = self.inferred
            return ("по общему признаку с «{}»: «{}» и «{}» (вывод по схеме, не факт)".format(
                mate, " ".join(shared), " ".join(self.quote)))
        return "по связи слов из услышанного: «{}»".format(" ".join(self.quote))

    def confidence(self) -> str:
        """Уверенность: вывод по схеме — всегда «скорее уверен»; точной паре — по счёту."""
        if self.inferred is not None:
            return "скорее уверен"
        if self.score >= SURE_SCORE and self.score >= SURE_MARGIN * self.second:
            return "уверен"
        return "скорее уверен"


class Bindings:
    """Память «слова, сказанные вместе» с вопросами, научением и файлом."""

    def __init__(self) -> None:
        self._pairs: Dict[Tuple[str, str], Pair] = {}
        self._by_stem: Dict[str, List[Tuple[str, str]]] = {}
        self._lock = threading.Lock()
        self.functions = Functions()
        self.skip: FrozenSet[str] = frozenset()    # вопросные слова — не знание
        self.serial = 0            # номер последнего услышанного утверждения
        self.heard = 0             # утверждений услышано
        self.born = 0              # пар рождено за жизнь
        self.taught = 0            # сколько раз вопрос был «обучен» утверждением человека
        self.asked = 0             # вопросов задано памяти
        self.answered = 0          # вопросов, на которые память ответила
        self.touched = 0           # любых изменений (фасад решает по нему, писать ли файл)
        self.could: Dict[str, int] = {}   # вид рукописной ветви -> сколько раз связи могли ответить вместо неё (этап 520)
        self._awaiting: Optional[Tuple[FrozenSet[str], Tuple[str, ...]]] = None
        self._klass: Dict[str, Dict[str, float]] = {}
        self._prune_at = PRUNE_EVERY

    def __len__(self) -> int:
        return len(self._pairs)

    def line(self) -> str:
        """Строка «статуса»: размер памяти и доля отвеченных вопросов."""
        line = "связей: {} пар из {} предложений; вопросов {}, отвечено {}".format(
            len(self._pairs), self.heard, self.asked, self.answered)
        if self.could:
            line += "; могли ответить вместо ветвей: " + ", ".join(
                "{} {}".format(kind, met) for kind, met in sorted(self.could.items(), key=lambda kv: -kv[1]))
        return line

    # --- слышать -----------------------------------------------------------

    def hear(self, words: Sequence[str], asked: bool = False, close: bool = False) -> int:
        """Услышать предложение: утверждение -> новые пары (сколько родилось); вопрос -> ждёт научения.

        close — предложение из живого разговора (не фоновое чтение корпуса):
        его пары помечаются как близкие и при переполнении памяти не вытесняются
        частыми парами Википедии — личный факт, услышанный один раз, дороже.
        """
        with self._lock:
            return self._hear(words, asked, close)

    def _hear(self, words: Sequence[str], asked: bool, close: bool) -> int:
        content = content_of(words, self.skip)
        keys = [key(word) for word in content]
        self.functions.hear(keys)
        self.touched += 1
        if asked:
            self._awaiting = (frozenset(keys), tuple(w for w in words if w in self.skip))
            return 0
        self.serial += 1
        self.heard += 1
        self._teach(keys, content)
        self._awaiting = None
        return self._bind(content[:MAX_CONTENT], words, close)

    def forget_question(self) -> None:
        """Отменить ожидание научения (файл или книга не отвечают на вопрос человека)."""
        self._awaiting = None

    def _teach(self, keys: List[str], content: List[str]) -> None:
        """Утверждение сразу после вопроса о том же: новые длинные слова — ответы на вопросные слова вопроса."""
        waiting = self._awaiting
        if waiting is None:
            return
        asked_keys, qwords = waiting
        fresh = set(keys)
        if not (asked_keys & fresh):
            return
        novel_keys = {key(word) for word in content
                      if len(word) > SHORT_LEN and key(word) not in asked_keys}
        for word in qwords:
            bucket = self._klass.setdefault(word, {})
            for old in bucket:
                bucket[old] *= CLASS_DECAY
            for one in novel_keys:
                bucket[one] = bucket.get(one, 0.0) + 1.0
            if len(bucket) > CLASS_CAP:
                for worst in sorted(bucket, key=bucket.get)[:len(bucket) - CLASS_CAP]:
                    del bucket[worst]
        self.taught += 1

    def _bind(self, content: List[str], words: Sequence[str], close: bool = False) -> int:
        """Пары значимых слов внутри окна: -> сколько новых пар родилось."""
        keys = [key(word) for word in content]
        whole = set(keys)
        born = 0
        for i, one in enumerate(keys):
            for j in range(i + 1, min(len(keys), i + WINDOW)):
                born += self._add(one, keys[j], whole, content, words, close)
        if born and self.born >= self._prune_at:
            self._prune_at = self.born + PRUNE_EVERY
            self._prune()
        return born

    def _add(self, a: str, b: str, whole: set, content: List[str], words: Sequence[str],
             close: bool = False) -> int:
        """Запомнить пару (a, b) с контекстом и формами слов; -> 1, если пара новая."""
        if a == b:
            return 0
        if a > b:
            a, b = b, a
        pk = (a, b)
        pair = self._pairs.get(pk)
        born = 0
        if pair is None:
            pair = self._pairs[pk] = Pair(a, b)
            self._by_stem.setdefault(a, []).append(pk)
            self._by_stem.setdefault(b, []).append(pk)
            self.born += 1
            born = 1
        pair.count += 1
        pair.serial = self.serial
        if close:
            pair.close = True
        ctx = pair.ctx
        for one in whole:
            if one != a and one != b:
                ctx[one] = ctx.get(one, 0) + 1
        if len(ctx) > CTX_CAP:
            pair.ctx = dict(sorted(ctx.items(), key=lambda kv: -kv[1])[:CTX_CUT])
        for word in content:
            one = key(word)
            if one == a or one == b:
                forms = pair.forms.setdefault(one, {})
                forms[word] = forms.get(word, 0) + 1
                if len(forms) > FORMS_CAP:
                    for worst in sorted(forms, key=forms.get)[:len(forms) - FORMS_CAP // 2]:
                        del forms[worst]
        pair.quote = tuple(words[:QUOTE_MAX])
        return born

    def _prune(self) -> None:
        """Сверх потолка: забыть редчайшие и старейшие пары, индекс собрать заново."""
        if len(self._pairs) <= MAX_PAIRS:
            return
        ranked = sorted(self._pairs.values(), key=lambda p: (not p.close, -p.count, -p.serial))
        for pair in ranked[int(MAX_PAIRS * KEEP_SHARE):]:
            del self._pairs[(pair.a, pair.b)]
        self._by_stem = {}
        for pk in self._pairs:
            self._by_stem.setdefault(pk[0], []).append(pk)
            self._by_stem.setdefault(pk[1], []).append(pk)

    # --- спрашивать ---------------------------------------------------------

    def ask(self, words: Sequence[str], probe: bool = False) -> Optional[Found]:
        """Вопрос словами -> Found или None (опыта нет, всё уже в вопросе или соперники равны).

        Точного ответа нет — пробует вывод по общему признаку (bindschema.analogy,
        этап 520). probe — вопрос-измерение («могли бы связи ответить вместо
        рукописной ветви?»): счётчики вопросов не трогает.
        """
        with self._lock:
            found = self._ask(words)
            if found is None:
                found = self._infer(words)
            if not probe:
                self.asked += 1
                self.answered += int(found is not None)
            return found

    def _infer(self, words: Sequence[str]) -> Optional[Found]:
        """Вывод по общему признаку: тот же разбор вопроса, что и в _ask."""
        from .bindschema import analogy   # импорт здесь: схема — над памятью, не под ней

        content = content_of(words, self.skip)
        qset = set(key(word) for word in content)
        if not qset:
            return None
        focus = self._focus(words)
        topic = qset - {focus} if focus is not None else qset
        return analogy(self, words, qset, topic or ({focus} if focus else set()), focus, content)

    def _ask(self, words: Sequence[str]) -> Optional[Found]:
        content = content_of(words, self.skip)
        qset = set(key(word) for word in content)
        if not qset:
            return None
        qwords = tuple(w for w in words if w in self.skip)
        if not qwords:
            return None   # вопрос «да/нет» («ворона откладывает яйца?») — нет слова, о котором спрашивают
        focus = self._focus(words)
        topic = qset - {focus} if focus is not None else qset
        plain = not topic   # вопросное слово при самом предмете («кто такие дельфины?») —
        best: Dict[tuple, Tuple[float, Pair, Tuple[str, ...], bool]] = {}   # точный ответ лишь из простого «X — Y»
        extra: Dict[tuple, int] = {}
        seen = set()
        for one in qset:
            for pk in self._by_stem.get(one, ()):
                if pk in seen:
                    continue
                seen.add(pk)
                self._vote(pk, qset, topic, content, qwords, focus, plain, best, extra)
        if not best:
            return None
        ranked = sorted(((score, answer, pair, span, near) for answer, (score, pair, span, near) in best.items()),
                        key=lambda item: -item[0])
        top = ranked[0][0] + min(EXTRA_CAP, EXTRA_WEIGHT * extra.get(ranked[0][1], 0))
        second, second_taught = 0.0, False
        if len(ranked) > 1:
            second = ranked[1][0] + min(EXTRA_CAP, EXTRA_WEIGHT * extra.get(ranked[1][1], 0))
            second_taught = any(self._classed(one, qwords) for one in ranked[1][1]) or ranked[1][4]
        top_taught = any(self._classed(one, qwords) for one in ranked[0][1]) or ranked[0][4]
        margin = MARGIN if top_taught == second_taught else SOFT_MARGIN
        if ranked[0][0] < MIN_SCORE or top < MIN_SCORE or top < margin * second:
            return None   # лучшая пара группы обязана набрать минимум сама — бонус пар её не спасает
        return Found(self._text(ranked[0][2], ranked[0][3]), ranked[0][2].quote, top, second)

    def _focus(self, words: Sequence[str]) -> Optional[str]:
        """Ключ значимого слова вопроса, ближайшего к вопросному слову («как ЗОВУТ кота» -> «зов»).

        Вопросное слово спрашивает о соседнем: в услышанном предложении ответ
        чаще всего стоит рядом именно с этим словом. Вопросного слова нет — фокуса нет.
        """
        asked_at = [at for at, word in enumerate(words) if word in self.skip]
        best = None
        for at, word in enumerate(words):
            if is_word(word) and word not in self.skip:
                for one in asked_at:
                    if best is None or abs(at - one) < best[0]:
                        best = (abs(at - one), key(word))
        return None if best is None else best[1]

    def _vote(self, pk: Tuple[str, str], qset: set, topic: set, content: List[str],
              qwords: Tuple[str, ...], focus: Optional[str], plain: bool,
              best: Dict[tuple, Tuple[float, Pair, Tuple[str, ...], bool]], extra: Dict[tuple, int]) -> None:
        """Один голос: пара с одним членом из вопроса голосует своей новой частью предложения."""
        pair = self._pairs[pk]
        if plain and not self._simple(pair, None, content):
            return             # «кто такие X?» — точный ответ лишь из «X это Y», не из свойства X
        matched = [one for one in (pair.a, pair.b) if one in qset]
        if len(matched) != 1:
            return             # оба члена в вопросе — нового знания нет
        answer = pair.b if matched[0] == pair.a else pair.a
        surface = pair.surface(answer)
        if surface is None or not novel(surface, content):
            return             # в вопросе уже есть сходное слово
        if focus is not None and not self._simple(pair, focus, content):
            return             # слова вопроса в предложении нет — годится лишь простое «X — Y»
        span = self._span(pair, answer, content)
        near = (focus is not None and matched[0] == focus
                and self._near(pair.quote, focus, span[2], span[3]))
        score = self._score(pair, matched[0], answer, span, qset, topic, qwords, focus, near)
        hit = best.get(span[0])
        if hit is None or score > hit[0]:
            if hit is not None:
                extra[span[0]] = extra.get(span[0], 0) + 1
            best[span[0]] = (score, pair, span[1], near)
        else:
            extra[span[0]] = extra.get(span[0], 0) + 1

    def _simple(self, pair: Pair, focus: str, asked: List[str]) -> bool:
        """Слова вопроса нет в предложении-источнике: предложение годится, лишь если новое
        в нём ровно одно слово («небо голубое» о «какого цвета небо?»); «мой котика зовут
        барсик» о «где живёт барсик?» говорит о другом (три новых слова) и не отвечает."""
        keys = {key(word) for word in pair.quote if is_word(word) and word not in self.skip}
        if focus is not None and focus in keys:
            return True
        fresh = 0
        for word in pair.quote:
            if (is_word(word) and word not in self.skip and novel(word, asked)
                    and not self.functions.is_function(key(word))):
                fresh += 1
        return fresh == 1

    def _span(self, pair: Pair, answer: str, asked: List[str]) -> Tuple[Tuple[str, ...], Tuple[str, ...], int, int]:
        """Новая часть предложения с ответом: слова ВПЛОБНУЮ друг к другу, которых нет в вопросе
        («длина стола ДВА МЕТРА» -> «два метра»), не длиннее SPAN_MAX, вместе с прилепленным
        слева коротким предлогом («в океане»). -> (ключи, слова, начало, конец) в предложении."""
        quote = pair.quote

        def fresh(word: str) -> bool:
            return (is_word(word) and word not in self.skip and novel(word, asked)
                    and not self.functions.is_function(key(word)))   # служебное слово — не часть ответа

        at = 0
        while at < len(quote) and not (is_word(quote[at]) and key(quote[at]) == answer):
            at += 1
        start = end = at
        while end + 1 < len(quote) and end - start + 1 < SPAN_MAX and fresh(quote[end + 1]):
            end += 1
        while start > 0 and end - start + 1 < SPAN_MAX and fresh(quote[start - 1]):
            start -= 1
        while start > 0 and len(quote[start - 1]) < MIN_LEN and quote[start - 1].isalnum():
            start -= 1        # предлог ответа («в океане») — часть ответа
        words = tuple(word for word in quote[start:end + 1] if is_word(word))
        return tuple(key(word) for word in words), words, start, end

    def _near(self, quote: Sequence[str], focus: str, start: int, end: int) -> bool:
        """Стоит ли слово вопроса ВПЛОБНУЮ к ответу (с предлогом): «живут | в океане» — да,
        «океане и | едят» — нет («и» ответу не принадлежит)."""
        for at, word in enumerate(quote):
            if is_word(word) and key(word) == focus and (at == start - 1 or at == end + 1):
                return True
        return False

    def _score(self, pair: Pair, matched: str, answer: str, span: Tuple[Tuple[str, ...], Tuple[str, ...]],
               qset: set, topic: set, qwords: Tuple[str, ...], focus: Optional[str], near: bool) -> float:
        """Счёт голоса = (совпадение + контекст + опора + соседство со словом вопроса) x тема
        x вес слова-ответа + научение. Тема (0,5..1): доля значимых слов вопроса,
        кроме слова при вопросном слове, которые есть в предложении-источнике —
        «как зовут КОТА» не должно отвечать предложением о собаке."""
        weight = self.functions
        base = weight.weight(matched)
        ctx = 0.0
        for one in pair.ctx:
            if one in qset:
                ctx += CTX_WEIGHT * weight.weight(one)
        base += min(CTX_CAP_SCORE, ctx)
        base += COUNT_WEIGHT * min(pair.count, COUNT_CAP)
        if near:
            base += FOCUS_WEIGHT
        taught = any(self._classed(one, qwords) for one in span[0])
        if not taught:         # наученный человеком ответ о том, о чём спросили, по построению
            base *= self._theme(pair, topic)
            if base <= 0.0:
                return 0.0    # предложение не о том, о чём спросили
        if weight.is_function(answer):
            base *= FUNCTION_WEIGHT
        elif len(span[0]) == 1 and len(span[1][0]) <= SHORT_LEN:
            base *= SHORT_PRIOR
        if taught:
            base += CLASS_WEIGHT
        return base

    def _theme(self, pair: Pair, topic: set) -> float:
        """Доля темы вопроса в предложении-источнике (0,5 — пустая, 1 — вся); темы нет — 1."""
        if not topic:
            return 1.0
        keys = set(key(word) for word in pair.quote if is_word(word) and word not in self.skip)
        met = len(topic & keys)
        if not met:
            return 0.0          # предложение не о том, о чём спросили: голос не считается
        return 0.5 + 0.5 * met / len(topic)

    def _classed(self, answer: str, qwords: Tuple[str, ...]) -> bool:
        """Научил ли человек этому слову на вопрос с теми же вопросными словами."""
        for word in qwords:
            if self._klass.get(word, {}).get(answer, 0.0) > 0.0:
                return True
        return False

    def _text(self, pair: Pair, span: Tuple[str, ...]) -> str:
        """Ответ текстом: слова новой части подряд и прилепленный к первому короткий предлог («в океане»)."""
        quote = pair.quote
        lead: List[str] = []
        at = len(quote) - 1
        while at > 0 and quote[at] != span[0]:
            at -= 1
        while at > 0 and len(quote[at - 1]) < MIN_LEN and quote[at - 1].isalnum():
            at -= 1
            lead.append(quote[at])
        return " ".join(lead[::-1] + list(span))
