# -*- coding: utf-8 -*-
"""Проверка этапа 503 — скидка Кнезера–Ней в счёте Потока (действующее правило;
прежнее Witten–Bell — флаг kn=False, побитово прежний путь) (agi/stream/counter.py, cstore.py).

Быстрая (секунды). Что доказывает:
1. Нормировка: сумма вероятностей по словарю вместе с новым словом равна 1.
2. Скидки — из данных: двукратные продолжения → нижняя граница, однократные →
   верхняя; узлов нет (ленивая глубина) — середина 0,5.
3. Отрицательный контроль — случайные токены: новое правило не хуже равномерной
   частоты более чем на 10 %; прежнее (Witten–Bell) проигрывает ей в полтора
   раза и больше — прежнее сглаживание было некалиброванным.
4. Честная мера: на документации проекта (опыт 100 тыс. токенов, экзамен 2000,
   словарь из опыта) новый счёт точнее прежнего минимум на 5 %.
5. Прежний путь (kn=False) побитово прежний: равен независимой записи формулы
   Witten–Bell по узлам модели; узлы и хэши те же при любом правиле.
6. Сохранение/чтение: вероятности и скидки переживают файл; срезка узлов
   пересчитывает скидки, нормировка держится.
7. heads согласован с probs; learn(measure=True) даёт конечную положительную
   потерю и долю уверенных в пределах 0…1.
Запуск: python3 tools/stage503_check.py (из корня репозитория).
"""
from __future__ import annotations

import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

from agi.stream import cstore  # noqa: E402
from agi.stream.counter import D_HIGH, D_LOW, Counter  # noqa: E402

FAILED = []


def ok(name: str, cond: bool, detail: str = "") -> None:
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def words_of(model: Counter) -> list:
    """Словарь узла частот + один никогда не встречавшийся номер."""
    known = sorted(model.kids[0][0])
    return known + [max(known) + 1]


def mass(model: Counter, ctx: list) -> float:
    """Сумма вероятностей по словарю вместе с новым словом после одного контекста."""
    return sum(model.probs(ctx, [w])[0] for w in words_of(model))


def wb_reference(model: Counter, ctx: list, word: int) -> float:
    """Независимая запись прежнего правила (Witten–Bell, этап 484) по узлам модели."""
    p, rest = 0.0, 1.0
    for level in range(model.order, -1, -1):
        n = model.total[level].get(ctx[level], 0)
        if n:
            kid = model.kids[level][ctx[level]]
            lam = n / (n + max(len(kid), model.alpha / 8))
            p += rest * lam * kid.get(word, 0) / n
            rest *= 1.0 - lam
    return p + rest / (len(model.kids[0][0]) + 1.0)


def perplexity(model: Counter, train: list, held: list) -> float:
    """Перплексия продолжения: каждый токен экзамена — по настоящему контексту."""
    stream = train + held
    total = 0.0
    for t in range(len(train), len(stream)):
        total -= math.log(model.probs(model.hashes(stream[max(0, t - model.order):t]),
                                      [stream[t]])[0])
    return math.exp(total / len(held))


