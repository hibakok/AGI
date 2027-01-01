# -*- coding: utf-8 -*-
"""Замер ума с тремя взглядами: счёт, векторы, глубина (Башня) и смесь — на отложенном тексте.

Вход: --sizes список размеров опыта в словах (по умолчанию 2000,8000,20000), --seconds
секунд учёбы глубины на каждый размер, --passes сколько раз глубина проходит по услышанному
(1 — один проход, как в живом сне), --held сколько абзацев держится в стороне.
Выход: таблица — размер опыта, шаги и предметы глубины, точность предсказания следующего
слова (первым и в тройке) у счёта, у векторов, у глубины и у смеси трёх против базовой
частоты; вес глубины в состязании. Отложенные абзацы ум слышит впервые и по ним не учится;
меряются первые 1500 их слов (как в bench531).

Запуск: python3 scripts/bench538_deep.py [--sizes 2000,8000,20000] [--seconds 10] [--passes 1]
"""
from __future__ import annotations

import argparse
import importlib.util
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.mind import text  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.mind.mixer import blend  # noqa: E402


def _loader():
    """default_corpus замера 531 — тот же корпус и то же разбиение (числа сравнимы)."""
    spec = importlib.util.spec_from_file_location("bench531", os.path.join(ROOT, "scripts", "bench531_mind.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.default_corpus()


def feed(mind: Mind, paragraphs, words: int):
    """Слушать абзацы, пока не услышано words слов; возвращает услышанные номера предметов."""
    ids = []
    for p in paragraphs:
        for item, _ in text.tokens(p):
            ids.append(mind.lex.id(item))
        mind.hear(p, "файл")
        if len(ids) >= words + 2000:
            break
    return ids


def measure(mind: Mind, held, cap: int = 1500) -> dict:
    """Точность взглядов на отложенных абзацах (без учёбы, не более cap слов)."""
    for p in held:
        for item, _ in text.tokens(p):
            mind.lex.id(item)
    names = ("counted", "vectors", "depth", "blend")
    hit = {n: 0 for n in names}
    top3 = {n: 0 for n in names}
    base = total = 0
    bits = 0.0
    uni = [i for i, _ in mind.assoc.predict([], (), 12) if mind.lex.name(i).startswith("w:")][:3]
    for p in held:
        for item, kind in text.tokens(p):
            if kind != "w" or total >= cap:
                break
            number = mind.lex.id(item)
            soft = mind._soft(mind.words[-1]) if mind.words else []
            esoft = mind._esoft(soft, mind.history)
            counted = mind.assoc.predict(mind.history, soft, 10)
            vectors = mind.embed.top(mind.history, esoft, 10)
            depth = mind.deep.forecast(mind.deep.tail(mind.deep.cfg.ctx), 10)
            words_only = [(i, q) for i, q in counted if mind._is_word(i)]
            mixed = blend([words_only, vectors, depth], mind.mixer.share(), 10)
            for name, forecast in (("counted", counted), ("vectors", vectors), ("depth", depth), ("blend", mixed)):
                hit[name] += bool(forecast) and forecast[0][0] == number and not name == "counted" or (
                    name == "counted" and bool(forecast) and forecast[0][0] == number)
                top3[name] += any(i == number for i, _ in forecast[:3])
            base += number in uni
            bits += -math.log2(max(mind.assoc.probability(mind.history, number, soft, len(mind.lex)), 1e-12))
            mind._push(number, kind)
            mind.deep.note(number)
            total += 1
    n = max(1, total)
    out = {name: (hit[name] / n, top3[name] / n) for name in names}
    out["base"], out["bits"], out["n"] = base / n, bits / n, total
    return out


def run(paragraphs, held, words: int, seconds: float, passes: int) -> None:
    mind = Mind()
    ids = feed(mind, paragraphs, words)
    start = time.perf_counter()
    steps = mind.deep.learn(seconds)
    for _ in range(passes - 1):
        for number in ids:
            mind.deep.push(number)
        steps += mind.deep.learn(seconds)
    trained = time.perf_counter() - start
    r = measure(mind, held)
    share = mind.mixer.share()[2]
    print("слов {:>6} | глубина: шагов {:>5} ({:>7} предметов, {:.0f} п/с, проходов {}) | счёт {:.1%}/{:.1%} | векторы {:.1%} | "
          "глубина {:.1%}/{:.1%} | смесь {:.1%}/{:.1%} | частота {:.1%} | счёт {:.2f} бита | вес глубины {:.2f}".format(
              len(ids), mind.deep.steps, mind.deep.steps * mind.deep.cfg.ctx,
              mind.deep.steps * mind.deep.cfg.ctx / max(1e-9, trained), passes,
              r["counted"][0], r["counted"][1], r["vectors"][0], r["depth"][0], r["depth"][1],
              r["blend"][0], r["blend"][1], r["base"], r["bits"], share), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="2000,8000,20000")
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--passes", type=int, default=1)
    parser.add_argument("--held", type=int, default=40)
    args = parser.parse_args()
    paras = [p.strip() for p in _loader().split("\n") if p.strip()]
    train, held = paras[:-args.held], paras[-args.held:]
    for size in [int(s) for s in args.sizes.split(",")]:
        run(train, held, size, args.seconds, args.passes)


if __name__ == "__main__":
    main()
