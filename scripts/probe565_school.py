# -*- coding: utf-8 -*-
"""ПРОБА 565: учит ли школа чтения кору ВЫБИРАТЬ ответ в заземлении.

Корпус: у каждого предмета две строки — «X это <класс>» и «X <действует>»; вопросы «что такое X?»
(ответ — первая строка) и «что делает X?» (ответ — вторая). Вопросы и ответы входят в память
чтения ума так же, как чужой диалог искателя (по ролям, громоздким путём); уроки строит
настоящий орган school.School из ЭТОЙ памяти — с отвлекающими строками, как в жизни. Между
уроками кора учится и естественным потоком (deep.learn), как в жизни.

Меры на каждой точке (голос коры deep.speak по заземлению «верная строка + строка о том же
предмете + две случайные», вопрос — в потоке под знаком человека):
  точно     — голос воспроизвёл верную строку слово в слово (из виденных пар);
  чужая     — голос выдал строку о ТОМ ЖЕ предмете, но не ту (прочёл вопрос неверно);
  выбор     — голос назвал различающее слово верной строки и не назвал чужой (из виденных пар);
  новые     — то же для предметов, которых в учёбе не было (из знакомых кусочков).
Контроль (school=False): столько же шагов естественного потока, школы нет.

Функция measure(cfg, points, school, natural) -> список мер по точкам — её же использует
tools/stage565_check.py.

Запуск: python3 scripts/probe565_school.py [--live] [--points 1000,2000,4000] [--no-natural]
"""
from __future__ import annotations

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import text as mind_text   # noqa: E402
from agi.mind.deep import Deep   # noqa: E402
from agi.mind.mind import AGENT, FILE, USER, Mind   # noqa: E402
from agi.mind.roles import FILE_ROLE, USER_ROLE   # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE   # noqa: E402
from scripts.bench555_cortex import SMALL, syllables   # noqa: E402

SUBJECTS = 60         # предметов в учёбе (у каждого два факта и два вопроса)
KINDS = 10            # классов и столько же действий
ROUND = 20            # уроков школы между порциями естественного потока
NATURAL = 10          # шагов естественного потока между порциями школы (шаги, не время: проба детерминирована)
SEEN = 16             # виденных пар в мере
NOVEL = 5             # новых предметов в мере


def words(text_in: str) -> list:
    """Слова строки (без знаков) — так сравниваем голос с верной строкой."""
    return [mind_text.plain(name) for name, _kind in mind_text.tokens(text_in) if name.startswith("w:")]


def corpus(seed: int):
    """(предметы, факты предмет -> (строка «это», строка действия), вопросы предмет -> (вопрос, вопрос))."""
    rng = random.Random(seed)
    subjects = syllables(rng, SUBJECTS)
    kinds = syllables(rng, 2 * KINDS, subjects)
    facts = {s: (s + " это " + rng.choice(kinds[:KINDS]), s + " " + rng.choice(kinds[KINDS:])) for s in subjects}
    asks = {s: ("что такое " + s + "?", "что делает " + s + "?") for s in subjects}
    return subjects, facts, asks, set(subjects) | set(kinds)


def feed(mind: Mind, facts: dict, asks: dict) -> None:
    """Пары «вопрос -> ответ» — в ум чужим диалогом (громоздким путём: счёт, глубина, чтение)."""
    for subject, pair in facts.items():
        for question, answer in zip(asks[subject], pair):
            for text_in, role in ((question, USER), (answer, AGENT)):
                mind.hear_items(mind_text.tokens(text_in), role, remember=False, bulk=True)


def refill(mind: Mind, rng: random.Random, avoid: set, count: int = 200) -> None:
    """Свежий текст без пар — как новые статьи искателя (пара слышится один раз, поток не повторяет
    её: иначе контроль заучивает пары повтором, и мера ничего не доказывает)."""
    vowels, consonants = "аоиеуы", "бгджзйлмнпрст"
    made = 0
    while made < count:
        words = [rng.choice(consonants) + rng.choice(vowels) + rng.choice(consonants) for _ in range(rng.randint(3, 5))]
        if any(word in avoid for word in words):
            continue
        mind.hear_items(mind_text.tokens(" ".join(words)), FILE, remember=False, bulk=True)
        made += 1


