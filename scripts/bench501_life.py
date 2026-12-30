# -*- coding: utf-8 -*-
"""ЖИЗНЬ БАШНИ (этап 501): честная мера «живого опыта» против прежнего режима — при равном времени.

Лабораторные замеры (bench498_tower) учат Башню ОДНИМ проходом по подряд идущим токенам —
а живая программа так не живёт: история сна — последние 65 тыс. токенов (обрезка при
2×HISTORY), подача из сети ~1600 т/с, работник сна за круг учит 20 окон (2560 токенов,
~0,56 с) — за круг истории прибывает ~900 токенов. ПРЕЖНИЙ режим (до этапа 501): курсор
по истории с кругами — Башня снова и снова учит последние 65 тыс. токенов, всё старше
окна забывает навсегда. ЖИВОЙ режим (этап 501): свежие окна — один раз, остаток
мощности — репетиция блоков своего резервуара по учебному прогрессу, слепой круг —
лишь остатком.

Оба режима живут одну и ту же жизнь: тот же поток токенов документации, та же история
с обрезкой (настоящие кирпичики Потока), то же число кругов; экзамен — замороженный текст
(scripts/exam_holdout.txt, следующие `held` токенов), перплексия по ПОЛНОМУ словарю
(6000 слов + «редкое») и частотная база жизни, как в bench498_tower. Снимается в точках
жизни (по умолчанию 100/200/300 тыс. токенов).

Запуск: python3 scripts/bench501_life.py [--life 300000] [--marks 100000,200000,300000]
        [--per-round 900] [--held 600] [--seed 0] [--tiny]
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
import time
from array import array
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from bench_stream import corpus as docs_corpus, holdout as exam_text  # noqa: E402
from agi.stream.chunkmix import HISTORY  # noqa: E402
from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.neuro.net import SPAN  # noqa: E402
from agi.stream.rehearse import Reservoir  # noqa: E402
from agi.stream.rehearsemix import RehearseMix  # noqa: E402
from agi.stream.tokens import Vocab, tokenize  # noqa: E402
from agi.stream.towermix import TowerMix  # noqa: E402
from agi.stream.towerpool import POOL_TOKENS  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE, TOWER_TINY  # noqa: E402

RARE = DEFAULT.vocab_max


def rows_of(ids: list) -> array:
    """Номера токенов -> строки словаря Башни (сверх vocab_max — одна строка «редкое»)."""
    return array("q", [i if i < RARE else RARE for i in ids])


class Life(TowerMix, RehearseMix):
    """Минимальный фасад жизни: состав круга и резервуар — НАСТОЯЩИЕ методы Потока, история та же."""

    def __init__(self, ids, cfg, priors, seed: int, ctx: int) -> None:
        self.config, self.rng = DEFAULT._replace(tower=cfg), random.Random(501)   # конфиг списка — тот же, что у Башни
        self.neuro = SimpleNamespace(span=SPAN)
        self.background_steps = 0
        self.history: list = []
        self.trcarry, self.trlead = [], []
        self.trehearse = Reservoir(DEFAULT.tower_rehearse_tokens, SPAN, DEFAULT.neuro.batch, self.rng)
        self._tower_pool, self._tower_other, self.tretention, self.tshare = None, None, None, 0.0
        self.ttokens, self.tspeed, self._tower_job_tokens, self.dirty = 0, None, 0, False
        self.tcursor, self.tlap, self.tepochs = ctx, 0, 0
        self.tower = Tower(RARE + 1, cfg, priors, seed)
        self.ids, self.at = ids, 0

    def hear(self, n: int) -> None:
        """Жизнь идёт: n новых токенов в историю; сверх 2×HISTORY — старое в резервуар (как Stream._remember)."""
        self.history.extend(self.ids[self.at:self.at + n])
        self.at += n
        if len(self.history) > 2 * HISTORY:
            cut = len(self.history) - HISTORY
            _taken, self.trcarry, self.trlead = self._blocks_feed(
                self.trehearse, self.trcarry, self.trlead, self.history[:cut], self.background_steps)
            del self.history[:cut]
            self.tcursor, self.tlap = max(0, self.tcursor - cut), max(0, self.tlap - cut)

    def round_alive(self) -> dict:
        """Круг ЖИВОГО режима: 20 окон состава круга (свежие -> репетиция -> слепой круг), шаг на каждое;
        прогресс блока репетиции — в резервуар (то же, что работник и сбор)."""
        jobs, slots = self._tower_jobs(POOL_TOKENS // self.config.tower.ctx)
        kinds = {"свежие": 0, "репетиция": 0, "круг": 0}
        for w, slot in zip(jobs[0] if jobs else [], slots[0] if slots else []):
            before = self.tower.step(w)
            if slot is None:
                kinds["свежие"] += 1
            elif slot >= 0:
                kinds["репетиция"] += 1
                self.trehearse.note(slot, before, self.tower.loss(w), self.background_steps)
            else:
                kinds["круг"] += 1
        self.background_steps += 5
        return kinds

    def round_old(self) -> int:
        """Круг ПРЕЖНЕГО режима (до этапа 501): курсор по истории с кругами — в точности прежний
        _tower_pool_turn на одного работника. -> число шагов."""
        ctx = self.config.tower.ctx
        start = self.tcursor
        if start + POOL_TOKENS + ctx > len(self.history):
            start, self.tepochs = 0, self.tepochs + 1
        chunk = self._tower_rows(self.history[start:start + POOL_TOKENS + ctx])
        for s in range(0, len(chunk) - ctx, ctx):
            self.tower.step(chunk[s:s + ctx + 1])
        self.tcursor = min(start + POOL_TOKENS, len(self.history))
        self.background_steps += 5
        return max(0, (len(chunk) - ctx) // ctx)


def exam(life: Life, exam_rows: array, counts: list, total: int) -> tuple[float, float]:
    """Экзамен: перплексия последней позиции окна из ctx предыдущих токенов по ПОЛНОМУ словарю
    (6000 слов + «редкое»), контекст перед началом — конец истории; рядом — частотная база жизни."""
    ctx = life.config.tower.ctx
    full = rows_of(life.history[-ctx:]) + exam_rows
    loss = base = 0.0
    for pos in range(ctx, len(full)):
        life.tower.loss(full[pos - ctx:pos + 1])
        loss += life.tower.pos_loss[ctx - 1]
        base -= math.log((counts[full[pos]] + 0.1) / (total + 0.1 * (RARE + 1)))
    held = len(full) - ctx
    return math.exp(loss / held), math.exp(base / held)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--life", type=int, default=300000)
    ap.add_argument("--marks", default="")
    ap.add_argument("--per-round", type=int, default=900)     # новых токенов истории за круг работника
    ap.add_argument("--held", type=int, default=600)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tiny", action="store_true")             # дымовая проба: малая Башня
    ap.add_argument("--regime", default="оба", choices=["оба", "прежде", "живой"])   # один режим — своим процессом (параллельно)
    args = ap.parse_args()
    cfg = TOWER_TINY if args.tiny else TOWER_LIVE
    words = tokenize(docs_corpus())
    vocab = Vocab(DEFAULT)
    ids = vocab.encode(" ".join(words[:args.life]))
    counts = [0] * (RARE + 1)
    for i in ids:
        counts[i if i < RARE else RARE] += 1
    total = sum(counts)
    priors = [math.log((c + 0.1) / (total + 0.1 * (RARE + 1))) for c in counts]
    exam_ids = vocab.encode(" ".join(tokenize(exam_text())[:args.held]))
    exam_rows = rows_of(exam_ids)
    marks = sorted(set([int(m) for m in args.marks.split(",") if m]
                       + [args.life // 3, args.life * 2 // 3, args.life]))   # без --marks: трети жизни
    print("ЖИЗНЬ БАШНИ d=%d слоёв=%d: жизнь %d т, за круг +%d т, работник %d окон; экзамен %d т" % (
        cfg.d, cfg.layers, args.life, args.per_round, POOL_TOKENS // cfg.ctx, len(exam_rows)), flush=True)
    rounds = args.life // args.per_round

    def phase(life: Life) -> str:
        """Фаза косинусного круга спуска (0…1) на момент отметки: тёплый рестарт возвращает шаг к lr — метки в разных фазах несравнимы."""
        cycle = life.tower.cfg.cycle
        return "фаза %.2f" % ((life.tower.t % cycle) / cycle) if cycle else "без круга"

    for regime in (("прежде", "живой") if args.regime == "оба" else (args.regime,)):
        life = Life(ids, cfg, priors, args.seed, cfg.ctx)
        t0 = time.process_time()
        steps, total_kinds = 0, {"свежие": 0, "репетиция": 0, "круг": 0}
        mark_at = 0
        for r in range(1, rounds + 1):
            life.hear(args.per_round)
            if regime == "живой":
                kinds = life.round_alive()
                steps += sum(kinds.values())
                for k in kinds:
                    total_kinds[k] += kinds[k]
            else:
                steps += life.round_old()
            lived = r * args.per_round
            while mark_at < len(marks) and (marks[mark_at] <= lived or r == rounds):   # отметка достигнута; последняя — в конце кругов (900 × круг не даёт ровно 100 000)
                label, mark_at = marks[mark_at], mark_at + 1
                ppl, base = exam(life, exam_rows, counts, total)
                spent = time.process_time() - t0
                if regime == "прежде":
                    print("  жизнь %7d т: ПРЕЖНИЙ режим — Башня %6.1f (%.2f базы), шагов %d, слепых кругов %d, %s; %.0f с" % (
                        label, ppl, ppl / base, steps, life.tepochs, phase(life), spent), flush=True)
                else:
                    print("  жизнь %7d т: ЖИВОЙ режим   — Башня %6.1f (%.2f базы), шагов %d (свежих %d, репетиций %d, слепых %d), "
                          "в резервуаре %d бл., репетиций всего %d, %s; %.0f с" % (
                              label, ppl, ppl / base, steps, total_kinds["свежие"], total_kinds["репетиция"],
                              total_kinds["круг"], life.trehearse.size(), life.trehearse.rehearsed, phase(life), spent), flush=True)


if __name__ == "__main__":
    main()
