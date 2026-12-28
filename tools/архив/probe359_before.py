# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 359 ДО КОДА — «ПРОМАХ — НЕ ТИШИНА: ОТРИЦАТЕЛЬНЫЙ
ШАГ СИМВОЛЬНОЙ МОДЕЛИ» (сто восемьдесят вторая сессия; остаток 4
ревизии 153: «сэмплирование остаётся отложенным до различимости
счётом» — рычаг ревизии 152 «отрицательные примеры / sharper
softmax»; разведки — tools/explore358_energy.py,tools/explore357_*.py).

КОНТЕКСТ ПО КОДУ (не по документации). Символьная модель учится
ТОЛЬКО позитивными шагами SGD: hear/hear_own строят пары «окно ->
следующий символ» из всего услышанного и шагают градиент ВВЕРХ
к цели (neurotrain.step: error = chance - 1 у цели). Свёрка догадок
(state.guess.check/check_entry) считает tried/hits МЕРЫ, но её
приговор ПРОМАХ модели НЕ ПЕРЕДАЁТСЯ ВООБЩЕ — нет ни одного вызова
neurogen/neurotrain из embedguess.py (факт: grep -rn "neuro" agi/
core/embedguess.py — пусто). Итог по замерам этапов 357–358:

- сходимость жадной двери — 41 повтор одной фразы; потолок пар
  (357) ускоряет до 19 повторов, но это ЦЕНА опыта, не СИГНАЛ
  ошибки: модель узнаёт правду только тем, что правда звучит
  снова и снова;
- счёт правды НЕ различим до сходимости (разведка энергии 358:
  30 повторов — мусор «а» 1.20/маржа 0.31, правда «ж» 0.136 на
  ранге 4) — потому порог уверенности и сэмплирование честно
  отложены: softmax НЕ различает правду и мусор ДО сходимости.

РАЗРЫВ ПО ФАКТУ (измеряется этой пробой ДО правки): в живом
обороте новичка «вопрос -> прозвучала догадка -> пришла правда»
модель символов НЕ ЗНАЕТ, что догадка была промахом: вопрос
«щука дышит чем» порождает связку (догадка), урок «щука дышит
жабрами» учит ПРАВДЕ (позитивный шаг на «ж» после «дышит »),
а промахнувшиеся кандидаты (которые связка ПРЕДЛАГАЛА, но связь
с правдой опровергла) живут прежними счётами — жадный argmax
возвращается к ним на СЛЕДУЮЩЕМ вопросе той же формы. Порог
уверенности невозможен, пока ошибка не двигает счёты ВНИЗ:
softmax, который никогда не видел «неправильно», — это счётчик
частот, не ученик (тот же вывод, что открыла ревизия 179 про
«подсчёт вместо обучения» для словесной модели).

СЦЕНЫ (живой оборот repl.turn, ОЗУ ram=True; вывод ДОСЛОВНО):

- А: ПРОМАХ НЕ СЛЫШИТ — 3 цикла «вопрос -> догадка -> урок»:
  после урока модель на том же хвосте «щука дышит » снова
  порождает ту же мусорную голову (или мусор того же рода),
  счёт правды мал — сигнал промаха НЕ ШАГАЕТ счёты вниз;
- Б: ПОВТОР ПРОМАХА — второй вопрос той же формы после урока:
  связка-догадка повторяет прежний мусор (свёрка сверки не
  учит: догадка не отступает на уровне субстрата);
- В: СЧЁТ ПРАВДЫ — где правда в распределении ПОСЛЕ одного
  цикла (ранг/счёт) против 19 повторов потолка 357: без
  негативного шага один цикл не двигает правду к лидерству
  вовсе (сравнение честное: одна и та же фраза, один урок).

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/probe359_before.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Порог «мусорной головы» для сцен А/Б: слово-кандидат, которое
# НЕ резолвится в модели слов, — мусор порождения (валюта ворот
# neurovoice: резолв — целое слово опыта). Проба НЕ строит ворота,
# она меряет СЧЁТЫ ДО и ПОСЛЕ урока.
QUESTION = "щука дышит чем"
LESSON = "щука дышит жабрами"
TAIL = "щука дышит "
TRUTH = "ж"


def _top(state: AppState, width: int = 4):
    """Топ-width (символ, счёт) на хвосте правды (сырой двигатель)."""
    model = state.neurogen
    trainer = model._trainer
    if any(char not in model._codes for char in TAIL):
        return None
    window = trainer._input(model, TAIL)
    hidden = trainer._hidden(model, window)
    scores = trainer._scores(model, hidden)
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    return [(model._chars[i], round(scores[i], 3))
            for i in order[:width]]


def _rank(state: AppState, char: str):
    """Ранг и счёт символа на хвосте правды / None (незнаком)."""
    model = state.neurogen
    trainer = model._trainer
    if any(ch not in model._codes for ch in TAIL) \
            or char not in model._codes:
        return None
    window = trainer._input(model, TAIL)
    hidden = trainer._hidden(model, window)
    scores = trainer._scores(model, hidden)
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    place = order.index(model._codes[char])
    return place + 1, round(scores[model._codes[char]], 3)


def scene_a() -> None:
    """А: промах не слышит — счёты до и после урока почти не движутся."""
    print("Сцена А: ПРОМАХ НЕ СЛЫШИТ (3 цикла вопрос-догадка-урок)")
    for cycle in range(1, 4):
        state = AppState(ram=True)
        # вопрос новичка: модель молода, связка-догадка честно
        # тишина или мусор — ДОСЛОВНО печатаем оборот
        answer = repl_turn(QUESTION, state)
        top_before = _top(state)
        # урок правды (живой оборот: учение + свёрка догадки)
        lesson = repl_turn(LESSON, state)
        top_after = _top(state)
        truth_after = _rank(state, TRUTH)
        print("  цикл {}: вопрос -> «{}»".format(cycle, answer))
        print("    урок  -> «{}»".format(lesson))
        print("    топ-4 до урока: {}".format(top_before))
        print("    топ-4 после:   {}".format(top_after))
        print("    правда «{}» после урока: {}".format(TRUTH, truth_after))


def scene_b() -> None:
    """Б: повтор промаха — та же мусорная голова на втором вопросе."""
    print("Сцена Б: ПОВТОР ПРОМАХА (вопрос дважды вокруг одного урока)")
    state = AppState(ram=True)
    first = repl_turn(QUESTION, state)
    lesson = repl_turn(LESSON, state)
    second = repl_turn(QUESTION, state)
    print("  1-й вопрос -> «{}»".format(first))
    print("  урок       -> «{}»".format(lesson))
    print("  2-й вопрос -> «{}»".format(second))
    guess = state.guess
    print("  мера сверки: tried {}, hits {}".format(
        guess.tried(), guess.hits()))


def scene_c() -> None:
    """В: счёт правды после одного цикла против 19 повторов потолка."""
    print("Сцена В: СЧЁТ ПРАВДЫ (1 цикл против 19 повторов 357)")
    one = AppState(ram=True)
    repl_turn(QUESTION, one)
    repl_turn(LESSON, one)
    rank_one = _rank(one, TRUTH)
    many = AppState(ram=True)
    for _ in range(19):
        repl_turn(LESSON, many)
    rank_many = _rank(many, TRUTH)
    print("  после 1 цикла (вопрос+урок): правда «{}» -> {}".format(
        TRUTH, rank_one))
    print("  после 19 повторов урока:     правда «{}» -> {}".format(
        TRUTH, rank_many))


def main() -> int:
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
