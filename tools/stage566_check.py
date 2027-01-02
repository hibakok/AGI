# -*- coding: utf-8 -*-
"""Проверка этапа 566 — КОРА УМА РАСТЁТ ПО ОПЫТУ: лестница ширины и экспертов, рост без круга, голос по кэшу.

Зачем: до этапа кора ума всю жизнь оставалась d128×4 — перенос роста был подключён только к Башне
старого Потока. Проверяет малой лестницей (deepgrow.LADDER/EXPERTS_AT с малыми отметками, TOWER_TINY):
1. до отметки кора не растёт; на отметке растёт САМА в начале шага сна, перенос сохраняет функцию
   (потеря и вероятности того же окна — в пределах шума), правило обучения и счётчик шагов — прежние;
   вторая отметка ширины и отметка экспертов — на выросшей коре; повторно — никогда;
2. вентиль выросшей коры — k копий (та же доля глубины); старая разреженная кора: to_dense свежей
   совпадает с плотной (нулевой маршрутизатор), старая разреженная на отметке растёт в ширину сама;
3. нить фонового сна растит кору; круг работников после роста видит замену коры (stale) и закрывается;
   запись и чтение переносят выросшую кору и счётчик услышанного (файл кусками равен целому);
4. голос по кэшу ключей совпадает с прежним голосом (полный ход на каждой строке) слово в слово;
   прогноз (сборка слова лучом) и вероятность предмета по кэшу равны прежним — полный ход на каждом шаге.
Отрицательный контроль: на коде до этапа кора ума в ширину не растёт никогда — пункт 1 красный.
Запуск: python3 tools/stage566_check.py (или tools/stagerun.py 566).
"""
from __future__ import annotations

import os
import random
import sys
import time
from array import array

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

from checklib import FAIL, PASS, expect  # noqa: E402

from agi.mind import deepgrow, deeppool, deepsleep  # noqa: E402
from agi.mind import text as mind_text  # noqa: E402
from agi.mind.deep import ASSEMBLE_BEAM as BEAM, ASSEMBLE_BRANCH as BRANCH, PIECES_MAX as PIECES  # noqa: E402
from agi.mind.deep import Deep  # noqa: E402
from agi.mind.deepvoice import top_rows  # noqa: E402
from agi.mind.gate import Gate  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.mind.roles import FILE_ROLE, ROLES, SPEAK_ROWS, USER_ROLE  # noqa: E402
from agi.stream.subwords import MARK  # noqa: E402
from agi.stream.transformer import store as tower_store  # noqa: E402
from agi.stream.transformer.config import TOWER_TINY  # noqa: E402
from agi.stream.transformer.experts import to_dense, to_experts  # noqa: E402
from agi.stream.transformer.model import Tower  # noqa: E402

from agi.mind.speller import MARK_NAME, NAME  # noqa: E402

SMALL = TOWER_TINY                                   # d16×2 — рождение
WIDE = TOWER_TINY._replace(d=32, dff=64, heads=4)    # d32×2 — ступень ширины 1
WIDER = TOWER_TINY._replace(d=64, dff=128, heads=8)   # d64×2 — ступень ширины 2
MARK1, MARK2, MARK3 = 200, 400, 600                  # услышанные строки: отметки малой лестницы
LADDER = ((MARK1, WIDE), (MARK2, WIDER))
EXPERTS = 4
NAMES = ["w:x", "w:y", "w:z", "w:t"]


class _Ladder:
    """Подмена лестницы малой: отметки и ступени для TOWER_TINY; выход — прежние числа."""

    def __enter__(self):
        self.old = deepgrow.LADDER, deepgrow.EXPERTS_AT, deepgrow.EXPERTS_TO
        deepgrow.LADDER, deepgrow.EXPERTS_AT, deepgrow.EXPERTS_TO = LADDER, MARK3, EXPERTS
        return self

    def __exit__(self, *exc) -> None:
        deepgrow.LADDER, deepgrow.EXPERTS_AT, deepgrow.EXPERTS_TO = self.old


def _raises(fn) -> bool:
    try:
        fn()
    except ValueError:
        return True
    return False


def _hear_to(d: Deep, lex: Lexicon, target: int) -> None:
    """Слышать слова по кругу, пока кора не услышала target строк."""
    i = 0
    while d.heard < target:
        d.push(lex.id(NAMES[i % len(NAMES)]))
        i += 1


