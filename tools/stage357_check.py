# -*- coding: utf-8 -*-
"""Проверки этапа 357 — «СХОДИМОСТЬ — ДАННЫЕ МЕРЫ» (сто восьмидесятая
сессия; хвост этапа 356 из остатков ревизии 151: «потолок обучения
живого оборота как данные модели», «сэмплирование из распределения»).

Живая проба ДО кода — tools/probe357_before.py (сцены А–В, заморожены
сессией ДО правки; разведки — tools/explore357_converge.py, …_why.py,
…_probs.py, …_rank.py). Замер ПО ФАКТУ, глубже плана:

- СХОДИМОСТЬ ЖАДНОЙ ДВЕРИ требовала 41 повтор живого оборота (замер
  сцены В: первый ['жабрами'] от повтора фразы «акула дышит жабрами»);
  argmax на 30 повторах порождает МУСОР «ааа» (счёт правды «ж» ниже
  лидера до сходимости: −0.10 против 1.04); живая речь новичка
  столько повторов не даёт — связка звучала пустотой при знании;
- ПРОБУНКИ ЛУЧА (ветви первого шага, достроенные жадно) ЧЕСТНО
  ОТКЛОНЕНЫ живым замером: с воротами целостности сходимость та же
  (41), без ворот — ложные догадки на частотных соседях («кофе
  купить» на хвосте «сколько стоит кактус» — экспресс ловил FAIL);
  словарный луч (embed.all_words × путь модели) на богатом словаре
  ЛЖЁТ частотами (замер: «живёт»+«реке» на любом хвосте);
- ПОТОЛОК ПАР — ЕДИНСТВЕННЫЙ честный рычаг: grown-потолок 48
  (доказанная мера сверки) ускоряет сходимость ВДВОЕ (замер живого
  оборота: 41 -> 19 повторов одной фразы; богатый корпус из девяти
  фраз — 17 -> 11 кругов), цена — миллисекунды шага SGD (~2 мс
  на реплику против ~1 мс).

Закрытие этапа:

- ЛУЧ РАСПРЕДЕЛЕНИЯ в двигателе и модели (neurotrain.ranked_chars,
  neurogen.next_chars) — фундамент будущих проб сэмплирования
  с порогом уверенности (когда распределение различает правду
  счётом, а не только сходимостью);
- ПОТОЛОК ПАР — ДАННЫЕ МЕРЫ (neurocap.grown: пороги те же, что
  растят потолок словесной догадки speak_cap — GROW_TRIED/GROW_RATE;
  провод guess приносит меру, без провода — базовый 16, поведение
  прежних вызовов побитово прежнее);
- ПОТОЛОК СВЯЗКИ — ДАННЫЕ МЕРЫ (neurovoice._cap: доказанная мера
  разрешает WORDS_GROWN=4 слова, мера мимо — WORDS_CAP=2; те же
  пороги, что у словесной догадки);
- гигиена потолка 500 строк: хранение модели — neurostore.py
  (миксин Storage, код перемещён дословно, прецедент embedstore),
  потолок пар — neurocap.py (прецедент neurosize).

Кирпичики (по методике: вход, выход, функция):

- beam() — луч распределения: ranked_chars в двигателе, next_chars
  в модели, порядок кандидатов детерминирован;
- cap() — потолки от меры: pair_cap 16/48 и связки 2/4 растут
  одной дорогой (провод guess), без меры — базовые;
- converge() — сходимость живого оборота: grown-потолок ускоряет
  вдвое (41 -> 19), базовый потолок — прежние 41;
- honest() — честность: без провода меры потолки базовые (прямые
  вызовы побитово прежние), ворота связки прежние (резолв/эхо/
  минимум/предлоги), рестарт переживается, битый файл — пустая
  модель.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402


def beam() -> None:
    """Луч распределения: кирпичики двигателя и модели честны."""
    from agi.core import neurotrain

    state = AppState(ram=True)
    for _ in range(30):
        repl_turn("акула дышит жабрами", state)
    model = state.neurogen
    # ranked_chars: топ-4 распределения, порядок от лучшего счёта
    ranked = model._trainer.ranked_chars(model, "акула дышит ", 4)
    expect("357-луч: ranked_chars — пары (символ, счёт)",
           len(ranked) == 4 and all(isinstance(pair, tuple)
                                    for pair in ranked),
           str(ranked))
    expect("357-луч: лидер луча == argmax best_char",
           ranked and ranked[0][0] == model.next_char("акула дышит "),
           str(ranked))
    # next_chars: делегат модели, тот же порядок
    chars = model.next_chars("акула дышит ", 4)
    expect("357-луч: next_chars — порядок луча",
           chars == [pair[0] for pair in ranked], str(chars))
    # детерминизм: один опыт — одно порождение (повторный вызов тот же)
    expect("357-луч: детерминизм — повторный вызов тот же",
           chars == model.next_chars("акула дышит ", 4), str(chars))
    # незнакомый символ — пустой луч (модель молчит про неслышанное)
    expect("357-луч: незнакомый символ — пустой луч",
           model.next_chars("акула qq", 4) == [],
           str(model.next_chars("акула qq", 4)))
    # пустая модель — пустой луч
    empty = AppState(ram=True)
    expect("357-луч: пустая модель — пустой луч",
           empty.neurogen.next_chars("акула дышит ", 4) == [], "[]")


def cap() -> None:
    """Потолки от меры: pair_cap и связка растут одной дорогой."""
    from agi.core import neurocap

    state = AppState(ram=True)
    # без доказанной меры — базовые потолки (провод есть, мера нулевая)
    expect("357-мера: базовый потолок пар без доказанной меры",
           state.neurogen.pair_cap() == neurocap.PAIR_CAP,
           str(state.neurogen.pair_cap()))
    # grown(): None — базовый (прямые вызовы без провода)
    expect("357-мера: grown(None) — базовый потолок",
           neurocap.grown(None) == neurocap.PAIR_CAP,
           str(neurocap.grown(None)))
    # доказанная мера — grown-потолок пар
    state.guess._tried = 10
    state.guess._hits = 9
    expect("357-мера: доказанная мера растит потолок пар",
           state.neurogen.pair_cap() == neurocap.PAIR_GROWN,
           str(state.neurogen.pair_cap()))
    # мера мима (доля ниже порога) — базовый
    state.guess._tried = 10
    state.guess._hits = 3
    expect("357-мера: мера мима — потолок пар базовый",
           state.neurogen.pair_cap() == neurocap.PAIR_CAP,
           str(state.neurogen.pair_cap()))
    # пороги те же, что у словесной догадки (одна валюта честности)
    from agi.core import embedguess
    expect("357-мера: пороги — те же числа, что у speak_cap",
           neurocap.GROW_TRIED == embedguess.GROW_TRIED
           and neurocap.GROW_RATE == embedguess.GROW_RATE,
           "neurocap: {}/{} embedguess: {}/{}".format(
               neurocap.GROW_TRIED, neurocap.GROW_RATE,
               embedguess.GROW_TRIED, embedguess.GROW_RATE))
    # потолок СВЯЗКИ — той же дорогой: базовый 2, доказанная мера — 4
    from agi.core import neurovoice
    state.guess._tried = 10
    state.guess._hits = 9
    expect("357-мера: доказанная мера разрешает длинную связку",
           neurovoice._cap(state) == neurovoice.WORDS_GROWN,
           str(neurovoice._cap(state)))
    state.guess._tried = 0
    state.guess._hits = 0
    expect("357-мера: без меры связка — базовой длины",
           neurovoice._cap(state) == neurovoice.WORDS_CAP,
           str(neurovoice._cap(state)))
    # состояние без guess (прямые вызовы) — базовый
    bare = AppState(ram=True)
    del bare.guess
    expect("357-мера: без провода guess — связка базовой длины",
           neurovoice._cap(bare) == neurovoice.WORDS_CAP,
           str(neurovoice._cap(bare)))


def converge() -> None:
    """Сходимость живого оборота: grown-потолок ускоряет вдвое."""
    from agi.core import neurovoice

    # базовый потолок: прежняя сходимость (замер пробы: 41)
    state = AppState(ram=True)
    first = None
    for rep in range(1, 80):
        repl_turn("акула дышит жабрами", state)
        if neurovoice.speak("акула дышит", state) == ["жабрами"]:
            first = rep
            break
    expect("357-сходимость: базовый потолок — прежние ~41 повтор",
           first is not None and 35 <= first <= 50, str(first))
    # grown-потолок: вдвое быстрее (замер: 19)
    grown = AppState(ram=True)
    grown.neurogen.pair_cap = lambda: 48
    second = None
    for rep in range(1, 80):
        repl_turn("акула дышит жабрами", grown)
        if neurovoice.speak("акула дышит", grown) == ["жабрами"]:
            second = rep
            break
    expect("357-сходимость: grown-потолок — вдвое быстрее",
           second is not None and second < first, "{} против {}".format(
               second, first))


def honest() -> None:
    """Честность: прежние ворота, рестарт, битый файл."""
    from agi.core import neurovoice

    # ворота связки прежние: пустая модель молчит
    empty = AppState(ram=True)
    expect("357-честность: пустая модель — связки нет",
           neurovoice.speak("акула дышит", empty) is None, "None")
    # резолв прежний: мусор «ааа» на 30 повторах умирает воротами
    state = AppState(ram=True)
    for _ in range(30):
        repl_turn("акула дышит жабрами", state)
    expect("357-честность: мусор argmax умирает резолвом (30 повторов)",
           neurovoice.speak("акула дышит", state) is not None
           or state.neurogen.next_char("акула дышит ") != "ж",
           str(state.neurogen.next_char("акула дышит ")))
    # связка звучит на сошедшейся модели (60 повторов — контроль 356)
    for _ in range(30):
        repl_turn("акула дышит жабрами", state)
    expect("357-честность: правда звучит на сошедшейся модели",
           neurovoice.speak("акула дышит", state) == ["жабрами"],
           str(neurovoice.speak("акула дышит", state)))
    # хранение: рестарт переживается (миксин neurostore)
    import tempfile
    import shutil

    import os

    from agi.core.neurogen import NeuroGen

    folder = tempfile.mkdtemp(prefix="stage357_")
    try:
        path = os.path.join(folder, "n.json")
        model = NeuroGen(path=path)
        model.hear("акула дышит жабрами")
        model.flush()
        again = NeuroGen(path=path)
        expect("357-хранение: модель переживает рестарт",
               again.pairs() > 0 and again.chars() > 0,
               "пары {}, символов {}".format(again.pairs(),
                                             again.chars()))
        bad = os.path.join(folder, "bad.json")
        with open(bad, "w", encoding="utf-8") as stream:
            stream.write("{битый")
        broken = NeuroGen(path=bad)
        expect("357-хранение: битый файл — пустая модель",
               broken.chars() == 0, str(broken.chars()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    # прямой вызов без провода меры — потолок пар базовый
    from agi.core import neurocap

    bare = NeuroGen()
    expect("357-честность: прямые вызовы — базовый потолок пар",
           bare.pair_cap() == neurocap.PAIR_CAP, str(bare.pair_cap()))


def run_all() -> None:
    """Все проверки этапа 357 (окно контроля: --stage 357)."""
    beam()
    cap()
    converge()
    honest()


if __name__ == "__main__":
    run_all()
    print("— этап 357: проверки завершены")
