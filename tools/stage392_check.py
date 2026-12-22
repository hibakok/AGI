# -*- coding: utf-8 -*-
r"""Проверки этапа 392 — «ПОРОГ УВЕРЕННОСТИ НА СОСТОЯНИИ:
МАРЖА СУБСТРАТА НЕ РАЗДЕЛЯЕТ ПРАВДУ И ЛОЖЬ» (0.382.0; шаг 5
задачи «рекуррентный субстрат» — измерение границы «порог
уверенности 365»; замер — tools/probe392_before.py, сцены
А–Д + разведки).

Граница 365 (проба 365, два мира): у СИМВОЛЬНОЙ модели маржа
лидера разделяет миры (<=1.33 против >=2.04), правда — лидер
раньше сходимости голоса (N=10 против N=15) — «ПОРОГ ВПЕРВЫЕ
ИМЕЕТ МАТЕРИАЛ». Планы зовут ВТОРОЙ материал: замер той же
меры на РЕКУРРЕНТНОМ субстрате (граница ждала «будущего
рекуррентного субстрата» — вырос этапами 387–389).

ЗАМЕР ПРОБЫ 392 (честный вердикт): маржа состояния НЕ
разделяет правду и ложь до сходимости — на всех N (10/30/100/
300) минимальная маржа прав НИЖЕ максимальной маржи лжи
(перекрытие: 0.001/0.002, 0.0/0.004, 0.001/0.001); доля
софтмакса лидера-правды 0.084 против лидера-лжи 0.084 —
равномерна до сходимости; эхо-пары дают маржу ВЫШЕ честных
(1.09 против 0.33 — порок по марже пускал бы мусор). После
сходимости (N=300) правда выше конкурента у ВСЕХ 12 предметов
(размах +0.026…+0.137) — но там порог не нужен (топ-1 уже
прав). Вердикт: порог на одном счёте состояния НЕВОЗМОЖЕН —
это ИЗМЕРЕННАЯ граница; честный путь порога субстрата — мера
сверки (доля попаданий живого прогноза, как speak_floor 358),
материал — монтаж порождения из состояния (шаг 7).

Проверки:

1. НЕРАЗДЕЛИМОСТЬ ДО СХОДИМОСТИ: на молодых N перекрытие
   маржей прав и лжи (минимум прав <= максимум лжи);
2. РАВНОМЕРНОСТЬ ДОЛИ: доля софтмакса лидера-правды и
   лидера-лжи на молодом N различается меньше чем на 0.01;
3. ПОСЛЕ СХОДИМОСТИ ПРАВДА ВЫШЕ КОНКУРЕНТА: N=300 — разница
   «правда минус лучший конкурент» положительна у >= 11/12;
4. МАРЖА РАСТЁТ С ОПЫТОМ: средняя маржа прав на N=300 больше
   средней маржи прав на N=30 (мера зрелости жива);
5. РОСТ hit@1: N=10 слабее N=300 (справедливость замера);
6. ЭХО СИЛЬНЕЕ ПРАВДЫ: маржа частой эхо-пары ВЫШЕ маржи
   честного предмета (порог по марже пускал бы мусор — причина
   вердикта, как «огромный отрыв мусора» 358);
7. КОНТРОЛЬ ЖИВОГО ПОВЕДЕНИЯ: foresee живого кода прежний
   (маржа — мера измерения, ворота НЕ вживлены); статус
   субстрата не сломан; детерминизм замера.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.recurrent import Recurrent  # noqa: E402
from probe387_before import PAIRS  # noqa: E402
from probe392_before import (  # noqa: E402
    _feed, _margin, _prefix, _scores)
from tools.checklib import expect  # noqa: E402

# Циклы замеров (валюта пробы 392).
YOUNG = 30
GROWN = 300


def _truth_gap(model: Recurrent, subject: str, tail: str):
    """(правда - лучший конкурент) в рейтинге префикса / None."""
    ranked = _scores(model, _prefix(subject))
    if not ranked:
        return None
    truth = None
    for word, score in ranked:
        if word == tail:
            truth = score
            break
    best_other = None
    for word, score in ranked:
        if word != tail:
            best_other = score
            break
    if truth is None or best_other is None:
        return None
    return truth - best_other


def no_separation_young() -> None:
    """1: до сходимости маржи прав и лжи перекрываются."""
    model = _feed(YOUNG)
    right, wrong = [], []
    for subject, tail in PAIRS:
        pair = _margin(model, _prefix(subject))
        if pair is None:
            continue
        (right if pair[1] == tail else wrong).append(pair[0])
    expect("392-молодая: маржи прав и лжи живут (прав {}, лжи {})"
           .format(len(right), len(wrong)),
           bool(right) and bool(wrong),
           "нет обоих классов — замер пуст")
    lo = min(right)
    hi = max(wrong)
    expect("392-неразделимость: мин прав {:.4f} <= макс лжи {:.4f}"
           .format(lo, hi),
           lo <= hi,
           "маржа разделяет — вердикт пробы устарел, разбери заново")


def softmax_share_flat() -> None:
    """2: доля софтмакса лидера почти не различает правду и ложь."""
    import math

    model = _feed(YOUNG)
    right, wrong = [], []
    for subject, tail in PAIRS:
        ranked = _scores(model, _prefix(subject))
        if len(ranked) < 2:
            continue
        top = max(score for _word, score in ranked)
        exps = [math.exp(score - top) for _word, score in ranked]
        share = exps[0] / sum(exps)
        (right if ranked[0][0] == tail else wrong).append(share)
    if not right or not wrong:
        expect("392-доля: оба класса живы", False,
               "прав {} лжи {}".format(len(right), len(wrong)))
        return
    diff = abs(sum(right) / len(right) - sum(wrong) / len(wrong))
    expect("392-доля-равномерна: разница средних < 0.01 ({:.4f})"
           .format(diff),
           diff < 0.01,
           "доля различает — материал для порога появился")


def truth_above_rival_when_grown() -> None:
    """3: после сходимости правда выше конкурента почти у всех."""
    model = _feed(GROWN)
    above = 0
    lived = 0
    for subject, tail in PAIRS:
        gap = _truth_gap(model, subject, tail)
        if gap is None:
            continue
        lived += 1
        if gap > 0.0:
            above += 1
    expect("392-сходилась: правда выше конкурента >= 11/12 ({}/{})"
           .format(above, lived),
           above >= 11 and lived >= 11,
           "после 300 циклов правда не доминирует")


def margin_grows_with_experience() -> None:
    """4: средняя маржа прав растёт с опытом (мера зрелости)."""
    young = _feed(YOUNG)
    grown = _feed(GROWN)

    def average(model):
        margins = []
        for subject, tail in PAIRS:
            pair = _margin(model, _prefix(subject))
            if pair is not None and pair[1] == tail:
                margins.append(pair[0])
        return sum(margins) / len(margins) if margins else 0.0

    young_avg = average(young)
    grown_avg = average(grown)
    expect("392-маржа-растёт: зрелая {:.4f} > молодой {:.4f}".format(
               grown_avg, young_avg),
           grown_avg > young_avg,
           "маржа не растёт — материал проверь")


def hit_grows_with_experience() -> None:
    """5: hit@1 на N=10 слабее N=300 (справедливость замера)."""
    young = _feed(10)
    grown = _feed(GROWN)

    def hit1(model):
        count = 0
        for subject, tail in PAIRS:
            ranked = _scores(model, _prefix(subject))
            if ranked and ranked[0][0] == tail:
                count += 1
        return count

    expect("392-hit-растёт: 10 циклов {} < 300 циклов {}".format(
               hit1(young), hit1(grown)),
           hit1(young) < hit1(grown),
           "hit@1 не растёт — замер крив")


def echolouder_than_truth() -> None:
    """6: маржа частой эхо-пары выше маржи честного предмета."""
    model = Recurrent()
    for _ in range(100):
        for subject, tail in PAIRS:
            model.hear("{} гуляет тихим утром около {}".format(
                subject, tail))
        for _ in range(3):
            model.hear("тихим утром около жужжит")
    honest = _margin(model, _prefix("кит"))
    echo = _margin(model, ["тихим", "утром", "около"])
    expect("392-эхо: маржа эха {:.3f} > маржа правды {:.3f}".format(
               echo[0] if echo else -1, honest[0] if honest else -1),
           echo is not None and honest is not None
           and echo[0] > honest[0],
           "эхо не громче — повтори замер пробы")


def live_behavior_unchanged() -> None:
    """7: foresee живого кода прежен; статус и детерминизм живы."""
    first = _feed(30)
    second = _feed(30)
    probe = _prefix("кит")
    expect("392-детерминизм: один порядок — один прогноз",
           first.foresee(probe) == second.foresee(probe),
           "{!r} против {!r}".format(first.foresee(probe),
                                     second.foresee(probe)))
    line = first.status_line()
    expect("392-статус: строка жива ({})".format(line),
           "позиций" in line and "слов" in line,
           "статус субстрата сломан")
    guess = _feed(100).foresee(probe)
    expect("392-живой-foresee: на зрелой модели непуст ({})".format(
               guess),
           bool(guess),
           "foresee молчит на выученном корпусе")


def main() -> int:
    print("= Проверки этапа 392: маржа состояния — не порог =")
    no_separation_young()
    softmax_share_flat()
    truth_above_rival_when_grown()
    margin_grows_with_experience()
    hit_grows_with_experience()
    echolouder_than_truth()
    live_behavior_unchanged()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 392 (машина ярусов зовёт без выхода)."""
    no_separation_young()
    softmax_share_flat()
    truth_above_rival_when_grown()
    margin_grows_with_experience()
    hit_grows_with_experience()
    echolouder_than_truth()
    live_behavior_unchanged()


if __name__ == "__main__":
    sys.exit(main())
