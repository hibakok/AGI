# -*- coding: utf-8 -*-
"""Живая проба этапа 501: НАСТОЯЩИЙ Поток полной модели с фоном и работником сна.

Кормит поток опыта текстом документации темпом ~supply токенов/с (паузами между
порциями), как это делает искатель; фон в паузах учит модель; в конце печатает строку
«статуса» Потока и числа Башни: шаги, доля в смеси, потеря первого прохода, резервуар,
репетиции, круги, курсоры, скорость. Ничего не доказывает само по себе — показывает, что
живой контур полного размера работает с новым составом круга (этап 501) и какие числа
он даёт. Корм идёт из главной нити с паузами фона и потому медленный (шаг фона полной
модели ~4,5 с) — это НЕ темп искателя (он кормит из самого фона), а нагрузка живым текстом. Запуск: python3 tools/probe501_live.py [--seconds 240] [--supply 1600]
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=240.0)
    ap.add_argument("--supply", type=int, default=1600)        # токенов опыта в секунду (искатель ~1600)
    ap.add_argument("--tiny", action="store_true")              # дым: малая модель, одна нить
    args = ap.parse_args()
    from bench_stream import corpus
    from agi.stream.config import DEFAULT, TINY
    from agi.stream.stream import Stream
    words = corpus().split()
    with tempfile.TemporaryDirectory() as d:
        t0 = time.time()
        st = Stream(TINY if args.tiny else DEFAULT, Path(d))
        print("старт потока: %.1f с; работников сна: %s" % (
            time.time() - t0, "одна нить" if st.config.tower_workers == 0 else "авто"), flush=True)
        st.background.resume()                                   # пауза диалога: фон и работники — как в живой программе
        portion = max(8, args.supply // 4)                       # порция за четверть секунды
        pos, fed, began = 0, 0, time.time()
        while time.time() - began < args.seconds:
            st.background.pause()                               # главная нить трогает модель только в паузе
            st.text(" ".join(words[pos:pos + portion]))
            st.background.resume()
            pos, fed = pos + portion, fed + portion
            time.sleep(0.25)
        st.background.pause()
        lives = time.time() - began
        print("скормлено %d слов за %.0f с (%.0f т/с); шагов фона %d" % (fed, lives, fed / lives, st.background.steps))
        print("статус: " + st.status_line())
        print("башня: шагов %d, доля в смеси %.3f, потеря первого прохода %s, резервуар %d бл. (%d т), репетиций %d, "
              "слепых кругов %d, курсор первого прохода %d, история %d т, скорость %s т/с; ошибок работников %d" % (
                  st.tower.t, st.tshare, "—" if st.tretention is None else "%.2f" % st.tretention,
                  st.trehearse.size(), st.trehearse.tokens(), st.trehearse.rehearsed, st.tepochs, st.tcursor,
                  len(st.history), "—" if st.tspeed is None else "%.0f" % st.tspeed,
                  len(st._tower_pool.errors) if st._tower_pool is not None else 0))
        if st.background.error:
            print("ошибка фона: " + st.background.error)
        st.background.stop()


if __name__ == "__main__":
    main()
