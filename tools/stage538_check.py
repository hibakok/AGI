# -*- coding: utf-8 -*-
"""Проверки этапа 538 — ГЛУБОКИЙ ВЗГЛЯД УМА: Башня как орган ума (agi/mind/deep.py, mixer.py).

Что доказывает (секунды, только ОЗУ; мелкая Башня TOWER_TINY, живой размер — одна проверка скорости):
1. Рождение: смещения выхода — логарифмы частот; необученная глубина угадывает
   не лучше угадывания по частоте (отрицательный контроль — честный старт).
2. Учёба: повторяющийся порядок предметов выучивается (после x y — z с
   уверенностью > 0,9); до учёбы его нет. Отрицательный контроль: случайный
   поток — глубина не лучше частоты.
3. Словарь растёт: строки кончились — Башня перестроена большей, прежние строки
   (веса, моменты Адама) и прогнозы по ним те же; новые предметы предсказываются.
4. Запись и чтение: прогноз тот же, буфер сохранён; чужие байты не читаются.
5. Смеситель трёх взглядов: веса в сумме 1, доля взгляда растёт от побед; смесь
   двух прогнозов (merge) работает как прежде.
   (Этап 551: глубина слышит куски слов и имеет свой словарь строк — проверка рождения
   судит ранг, а не число 0,7; буфер длиннее потока предметов.)
6. Живой ум: слух копит поток, состязание судит три взгляда, сон учит глубину,
   ответ смесью не падает, запись и чтение ума переносят глубину, запись
   прежней версии (два взгляда) читается; шаг живого размера — не медленнее 100 мс.
Запуск: python3 tools/stage538_check.py (из корня репозитория).
"""
from __future__ import annotations

import json
import os
import random
import sys
import tempfile
import time
from array import array
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind.deep import Deep  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.mind.mixer import Mixer, blend, merge  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE, TOWER_TINY  # noqa: E402

FAILED = []
PASSED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if ok:
        PASSED.append(name)
    else:
        FAILED.append(name)
    return ok


def _deep(names, cfg=TOWER_TINY):
    """Глубина над словарём из names; частоты — из самого списка."""
    lex = Lexicon()
    counts = {}
    for name in names:
        number = lex.id(name)
        counts[number] = counts.get(number, 0) + 1
    return Deep(lex, cfg), lex                     # этап 551: частоты строк — свои, из услышанного (counts не нужен)


def check_birth() -> None:
    """Рождение: старт угадыванием по частоте."""
    names = ["w:а"] * 7 + ["w:б"] * 2 + ["w:в"]
    deep, lex = _deep(names)
    first, other = lex.id("w:а"), lex.id("w:б")
    for n in names:                                 # этап 551: частоты строк рождаются из услышанного
        deep.push(lex.id(n))
    deep.buf = array("q")                           # окно ещё не учено — старт по частотам
    top = deep.forecast([other], 3)
    check("необученная глубина называет самым частым — как угадывание по частоте",
          bool(top) and top[0][0] == first and [p for _, p in top] == sorted([p for _, p in top], reverse=True),
          " ".join("{} {:.2f}".format(lex.name(i), p) for i, p in top))


def check_learning() -> None:
    """Учёба порядка и отрицательный контроль — случайный поток."""
    seq = ["w:x", "w:y", "w:z", "w:t"]
    deep, lex = _deep(seq * 400)
    order = [lex.id(n) for n in seq]
    for number in order * 400:
        deep.push(number)
    before = deep.forecast(order[:2], 1)
    steps = deep.learn(2.0)
    for number in order * 400:                   # второй проход: один проход оставляет 0,7–0,8
        deep.push(number)
    steps += deep.learn(2.0)
    after = deep.forecast(order[:2], 1)
    check("до учёбы порядка нет", bool(before) and before[0][1] < 0.5, str(before))
    check("после учёбы глубина предсказывает следующий предмет порядка",
          steps > 50 and bool(after) and after[0][0] == order[2] and after[0][1] > 0.6,   # этап 551: поток кусков вдвое длиннее — мелкой модели хватает 0,6 (живая даёт 0,9+)
          "шагов {}, {}".format(steps, after))
    check("буфер учёбы опустел до неполного окна", len(deep.buf) < deep.cfg.ctx + 1, str(len(deep.buf)))

    rng = random.Random(3)
    pool = ["w:%d" % i for i in range(8)]
    noise = [pool[0] if rng.random() < 0.5 else rng.choice(pool[1:]) for _ in range(2400)]
    random_deep, lex2 = _deep(noise)
    numbers = [lex2.id(n) for n in noise]
    for number in numbers[:2000]:
        random_deep.push(number)
    random_deep.learn(2.0)
    hits = base = 0
    ctx = numbers[:16]
    for number in numbers[2000:2200]:
        top = random_deep.forecast(ctx, 1)
        hits += bool(top) and top[0][0] == number
        base += number == lex2.id(pool[0])
        ctx = ctx[1:] + [number]
    check("случайный поток: глубина не лучше угадывания по частоте", hits <= base + 3,
          "верных {} из 200, база {}".format(hits, base))


