#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диагностика этапа 293: почему столкновение осётра перестало поглощаться.

Воспроизводит сценарий stage282_check._two_subjects() (мурена 12 встреч,
осётр уроками, потом 9 «что ты знаешь про осётра») и на КАЖДОЙ встрече
печатает: проход двойника (walk), слова ответа (reply_words), где расходится,
и какой ряд давал _chain_ranked на первом расхождении.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_learn  # noqa: E402


def main() -> None:
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    for i in range(12):
        repl_learn("что ты знаешь про мурену", state)
    repl_learn("осётр — это рыба", state)
    repl_learn("осётр живёт в реке", state)
    print("=== 9 встреч «что ты знаешь про осётра» ===")
    for meet in range(9):
        reply, reason, _ = repl_learn("что ты знаешь про осётра", state)
        row = state.twin.rows().get("сводка") or {}
        absorbed = reason.startswith("поглощение порождением")
        print("встреча {}: absorbed={} seqs={} totals={}".format(
            meet + 1, absorbed, row.get("seqs", 0), row.get("totals", 0)))
        if not absorbed:
            print("  причина: {}".format(reason[:80]))
            print("  ответ ветви: {}".format(reply.replace("\n", " | ")[:100]))
    # Прямой разбор прохода после последней встречи
    from agi.core import absorbtwin, ownmodel, twinwalk

    model = state.embed
    twin = state.twin
    kind = "сводка"
    tail = twin.tail(kind)
    ask = model.own.ask_words()
    print("\n=== прямой проход twinwalk после 9 встреч ===")
    print("tail:", tail)
    print("ask:", ask)
    walked, complete = twinwalk.walk_state(model, tail, ask)
    print("walked:", walked)
    print("complete:", complete)
    # Сверка с последним ответом
    reply, _, _ = repl_learn("что ты знаешь про осётра", state)
    words = twinwalk.reply_words(model, reply)
    print("reply_words:", words)
    print("rooted:", twinwalk.rooted(walked, words) if walked else None)
    print("steps_cap:", absorbtwin.steps_for(model))
    print("chain_cap:", model.own.chain_cap())
    # Где расходится: пошаговый проход с печатью рангов
    print("\n=== пошаговый проход ===")
    marked = []
    chain = list(tail) + marked
    for step in range(min(20, len(words) + 2)):
        window = (tail + marked)[-model.context:]
        if ask:
            window = ask + window[1:]
        ranked = twinwalk._chain_ranked(model, window, ask, tail + marked)
        fresh = [w for w in ranked
                 if w != window[-1] or twinwalk._pair_knows(model, window, w)]
        want = "отв:" + words[step] if step < len(words) else "<конец>"
        print("шаг {}: хочу={} беру={} (топ-5: {})".format(
            step, want,
            fresh[0] if fresh else "<тупик>",
            [(w, m) for w, m in list(
                _ranked_with_meets(model, window, ask, tail + marked))[:5]]))
        if not fresh:
            break
        if ownmodel.OwnModel.is_end(fresh[0]):
            print("  -> знак конца")
            break
        marked.append(fresh[0])
    print("marked:", marked)
    print("хотел :", [ownmodel.OwnModel.MARK + w for w in words])


def _ranked_with_meets(model, window, ask, chain):
    """Топ ранга с встречами — копия _chain_ranked с сортировкой."""
    from agi.core import embedpair, embedq, embedq3

    if not window:
        return []
    last = window[-1]
    prev = window[-2] if len(window) > 1 else None
    chain_window = (chain if chain is not None else window)[-4:]
    row = embedq3.row(model, ask, chain_window)
    source = "q3"
    if not row:
        row = embedq.row(model, ask, prev, last) if prev else {}
        source = "q"
    if not row:
        row = embedpair.row(model, prev, last) if prev else {}
        source = "pair"
    if not row:
        row = model._nexts.get(last, {})
        source = "nexts"
    if not row:
        row = model._follows.get(last, {})
        source = "follows"
    print("    [{}: prev={} last={}]".format(source, prev, last))
    return sorted(row.items(), key=lambda item: (-item[1], item[0]))


if __name__ == "__main__":
    main()
