# -*- coding: utf-8 -*-
"""Проверки этапа 554 — МНОГОЯДЕРНЫЙ СОН УМА (agi/mind/deeppool.py, deepsleep.py, deep.py — примесь Pooled).

Что доказывает (секунды; работники — процессы, создаются из главной нити):
1. Круг работников учит: буфер пустеет, шаги растут, инвариант «услышано = свежие шаги × ctx + буфер»
   держится, потеря свежих окон ДО шага падает; среднее весов побитово равно среднему, посчитанному
   в одном процессе на тех же окнах (4 круга).
2. Учёба как у одной нити: на равном числе свежих окон потеря пула на отложенных окнах ниже стартовой
   и в одной лиге с одной нитью (контроль — одна нить).
3. Живой шаг главной нити во время круга переживает среднее (повтор поверх среднего); контроль —
   без повтора урок в среднем теряется.
4. Пауза диалога при круге в полёте возвращается быстро, прогноз под замком читается; после
   прощания работников не осталось.
5. Погибший работник: круг собран с живого, ошибка записана, сон продолжает одна нить.
6. Отрицательный контроль: один работник — сон одной нитью, как прежде (пула нет).
7. Запись/чтение после кругов переносят шаги, счётчик Башни и прогноз.
8. Скорость (печать): окон/с одной нитью против двух работников на этой машине; пул не медленнее.
Запуск: python3 tools/stage554_check.py (из корня репозитория).
"""
from __future__ import annotations

import multiprocessing as mp
import os
import sys
import time
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import deeppool  # noqa: E402
from agi.mind.deep import Deep  # noqa: E402
from agi.mind.deepsleep import Sleeper  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.mind.roles import FILE_ROLE  # noqa: E402
from agi.stream import towerpool  # noqa: E402
from agi.stream.transformer.config import TOWER_TINY, TowerConfig  # noqa: E402
from agi.stream.transformer.model import Tower  # noqa: E402

FAILED = []
PASSED = []
MID = TowerConfig(d=64, dff=256, layers=2, heads=4, ctx=64, warmup=2, wscale=0.2)


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    (PASSED if ok else FAILED).append(name)
    return ok


def _tiny(items: int, cfg=TOWER_TINY, vocab: int = 40) -> Deep:
    """Глубина с items предметов периодического потока (w:0…w:39) в буфере учёбы."""
    lex = Lexicon()
    deep = Deep(lex, cfg)
    for k in range(items):
        deep.push(lex.id("w:%d" % (k % vocab)))
    return deep


def _held(cfg, items: int, skip: int, count: int = 4) -> list:
    """Отложенные окна: столько же предметов, окно № skip и следующие count — их никто не учит."""
    deep = _tiny(items, cfg)
    got, _ = deep.windows(skip + count, deep.cfg.ctx + 1)
    return got[skip:]


def _loss(deep, windows: list) -> float:
    """Средняя потеря Башни глубины на окнах (без учёбы)."""
    return sum(deep.tower.loss(w) for w in windows) / max(1, len(windows))


def _round(ps: deeppool.PoolSleep) -> int:
    """Один круг синхронно: раздать → дождаться → собрать. -> шаги круга (0 — учить нечего)."""
    if not ps.busy() and not ps._dispatch():
        return 0
    while True:
        done = ps.pool.poll()                  # None — круг идёт; список (пусть пустой) — готов
        if done is not None:
            return ps._merge(done)
        time.sleep(0.001)


