# -*- coding: utf-8 -*-
"""ЗАМЕР СПОСОБНОСТЕЙ КОРЫ — нейросеть ума без рукописных органов (этап 555).

Вход — ничего (читает docs/Ум.md и docs/СТАРТ.md как текст опыта); выход — таблица
на экране. Что меряет на Башне ума (agi/mind/deep.py) словами из кусков:
1. КОПИРОВАНИЕ ИЗ КОНТЕКСТА: школьные пары «факт в файле, вопрос, ответ» со случайными
   словами; доля ответов, где объект факта назван (виденные / невиданные предметы), в
   контрольных точках шагов.
2. ПОТЕРЯ НА СЛОВО (бит) на отложенных абзацах после равного числа шагов учёбы.
Оба замера — двумя произношениями: НОВОЕ (граница внутри куска — ум по умолчанию,
этап 555) и СТАРОЕ (голая граница перед словом — контроль, так Башня слышала до 555).
Запуск: python3 scripts/bench555_cortex.py [--live]   (умолчание d64×2, около минуты;
--live — d128×4 живого ума, несколько минут).
"""
from __future__ import annotations

import math
import os
import random
import sys
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import text as mind_text   # noqa: E402
from agi.mind.deep import AGENT_ROLE, FILE_ROLE, USER_ROLE, Deep   # noqa: E402
from agi.mind.lexicon import Lexicon   # noqa: E402
from agi.stream.subwords import MARK, Subwords   # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE, TowerConfig   # noqa: E402

SMALL = TowerConfig(d=64, dff=128, layers=2, heads=4, ctx=64, warmup=20)
POINTS = (1500, 3000, 6000)          # шаги учёбы — контрольные точки копирования
TEXT_STEPS = 1500                    # шагов учёбы на тексте (одинаково обоим произношениям)
SUBJECTS, OBJECTS = 18, 12


def fresh(attached: bool, cfg) -> Deep:
    """Башня ума с новым (attached) или старым произношением слов."""
    deep = Deep(Lexicon(), cfg)
    if not attached:
        deep.speller.sw = Subwords(deep.speller.sw.cap, attached=False)
    return deep


def syllables(rng, count, used=()):
    vowels, consonants = "аоиеуы", "вкртсмнлпжз"
    out = []
    while len(out) < count:
        word = rng.choice(consonants) + rng.choice(vowels) + rng.choice(consonants)
        if word not in out and word not in used:
            out.append(word)
    return out


def teach_words(deep, words, rounds=12):
    for _ in range(rounds):
        for word in words:
            for _ in range(10):
                deep.speller.hear(word)
        deep.speller.learn()


def copying(attached: bool, cfg) -> list:
    """Копирование из заземления: [(шаг, виденные/8, невиданные/5)]."""
    rng = random.Random(5551)
    subjects, objects = syllables(rng, SUBJECTS), syllables(rng, OBJECTS)
    deep = fresh(attached, cfg)
    teach_words(deep, subjects + objects + ["это", "что", "такое"])
    fresh_subjects = syllables(random.Random(11), 12, subjects + objects)[:5]

    def pair(subject):
        return "{} это {}".format(subject, rng.choice(objects))

    def ask(subject, fact):
        deep.role(USER_ROLE)
        for item, _kind in mind_text.tokens("что такое " + subject + "?"):
            deep.push(deep.lex.id(item))
        said = deep.speak([(FILE_ROLE, fact)])
        deep.role(AGENT_ROLE)
        for item, _kind in mind_text.tokens(" ".join(said[0]) if said else "не знаю"):
            deep.push(deep.lex.id(item))
        return bool(said) and said[2] and fact.split()[2] in said[0]

    out = []
    for point in POINTS:
        while deep.steps < point:
            for _ in range(24):
                subject = rng.choice(subjects)
                fact = pair(subject)
                deep.lesson([(FILE_ROLE, fact)] if rng.random() < 0.7 else [], "что такое " + subject + "?", fact)
        seen = sum(ask(s, pair(s)) for s in rng.sample(subjects, 8))
        unseen = sum(ask(s, pair(s)) for s in fresh_subjects)
        rows = len(deep._turn_rows([(FILE_ROLE, "вока это рупа")], "что такое вока?", "вока это рупа"))
        out.append((point, seen, unseen, rows))
    return out


def paragraphs():
    text = ""
    for name in ("docs/Ум.md", "docs/СТАРТ.md"):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), name), encoding="utf-8") as handle:
            text += handle.read() + "\n\n"
    paras = [p.strip() for p in text.split("\n\n") if not p.strip().startswith(("|", "#", "-"))]
    paras = [p for p in paras if len(p.split()) >= 25]
    rng = random.Random(555)
    rng.shuffle(paras)
    cut = len(paras) * 7 // 10
    return paras[:cut], paras[cut:]


def text_loss(attached: bool, cfg) -> tuple:
    """Учба на абзацах и потеря на отложенных: (бит на слово, шагов, строк урока-абзаца)."""
    train, test = paragraphs()
    deep = fresh(attached, cfg)
    for para in train:
        deep.role(FILE_ROLE)
        for item, _kind in mind_text.tokens(para):
            deep.push(deep.lex.id(item))
    while deep.steps < TEXT_STEPS:
        if deep.done():
            break
        deep.learn(5.0)
    context = [deep._row(FILE_ROLE, False)]
    bits = words = 0.0
    for para in test:
        rows = []
        for item, _kind in mind_text.tokens(para):
            rows.extend(deep._rows_of([deep.lex.id(item)], False))
        for row in rows:
            each = deep.engine().probs_last(array("q", context[-(cfg.ctx - 1):]))
            bits -= math.log2(max(each[row], 1e-12))
            name = deep.names[row]
            starts = name.startswith("b:" + MARK) if attached else name == "b:" + MARK
            if starts:
                words += 1
            context.append(row)
    return bits / max(1.0, words), deep.steps, len(deep.names)


def main() -> None:
    live = "--live" in sys.argv[1:]
    cfg = TOWER_LIVE if live else SMALL
    print("Замер способностей коры — {}×{}, окно {}".format(cfg.d, cfg.layers, cfg.ctx))
    for label, attached in (("НОВОЕ произношение (граница внутри куска)", True), ("СТАРОЕ произношение (голая граница)", False)):
        print(label)
        for point, seen, unseen, rows in copying(attached, cfg):
            print("  копирование: шагов {:>5} — виденные {}/8, невиданные {}/5; урок {} строк".format(point, seen, unseen, rows))
        bits, steps, rows = text_loss(attached, cfg)
        print("  текст: шагов {} — {:.2f} бит на слово (отложенные абзацы); строк словаря {}".format(steps, bits, rows))


if __name__ == "__main__":
    main()
