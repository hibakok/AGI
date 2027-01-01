# -*- coding: utf-8 -*-
"""Шов БАШНИ в Поток: живой взгляд, учёба во сне, доля в смеси, запись на диск (этап 499; живой опыт — этап 501).

Башня — «Глубокий Поток» (agi/stream/transformer/): декодер-трансформер, единственный
обучаемый взгляд с настоящей глубиной. Здесь она встраивается в живой контур тем же
образом, что Мотор и Внимание: фасад Stream наследует эти методы.

ЖИВОЙ ОПЫТ (этап 501). Рана по коду: работники многоядерного сна (по умолчанию на любом
ПК с двумя и более ядрами) брали окна ТОЛЬКО из history (последние 65–131 тыс. токенов)
и ходили по ним кругами; резервуар репетиций читала лишь однопоточная ветвь. При потоке
из сети (~1600 т/с) окно проходит за 40 с — через день жизни Башня знала бы только
последние минуты: лабораторная кривая «опыт → качество» для живой программы
недостижима (замер ≠ программа — та же рана, что у Коры до этапа 488). Лечение — ОДНО
правило состава круга для одной нити и для работников:
1) СВЕЖЕЕ: курсор первого прохода по истории идёт вперёд и НИКОГДА не кружит — каждый
   токен впервые виден ровно раз; на первом проходе меряется потеря ДО учёбы (честная
   мера новых токенов) и по ней учится доля в смеси;
2) РЕПЕТИЦИЯ: остаток мощности — блоки СВОЕГО резервуара Башни (trehearse; тот же
   класс rehearse.Reservoir: приоритет — УЧЕБНЫЙ ПРОГРЕСС Башни и давность); уходящие из
   истории блоки кормят ОБА резервуара — Коры и Башни (у взгляда своя мера того, что
   повторять ЕМУ); блок репетируется окнами ЦЕЛИКОМ;
3) СЛЕПОЙ КРУГ по истории — только остатком мощности, когда резервуар не заполняет круг
   (молодая программа), отдельным курсором tlap: первый проход не сбивается.
Работник возвращает прогресс каждого блока репетиции (потеря до шага — даром из step();
после круга — один прямой ход на блок) — главный заносит его в резервуар.
Ни ключевых слов, ни команд: что повторять, решает мера прогресса.

НИТЬ КРУГА (этап 504). Рана по коду: круг работников обслуживался шагом сна — раз в шаг
(живой шаг ~4,5 с), при круге работника 2,7 с работник простаивал ~40 %. Теперь круг
обслуживает своя нить (Background._tower_loop → tower_turn, до 50 опросов в секунду), а
шаг сна при живой нити круг не трогает. Общие данные (история и её обрезка, резервуар
Башни, веса Башни, сохранение на диск) — под замком _tlock.
ЖИВОЙ ШАГ (этап 522). Рана по коду: живой оборот диалога доходил до Башни лишь когда круг
работников (пауза диалога) доставал очередь оборотов; шаг делал ОДИН работник, и среднее
весов оставляло от него 1/k (k — число работников): на 8-ядерном ПК живой урок весил 1/7
любого окна Википедии, а при быстрой печати или без пауз не доходил вовсе. Теперь окна
оборота шагаются ГЛАВНОЙ НИТЬЮ В МОМЕНТ ОБОРОТА (stream.turn -> _tower_live): чему научили
сейчас — модель знает уже на следующем обороте, без сна и работников. Если в этот момент
круг работников шёл, окно встаёт в очередь повтора tredo: работники начали круг со СТАРЫХ
весов, и их среднее затёрло бы шаг главной нити — поэтому после среднего главный ПОВТОРЯЕТ
живой шаг (среднее ПЛЮС живой шаг). Потеря живого окна не мерится (мера свежести — только
первый проход), в резервуар окно не пишется (уходящие из истории блоки кормят его сами).
Состояние: tower (модель), tretention (потеря сна ДО учёбы на первом проходе), tshare
(доля в смеси — учится по потерям), tcursor (первый проход по истории), tlap (слепой
круг), tepochs (слепых кругов), trehearse (резервуар Башни — рождается и кормится в
rehearsemix.py), ttokens и tspeed (выучено токенов, скорость), tredo (очередь повтора живых
шагов — этап 522), tlive_steps (живых шагов за встречу — мера «учится во время диалога»).

Строки Башни (этап 509 — открытый словарь): слова с номерами ниже vocab_max, затем
куски подслов (subwords.py; слово без своего номера режется на них ещё при кодировании
текста), затем одна строка «неизвестное слово» и 4 строки набивки.
ГОЛОС (этап 510): tower_say — продолжение контекста силами одной Башни (слова и куски).
Кирпичики: _tower_init, _tower_span/_tower_priors (число строк и стартовые частоты),
_tower_rows (номера -> строки), _tower_windows (блок -> окна),
_tower_sleep (шаг сна одной нити), tower_wake / tower_sleep_end (работники),
tower_served / tower_turn (нить круга — этап 504), _tower_live / _tower_redo (живой шаг
главной нити и его повтор после слияния — этап 522),
_tower_pool_turn, _tower_jobs / _tower_fresh / _tower_recall / _tower_take / _tower_lap
(состав круга; обороты с человеком — гарантированная доля, этап 505), _tower_merge, _learn_tshare, _tower_view (контекст, кандидаты ->
вероятности), _tower_line (строка «статуса»), _tower_save/_tower_load.
"""
from __future__ import annotations

