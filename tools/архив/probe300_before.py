# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА 300 ДО КОДА — «ШОВ СО ШТОПОРОМ»: конец вида не развязан вопросом.

Столп «Поглощение без заминок», кандидат плана 11 «перенос СЕРЕДИНЫ
шаблона по смыслу после первых встреч» (остаток № 2 ревизии 85,
ослаблен этапами 298–299: ярус брата переносит стык первого шага,
середина ответа сырого предмета остаётся фрагментом до СВОИХ
встреч — честное анти-самоэхо).

Сценарий тот же, что у проб 298/299 (мурена — сырой предмет одного
класса, осётр — готовый вид сводки). Замеряет ПРОХОД двойника
шаг за шагом с шпионом этажей и вскрывает КОРНИ разрыва.

Запуск: python tools/probe300_before.py
Выход: ноль — разрыв ЗАФИКСИРОВАН (материал для этапа 300).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.core import absorbtwin, embedpair, embedq, embedq3  # noqa: E402
from agi.core import ownmodel, twinmentor, twinwalk  # noqa: E402


def say(state, phrase):
    """Одна реплика живого оборота (repl.turn)."""
    return repl.turn(phrase, state)


def floors(model, seed, ask, classes):
    """Проход каскада с именем этажа на каждом шаге (зеркало walk_state)."""
    marked = []
    walked = []
    floors_seen = []
    for _step in range(twinwalk._steps_cap(model)):
        window = (seed + marked)[-model.context:]
        if ask:
            window = ask + window[1:]
        chain_win = (seed + marked)[-4:]
        row = embedq3.row(model, ask, chain_win,
                          repeat=embedq3.window_repeat(seed + marked))
        src = "q3"
        if not row and len(window) >= 2:
            row = embedq.row(model, ask, window[-2], window[-1])
            src = "q"
        if not row and len(window) >= 2:
            row = twinmentor.row(model, ask, window[-2], window[-1],
                                 classes)
            src = "mentor"
        if not row and len(window) >= 2:
            row = embedpair.row(model, window[-2], window[-1])
            src = "pair"
        if not row:
            row = model._nexts.get(window[-1], {})
            src = "nexts"
        if not row:
            break
        ranked = sorted(row.items(), key=lambda it: (-it[1], it[0]))
        best = ranked[0][0]
        if ownmodel.OwnModel.is_end(best):
            floors_seen.append(src)
            break
        marked.append(best)
        walked.append(best[len("отв:"):] if best.startswith("отв:")
                      else best)
        floors_seen.append(src)
    return walked, floors_seen


def scene_first(state, model):
    """Сцена А: сырой предмет при готовом виде — проход ПЕРВОЙ встречи."""
    say(state, "мурена это рыба")
    first = say(state, "что ты знаешь про мурену")
    print("сцена А: ответ ветви 1-й встречи:",
          first.splitlines()[0])
    ask = model.own.ask_words()
    seed = absorbtwin._seed(state, "сводка")
    classes = absorbtwin._classes(state)
    walked, floor_list = floors(model, seed, ask, classes)
    print("сцена А: walk={}".format(walked))
    print("сцена А: этажи={}".format(floor_list))
    # Разрыв: проход обязан звучать головой шаблона («всё», «знаю»)
    head = ["всё", "знаю"]
    head_hits = [w for w in walked[:len(head)] if w in head]
    print("сцена А: голова шаблона {} из {} слов".format(
        len(head_hits), len(head)))
    return walked


def scene_second(state, model):
    """Сцена Б: ВТОРАЯ встреча — проход должен воспроизводить шаблон."""
    second = say(state, "что ты знаешь про мурену")
    ask = model.own.ask_words()
    seed = absorbtwin._seed(state, "сводка")
    classes = absorbtwin._classes(state)
    walked, floor_list = floors(model, seed, ask, classes)
    words = twinwalk.reply_words(model, second)
    print("сцена Б: walk={}".format(walked))
    print("сцена Б: этажи={}".format(floor_list))
    print("сцена Б: валюта ветви (первые 6): {}".format(words[:6]))
    print("сцена Б: покорневое воспроизведение={} (True — работа "
          "могла бы быть взята)".format(
              twinwalk.rooted(walked, words)))
    return walked, words


def scene_seam(state, model):
    """Сцена В: ШОВ «знак конца вида -> первое слово» — чем он был."""
    # СВОЙ шов мурены писался склейкой «хвост урока + цепь сводки»:
    # «конец:из разговора -> всё». Семя же прохода — tail(сводка),
    # чей знак — «конец:сводка». Вскрытие обоих переходов:
    own_seam = model._nexts.get("отв:конец:из разговора", {})
    seed_seam = model._nexts.get("отв:конец:сводка", {})
    print("сцена В: шов склейки «конец:из разговора» -> {}".format(
        own_seam))
    print("сцена В: шов семени «конец:сводка» -> {}".format(seed_seam))
    # Вопросный ключ у шва:
    ask = model.own.ask_words()
    print("сцена В: вопросный ключ шва (embedq) — "
          "q({}, рыба, конец:сводка)={}".format(
              ask, embedq.row(model, ["отв:мурену"],
                              "отв:рыба", "отв:конец:сводка")
              if ask else "пуст (шов без вопросного ключа)"))
    return own_seam, seed_seam


def scene_ready(state):
    """Сцена Д: сколько встреч предмет платит до готовности вида."""
    meetings = 0
    while meetings < 60:
        say(state, "что ты знаешь про мурену")
        meetings += 1
        if state.twin.ready("сводка"):
            break
    print("сцена Д: готовность на встрече {} (seqs={} totals={})".format(
        meetings, state.twin.seqs("сводка"), state.twin.totals("сводка")))
    return meetings


def main():
    state = AppState(ram=True)
    for _ in range(3):
        say(state, "осётр это рыба")
        say(state, "что ты знаешь про осётра")
    model = state.embed
    print("=== вид сводки осётра готов: {} ===".format(
        state.twin.ready("сводка")))
    scene_first(state, model)
    scene_second(state, model)
    scene_seam(state, model)
    scene_ready(state)
    print("ПРОТОКОЛ: разрыв зафиксирован — шов конца вида не развязан "
          "вопросом (материал этапа 300).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
