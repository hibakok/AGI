# -*- coding: utf-8 -*-
"""Ум: услышать -> предсказать -> сверить -> выучить -> ответить -> повторить во сне.

Ум не содержит ни одного рукописного знания. Всё, что он знает, взято из
потока опыта — фраз человека, ответов учителя, файлов. Каждая фраза
превращается в предметы (text.tokens), каждый предмет ум сначала предсказывает,
потом слышит и учится; законченная фраза целиком ложится в эпизодическую
память (episodes), а соседи по потоку двигают смысл слов (meaning).

Предсказывают два взгляда: счёт «контекст -> что дальше» (associate.py) и
обучаемые векторы предметов (embed.py), которые переносят опыт на похожие
слова и контексты. Какой взгляд весит больше, решает состязание на потоке
(mixer.py) — из опыта, не из правила.

Ответ ум ищет только в собственном опыте: вспоминает эпизоды по части
содержания и возвращает либо ответ, который уже давал на такой вопрос, либо
редкий предмет из похожего эпизода, либо само предложение, либо самое
вероятное следующее слово — сначала уверенным счётом, затем смесью счёта и
векторов. Когда опыта нет — честно «не знаю».

Кирпичики: hear(text, role) -> среднее удивление в битах; answer(text) ->
(ответ, уверенность, причина); rehearse(budget) -> число повторённых эпизодов;
status() -> словарь мер; save()/load() -> диск (store.py).
"""
from __future__ import annotations

import math
import random
import time
from typing import Dict, List, Tuple

from . import store, text
from .associate import Associator
from .embed import Embedder
from .episodes import Episodes
from .lexicon import Lexicon
from .meaning import Meaning
from .mixer import Mixer, merge

USER = "пользователь"
AGENT = "агни"
FILE = "файл"
HISTORY_CAP = 8
WORDS_CAP = 4
MIN_COVERAGE = 0.5      # ниже этой доли запроса эпизод не считается вспомненным
MIN_LEAD = 1.5           # редкий предмет должен вести у второго с таким запасом
MIN_ITEM = 0.4           # и весить не меньше этого
MIN_NEXT = 0.35          # порог вероятности для ответа «следующее слово»
MIN_SURE = 0.67          # и порог надёжности длинного контекста (он встречался не один раз)
CONTEST_EVERY = 8        # состязание взглядов — каждые столько услышанных слов
MEANING_MIN_STEP = 64    # векторы говорят в ответе только после стольких шагов учёбы


