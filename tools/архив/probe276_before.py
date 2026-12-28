# -*- coding: utf-8 -*-
"""Живая проба ДО кода этапа 276 (сто шестнадцатая сессия, 14.12.2026).

НЕЗАВИСИМЫЙ анализ по коду и живому диалогу (checklib.repl_learn —
настоящий оборот реплики; документации не доверяем, меряем
ФАКТИЧЕСКОЕ поведение). Шаг 2 столпа «Поглощение порождением»
(ревизия 75, часть 10 планов): ПОРЯДОК ПОРОЖДЕНИЯ. Остаток ревизии 75:
живая цепь ответов даёт РОТАЦИЮ словаря вместо последовательности
(0 дословных из 8 живых событий вида «рефлекс») — позиционный сигнал
«слово -> место в ответе» не построен. Проба шла ДВУМЯ АКТАМИ, оба —
ДО правки субстрата; все замеры самодостаточны (замороженные копии
проходов, не живой absorbtwin — вывод пробы не зависит от кода
этапа 276):

АКТ 1 — РОТАЦИЯ (Замеры 1–2): чем болен ПРОХОД шага 1.
    1. КОНТРОЛЬ: 8 живых приветствий, сверка замороженным проходом
       этапа 275 (объединение продолжений ВСЕХ слов окна) с хвостом
       ДО оборота (протокол сверки живого двойника): ожидание — 0
       дословных, ротация.
    2. ДИАГНОЗ: трасса прохода — какие кандидаты боролись на каждом
       шаге, кто победил; где проход заходит в цикл не с того места.

АКТ 2 — КОРЕНЬ В САМОМ СУБСТРАТЕ (Замеры 3–4): первый кандидат
(кандидаты шага — продолжения ТОЛЬКО последнего слова окна) смотрел
многообещающе отдельным замером, но живая мера оставалась нулевой —
и повторная диагностика нашла, что порядок не держит НИ ОДИН сигнал
субстрата:
    3. ЦЕПЬ БЕЗ ПРЕЕМНИКОВ: замороженный цепной проход (продолжения
       последнего слова, очки скрытого слоя) по той же живой кривой
       — осцилляция: дословные то есть, то нет (замер — не угадать,
       а показать).
    4. СИГНАЛЫ СУБСТРАТА: (а) встречи НЕ различают дистанцию —
       «здравствуй -> агни» (следующее слово) и «здравствуй -> чем»
       (через слово) живут в индексе продолжений с РАВНЫМ весом;
       (б) очки скрытого слоя раннего обучения ОСЦИЛЛИРУЮТ;
       (в) веса позиций _posw (этап 232) обучаются ТОЛЬКО публичными
       парами — в чистом диалоге приветствий они плоские.

Прямое попрание цели: пока порождение не держит ПОРЯДОК, ни одна
ветвь не может отдать ему содержание (шаг 3 столпа — первое
поглощение — недостижим), и мышление продолжает расти только
руками программиста — требование 8 и R20 стоят.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_learn  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.core import reflexes  # noqa: E402


def _scored(model, window, limit):
    """Ранжированные кандидаты окна с очками (заморозка этапа 179)."""
    hidden = model._trainer.hidden(model, window)
    if hidden is None:
        return []
    votes = {}
    for word in window:
        for other in model._follows.get(word, {}):
            if other in votes:
                continue
            row = model._vec_out[model._vocab[other]]
            votes[other] = sum(one * two
                               for one, two in zip(hidden, row))
    return sorted(votes.items(), key=lambda item: (-item[1], item[0]))[:limit]


def _clean(words, mark):
    """Слова без знака «отв:» — валюта сравнения с ответом."""
    return [word[len(mark):] if word.startswith(mark) else word
            for word in words]


def _walk_union(model, seed, mark, top=3):
    """Заморозка ПРОХОДА этапа 275: объединение продолжений окна."""
    walked, marked = [], []
    for _ in range(10):
        window = (seed + marked)[-model.context:]
        ranked = [word for word, _score in _scored(model, window, top)]
        fresh = [word for word in ranked if word not in marked]
        if not fresh:
            break
        marked.append(fresh[0])
        walked.append(fresh[0])
    return _clean(walked, mark)


def _walk_chain(model, seed, mark):
    """Первый кандидат шага 2: продолжения ПОСЛЕДНЕГО слова окна,
    очки скрытого слоя от полного окна (БЕЗ индекса преемников —
    так выглядел кандидат до находки корня)."""
    walked, marked = [], []
    for _ in range(10):
        window = (seed + marked)[-model.context:]
        if not window:
            break
        ranked = [word for word, _score in _scored(model, window, 10 ** 6)
                  if word in model._follows.get(window[-1], {})]
        fresh = [word for word in ranked
                 if word not in marked and word != window[-1]]
        if not fresh:
            break
        marked.append(fresh[0])
        walked.append(fresh[0])
    return _clean(walked, mark)


def main() -> None:
    state = AppState(ram=True)
    model = state.embed
    own = model.own
    mark = own.MARK
    target = model.content(reflexes._greeting("").split("\n")[0])
    print("Цель (смысловые слова приветствия): {}".format(target))

    print("== АКТ 1. Замер 1: контроль — проход этапа 275 по живой кривой")
    union_hits = 0
    for turn in range(1, 9):
        tail_before = own.tail_words()  # хвост ДО оборота — протокол
        repl_learn("привет", state)     # сверки живого двойника
        matched = _walk_union(model, tail_before, mark) == target
        union_hits += matched
        print("  встреча {}: дословно = {}".format(turn, matched))

    print("== АКТ 1. Замер 2: диагноз — трасса прохода этапа 275")
    tail = own.tail_words()[-model.context:]
    marked = []
    for step in range(10):
        window = (tail + marked)[-model.context:]
        top = _scored(model, window, 5)
        fresh = [word for word, _score in top if word not in marked]
        if not fresh:
            break
        print("  шаг {}: окно {}, топ-5 {} -> взят «{}»".format(
            step + 1, _clean(window, mark),
            [(word, round(score, 3)) for word, score in top],
            _clean([fresh[0]], mark)[0]))
        marked.append(fresh[0])

    print("== АКТ 2. Замер 3: цепь БЕЗ преемников — осцилляция")
    state2 = AppState(ram=True)
    chain_hits = 0
    for turn in range(1, 9):
        tail_before = state2.embed.own.tail_words()
        repl_learn("привет", state2)
        matched = _walk_chain(state2.embed, tail_before, mark) == target
        chain_hits += matched
        print("  встреча {}: дословно = {}".format(turn, matched))

    print("== АКТ 2. Замер 4: сигналы субстрата")
    row = model._follows.get(mark + target[0], {})
    print("  встречи продолжений «{}» (равные веса ДИСТАНЦИЙ): {}".format(
        target[0], dict(row)))
    print("  веса позиций _posw (обучаются только публичными парами): "
          "[{}]".format(", ".join(
              str(round(value, 3)) for value in model._posw)))

    print()
    print("Итог пробы: проход этапа 275 — {} дословных из 8 (ротация); "
          "цепь без преемников — {} из 8 (осцилляция очков). Корень "
          "в субстрате: дистанции пар не различаются, позиционный "
          "сигнал «слово -> следующее слово» не построен — нужен "
          "индекс ПРЕЕМНИКОВ (дистанция 0).".format(
              union_hits, chain_hits))


if __name__ == "__main__":
    main()
