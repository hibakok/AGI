# -*- coding: utf-8 -*-
"""Проверки этапа 530 — НОВЫЙ ОБУЧАЕМЫЙ УМ (agi/mind): всё знание выучено, ничего не вписано руками.

Что доказывает (секунды, только ОЗУ и временная папка):
1. Коды: разреженность, почти-ортогональность, обратимое связывание, сдвиг, прототип.
2. Предметы текста: слова, знаки конца, кусочки-начала сближают формы («дышат»/«дышит»).
3. Ассоциации: порядок слов выучивается; продолжение по паре и по одному слову; неизведанное мало, но не ноль.
4. Эпизоды: факт с одного раза отвечает на вопрос в другой форме; редкое весит больше частого.
5. Ум: ответ из памяти; повторный вопрос — прежний ответ учителя; незнакомое — честное «не знаю»;
   то же текст во второй раз удивляет меньше (учение); сохранение и восстановление; сон.
6. Русский текст: точность предсказания следующего слова выше базовой частоты.
Запуск: python3 tools/stage530_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agi.mind import bits, text  # noqa: E402
from agi.mind.associate import Associator, context_key  # noqa: E402
from agi.mind.episodes import Episodes  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def corpus() -> str:
    """Русский текст для замера: документация проекта."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parts = []
    for name in ("docs/Поток.md", "docs/Достигнутое.md", "docs/Уроки.md", "README.md"):
        with open(os.path.join(root, name), encoding="utf-8") as handle:
            parts.append(handle.read())
    return "\n\n".join(parts)


def check_bits() -> None:
    """Коды и операции над ними."""
    a, b, c = bits.sparse(1), bits.sparse(2), bits.sparse(3)
    check("код: K разрядов", bits.popcount(a) == bits.K, str(bits.popcount(a)))
    check("код: случайные коды почти не пересекаются", bits.overlap(a, b) <= 3 and bits.overlap(a, c) <= 3,
          "{}, {}".format(bits.overlap(a, b), bits.overlap(a, c)))
    check("связка обратима", bits.bind(bits.bind(a, b), b) == a)
    check("связка с другой ролью не возвращает исходное", bits.bind(bits.bind(a, b), c) != a)
    r = bits.rotate(a, 100)
    check("сдвиг сохраняет число разрядов", bits.popcount(r) == bits.K)
    check("сдвиг меняет код", bits.overlap(r, a) <= 3)
    check("похожесть сама себе равна 1", abs(bits.similar(a, a) - 1.0) < 1e-9)
    m = bits.merge(a, b)
    check("прототип держит размер", bits.popcount(m) <= bits.K + 8, str(bits.popcount(m)))
    check("прототип ближе к старому, чем случайный", bits.overlap(m, a) >= bits.overlap(m, c))
    bundle = bits.bundle([a, a, b], bits.K)
    check("сборка выделяет общее", bits.overlap(bundle, a) >= bits.overlap(bundle, b))
    best, score = bits.cleanup(bits.bind(bits.bind(a, b), b), [c, a])
    check("очистка находит ближайший код", best == 1 and score > 0.9)


def check_text() -> None:
    """Предметы текста."""
    toks = text.tokens("Коты дышат лёгкими! Кто это?")
    check("слова и знаки конца", toks[0] == ("w:коты", "w") and toks[3] == ("e:!", "e") and toks[-1] == ("e:?", "e"),
          str(toks))
    shared = set(text.grams("w:дышат")) & set(text.grams("w:дышит"))
    check("формы делят начало", {"g:^ды", "g:^дыш"} <= shared, str(sorted(shared)))
    check("у короткого слова есть кусочки начала и конца", {"g:^кот", "g:кот$"} <= set(text.grams("w:кот")))
    check("текст из предметов", text.join(["w:коты", "w:дышат", "e:."]) == "коты дышат.")


def check_lexicon() -> None:
    """Словарь предметов."""
    lex = Lexicon()
    first = lex.id("w:кот")
    check("тот же предмет — тот же номер", lex.id("w:кот") == first and len(lex) == 1)
    check("другой предмет — другой номер", lex.id("w:коты") != first and len(lex) == 2)
    other = Lexicon()
    check("коды одинаковы в разных экземплярах", other.code("w:кот") == lex.code("w:кот"))
    copy = Lexicon()
    copy.load_json(lex.to_json())
    check("словарь переживает запись", copy.name(0) == "w:кот" and copy.code("w:коты") == lex.code("w:коты"))


def check_associator() -> None:
    """Ассоциативная память порядка слов."""
    assoc = Associator(3)
    seq = [1, 2, 3, 1, 2, 4, 5, 1, 2, 3, 6, 7, 8, 9, 1, 2, 4]
    for i, target in enumerate(seq):
        assoc.learn(seq[:i], target)
    top = dict(assoc.predict([1, 2], (), 5))
    check("после пары — её продолжения", set(sorted(top, key=top.get, reverse=True)[:2]) == {3, 4}
          and top[3] + top[4] > 0.85, str(top))
    single = dict(assoc.predict([9], (), 5))
    check("после нового слова — по частоте", single.get(1, 0) > 0.5, str(single))
    check("неизведанное мало, но не ноль", 0.0 < assoc.probability([1, 2], 77, (), 1000) < 0.01)
    check("вероятность виденного выше", assoc.probability([1, 2], 3, (), 1000) > 0.3)
    copy = Associator(3)
    copy.load_lines(assoc.to_lines())
    check("таблицы переживают запись", copy.probability([1, 2], 3, (), 1000) == assoc.probability([1, 2], 3, (), 1000))
    check("ключ стабилен", context_key([1, 2]) == context_key([1, 2]) and context_key([1, 2]) != context_key([2, 1]))


