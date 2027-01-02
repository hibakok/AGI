# -*- coding: utf-8 -*-
"""Ум: услышать -> предсказать -> сверить -> выучить -> ответить -> повторить во сне.

Ум не содержит ни одного рукописного знания. Всё, что он знает, взято из
потока опыта — фраз человека, ответов учителя, файлов. Каждая фраза
превращается в предметы (text.tokens), каждый предмет ум сначала предсказывает,
потом слышит и учится; законченная фраза целиком ложится в эпизодическую
память (episodes), а соседи по потоку двигают смысл слов (meaning).

Предсказывают три взгляда: счёт «контекст -> что дальше» (associate.py),
обучаемые векторы предметов (embed.py), которые переносят опыт на похожие
слова и контексты, и глубина (deep.py) — Башня, связывающая слово с любым
словом окна. Какой взгляд весит больше, решает состязание на потоке
(mixer.py) — из опыта, не из правила.

Ответ ум ищет только в собственном опыте. Органы предлагают кандидатов;
политика выбирает между ними по исходам показанных оборотов (policy.py).
Когда опыта или достаточной ценности нет — честно «не знаю».

Кирпичики: hear(text, role) -> среднее удивление в битах; answer(text) ->
(ответ, уверенность, причина); rehearse(budget) -> число повторённых эпизодов;
status() -> словарь мер; save()/load() -> диск (store.py).
"""
from __future__ import annotations

import math
import random
import time
from typing import Dict, List, Tuple

from . import acting, hearing, sight, store, text
from .acting import Acting
from .associate import Associator
from .deep import AGENT_ROLE, DEEP_SHARE, Deep, FILE_ROLE, USER_ROLE
from .embed import Embedder
from .episodes import Episodes
from .hjudge import Judge
from .hmind import USER, Judging
from .holo import Holo
from .lexicon import Lexicon
from .meaning import Meaning
from .gate import Gate
from .mixer import Mixer, blend
from .options import MEANING_MIN_STEP, Options
from .policy import Policy
from .reading import Reading
from .school import SHARE as SCHOOL_SHARE
from .school import School
from .structure import PIC_KINDS, Structure

AGENT = "агни"
FILE = "файл"
PICTURE = "картинка"
HISTORY_CAP = 8
WORDS_CAP = 4
CONTEST_EVERY = 8        # состязание взглядов — каждые столько услышанных слов
BULK_MIN = 2000         # предметов в тексте, с которого он «громоздкий»: слышат только счёт и глубину (этап 540)