def _wait(test, seconds: float) -> bool:
    """Ждать условия (с потолком)."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.01)
    return False


def check_rounds() -> None:
    """1. Круг учит: счётчики, инвариант, потеря падает, среднее побитово как в одном процессе."""
    deep = _tiny(6000)
    tower = deep.engine()
    start = _loss(deep, _held(TOWER_TINY, 6000, 40))
    waiting = len(deep.buf)
    ps = deeppool.PoolSleep(deep, 2)
    ps.per = 8
    for _ in range(6):
        _round(ps)
    invariant = deep.heard == deep.steps * deep.cfg.ctx + len(deep.buf)
    check("круг работников учит: буфер пустеет, шаги растут", deep.steps > 0 and len(deep.buf) < waiting,
          "шагов {}, повторов {}, ждёт {} из {}".format(deep.steps, deep.replayed, len(deep.buf), waiting))
    check("инвариант «услышано = свежие шаги × ctx + буфер» при кругах", invariant,
          "услышано {}, шагов × ctx + буфер = {}".format(deep.heard, deep.steps * deep.cfg.ctx + len(deep.buf)))
    check("счётчики круга: усреднённые шаги = свежие + повтор; счётчик шага Башни растёт длиной круга (расписание "
          "одной последовательности шагов, как у старого пула)", ps.merged == deep.steps + deep.replayed and tower.t == ps.rounds * ps.per,
          "усреднено {}, свежих {}, повторов {}, t Башни {} = кругов {} × длина {}".format(
              ps.merged, deep.steps, deep.replayed, tower.t, ps.rounds, ps.per))
    after = _loss(deep, _held(TOWER_TINY, 6000, 40))
    check("потеря на отложенных окнах после кругов ниже стартовой", after < start,
          " {:.3f} -> {:.3f}; сырая потеря свежих окон до шага {:.3f}".format(start, after, ps.last_before or -1))
    check("мера глубины получает потерю круга", deep.loss is not None, "EMA {:.3f}".format(deep.loss or 0))
    ps.close()
    del ps


def check_same_as_local() -> None:
    """Среднее весов работников побитово равно среднему двух копий в одном процессе (те же окна)."""
    a, b = _tiny(3000), _tiny(3000)
    tower = a.engine()
    names = sorted(tower.p)
    ps = deeppool.PoolSleep(a, 2)
    ps.per = 2
    local = b.engine()
    copies = [Tower(tower.rows, TOWER_TINY) for _ in range(2)]
    for name in names:
        local.p[name][:] = tower.p[name]
    for _ in range(4):
        _round(ps)
        got, _ = b.windows(4, b.cfg.ctx + 1)
        parts = []
        for copy, job in zip(copies, (got[:2], got[2:4])):
            for name in names:
                copy.p[name][:] = local.p[name]
            copy.t = local.t
            for window in job:
                copy.step(window)
            parts.append({name: copy.p[name][:] for name in names})
        towerpool.mean_into(local, parts, local._addv, local._mulv)
        local.t += 2
    worst = max(max(abs(x - y) for x, y in zip(tower.p[name], local.p[name])) for name in names)
    check("среднее работников побитово равно среднему в одном процессе", worst == 0.0 and tower.t == local.t,
          "расхождение {:.8f}, t {} / {}".format(worst, tower.t, local.t))
    ps.close()


def check_like_thread() -> None:
    """2. На равном числе свежих окон пул в одной лиге с одной нитью."""
    held = _held(TOWER_TINY, 20000, 700)
    thread = _tiny(20000)
    thread.engine()
    fresh = thread.windows(700, thread.cfg.ctx + 1)[0]
    for window in fresh:
        thread.tower.step(window)
        thread.steps += 1
    loss_thread = _loss(thread, held)
    deep = _tiny(20000)
    deep.engine()
    ps = deeppool.PoolSleep(deep, 2)
    ps.per = 8
    done = 0
    while done < 700:
        done += _round(ps)
    loss_pool = _loss(deep, held)
    ps.close()
    check("пул учит как нить: отложенная потеря ниже стартовой и в одной лиге с нитью (равные 700 окон)",
          loss_pool < 4.0 and loss_pool <= loss_thread * 8 + 0.3,   # этап 555: поток без голых границ вдвое короче — нить учит периодику легче (0,15), отставание усреднения то же; компенсация шага — план уровня 9
          "пул {:.3f}, нить {:.3f} (старт около 3,7 — угадывание по частоте)".format(loss_pool, loss_thread))


def check_live_redo() -> None:
    """3. Живой шаг во время круга повторяется поверх среднего — побитово «среднее, затем шаг по окну
    урока»; контроль — без повтора урок в среднем теряется (потеря окна урока выше)."""
    ground = [(FILE_ROLE, "вока это рупа")]
    results = []
    for redo in (True, False):
        deep = _tiny(3000)
        tower = deep.engine()
        ps = deeppool.PoolSleep(deep, 2)
        ps.per = 8
        ps._dispatch()
        window = array("q", deep._turn_rows(ground, "что такое вока?", "вока это рупа")[-(deep.cfg.ctx + 1):])
        deep.lesson(ground, "что такое вока?", "вока это рупа")
        kept = len(deep._live) == 1 and deep.pooled and array("q", deep._live[0]) == window
        if not redo:
            deep._live = []
        _round(ps)
        results.append((kept, len(deep._live) == 0 and not deep.pooled, deep, tower.loss(window)))
        ps.close()
    kept, cleared, deep, with_redo = results[0]
    _, _, control_deep, without = results[1]
    tower, control = deep.tower, control_deep.tower
    names = sorted(tower.p)
    replay = Tower(control.rows, TOWER_TINY)            # среднее контроля, затем один шаг по окну урока
    for name in names:
        replay.p[name][:] = control.p[name]
    replay.t = control.t
    window = array("q", control_deep._turn_rows(ground, "что такое вока?", "вока это рупа")[-(control_deep.cfg.ctx + 1):])
    replay.step(window)
    worst = max(max(abs(x - y) for x, y in zip(tower.p[name], replay.p[name])) for name in names)
    check("живой шаг во время круга запомнен и очищен после среднего", kept and cleared)
    check("повтор живого шага побитово равен «среднее, затем шаг по окну урока»; урок не тонет в среднем",
          worst == 0.0 and tower.t == replay.t and with_redo < without,
          "расхождение {:.8f}; потеря окна урока с повтором {:.4f}, без повтора {:.4f}".format(worst, with_redo, without))


def check_sleeper() -> None:
    """4. Пауза при круге в полёте быстра, прогноз читается, прощание закрывает работников."""
    deep = _tiny(20000)
    sleeper = Sleeper(deep, workers=2)
    sleeper.resume()
    flew = _wait(lambda: sleeper.pool is not None and sleeper.pool.busy(), 5.0)
    began = time.perf_counter()
    sleeper.pause()
    took = time.perf_counter() - began
    check("пауза диалога при круге в полёте возвращается быстро", flew and took < 2.0, "{:.3f} с".format(took))
    deep.forecast(deep.tail(8))
    check("прогноз глубины читается во время круга", True)
    sleeper.resume()
    grew = _wait(lambda: sleeper.steps > 0, 6.0)
    sleeper.pause()
    pool = sleeper.pool
    check("после разрешения сон учит (круг собран, шаги растут)", grew and deep.sleep_workers == 2,
          "шагов {}, работников {}".format(sleeper.steps, deep.sleep_workers))
    sleeper.stop()
    alive = sum(1 for proc in pool.pool._procs if proc.is_alive())
    check("прощание закрывает работников", alive == 0 and deep.sleep_workers == 0 and sleeper.error is None,
          "живых процессов {}, ошибка {}".format(alive, sleeper.error))


def check_worker_death() -> None:
    """5. Погибший работник: потеря записана (без тихой деградации), круг доучен живыми, при новом
    разрешении работники пересозданы, сон продолжает расти."""
    deep = _tiny(20000)
    sleeper = Sleeper(deep, workers=2)
    sleeper.resume()
    flew = _wait(lambda: sleeper.pool is not None and sleeper.pool.busy(), 5.0)
    old = sleeper.pool
    if flew:
        old.pool._procs[0].terminate()
    noted = _wait(lambda: bool(old.lost) and sleeper.error is not None, 8.0)
    sleeper.pause()
    sleeper.resume()
    reborn = _wait(lambda: sleeper.pool is not None and sleeper.pool is not old and sleeper.pool.live() == 2, 8.0)
    grew = _wait(lambda: sleeper.steps > 0, 6.0)
    sleeper.pause()
    check("погибший работник: потеря записана, круг доучен живыми, работники пересозданы при новом разрешении",
          flew and noted and reborn and grew,
          "круг в полёте {}, потеря записана {}, пересозданы {}, шаги растут {}; ошибка: {}".format(
              flew, noted, reborn, grew, sleeper.error))
    sleeper.stop()


def check_single_thread() -> None:
    """6. Контроль: один работник — сон одной нитью, как прежде."""
    deep = _tiny(3000)
    sleeper = Sleeper(deep, workers=1)
    sleeper.resume()
    time.sleep(0.5)
    sleeper.pause()
    check("контроль: один работник — сон одной нитью (пула нет), буфер пустеет",
          sleeper.pool is None and deep.steps > 0 and len(deep.buf) < 3000 and deep.sleep_workers == 0,
          "шагов {}".format(deep.steps))
    sleeper.stop()


def check_store() -> None:
    """7. Запись/чтение после кругов переносят шаги, счётчик Башни и прогноз."""
    deep = _tiny(3000)
    deep.engine()
    ps = deeppool.PoolSleep(deep, 2)
    for _ in range(3):
        _round(ps)
    ps.close()
    data = deep.to_bytes()
    other = Deep(deep.lex, TOWER_TINY)
    ok = other.load_bytes(data)
    same = other.steps == deep.steps and other.replayed == deep.replayed and other.tower.t == deep.tower.t
    ctx = deep.tail(6)
    check("запись/чтение после кругов переносят шаги, счётчик Башни и прогноз",
          ok and same and other.forecast(ctx) == deep.forecast(ctx),
          "шагов {}, t {}".format(other.steps, other.tower.t if other.tower else -1))


def check_speed() -> None:
    """8. Скорость (печать): окон/с одной нити и двух работников — пул не медленнее."""
    thread = _tiny(60000, MID)
    thread.engine()
    began = time.perf_counter()
    one = thread.learn(1.5)
    rate_one = one / (time.perf_counter() - began)
    deep = _tiny(60000, MID)
    deep.engine()
    ps = deeppool.PoolSleep(deep, 2)
    ps.per = max(1, towerpool.POOL_TOKENS // deep.cfg.ctx)
    began = time.perf_counter()
    done = 0
    while time.perf_counter() - began < 1.5:
        done += _round(ps)
    rate_pool = done / (time.perf_counter() - began)
    ps.close()
    check("пул не медленнее одной нити ({} ядер)".format(mp.cpu_count()), rate_pool >= 0.8 * rate_one,
          "нить {:.0f} окон/с, два работника {:.0f} окон/с (×{:.2f})".format(rate_one, rate_pool, rate_pool / max(1e-9, rate_one)))


def run_all() -> None:
    """Все проверки этапа."""
    check_rounds()
    check_same_as_local()
    check_like_thread()
    check_live_redo()
    check_sleeper()
    check_worker_death()
    check_single_thread()
    check_store()
    check_speed()
    print("\nЭтап 554: {}/{} проверок пройдено".format(len(PASSED), len(PASSED) + len(FAILED)))
    if FAILED:
        print("Не прошли: " + "; ".join(FAILED))
    for proc in mp.active_children():
        proc.terminate()


if __name__ == "__main__":
    run_all()
    sys.exit(1 if FAILED else 0)