def check_episodes() -> None:
    """Эпизодическая память."""
    store = Episodes()
    lex = Lexicon()
    fact = [lex.id(x) for x in ("w:мой", "w:котика", "w:зовут", "w:барсик", "e:.")]
    for _ in range(20):
        store.add([lex.id("w:привет"), lex.id("e:!")], "пользователь", "привет!")
    row = store.add(fact, "пользователь", "мой котика зовут барсик.", -1, 3.0, fact)
    cue = {lex.id("w:зовут"), lex.id("w:кот")}
    found = store.recall(cue)
    check("факт с одного раза находится по части", found and found[0][1] == row, str(found[:2]))
    related = dict(store.related(cue, 0.3, 5))
    check("что было вместе: барсик без знака конца", lex.id("w:барсик") in related and lex.id("e:.") not in related,
          str(related))
    check("редкое весит больше частого", store.weight(lex.id("w:барсик")) > store.weight(lex.id("w:привет")))
    copy = Episodes()
    copy.load_json(store.to_json())
    check("эпизоды переживают запись", len(copy) == len(store) and copy.recall(cue)[0][1] == row)


def teach(mind: Mind) -> None:
    """Крошечный диалог: факты, вопрос и ответ учителя."""
    for phrase in ("Привет!", "Мой котика зовут Барсик.", "Коты дышат лёгкими.", "Москва — столица России."):
        mind.hear(phrase)
    mind.hear("Как зовут моего кота?")
    mind.hear("Барсик.", "агни")


def check_mind() -> None:
    """Ум целиком."""
    mind = Mind()
    teach(mind)
    answer, confidence, reason = mind.answer("как зовут моего кота?")
    check("повторный вопрос — прежний ответ", answer == "барсик." and confidence >= 0.99, answer + " / " + reason)
    answer, _, reason = mind.answer("кто дышит лёгкими?")
    check("вопрос в другой форме — факт из эпизода", answer == "коты", answer + " / " + reason)
    answer, _, reason = mind.answer("что столица россии?")
    check("второй факт", answer == "москва", answer + " / " + reason)
    answer, confidence, reason = mind.answer("сколько будет дважды два?")
    check("незнакомое — честное не знаю", answer == "" and confidence == 0.0, reason)
    check("статус считает", mind.status()["фраз"] == 6 and mind.status()["предметов"] > 20, str(mind.status()))
    first = mind.hear("Волга впадает в Каспийское море. Волга впадает в Каспийское море.")
    second = mind.hear("Волга впадает в Каспийское море. Волга впадает в Каспийское море.")
    check("повторный текст удивляет меньше", second < first, "{:.2f} -> {:.2f} бит".format(first, second))
    folder = tempfile.mkdtemp(prefix="mind530_")
    try:
        mind.folder = folder
        mind.save()
        again = Mind(folder)
        loaded = again.load()
        check("ум читается с диска", loaded and again.tokens == mind.tokens,
              "чтение {}, предметов {} из {}, эпизодов {} из {}".format(loaded, len(again.lex), len(mind.lex),
                                                                       len(again.episodes), len(mind.episodes)))
        check("после чтения ответ тот же", again.answer("как зовут моего кота?")[0] == "барсик.")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    before = len(mind.episodes)
    slept = mind.rehearse(0.5)
    long_rows = sum(1 for r in range(mind.episodes.start, len(mind.episodes.rows)) if len(mind.episodes.rows[r][0]) >= 3)
    check("сон повторяет все длинные эпизоды", slept == long_rows and slept > 0, "{} из {}".format(slept, long_rows))
    check("слова по смыслу рядом", mind.near("зовут") != [] or mind.near("котика") != [])


def check_corpus() -> None:
    """Учение на настоящем русском тексте против базовой частоты."""
    body = corpus()
    paragraphs = [" ".join(p.split()) for p in body.split("\n\n") if len(p.split()) >= 6]
    train, held = paragraphs[:-60], paragraphs[-60:]
    mind = Mind()
    for p in train:
        mind.hear(p, "файл")
    hits = base_hits = total = 0
    UNI = {pair[0] for pair in [p for p in mind.assoc.predict([], (), 12) if mind.lex.name(p[0]).startswith("w:")][:3]}
    for p in held:
        for item, kind in text.tokens(p):
            if kind != "w":
                continue
            number = mind.lex.id(item)
            top = mind.assoc.predict(mind.history, mind._soft(mind.words[-1]) if mind.words else [], 3)
            if any(i == number for i, _ in top):
                hits += 1
            base_hits += number in UNI
            mind.assoc.learn(mind.history, number, mind._soft(mind.words[-1]) if mind.words else [])
            mind._push(number, kind)
            total += 1
    share = hits / max(1, total)
    check("следующее слово точнее частоты", hits > base_hits * 2 and share > 0.12,
          "ум {:.1%} ({}) против частоты {:.1%} ({}) из {}".format(share, hits, base_hits / max(1, total), base_hits, total))


def run_all() -> int:
    """Все проверки этапа; возвращает число провалов."""
    FAILED.clear()
    for part in (check_bits, check_text, check_lexicon, check_associator, check_episodes, check_mind, check_corpus):
        part()
    print("итог: провалов {}".format(len(FAILED)))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