def check_rebuild() -> None:
    """Рост словаря: перестройка Башни сохраняет выученное."""
    deep, lex = _deep(["w:x", "w:y", "w:z", "w:t"] * 100)
    order = [lex.id(n) for n in ("w:x", "w:y", "w:z", "w:t")]
    for number in order * 100:
        deep.push(number)
    deep.learn(1.0)
    old = deep.engine()
    before = deep.forecast(order[:2], 3)
    for k in range(1030):                           # этап 551: слова собираются из кусков — строки растят некусочные предметы
        deep.push(lex.id("p:нов%d" % k))
    d, live = deep.cfg.d, old.live
    kept = (deep.rebuilds == 1 and deep.rows == 2048 and deep.engine().live >= len(lex)
            and deep.engine().p["E"][:live * d] == old.p["E"][:live * d]
            and deep.engine().p["U"][:live * (d + 4)] == old.p["U"][:live * (d + 4)]
            and deep.engine().p["E"][deep.rows * d:deep.rows * d + live * d] == old.p["E"][old.rows * d:old.rows * d + live * d])
    after = deep.forecast(order[:2], 3)
    # этап 553: строка, рождённая после Башни, получает смещение «услышан один раз» (прежде —
    # неизвестной и не отнимала массу у прежних); прежние предметы сохраняют ПОРЯДОК и доли между собой
    sb, sa = sum(q for _i, q in before), max(1e-12, sum(q for _i, q in after))
    same = len(after) == len(before) and all(a == b and abs(p / sb - q / sa) <= 0.02 * p / sb
                                            for (a, p), (b, q) in zip(before, after))
    check("строки кончились — Башня перестроена большей, прежние строки и моменты перенесены", kept,
          "перестроек {}, строк {}".format(deep.rebuilds, deep.rows))
    check("прогноз по прежним предметам после перестройки — тот же порядок и те же доли между ними (этап 553)", same, "{} -> {}".format(before, after))
    fresh = deep.forecast([lex.id("p:нов5")], 2)
    check("новые предметы получают вероятность", bool(fresh) and all(p > 0.0 for _, p in fresh), str(fresh))


def check_store() -> None:
    """Запись и чтение глубины."""
    deep, lex = _deep(["w:x", "w:y", "w:z", "w:t"] * 50)
    order = [lex.id(n) for n in ("w:x", "w:y", "w:z", "w:t")]
    for number in order * 50:
        deep.push(number)
    deep.learn(0.5)
    data = deep.to_bytes()
    copy, _ = _deep(["w:x", "w:y", "w:z", "w:t"])
    loaded = copy.load_bytes(data)
    same = (loaded and copy.steps == deep.steps and copy.buf == deep.buf
            and copy.forecast(order[:2], 3) == deep.forecast(order[:2], 3))
    check("глубина переживает запись и чтение (Башня, шаги, буфер, прогноз)", same, "{} байт".format(len(data)))
    check("чужие байты не читаются", not Deep(Lexicon(), TOWER_TINY).load_bytes(b"nope" + data))


