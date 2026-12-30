# -*- coding: utf-8 -*-
"""МНОГОЯДЕРНЫЙ СОН ВНИМАНИЯ: процессы-работники с копией весов (этап 497).

Кирпичик: вход — сеть «Внимание» (Attn) и число работников; выход — объект
AttnPool; функция — учить Внимание на всех ядрах процессора, пока главный
процесс свободен.

Зачем (диагноз по коду, Наработки/СЕССИЯ_287): время сна — бюджет обучения
единственной обучаемой модели; сон шёл в одной нити (одно ядро, да ещё с паузой
между шагами), а на среднем ПК ядер 4–8.

Устройство — ЛОКАЛЬНЫЙ SGD («усреднение весов»):
- каждый работник — процесс с СОБСТВЕННОЙ копией сети: веса, моменты Адама,
  счётчик шагов;
- круг: главный процесс рассылает работникам свои веса и РАЗНЫЕ куски истории
  (по POOL_TOKENS токенов); каждый учится на своём куске обычными шагами
  attn.step — то же правило обучения, столько же шагов Адама на токен, как в
  одной нити;
- вернув веса, главный берёт среднее арифметическое весов всех работников.
  Копии за круг расходятся мало (шаг 0,002), среднее остаётся в той же долине.

Почему не «среднее градиентов» (пакетный шаг из эскиза сессии 286): усреднение
градиентов по N работникам с B токенами — это шаг Адама на пакете N·B токенов;
шагов становится в N·B раз меньше — правило обучения меняется, а на малом опыте
(главная мера фронта) это вредит. Обмен весами на каждый токен дороже счёта.

Протокол: Pipe на работника — только команды; веса ходят через ОБЩУЮ ПАМЯТЬ
(class _Shared: файл во временной папке, отображённый в память всеми процессами)
— блок весов главного и по блоку ответа на работника; копирование памяти вместо
пиклования и каналов. Не /dev/shm (multiprocessing.shared_memory): его потолок
в контейнерах 64 МБ, а запись сверх потолка убивает процесс сигналом SIGBUS.
  главный -> работник: ("run", кусок истории, замер?, частоты?, зерно)
  работник -> главный: ("done", шаги, замер, pid) | ("error", текст) | ("crash", текст)
  главный -> работник: ("stop",) — конец работы.
Массивы Мотора хранят веса и моменты Адама (m, v) подряд; работникам уходит
весь массив (SHARE_MOMENTS) — среднее согласует и оптимизатор (без общих
моментов короткие круги неустойчивы: круг 64 — 622 против 458). Среднее
считают ядра Мотора addv/mulv (Python-цикл по миллионам чисел занял бы
секунды). Строки вложений E и выхода U усредняются ТОЛЬКО по работникам,
которые касались строки за круг (PARTICIPANTS, _merge_rows): обновление редкой
строки не делится на число работников — иначе редкие слова учатся медленнее
(штраф разделения данных локального SGD).

Работники рождаются только в ГЛАВНОЙ нити (Stream.attn_wake из
Background.resume): породить процесс из нити фона небезопасно. Linux — fork
(машинный код наследуется готовым); другие системы — spawn (работник строит
свою сеть по спецификации «строки, конфиг»). Павший работник не рвёт круг:
его результат — None; когда не осталось живых — пул честно говорит «не жив»,
и сон возвращается в одну нить.
"""
from __future__ import annotations

import mmap
import multiprocessing as mp
import os
import random
import sys
import tempfile
import time
from array import array
from multiprocessing.connection import wait as _wait
from typing import Optional

from .attn import Attn
from .attnstore import ARRAYS

POOL_TOKENS = 256        # токенов на работника за круг: веса копируются дважды за круг — круг не короче
WORKERS_MAX = 4          # больше четырёх копий сети среднему ПК не нужно
ROUND_SECONDS = 120.0    # круг дольше — работник завис: его результат больше не ждут
CLOSE_SECONDS = 5.0      # сколько ждать выхода работников при прощании
PARTS = 3                # массив Мотора = веса + моменты Адама (m, v): веса — третья часть
SHARE_MOMENTS = True    # усредлять вместе с весами и моменты Адама (опыт по замеру: см. bench497 --nomoments)


def auto_workers() -> int:
    """Сколько работников по умолчанию: все ядра, кроме одного для главного процесса (не больше WORKERS_MAX);
    двухъядерной машине один работник не даёт выигрыша (обмен весами съедает больше) — 0, сон в одной нити."""
    free = min(WORKERS_MAX, (os.cpu_count() or 1) - 1)
    return free if free >= 2 else 0