class Mind:
    """Обучаемый ум: память и цикл восприятия."""

    def __init__(self, folder=None, order: int = 3) -> None:
        self.lex = Lexicon()
        self.assoc = Associator(order)
        self.episodes = Episodes()
        self.meaning = Meaning(self.lex)
        self.embed = Embedder(self.lex)
        self.mixer = Mixer()
        self.history: List[int] = []
        self.words: List[int] = []
        self.pending: List[int] = []
        self.pending_text: List[str] = []
        self.pending_bits: List[float] = []
        self.last_row = -1
        self.last_role = ""
        self.surprise = None       # скользящее среднее удивления, бит на предмет
        self.tokens = 0
        self.phrases = 0
        self.rehearsed = 0
        self.hits = 0
        self.word_steps = 0        # сколько слов услышано (таймер состязаний)
        self.folder = folder
        self.dirty = False
        self.since_save = 0

    # --- слух -------------------------------------------------------------

    def _soft(self, previous: int) -> List[int]:
        """Кусочки предыдущего слова — мягкий контекст."""
        name = self.lex.name(previous)
        if not name.startswith("w:"):
            return []
        return [self.lex.id(g) for g in text.grams(name)]

    def _push(self, item: int, kind: str) -> None:
        self.history.append(item)
        del self.history[:-HISTORY_CAP]
        if kind == "w":
            self.words.append(item)
            del self.words[:-WORDS_CAP]

    def _is_word(self, item: int) -> bool:
        return self.lex.name(item).startswith("w:")

    def _esoft(self, soft: List[int], history: List[int]) -> List[int]:
        """Кусочки для векторов: только если прямо перед нами стоит слово."""
        return soft if history and self._is_word(history[-1]) else []

    def _study(self, history: List[int], number: int, soft: List[int]) -> None:
        """Выучить «после history шёл number» счётом и векторами."""
        self.assoc.learn(history, number, soft)
        self.embed.learn(history, number, self._esoft(soft, history))

    def _contest(self, target: int, soft: List[int]) -> None:
        """Состязание взглядов: кто назвал настоящим лучший продолжатель."""
        history = self.history
        counted = self.assoc.predict(history, soft, 1)
        h = self.embed.context(history, self._esoft(soft, history))
        vectors = self.embed.top_h(h, 1)
        self.mixer.judge(target, counted[0][0] if counted else None, vectors[0][0] if vectors else None)

    def hear(self, text_in: str, role: str = USER) -> float:
        """Услышать фразу. Каждый предмет предсказывается до прослушивания,
        сверяется и выучивается; возвращает среднее удивление фразы в битах."""
        if not text_in or not text_in.strip():
            return 0.0
        heard = []
        for item, kind in text.tokens(text_in):
            number = self.lex.id(item)
            soft = self._soft(self.words[-1]) if self.words else []
            p = self.assoc.probability(self.history, number, soft, len(self.lex))
            bits = -math.log2(p if p > 1e-12 else 1e-12)
            heard.append(bits)
            self.pending_bits.append(bits)
            if kind == "w":
                self.word_steps += 1
                if self.word_steps % CONTEST_EVERY == 0:
                    self._contest(number, soft)
            self._study(self.history, number, soft)
            if self.words:
                self.meaning.observe(self.words[-1], number)
                if len(self.words) > 1:
                    self.meaning.observe(self.words[-2], number)
            self._push(number, kind)
            self.pending.append(number)
            self.pending_text.append(item)
            self.tokens += 1
            if kind == "e":
                self._close(role)
        if self.pending:
            self._close(role)
        mean = sum(heard) / len(heard) if heard else 0.0
        self.surprise = mean if self.surprise is None else 0.98 * self.surprise + 0.02 * mean
        self.dirty = True
        self.since_save += 1
        return mean

    def _mean_bits(self) -> float:
        return sum(self.pending_bits) / len(self.pending_bits) if self.pending_bits else 0.0

    def _close(self, role: str) -> None:
        """Фраза закончилась: записать эпизод и связать с предыдущей репликой."""
        if not self.pending:
            return
        ids = tuple(self.pending)
        indexed = set(ids)
        for number in ids:
            name = self.lex.name(number)
            if name.startswith("w:"):
                for g in text.grams(name):
                    indexed.add(self.lex.id(g))
        link = -1
        row = len(self.episodes.rows)
        if role != USER and self.last_role == USER and self.last_row >= 0:
            link = self.last_row
            self.episodes.rows[link][3] = row
        self.episodes.add(ids, role, text.join(self.pending_text), link, self._mean_bits(), tuple(indexed))
        self.last_row = row
        self.last_role = role
        self.phrases += 1
        self.pending, self.pending_text, self.pending_bits = [], [], []

    # --- ответ ------------------------------------------------------------

    def _cue(self, text_in: str) -> List[int]:
        """Предметы запроса: слова и их кусочки."""
        cue = []
        for item, kind in text.tokens(text_in):
            if kind != "w":
                continue
            cue.append(self.lex.id(item))
            for g in text.grams(item):
                cue.append(self.lex.id(g))
        return cue

    def answer(self, text_in: str) -> Tuple[str, float, str]:
        """Ответ из собственного опыта: (текст, уверенность 0..1, причина)."""
        if not self.tokens:
            return ("", 0.0, "нет опыта")
        cue = set(self._cue(text_in))
        ranked = [(cov, row) for cov, row in self.episodes.recall(cue) if cov >= MIN_COVERAGE]
        if ranked:
            found = self._from_episodes(ranked, cue, text.join([item for item, _ in text.tokens(text_in)]))
            if found:
                return found
        asked = [self.lex.id(item) for item, _ in text.tokens(text_in)]
        last = [i for i in asked if self._is_word(i)]
        soft = self._soft(last[-1]) if last else []
        return self._by_order(self.history + asked, soft)

    def _by_order(self, ctx: List[int], soft: List[int]) -> Tuple[str, float, str]:
        """Ответ порядком слов: уверенный счёт, затем смесь счёта и векторов."""
        top = self.assoc.predict(ctx, soft, 1)
        if top and top[0][1] >= MIN_NEXT and self.assoc.sure >= MIN_SURE and not self.episodes.ender(top[0][0]):
            return (text.plain(self.lex.name(top[0][0])), top[0][1], "по предсказанию порядка слов")
        return self._by_meaning(ctx, soft)

    def _by_meaning(self, ctx: List[int], soft: List[int]) -> Tuple[str, float, str]:
        """Смесь счёта и векторов: лучшее слово-продолжатель, если хватает уверенности."""
        if self.embed.step < MEANING_MIN_STEP:
            return ("", 0.0, "не знаю")
        h = self.embed.context(ctx, self._esoft(soft, ctx))
        counted = [(i, p) for i, p in self.assoc.predict(ctx, soft, 10) if self._is_word(i)]
        mixed = merge(counted, self.embed.top_h(h, 10), self.mixer.share(), 10)
        if mixed and mixed[0][1] >= MIN_NEXT and not self.episodes.ender(mixed[0][0]):
            return (text.plain(self.lex.name(mixed[0][0])), mixed[0][1], "по смыслу слов")
        return ("", 0.0, "не знаю")

    def _from_episodes(self, ranked, cue, asked_text):
        """Ответ из вспомненных эпизодов: прежний ответ на такой вопрос, редкий
        предмет, который был вместе с названным, или сама похожая фраза."""
        for cov, row in ranked:
            record = self.episodes.rows[row]
            asked = any(self.lex.name(i) == "e:?" for i in record[0])
            if asked and record[1] == USER and record[3] >= 0:
                return (self.episodes.rows[record[3]][2], min(1.0, cov), "помню ответ на этот вопрос")
        related = self.episodes.related(self._alike(cue, [row for _, row in ranked]), MIN_COVERAGE, 2)
        if related:
            best = related[0]
            second = related[1][1] if len(related) > 1 else 0.0
            if best[1] >= MIN_ITEM and best[1] >= MIN_LEAD * second:
                return (text.plain(self.lex.name(best[0])), ranked[0][0] * 0.9, "это было вместе с названным")
        cov, row = ranked[0]
        record = self.episodes.rows[row]
        if cov >= 0.75 and record[2].lower() != asked_text.lower():
            return (record[2], cov * 0.7, "помню похожую фразу")
        return None

    def _alike(self, cue, rows):
        """Считать частью запроса и те слова эпизодов, что делят начало со словом
        запроса («дышат» для «дышит»): они не соперничают с настоящим ответом."""
        heads = {i for i in cue if self.lex.name(i).startswith("g:^") and len(self.lex.name(i)) == 6}
        extra = set(cue)
        for row in rows:
            for i in self.episodes.rows[row][0]:
                name = self.lex.name(i)
                if name.startswith("w:") and i not in extra:
                    if any(self.lex.id(g) in heads for g in text.grams(name) if len(g) == 6):
                        extra.add(i)
        return extra

    # --- сон --------------------------------------------------------------

    def rehearse(self, budget: float = 0.2) -> int:
        """Сон: перечитать самые удивившие эпизоды (учатся только векторы — счёт
        точен сам по себе, повтор лишь удвоил бы его) и проверить память —
        вспомнит ли ум спрятанный ответ, не подглядывая в сам эпизод.
        Возвращает число повторённых эпизодов."""
        end = time.monotonic() + budget
        rows = [r for r in range(self.episodes.start, len(self.episodes.rows))
                if len(self.episodes.rows[r][0]) >= 3]
        rows.sort(key=lambda r: -self.episodes.rows[r][4])
        done = 0
        for r in rows:
            if time.monotonic() > end:
                break
            ids = list(self.episodes.rows[r][0])
            for i, number in enumerate(ids):
                past = ids[:i]
                soft = self._soft(past[-1]) if past and self._is_word(past[-1]) else []
                self.embed.learn(past, number, self._esoft(soft, past))   # счёт точен сам по себе: повтор удвоил бы его
            self._self_test(r)
            done += 1
        self.rehearsed += done
        if done:
            self.dirty = True
        return done

    def _self_test(self, row: int) -> None:
        """Вопрос с ответом: вспомнится ли первый предмет ответа по вопросу без него?"""
        record = self.episodes.rows[row]
        if record[1] != USER or record[3] < 0:
            return
        reply = self.episodes.rows[record[3]][0]
        content = [i for i in reply if self.lex.name(i).startswith("w:")]
        if not content:
            return
        cue = set(i for i in record[0] if self.lex.name(i).startswith("w:"))
        cue |= set(self._cue(record[2].replace("?", "")))
        top = self.episodes.related(cue, 0.3, 3, skip=(row, record[3]))
        if any(i == content[0] for i, _ in top):
            self.hits += 1

    # --- меры и диск ------------------------------------------------------

    def status(self) -> Dict[str, object]:
        """Меры ума для «статуса»."""
        return {"предметов": len(self.lex), "фраз": self.phrases, "эпизодов": len(self.episodes),
                "удивление": None if self.surprise is None else round(self.surprise, 2),
                "повторено": self.rehearsed, "вспомнено": self.hits,
                "векторы": self.embed.step, "вес векторов": round(self.mixer.share()[1], 2),
                "точность счёта": self._rate(0), "точность векторов": self._rate(1)}

    def _rate(self, view: int) -> float:
        """Доля верных лучших догадок взгляда на состязаниях (0..1)."""
        return round(self.mixer.hits[view] / max(1, self.mixer.contests), 2)

    def save(self) -> None:
        """Записать ум на диск."""
        store.save(self, self.folder)
        self.dirty = False
        self.since_save = 0

    def load(self) -> None:
        """Прочитать ум с диска (нет диска или файлов — новорождённый ум)."""
        return store.load(self, self.folder)

    def near(self, word: str) -> List[Tuple[str, float]]:
        """Самые близкие по смыслу слова к данному (для осмотра ума): по выученным
        векторам, пока их мало — по прототипам смысла."""
        item = "w:" + word.lower()
        if not self.lex.has(item):
            return []
        number = self.lex.id(item)
        if self.embed.step >= MEANING_MIN_STEP and number in self.embed.out:
            found = self.embed.near(number)
        else:
            found = self.meaning.near(number)
        return [(text.plain(self.lex.name(i)), round(s, 2)) for i, s in found]
