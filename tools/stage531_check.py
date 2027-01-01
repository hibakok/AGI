# -*- coding: utf-8 -*-
"""Проверки этапа 531 — ВТОРОЙ ВЗГЛЯД УМА: ОБУЧАЕМЫЕ ВЕКТОРЫ ПРЕДМЕТОВ (agi/mind/embed.py, mixer.py).

Что доказывает (секунды, только ОЗУ и временная папка):
1. Рождение векторов: значение необученного слова — нули (молчит, а не шумит);
   вектор-контекст — случайный (ломает симметрию); значение невиданной формы
   собирается из кусочков.
2. Учение: после многих повторений «a -> b» лучший продолжатель после «a» — «b».
3. Перенос по форме: «книга читается» выучено, «книги» ум не видел — после
   «книги» оценка «читается» выше, чем после чужого «столы».
4. Полный перебор упакованными целыми равен наивному перебору словаря.
5. Запись и чтение байтов сохраняют прогнозы.
6. Состязание и смесь: веса из побед; смесь упорядочена, сумма весов 1.
7. Ум целиком: меры ума считают векторы; незнакомое — честное «не знаю»;
   смесь не хуже счёта на отложенном тексте.
Запуск: python3 tools/stage531_check.py (из корня репозитория).
"""
from __future__ import annotations

import math
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import text  # noqa: E402
from agi.mind.embed import Embedder  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.mind.mixer import Mixer, merge  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def _teach(embed: Embedder, lex: Lexicon, sentence: str, times: int) -> None:
    """Повторить предложение times раз (шаги учёбы по всем предметам)."""
    ids = [lex.id(t) for t in sentence.split()]
    for _ in range(times):
        for i in range(1, len(ids)):
            past = ids[:i]
            soft = [lex.id(g) for g in text.grams(lex.name(past[-1]))] if lex.name(past[-1]).startswith("w:") else []
            embed.learn(past, ids[i], soft)


def _context(embed: Embedder, lex: Lexicon, word: str):
    item = lex.id(word)
    return embed.context([item], [lex.id(g) for g in text.grams(word)])


def check_birth() -> None:
    """Рождение векторов."""
    lex = Lexicon()
    embed = Embedder(lex)
    plain = embed.value(lex.id("w:стол"))
    check("значение необученного слова — нули", not any(plain), str(sum(abs(x) for x in plain)))
    ctx = embed.context([lex.id("w:стол")])
    check("вектор-контекст не нулевой (случайность ломает симметрию)", any(ctx))
    _teach(embed, lex, "w:я w:читаю w:книгу e:.", 30)   # «книгу» — продолжатель, его кусочки учатся
    form = embed.value(lex.id("w:книги"))
    check("невиданная форма берёт значение у кусочков", any(form), str(sum(abs(x) for x in form)))
    check("размерность вектора D", len(form) == embed.d == 32)


def check_learning() -> None:
    """Учение и перенос по форме."""
    lex = Lexicon()
    embed = Embedder(lex)
    _teach(embed, lex, "w:алло w:бра e:. w:вега w:гам e:.", 40)
    top = embed.top([lex.id("w:алло")], (), 1)
    check("после выученного слова — его продолжатель", top and lex.name(top[0][0]) == "w:бра",
          str([(lex.name(i), round(p, 3)) for i, p in top]))
    other = embed.top([lex.id("w:вега")], (), 1)
    check("другое слово — другой продолжатель", other and lex.name(other[0][0]) == "w:гам",
          str([(lex.name(i), round(p, 3)) for i, p in other]))
    _teach(embed, lex, "w:книга w:читается e:.", 60)
    target = lex.id("w:читается")
    seen = embed.score(_context(embed, lex, "w:книга"), target)
    alike = embed.score(_context(embed, lex, "w:книги"), target)
    alien = embed.score(_context(embed, lex, "w:столы"), target)
    check("перенос по форме: невиданное «книги» ближе к «книга», чем чужое «столы»",
          alike > alien and seen > alike > 0, "книга {:.3f} > книги {:.3f} > столы {:.3f}".format(seen, alike, alien))


def check_packed() -> None:
    """Упакованный перебор против наивного."""
    mind = Mind()
    body = _corpus()
    mind.hear(body[:6000], "файл")
    h = mind.embed.context(mind.history)
    packed = mind.embed.top_h(h, 5)
    words = [i for i, name in enumerate(mind.lex.items()) if name.startswith("w:")]
    mass = [((mind.embed.count.get(w, 0) + 1) ** 0.75 * math.exp(min(60.0, mind.embed.score(h, w)), ), w) for w in words]
    whole = sum(m for m, _ in mass)
    naive = sorted(((w, m / whole) for m, w in mass), key=lambda kv: -kv[1])[:5]
    naive_p = dict(naive)
    same_order = packed[0][0] == naive[0][0]
    close = all(abs(p - naive_p[i]) < 1e-3 for i, p in packed if i in naive_p)
    check("упакованный перебор: первый тот же, вероятности равны наивным до 0,001", same_order and close,
          str([mind.lex.name(i) for i, _ in packed]) + " / " + str([mind.lex.name(i) for i, _ in naive]))
    check("вероятности суммируются в 1 по словарю", abs(sum(p for _, p in mind.embed.top_h(h, len(words))) - 1.0) < 1e-4)


