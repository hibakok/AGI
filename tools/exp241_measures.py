# -*- coding: utf-8 -*-
"""Сравнение кандидатов меры прогноза (этап 241) — эксперимент.

Не часть программы и не проверка: инструмент выбора правила этапа.
Проба 241 показала: (1) наивный прыжок слиянием ВРЕДИТ (шум чужих
тем топит прямые попадания); (2) прыжок-после и дозаполнение почти
не срабатывают (прямой пул >= TOP почти всегда); (3) 30% попаданий
меры — чистое ЭХО контекста; (4) ранжир счётом ставит хабы выше
прямого опыта.

Здесь меряются три составных кандидата против нынешней меры
(= счёт скрытого слоя по прямым продолжениям окна):
  ВСТРЕЧИ-РАЗВЯЗКА — счёт первый этаж, встречи (min по окну)
    развязывают равных, алфавит третий (как direct_words, но
    этажи переставлены);
  ЭХО-В-ТОП-3 — прямые кандидаты, эхо окна НЕ выбрасывается,
    но его появление в топе честно НЕ считается попаданием при
    сверке (посчитано в probe241 как чисто-эховые: их 30%);
  ПРЫЖОК-КОГДА-ПУСТО — прыжок соседей живёт ТОЛЬКО когда прямой
    пул пуст (1 реплика из 1200) — меряем честно его ценность.

Запуск: python tools/exp241_measures.py
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.embed import Embed, TOP  # noqa: E402
from agi.core import embedrank, embedwords  # noqa: E402


def _window(model, ctx):
    return ctx[-model.context:]


def measure_score(model, ctx, limit=TOP):
    """Нынешняя мера (счёт по прямым продолжениям окна) — базовая."""
    return model.foresee(ctx)


def measure_tiebreak(model, ctx, limit=TOP):
    """Счёт первый этаж; встречи (min по окну) развязывают равных."""
    window = _window(model, ctx)
    hidden = model._trainer.hidden(model, ctx)
    if hidden is None:
        return []
    votes = {}
    for word in window:
        row = model._follows.get(word, {})
        for other, meet in row.items():
            if other in votes:
                least, total = votes[other]
                votes[other] = (min(least, meet), total + meet)
            else:
                votes[other] = (meet, meet)
    rows = {}
    for other in votes:
        if other in model._vocab:
            r = model._vec_out[model._vocab[other]]
            rows[other] = sum(a * b for a, b in zip(hidden, r))
    ranked = sorted(votes.items(),
                    key=lambda i: (-rows.get(i[0], 0.0), -i[1][0], i[0]))
    return [w for w, _ in ranked[:limit]]


def measure_jump_empty(model, ctx, limit=TOP):
    """Прыжок соседей смысла живёт только при пустом прямом пуле."""
    window = _window(model, ctx)
    direct = model.foresee(ctx)
    if direct:
        return direct
    sources = list(window)
    for word in window:
        near = embedwords.neighbors(model, word, 5)
        if near:
            sources.extend(near)
    return embedrank._ranked(model, ctx, sources, limit)


MEASURES = (
    ("нынешняя (счёт)", measure_score),
    ("встречи-развязка", measure_tiebreak),
    ("прыжок-когда-пусто", measure_jump_empty),
)


def _run(phrases, label):
    for name, func in MEASURES:
        records = []
        saved = Embed.hear

        def hearing(self, phrase, _func=func, _records=records):
            words = self.content(phrase)
            if words:
                ctx = list(self._last)
                if ctx:
                    _records.append(
                        (ctx, words, self.foresee(ctx), _func(self, ctx)))
            return saved(self, phrase)

        Embed.hear = hearing
        try:
            model = Embed()
            for phrase in phrases:
                model.hear(phrase)
        finally:
            Embed.hear = saved
        tried = len(records)
        hits = sum(1 for _c, w, _d, j in records if set(j) & set(w))
        base = sum(1 for _c, w, d, _j in records if set(d) & set(w))
        kept = sum(1 for _c, w, d, j in records
                   if set(d) & set(w) and set(j) & set(w))
        print("{} / {:<18}: попыток {}, база {}/{} ({:.1%}),"
              " кандидат {}/{} ({:.1%}); сохр {}, потеряно {}, нового {}".format(
                  label, name, tried,
                  base, tried, base / max(1, tried),
                  hits, tried, hits / max(1, tried),
                  kept, base - kept, hits - kept))


def corpus_art(seed=241, repls=1200):
    rng = random.Random(seed)
    lang = [["а{}в{}".format(i, n) for n in range(25)]
            for i in range(40)]
    out = []
    for k in range(1, repls + 1):
        theme = lang[(k // 20) % 40]
        size = rng.randint(4, 6)
        out.append(" ".join(rng.sample(theme, min(size, len(theme)))))
    return out


def corpus_nat(seed=7, repls=1200):
    rng = random.Random(seed)
    sea = ["дельфин", "кит", "акула", "тюлень"]
    forest = ["волк", "лиса", "заяц", "барсук"]
    sa = [("плавает", "в море"), ("ныряет", "в глубине"),
          ("охотится", "на рыб")]
    fa = [("бегает", "в лесу"), ("прыгает", "в поле"), ("ищет", "еду")]
    out = []
    for k in range(1, repls + 1):
        sg, ag = (sea, sa) if (k // 20) % 2 == 0 else (forest, fa)
        subj = rng.choice(sg)
        act, tail = ag[rng.randrange(len(ag))]
        out.append("{} {} {}".format(subj, act, tail))
    return out


def corpus_dialog(seed=9):
    rng = random.Random(seed)
    base = ["привет", "привет я агни", "ты кто",
            "я программа которая учится",
            "дельфин плавает в море", "кит плавает в море",
            "акула плавает в море",
            "чем дышит кит", "кит дышит лёгкими", "чем дышит акула",
            "акула дышит жабрами", "дельфин прыгает высоко",
            "кит ныряет в глубину", "акула охотится на рыб",
            "тюлень лежит на льду", "волк бегает в лесу",
            "лиса ищет еду в лесу", "заяц прыгает в поле",
            "рыба живёт в воде", "птица летает в небе",
            "самолёт летает быстро", "поезд едет по рельсам",
            "я видел кита в море", "кит большой", "акула быстрая",
            "море солёное", "лес зелёный", "небо голубое"]
    phrases = base * 4
    rng.shuffle(phrases)
    return phrases


def main() -> int:
    _run(corpus_art(), "А (40 тем)")
    _run(corpus_nat(), "Б (море/лес)")
    _run(corpus_dialog(), "ДИАЛОГ")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
