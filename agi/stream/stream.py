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

Кирпичики: Stream.turn (реплика + ответ -> потеря), Stream.text
(материал -> без потери: файлы кормят счёт без замера), Stream.replay_step
(случайное окно истории -> потеря удержания; «сон»: обрезка памяти),
Stream.context (фраза -> номера контекста), Stream.forecast (контекст ->
номера, вероятности, конец), Stream.surprise (фраза -> новизна),
Stream.consolidate (журнал -> обороты в поток), Stream.save/load/flush,
Stream.status_line. Кусочный взгляд (второй счёт по элементам) — примесь
ChunkMix (chunkmix.py).
"""
from __future__ import annotations

import json
import math
import os
import random
import time
from pathlib import Path
from math import log
from typing import Dict, List, Optional, Tuple

from .background import Background
from .chunkmix import HISTORY, ChunkMix, _log
from .chunks import Chunks
from .config import DEFAULT, TINY, Config
from .meaning import Meaning
from .counter import Counter
from .features import HEAD_SCAN
from .journal import turns_of  # переэкспорт: прежние вызовы stream.turns_of живы
from .weights import SURE_LOG, Weights
from .viewlines import ViewLines
from .wstore import load as load_weights, save as save_weights
from .cstore import dumps as dumps_count, loads as loads_count, load as load_count, save as save_count
from .tokens import (AGENT_ID, BEGIN_ID, END_ID, EVENT_ID, FILE_ID, PAD_ID,
                     USER_ID, Vocab)

SEED = 20261229
FORBID = (PAD_ID, USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID)
MIN_TRAIN = 3
MAX_GEN = 24
SURE_FLOOR = 0.05    # ниже этой вероятности порождение молчит
GROW_EVERY = 20      # шагов сна между рождениями кусочков
PROFILE = "count"    # маркер профиля модели в файле данных
W_SYNC = 512        # сколько токенов одного оборота веса учат сразу (остальное — во сне)


class Stream(ViewLines):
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
        self._deep_init()
        self._neuro_init()                          # нейронный взгляд «Кора» (вложения слов)
        self._rehearse_init()                      # резервуар репетиции — пожизненная память сна (этап 488)
        self.wshare = 0.0                          # вес взгляда «веса» в смеси (учится во сне)
        self.cshare = 0.0                          # доля взгляда повтора (учится в школе, этап 491)
        self.copyable = {}                         # копируемость слов (номер -> 0..1), учится в школе
        self.copygate = {}                         # вентиль «когда копировать» (пара слов -> 0..1), учится в школе
        self.wloss: Optional[float] = None         # потеря весов на окне сна
        self.wcursor = 0                           # курсор замера удержания счёта по истории (ходит кругами)
        self.wepochs = 0                           # полных кругов замера удержания
        self.wqueue: List[int] = []                # токены, ещё НЕ выученные весами (каждый — ровно один раз)
        self.wlead: List[int] = []                 # конец выученного весами (контекст следующего окна)
        self.absorb_c: Optional[float] = None      # доля живой речи, предсказанной счётом уверенно
        self.absorb_w: Optional[float] = None      # то же — весами (мера поглощения ветвей)
        self.born = 0                              # кусочков рождено всего
        self.tokens = 0
        self.steps = 0
        self.loss: Optional[float] = None     # бегущая потеря свежей речи (ln перплексии)
        self.retention: Optional[float] = None  # потеря на старых окнах («сон»)
        self.seconds = 0.0
        self.speed: Optional[float] = None   # токенов обучения в секунду
        self.heard_lines = 0            # строк журнала, уже перечитанных при стартах
        self.flow: List[int] = []       # последние токены (контекст порождения)
        self.history: List[int] = []    # последние токены опыта (корм «сна»)
        self.pruned = 0                 # узлов, срезанных обрезкой памяти
        self.background_steps = 0       # шагов «сна» в паузах между репликами
        self.background = Background(self)
        self.dirty = False
        if self.folder:
            self.load()

    def context(self, text: str) -> List[int]:
        """Номера контекста для ответа на фразу: маркер человека, слова, конец."""
        return ([USER_ID] + self.vocab.encode(text) + [END_ID, AGENT_ID])[:self.config.window - 1]

    def turn(self, user_text: str, agent_text: str) -> Optional[float]:
        """Услышать оборот целиком и учиться: -> средняя потеря оборота."""
        ids = [USER_ID] + self.vocab.encode(user_text) + [END_ID, AGENT_ID] + self.vocab.encode(agent_text) + [END_ID]
        self._remember_episodes(user_text, agent_text)   # быстрая память: один раз услышал — помню
        return self._hear(ids, every=1)

    def school(self, user_text: str, agent_text: str) -> None:
        """Школьная пара «самовопрос → ответ учителя»: опыт БЕЗ замера и БЕЗ эпизодов (этап 491).

        Пара пишет в модель только опыт счёта и очередь весов: живые меры
        (потеря, поглощение) и эпизодическая память её не видят — урок
        не притворяется живой репликой.
        """
        ids = [USER_ID] + self.vocab.encode(user_text) + [END_ID, AGENT_ID] \
            + self.vocab.encode(agent_text) + [END_ID]
        cut = ids.index(END_ID)          # вопрос — до конца реплики, ответ — после знака Агни
        self._copy_learn(ids[1:cut], ids[cut + 2:-1], ids[:cut + 2][-self.config.order:])
        self._hear(ids, every=0)
    def text(self, material: str) -> List[float]:
        """Услышать материал (файл, книга): счёт без замера — быстро и целиком."""
        self._hear([FILE_ID] + self.vocab.encode(material), every=0)
        return []

    def event(self, text: str) -> None:
        """Событие чувств (картинка, звук, кадр) — словами с маркером `<с>`, как файл."""
        self._hear([EVENT_ID] + self.vocab.encode(text), every=0)

    def _hear(self, ids: List[int], every: int) -> Optional[float]:
        """Токены в поток: счёт; при every > 0 — замер потери каждого токена."""
        if not ids:
            return None
        self.vocab.count(ids)
        self.tokens += len(ids)
        lead = self.history[-(self.deep.span - 1):]   # контекст Глубины — конец истории
        self._remember(ids)
        self.wqueue.extend(ids)                # весам: в очередь учёбы (файлы и обороты — одинаково)
        self.flow = (self.flow + ids)[-self.config.window:]
        began = time.monotonic()
        wloss = self._weights_measure(ids[:W_SYNC]) if every > 0 else None   # оборот: только замер весов (хвост контроля)
        dloss = self._deep_measure(lead, ids[:W_SYNC]) if every > 0 else None   # глубина: замер без учёбы (до 512 токенов)
        nloss = self._neuro_measure(lead, ids) if every > 0 else None   # кора: замер без учёбы (первые measure токенов)
        loss = self.counter.learn(ids, measure=every > 0, every=every)
        if wloss is not None:
            self._learn_wshare(wloss, loss / len(ids))   # доля весов учится и на живой речи
            self.absorb_c = self._ema(self.absorb_c, self.counter.sure)   # предсказуемость речи
            self.absorb_w = self._ema(self.absorb_w, self.weights.sure)
            if dloss is not None:
                self._learn_dshare(dloss, min(loss / len(ids), wloss))
            if nloss is not None:
                self._learn_nshare(nloss, min(loss / len(ids), wloss))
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
            cut = len(self.history) - HISTORY
            self._rehearse_feed(self.history[:cut])
            del self.history[:cut]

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
        wloss = None
        if len(self.wqueue) >= need:             # веса: следующее окно ещё не выученных токенов
            fresh, self.wqueue = self.wqueue[:need], self.wqueue[need:]
            wloss = self._weights_learn(fresh, self.wlead)
            self.wlead = (self.wlead + fresh)[-HEAD_SCAN:]
        if self.background_steps % self.config.w_every == 0:
            self.classes.rebuild(self.vocab, self.counter, self.history)   # этап 487: и предсказатель классов
            self.weights.stale()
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
        if self.background.stopping:         # прощание: тяжёлую учёбу не начинать, шаг короткий (этап 488)
            self.background_steps += 1
            self.steps += 1
            self.dirty = True
            return loss
        if self.background_steps % self.config.deep.every == 0:
            self._deep_sleep(loss, wloss)     # шаг Глубины: окно истории от своего курсора
        if self.background_steps % self.config.neuro.every == 0:
            self._neuro_sleep(loss, wloss)    # шаг Коры: окно истории от своего курсора
        self.dirty = True
        budget = self.config.nodes
        if self.counter.nodes() > budget:
            self.pruned += self.counter.prune(budget * 3 // 4)
        if self.weights.nodes() > self.config.w_nodes:
            self.weights.prune(self.config.w_nodes * 3 // 4)
        self.background_steps += 1
        self.steps += 1
        return loss

    def forecast(self, ctx: List[int], max_len: int = MAX_GEN):
        """Породить продолжение: (номера, вероятности, был ли конец) или None.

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
            heads = dict(self.counter.heads(hashes, limit=16))
            view = self.weights.view(recent, self.vocab, self.classes) if self.wshare > 0.01 else None
            dview = self.deep.view((ctx + ids)[-self.deep.span:], self.vocab) if self.dshare > 0.01 else None
            syms = set(heads)
            if view is not None:
                syms.update(view.probs)
            if dview is not None:
                syms.update(dview.probs)
            cdist = self._copy_probs(ctx)   # взгляд повтора (этап 491; None — доля мала)
            nview = None
            if self.nshare > 0.01:
                syms.update(self.vocab.top(12))     # кора может назвать и частое слово
                cctx = (ctx + ids)[-self.neuro.span:]
                syms.update(self.neuro.suggest(cctx, self.vocab, self.classes, self.config.neuro.cands))   # свои слова (этап 489)
                nview = self.neuro.view(cctx, list(syms), self.vocab, self.classes)
            best = None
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
                if cdist is not None:   # этап 491: взгляд повтора — слова вопроса как кандидаты ответа
                    prob = self._copy_mix(prob, sym, cdist, ctx + ids)
                if best is None or prob > best[1]:
                    best = (sym, prob)
            if best is None or best[1] < SURE_FLOOR:
                break
            if best[0] == END_ID:
                return ids, probs, True
            ids.append(best[0])
            probs.append(best[1])
            hashes = self.counter.extend(hashes, best[0])
            self._chunk_commit(best[0])
            recent = (recent + [best[0]])[-HEAD_SCAN:]
        return ids, probs, False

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

    def _stats(self) -> dict:
        return {"profile": PROFILE, "tokens": self.tokens, "steps": self.steps,
                "loss": self.loss, "seconds": self.seconds, "speed": self.speed,
                "heard_lines": self.heard_lines, "background_steps": self.background_steps, "pruned": self.pruned}

    def save(self) -> None:
        """Записать модель в папку данных (словарь и статистика — json, счёт — свой формат)."""
        if self.folder is None:
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / "stream.json").write_text(
            json.dumps({"vocab": self.vocab.to_json(), "stats": self._stats(),
                        "chunks": self.chunks.to_json(), "share": self.share,
                        "classes": self.classes.to_json(), "wshare": self.wshare,
                        "wcursor": self.wcursor, "wepochs": self.wepochs,
                        "wloss": self.wloss, "dshare": self.dshare,
                        "dcursor": self.dcursor, "depochs": self.depochs,
                        "dloss": self.dloss, "dretention": self.dretention,
                        "nshare": self.nshare, "ncursor": self.ncursor, "nepochs": self.nepochs,
                        "nloss": self.nloss, "nretention": self.nretention, "cshare": self.cshare,
                        "copyable": {str(k): v for k, v in self.copyable.items()},
                        "copygate": {"{},{}".format(*k): v for k, v in self.copygate.items()},
                        "wqueue": len(self.wqueue), "memory": self._episodes_json()},
                       ensure_ascii=False), encoding="utf-8")
        save_count(self.folder, self.counter)
        save_weights(self.folder, self.weights)
        (self.folder / "stream.meaning").write_bytes(self.classes.pack())   # векторы смысла и предсказатель классов
        self._deep_save()
        self._neuro_save()
        self._rehearse_save()
        if self.history:      # история — корм сна: и после перезапуска весам есть что учить
            (self.folder / "stream.history").write_text(" ".join(map(str, self.history)), encoding="utf-8")
        (self.folder / "stream.chunks").write_bytes(dumps_count(self.chunk_counter))
        self.dirty = False

    def flush(self) -> None:
        """Ленивая запись: только если было обучение."""
        if self.dirty:
            self.save()

    def load(self) -> None:
        """Прочитать модель из папки данных (нет файлов или чужой профиль — пустая)."""
        try:
            data = json.loads((self.folder / "stream.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        stats = data.get("stats", {})
        if stats.get("profile") != PROFILE:
            return   # файл прежней (нейронной) модели: опыт счёта начинается заново
        self.vocab = Vocab.from_json(data.get("vocab", {}), self.config)
        counter = load_count(self.folder)
        if counter is None:
            return
        self.counter = counter
        self.chunks = Chunks.from_json(data.get("chunks", {}))
        self.share = float(data.get("share", 0.0))
        self.classes = Meaning.from_json(data.get("classes", {}))
        try:
            self.classes.unpack((self.folder / "stream.meaning").read_bytes())   # векторы смысла (нет файла — до первого сна)
        except OSError:
            pass
        self._episodes_load(data)
        self.wshare = float(data.get("wshare", 0.0))
        self.wcursor = int(data.get("wcursor", 0))
        self.wepochs = int(data.get("wepochs", 0))
        self.wqueue, self.wlead = [], []     # заполнится после чтения истории: хвост в wqueue токенов
        self.wloss = data.get("wloss")
        loaded = load_weights(self.folder, self.config.w_lr, self.config.w_cands)
        if loaded is not None:
            self.weights = loaded
        self.dshare = float(data.get("dshare", 0.0))
        self.dcursor = int(data.get("dcursor", 0))
        self.depochs = int(data.get("depochs", 0))
        self.dloss = data.get("dloss")
        self.dretention = data.get("dretention")
        self._deep_load()
        self.nshare = float(data.get("nshare", 0.0))
        self.ncursor = int(data.get("ncursor", 0))
        self.nepochs = int(data.get("nepochs", 0))
        self.nloss = data.get("nloss")
        self.nretention = data.get("nretention")
        self.cshare = float(data.get("cshare", 0.0))
        self.copyable = {int(k): float(v) for k, v in data.get("copyable", {}).items()}
        self.copygate = {tuple(int(x) for x in k.split(",")): float(v)
                         for k, v in data.get("copygate", {}).items()}
        self._neuro_load()
        self._rehearse_load()
        try:
            self.history = [int(one) for one in (self.folder / "stream.history").read_text(encoding="utf-8").split()][-HISTORY:]
            waiting = max(0, min(len(self.history), int(data.get("wqueue", 0))))
            self.wqueue = self.history[len(self.history) - waiting:]   # не выученное весами до выхода
            self.wlead = self.history[:len(self.history) - waiting][-HEAD_SCAN:]
        except (OSError, ValueError):
            self.history = []
        try:
            chunk_counter = loads_count((self.folder / "stream.chunks").read_bytes())
        except OSError:
            chunk_counter = None
        if chunk_counter is not None:
            self.chunk_counter = chunk_counter
        self.steps = int(stats.get("steps", 0))
        self.tokens = int(stats.get("tokens", 0))
        self.loss = stats.get("loss")
        self.seconds = float(stats.get("seconds", 0.0))
        self.speed = stats.get("speed")
        self.heard_lines = int(stats.get("heard_lines", 0))
        self.background_steps = int(stats.get("background_steps", 0))
        self.pruned = int(stats.get("pruned", 0))


def profile(ram: bool) -> Config:
    """Какая модель: проверки (ОЗУ, флаг AGI_STREAM_TINY) — малая, иначе полная."""
    if ram or os.environ.get("AGI_STREAM_TINY"):
        return TINY
    return DEFAULT
