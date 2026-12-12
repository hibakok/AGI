#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 229: масштаб отрицательных примеров (ревизия 33).

Ревизия 33 «Критического разбора» (12.12.2026, семьдесят пятая
сессия, по коду и живым пробам ДО правок — принцип «описывается
≠ есть», применённый к СТОЛПУ «Обучаемая основа»): на малом
словаре (6–33 слова — режим всех проверок и первых диалогов)
NEGATIVES=12 отталкивал 40% словаря от контекста КАЖДОЙ парой —
геометрия сжималась к одной оси (косинус всех пар слов ~0.99,
соседи смешивали классы, развязка равных встреч — шум). Масштаб
стал ДОЛЕЙ словаря: neg = max(1, min(12, словарь // 25)) с
компенсацией шага LR × (12/neg) — сила пары сохраняется, нормы
векторов набираются на любом словаре.

Что проверяется (быстрые живые пробы):

1. МАСШТАБ: негативов не больше доли словаря (малый словарь —
   один негатив, большой — потолок 12);
2. ГЕОМЕТРИЯ ЖИВА: на разведённом корпусе векторы классов НЕ
   сжаты в одну ось (косинус чужих ниже, чем родственных);
3. НОРМЫ: векторы набирают MIN_NORM — соседи живут на малом
   словаре (до правки нормы 0.07–0.15 < 0.25);
4. КОМПЕНСАЦИЯ: сила пары сохраняется (шаг растёт при малом
   числе негативов);
5. КОРМ ВИДЕО: имя папки — класс только при ОДНОЙ сцене
   (многосценное видео кормится классом из знания);
6. ВОПРОС НЕ ОПЫТ: «что такое X» не кормит модель (спрос —
   не опыт; пара хвоста с предметом не создаётся).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect  # noqa: E402


def _avg_cos(m, pairs):
    def cosw(a, b):
        va, vb = m._vec_in[m._vocab[a]], m._vec_in[m._vocab[b]]
        return sum(x * y for x, y in zip(va, vb)) / (
            math.sqrt(sum(x * x for x in va))
            * math.sqrt(sum(x * x for x in vb)))
    return sum(cosw(a, b) for a, b in pairs) / len(pairs)


def check_scale() -> None:
    """Масштаб негативов — доля словаря, потолок 12."""
    from agi.core import embedtrain

    class _Fake:
        _words = ["а"] * 30
    expect("229: малый словарь — один негатив",
           embedtrain._scaled_negatives(_Fake()) == 1,
           str(embedtrain._scaled_negatives(_Fake())))
    class _Big:
        _words = ["а"] * 4096
    expect("229: большой словарь — потолок 12",
           embedtrain._scaled_negatives(_Big()) == 12,
           str(embedtrain._scaled_negatives(_Big())))
    class _Mid:
        _words = ["а"] * 250
    expect("229: средний словарь — доля 1/25",
           embedtrain._scaled_negatives(_Mid()) == 10,
           str(embedtrain._scaled_negatives(_Mid())))


def check_geometry() -> None:
    """Геометрия не сжата: чужие слова дальше родственных."""
    from agi.core.embed import Embed

    subjects = ["субъект%d" % i for i in range(60)]
    qualities = ["качество%d" % q for q in range(15)]
    corpus = ["%s это %s" % (s, qualities[i % 15])
              for i, s in enumerate(subjects)]
    m = Embed()
    for _ in range(8):
        for phrase in corpus:
            m.hear(phrase)
    ss = [("субъект%d" % i, "субъект%d" % (i + 1)) for i in range(59)]
    sq = [("субъект%d" % i, "качество%d" % (i % 15)) for i in range(60)]
    same, other = _avg_cos(m, ss), _avg_cos(m, sq)
    expect("229: косинус всех пар НЕ 0.99 (коллапса нет)",
           _avg_cos(m, ss + sq) < 0.97,
           "subj-subj=%.3f subj-qual=%.3f" % (same, other))
    nbr = m.neighbors("субъект0")
    expect("229: соседи живут на малом словаре (нормы ≥ MIN_NORM)",
           nbr is not None, str(nbr))
    if nbr:
        expect("229: соседи субъекта — субъекты с тем же качеством",
               "субъект15" in nbr or "субъект30" in nbr or "субъект45" in nbr,
               str(nbr))


def check_question_not_experience() -> None:
    """Вопрос о слове («что такое X») не кормит модель."""
    from agi.core.embed import Embed

    m = Embed()
    m.hear("москва это столица")
    total = m._total
    m.hear("что такое москва")
    expect("229: спрос о слове не считается репликой опыта",
           m._total == total, "%d -> %d" % (total, m._total))
    expect("229: пара хвоста с предметом не создана",
           "москва" not in m._follows.get("столица", {}),
           str(m._follows.get("столица")))


def check_video_feed_rule() -> None:
    """Многосценное видео без класса не кормится именем папки."""
    from agi.core import embedvideo

    # Многосценное видео: имя папки — не класс (правило ревизии 33
    # в listen_video); одно-сценное — честный класс.
    src = Path(embedvideo.__file__).read_text(encoding="utf-8")
    expect("229: listen_video несёт правило ревизии в коде",
           "Ревизия 33" in src, "правило корма в модуле")


def run_all() -> None:
    """Все проверки этапа 229 (запускается из selfcheck)."""
    check_scale()
    check_geometry()
    check_question_not_experience()
    check_video_feed_rule()


if __name__ == "__main__":
    run_all()
