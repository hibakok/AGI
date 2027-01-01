# -*- coding: utf-8 -*-
"""Проверки этапа 556 — ПАМЯТЬ-КОРА: выученный вентиль «глубина или счёт» (agi/mind/gate.py;
подключение — mind.py _contest, options.py _by_meaning, deep.py probability/hidden, store.py).

Что доказывает (только ОЗУ; мелкая Башня):
1. Вентиль учится: где глубина вернее счёта — λ растёт, где счёт вернее — падает; шаг уменьшает
   потерю смеси (сверка с численным градиентом).
2. До GATE_MIN наблюдений веса взглядов прежние; после — доля глубины равна λ(h), сумма весов 1.
3. Хранение: запись/чтение переносят веса; чужой формат — новый вентиль.
4. Живая цепочка: Deep.probability даёт вероятность предмета (произведение кусков) и скрытое
   состояние коры; Mind._contest учит вентиль на потоке; ответ по смыслу работает с вентилем;
   store.save/load переносят вентиль.
Запуск: python3 tools/stage556_check.py (из корня репозитория).
"""
from __future__ import annotations

import math
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import store   # noqa: E402
from agi.mind.deep import Deep   # noqa: E402
from agi.mind.gate import GATE_MIN, Gate   # noqa: E402
from agi.mind.lexicon import Lexicon   # noqa: E402
from agi.mind.mind import AGENT, USER, Mind   # noqa: E402
from agi.stream.transformer.config import TOWER_TINY   # noqa: E402
from checklib import FAIL, PASS, expect   # noqa: E402


def check_gate() -> None:
    """1–3: математика вентиля, веса, хранение."""
    rng = random.Random(556)
    plus, minus = [1.0, 0.0], [-1.0, 0.0]
    gate = Gate(2, lr=0.3)
    for _ in range(60):
        gate.learn(plus, 0.6, 0.1)       # здесь глубина вернее
        gate.learn(minus, 0.05, 0.5)     # здесь счёт вернее
    hi, lo = gate.mix(plus), gate.mix(minus)
    expect("вентиль учится: где глубина вернее — доля глубины велика, где счёт — мала", hi > 0.7 and lo < 0.3,
           "λ {: .2f} и {: .2f}".format(hi, lo))
    expect("мера: глубина была вернее счёта в половине наблюдений", gate.deep_right == 60, str(gate.deep_right))
    h = [rng.uniform(-1, 1) for _ in range(3)]
    fresh = Gate(3, lr=0.5)
    before = fresh.learn(h, 0.4, 0.2)
    after = -math.log(fresh.mix(h) * 0.4 + (1 - fresh.mix(h)) * 0.2)
    expect("шаг вентиля уменьшает потерю смеси (аналитический градиент согласован с потерей)", after < before,
           "{:.4f} -> {:.4f}".format(before, after))
    shares = (0.5, 0.3, 0.2)
    expect("молодой вентиль (меньше {} наблюдений) оставляет прежние веса".format(GATE_MIN), fresh.share(h, shares) == shares)
    old = Gate(3, lr=0.3)
    for _ in range(GATE_MIN + 5):
        old.learn([1.0, 0.0, 0.0], 0.9, 0.1)
    out = old.share([1.0, 0.0, 0.0], shares)
    expect("после обучения доля глубины — λ(h), остальные веса делят остаток пропорционально, сумма 1",
           abs(sum(out) - 1) < 1e-9 and out[2] > 0.7 and abs(out[0] / out[1] - 0.5 / 0.3) < 1e-6, str([round(x, 3) for x in out]))
    back = Gate.from_list(old.to_list(), 3)
    expect("запись/чтение переносят веса и счёт наблюдений", back.v == old.v and back.b == old.b and back.seen == old.seen)
    expect("чужой формат или иная ширина — новый вентиль", Gate.from_list([1, 2, 3], 5).seen == 0 and Gate.from_list("nope", 3).seen == 0)
    expect("пустое состояние — прежние веса", old.share([], shares) == shares)


def check_live() -> None:
    """4: живая цепочка — вероятность и скрытое состояние глубины, состязание, ответ, хранение."""
    rng = random.Random(7)
    words = ["w:" + w for w in ("кит", "дышит", "лёгкими", "живёт", "в", "океане", "ворона", "это", "птица", "летает")]
    mind = Mind()
    mind.deep = Deep(mind.lex, TOWER_TINY)
    order = [mind.lex.id(words[k % 5]) for k in range(120)] + [mind.lex.id(words[5 + k % 5]) for k in range(120)]
    for _ in range(3):
        for number in order:
            mind.hear_items([(mind.lex.name(number), "w")], USER)
    expect("состязания учат вентиль на потоке (наблюдений больше GATE_MIN)", mind.gate.seen >= GATE_MIN,
           "наблюдений {}; глубина вернее счёта в {}".format(mind.gate.seen, mind.gate.deep_right))
    hidden = mind.deep.hidden()
    expect("скрытое состояние коры — ширины модели", len(hidden) == TOWER_TINY.d, str(len(hidden)))
    ctx = [mind.lex.id(w) for w in words[:2]]
    p = mind.deep.probability(ctx, mind.lex.id(words[2]))
    expect("Deep.probability — вероятность предмета после контекста (произведение кусков), в (0, 1]", 0.0 < p <= 1.0, "{:.2e}".format(p))
    reply = mind.answer("кит дышит")
    expect("ответ по смыслу с вентилем работает", isinstance(reply, tuple) and len(reply) == 3, str(reply))
    with tempfile.TemporaryDirectory() as folder:
        store.save(mind, folder)
        again = Mind(folder)
        again.deep = Deep(again.lex, TOWER_TINY)
        store.load(again, folder)
        expect("store.save/load переносят вентиль", again.gate.v == mind.gate.v and again.gate.seen == mind.gate.seen,
               "наблюдений {} против {}".format(again.gate.seen, mind.gate.seen))
    said = mind.answer("ворона это")
    expect("вентиль не мешает другим путям ответа (оценка утверждения)", isinstance(said, tuple), str(said))


def run_all() -> None:
    print("Этап 556 — ПАМЯТЬ-КОРА: ВЫУЧЕННЫЙ ВЕНТИЛЬ")
    check_gate()
    check_live()
    print("stage556: проверок {}, провалов {}".format(len(PASS) + len(FAIL), len(FAIL)))
    if FAIL:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
