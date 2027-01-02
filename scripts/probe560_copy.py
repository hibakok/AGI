# -*- coding: utf-8 -*-
"""ПРОБА 560: от чего кора выучивает копировать новое из контекста.

Два режима опыта (школьные уроки «факт в файле, вопрос, ответ» с заземлением):
  --pool 18  — как bench555: 18 предметов, каждый слит в один кусочек, уроки можно заучить;
  --pool 300 — 300 разных предметов (282 из них — несколько кусочков), запомнить нельзя.
Мера в каждой точке шагов: копирование из заземления (speak) — виденные предметы,
новые из знакомых кусочков, новые из букв, которых в учёбе не было.
Функция measure(cfg, steps, pool) -> словарь мер — её же использует tools/stage560_check.py.

Запуск: python3 scripts/probe560_copy.py [--live] [--points 6000,12000,24000] [--pool 18]
"""
from __future__ import annotations

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import text as mind_text   # noqa: E402
from agi.mind.deep import AGENT_ROLE, FILE_ROLE, USER_ROLE   # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE   # noqa: E402
from scripts.bench555_cortex import OBJECTS, SMALL, SUBJECTS, fresh, syllables, teach_words   # noqa: E402


def novel_words(rng, count, used):
    """Слова из букв, которых нет в учебных словах."""
    vowels, consonants = "эюя", "бгдщчхй"
    out = []
    while len(out) < count:
        word = rng.choice(consonants) + rng.choice(vowels) + rng.choice(consonants)
        if word not in out and word not in used:
            out.append(word)
    return out


def measure(cfg, steps: int, pool: int = SUBJECTS) -> dict:
    """Научить кору школьными парами до steps шагов и померить копирование -> {виденные, знакомые, новые}."""
    rng = random.Random(5601)
    subjects, objects = syllables(rng, pool), syllables(rng, OBJECTS)
    deep = fresh(True, cfg)
    teach_words(deep, list(subjects)[:SUBJECTS] + objects + ["это", "что", "такое"])
    shared = syllables(random.Random(11), 12, list(subjects)[:SUBJECTS] + objects)[:5]
    novel = novel_words(random.Random(12), 5, list(subjects)[:SUBJECTS] + objects)

    def ask(subject, fact):
        deep.role(USER_ROLE)
        for item, _kind in mind_text.tokens("что такое " + subject + "?"):
            deep.push(deep.lex.id(item))
        said = deep.speak([(FILE_ROLE, fact)])
        deep.role(AGENT_ROLE)
        for item, _kind in mind_text.tokens(" ".join(said[0]) if said else "не знаю"):
            deep.push(deep.lex.id(item))
        return bool(said) and said[2] and fact.split()[2] in said[0]

    while deep.steps < steps:
        for _ in range(24):
            subject = rng.choice(subjects)
            fact = subject + " это " + rng.choice(objects)
            deep.lesson([(FILE_ROLE, fact)] if rng.random() < 0.7 else [], "что такое " + subject + "?", fact)
    return {"виденные": sum(ask(s, s + " это " + rng.choice(objects)) for s in rng.sample(list(subjects)[:SUBJECTS], 8)),
            "знакомые": sum(ask(s, s + " это " + rng.choice(objects)) for s in shared),
            "новые": sum(ask(s, s + " это " + rng.choice(objects)) for s in novel), "шагов": deep.steps}


def main() -> None:
    live = "--live" in sys.argv[1:]
    points = next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--points")), "6000,12000,24000")
    pool = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--pool")), SUBJECTS)
    print("предметов в учёбе:", pool, "| меряем в точках:", points)
    for point in (int(x) for x in points.split(",")):
        got = measure(TOWER_LIVE if live else SMALL, point, pool)
        print("шагов {:>6}: виденные {}/8 | новые из знакомых кусочков {}/5 | новые из новых букв {}/5".format(
            point, got["виденные"], got["знакомые"], got["новые"]), flush=True)


if __name__ == "__main__":
    main()
