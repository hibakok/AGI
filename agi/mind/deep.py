# -*- coding: utf-8 -*-
"""ГЛУБОКИЙ ВЗГЛЯД УМА: трансформер «Башня» — орган ума (этап 538).

Зачем: счёт (associate.py) помнит виденное точно, векторы (embed.py) переносят
опыт на похожие формы — но ни тот, ни другой не связывают слово с далёким словом
окна и не составляют смысл фразы из отношений её слов. Это умеет только
глубокая нейронная модель: Башня (agi/stream/transformer) — стек блоков
«внимание + смесь» на машинном коде, который программа порождает сама. Прежде
она жила вне нового ума; теперь она — третий взгляд ума на «что дальше».

Устройство: поток предметов ума (слова, знаки конца, кусочки картинки и звука,
ходы и исходы) — это поток токенов Башни; предмет с номером n — строка n её
словаря. Услышанное копится в буфере (push — O(1), слух не замедляется); во сне
(learn) Башня учится окнами по cfg.ctx предметов — каждый предмет служит целью
ровно один раз. Словарь Башни растёт вместе со словарём ума: строки кончились —
Башня перестраивается большей, выученные строки и их моменты Адама переносятся.
Смещения выхода при рождении — логарифмы частот предметов (старт — не хуже
угадывания по частоте, дальше — только выученное). Ни одного рукописного
знания: орган знает, как предсказывать, а не что именно.

Потокобезопасность (этап 539): шаг учёбы, прогноз, перестройка и запись идут под
замком — нить фонового сна (deepsleep.py) учит Башню, пока главная нить диалога
спрашивает прогноз; слух (push) замка не берёт.

Кирпичики: Deep(lex, cfg, counts); push(item) — предмет в буфер учёбы и в контекст (словарь растёт сам); note(item) — только в
контекст; tail(n) -> последние n предметов потока; forecast(ctx, top) ->
[(номер, вероятность)] — что после предметов ctx; learn(budget) -> число шагов
— учёба до истечения budget секунд; fit() — подогнать строки под словарь;
to_bytes()/load_bytes() — сохранение (Башня с моментами и буфер).
"""
from __future__ import annotations

import math
import threading
import time
from array import array
from typing import Callable, List, Optional, Sequence, Tuple

from ..stream.transformer import store as tower_store
from ..stream.transformer.config import TOWER_LIVE, TowerConfig
from ..stream.transformer.model import Tower

ROWS0 = 1024          # строк словаря Башни при рождении (с запасом на первые тысячи предметов)
MARGIN = 512          # сколько пустых строк держать сверх словаря ума при перестройке
DEEP_SHARE = 0.5      # доля бюджета сна на учёбу глубины (остальное — повторение эпизодов векторами)


def _top(probs: Sequence[float], top: int) -> List[Tuple[int, float]]:
    """Самые вероятные строки: максимум и его номер ищутся C-проходами по списку
    (перебор циклом Python на 50 тыс. строк стоил бы миллисекунды каждые 8 слов)."""
    work = list(probs)
    out: List[Tuple[int, float]] = []
    for _ in range(top):
        best = max(work) if work else 0.0
        if best <= 0.0:
            break
        at = work.index(best)
        out.append((at, best))
        work[at] = -1.0
    return out