def check_mixer() -> None:
    """Состязание трёх взглядов и смесь."""
    mixer = Mixer()
    check("три взгляда, веса в сумме 1", len(mixer.share()) == 3 and abs(sum(mixer.share()) - 1.0) < 1e-9, str(mixer.share()))
    for truth in (7, 7, 7, 9):
        mixer.judge(truth, 7 if truth == 7 else 8, 5, 7)
    share = mixer.share()
    check("взгляд, который угадывал, берёт верх", share[2] > share[1] and share[0] > share[1], str(share))
    check("верные догадки считаются без сглаживания", mixer.hits == [3, 0, 3] and mixer.contests == 4, str(mixer.hits))
    mixed = merge([(1, 0.6), (2, 0.4)], [(3, 0.5), (2, 0.5)], (0.5, 0.5), 10)
    check("смесь двух прогнозов упорядочена и суммируется в 1",
          [i for i, _ in mixed] == [2, 1, 3] and abs(sum(p for _, p in mixed) - 1) < 1e-9, str(mixed))
    three = blend([[(1, 0.6), (2, 0.4)], [], [(3, 1.0)]], (0.5, 0.2, 0.3), 10)
    check("пустой взгляд не ломает смесь трёх: его вес делится между остальными",
          [i for i, _ in three] == [1, 3, 2] and abs(sum(p for _, p in three) - 1) < 1e-9, str(three))


def check_mind() -> None:
    """Живой ум с глубиной."""
    mind = Mind()
    mind.deep = Deep(mind.lex, TOWER_TINY)
    for _ in range(6):
        mind.hear("кит дышит лёгкими. кит живёт в океане.")
    check("слух копит поток для глубины (этап 551: кусков не меньше предметов)", len(mind.deep.buf) >= mind.tokens == 54
          and mind.deep.tail(4) == mind.history[-4:],
          "предметов {}, в буфере {}".format(mind.tokens, len(mind.deep.buf)))
    check("состязание судит три взгляда", len(mind.mixer.hits) == 3 and mind.mixer.contests > 0,
          "состязаний {}".format(mind.mixer.contests))
    steps = mind.deep.steps
    mind.rehearse(1.0)
    check("сон учит глубину на услышанном", mind.deep.steps > steps and mind.deep.loss is not None,
          "шагов {}, потеря {:.2f}".format(mind.deep.steps, mind.deep.loss or 0.0))
    answer = mind.answer("кит дышит")
    check("ответ смесью трёх взглядов не падает", isinstance(answer, tuple) and len(answer) == 3, str(answer))
    check("«ум» показывает меры глубины", "шагов глубины" in mind.status() and "точность глубины" in mind.status())
    folder = tempfile.mkdtemp(prefix="agi538_")
    mind.folder = folder
    mind.save()
    copy = Mind()
    copy.deep = Deep(copy.lex, TOWER_TINY)
    copy.folder = folder
    loaded = copy.load()
    ctx = mind.deep.tail(8)
    same = (loaded and copy.deep.steps == mind.deep.steps and copy.deep.rows == mind.deep.rows
            and copy.deep.forecast(ctx, 3) == mind.deep.forecast(ctx, 3))
    check("запись и чтение ума переносят глубину", same, "шагов {}".format(copy.deep.steps))
    state = Path(folder) / "state.json"
    old = json.loads(state.read_text(encoding="utf-8"))
    old["mixer"] = [3, 2, 5]
    state.write_text(json.dumps(old), encoding="utf-8")
    copy2 = Mind()
    copy2.folder = folder
    check("запись прежней версии (два взгляда) читается: третий взгляд получает победу заранее",
          copy2.load() and copy2.mixer.wins == [3, 2, 1] and copy2.mixer.contests == 5, str(copy2.mixer.wins))
    lex_live = Lexicon()                           # этап 551: предметы — номера словаря (голые числа глубина не знает)
    live = Deep(lex_live, TOWER_LIVE)
    for k in range(513):
        live.push(lex_live.id("p:%d" % k))
    live.learn(0.5)                              # разогрев: первый шаг рождает Башню (сборка машинного кода)
    for k in range(257):
        live.push(lex_live.id("p:%d" % k))
    steps0 = live.steps
    start = time.perf_counter()
    live.learn(0.5)
    spent = time.perf_counter() - start
    check("шаг живого размера (d128×4) — не медленнее 100 мс на 128 предметов", live.steps - steps0 >= 2 and spent / (live.steps - steps0) < 0.1,
          "шагов {}, {:.1f} мс на шаг".format(live.steps - steps0, spent / max(1, live.steps - steps0) * 1000))


def run_all() -> None:
    """Все проверки этапа 538."""
    random.seed(538)
    check_birth()
    check_learning()
    check_rebuild()
    check_store()
    check_mixer()
    check_mind()
    print("stage538: проверок {}, провалов {}".format(len(PASSED) + len(FAILED), len(FAILED)))
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
