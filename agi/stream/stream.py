# -*- coding: utf-8 -*-
"""Поток опыта: фасад предсказывающей модели.

Всё, что переживает система, приходит сюда номерами токенов и учит
ОДНУ модель предсказывать следующий токен. Модель — СЧЁТ (counter.py):
узлы «контекст -> счётчики продолжений», один проход, поэтому опыт
усваивается сразу и целиком, без повторных проходов. Никаких команд
и режимов: услышанное и сказанное само становится опытом.

Вход — текст реплики, ответ, материал; выход — потеря (число) или
порождение (номера и вероятности), статистика. Функция — единственная
точка, через которую опыт течёт в модель.

Кирпичики: Stream.turn (реплика + ответ -> потеря; оборот слышат и связи — bindmix.py), Stream.text
(материал -> без потери: файлы кормят счёт и связи без замера), Stream.replay_step
(случайное окно истории -> потеря удержания; «сон»: обрезка памяти),
Stream.context (фраза -> номера контекста), Stream.forecast (контекст ->
номера, вероятности, конец; lead — заданные первые слова — этап 516),
Stream.step_scores (контекст -> вероятности кандидатов одного шага), Stream.surprise (фраза -> новизна),
Stream.consolidate (журнал -> обороты в поток), Stream.save/load/flush,
Stream.status_line. Кусочный взгляд (второй счёт по элементам) — примесь
ChunkMix (chunkmix.py).
"""
from __future__ import annotations

import math
import os
import random
import time
from pathlib import Path
from math import log
from typing import Dict, List, Optional, Sequence, Tuple

from .background import Background
from .bindmix import BindMix
from .assocmix import AssocMix
from .attnmix import AttnMix
from .chunkmix import HISTORY, ChunkMix, _log
from .chunks import Chunks
from .config import DEFAULT, PROFILE, TINY, Config
from .meaning import Meaning
from .counter import Counter
from .features import HEAD_SCAN
from .journal import turns_of  # переэкспорт: прежние вызовы stream.turns_of живы
from .weights import SURE_LOG, Weights
from .viewlines import ViewLines
from .persist import PersistMixin
from .practicemix import PracticeMix
from .towermix import TowerMix
from .talkmem import TalkMemory, turn_ids
from .senses import Senses
from .tokens import (AGENT_ID, BEGIN_ID, END_ID, EVENT_ID, FILE_ID, PAD_ID,
                     USER_ID, Vocab)

SEED = 20261229
FORBID = (PAD_ID, USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID)
MIN_TRAIN = 3
MAX_GEN = 24
SURE_FLOOR = 0.05    # ниже этой вероятности порождение молчит
GROW_EVERY = 20      # шагов сна между рождениями кусочков
W_SYNC = 512        # сколько токенов одного оборота веса учат сразу (остальное — во сне)
W_QUEUE_CAP = 200_000  # потолок очереди весов: свыше уходят старшие невыученные токены (этап 504)
W_SPAN = 8            # окон очереди за шаг сна учат веса (этап 504: прежде одно — при быстрой подаче капля опыта)