def check_disk() -> None:
    """Запись и чтение векторов."""
    mind = Mind()
    mind.hear(_corpus()[:3000], "файл")
    data = mind.embed.to_bytes()
    copy = Mind()
    copy.lex.load_json(mind.lex.to_json())
    loaded = copy.embed.load_bytes(data)
    same = copy.embed.step == mind.embed.step and len(copy.embed.out) == len(mind.embed.out)
    check("векторы переживают запись и чтение", loaded and same, "{} байт".format(len(data)))
    mind.embed.refresh()
    check("прогноз после чтения тот же",
          [i for i, _ in copy.embed.top(mind.history, (), 3)] == [i for i, _ in mind.embed.top(mind.history, (), 3)])
    check("чужие байты не читаются", not copy.embed.load_bytes(b"nope" + data))


def check_mixer() -> None:
    """Состязание и смесь."""
    mixer = Mixer()
    start = mixer.share()
    for truth in (7, 7, 7, 9):
        mixer.judge(truth, 7 if truth == 7 else 8, 5)
    share = mixer.share()
    check("веса из побед: счёт взял верх", share[0] > start[0] and abs(sum(share) - 1.0) < 1e-9, str(share))
    check("верные догадки считаются без сглаживания", mixer.hits == [3, 0, 0] and mixer.contests == 4)   # этап 538: третий взгляд (глубина) не угадал
    mixed = merge([(1, 0.6), (2, 0.4)], [(3, 0.5), (2, 0.5)], (0.5, 0.5), 10)
    check("смесь упорядочена и суммируется в 1 (общий предмет 2 берёт от обоих)",
          [i for i, _ in mixed] == [2, 1, 3] and abs(sum(p for _, p in mixed) - 1) < 1e-9, str(mixed))
    check("пустой взгляд не ломает смесь", merge([], [(4, 1.0)], (0.5, 0.5)) == [(4, 1.0)])


def _corpus() -> str:
    """Замороженный русский текст (tools/text531.txt, вырезка из docs/Поток.md):
    живые документы меняются каждой сессией, а проверка обязана быть стабильной."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "text531.txt")
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _votes(mind: Mind, number: int, soft, esoft, top: int = 3):
    """Тройки догадок взглядов и смеси на текущем контексте ума."""
    counted = mind.assoc.predict(mind.history, soft, top)
    vectors = mind.embed.top(mind.history, esoft, top)
    mixed = merge([(i, q) for i, q in mind.assoc.predict(mind.history, soft, 10) if mind._is_word(i)],
                  mind.embed.top(mind.history, esoft, 10), mind.mixer.share(), top)
    return counted, vectors, mixed


def check_mind() -> None:
    """Ум целиком с векторами: честность, меры, диск, смесь на отложенном и виденном."""
    mind = Mind()
    mind.hear("Привет.")
    mind.hear("Привет.")
    answer, confidence, reason = mind.answer("сколько будет дважды два?")
    check("незнакомое — честное не знаю и со смесью", answer == "" and confidence == 0.0, reason)
    body = _corpus()
    paragraphs = [" ".join(p.split()) for p in body.split("\n\n") if len(p.split()) >= 6]
    train, held = paragraphs[:-20], paragraphs[-20:]
    for p in train:
        mind.hear(p, "файл")
    status = mind.status()
    check("меры ума считают векторы и точность взглядов",
          status["векторы"] > 1000 and status["точность счёта"] >= 0 and status["точность векторов"] >= 0, str(status))
    folder = tempfile.mkdtemp()
    try:
        mind.folder = folder
        mind.save()
        again = Mind(folder)
        loaded = again.load()
        check("ум с векторами читается с диска", loaded and again.embed.step == mind.embed.step
              and again.mixer.contests == mind.mixer.contests)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    mind.embed.refresh()
    for p in held:
        for item, _ in text.tokens(p):
            mind.lex.id(item)
    hits = [0, 0, 0, 0]
    total = 0
    for p in held:
        for item, kind in text.tokens(p):
            if kind != "w":
                continue
            number = mind.lex.id(item)
            soft = mind._soft(mind.words[-1]) if mind.words else []
            counted, vectors, mixed = _votes(mind, number, soft, mind._esoft(soft, mind.history))
            hits[0] += any(i == number for i, _ in counted)
            hits[1] += any(i == number for i, _ in vectors)
            hits[2] += any(i == number for i, _ in mixed)
            hits[3] += number in uni
            total += 1
            mind._push(number, kind)
    share = total / 100.0
    check("на отложенном тексте смесь не хуже счёта в тройке", hits[2] >= hits[0],
          "смесь {:.1f} % против счёта {:.1f} % из {}".format(hits[2] / share, hits[0] / share, total))
    seen = [0, 0]
    total = 0
    for p in train[:40]:                     # виденный текст: векторы вспоминают то, что учили
        for item, kind in text.tokens(p):
            if kind != "w":
                continue
            number = mind.lex.id(item)
            soft = mind._soft(mind.words[-1]) if mind.words else []
            _, vectors, _ = _votes(mind, number, soft, mind._esoft(soft, mind.history))
            seen[0] += any(i == number for i, _ in vectors)
            seen[1] += number in uni
            total += 1
            mind._push(number, kind)
    check("на виденном тексте векторы вспоминают лучше частоты", seen[0] > seen[1],
          "векторы {:.1f} % против частоты {:.1f} % из {}".format(100.0 * seen[0] / max(1, total),
                                                                 100.0 * seen[1] / max(1, total), total))


uni = set()


def run_all() -> int:
    """Все проверки этапа; возвращает число провалов."""
    global uni
    check_birth()
    check_learning()
    check_packed()
    check_disk()
    check_mixer()
    probe = Mind()
    probe.hear(_corpus()[:5000], "файл")
    uni = {i for i, _ in probe.assoc.predict([], (), 12) if probe.lex.name(i).startswith("w:")}  # частая тройка-дюжина
    uni = set(list(uni)[:3])
    check_mind()
    print("итог: провалов {}".format(len(FAILED)))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