def main() -> int:
    began = time.monotonic()
    order = 6
    random.seed(1)
    ids = [random.randrange(40) for _ in range(4000)] * 2
    new, old = Counter(order, 8.0, kn=True), Counter(order, 8.0, kn=False)
    new.learn(ids)
    old.learn(ids)
    ctx = new.hashes(ids[-7:])
    ok("нормировка: сумма P по словарю с новым словом равна 1", abs(mass(new, ctx) - 1.0) < 1e-9,
       "%.9f, P(нового) %.1e" % (mass(new, ctx), new.probs(ctx, [words_of(new)[-1]])[0]))
    ok("прежний путь тоже нормирован", abs(mass(old, ctx) - 1.0) < 1e-9)
    disc = new._discounts()
    ok("скидки из данных: двукратные продолжения — нижняя граница",
       all(disc[level] == D_LOW for level in (1, 2, 3)), str([round(disc[l], 2) for l in range(1, 7)]))
    fresh = Counter(order, 8.0, kn=True)
    random.seed(2)
    fresh.learn([random.randrange(4000) for _ in range(3000)])   # продолжения однократны
    high = fresh._discounts()
    ok("скидки из данных: однократные — верхняя граница, узлов нет — 0,5",
       high[1] == D_HIGH and high[2] == D_HIGH and high[4] == 0.5,
       str([round(high[l], 2) for l in range(1, 7)]))
    random.seed(7)
    rnd = [random.randrange(3000) for _ in range(36000)]
    numbers = {}
    for name, flag in (("новое", True), ("прежнее", False)):
        model = Counter(order, 8.0, kn=flag)
        model.learn(rnd[:30000])
        numbers[name] = perplexity(model, rnd[:30000], rnd[30000:36000])
    ok("отрицательный контроль: на случайных токенах новое правило в пределах 10 % равномерной частоты",
       numbers["новое"] <= 3000 * 1.10, "%.0f против 3000" % numbers["новое"])
    ok("отрицательный контроль: прежнее правило на случайных токенах проигрывало частоте в 1,5 раза и больше",
       numbers["прежнее"] >= 3000 * 1.5, "%.0f" % numbers["прежнее"])
    from bench_stream import corpus, vocab_from  # noqa: E402
    from agi.stream.config import DEFAULT  # noqa: E402
    from agi.stream.tokens import tokenize  # noqa: E402
    words = tokenize(corpus())
    vocab, train, held = vocab_from(DEFAULT, words[300000 - 100000:300000], words[300000:302000])
    models = {"новое": Counter(order, 8.0, kn=True), "прежнее": Counter(order, 8.0, kn=False)}
    for model in models.values():
        model.learn(train)
    numbers = {name: perplexity(model, train, held) for name, model in models.items()}
    ok("честная мера: скидка (действующее правило) на документации (100 тыс. / 2000) точнее прежнего минимум на 5 %",
       numbers["новое"] < numbers["прежнее"] * 0.95,
       "%.1f против %.1f" % (numbers["новое"], numbers["прежнее"]))
    legacy, kn = models["прежнее"], models["новое"]
    here = legacy.hashes(train[-6:])
    gap = max(abs(legacy.probs(here, [w])[0] - wb_reference(legacy, here, w)) / max(wb_reference(legacy, here, w), 1e-300)
              for w in held[:40] + train[:10])   # сессия 293: побитово зависело от текста документации (последний бит суммы, 4e-22) — мера относительная
    ok("прежний путь равен независимой формуле Witten–Bell (относительная разница ≤ 1e-12)", gap <= 1e-12, "%.1e" % gap)
    ok("узлы одинаковы при любом правиле (память та же)", legacy.nodes() == kn.nodes(), "%d" % kn.nodes())
    ok("хэши одинаковы при любом правиле", legacy.hashes(train[-6:]) == kn.hashes(train[-6:]))
    back = cstore.loads(cstore.dumps(kn))
    ok("сохранение/чтение: вероятности переживают файл",
       back.probs(back.hashes(train[-6:]), held[:100]) == kn.probs(kn.hashes(train[-6:]), held[:100]))
    ok("сохранение/чтение: скидки пересчитаны по прочитанным узлам",
       back._discounts() == kn._discounts(), str([round(x, 3) for x in back._discounts()[1:]]))
    before = back.nodes()
    cut = back.prune(before // 3)
    back._discounts()   # счётчики пересчитаны срезкой; скидки — по первому запросу
    ok("срезка удаляет узлы и пересчитывает скидки",
       cut > 0 and back._fit and back.nodes() == before - cut, "срезано %d из %d" % (cut, before))
    ok("после срезки нормировка держится", abs(mass(back, back.hashes(train[-6:])) - 1.0) < 1e-9)
    top = kn.heads(kn.hashes(train[-6:]), 5)
    consistent = all(abs(p - kn.probs(kn.hashes(train[-6:]), [s])[0]) < 1e-12 for s, p in top)
    ok("heads согласован с probs", consistent and len(top) == 5, str([(s, round(p, 4)) for s, p in top]))
    measured = Counter(order, 8.0, kn=True)
    loss = measured.learn(list(train), measure=True, every=16)
    ok("learn(measure=True): конечная положительная потеря и доля уверенных в 0…1",
       loss > 0 and math.isfinite(loss) and 0.0 <= measured.sure <= 1.0,
       "%.0f, уверенных %.0f %%" % (loss, 100 * measured.sure))
    print("stage503_check: %s (%.1f с)" % (
        "все проверки пройдены" if not FAILED else "провалено: " + ", ".join(FAILED),
        time.monotonic() - began))
    return 1 if FAILED else 0


run_all = main   # машина ярусов (tools/stages.py) зовёт run_all

if __name__ == "__main__":
    sys.exit(main())
