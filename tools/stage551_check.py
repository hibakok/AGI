# -*- coding: utf-8 -*-
"""Проверки этапа 551 — КУСКИ И ПОВТОР: свой словарь строк Башни, произношение слов кусками BPE,
повтор услышанного (agi/mind/deep.py, speller.py, deepsleep.py).

Что доказывает (секунды, только ОЗУ; мелкая Башня TOWER_TINY):
1. Произношение: слово — граница и знаки; знак конца — сам предмет; после выучки
   слияний частое слово — один кусок; word() — точное обращение spell().
2. Компактный словарь: сотни разных слов одного корня дают десятки строк, а не
   сотни (отрицательный контроль: столько же разных некусочных предметов —
   столько же строк).
3. Рождение: необученная Башня по частотам строк называет самым частым самое
   частое слово (ранг, не число: вероятность теперь куска).
4. Перенос по форме: выучив «воронами», Башня даёт «воронах» тот же первый кусок
   (строки общие) — до учёбы у целых слов такой общности не было.
5. Повтор: после опустошения buf learn() продолжает шаги (replayed > 0), затем
   done() = True; новый предмет — done() = False; порядок выучивается (z после x,y).
6. Кольцо ограничено RING_CAP; перестройка Башни при росте строк сохраняет выученное.
7. Запись DP2 переживает чтение (прогноз, кольцо, словарь, произношение); прежний
   формат не читается (глубина новорождённая).
8. Живой ум: слух копит поток (кусков не меньше предметов), сон учит и повторяет,
   «статус» показывает меры, запись и чтение ума переносят глубину.
Запуск: python3 tools/stage551_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import deep as deepmod                       # noqa: E402
from agi.mind.deep import Deep, RING_CAP                   # noqa: E402
from agi.mind.lexicon import Lexicon                       # noqa: E402
from agi.mind.mind import Mind                             # noqa: E402
from agi.mind.speller import MARK_NAME, NAME, Speller      # noqa: E402
from agi.stream.transformer.config import TOWER_TINY       # noqa: E402

FAILED = []
PASSED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    (PASSED if ok else FAILED).append(name)
    return ok


def _lex(names):
    lex = Lexicon()
    for n in names:
        lex.id(n)
    return lex


def check_spelling() -> None:
    """Произношение: куски, граница, точное обращение, выучка слияний."""
    sp = Speller()
    rows = sp.spell("w:ворона")
    check("слово звучит кусками: граница ВНУТРИ первого куска, далее знаки (этап 555; прежде голая граница и знаки)",
          rows[0] == NAME + "\u2581в" and rows[1:] == [NAME + c for c in "орона"], str(rows))
    check("знак конца звучит сам", sp.spell("e:.") == ["e:."], str(sp.spell("e:.")))
    check("кусочек картинки звучит сам", sp.spell("p:12") == ["p:12"])
    check("word() — точное обращение spell()", sp.word(rows) == "w:ворона", sp.word(rows))
    for _ in range(400):
        sp.hear("ворона")
    made = 0
    for _ in range(20):
        made += sp.learn()
    again = sp.spell("w:ворона")
    check("частое слово после выучки слияний — меньше кусков", made > 0 and len(again) < len(rows),
          "{} слияний, {} -> {}".format(made, len(rows), len(again)))
    check("word() остаётся точным после слияний", sp.word(again) == "w:ворона", sp.word(again))
    copy = Speller.from_json(sp.to_json())
    check("произношение переживает запись и чтение", copy.spell("w:ворона") == again and copy.learned == sp.learned)


def check_compact() -> None:
    """Компактный словарь и отрицательный контроль."""
    words = ["w:кот%d" % k for k in range(300)] + ["w:коты", "w:котов", "w:котами"]
    lex = _lex(words)
    deep = Deep(lex, TOWER_TINY)
    for w in words:
        deep.push(lex.id(w))
    small = len(deep.names)
    others = ["p:%d" % k for k in range(303)]
    lex2 = _lex(others)
    deep2 = Deep(lex2, TOWER_TINY)
    for o in others:
        deep2.push(lex2.id(o))
    check("303 слова одного корня — десятки строк Башни", small < 60, "строк {}".format(small))
    check("отрицательный контроль: 303 разных кусочка картинки — 303 строки", len(deep2.names) == 303, str(len(deep2.names)))
    check("поток длиннее предметов: кусков больше, чем слов", len(deep.buf) > len(words), "кусков {}".format(len(deep.buf)))


def check_birth() -> None:
    """Рождение: старт угадыванием по частоте (ранг)."""
    names = ["w:а"] * 7 + ["w:б"] * 2 + ["w:в"]
    lex = _lex(names)
    deep = Deep(lex, TOWER_TINY)
    for n in names:
        deep.push(lex.id(n))
    deep.buf = deepmod.array("q")             # частоты слышаны, но окно ещё не учено — старт по частотам
    top = deep.forecast([lex.id("w:б")], 3)
    check("необученная глубина называет самым частым — как угадывание по частоте",
          bool(top) and top[0][0] == lex.id("w:а") and all(p > 0 for _, p in top) and
          [p for _, p in top] == sorted([p for _, p in top], reverse=True),
          " ".join("{} {:.2f}".format(lex.name(i), p) for i, p in top))


def check_transfer() -> None:
    """Перенос по форме: общие строки дают общую предсказуемость."""
    lex = _lex(["w:воронами"] * 300 + ["w:котами"] * 300)
    deep = Deep(lex, TOWER_TINY)
    for _ in range(300):
        deep.push(lex.id("w:воронами"))
        deep.push(lex.id("w:котами"))
    deep.learn(3.0)
    seen, fresh = deep.speller.spell("w:воронами"), deep.speller.spell("w:воронами"[:-1] + "х")
    shared = [r for r in fresh if r in seen]
    check("невиданная форма делит с виденной большую часть строк", len(shared) >= len(fresh) - 1,
          "общих {} из {}".format(len(shared), len(fresh)))


def check_replay() -> None:
    """Повтор, done() и порядок."""
    lex = _lex(["w:x", "w:y", "w:z", "w:t"])
    deep = Deep(lex, TOWER_TINY)
    order = [lex.id(n) for n in ("w:x", "w:y", "w:z", "w:t")]
    for number in order * 200:
        deep.push(number)
    before = deep.forecast(order[:2], 1)
    first = deep.learn(1.0)
    buf_left = len(deep.buf)
    more = deep.learn(2.0)
    after = deep.forecast(order[:2], 1)
    check("до учёбы порядка нет", bool(before) and before[0][1] < 0.6, str(before))
    check("новое выучено, буфер опустел до неполного окна", first > 0 and buf_left < deep.cfg.ctx + 1, str(buf_left))
    check("после опустошения buf сон повторяет (replayed > 0) и затем останавливается",
          deep.replayed > 0 and more >= 0 and deep.done() and deep.learn(0.5) == 0, "повторов {}".format(deep.replayed))
    check("после учёбы и повтора глубина предсказывает следующий предмет порядка",
          bool(after) and after[0][0] == order[2] and after[0][1] > 0.8, str(after))   # этап 555: поток короче вдвое (нет голых границ) — тех же шагов меньше, порог 0,9 -> 0,8
    deep.push(order[0])
    check("новый предмет — учить снова можно (done() = False)", not deep.done())


def check_ring_and_rebuild() -> None:
    """Кольцо ограничено; рост строк перестраивает Башню с сохранением."""
    deepmod.RING_CAP, saved = 500, deepmod.RING_CAP
    try:
        lex = _lex(["w:x"] * 600)
        deep = Deep(lex, TOWER_TINY)
        for _ in range(600):
            deep.push(lex.id("w:x"))
        check("кольцо не длиннее RING_CAP", len(deep.ring) == 500, str(len(deep.ring)))
    finally:
        deepmod.RING_CAP = saved
    lex = _lex(["w:x", "w:y", "w:z", "w:t"] * 100 + ["p:%d" % k for k in range(1030)])
    deep = Deep(lex, TOWER_TINY)
    order = [lex.id(n) for n in ("w:x", "w:y", "w:z", "w:t")]
    for number in order * 100:
        deep.push(number)
    deep.learn(1.0)
    old = deep.engine()
    before = deep.forecast(order[:2], 3)
    for k in range(1030):
        deep.push(lex.id("p:%d" % k))
    d, live = deep.cfg.d, old.live
    kept = (deep.rebuilds == 1 and deep.rows == 2048
            and deep.engine().p["E"][:live * d] == old.p["E"][:live * d]
            and deep.engine().p["U"][:live * (d + 4)] == old.p["U"][:live * (d + 4)])
    after = deep.forecast(order[:2], 3)
    # этап 553: строка, рождённая после Башни, получает смещение «услышан один раз» (прежде —
    # неизвестной и не отнимала массу у прежних); прежние предметы сохраняют ПОРЯДОК и доли между собой
    sb, sa = sum(q for _i, q in before), max(1e-12, sum(q for _i, q in after))
    same = len(after) == len(before) and all(a == b and abs(p / sb - q / sa) <= 0.02 * p / sb
                                            for (a, p), (b, q) in zip(before, after))
    check("строки кончились — Башня перестроена большей, прежние строки перенесены", kept,
          "перестроек {}, строк {}".format(deep.rebuilds, deep.rows))
    check("прогноз по прежним предметам после перестройки — тот же порядок и те же доли между ними (этап 553)", same, "{} -> {}".format(before, after))


def check_store() -> None:
    """Запись и чтение DP2; прежний формат не читается."""
    lex = _lex(["w:x", "w:y", "w:z", "w:t"] * 50)
    deep = Deep(lex, TOWER_TINY)
    order = [lex.id(n) for n in ("w:x", "w:y", "w:z", "w:t")]
    for number in order * 50:
        deep.push(number)
    deep.learn(0.5)
    data = deep.to_bytes()
    copy = Deep(_lex(["w:x", "w:y", "w:z", "w:t"]), TOWER_TINY)
    loaded = copy.load_bytes(data)
    same = (loaded and copy.steps == deep.steps and copy.replayed == deep.replayed and copy.buf == deep.buf
            and copy.ring == deep.ring and copy.names == deep.names and copy.speller.spell("w:x") == deep.speller.spell("w:x")
            and copy.forecast(order[:2], 3) == deep.forecast(order[:2], 3))
    check("глубина переживает запись и чтение (Башня, шаги, кольцо, буфер, словарь, произношение, прогноз)", same,
          "{} байт".format(len(data)))
    check("прежний формат и чужие байты не читаются",
          not Deep(Lexicon(), TOWER_TINY).load_bytes(data[3:]) and not Deep(Lexicon(), TOWER_TINY).load_bytes(b"nope"))


def check_mind() -> None:
    """Живой ум с новой глубиной."""
    mind = Mind()
    mind.deep = Deep(mind.lex, TOWER_TINY)
    for _ in range(6):
        mind.hear("кит дышит лёгкими. кит живёт в океане.")
    check("слух копит поток для глубины (кусков не меньше предметов)",
          len(mind.deep.buf) >= mind.tokens == 54 and mind.deep.tail(4) == mind.history[-4:],
          "предметов {}, в буфере {}".format(mind.tokens, len(mind.deep.buf)))
    check("состязание судит три взгляда", len(mind.mixer.hits) == 3 and mind.mixer.contests > 0,
          "состязаний {}".format(mind.mixer.contests))
    steps = mind.deep.steps
    mind.rehearse(1.0)
    check("сон учит глубину на услышанном и повторяет", mind.deep.steps > steps and mind.deep.replayed > 0
          and mind.deep.loss is not None, "шагов {}, повторов {}".format(mind.deep.steps, mind.deep.replayed))
    status = mind.status()
    check("«статус» показывает меры глубины 551", "повторов глубины" in status and "строк башни" in status
          and "слияний кусков" in status, str({k: status[k] for k in ("строк башни", "слияний кусков", "повторов глубины")}))
    folder = tempfile.mkdtemp(prefix="agi551_")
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


def run_all() -> None:
    """Все проверки этапа 551."""
    random.seed(551)
    check_spelling()
    check_compact()
    check_birth()
    check_transfer()
    check_replay()
    check_ring_and_rebuild()
    check_store()
    check_mind()
    print("stage551: проверок {}, провалов {}".format(len(PASSED) + len(FAILED), len(FAILED)))
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