def _layout(m: Attn) -> list:
    """(смещение в байтах, длина ВЕСОВ в байтах) каждого массива attnstore.ARRAYS — общая память лежит в этом порядке."""
    out, pos = [], 0
    for name in ARRAYS:
        n = len(getattr(m, name)) * 4 // (1 if SHARE_MOMENTS else PARTS)
        out.append((pos, n))
        pos += n
    return out


def _put(m: Attn, buf, layout: list) -> None:
    """Веса сети -> общая память (копирование памяти, без промежуточных байтов)."""
    for name, (pos, n) in zip(ARRAYS, layout):
        buf[pos:pos + n] = memoryview(getattr(m, name)).cast("B")[:n]


def _get(m: Attn, buf, layout: list) -> None:
    """Общая память -> веса сети (моменты Адама не трогает)."""
    for name, (pos, n) in zip(ARRAYS, layout):
        memoryview(getattr(m, name)).cast("B")[:n] = buf[pos:pos + n]


def _weights(m: Attn) -> list:
    part = 1 if SHARE_MOMENTS else PARTS
    return [getattr(m, name)[:len(getattr(m, name)) // part] for name in ARRAYS]


class _Shared:
    """Общая память круга: файл во временной папке, отображённый в память (buf — байты); path — для других процессов."""

    def __init__(self, size: int, path: str = "") -> None:
        if path:
            self._file = open(path, "r+b")
        else:
            self._file = tempfile.NamedTemporaryFile(prefix="agni-sleep-", delete=False)
            self._file.write(bytes(size))
        self.path = path or self._file.name
        self._map = mmap.mmap(self._file.fileno(), size)

    @property
    def buf(self):
        return memoryview(self._map)

    def close(self, remove: bool) -> None:
        try:
            self._map.close()
        except BufferError:      # какое-то представление памяти ещё живо (след аварии) — файл всё равно удаляется
            pass
        self._file.close()
        if remove:
            try:
                os.unlink(self.path)
            except OSError:
                pass


PARTICIPANTS = True      # строка вложений/выхода усредняется только по коснувшимся её работникам (_merge_rows);
                         # False — общее среднее (для сравнения по замеру)
MERGE = "mean"           # "mean": среднее весов работников (устойчиво; замер bench497 на 60 тыс.: 451 против 343 у
                         # одной нити — штраф разделения данных, но ×1,6 скорости: на равном времени пул выигрывает);
                         # "sum": сложение приростов — разваливается (855 и NaN) — оставлено для воспроизведения
def _merge_rows(a, parts: list, touches: list, rows: int, rowlen: int, addv, mulv) -> None:
    """Строки массива a (области «веса, m, v» — каждая rows × rowlen): среднее ТОЛЬКО по работникам,
    которые коснулись строки (touches[i] — номера строк работника i). Строки, которых коснулись все
    работники, уже усреднены общим средним — их не трогаем. Так обновление редкой строки не делится
    на число работников (штраф разделения данных), а плотные слои учатся прежним темпом."""
    owners: dict = {}
    for i, rows_i in enumerate(touches):
        for r in rows_i:
            owners.setdefault(r, []).append(i)
    span = rows * rowlen
    base = [k * span for k in range(len(parts[0]) // span)]
    for r, who in owners.items():
        if len(who) == len(parts):
            continue
        for start in base:
            off = start + r * rowlen
            tmp = a[off:off + rowlen]
            tmp[:] = parts[who[0]][off:off + rowlen]
            for i in who[1:]:
                addv(tmp, parts[i][off:off + rowlen], rowlen)
            if len(who) > 1:
                mulv(tmp, rowlen, 1.0 / len(who))
            a[off:off + rowlen] = tmp


def mean_into(dst: Attn, parts: list, touches: list = None, mode: str = "") -> int:
    """Сложить работы работников в веса dst (списки массивов; длина >= 1). Возвращает число слагаемых.
    mode (по умолчанию MERGE): "mean" — среднее арифметическое частей; "sum" — dst + Σ(часть_i − dst) (опыт, хуже).
    touches — по работнику {"E": строки, "U": строки}, которых коснулся круг: для этих массивов строка
    усредняется только по коснувшимся (_merge_rows)."""
    addv, mulv = dst._addv, dst._mulv
    mode = mode or MERGE
    for i, name in enumerate(ARRAYS):
        a, n = getattr(dst, name), len(parts[0][i])
        old = a[:n] if mode == "sum" else None
        a[:n] = parts[0][i]
        for part in parts[1:]:
            addv(a, part[i], n)
        if len(parts) > 1 and mode == "mean":
            mulv(a, n, 1.0 / len(parts))
        elif mode == "sum":
            mulv(old, n, float(1 - len(parts)))     # Σ части − (N−1)·прежнее
            addv(a, old, n)
    if PARTICIPANTS and touches is not None and len(parts) > 1 and mode == "mean":
        for i, name in enumerate(ARRAYS):
            if name in ("E", "U"):
                _merge_rows(getattr(dst, name), [p[i] for p in parts], [t[name] for t in touches],
                            dst.rows, dst.cfg.d if name == "E" else dst.uw, addv, mulv)
    return len(parts)


def _worker(conn, model, paths) -> None:
    """Тело работника: получить круг -> подставить веса -> учить на своём куске -> вернуть веса.

    model — готовая сеть (fork: унаследована) или (строки, конфиг) (spawn: строится здесь).
    paths — (путь общей памяти весов главного, путь своей памяти ответа, размер) или None
    (общая память недоступна — веса идут сообщением). Моменты Адама и счётчик шагов — свои.
    """
    shared = None
    try:
        attn = model if isinstance(model, Attn) else Attn(*model)
        ctx_len = attn.cfg.ctx
        layout = _layout(attn)
        if paths is not None:
            shared = (_Shared(paths[2], paths[0]), _Shared(paths[2], paths[1]))
        while True:
            msg = conn.recv()
            if msg[0] != "run":
                break
            seq, measure, counts, seed = msg[-4:]
            if shared is not None:
                _get(attn, shared[0].buf, layout)
            else:
                for name, a in zip(ARRAYS, msg[1]):
                    getattr(attn, name)[:len(a)] = a
            if counts is not None:
                attn.set_counts(counts)
            random.seed(seed)                      # соперники у работников разные
            touch = {"E": set(), "U": set()}     # строки вложений (окно) и выхода (кандидаты), которых коснулся круг
            try:
                before = None
                if measure:
                    before = sum(attn.loss_full(seq[p - ctx_len:p], seq[p]) for p in range(ctx_len, len(seq))) / (len(seq) - ctx_len)
                for p in range(ctx_len, len(seq)):
                    attn.step(seq[p - ctx_len:p], seq[p])
                    touch["E"].update(attn.wctx)
                    touch["U"].update(attn.cands)
                lists = {name: array("i", sorted(rows)) for name, rows in touch.items()}
                if shared is not None:
                    _put(attn, shared[1].buf, layout)
                    conn.send(("done", attn.t, before, os.getpid(), lists))
                else:
                    conn.send(("done", _weights(attn), attn.t, before, os.getpid(), lists))
            except Exception as error:  # noqa: BLE001 — любая авария шага сообщается главному, работник жив
                conn.send(("error", "%s: %s" % (type(error).__name__, error)))
    except (EOFError, OSError, KeyboardInterrupt):
        pass
    except Exception as error:  # noqa: BLE001 — авария связи с общей памятью и т. п.
        try:
            conn.send(("crash", "%s: %s" % (type(error).__name__, error)))
        except (OSError, ValueError):
            pass
    finally:
        conn.close()
        for shm in shared or ():
            shm.close(False)


class AttnPool:
    """Работники-процессы: круг «раздача -> счёт -> сбор» неблокирующий для главного процесса."""

    def __init__(self, attn: Attn, workers: int) -> None:
        if workers < 1:
            raise ValueError("работников сна — не меньше одного")
        self.workers = workers
        fork = sys.platform.startswith("linux")
        ctx = mp.get_context("fork" if fork else "spawn")
        model = attn if fork else (attn.rows, attn.cfg)
        self._layout = _layout(attn)
        size = sum(n for _, n in self._layout)
        self._shared = []
        try:
            self._shared = [_Shared(size) for _ in range(workers + 1)]
            self._shared[0].buf[:] = bytes(size)      # сразу записать весь блок: нет места — здесь, а не SIGBUS у работника
        except (OSError, ValueError, mmap.error):
            for shm in self._shared:
                shm.close(True)
            self._shared = []
        self._procs, self._conns, self._dead = [], [], [False] * workers
        for i in range(workers):
            parent, child = ctx.Pipe(duplex=True)
            paths = None
            if self._shared:
                paths = (self._shared[0].path, self._shared[i + 1].path, size)
            proc = ctx.Process(target=_worker, args=(child, model, paths), daemon=True)
            proc.start()
            child.close()
            self._procs.append(proc)
            self._conns.append(parent)
        self._round = False
        self._results: list = []
        self._answered: list = []      # работник ответил (весами или аварией) — его больше не ждут
        self.errors: list = []         # тексты аварий работников (диагностика)
        self._started = 0.0
        self.gen = -1                  # поколение частот, уже отправленное работникам

    # ---- состояние ----
    def busy(self) -> bool:
        """Круг в полёте: раздача была, ответы собраны не все."""
        return self._round

    def alive(self) -> bool:
        """Есть хотя бы один живой работник."""
        return self.live() > 0

    def live(self) -> int:
        return sum(1 for p, d in zip(self._procs, self._dead) if not d and p.is_alive())

    def elapsed(self) -> float:
        """Секунд с раздачи текущего (или последнего) круга."""
        return time.monotonic() - self._started

    # ---- круг ----
    def dispatch(self, attn: Attn, jobs: list, counts, gen: int, seed: int) -> int:
        """Раздать куски: jobs — [(строки окна, замер?)] по одному на живого работника; len(jobs) == live().
        counts отправляются только при смене поколения gen. Возвращает число работников, взявших круг."""
        if self._round or not jobs:
            return 0
        if self._shared:
            _put(attn, self._shared[0].buf, self._layout)   # веса главного — в общую память (работники ждут «run»)
        weights = None if self._shared else _weights(attn)
        fresh = None if gen == self.gen else counts
        self.gen = gen
        it = iter(jobs)
        took = 0
        self._results = [None] * self.workers
        self._answered = [False] * self.workers
        for i, conn in enumerate(self._conns):
            if self._dead[i] or not self._procs[i].is_alive():
                self._dead[i] = True
                continue
            seq, measure = next(it, (None, False))
            if seq is None:                        # кусков меньше, чем живых работников: эти answered, их не ждут
                self._answered[i] = True
                continue
            body = (seq, measure, fresh, seed + i)
            try:
                conn.send(("run", weights) + body)
                took += 1
            except (OSError, ValueError):
                self._dead[i] = True
        self._round = True
        self._started = time.monotonic()
        return took

    def poll(self) -> Optional[list]:
        """None — круг ещё идёт; иначе результаты по работникам (словарь weights/t/before/pid или None)."""
        if not self._round:
            return []
        pending = [c for i, c in enumerate(self._conns) if not self._dead[i] and not self._answered[i]]
        for conn in _wait(pending, timeout=0):
            i = self._conns.index(conn)
            try:
                msg = conn.recv()
            except (EOFError, OSError):
                self._dead[i] = True
                continue
            if msg[0] in ("error", "crash"):
                self._answered[i] = True
                self.errors.append(msg[1])
                if msg[0] == "crash" or len(self.errors) > 50:
                    self._dead[i] = True
                continue
            self._answered[i] = True
            if self._shared:
                weights = []
                for pos, n in self._layout:                 # ответ работника — из его общей памяти (копия в array)
                    a = array("f")
                    a.frombytes(self._shared[i + 1].buf[pos:pos + n])
                    weights.append(a)
            else:
                weights = msg[1]
            self._results[i] = {"weights": weights, "t": msg[-4], "before": msg[-3], "pid": msg[-2],
                                "touch": msg[-1]}
        overdue = time.monotonic() - self._started > ROUND_SECONDS
        for i, proc in enumerate(self._procs):
            if not self._answered[i] and not self._dead[i] and (not proc.is_alive() or overdue):
                self._dead[i] = True
                self.errors.append("работник %d: %s" % (i, "завис" if overdue else "умер без ответа"))
                if proc.is_alive():
                    proc.terminate()
        if any(not a and not d for a, d in zip(self._answered, self._dead)):
            return None
        self._round = False
        return self._results

    # ---- конец ----
    def close(self) -> None:
        """Завершить работников: попросить остановиться, освободить каналы от ждущих отправок, дождаться выхода."""
        for conn in self._conns:
            try:
                conn.send(("stop",))
            except (OSError, ValueError):
                pass
        open_ = list(self._conns)
        deadline = time.monotonic() + CLOSE_SECONDS
        while open_ and time.monotonic() < deadline:
            for conn in _wait(open_, timeout=0.1):
                try:
                    conn.recv()                  # работник, ждущий отправки ответа, освобождается и читает «stop»
                except (EOFError, OSError):
                    open_.remove(conn)
        for proc in self._procs:
            if proc.is_alive():
                proc.terminate()
                proc.join(1.0)
        for conn in self._conns:
            conn.close()
        self._dead = [True] * self.workers
        for shm in self._shared:
            shm.close(True)
        self._shared = []


__all__ = ["AttnPool", "auto_workers", "mean_into", "POOL_TOKENS", "WORKERS_MAX"]
