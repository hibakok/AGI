# -*- coding: utf-8 -*-
"""Поток опыта: фасад предсказывающей модели.

Всё, что переживает система, приходит сюда номерами токенов и учит
ОДНУ модель предсказывать следующий токен. Обучение — каждый оборот
и каждый фрагмент текста, шаг Адама на последнее окно (окно несёт
и прошлые обороты — модель видит разговор целиком). Никаких команд
и режимов: услышанное и сказанное само становится опытом.

Вход — текст реплики, ответ, материал; выход — потеря (число) или
порождение (номера и вероятности), статистика. Функция — единственная
точка, через которую опыт течёт в модель.

Кирпичики: Stream.turn (реплика + ответ -> потеря), Stream.text
(материал -> потери), Stream.replay_step (случайное окно истории ->
потеря; корм фоновой учёбы), Stream.background (рабочий поток пауз),
Stream.context (фраза -> номера контекста),
Stream.forecast (контекст -> номера, вероятности), Stream.ready
(опыт достаточен?), Stream.consolidate (журнал -> потери в бюджет
времени), Stream.save/load/flush, Stream.status_line.
"""
from __future__ import annotations

import os
import random
import time
from pathlib import Path
from typing import List, Optional, Tuple

from .background import Background
from .config import DEFAULT, TINY, Config
from .grads import Adam
from .model import Net
from .store import load, save, weights_into
from .tokens import (AGENT_ID, BEGIN_ID, END_ID, EVENT_ID, FILE_ID, PAD_ID,
                     USER_ID, Vocab)
from .train import train_window

SEED = 20261229
FORBID = (PAD_ID, USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID)
MIN_TRAIN = 3
MAX_GEN = 24
HISTORY = 65536      # сколько последних токенов опыта помнит фоновая учёба


