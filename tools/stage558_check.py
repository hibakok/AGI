# -*- coding: utf-8 -*-
"""Проверка этапа 558 (редакция этапа 559) — КОРА РАСТЁТ В ЭКСПЕРТЫ ПО ОПЫТУ.

Что доказывает (только ОЗУ, около 10 с):
1. Ум рождается с ПЛОТНОЙ Башней (экспертов 1): на малом опыте плотная быстрее —
   замер живого ума в docs/Разреженная кора.md. Разреженная доступна явным cfg.
2. experts.to_experts: плотная -> разреженная СОХРАНЕНИЕМ функции — потеря того же
   окна равна прежней (без шума — в пределах округления float32; с шумом — 1e-3);
   после перестройки шаг учёбы и декодер работают; отказ для чужих размеров.
3. Живой ум: до отметки EXPERTS_AT услышанных строк кора остаётся плотной; на
   отметке перестраивается сама в EXPERTS_TO экспертов, прогноз и запись/чтение
   работают, счётчик услышанного переживает перезапуск (второй раз не срабатывает).

Запуск: python3 tools/stage558_check.py (или tools/stagerun.py 558).
"""
from __future__ import annotations

import os
import random
import sys
from array import array

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

from agi.mind import deepgrow  # noqa: E402
from checklib import FAIL, PASS, expect  # noqa: E402

from agi.mind.deep import MAGIC, Deep  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.stream.transformer.config import TOWER_SPARSE, TOWER_TINY  # noqa: E402
from agi.stream.transformer.experts import to_experts  # noqa: E402
from agi.stream.transformer.model import Tower  # noqa: E402


def _raises(fn) -> bool:
    try:
        fn()
    except ValueError:
        return True
    return False


def check_birth() -> None:
    d = Deep(Lexicon())
    expect("ум рождается с плотной Башней (экспертов 1)", d.cfg.experts == 1 and MAGIC == b"DP3")
    expect("разреженная кора доступна явным cfg", Deep(Lexicon(), TOWER_SPARSE).engine().cfg.experts == 16)


def check_to_experts() -> None:
    rng = random.Random(7)
    tw = Tower(40, TOWER_TINY, seed=3)
    ids = array("q", [rng.randrange(40) for _ in range(12)])
    before = tw.loss(ids)
    quiet = to_experts(tw, TOWER_TINY._replace(experts=4), noise=0.0)
    after = quiet.loss(ids)
    expect("to_experts без шума: потеря та же (в пределах округления)", abs(after - before) < 1e-4, f"{before} -> {after}")
    noisy = to_experts(tw, TOWER_TINY._replace(experts=4), noise=1e-3)
    shifted = noisy.loss(ids)
    expect("to_experts с шумом разбивки: потеря в пределах 1e-3", abs(shifted - before) / before < 1e-3, f"{before} -> {shifted}")
    expect("эксперты — K копий, маршрутизатор нулевой", len(noisy.p["0.W1"]) == 4 * len(tw.p["0.W1"]) and not any(noisy.p["0.Wr"]))
    noisy.step(ids)
    pl = noisy.probs_last(ids[:-1])
    pd = noisy.decode(ids[-2], len(ids) - 2)
    expect("после перестройки шаг учёбы и декодер работают", noisy.loss(ids) < 10 and max(abs(x - y) for x, y in zip(pl, pd)) < 1e-6)
    expect("отказ: из разреженной ещё раз", _raises(lambda: to_experts(noisy, TOWER_TINY._replace(experts=8))))
    expect("отказ: с изменением размера", _raises(lambda: to_experts(tw, TOWER_TINY._replace(experts=4, dff=64))))


def check_growth_by_experience() -> None:
    lex = Lexicon()
    deepgrow.EXPERTS_AT, mark = 200, deepgrow.EXPERTS_AT
    try:
        d = Deep(lex, TOWER_TINY)
        order = [lex.id(n) for n in ("w:x", "w:y", "w:z", "w:t")]
        for n in order * 40:                                   # 160 строк — ниже отметки
            d.push(n)
        d.learn(1.0)
        expect("до отметки кора остаётся плотной", d.cfg.experts == 1 and d.tower is not None)
        for n in order * 20:                                   # ещё 80 — отметка пройдена
            d.push(n)
        d.learn(2.0)
        expect("на отметке кора перестроилась сама", d.cfg.experts == deepgrow.EXPERTS_TO and "0.Wr" in d.tower.p)
        expect("перестроенная кора предсказывает", len(d.forecast(order[:2], 1)) == 1)
        e = Deep(lex)
        ok = e.load_bytes(d.to_bytes())
        expect("запись и чтение переносят разреженную кору и счётчик услышанного",
               ok and e.cfg.experts == deepgrow.EXPERTS_TO and e.heard == d.heard)
        e.learn(1.0)
        expect("второй раз перестройка не срабатывает", e.cfg.experts == deepgrow.EXPERTS_TO)
    finally:
        deepgrow.EXPERTS_AT = mark


def run_all() -> None:
    print("Этап 558 — КОРА РАСТЁТ В ЭКСПЕРТЫ ПО ОПЫТУ")
    for fn in (check_birth, check_to_experts, check_growth_by_experience):
        fn()
    print("stage558: проверок {}, провалов {}".format(len(PASS) + len(FAIL), len(FAIL)))
    if FAIL:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