def _window(d: Deep, lex: Lexicon, size: int) -> array:
    """Окно из size строк словаря коры (строки произношения, не номера предметов)."""
    return array("q", d._rows_of([lex.id(n) for n in NAMES * ((size + 3) // 4)], False)[:size])


def check_ladder() -> None:
    lex = Lexicon()
    with _Ladder():
        d = Deep(lex, SMALL)
        _hear_to(d, lex, MARK1 - 20)
        d.learn(1.0, limit=30)
        expect("до отметки кора не растёт", tower_store.same_shape(d.cfg, SMALL) and not d.ripe())
        window = _window(d, lex, SMALL.ctx)
        old = d.tower
        before = old.loss(window)
        rule = old.cfg._asdict()
        _hear_to(d, lex, MARK1 + 20)
        expect("отметка пройдена — расти пора", d.ripe())
        grown = d.grow()
        expect("на отметке ширины кора выросла сама", grown and tower_store.same_shape(d.cfg, WIDE) and d.cfg.experts == 1)
        after = d.tower.loss(window)
        expect("перенос сохраняет функцию: потеря того же окна в пределах 1e-3",
               abs(after - before) / before < 1e-3, "{:.5f} -> {:.5f}".format(before, after))
        first = old.probs_last(window[:-1])
        second = d.tower.probs_last(window[:-1])
        expect("вероятности того же окна — в пределах 1e-3", max(abs(x - y) for x, y in zip(first, second)) < 1e-3)
        expect("правило обучения коры и счётчик шагов — прежние",
               all(d.cfg._asdict()[k] == rule[k] for k in ("lr", "anneal", "warmup", "wscale")) and d.tower.t == old.t)
        expect("размер словами для «статуса»", d.shape() == "d32×2")
        _hear_to(d, lex, MARK2 + 20)
        d.learn(1.0, limit=20)
        expect("вторая отметка: в начале шага сна кора выросла снова", tower_store.same_shape(d.cfg, WIDER) and d.shape() == "d64×2")
        _hear_to(d, lex, MARK3 + 20)
        d.learn(1.0, limit=20)
        expect("третья отметка: выросшая кора — в смесь экспертов",
               d.cfg.experts == EXPERTS and "0.Wr" in d.tower.p and d.cfg.d == WIDER.d and d.shape() == "d64×2, 4 экспертов")
        expect("прогноз перестроенной коры работает", len(d.forecast([lex.id(n) for n in NAMES[:2]], 1)) == 1)
        d.learn(1.0, limit=5)
        expect("повторно кора не растёт", not d.grow() and not d.ripe())
        e = Deep(lex, SMALL)
        joined = b"".join(d.parts())
        expect("файл глубины кусками равен целому (to_bytes)", joined == d.to_bytes())
        ok = e.load_bytes(joined)
        expect("запись и чтение переносят выросшую кору и счётчик услышанного",
               ok and tower_store.same_shape(e.cfg, d.cfg) and e.heard == d.heard and e.shape() == d.shape())


def check_gate() -> None:
    rng = random.Random(3)
    gate = Gate(16)
    gate.v = [rng.uniform(-1.0, 1.0) for _ in range(16)]
    gate.b, gate.seen, gate.deep_right = 0.3, 70, 20
    h = [rng.uniform(-1.0, 1.0) for _ in range(16)]
    big = gate.grown(32)
    expect("вентиль выросшей коры: k копий — та же доля глубины, опыт сохранён",
           abs(big.mix(h * 2) - gate.mix(h)) < 1e-12 and big.seen == 70 and big.deep_right == 20)
    expect("вентиль некратной ширины — новый", all(w == 0.0 for w in gate.grown(24).v))


def check_legacy() -> None:
    lex = Lexicon()
    tw = Tower(40, SMALL, seed=3)
    ids = array("q", [i % 40 for i in range(12)])
    before = tw.loss(ids)
    quiet = to_dense(to_experts(tw, SMALL._replace(experts=3), noise=0.0))
    expect("to_dense свежей разреженной (нулевой маршрутизатор): потеря та же",
           abs(quiet.loss(ids) - before) < 1e-4, "{:.5f} -> {:.5f}".format(before, quiet.loss(ids)))
    noisy = to_dense(to_experts(tw, SMALL._replace(experts=3), noise=1e-3))
    expect("to_dense с шумом разбивки: потеря в пределах 1e-2", abs(noisy.loss(ids) - before) / before < 1e-2)
    expect("отказ: плотную в плотную", _raises(lambda: to_dense(tw)))
    with _Ladder():
        d = Deep(lex, SMALL)
        _hear_to(d, lex, 150)
        d.learn(1.0, limit=10)
        d.tower = to_experts(d.tower, d.cfg._replace(experts=3), noise=0.0)   # кора, родившаяся разреженной до этапа
        d.cfg = d.tower.cfg
        window = _window(d, lex, SMALL.ctx)
        was = d.tower.loss(window)
        _hear_to(d, lex, MARK1 + 10)
        grown = d.grow()
        expect("старая разреженная кора на отметке растёт в ширину: плотная и больше",
               grown and d.cfg.experts == 1 and tower_store.same_shape(d.cfg, WIDE))
        expect("сборка + перенос свежей разреженной: потеря в пределах 1e-3",
               abs(d.tower.loss(window) - was) / was < 1e-3, "{:.5f} -> {:.5f}".format(was, d.tower.loss(window)))


def check_sleep_and_pool() -> None:
    lex = Lexicon()
    with _Ladder():
        d = Deep(lex, SMALL)
        _hear_to(d, lex, MARK1 - 30)
        d.learn(1.0, limit=5)
        pool = deeppool.PoolSleep(d, 2)              # два работника — круг, как на 3+ ядрах
        expect("до роста круг работников не считает кору чужой", not pool.stale())
        _hear_to(d, lex, MARK1 + 30)
        d.grow()
        expect("после роста круг видит ЗАМЕНУ коры (stale)", pool.stale())
        pool.close()
        d2 = Deep(lex, SMALL)
        _hear_to(d2, lex, MARK1 + 30)
        saver = deepsleep.Sleeper(d2, workers=0)     # сон одной нитью — расти обязан сам
        saver.resume()
        end = time.monotonic() + 60.0
        while time.monotonic() < end and d2.cfg.d < WIDE.d:
            time.sleep(0.05)
        saver.stop()
        expect("нить фонового сна сама выращивает кору на отметке", tower_store.same_shape(d2.cfg, WIDE) and saver.error is None,
               str(saver.error))
        expect("после роста нить продолжает учить: шаги есть", saver.steps > 0)


def _slow_voice(d: Deep, ground, limit: int):
    """Эталон прежнего голоса: полный ход на каждой строке (как до этапа 566)."""
    rows = d._voice_context(ground, limit)
    live = min(len(d.names), d.engine().live)
    words, probs, pieces, ended = [], [], [], False
    for _ in range(2 * limit):
        if len(rows) >= d.cfg.ctx:
            break
        each = d.engine().probs_last(array("q", rows))
        ranked = top_rows(each[:live], 2)
        if not ranked:
            break
        row = ranked[0][0]
        name = d.names[row]
        rows.append(row)
        boundary = name == MARK_NAME or (name.startswith(NAME) and name[len(NAME):].startswith(MARK))
        if boundary:
            d._flush_word(pieces, words)
            pieces = []
            if name == MARK_NAME:
                continue
        probs.append(float(each[row]))
        if name in ROLES or name.startswith("e:"):
            ended = True
            break
        if name.startswith(NAME):
            pieces.append(name)
            continue
        d._flush_word(pieces, words)
        pieces = []
        words.append(mind_text.plain(name))
    d._flush_word(pieces, words)
    return words, probs, ended


def check_voice() -> None:
    lex = Lexicon()
    d = Deep(lex, TOWER_TINY._replace(ctx=32))
    d.role(USER_ROLE)                                # вопрос человека — в потоке, как в живом обороте
    for name in ("x", "y"):
        d.push(lex.id("w:" + name))
    ground = [(FILE_ROLE, "x y z"), (FILE_ROLE, "t x y")]
    limit = min(SPEAK_ROWS, d.cfg.ctx // 2 - 1)
    want = ([], [], False)
    for _ in range(3000):
        d.lesson(ground, "x y", "z t", replay=False)
        want = _slow_voice(d, ground, limit)
        if want[0] and d.ready():                     # молодая кора (шагов меньше разгона) голоса не даёт
            break
    got = d.speak(ground)
    ok = got is not None and want[0] and got[0] == want[0] and got[2] == want[2] and len(got[1]) == len(want[1])
    expect("голос по кэшу и голос полным ходом — одни слова, концы и вероятности (1e-6)",
           ok and all(abs(x - y) < 1e-6 for x, y in zip(got[1], want[1])), "{} против {}".format(got, want))


def _full_forecast(d: Deep, ctx, top: int) -> list:
    """Эталон прежнего прогноза: полный ход на каждом шаге луча (до этапа 566)."""
    rows = d._rows_of(ctx, False)[-(d.cfg.ctx - 1 - PIECES):]    # то же окно с запасом на куски, что у прогноза
    if not rows:
        return []
    probs = d.engine().probs_last(array("q", rows))
    live = min(len(d.names), len(probs))
    ranked = [(r, p) for r, p in top_rows(probs[:live], top + len(ROLES)) if d.names[r] not in ROLES][:top]   # как прежде
    words, beam = {}, []
    for row, p in ranked:
        name = d.names[row]
        if not name.startswith(NAME):
            words[d.lex.id(name)] = max(words.get(d.lex.id(name), 0.0), p)
        elif name[len(NAME):].startswith(MARK):
            beam.append((rows + [row], [name], p))
    for _ in range(PIECES):
        grown = []
        for context, pieces, q in beam:
            each = d.engine().probs_last(array("q", context[-(d.cfg.ctx - 1):]))
            mids = sorted(((each[r], r) for r in d._mid if r < len(each)), reverse=True)[:BRANCH]
            item = d.lex.id(d.speller.word(pieces))
            words[item] = max(words.get(item, 0.0), q * (1.0 - sum(pm for pm, _r in mids)))
            for pm, r in mids:
                grown.append((context + [r], pieces + [d.names[r]], q * pm))
        if not grown:
            break
        grown.sort(key=lambda cand: -cand[2])
        beam = grown[:BEAM]
    return sorted(words.items(), key=lambda kv: -kv[1])[:top]


def _full_probability(d: Deep, ctx, item: int) -> float:
    """Эталон прежней вероятности предмета: полный ход перед каждым куском."""
    rows = d._rows_of(ctx, False)[-(d.cfg.ctx - 1):]
    p = 1.0
    for row in d._rows_of([item], False):
        each = d.engine().probs_last(array("q", rows[-(d.cfg.ctx - 1):]))
        p *= max(float(each[row]), 1e-12)
        rows.append(row)
    return p


def check_forecast() -> None:
    lex = Lexicon()
    d = Deep(lex, TOWER_TINY._replace(ctx=64))    # окно вмещает контекст и путь луча без сдвига
    names = ["w: кот", "w: кит", "w: вода", "w: ворона", "w: кислород", "w: дверь", "w:дышит", "e:."]
    items = []
    for name in names:
        d.push(lex.id(name.strip()))
        items.append(lex.id(name.strip()))
    d.learn(2.0, limit=40)
    rng = random.Random(5)
    same = 0
    for _ in range(8):
        ctx = [rng.choice(items) for _ in range(rng.randrange(1, 4))]
        got, want = d.forecast(ctx, 6), _full_forecast(d, ctx, 6)
        same += [i for i, _p in got] == [i for i, _p in want] and all(abs(x - y) < 1e-5 for (_i, x), (_j, y) in zip(got, want))
    expect("прогноз по кэшу равен прогнозу полным ходом (8 случайных контекстов, 1e-5)", same == 8, "{} из 8".format(same))
    gap = max(abs(d.probability(items[:3], it) - _full_probability(d, items[:3], it)) for it in items)
    expect("вероятность предмета по кэшу равна прежней (1e-5)", gap < 1e-5, "{:.2e}".format(gap))


def run_all() -> None:
    print("Этап 566 — КОРА УМА РАСТЁТ ПО ОПЫТУ")
    for fn in (check_ladder, check_gate, check_legacy, check_sleep_and_pool, check_voice, check_forecast):
        fn()
    print("stage566: проверок {}, провалов {}".format(len(PASS) + len(FAIL), len(FAIL)))
    if FAIL:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