class Mind(Options, Judging):
    """Обучаемый ум: память, восприятие и политика ответа по исходам."""

    def __init__(self, folder=None, order: int = 3) -> None:
        self.lex = Lexicon()
        self.assoc = Associator(order)
        self.episodes = Episodes()
        self.meaning = Meaning(self.lex)
        self.embed = Embedder(self.lex)
        self.mixer = Mixer()
        self.policy = Policy()
        self.structure = Structure(self.lex)
        self.reading = Reading(self.lex)   # этап 563: чтение — прочитанное становится знанием
        self.deep = Deep(self.lex)   # этап 538: глубина — Башня на потоке предметов; этап 551: куски и повтор
        self.school = School(self)    # этап 565: школа чтения — уроки выбора ответа из пар памяти чтения
        self.gate = Gate(self.deep.cfg.d)   # этап 556: вентиль «глубина или счёт» по скрытому состоянию коры
        self.holo = Holo(self.lex)       # этап 543: голограммы утверждений, мягкие коды слов, слова пробела
        self.holo.degree = self._degree
        self.judge = Judge(self.holo)    # этап 543: оценка утверждения по опыту
        self.judged = 0                  # сколько раз ум оценил утверждение (этап 543)
        self.fanin: Dict[str, int] = {}  # скольким разным вопросам отвечал один и тот же текст ответа (этап 543)
        self._last_asked = False        # была ли предыдущая фраза человека вопросом (этап 543)
        self.acting = Acting(self)
        self.history: List[int] = []
        self.words: List[int] = []
        self.pending: List[int] = []
        self.pending_text: List[str] = []
        self.pending_bits: List[float] = []
        self.last_row = -1
        self.last_role = ""
        self.surprise = None       # скользящее среднее удивления, бит на предмет
        self.tokens = 0
        self.material = 0       # предметов самостоятельного опыта через искателя (этап 546)
        self.phrases = 0
        self.rehearsed = 0
        self.hits = 0
        self.self_questions = 0  # вопросов во сне (этап 548)
        self.self_misses = 0     # из них ответ не вспомнился до повторения
        self.link_answers = 0      # сколько раз ответили связи (этап 532)
        self.read_answers = 0      # сколько раз ответил путь «прочитано» (этап 563)
        self._read_ids: List[int] = []      # предметы предложения громоздкого текста (этап 563)
        self._read_names: List[str] = []
        self.analogies = 0        # сколько раз ответила аналогия
        self.pictures = 0         # сколько картинок ум увидел (этап 533)
        self.spoken = 0            # сколько раз ум ответил в обороте раньше учителя (этап 534)
        self._remember = True     # пишется ли текущая фраза в эпизоды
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

    def _unigrams(self) -> Dict[int, int]:
        """Частоты предметов потока (счёт без предыстории) — стартовые смещения выхода глубины."""
        return self.assoc.rows.get(self.assoc.uni, {})

    def _contest(self, target: int, soft: List[int]) -> None:
        """Состязание взглядов: кто назвал настоящим лучший продолжатель."""
        history = self.history
        counted = self.assoc.predict(history, soft, 1)
        h = self.embed.context(history, self._esoft(soft, history))
        vectors = self.embed.top_h(h, 1)
        depth = self.deep.forecast(self.deep.tail(self.deep.cfg.ctx), 1)    # этап 538: глубина смотрит на всё окно
        if len(self.gate.v) != self.deep.cfg.d:       # глубину заменили (рост, проверки): этап 566 — вентиль переносится копиями
            self.gate = self.gate.grown(self.deep.cfg.d)
        p_count = self.assoc.probability(history, target, soft) if counted else 0.0   # этап 556: вентиль учится на том же состязании
        self.gate.learn(self.deep.hidden(), self.deep.probability(self.deep.tail(self.deep.cfg.ctx), target), p_count)
        self.mixer.judge(target, counted[0][0] if counted else None, vectors[0][0] if vectors else None,
                         depth[0][0] if depth else None)

    def hear(self, text_in: str, role: str = USER, bulk: bool = False) -> float:
        """Услышать фразу: текст превращается в предметы и проходит hear_items (bulk — громоздкий текст: только счёт и глубина)."""
        if not text_in or not text_in.strip():
            return 0.0
        return self.hear_items(text.tokens(text_in), role, bulk=bulk)

    def hear_items(self, items: List[Tuple[str, str]], role: str = USER, remember: bool = True,
                   bulk: bool = False) -> float:
        """Услышать предметы опыта — слова, знаки конца, кусочки картинки (этап 533).
        Каждый предмет предсказывается до прослушивания, сверяется и выучивается;
        возвращает среднее удивление в битах. remember=False — фраза не пишется
        в эпизоды (ходы партий, этап 535), порядок слов и связи учатся всё равно.
        bulk=True — громоздкий текст (этап 540): слышат только счёт и глубина — без
        векторов, смысла, связей, эпизодов и удивления (они дороже шага глубины и
        рассчитаны на диалог и файлы человека); возвращает 0. Знак роли — по role
        и при bulk (этап 561: чужой вопрос слышится под знаком человека, ответ — под
        знаком Агни)."""
        self._remember = remember
        if not items:
            return 0.0
        heard = []
        mark = FILE_ROLE if role == FILE else (USER_ROLE if role == USER else AGENT_ROLE)   # этап 553: кто говорит; этап 561: bulk роль не меняет
        opened = False
        for item, kind in items:
            if not opened:                       # знак роли — перед каждым предложением потока Башни
                self.deep.role(mark)
                opened = True
            number = self.lex.id(item)
            soft = self._soft(self.words[-1]) if self.words else []
            if bulk:
                self.assoc.learn(self.history, number, soft)
                self._push(number, kind)
                self.deep.push(number)
                self._read_line(number, kind, role)   # этап 563: предложение — в память чтения
                self.tokens += 1
                opened = kind != "e"
                continue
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
            self.deep.push(number)            # этап 538: глубина копит поток (учится во сне)
            self.pending.append(number)
            self.pending_text.append(item)
            self.tokens += 1
            if kind == "e":
                self._close(role)
                opened = False
        if self.pending:
            self._close(role)
        self._read_line(-1, "e", role)            # этап 563: последнее предложение текста — в чтение
        self._remember = True
        mean = sum(heard) / len(heard) if heard else 0.0
        if heard:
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
        if self._remember:
            link = -1
            row = len(self.episodes.rows)
            if role != USER and self.last_role == USER and self.last_row >= 0:
                link = self.last_row
                self.episodes.rows[link][3] = row
                if any(self.lex.name(i) == "e:?" for i in self.episodes.rows[link][0]):   # этап 543: скольким вопросам отвечает этот текст
                    reply_text = text.join(self.pending_text)
                    self.fanin[reply_text] = self.fanin.get(reply_text, 0) + 1
                    self.reading.note_pair([(i, self.lex.name(i)) for i in self.episodes.rows[link][0]],
                                           list(zip(ids, self.pending_text)))   # этап 563: исчезнувшее между вопросом и ответом — вопросное слово
            self.episodes.add(ids, role, text.join(self.pending_text), link, self._mean_bits(), tuple(indexed))
            self.last_row = row
            self.last_role = role
        question = "e:?" in {self.lex.name(i) for i in ids}
        if role == FILE:                                                     # этап 563: файл читается порциями ниже порога bulk —
            self.reading.add(list(zip(ids, self.pending_text)), role, text.join(self.pending_text))   # его предложения (и вопросы) всё равно становятся чтением
        elif question:
            self.reading.note_ask([(i, self.lex.name(i)) for i in ids])   # этап 563: живой вопрос — вопросные слова из опыта
        if not question:                                   # вопрос — запрос, не свидетельство
            self.structure.learn(ids)                       # этап 532: связи слов фразы — состав смысла
        lesson = role == USER or self._last_asked        # этап 543: факт — фраза человека или ответ учителя на вопрос; подтверждение утверждения фактом не является
        if lesson:
            self.holo.note([i for i in ids if self._is_word(i)], len(self.episodes.rows) - 1, question)
        self._last_asked = question and role == USER
        self.phrases += 1
        self.pending, self.pending_text, self.pending_bits = [], [], []

    def _read_line(self, number: int, kind: str, role: str) -> None:
        """Громоздкий текст — в память чтения (этап 563): копить предметы предложения; знак
        конца (number < 0 — конец текста) закрывает его строкой чтения."""
        if number >= 0:
            self._read_ids.append(number)
            self._read_names.append(self.lex.name(number))
        if kind != "e":
            return
        if self._read_ids:
            self.reading.add(list(zip(self._read_ids, self._read_names)), role, text.join(self._read_names))
        self._read_ids, self._read_names = [], []

    # --- ответ ------------------------------------------------------------

    def _cue(self, items: List[str]) -> List[int]:
        """Предметы запроса: слова, их кусочки и кусочки картинки."""
        cue = []
        for item in items:
            if item.startswith("w:"):
                cue.append(self.lex.id(item))
                for g in text.grams(item):
                    cue.append(self.lex.id(g))
            elif item[:2] in ("p:", "q:"):
                cue.append(self.lex.id(item))
        return cue

    def answer(self, text_in: str) -> Tuple[str, float, str]:
        """Ответ из собственного опыта: (текст, уверенность 0..1, причина)."""
        return self.answer_items([item for item, _ in text.tokens(text_in)])

    # --- сон --------------------------------------------------------------

    def lesson(self, question: str, answer: str, facts: str) -> int:
        """Школьная пара ума (этап 553): вопрос и ответ учителя с фактами памяти — в поток
        Башни (только глубина: счёт и векторы точны сами по себе). -> сколько строк услышано."""
        return self.deep.lesson([(FILE_ROLE, facts)] if facts else [], question, answer)

    def practise(self, facts: str, text_in: str) -> bool:
        """Живой шаг оборота ума (этап 553): ответ учителя с фактами памяти — синхронный шаг Башни
        окном «факты, вопрос, ответ». -> шагнуто ли."""
        return self.deep.practise([(FILE_ROLE, facts)] if facts else [], text_in)

    def rehearse(self, budget: float = 0.2) -> int:
        """Сон: сначала глубина учится на услышанном (deep.learn, доля DEEP_SHARE
        бюджета), затем перечитать самые удивившие эпизоды (учатся только векторы —
        счёт точен сам по себе, повтор лишь удвоил бы его) и проверить память —
        вспомнит ли ум спрятанный ответ, не подглядывая в сам эпизод.
        Возвращает число повторённых эпизодов."""
        start = time.monotonic()
        self.school.teach(budget * SCHOOL_SHARE)   # этап 565: сперва школа чтения — чистые окна уроков из пар чтения
        self.deep.learn(budget * DEEP_SHARE)
        end = start + budget
        rows = [r for r in range(self.episodes.start, len(self.episodes.rows))
                if len(self.episodes.rows[r][0]) >= 3]
        rows.sort(key=lambda r: -self.episodes.rows[r][4])
        done = 0
        for r in rows:
            if time.monotonic() > end:
                break
            ids = list(self.episodes.rows[r][0])
            self._self_test(r)                 # этап 548: сначала честная попытка, затем повторение
            for i, number in enumerate(ids):
                past = ids[:i]
                soft = self._soft(past[-1]) if past and self._is_word(past[-1]) else []
                self.embed.learn(past, number, self._esoft(soft, past))   # счёт точен сам по себе: повтор удвоил бы его
            done += 1
        self.rehearsed += done
        if done:
            self.dirty = True
        return done

    def _self_test(self, row: int) -> bool:
        """Настоящий ответ на сохранённый вопрос до повторения; False — промах."""
        record = self.episodes.rows[row]
        if record[1] != USER or record[3] < 0:
            return True
        reply = self.episodes.rows[record[3]]
        if not any(self.lex.name(i).startswith("w:") for i in reply[0]):
            return True
        self.self_questions += 1
        items = [self.lex.name(i) for i in record[0]]
        chosen = self.policy.choose(record[2], self.options(items), record=False)
        good = bool(chosen) and text.words(chosen[0]) == text.words(reply[2])
        if good:
            self.hits += 1
        else:
            self.self_misses += 1
        return good

    # --- меры и диск ------------------------------------------------------

    def status(self) -> Dict[str, object]:
        """Меры ума для «статуса»."""
        return {"предметов": len(self.lex), "фраз": self.phrases, "эпизодов": len(self.episodes),
                "самостоятельного опыта": self.material,
                "удивление": None if self.surprise is None else round(self.surprise, 2),
                "повторено": self.rehearsed, "вспомнено": self.hits,
                "вопросов во сне": self.self_questions, "промахов во сне": self.self_misses,
                "векторы": self.embed.step, "вес векторов": round(self.mixer.share()[1], 2),
                "точность счёта": self._rate(0), "точность векторов": self._rate(1),
                "связей": self.structure.pairs, "ответы связями": self.link_answers,
                "прочитано": len(self.reading), "ответы чтением": self.read_answers,
                "ответы аналогией": self.analogies, "картинок": self.pictures, "сказал в обороте": self.spoken,
                "игр": self.acting.games, "побед": self.acting.wins,
                "шагов глубины": self.deep.steps, "ждёт глубину": len(self.deep.buf), "точность глубины": self._rate(2),
                "повторов глубины": self.deep.replayed, "строк башни": len(self.deep.names), "кора ума": self.deep.shape(), "слияний кусков": self.deep.speller.learned, "голосов башни ума": self.deep.spoken,
                "работников сна": self.deep.sleep_workers, "уроков чтения": self.school.lessons,
                "голограмм": self.holo.live(), "оценок": self.judged,
                "исходов ответа": self.policy.total, "перестановок политикой": self.policy.changed,
                "слов пробела": sum(1 for w in self.holo.questions if self.holo.gap(w))}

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

    def look(self, picture, caption: str = "") -> Tuple[str, float, str]:
        """Посмотреть картинку: сначала ответить, что это, по прежнему опыту
        (честно — до подписи), затем услышать её кусочки вместе с подписью
        (слова подписи связываются со всеми кусочками) и учиться."""
        found = self.recognize(picture)
        words = text.tokens(caption) if caption else []
        self.hear_items(words + sight.items(picture), PICTURE)
        self.pictures += 1
        return found

    def listen(self, listened, caption: str = "") -> Tuple[str, float, str]:
        """Послушать звук: сначала ответить, что это, по прежнему опыту, затем
        услышать его кусочки вместе с подписью (слова подписи связываются со
        всеми кусочками) и учиться."""
        found = self.recognize_sound(listened)
        words = text.tokens(caption) if caption else []
        self.hear_items(words + hearing.items(listened), PICTURE)
        self.pictures += 1
        return found

    def recognize_sound(self, listened) -> Tuple[str, float, str]:
        """Что это за звук — только по прежнему опыту (кусочки звука -> слова подписей)."""
        answer, confidence, reason = self.answer_items([name for name, _ in hearing.items(listened)])
        if answer[:2] in PIC_KINDS:
            return ("", 0.0, "не знаю")
        return (answer, confidence, reason)

    def recognize(self, picture) -> Tuple[str, float, str]:
        """Что это за картинка — только по прежнему опыту (кусочки -> слова подписей)."""
        answer, confidence, reason = self.answer_items([name for name, _ in sight.items(picture)])
        if answer[:2] in PIC_KINDS:
            return ("", 0.0, "не знаю")
        return (answer, confidence, reason)

    def imagine(self, word: str) -> str:
        """«Покажи X»: картинка из памяти — эпизод, где больше всего кусочков, связанных со словом."""
        item = "w:" + word.lower()
        if not self.lex.has(item) or not self.structure.pairs:
            return ""
        found = self.structure.ask([self.lex.id(item)], set(), 8)
        pics = [i for i, _ in found if self.lex.name(i)[:2] in PIC_KINDS]
        votes: Dict[int, int] = {}
        for pic in pics:
            for row in self.episodes.index.get(pic, ()):
                if row >= self.episodes.start:
                    votes[row] = votes.get(row, 0) + 1
        if not votes:
            return ""
        best = max(votes, key=votes.get)
        return sight.render([self.lex.name(i) for i in self.episodes.rows[best][0]])

    def play(self, make_world, actions=None, limit: int = 60, learn: bool = True):
        """Сыграть партию в мире, выбирая ходы смесью прямого прогноза и просчёта (acting.py), и
        записать её как опыт (learn=False — только сыграть, для замера переноса).
        actions=None — ходы называет сам мир (world.actions(), мир с соперником). Возврат (выиграна, число ходов, ходы)."""
        world = make_world()
        moves = []
        while not world.finished() and len(moves) < limit:
            state_text = world.state()
            words = actions if actions is not None else world.actions()
            legal = acting.legal(state_text, words)
            action, _ = self.acting.choose(state_text, legal, words)
            world.act(action)
            moves.append((state_text, action))
        won = world.won() if hasattr(world, "won") else world.finished()
        marks = acting.board(world.state())
        drawn = bool(hasattr(world, "won") and world.finished() and not won and marks is not None and "." not in marks)
        if learn:
            self.acting.note_game(moves, "+" if won else "=" if drawn else "-")
        return won, len(moves), moves

    def links(self, word: str) -> List[Tuple[str, float]]:
        """С чем бывает слово — по связям из опыта (для осмотра ума)."""
        item = "w:" + word.lower()
        if not self.lex.has(item):
            return []
        found = self.structure.neighbors(self.lex.id(item))
        return [(text.plain(self.lex.name(i)), round(w, 2)) for i, w in found]