def ask(deep: Deep, question: str, ground: list) -> list:
    """Голос коры по заземлению (как в обороте: вопрос в потоке под знаком человека, заземление файлом)."""
    deep.role(USER_ROLE)
    for item, _kind in mind_text.tokens(question):
        deep.push(deep.lex.id(item))
    said = deep.speak([(FILE_ROLE, text_in) for text_in in ground])
    return list(said[0]) if said else []


def score(said: list, target: list, other: list) -> dict:
    """Слово в слово; чужая строка того же предмета; выбор по различающему слову."""
    last = target[-1:] if target else []
    return {"точно": int(bool(target) and said == target),
            "чужая": int(bool(other) and said == words(other)),
            "выбор": int(bool(last) and last[0] in said and not (words(other) and words(other)[-1] in said))}


def measure(cfg, points, school: bool = True, natural: bool = True, seed: int = 565) -> list:
    """Учить кору школой чтения (school) и естественным потоком (natural) до каждой точки
    из points (уроков школы; контроль — столько же шагов потока) и мерить выбор в заземлении."""
    subjects, facts, asks, avoid = corpus(seed)
    mind = Mind()
    mind.deep = Deep(mind.lex, cfg)
    feed(mind, facts, asks)
    rng = random.Random(seed + 1)
    refill(mind, rng, avoid)                 # вокруг пар — свежий текст без пар, как в потоке искателя
    novel_subjects = syllables(random.Random(seed + 2), NOVEL, subjects)
    novel_facts = {s: (s + " это " + facts[rng.choice(subjects)][0].split()[-1], s + " " + facts[rng.choice(subjects)][1].split()[-1]) for s in novel_subjects}
    novel_asks = {s: ("что такое " + s + "?", "что делает " + s + "?") for s in novel_subjects}
    all_lines = [text_in for pair in facts.values() for text_in in pair]

    def grounded(subject: str, which: int, book: dict) -> list:
        """Заземление: верная строка, другая строка о том же предмете, две случайные — вперемешку."""
        ground = [book[subject][which], book[subject][1 - which]] + rng.sample(all_lines, 2)
        rng.shuffle(ground)
        return ground

    def judge(book: dict, questions: dict, chosen: list) -> dict:
        total = {"точно": 0, "чужая": 0, "выбор": 0}
        for subject in chosen:
            for which in (0, 1):
                said = ask(mind.deep, questions[subject][which], grounded(subject, which, book))
                for key, value in score(said, words(book[subject][which]), book[subject][1 - which]).items():
                    total[key] += value
        return total

    out = []
    done = 0
    for point in points:
        while (mind.school.lessons if school else mind.deep.steps) < point:
            if school:
                for _ in range(ROUND):
                    mind.school.lesson()
            if natural:
                if mind.deep.done():          # поток исчерпан — новая порция свежего текста, как в жизни
                    refill(mind, rng, avoid)
                mind.deep.learn(0.5, limit=NATURAL)
            elif not school:
                break
        seen, fresh = judge(facts, asks, rng.sample(subjects, SEEN)), judge(novel_facts, novel_asks, novel_subjects)
        out.append({"уроков": mind.school.lessons, "шагов": mind.deep.steps,
                    "виденные": {k: v for k, v in seen.items()}, "новые": {k: v for k, v in fresh.items()},
                    "пар": len(mind.reading.replies)})
    return out


def main() -> None:
    live = "--live" in sys.argv[1:]
    points = next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--points")), "1000,2000,4000")
    natural = "--no-natural" not in sys.argv[1:]
    cfg = TOWER_LIVE if live else SMALL
    for school in (True, False):
        print(("школа + поток" if school else "контроль: только поток") + (" (без потока)" if not natural else "") + ":")
        for got in measure(cfg, [int(x) for x in points.split(",")], school=school, natural=natural):
            seen, fresh = got["виденные"], got["новые"]
            print("  уроков {:>5}, шагов {:>6}: виденные точно {}/{} чужая {}/{} выбор {}/{} | новые точно {}/{} выбор {}/{}".format(
                got["уроков"], got["шагов"], seen["точно"], 2 * SEEN, seen["чужая"], 2 * SEEN, seen["выбор"], 2 * SEEN,
                fresh["точно"], 2 * NOVEL, fresh["выбор"], 2 * NOVEL), flush=True)


if __name__ == "__main__":
    main()