class Deep:
    """Третий взгляд ума: Башня, учащаяся на потоке предметов ума."""

    def __init__(self, lex, cfg: TowerConfig = TOWER_LIVE,
                 counts: Callable[[], dict] = None) -> None:
        self.lex = lex
        self.cfg = cfg
        self.counts = counts or (lambda: {})
        self.rows = ROWS0
        self.tower: Optional[Tower] = None     # рождается при первой нужде (сборка машинного кода — не на каждом Mind())
        self.buf = array("q")                  # услышанное, ещё не прошедшее шаг учёбы
        self.recent = array("q")               # последние предметы потока — контекст прогноза (учёба буфер не опустошает)
        self.lock = threading.RLock()         # шаг учёбы, прогноз и перестройка — по очереди (этап 539: сон идёт в своей нити)
        self.steps = 0
        self.loss: Optional[float] = None      # скользящая средняя потери окна (натуральный логарифм на предмет)
        self.rebuilds = 0
        self.fit()

    # --- словарь -------------------------------------------------------------

    def _priors(self, live: int) -> List[float]:
        """Смещения выхода — логарифмы частот предметов из счёта ума: виденные делят
        99 % массы по частотам, невиданные строки — оставшийся 1 % поровну (урок 538:
        доля 0,1 на строку при тысяче невиданных строк отдавала им 90 % массы —
        самая частая получала 0,07 вместо 0,69, и перестройка словаря проседала прогнозом)."""
        counts = self.counts()
        total = sum(counts.values())
        if not total or not counts:
            return [math.log(1.0 / live)] * live
        unknown = 0.01 * total / max(1, live - len(counts))
        return [math.log(0.99 * (counts[i] + 1e-3) / total) if i in counts else math.log(unknown / total)
                for i in range(live)]

    def _born(self) -> Tower:
        return Tower(self.rows, self.cfg, self._priors(self.rows - 4))

    @property
    def live(self) -> int:
        """Сколько предметов словаря ума помещается в строки Башни."""
        return self.rows - 4

    def fit(self) -> None:
        """Словарь ума дорос до предела строк — перестроить Башню большей."""
        while len(self.lex) > self.rows - 4:
            self._rebuild()

    def _rebuild(self) -> None:
        with self.lock:
            self._rebuild_locked()

    def _rebuild_locked(self) -> None:
        old = self.tower
        rows = max(2 * self.rows, (len(self.lex) + MARGIN + 3) & ~3)
        if old is None:
            self.rows = rows
            return
        new = Tower(rows, self.cfg, self._priors(rows - 4))
        d, du, live = self.cfg.d, self.cfg.d + 4, old.live
        for k in range(3):                     # секции одного массива: веса, m, v — у каждой свой сдвиг по числу строк
            new.p["E"][k * rows * d:k * rows * d + live * d] = old.p["E"][k * old.rows * d:k * old.rows * d + live * d]
            new.p["U"][k * rows * du:k * rows * du + live * du] = old.p["U"][k * old.rows * du:k * old.rows * du + live * du]
        for name in new.p:
            if name not in ("E", "U"):
                new.p[name][:] = old.p[name]
        new.t = old.t
        self.tower, self.rows = new, rows
        self.rebuilds += 1

    def engine(self) -> Tower:
        """Башня (рождается при первой нужде)."""
        if self.tower is None:
            self.rows = max(self.rows, (len(self.lex) + MARGIN + 3) & ~3)
            self.tower = self._born()
        return self.tower

    # --- слух и сон -----------------------------------------------------------

    def push(self, item: int) -> None:
        """Предмет потока — в буфер учёбы и в контекст; не помещается в строки — Башня перестраивается."""
        with self.lock:                       # этап 546: фоновая подача и удаление изученных окон не теряют предметы
            if item >= self.rows - 4:
                self._rebuild_locked()
            self.buf.append(item)
            self.note(item)

    def note(self, item: int) -> None:
        """Предмет только в контекст прогноза (без учёбы): так замер читает отложенный текст,
        не обучаясь на нём."""
        self.recent.append(item)
        del self.recent[:-self.cfg.ctx]

    def tail(self, n: int) -> List[int]:
        """Последние n предметов потока (до окна Башни — длиннее истории ума)."""
        return list(self.recent[-n:]) if n > 0 else []

    def forecast(self, ctx: Sequence[int], top: int = 10) -> List[Tuple[int, float]]:
        """Вероятности следующего предмета после предметов ctx (по последним cfg.ctx из них)."""
        if not ctx:
            return []
        with self.lock:                        # шаг учёбы в другой нити не оставит прогноз читать чужие буферы
            probs = self.engine().probs_last(array("q", ctx[-self.cfg.ctx:]))
        return _top(probs, top)

    def learn(self, budget: float) -> int:
        """Сон: шаги учёбы окнами по cfg.ctx + 1 предметов, пока есть что учить и не
        истёк бюджет секунд. Возвращает число шагов."""
        end = time.monotonic() + budget
        span = self.cfg.ctx + 1
        done = 0
        while len(self.buf) >= span and time.monotonic() < end:
            with self.lock:                    # один шаг под замком: между шагами главная нить спрашивает прогноз
                loss = self.engine().step(self.buf[:span])
                del self.buf[:self.cfg.ctx]
            self.loss = loss if self.loss is None else 0.98 * self.loss + 0.02 * loss
            self.steps += 1
            done += 1
        return done

    # --- диск -----------------------------------------------------------------

    def to_bytes(self) -> bytes:
        """Башня (веса, моменты, счётчик шагов), число шагов глубины и буфер — в байты."""
        with self.lock:
            tower = tower_store.dumps(self.engine())
        return len(tower).to_bytes(4, "little") + self.steps.to_bytes(4, "little") + tower + self.buf.tobytes()

    def load_bytes(self, data: bytes) -> bool:
        """Прочитать из байтов; чужие или битые байты — False (глубина остаётся новой)."""
        try:
            n = int.from_bytes(data[:4], "little")
            self.steps = int.from_bytes(data[4:8], "little")
            self.tower = tower_store.loads(data[8:8 + n])
            self.buf = array("q")
            self.buf.frombytes(data[8 + n:])
            self.recent = array("q", self.buf[-self.cfg.ctx:])   # контекст — хвост не выученного
        except (ValueError, IndexError):
            self.tower, self.steps = None, 0
            return False
        self.rows, self.cfg = self.tower.rows, self.tower.cfg
        self.fit()
        return True