class Stream(PersistMixin, ViewLines, Senses, BindMix, PracticeMix):
    """Предсказывающая модель над потоком опыта (счёт переменного порядка)."""

    def __init__(self, config: Config = DEFAULT,
                 folder: Optional[Path] = None) -> None:
        self.config = config
        self.folder = Path(folder) if folder else None
        self.vocab = Vocab(config)
        self.rng = random.Random(SEED)
        self.counter = Counter(config.order, config.alpha)
        self.chunks = Chunks()                     # открытая иерархия опыта
        self.items: List[int] = []                 # поток элементов (токены и кусочки)
        self.chunk_counter = Counter(config.chunk_order, config.alpha)
        self.share = 0.0                           # вес кусочного взгляда в смеси (учится во сне)
        self.weights = Weights(config.w_lr, config.w_cands)   # обучаемый взгляд (кора)
        self.classes = Meaning(config.m_clusters)   # классы смысла из счёта (Каркас, этап 487)
        self._episodes_init()                      # быстрая память (эпизоды) и сеть «глубина»
        self._bind_init()                          # связи: память «слова, сказанные вместе» (этап 519)
        self._deep_init()
        self._neuro_init()                          # нейронный взгляд «Кора» (вложения слов)
        self._motor_init()                          # взгляд «мотор»: сеть на машинном коде (этап 494)
        self._attn_init()                           # взгляд «внимание»: индукционные головки по окну 64 (этап 495)
        self._tower_init()                          # взгляд «башня»: Глубокий Поток, трансформер (этап 499)
        self._rehearse_init()                      # резервуар репетиции — пожизненная память сна (этап 488)
        self.wshare = 0.0                          # вес взгляда «веса» в смеси (учится во сне)
        self.cshare = 0.0                          # доля взгляда повтора (учится в школе, этап 491)
        self.copyable = {}                         # копируемость слов (номер -> 0..1), учится в школе
        self.copygate = {}                         # вентиль «когда копировать» (пара слов -> 0..1), учится в школе
        self._assoc_init()                          # взгляд связки (этап 492): память связей, доля, вентиль
        self.wloss: Optional[float] = None         # потеря весов на окне сна
        self.wcursor = 0                           # курсор замера удержания счёта по истории (ходит кругами)
        self.wepochs = 0                           # полных кругов замера удержания
        self.wqueue: List[int] = []                # токены, ещё НЕ выученные весами (каждый — ровно один раз)
        self.wlead: List[int] = []                 # конец выученного весами (контекст следующего окна)
        self.absorb_c: Optional[float] = None      # доля живой речи, предсказанной счётом уверенно
        self.absorb_w: Optional[float] = None      # то же — весами (мера поглощения ветвей)
        self.born = 0                              # кусочков рождено всего
        self.tokens = 0
        self.wlearned = 0                # токенов, выученных весами (этап 504: доля опыта, дошедшая до весов)
        self.feed_rate: Optional[float] = None   # темп живой подачи, токенов/с (скользящее среднее; этап 504)
        self._feed_mark = (time.monotonic(), 0)   # (момент, услышано) прошлой отметки темпа
        self.steps = 0
        self.loss: Optional[float] = None     # бегущая потеря свежей речи (ln перплексии)
        self.retention: Optional[float] = None  # потеря на старых окнах («сон»)
        self.seconds = 0.0
        self.speed: Optional[float] = None   # токенов обучения в секунду
        self.heard_lines = 0            # строк журнала, уже перечитанных при стартах
        self.talk_lines = 0             # строк журнала, чьи исходы оборотов уже в Потоке (этап 514)
        self.flow: List[int] = []       # последние токены (контекст порождения)
        self.history: List[int] = []    # последние токены опыта (корм «сна»)
        self.talk = TalkMemory(self.config.talk - 1)   # память разговора — контекст голоса модели (этап 517)
        self.pruned = 0                 # узлов, срезанных обрезкой памяти
        self.background_steps = 0       # шагов «сна» в паузах между репликами
        self.background = Background(self)
        self.dirty = False
        if self.folder:
            self.load()

    def context(self, text: str, wide: bool = False) -> List[int]:
        """Контекст ответа: память разговора, <п>, слова, <к>, <а>; wide — всё окно памяти (голос Башни; этап 517/518)."""
        limit = self.config.talk - 1 if wide else self.config.window - 1
        return self.talk.context([USER_ID] + self.vocab.encode(text) + [END_ID, AGENT_ID], limit)

    def turn(self, user_text: str, agent_text: str, ground: Optional[List[int]] = None) -> Optional[float]:
        """Услышать оборот целиком и учиться: -> средняя потеря оборота. ground (этап 550) —
        заземление фразы номерами токенов (<ф> факты): шаг Башни идёт окном «факты, разговор,
        вопрос, ответ» — тем же видом, каким голос Башни потом отвечает (grounding.context)."""
        ids = turn_ids(self.vocab, user_text, agent_text)
        self.talk.add(ids)   # этап 517: оборот — в память разговора (контекст голоса модели)
        self._remember_episodes(user_text, agent_text)   # быстрая память: один раз услышал — помню
        self._assoc_turn(ids, school=False)   # взгляд связки: связи из живой пары
        self._tower_live(ids, ground=ground)   # этап 522: оборот — синхронный шаг Башни главной нитью в момент оборота (этап 521: очередь паузы)
        return self._hear(ids, every=1)

    def school(self, user_text: str, agent_text: str, ground: Optional[List[int]] = None) -> None:
        """Школьная пара «самовопрос → ответ учителя»: опыт БЕЗ замера и БЕЗ эпизодов (этап 491).
        Пара пишет в модель только опыт счёта и очередь весов: живые меры
        (потеря, поглощение) и эпизодическая память её не видят — урок
        не притворяется живой репликой. Этап 550: ground — факты памяти о предмете
        вопроса (<ф> …, без концов реплики) ВПЕРЕДИ пары: школа учит Башню отвечать
        вопрос о том, что ей показали.
        """
        ids = list(ground or ()) + turn_ids(self.vocab, user_text, agent_text)
        cut = ids.index(END_ID)          # вопрос — до конца реплики, ответ — после знака Агни
        self._copy_learn(ids[1:cut], ids[cut + 2:-1], ids[:cut + 2][-self.config.order:])
        self._assoc_turn(ids, school=True)   # взгляд связки: доля с вентилем — до учёта связей
        self._hear(ids, every=0)
    def text(self, material: str) -> List[float]:
        """Услышать материал (файл, книга): счёт без замера — быстро и целиком."""
        ids = [FILE_ID] + self.vocab.encode(material)
        self._bind_feed(ids)   # этап 519: связи слышат файлы и книги теми же номерами токенов
        self._hear(ids, every=0)
        return []

    def _hear(self, ids: List[int], every: int, sense: bool = False) -> Optional[float]:
        """Токены в поток: счёт; при every > 0 — замер потери каждого токена; sense — данные чувств (этап 518)."""
        if not ids:
            return None
        if not sense:   # этап 518: данные чувств (пиксели) — не речь: частотная таблица и очередь весов их не получают
            self.vocab.count(ids)
            self.wqueue.extend(ids)
        self.tokens += len(ids)
        self._feed_note()                      # этап 504: темп живой подачи для «статуса»
        lead = self.history[-(self.deep.span - 1):]   # контекст Глубины — конец истории
        self._remember(ids)
        self._queue_trim()                      # этап 504: очередь ограничена — опыт не ждёт медленного взгляда
        self.flow = (self.flow + ids)[-self.config.window:]
        began = time.monotonic()
        wloss = self._weights_measure(ids[:W_SYNC]) if every > 0 else None   # оборот: только замер весов (хвост контроля)
        dloss = self._deep_measure(lead, ids[:W_SYNC]) if every > 0 else None   # глубина: замер без учёбы (до 512 токенов)
        nloss = self._neuro_measure(lead, ids) if every > 0 else None   # кора: замер без учёбы (первые measure токенов)
        mloss = self._motor_measure(lead, ids) if every > 0 else None   # мотор: замер по полному словарю без учёбы
        aloss = self._attn_measure(lead, ids) if every > 0 else None    # внимание: замер по полному словарю без учёбы (этап 495)
        loss = self.counter.learn(ids, measure=every > 0, every=every)
        if wloss is not None:
            self._learn_wshare(wloss, loss / len(ids))   # доля весов учится и на живой речи
            self.absorb_c = self._ema(self.absorb_c, self.counter.sure)   # предсказуемость речи
            self.absorb_w = self._ema(self.absorb_w, self.weights.sure)
            if dloss is not None:
                self._learn_dshare(dloss, min(loss / len(ids), wloss))
            if nloss is not None:
                self._learn_nshare(nloss, min(loss / len(ids), wloss))
            if mloss is not None:
                self._learn_mshare(mloss, min(loss / len(ids), wloss))
            if aloss is not None:
                self._learn_ashare(aloss, min(loss / len(ids), wloss))
        self._chunk(ids)
        spent = time.monotonic() - began
        self.steps += 1
        if loss is not None:
            self._count(loss / len(ids), len(ids), spent)
        else:
            self._timing(len(ids), spent)
            self.dirty = True
        return loss / len(ids) if loss is not None else None

    @staticmethod
    def _ema(old: Optional[float], fresh: float) -> float:
        """Скользящее среднее (0,9/0,1) — общий кирпичик статистики."""
        return fresh if old is None else 0.9 * old + 0.1 * fresh

    def _weights_learn(self, ids: List[int], lead: Optional[List[int]] = None) -> float:
        """Учесть веса на токенах (контекст — живой поток или lead). -> средняя потеря."""
        lead = self.flow if lead is None else lead
        return self._weights_note(self.weights.learn(ids, self.vocab, self.classes, lead) / len(ids))

    def _queue_trim(self) -> None:
        """Очередь весов ограничена (этап 504): свыше W_QUEUE_CAP уходят СТАРШИЕ невыученные токены —
        веса учат новейшие, каждый выученный токен — ровно один раз. Медленный взгляд больше не требует,
        чтобы весь опыт ждал его: искатель подаёт опыт темпом добычи."""
        extra = len(self.wqueue) - W_QUEUE_CAP
        if extra > 0:
            del self.wqueue[:extra]

    def _weights_span(self, need: int) -> Optional[float]:
        """Веса учат очередь окнами по need токенов — до W_SPAN окон за шаг сна (этап 504).
        -> средняя потеря по выученным токенам (None — очереди нет целого окна)."""
        total, spans = 0.0, 0
        while spans < W_SPAN and len(self.wqueue) >= need:
            fresh, self.wqueue = self.wqueue[:need], self.wqueue[need:]
            total += self.weights.learn(fresh, self.vocab, self.classes, self.wlead)
            self.wlead = (self.wlead + fresh)[-HEAD_SCAN:]
            spans += 1
        self.wlearned += spans * need
        return self._weights_note(total / (spans * need)) if spans else None

    def _feed_note(self) -> None:
        """Темп живой подачи (этап 504): токены, услышанные с прошлой отметки, на время между
        услышками (отметка не чаще чем раз в полсекунды); скользящее среднее."""
        now = time.monotonic()
        began, heard = self._feed_mark
        self._feed_mark = (now, self.tokens)
        if now - began >= 0.5:
            self.feed_rate = self._ema(self.feed_rate, (self.tokens - heard) / (now - began))

    def _weights_measure(self, ids: List[int]) -> float:
        """Замер весов на живом обороте БЕЗ учёбы (потеря ДО учёбы — честная мера свежей речи;
        сами веса учат эти токены во сне из очереди). -> средняя потеря."""
        losses = self.weights.losses(ids, self.vocab, self.classes, self.flow)
        self.weights.sure = sum(one <= SURE_LOG for one in losses) / len(losses)
        return self._weights_note(sum(losses) / len(ids))

    def _weights_note(self, loss: float) -> float:
        """Запомнить потерю весов скользящим средним и вернуть её."""
        self.wloss = loss if self.wloss is None else 0.9 * self.wloss + 0.1 * loss
        return loss

    def _remember(self, ids: List[int]) -> None:
        """Помнить опыт для «сна»; старое сверх HISTORY уходит из истории в РЕЗЕРВУАР репетиции (этап 488)."""
        self.history.extend(ids)
        if len(self.history) > 2 * HISTORY:
            with self._tlock:                           # этап 504: нить круга Башни читает историю и резервуар — обрезка и корм одним махом
                cut = len(self.history) - HISTORY
                self._rehearse_feed(self.history[:cut])
                del self.history[:cut]
                self.wcursor = max(0, self.wcursor - cut)   # курсоры сна следуют за обрезкой истории (иначе молча перескакивали вперёд)
                self.tcursor = max(0, self.tcursor - cut)   # этап 501: первый проход и слепой круг Башни — тоже (курсор без круга обязан следовать)
                self.tlap = max(0, self.tlap - cut)
                if self.ncursor >= cut:
                    self.ncursor -= cut
                else:
                    self.ncursor, self.nstate = 0, 0        # окно Коры ушло в резервуар: память состояния начинается заново

    def _count(self, loss: float, count: int, spent: float) -> None:
        """Статистика шага: бегущая потеря, секунды, скорость."""
        self.loss = loss if self.loss is None else 0.9 * self.loss + 0.1 * loss
        self._timing(count, spent)
        self.dirty = True

    def _timing(self, count: int, spent: float) -> None:
        self.seconds += spent
        speed = count / spent if spent > 0 else None
        if speed:
            self.speed = speed if self.speed is None else 0.9 * self.speed + 0.1 * speed

    def replay_step(self) -> Optional[float]:
        """Один шаг «сна»: замер удержания счёта старым окном + учёба весов новыми токенами.

        Опыта меньше окна — None. Счёт только МЕРЯЕТ удержание на окнах истории (курсор
        ходит кругами). Веса учат очередь ещё не слышанных ими токенов — каждый токен
        ровно один раз (этап 484: повторные эпохи делают веса самоуверенными, замер
        scripts/bench_stream.py). Память сверх бюджета режется; классы слов — каждые
        w_every шагов; доли взглядов в смеси учатся по потерям.
        """
        need = self.config.window
        if len(self.history) < need:
            return None
        start = self.wcursor
        if start + need > len(self.history):
            start = 0
            self.wepochs += 1
        window = self.history[start:start + need]
        lead = self.history[max(0, start - self.config.order):start]
        loss = self.counter.loss(self.counter.hashes(lead), window) / need
        self.retention = loss if self.retention is None else 0.9 * self.retention + 0.1 * loss
        self.wcursor = start + need
        wloss = self._weights_span(need)         # веса: до W_SPAN окон ещё не выученных токенов (этап 504)
        if self.background_steps % self.config.w_every == 0:
            self.classes.rebuild(self.vocab, self.counter, self.history)   # этап 487: и предсказатель классов
            self.weights.stale()
            self._motor_feed()                      # мотор: таблица соперников по выросшему словарю
            self._attn_feed()                       # внимание: та же таблица (этап 495)
        if self.background_steps % GROW_EVERY == 0:
            born = 0
            for _ in range(4):                    # раунды: кусок из кусков рождается вслед за кусками
                fresh = self.chunks.grow(self.config.chunk_min)
                born += fresh
                if not fresh:
                    break
                self._rebuild()
            if born:
                self.born += born
        self._learn_share()
        if wloss is not None:
            self._learn_wshare(wloss, loss)
        if self.background.stopping or self.background.paused:   # прощание или запрошенная пауза диалога (этап 550): тяжёлую учёбу не начинать, шаг короткий (этап 488)
            self.background_steps += 1
            self.steps += 1
            self.dirty = True
            return loss
        if self.background_steps % self.config.deep.every == 0:
            self._deep_sleep(loss, wloss)     # шаг Глубины: окно истории от своего курсора
        if self.background_steps % self.config.neuro.every == 0:
            self._neuro_sleep(loss, wloss)    # шаг Коры: окно истории от своего курсора
        if self.background_steps % self.config.motor.every == 0:
            self._motor_sleep(loss, wloss)    # шаг Мотора: окно истории от своего курсора
        if self.background_steps % self.config.attn.every == 0:
            self._attn_sleep(loss, wloss)      # шаг Внимания: окно истории от своего курсора (этап 495)
        if self.background_steps % self.config.tower.every == 0:
            self._tower_sleep(loss, wloss)     # шаг Башни: окно ctx целей от своего курсора (этап 499)
        self.dirty = True
        budget = self.config.nodes
        if self.counter.nodes() > budget:
            self.pruned += self.counter.prune(budget * 3 // 4)
        if self.weights.nodes() > self.config.w_nodes:
            self.weights.prune(self.config.w_nodes * 3 // 4)
        self.background_steps += 1
        self.steps += 1
        return loss

    def forecast(self, ctx: List[int], max_len: int = MAX_GEN,
                 lead: Optional[List[int]] = None):
        """Породить продолжение: (номера, вероятности, был ли конец) или None.

        lead (этап 516) — заданные первые слова продолжения (альтернативный
        кандидат обдумывания): порождение идёт от них, порог уверенности
        на этих словах не применяется.

        Вероятность слова — смесь четырёх взглядов: токенного счёта,
        кусочного (вес выучен во сне), «весов» (обучаемый взгляд) и
        «глубины» (двоичная сеть) и «коры» (нейронный взгляд; доли выучены):
        p = ((p_ток · (1 − share·Σp_кус) + share·p_кус) · (1 − wshare) + wshare·p_вес)
            · (1 − dshare) + dshare·p_глуб.
        Кандидаты — объединение кандидатов счёта и весов (слово, которого
        счёт не слышал, получает шанс от весов)."""
        if self.steps == 0:
            return None
        hashes = self.counter.hashes(ctx)
        ids: List[int] = []
        probs: List[float] = []
        self._chunk_start()
        recent = ctx[-HEAD_SCAN:]
        for _ in range(min(max_len, MAX_GEN)):
            scores = self._step(hashes, recent, ctx, ids)
            best = None
            for sym, prob in scores.items():
                if best is None or prob > best[1]:
                    best = (sym, prob)
            if lead is not None and len(ids) < len(lead):
                best = (lead[len(ids)], scores.get(lead[len(ids)], 0.0))   # этап 516: заданные первые слова
            elif best is None or best[1] < SURE_FLOOR:
                break
            if best[0] == END_ID:
                return ids, probs, True
            ids.append(best[0])
            probs.append(best[1])
            hashes = self.counter.extend(hashes, best[0])
            self._chunk_commit(best[0])
            recent = (recent + [best[0]])[-HEAD_SCAN:]
        return ids, probs, False

    def step_scores(self, ctx: List[int], lead: Sequence[int] = ()) -> Dict[int, float]:
        """Вероятности ВСЕХ кандидатов следующего токена после ctx (+ lead): один шаг прогноза.

        Этап 516: кандидаты обдумывания — альтернативные слова продолжения с их
        вероятностью (та же смесь взглядов, что в forecast) на любом шаге пути:
        lead — уже выбранные слова. Пусто — опыта нет.
        """
        if self.steps == 0:
            return {}
        self._chunk_start()
        tail = list(ctx) + list(lead)
        return self._step(self.counter.hashes(tail), tail[-HEAD_SCAN:], ctx, list(lead))

    def _step(self, hashes: List[int], recent: List[int], ctx: List[int],
              ids: List[int]) -> Dict[int, float]:
        """Один шаг прогноза: смешанные вероятности кандидатов следующего токена.

        Кирпичик forecast и step_scores: та же формула смеси взглядов, что была
        в теле forecast до этапа 516 (порядок кандидатов сохранён — ничьи те же).
        """
        heads = dict(self.counter.heads(hashes, limit=16))
        view = self.weights.view(recent, self.vocab, self.classes) if self.wshare > 0.01 else None
        dview = self.deep.view((ctx + ids)[-self.deep.span:], self.vocab) if self.dshare > 0.01 else None
        syms = set(heads)
        if view is not None:
            syms.update(view.probs)
        if dview is not None:
            syms.update(dview.probs)
        ask = ctx[len(ctx) - 1 - ctx[::-1].index(USER_ID):] if USER_ID in ctx else ctx   # этап 517: вопрос — после последнего маркера человека
        cdist = self._copy_probs(ask)   # взгляд повтора (этап 491; None — доля мала); память разговора — не вопрос
        aspread = self._assoc_spread(ask + ids)   # взгляд связки (этап 492; None — связей нет)
        nview = None
        if self.nshare > 0.01:
            syms.update(self.vocab.top(12))     # кора может назвать и частое слово
            cctx = (ctx + ids)[-self.neuro.span:]
            syms.update(self.neuro.suggest(cctx, self.vocab, self.classes, self.config.neuro.cands))   # свои слова (этап 489)
            nview = self.neuro.view(cctx, list(syms), self.vocab, self.classes)
        mview = self._motor_view(ctx + ids, syms) if self.mshare > 0.01 else {}   # взгляд «мотор» (этап 494)
        aview = self._attn_view(ctx + ids, syms) if self.ashare > 0.01 else {}   # взгляд «внимание» (этап 495)
        tview = self._tower_view(ctx + ids, syms) if self.tshare > 0.01 else {}   # взгляд «башня» (этап 499)
        scores: Dict[int, float] = {}
        for sym in syms:
            if sym in FORBID:
                continue
            prob = heads.get(sym, 0.0)
            if self.share > 0.01:
                extra = self._chunk_peek(sym)
                prob = prob * (1.0 - self.share * min(1.0, extra[1])) + self.share * extra[0]
            if view is not None:
                prob = prob * (1.0 - self.wshare) + self.wshare * view.p_of(sym)
            if dview is not None:
                prob = prob * (1.0 - self.dshare) + self.dshare * dview.p_of(sym)
            if nview is not None:
                prob = prob * (1.0 - self.nshare) + self.nshare * nview.p_of(sym)
            if mview:
                prob = prob * (1.0 - self.mshare) + self.mshare * mview.get(sym, 0.0)
            if aview:
                prob = prob * (1.0 - self.ashare) + self.ashare * aview.get(sym, 0.0)
            if tview:
                prob = prob * (1.0 - self.tshare) + self.tshare * tview.get(sym, 0.0)
            if cdist is not None:   # этап 491: взгляд повтора — слова вопроса как кандидаты ответа
                prob = self._copy_mix(prob, sym, cdist, ctx + ids)
            if aspread is not None:   # этап 492: слово фразы тянет свой ответ с любого расстояния
                prob = self._assoc_mix(prob, sym, aspread, ctx + ids)
            scores[sym] = prob
        return scores

    def _chunk_peek(self, sym: int) -> Tuple[float, float]:
        """(вероятность sym по кусочному взгляду, вся масса кандидатов) — без смены состояния."""
        mass = sum(prob for item, prob in self._view_cands
                   if self.chunks.expand(item)[len(self._view_prefix):len(self._view_prefix) + 1] == [sym])
        return mass, sum(prob for _, prob in self._view_cands)

    def _chunk_commit(self, sym: int) -> None:
        """Слово выбрано: кусочный взгляд принимает его (префикс или новая граница)."""
        self._chunk_step(sym)

    def surprise(self, text: str) -> Optional[float]:
        """Новизна фразы: средняя потеря её слов после живого контекста (без учёта)."""
        ids = self.vocab.encode(text)
        if not ids or self.tokens == 0:
            return None
        lead = (self.flow + [USER_ID])[-self.config.order:]   # как в живом обороте
        count = self.counter.loss(self.counter.hashes(lead), ids)   # -> сумма -ln P счёта
        if self.wshare < 0.01 or not self.weights.nodes():
            return count / len(ids)
        heads = self.counter.probs(self.counter.hashes(lead), ids)   # новизна — по смеси взглядов
        weights = self.weights.losses(ids, self.vocab, self.classes, lead)
        mix = [_log(self.wshare * math.exp(-w) + (1.0 - self.wshare) * p) for w, p in zip(weights, heads)]
        return -sum(mix) / len(ids)

    def ready(self) -> bool:
        """Опыта достаточно для честного ответа предсказанием?"""
        return self.steps > 0

    def consolidate(self, turns: List[Tuple[str, str]], budget: float) -> Tuple[int, int]:
        """Перечитать обороты журнала в поток. -> (оборотов, вошедших).

        Счёт усваивает оборот за один проход, поэтому бюджет времени не
        нужен: входит всё (числа равны — вызов видит, что хвоста нет).
        """
        for user_text, agent_text in turns:
            self.turn(user_text, agent_text)
        return len(turns), len(turns)


def profile(ram: bool) -> Config:
    """Какая модель: проверки (ОЗУ, флаг AGI_STREAM_TINY) — малая, иначе полная."""
    if ram or os.environ.get("AGI_STREAM_TINY"):
        return TINY
    return DEFAULT