import math
import threading
import time
from array import array
from collections import deque
from typing import Dict, List, Optional, Tuple

from . import towerpool
from .subwords import SUB_BASE
from .tokens import END_ID
from .transformer.grow import grow
from .transformer.speak import speak
from .transformer import store as tstorage
from .transformer import Tower

NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError)
LAP = -1      # слот окна слепого круга по истории: не репетиция — в резервуар ничего не заносится
REDO_MAX = 64  # потолок очереди повтора живых шагов (окна; старшие уходят, если круг всё идёт)
TRIES = 4     # попыток выбора на каждое требуемое окно репетиции (блоки круга — разные)
TALK_SHARE = 8   # доля репетиций ОБОРОТОВ С ЧЕЛОВЕКОМ: каждое восьмое окно круга (этап 505)


class TowerMix:
    """Примесь фасада: всё, что соединяет Башню с потоком опыта."""

    def _tower_init(self) -> None:
        """Создать Башню заданного размера; смещения выхода — логарифмы частот (старт «угадыванием по частоте»)."""
        self.tower = Tower(self._tower_span(), self.config.tower, self._tower_priors())
        self.tshare = 0.0
        self.tretention: Optional[float] = None
        self.tcursor = self.config.tower.ctx        # первый проход по истории: курсор без круга (этап 501)
        self.tlap = 0                               # курсор слепого круга (этап 501)
        self.tepochs = 0
        self.ttokens = 0
        self.tspeed: Optional[float] = None
        self._tower_pool = None             # работники сна (этап 499) или None
        self._tower_pool_off = False        # работников не будет (выключено или недоступны)
        self._tower_job_tokens = 0          # токенов в круге работников
        self._tower_other: Optional[float] = None   # лучший соперник на последнем окне сна (для доли при сборе)
        self._tlock = threading.RLock()   # этап 504: общее у нити круга Башни и шага сна (история, резервуар, веса башни)
        self.tredo = deque()    # этап 522: окна живых оборотов, шагнутых главной нитью во время круга работников, — повтор после слияния
        self.tlive_steps = 0    # этап 522: живых шагов главной нити за встречу
        self.tpractice_steps = 0   # этап 526: шагов практики самошколы за встречу

    def _tower_span(self) -> int:
        """Число строк Башни: слова с номерами ниже vocab_max, куски подслов (этап 509), строка
        «неизвестное слово» и 4 строки набивки (модель считает живыми все, кроме последних четырёх)."""
        return self.config.vocab_max + self.vocab.pieces.total() + 1 + 4

    def _tower_priors(self) -> List[float]:
        """Стартовые смещения выхода Башни — логарифмы частот: слова — свои, куски подслов и
        «неизвестное слово» — редкий класс поровну на каждую строку."""
        counts = self._motor_counts()                 # частоты слов и редкого класса (последний)
        n = self.vocab.pieces.total() + 1
        total = sum(counts) + 0.1 * (len(counts) + n - 1)
        out = [math.log((c + 0.1) / total) for c in counts[:-1]]
        share = math.log((counts[-1] / n + 0.1) / total)
        return out + [share] * n

    def _tower_rows(self, ids: List[int]) -> array:
        """Номера токенов -> строки Башни: слово с номером ниже vocab_max — своя строка; кусок
        подслова (этап 509) — строка vocab_max + номер куска; иное (слово сверх потолка, корзина
        прежних версий) — строка «неизвестное слово»."""
        base, span = self.config.vocab_max, self.vocab.pieces.total()
        return array("q", [i if i < base else (base + i - SUB_BASE if SUB_BASE <= i < SUB_BASE + span
                                                else base + span) for i in ids])

    def _tower_live(self, ids: List[int], live: bool = True, lead: Optional[List[int]] = None,
                   ground: Optional[List[int]] = None) -> int:
        """Живой оборот диалога (этап 522): окна оборота — СИНХРОННЫЙ ШАГ главной нити в момент
        оборота (потеря окна до шага — даром из step; не мерится и в резервуар не пишется).
        Если круг работников идёт — окно встаёт и в очередь повтора tredo: после среднего
        весов главный повторит шаг (_tower_redo), иначе среднее затёрло бы живой шаг.
        ground (этап 550) — заземление (<ф> факты) ВПЕРЕДИ оборота. -> шагнуто окон (0 — авария)."""
        ctx = self.config.tower.ctx
        before = self.history[-ctx:] if lead is None else list(lead)
        if ground:
            before = before[-(ctx - len(ground)):] + list(ground) if len(ground) < ctx else list(ground)[-ctx:]
        try:
            windows = self._tower_windows(before, ids)
        except (MemoryError, ValueError, IndexError):
            return 0
        pool = self._tower_pool
        done = 0
        with self._tlock:
            for seq in windows:
                if pool is not None and pool.busy():
                    self.tredo.append(seq)
                    while len(self.tredo) > REDO_MAX:
                        self.tredo.popleft()
                try:
                    self.tower.step(seq)
                except NUMERIC:
                    break
                done += 1
                self.ttokens += len(seq) - 1
                self.tlive_steps += live      # live=False — шаг практики самошколы (этап 526), не диалога
            if done:
                self.dirty = True
        return done

    def _tower_redo(self) -> None:
        """Повтор живых шагов после среднего весов (этап 522; зовётся под _tlock из _tower_merge):
        окна оборотов, шагнутых главной нитью пока круг шёл, — шагом с той же логикой (веса и
        моменты — уже средние работников; счётчик шагов растёт внутри step). Авария шага — окно
        молча пропускается."""
        while self.tredo:
            seq = self.tredo.popleft()
            try:
                self.tower.step(seq)
            except NUMERIC:
                continue
            self.ttokens += len(seq) - 1

    def _tower_windows(self, lead: List[int], win: List[int]) -> List[array]:
        """Блок репетиции (lead — контекст перед блоком, win — окно блока) -> окна по ctx целей
        ЦЕЛИКОМ: окно k несёт ctx целей win[k·ctx … (k+1)·ctx) и ctx входов перед ними (первое
        опирается на конец lead) — каждый токен блока становится целью ровно раз."""
        ctx = self.config.tower.ctx
        seq = self._tower_rows(list(lead) + list(win))
        base = len(lead)
        ends = list(range(ctx, len(win) + 1, ctx))
        if not ends or ends[-1] != len(win):
            ends.append(len(win))      # этап 510: хвост блока короче ctx — тоже окно целей (прежде не учился)
        return [seq[max(0, base + end - ctx - 1): base + end] for end in ends]

    # ---- состав круга (этап 501): свежее -> репетиция -> слепой круг ----

    def _tower_fresh(self, want: int) -> List[Tuple[array, Optional[int]]]:
        """Свежие окна первого прохода: курсор tcursor идёт по истории вперёд и НИКОГДА не кружит —
        каждый токен впервые виден Башней ровно раз. -> [(окно, None)] (пусто — проход окончен,
        ждём новой истории)."""
        ctx = self.config.tower.ctx
        start = self.tcursor
        room = (len(self.history) - start - ctx) // ctx
        if room <= 0:
            return []
        n = min(want, room)
        self.tcursor = start + n * ctx
        return [(self._tower_rows(self.history[start + i * ctx: start + (i + 1) * ctx + 1]), None)
                for i in range(n)]

    def _tower_recall(self, need: int) -> List[Tuple[array, int]]:
        """Репетиция: блоки СВОЕГО резервуара по приоритету (учебный прогресс + давность), каждый —
        окнами целиком; в одном круге блок не повторяется. Этап 505: обороты с человеком получают
        гарантированную долю — need // TALK_SHARE окон круга ЦЕЛИКОМ блоками (в шаге одной нити —
        каждый TALK_SHARE-й шаг), выбор среди них — тем же правилом (pick_talk). -> [(окно, слот)]."""
        quota = need // TALK_SHARE
        if self.trehearse.talk and need < TALK_SHARE and self.background_steps % TALK_SHARE == 0:
            quota = 1
        out = self._tower_take(quota, self.trehearse.pick_talk, cut=quota == 1) if quota else []   # шаг нити — одно окно
        return out + self._tower_take(need - len(out), self.trehearse.pick, {slot for _, slot in out})

    def _tower_take(self, want: int, picker, seen=None, cut: bool = True) -> List[Tuple[array, int]]:
        """До want окон репетиций выбирателем picker (турнир по всем блокам или только по оборотам
        с человеком); блок — окнами целиком, без повтора блока в круге; cut — последний блок
        обрезан до want (иначе вошедший блок целиком)."""
        out, seen, tries = [], set() if seen is None else seen, 0
        while len(out) < want and tries < TRIES * want + TRIES:
            tries += 1
            picked = picker(self.background_steps)
            if picked is None:
                break
            lead, win, slot = picked
            if slot in seen:
                continue
            seen.add(slot)
            windows = [(w, slot) for w in self._tower_windows(lead, win)]
            out += windows[:want - len(out)] if cut else windows
        return out

    def _tower_lap(self, need: int) -> List[Tuple[array, int]]:
        """Слепой круг по истории отдельным курсором tlap — остатком мощности, когда резервуар не
        заполняет круг (молодая программа): первый проход (tcursor) не сбивается.
        -> [(окно, LAP)]."""
        ctx = self.config.tower.ctx
        if need <= 0:
            return []
        start = self.tlap
        if (len(self.history) - start - ctx) // ctx <= 0:
            start, self.tepochs = 0, self.tepochs + 1
        n = min(need, (len(self.history) - start - ctx) // ctx)
        if n <= 0:
            return []
        self.tlap = start + n * ctx
        return [(self._tower_rows(self.history[start + i * ctx: start + (i + 1) * ctx + 1]), LAP)
                for i in range(n)]

    def _tower_jobs(self, want: int, mix: bool = False) -> Tuple[List[List[array]], List[List[int]]]:
        """Окна круга: -> (окна по работникам, слоты по окнам). Слот окна: None — свежее (первый
        проход), LAP — слепой круг, число — блок репетиции (работник вернёт его прогресс).
        Порядок: свежие -> репетиция -> слепой круг (живой оборок с этапа 522 шагается главной
        нитью в момент оборота — в круге его окон нет).
        mix (одна нить): с долей rehearse_share
        репетиция идёт ПЕРВОЙ — иначе при подаче быстрее потребления первый проход отстаёт
        навсегда и ушедшие в резервуар блоки (в том числе невиденные) не повторяются никогда."""
        with self._tlock:      # этап 504: состав круга читает историю, курсоры и резервуар — одним махом с обрезкой и кормом
            rehearse_first = mix and self.trehearse.size() and self.rng.random() < self.config.rehearse_share
            order = (self._tower_recall, self._tower_fresh) if rehearse_first else (self._tower_fresh, self._tower_recall)
            items = []
            for part in order:
                items += part(want - len(items))
            items += self._tower_lap(want - len(items))
        per = max(1, towerpool.POOL_TOKENS // self.config.tower.ctx)
        chunks = [items[i:i + per] for i in range(0, len(items), per)]
        return [[w for w, _ in c] for c in chunks], [[s for _, s in c] for c in chunks]

    def _tower_sleep(self, loss_count: float, loss_weights: Optional[float]) -> None:
        """Шаг сна одной нитью: одно окно состава круга (свежее -> репетиция -> слепой круг); на
        первом проходе — потеря ДО учёбы (честная мера новых токенов) и доля в смеси по ней;
        репетиция — прогресс блока в резервуар. Круг с работниками — _tower_pool_turn."""
        self._tower_other = loss_count if loss_weights is None else min(loss_count, loss_weights)
        pool = self._tower_pool
        if pool is not None:
            if not self.background.tower_serving():   # этап 504: круг обслуживает своя нить; здесь — лишь если её нет (авария)
                self._tower_pool_turn(pool)
            return
        self._tower_grow()                                   # этап 512: рост и в одной нити — между шагами
        jobs, slots = self._tower_jobs(1, mix=True)
        if not jobs:
            return
        seq, slot = jobs[0][0], slots[0][0]
        ctx = self.config.tower.ctx
        try:
            t0 = time.process_time()
            before = self.tower.step(seq)                # потеря окна ДО шага — даром из step
            after = self.tower.loss(seq) if slot is not None and slot >= 0 else None
            spent = time.process_time() - t0
        except NUMERIC:
            return
        if slot is None:
            self.tretention = self._ema(self.tretention, before)
            if self._tower_other is not None:
                self._learn_tshare(self.tretention, self._tower_other)
        elif slot >= 0:
            self.trehearse.note(slot, before, after, self.background_steps)
        self.ttokens += ctx
        self.tspeed = self._ema(self.tspeed, ctx / max(spent, 1e-9))
        self.dirty = True

    # ---- этап 504: круг работников обслуживает своя нить ----
    def tower_served(self) -> bool:
        """Есть пул работников Башни (его круг обслуживает отдельная нить сна — background.py)."""
        return self._tower_pool is not None

    def tower_turn(self) -> bool:
        """Один оборот круга работников (зовёт нить круга): собрать готовый круг и раздать новый.
        -> был ли материал (ложь — истории ещё мало: нить ждёт)."""
        pool = self._tower_pool
        if pool is None:
            return False
        self._tower_pool_turn(pool)
        return len(self.history) >= self.config.tower.ctx + 1

    # ---- этап 499: многоядерный сон ----
    def tower_wake(self) -> None:
        """Главная нить перед паузой диалога: создать работников многоядерного сна (процесс — только из главной нити)."""
        if self._tower_pool is not None or self._tower_pool_off:
            return
        import threading
        if threading.current_thread() is not threading.main_thread():
            return
        self._tower_grow()                                   # этап 512: жизнь перешла отметку — Башня выросла прежде работников
        workers = self.config.tower_workers
        if workers < 0:
            workers = towerpool.workers_for_ram(towerpool.auto_workers(), self.tower.rows, self.tower.cfg)   # этап 511: по памяти ПК
        if workers == 0:
            self._tower_pool_off = True
            return
        try:
            self._tower_pool = towerpool.TowerPool(self.tower.rows, self.tower.cfg, workers)
        except Exception:  # noqa: BLE001 — любые аварии создания процессов: сон в одной нити
            self._tower_pool_off = True

    def tower_sleep_end(self) -> None:
        """Прощание: закрыть работников (до записи модели на диск)."""
        pool, self._tower_pool = self._tower_pool, None
        if pool is not None:
            try:
                pool.close()
            except Exception:  # noqa: BLE001
                pass
        self._tower_pool_off = True

    def _tower_pool_turn(self, pool) -> None:
        """Один оборот с работниками: собрать готовый круг (среднее весов и прогресс блоков ->
        башня и резервуар), затем раздать новый того же состава, что и для одной нити."""
        done = pool.poll()
        if done:
            self._tower_merge(pool, done)
        if pool.busy() or self.background.stopping or not pool.live():
            return
        ctx = self.config.tower.ctx
        if len(self.history) < ctx + 1:
            return
        jobs, slots = self._tower_jobs(pool.live() * (towerpool.POOL_TOKENS // ctx))
        if not jobs:
            return
        names = sorted(self.tower.p)
        with self._tlock:     # этап 522: главная нить может шагать по живому обороту — снимок весов одним махом
            if pool.dispatch([self.tower.p[n] for n in names], jobs, slots, self.tower.t):   # этап 508: расписание шага продолжается
                self.tcursor = min(self.tcursor, len(self.history))
                self._tower_job_tokens = sum(len(j) * ctx for j in jobs)

    def _tower_merge(self, pool, done: list) -> None:
        """Готовый круг: среднее весов работников -> башня; счётчик шагов += шаги круга; скорость;
        доля на первом проходе; прогресс блоков репетиции -> резервуар (этап 501)."""
        parts = [dict(zip(sorted(self.tower.p), r["weights"])) for r in done if r is not None]
        if not parts:
            return
        with self._tlock:       # этап 504: веса башни — общие с сохранением на диск
            towerpool.mean_into(self.tower, parts, self.tower._addv, self.tower._mulv)
            self.tower.t += pool.steps
            self._tower_redo()   # этап 522: живые шаги главной нити, сделанные во время круга, — поверх среднего
        spent = max(pool.elapsed(), 1e-9)
        self.ttokens += self._tower_job_tokens
        self.tspeed = self._ema(self.tspeed, self._tower_job_tokens / spent)
        first = [r["before"] for r in done if r is not None and r["before"] is not None]
        if first:
            self.tretention = self._ema(self.tretention, sum(first) / len(first))
            if self.tepochs == 0 and self._tower_other is not None:
                self._learn_tshare(self.tretention, self._tower_other)
        with self._tlock:       # этап 504: приоритеты резервуара Башни — общие с кормом и сохранением
            for r in done:
                for slot, before, after in (r.get("progress") or ()) if r is not None else ():
                    self.trehearse.note(slot, before, after, self.background_steps)
        self.dirty = True

    def _learn_tshare(self, tloss: float, other: float) -> None:
        """Доля Башни в смеси: чья потеря меньше на одном материале (как у Мотора и Внимания)."""
        weight = 1.0 / (1.0 + pow(2.718281828, min(50.0, tloss - other)))
        self.tshare = weight if self.tshare == 0.0 else 0.9 * self.tshare + 0.1 * weight

    def tower_say(self, ctx: List[int], limit: int, lead: Optional[array] = None) -> Optional[Tuple[List[int], List[float], bool]]:
        """Породить продолжение контекста силами одной Башни (этап 510): контекст -> строки ->
        speak -> номера Потока (слово — свой номер, кусок — SUB_BASE + номер куска); lead (этап
        525) — заданные первые СТРОКИ (альтернатива жадному началу).
        -> (номера, вероятности, был ли конец) или None (пусто, авария, «неизвестное слово»)."""
        cfg = self.config.tower
        rows = self._tower_rows(ctx[-cfg.ctx:]) if ctx else array("q")
        if not len(rows):
            return None
        try:
            with self._tlock:     # веса общие с нитью круга (среднее работников) — снимок одним махом
                said, probs, ended = speak(self.tower, rows, limit, END_ID, lead)
        except NUMERIC:
            return None
        base, span = self.config.vocab_max, self.vocab.pieces.total()
        ids: List[int] = []
        for row in said:
            if row < base:
                ids.append(int(row))
            elif row < base + span:
                ids.append(SUB_BASE + int(row) - base)
            else:
                return None      # «неизвестное слово»: Башня попыталась назвать то, чего не может
        return ids, probs, ended

    def tower_alts(self, ctx: List[int], count: int, share: float) -> List[Tuple[int, float]]:
        """Альтернативы первого шага голоса Башни (этап 525): -> до count строк с вероятностью
        >= share от лучшей (кроме лучшей и конца реплики) — из одного полного хода по контексту."""
        cfg = self.config.tower
        rows = self._tower_rows(ctx[-cfg.ctx:]) if ctx else array("q")
        if not len(rows):
            return []
        try:
            with self._tlock:
                each = self.tower.probs_last(rows)
        except NUMERIC:
            return []
        live = self.tower.live
        order = sorted(range(live), key=lambda row: -each[row])[:count + 2]
        top = each[order[0]] if order else 0.0
        return [(row, each[row]) for row in order[1:] if row != END_ID and each[row] >= share * top][:count]

    def _tower_view(self, ctx: List[int], syms) -> Dict[int, float]:
        """Вероятности слов-кандидатов по полному словарю Башни для следующего токена после ctx."""
        cfg = self.config.tower
        seq = self._tower_rows(ctx[-cfg.ctx:])
        if not seq:
            return {}
        try:
            each = self.tower.probs_last(seq)
        except NUMERIC:
            return {}
        return {sym: each[min(self._tower_rows([sym])[0], len(each) - 1)] for sym in syms}

    def _tower_line(self) -> str:
        """Часть строки состояния о Башне: шаги, потеря, доля, круги сна, резервуар, скорость."""
        if self.tower.t == 0 and self.tretention is None:
            return ", башня: ещё не училась ({})".format("эталон Python" if self.tower.errors else "машинный код")
        loss = self.tretention
        speed = "" if self.tspeed is None else ", {:,.0f} т/с".format(self.tspeed).replace(",", " ")
        return ", башня: шагов {} (живых {}), потеря сна {} (перплексия {:.0f}), доля в смеси {:.0%}, кругов сна {}, в резервуаре {} бл. (оборотов {}), репетиций {}{}, {}".format(
            self.tower.t, self.tlive_steps,
            "—" if loss is None else "{:.2f}".format(loss),
            pow(2.718281828, loss) if loss is not None else 0.0,
            self.tshare, self.tepochs, self.trehearse.size(), len(self.trehearse.talk), self.trehearse.rehearsed,
            speed, "эталон Python" if self.tower.errors else "машинный код")

    def _tower_save(self) -> None:
        """Записать Башню (авария диска не рвёт запись остального)."""
        try:
            if self.folder is not None:
                with self._tlock:   # этап 504: нить круга может собирать среднее весов — снимок одним махом
                    tstorage.save(self.tower, str(self.folder / "stream.tower"))
        except OSError:
            pass

    def _tower_grow(self) -> None:
        """РОСТ БАШНИ (этап 512): жизнь (ttokens) перешла отметку config.tower_grow — Башня большего
        размера, повторяющая выученное (transformer.grow: ширина, смешка и головы кратные, слои —
        тождественные блоки, наклоны голов прежние, шум разбивает симметрию копий); правила обучения —
        из настройки ступени, счётчик шагов продолжается. Звать без живого круга работников (при пробуждении
        сна и в одной нити между шагами): работники рождаются уже под новый размер."""
        for tokens, cfg in reversed(self.config.tower_grow):
            if self.ttokens >= tokens and not tstorage.same_shape(cfg, self.tower.cfg):
                with self._tlock:
                    self.tower = grow(self.tower, cfg, seed=self.ttokens)
                self.dirty = True
                return

    def _tower_load(self) -> None:
        """Прочитать Башню; нет файла или другой размер сети — Башня остаётся новой. Правило обучения —
        действующее (этап 508): веса и моменты прежние, расписание и распад — из config.tower (смена
        правила не роняет опыт)."""
        try:
            if self.folder is not None:
                loaded = tstorage.load(str(self.folder / "stream.tower"))
                for cfg in [self.config.tower] + [c for _, c in self.config.tower_grow]:   # этап 512: рождение или ступень роста
                    if loaded.rows == self.tower.rows and tstorage.same_shape(loaded.cfg, cfg):
                        loaded.cfg = cfg._replace(slopes=tuple(loaded.cfg.slopes))
                        self.tower = loaded
                        break
        except (OSError, ValueError):
            pass
