# -*- coding: utf-8 -*-
"""Живая проба ДО правки (этап 241): ПРЫЖОК ПРОГНОЗА — измерение.

Задача столпа «Ёмкость субстрата», Шаг 3 (docs/части/
Глобальные_планы_8.md): foresee — мера прогноза (прогноз ДО реплики
в hear: попадание/промах, удивление) — ранжирует ТОЛЬКО слова,
встречавшиеся после контекста (прямой индекс _follows). Субстрат
может вспомнить, но не обобщить; до этапа 240 прыжок давал +0
(геометрия была заперта), теперь ворота открыты (757/1000) —
есть с чего прыгать и что измерять.

Проба измеряет ДВЕ вещи на живом обороте hear (обучение не трогает
прогноз: векторы одни и те же, различается ТОЛЬКО мера):

1. МАТЕРИАЛ ПРЫЖКА (качественно): прямой пул против пула прыжка
   (продолжения соседей смысла) — сколько новых кандидатов видит
   прогноз, которого не видит прямой индекс;
2. КАЧЕСТВО МЕРЫ (количественно): одна и та же модель, один и тот
   же поток опыта — попадания прогноза с прыжком (кандидат правки:
   пул = окно + продолжения соседей смысла, ранжир счётом скрытого
   слоя — тот же кирпичик _ranked) против попаданий БЕЗ прыжка
   (прямые продолжения окна, нынешняя мера). Два корпуса:
   (А) искусственный 40 тем × 25 токенов (резкие границы тем —
   стресс: чужие темы не должны топить свою);
   (Б) естественный русский: два смысловых кластера (море/лес)
   с общими действиями внутри кластера — прыжок соседей смысла
   здесь ЧЕСТНЫЙ материал: продолжения родни по смыслу.

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/probe241_jump.py
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.embed import Embed, TOP  # noqa: E402
from agi.core import embedrank, embedwords  # noqa: E402


def _jump_forecast(model, context, limit=TOP):
    """Кандидат правки (в пробе, не в программе): пул прыжка.

    Прямые продолжения окна + продолжения соседей смысла его слов,
    ранжирование счётом скрытого слоя — тот же кирпичик _ranked,
    что служит порождению (generation_candidates, этап 197).
    """
    window = context[-model.context:]
    sources = list(window)
    for word in window:
        near = embedwords.neighbors(model, word, 5)
        if near:
            sources.extend(near)
    return embedrank._ranked(model, context, sources, limit)


def _recorded_hear(records):
    """Оборачивает hear: пишет (контекст, слова, обе меры) до учёба.

    Прогноз не трогает обучение (читает векторы, не двигает их):
    порядок опыта и векторы побитово те же, что без записи.
    """
    original = Embed.hear

    def hearing(self, phrase):
        words = self.content(phrase)
        if words:
            ctx = list(self._last)
            direct = self.foresee(ctx)
            jump = _jump_forecast(self, ctx)
            records.append((ctx, words, direct, jump))
        return original(self, phrase)

    return hearing


def _measure(phrases, label):
    """Один корпус: учит модель, меряет обе меры, печатает итог.

    Обёртка hear ставится на время прогона и снимается в finally:
    модель одна, векторы не зависят от записи (прогноз только
    читает их), порядок опыта прежний.
    """
    records = []
    saved = Embed.hear
    Embed.hear = _recorded_hear(records)
    try:
        model = Embed()
        for phrase in phrases:
            model.hear(phrase)
    finally:
        Embed.hear = saved
    tried = len(records)
    hits_direct = sum(1 for _c, w, d, _j in records if set(d) & set(w))
    hits_jump = sum(1 for _c, w, _d, j in records if set(j) & set(w))
    print("{}: реплик с прогнозом {}, попадания прямые {}/{} ({:.1%}),"
          " с прыжком {}/{} ({:.1%})".format(
              label, tried,
              hits_direct, tried, hits_direct / max(1, tried),
              hits_jump, tried, hits_jump / max(1, tried)))
    # материал прыжка на последнем контексте
    if records:
        ctx, words, direct, jump = records[-1]
        pool_direct = set()
        for word in ctx:
            pool_direct.update(model._follows.get(word, {}))
        pool_jump = set(pool_direct)
        for word in ctx:
            near = embedwords.neighbors(model, word, 5)
            for other in (near or []):
                pool_jump.update(model._follows.get(other, {}))
        print("  последний контекст: прямых кандидатов {},"
              " с прыжком {} (+{})".format(
                  len(pool_direct), len(pool_jump),
                  len(pool_jump) - len(pool_direct)))
    return model, records


def _corpus_artificial(repls=1200, seed=241):
    """Корпус А: 40 тем × 25 токенов, смена темы каждые 20 реплик."""
    rng = random.Random(seed)
    lang = [["а{}в{}".format(i, n) for n in range(25)]
            for i in range(40)]
    phrases = []
    for k in range(1, repls + 1):
        theme = lang[(k // 20) % 40]
        size = rng.randint(4, 6)
        phrases.append(" ".join(rng.sample(theme, min(size, len(theme)))))
    return phrases


def _corpus_natural(repls=1200, seed=7):
    """Корпус Б: два кластера (море/лес), общие действия внутри.

    Смысловая структура честна: субъекты кластера делят действия
    и хвосты; продолжения соседей смысла («кит» -> «дельфин»)
    здесь — настоящий материал обобщения.
    """
    rng = random.Random(seed)
    sea = ["дельфин", "кит", "акула", "тюлень"]
    forest = ["волк", "лиса", "заяц", "барсук"]
    sea_acts = [("плавает", "в море"), ("ныряет", "в глубине"),
                ("охотится", "на рыб")]
    forest_acts = [("бегает", "в лесу"), ("прыгает", "в поле"),
                   ("ищет", "еду")]
    phrases = []
    for k in range(1, repls + 1):
        subj_group, act_group = (
            (sea, sea_acts) if (k // 20) % 2 == 0 else (forest, forest_acts))
        subj = rng.choice(subj_group)
        act, tail = act_group[rng.randrange(len(act_group))]
        phrases.append("{} {} {}".format(subj, act, tail))
    return phrases


def main() -> int:
    print("=== Корпус А: 40 тем (резкие границы) ===")
    phrases_a = _corpus_artificial()
    _measure(phrases_a, "А")
    print()
    print("=== Корпус Б: море/лес (смысловые кластеры) ===")
    phrases_b = _corpus_natural()
    _measure(phrases_b, "Б")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
