# -*- coding: utf-8 -*-
"""Живая проба ДО кода этапа 275 (сто пятнадцатая сессия, 14.12.2026).

НЕЗАВИСИМЫЙ анализ по коду и живому диалогу (checklib.repl_learn —
настоящий оборот реплики; документации не доверяем, меряем
ФАКТИЧЕСКОЕ поведение). Ревизия 75 смотрела не на очередной кирпич
разбора, а на ГЛАВНЫЙ вектор цели: этап 256 (столп «Единое ядро»)
назвал следующую работу сам — «генерация ответов ветвей из векторов:
порождение, способное давать ответы ветви» — и с тех пор она НЕ
ОТКРЫТА: 18 этапов подряд (257–274) уровень 10 двигал кирпичи
понимания речи (анафора, морфология, причины, отрицания), поглощение
не тронул никто. Измеряем, ЧТО есть на самом деле:

    1. ВЫУЧИВАЕТСЯ ЛИ ЦЕЛЬ: после 8 живых приветствий — есть ли
       в словаре нейро-основы все смысловые слова ответа рефлекса
       («здравствуй», «агни», «чем», «могу», «помочь») в изолированном
       пространстве «отв:» (этап 220)? Ожидание по коду: ДА —
       ownmodel.done учит цепь ответа каждым оборотом.
    2. ВОСПРОИЗВОДИМ ЛИ ОТВЕТ: жадный проход порождения по этой цепи
       (итеративный прогноз следующего слова, повторы срезаются) —
       даёт ли ПОСЛЕДОВАТЕЛЬНОСТЬ смысловых слов ответа ВПРАВИЛЬНЫМ
       порядком? Три варианта прохода: (а) от контекста «хвост
       вопроса + хвост ответа» (как foresee модели себя); (б) от
       чистого хвоста своего прошлого ответа с потолком топ-3
       прогноза; (в) от чистого хвоста с ПОЛНЫМ ранжированным
       списком кандидатов (как учит порождение этап 190: ТОП-3 режет
       свежие слова, повторы душат проход).
    3. СУЩЕСТВУЕТ ЛИ СВЕРКА: есть ли в программе механизм, который
       бы сравнил порождение с настоящим ответом ветви и копил
       поглощаемость по видам? (склад data/absorb.json копит
       ТОЛЬКО попадания ВИДА — маршрутизацию, не содержание;
       собственная мера ownmodel — «хоть одно слово» из топ-3,
       не последовательность).

Прямое попрание цели: требование 8 («самоулучшение структуры»)
и ступень R20 («петля, в которой каждое самоулучшение ускоряет
следующее») упираются в мышление, которое сжимается от
предсказуемости только ПОРЯДКОМ (этап 256); ветвь, чью РАБОТУ
порождение уже может воспроизвести, не существует, и меры этого
нет — поглощать нечего и незачем. Пока содержание ответов ветвей
недосягаемо порождению, мышление растёт только руками
программиста — по одному кирпичу за сессию.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_learn  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.core import reflexes  # noqa: E402


def _fresh_state() -> AppState:
    """Изолированное ОЗУ-состояние: без файлов пользователя."""
    return AppState(ram=True)


def _ranked_full(model, window):
    """Полный ранжированный список продолжений окна (все слова)."""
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
    return [word for word, _score in
            sorted(votes.items(), key=lambda item: (-item[1], item[0]))]


def _walk(model, seed, full):
    """Жадный проход порождения от затравки (топ-3 или полный ранг)."""
    walked = []
    marked = []
    for _ in range(10):
        window = (seed + marked)[-model.context:]
        top = (_ranked_full(model, window) if full
               else model.foresee(window))
        fresh = [word for word in top if word not in marked]
        if not fresh:
            break
        marked.append(fresh[0])
        walked.append(fresh[0])
    return walked


def main() -> None:
    state = _fresh_state()
    model = state.embed
    own = model.own
    mark = own.MARK

    # 8 живых приветствий: рефлекс отвечает, модель себя учит цепь
    for _ in range(8):
        repl_learn("привет", state)

    print("== Замер 1: выучена ли цель (слова ответа в «отв:»)")
    greeting = reflexes._greeting("")
    target = model.content(greeting.split("\n")[0])
    known = [word for word in target if model.knows(mark + word)]
    ok1 = len(known) == len(target)
    print("[{}] «отв:»-словарь держит {}/{} слов ответа: {}".format(
        " OK " if ok1 else "FAIL", len(known), len(target), known))

    print("== Замер 2: воспроизводит ли проход порядок ответа")
    clean = lambda words: [
        word[len(mark):] if word.startswith(mark) else word
        for word in words]
    # (а) контекст модели себя: хвост вопроса + хвост ответа
    seed_a = own._tail + own._asked
    walk_a = clean(_walk(model, seed_a, full=False))
    ok_a = walk_a == target
    print("[{}] проход (а) от контекста модели себя: {} (цель {})".format(
        " OK " if ok_a else "FAIL", walk_a, target))
    # (б) от чистого хвоста своего ответа, потолок топ-3
    walk_b = clean(_walk(model, own._tail, full=False))
    ok_b = walk_b == target
    print("[{}] проход (б) от хвоста, топ-3: {}".format(
        " OK " if ok_b else "FAIL", walk_b))
    # (в) от чистого хвоста, полный ранжированный список
    walk_c = clean(_walk(model, own._tail, full=True))
    ok_c = walk_c == target
    print("[{}] проход (в) от хвоста, полный ранг: {}".format(
        " OK " if ok_c else "FAIL", walk_c))

    print("== Замер 3: существует ли сверка поглощаемости")
    has_store = hasattr(state, "twin")
    print("[{}] механизм сверки порождения с ответами ветвей: {}".format(
        " OK " if has_store else "FAIL",
        "есть" if has_store else "НЕТ — копится только вид (absorb), "
        "не содержание; собственная мера — «хоть одно слово», "
        "не последовательность"))

    print()
    print("Итог пробы: дословных воспроизведений ответа ветви — "
          "{}/3 прохода; механизм сверки — {}. Мышление, чью работу "
          "порождение уже может забрать, не существует: даже самый "
          "предсказуемый ответ программы (приветствие, 8 повторов "
          "подряд) порождение не воспроизводит порядком, и никто "
          "этого не меряет.".format(
              sum((ok_a, ok_b, ok_c)),
              "есть" if has_store else "нет"))


if __name__ == "__main__":
    main()