class Stream:
    """Предсказывающая модель над потоком опыта."""

    def __init__(self, config: Config = DEFAULT,
                 folder: Optional[Path] = None) -> None:
        self.config = config
        self.folder = Path(folder) if folder else None
        self.vocab = Vocab(config)
        self.rng = random.Random(SEED)
        self.net: Optional[Net] = None
        self.opt: Optional[Adam] = None
        self.tokens = 0
        self.steps = 0
        self.loss: Optional[float] = None
        self.seconds = 0.0
        self.speed: Optional[float] = None   # токенов обучения в секунду
        self.heard_lines = 0            # строк журнала, уже перечитанных при стартах
        self.flow: List[int] = []
        self.history: List[int] = []      # последние токены опыта (корм фоновой учёбы)
        self.background_steps = 0        # шагов, сделанных в паузах между репликами
        self.background = Background(self)
        self.dirty = False
        if self.folder:
            self.load()

    def _ensure(self) -> None:
        """Сеть и оптимизатор создаются при первом шаге, словарь достраивается."""
        if self.net is None:
            self.net = Net(self.config, self.vocab.size(), self.rng)
            self.net.vocab_prior = self.vocab
            self.opt = Adam(self.net.params, self.net.emb,
                            self.config.lr, self.config.clip, self.net.bias)
        self.net.emb.grow(self.vocab.size(), self.rng)

    def context(self, text: str) -> List[int]:
        """Номера контекста для ответа на фразу: маркер человека, слова, конец."""
        return ([USER_ID] + self.vocab.encode(text)
                + [END_ID, AGENT_ID])[:self.config.window - 1]

    def turn(self, user_text: str, agent_text: str) -> Optional[float]:
        """Услышать оборот целиком и учиться: -> потеря шага."""
        ids = ([USER_ID] + self.vocab.encode(user_text)
               + [END_ID, AGENT_ID] + self.vocab.encode(agent_text)
               + [END_ID])
        return self._hear(ids)

    def text(self, material: str) -> List[float]:
        """Услышать материал (файл, книга): окна контекста, шаг на каждое."""
        self._ensure()
        words = self.vocab.encode(material)
        room = self.config.window - 1
        self.vocab.count(words)
        self.tokens += len(words)
        losses: List[float] = []
        for start in range(0, len(words), room):
            head = FILE_ID if start == 0 else BEGIN_ID
            window = [head] + words[start:start + room]
            self._remember(window)
            self.flow = (self.flow + window)[-self.config.window:]
            losses.append(self._train(self.flow[-self.config.window:]))
        return losses

    def _hear(self, ids: List[int]) -> Optional[float]:
        """Токены в поток; шаг обучения последним окном."""
        self._ensure()
        self.vocab.count(ids)
        self.tokens += len(ids)
        self._remember(ids)
        self.flow.extend(ids)
        self.flow = self.flow[-self.config.window:]
        if len(self.flow) < MIN_TRAIN + 1:
            return None
        return self._train(self.flow[-self.config.turn_window:])

    def _train(self, window: List[int]) -> float:
        """Шаг обучения окном; статистика шага."""
        self._ensure()
        began = time.monotonic()
        loss = train_window(self.net, self.opt, window, self.vocab,
                           self.rng, self.config.negatives)
        spent = time.monotonic() - began
        self._count(loss, len(window) - 1, spent)
        return loss

    def _count(self, loss: float, count: int, spent: float) -> None:
        """Статистика шага: бегущая потеря, секунды, скорость."""
        self.steps += 1
        self.loss = loss if self.loss is None else 0.9 * self.loss + 0.1 * loss
        self.seconds += spent
        speed = count / spent if spent > 0 else None
        if speed:
            self.speed = speed if self.speed is None else 0.9 * self.speed + 0.1 * speed
        self.dirty = True

    def replay_step(self) -> Optional[float]:
        """Один шаг фоновой учёбы: случайное окно из истории опыта -> потеря.

        Опыта меньше окна — None (учиться не из чего). Шаг считается тем
        же обучением, что и оборот, и отмечается отдельно.
        """
        need = self.config.window
        if len(self.history) < need:
            return None
        start = self.rng.randrange(len(self.history) - need + 1)
        loss = self._train(self.history[start:start + need])
        self.background_steps += 1
        return loss

    def _remember(self, ids: List[int]) -> None:
        """Помнить опыт для фоновой учёбы; старое сверх HISTORY забывается."""
        self.history.extend(ids)
        if len(self.history) > 2 * HISTORY:
            del self.history[:len(self.history) - HISTORY]

    def forecast(self, ctx: List[int], max_len: int = MAX_GEN):
        """Породить продолжение: (номера, вероятности, был ли конец) или None."""
        if self.net is None or self.steps == 0:
            return None
        max_len = min(max_len, self.config.window // 2)
        return self.net.generate(ctx, max_len, END_ID, FORBID,
                                 self.vocab.speakable())

    def ready(self) -> bool:
        """Опыта достаточно для честного ответа предсказанием?"""
        return self.net is not None and self.steps > 0

    def consolidate(self, turns: List[Tuple[str, str]], budget: float) -> Tuple[int, int]:
        """Перечитать обороты журнала ПОЛНЫМИ окнами в бюджет секунд.

        Возвращает (число шагов, число оборотов, вошедших в поток): копим
        обороты в поток и учим окно целиком (человек ждёт не дольше
        бюджета); второе число меньше длины списка — бюджет кончился,
        хвост ждёт следующего старта.
        """
        if not turns or budget <= 0:
            return 0, 0
        deadline = time.monotonic() + budget
        window = self.config.window
        done = 0
        fed = 0
        for user_text, agent_text in turns:
            if fed and time.monotonic() > deadline:
                break
            fed += 1
            ids = ([USER_ID] + self.vocab.encode(user_text) + [END_ID]
                   + [AGENT_ID] + self.vocab.encode(agent_text) + [END_ID])
            self.vocab.count(ids)
            self.tokens += len(ids)
            self._remember(ids)
            self.flow = (self.flow + ids)[-window:]
            if len(self.flow) >= window - 1:
                self._train(self.flow)
                done += 1
        return done, fed

    def status_line(self) -> str:
        """Одна строка состояния для «статус»."""
        loss = "—" if self.loss is None else "{:.2f}".format(self.loss)
        back = " (в паузах между репликами {})".format(
            self.background_steps) if self.background_steps else ""
        return ("токенов услышано {}, слов в словаре {}, шагов обучения {}{}, "
                "потеря {}".format(self.tokens, self.vocab.words(),
                                   self.steps, back, loss))

    def _stats(self) -> dict:
        return {"tokens": self.tokens, "steps": self.steps, "loss": self.loss,
                "seconds": self.seconds, "speed": self.speed,
                "heard_lines": self.heard_lines,
                "background_steps": self.background_steps}

    def save(self) -> None:
        """Записать модель в папку данных."""
        if self.folder is None:
            return
        save(self.folder, self.config, self.vocab, self.net, self.steps,
             self._stats())
        self.dirty = False

    def flush(self) -> None:
        """Ленивая запись: только если было обучение."""
        if self.dirty:
            self.save()

    def load(self) -> None:
        """Прочитать модель из папки данных (нет файла — пустая)."""
        vocab, step, stats, flat = load(self.folder, self.config)
        self.vocab = vocab
        self.steps = int(stats.get("steps", step))
        self.tokens = int(stats.get("tokens", 0))
        self.loss = stats.get("loss")
        self.seconds = float(stats.get("seconds", 0.0))
        self.speed = stats.get("speed")
        self.heard_lines = int(stats.get("heard_lines", 0))
        self.background_steps = int(stats.get("background_steps", 0))
        if flat is None:
            return
        self._ensure()
        if weights_into(self.net, flat):
            self.opt.load_state({"step": step})
        else:
            self.net = self.opt = None
            self.steps = 0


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
