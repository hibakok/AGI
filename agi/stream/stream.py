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
Stream.status_line.
"""
from __future__ import annotations

import json
import os
import random
import time
from pathlib import Path
from math import log
from typing import Dict, List, Optional, Tuple

from .background import Background
from .chunks import Chunks
from .config import DEFAULT, TINY, Config
from .counter import Counter
from .cstore import dumps as dumps_count, loads as loads_count
from .cstore import load as load_count, save as save_count
from .tokens import (AGENT_ID, BEGIN_ID, END_ID, EVENT_ID, FILE_ID, PAD_ID,
                     USER_ID, Vocab)

SEED = 20261229
FORBID = (PAD_ID, USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID)
MIN_TRAIN = 3
MAX_GEN = 24
HISTORY = 65536      # сколько последних токенов опыта помнит «сон»
SURE_FLOOR = 0.05    # ниже этой вероятности порождение молчит
GROW_EVERY = 20      # шагов сна между рождениями кусочков
PROFILE = "count"    # маркер профиля модели в файле данных


class Stream:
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
        return ([USER_ID] + self.vocab.encode(text)
                + [END_ID, AGENT_ID])[:self.config.window - 1]

    def turn(self, user_text: str, agent_text: str) -> Optional[float]:
        """Услышать оборот целиком и учиться: -> средняя потеря оборота."""
        ids = ([USER_ID] + self.vocab.encode(user_text)
               + [END_ID, AGENT_ID] + self.vocab.encode(agent_text)
               + [END_ID])
        return self._hear(ids, every=1)

    def text(self, material: str) -> List[float]:
        """Услышать материал (файл, книга): счёт без замера — быстро и целиком."""
        self._hear([FILE_ID] + self.vocab.encode(material), every=0)
        return []

    def _hear(self, ids: List[int], every: int) -> Optional[float]:
        """Токены в поток: счёт; при every > 0 — замер потери каждого токена."""
        if not ids:
            return None
        self.vocab.count(ids)
        self.tokens += len(ids)
        self._remember(ids)
        self.flow = (self.flow + ids)[-self.config.window:]
        began = time.monotonic()
        loss = self.counter.learn(ids, measure=every > 0, every=every)
        self._chunk(ids)
        spent = time.monotonic() - began
        self.steps += 1
        if loss is not None:
            self._count(loss / len(ids), len(ids), spent)
        else:
            self._timing(len(ids), spent)
            self.dirty = True
        return loss / len(ids) if loss is not None else None

    def _chunk(self, ids: List[int]) -> None:
        """Второй взгляд: новые токены входят в поток элементов и кусочный счёт."""
        chunks = self.chunks
        tail = self.items[-2:]
        flat = [t for item in tail for t in chunks.expand(item)]
        fresh = chunks.encode(flat + ids)
        self.items = (self.items[:-len(tail)] + fresh)[-HISTORY:]
        chunks.learn_pairs(fresh)
        self.chunk_counter.learn(fresh)

    def _rebuild(self) -> None:
        """После рождения кусочков: история перекодируется, кусочный счёт — заново."""
        self.items = self.chunks.encode(self.history)[-HISTORY:]
        self.chunks.pairs = {}
        self.chunks.learn_pairs(self.items)      # пары нового потока — корм вложенных кусков
        self.chunk_counter = Counter(self.config.chunk_order, self.config.alpha)
        self.chunk_counter.learn(self.items)

    def _chunk_start(self, tokens: Optional[List[int]] = None) -> None:
        """Начать кусочный взгляд на границе элементов: контекст — последние элементы.

        tokens None — живой поток элементов (порождение после услышанного);
        иначе токены перекодируются (замер на окне истории).
        """
        items = (self.items if tokens is None else
                 self.chunks.encode(tokens[-256:]) if tokens else [])
        self._view_items = items[-self.config.chunk_order:]
        self._view_cands = self.chunk_counter.heads(
            self.chunk_counter.hashes(self._view_items), limit=64) if items else []
        self._view_prefix: Tuple[int, ...] = ()

    def _chunk_step(self, sym: int) -> float:
        """Вероятность токена sym по кусочному взгляду (0 — взгляд такого не предсказывал).

        На границе суммируются все элементы-кандидаты с таким первым токеном;
        внутри куска кандидаты фильтруются по уже сказанному префиксу.
        """
        prefix = self._view_prefix
        hits = [(item, prob) for item, prob in self._view_cands
                if self.chunks.expand(item)[len(prefix):len(prefix) + 1] == [sym]]
        total = sum(prob for _, prob in hits)
        if not hits:
            self._view_items = (self._view_items + [sym])[-self.config.chunk_order:]
            self._view_cands = self.chunk_counter.heads(
                self.chunk_counter.hashes(self._view_items), limit=64)
            self._view_prefix = ()
            return 0.0
        grown = prefix + (sym,)
        left = [(item, prob) for item, prob in hits if len(self.chunks.expand(item)) > len(grown)]
        if left:
            self._view_cands = left
            self._view_prefix = grown
        else:
            self._view_items = (self._view_items + [hits[0][0]])[-self.config.chunk_order:]
            self._view_cands = self.chunk_counter.heads(
                self.chunk_counter.hashes(self._view_items), limit=64)
            self._view_prefix = ()
        return total

    def _remember(self, ids: List[int]) -> None:
        """Помнить опыт для «сна»; старое сверх HISTORY забывается."""
        self.history.extend(ids)
        if len(self.history) > 2 * HISTORY:
            del self.history[:len(self.history) - HISTORY]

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
        """Один шаг «сна» в паузе: окно старого опыта -> потеря удержания.

        Опыта меньше окна — None (спать не из чего). Память превышает
        бюджет — редкие узлы срезаются (память модели остаётся в среде
        среднего ПК, а предсказание держится на частых контекстах).
        """
        need = self.config.window
        if len(self.history) < need:
            return None
        start = self.rng.randrange(len(self.history) - need)
        lead = self.history[max(0, start - self.config.order):start]
        loss = self.counter.loss(self.counter.hashes(lead),
                                 self.history[start:start + need]) / need
        self.retention = loss if self.retention is None else 0.9 * self.retention + 0.1 * loss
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
                self.dirty = True
        self._learn_share()
        budget = self.config.nodes
        if self.counter.nodes() > budget:
            self.pruned += self.counter.prune(budget * 3 // 4)
            self.dirty = True
        self.background_steps += 1
        self.steps += 1
        return loss

    def _learn_share(self) -> None:
        """Выучить вес кусочного взгляда: чья потеря на последнем окне сна меньше."""
        if not self.chunks.size():
            self.share = 0.0
            return
        need = self.config.window
        if len(self.history) < need:
            return
        start = self.rng.randrange(len(self.history) - need)
        window = self.history[start:start + need]
        lead = self.history[max(0, start - self.config.order):start]
        token_loss = self.counter.loss(self.counter.hashes(lead), window) / need
        chunk_loss = self._chunk_loss(start, window) / need
        weight = 1.0 / (1.0 + pow(2.718281828, min(50.0, chunk_loss - token_loss)))
        self.share = weight if self.share == 0.0 else 0.9 * self.share + 0.1 * weight

    def _chunk_loss(self, start: int, window: List[int]) -> float:
        """Потеря кусочного взгляда на окне истории (контекст — токены перед окном)."""
        lead = self.history[max(0, start - 256):start]
        self._chunk_start(lead)
        out = 0.0
        for sym in window:
            out -= _log(self._chunk_step(sym))
            lead = (lead + [sym])[-256:]
        return out

    def forecast(self, ctx: List[int], max_len: int = MAX_GEN):
        """Породить продолжение: (номера, вероятности, был ли конец) или None.

        Вероятность слова — смесь токенного взгляда и кусочного (вес
        кусочного выучен во сне): p = p_ток · (1 − share·Σp_кус) + share·p_кус.
        """
        if self.steps == 0:
            return None
        hashes = self.counter.hashes(ctx)
        ids: List[int] = []
        probs: List[float] = []
        self._chunk_start()
        for _ in range(min(max_len, MAX_GEN)):
            heads = dict(self.counter.heads(hashes, limit=16))
            best = None
            for sym in sorted(heads, key=heads.get, reverse=True)[:8]:
                if sym in FORBID:
                    continue
                prob = heads[sym]
                if self.share > 0.01:
                    extra = self._chunk_peek(sym)
                    prob = prob * (1.0 - self.share * min(1.0, extra[1])) + self.share * extra[0]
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
        return self.counter.loss(self.counter.hashes(lead), ids) / len(ids)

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

    def status_line(self) -> str:
        """Одна строка состояния для «статус»."""
        loss = "—" if self.loss is None else "{:.2f}".format(self.loss)
        back = " (в паузах между репликами {})".format(
            self.background_steps) if self.background_steps else ""
        chunks = ", кусочки {} (покрытие {:.0%})".format(
            self.chunks.size(), self.chunks.covered(self.items)) if self.chunks.size() else ""
        return ("токенов услышано {}, слов в словаре {}, шагов {}{}, "
                "потеря {} (перплексия {:.0f}), узлы памяти {}{}".format(
                    self.tokens, self.vocab.words(), self.steps, back, loss,
                    pow(2.718281828, self.loss) if self.loss is not None else 0.0,
                    self.counter.nodes() + self.chunk_counter.nodes(), chunks))

    def _stats(self) -> dict:
        return {"profile": PROFILE, "tokens": self.tokens, "steps": self.steps,
                "loss": self.loss, "seconds": self.seconds, "speed": self.speed,
                "heard_lines": self.heard_lines,
                "background_steps": self.background_steps, "pruned": self.pruned}

    def save(self) -> None:
        """Записать модель в папку данных (словарь и статистика — json, счёт — свой формат)."""
        if self.folder is None:
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / "stream.json").write_text(
            json.dumps({"vocab": self.vocab.to_json(), "stats": self._stats(),
                        "chunks": self.chunks.to_json(), "share": self.share},
                       ensure_ascii=False), encoding="utf-8")
        save_count(self.folder, self.counter)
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


def _log(prob: float) -> float:
    """Логарифм с полом: нулевая вероятность — не бесконечность, а честный штраф."""
    return log(max(prob, 1e-9))


def profile(ram: bool) -> Config:
    """Какая модель: проверки (ОЗУ, флаг AGI_STREAM_TINY) — малая, иначе полная."""
    if ram or os.environ.get("AGI_STREAM_TINY"):
        return TINY
    return DEFAULT


def turns_of(lines: List[str], skip=frozenset()) -> List[Tuple[str, str]]:
    """Обороты «фраза человека, ответ программы» из строк журнала.

    Обороты, чья реплика начинается словом из skip (команды), не
    берутся: вывод команд — не речь, модель не учится говорить
    «статусом».
    """
    turns: List[Tuple[str, str]] = []
    pending: Optional[str] = None
    for line in lines:
        marker = "] П: "
        if marker in line:
            text = line.split(marker, 1)[1]
            pending = None if text.split(" ")[0] in skip else text
            continue
        marker = "] А: "
        if marker in line and pending is not None:
            turns.append((pending, line.split(marker, 1)[1]))
            pending = None
    return turns
