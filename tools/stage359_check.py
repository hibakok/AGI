# -*- coding: utf-8 -*-
"""Проверки этапа 359 — «ПРОМАХ — НЕ ТИШИНА: ОТРИЦАТЕЛЬНЫЙ ШАГ
СИМВОЛЬНОЙ МОДЕЛИ» (сто восемьдесят вторая сессия; остаток 4
ревизии 153: «сэмплирование остаётся отложенным до различимости
счётом»; рычаг — «отрицательные примеры» из хвоста ревизии 152).

Живая проба ДО кода — tools/probe359_before.py (сцены А–В, заморожены
сессией ДО правки). Замер ПО ФАКТУ: символьная модель знала ТОЛЬКО
позитивный шаг SGD (hear/hear_own), приговор сверки ПРОМАХ не
передавался ей ВООБЩЕ; после цикла «вопрос -> догадка -> урок»
правда «ж» жила на РАНГЕ 13 (счёт −0.188), 19 повторов давали лишь
ранг 4 — опровергнутые кандидаты возвращались жадным argmax снова.

Закрытие этапа:

- ОТРИЦАТЕЛЬНЫЙ ШАГ (neurotrain.unlearn): производная softmax
  симметрична — error = chance − 0 у ОПРОВЕРГНУТОГО кандидата
  опускает его счёты той же математикой, что поднимала бы правда;
  незнакомые символы/контекст — False (модель их не порождала:
  шаг по чужому — отравление);
- ПРОВОД ПРИГОВОРА (embedguess.fail): мера владеет решением
  «промах» (check/check_entry — одна точка приговора), модель
  получает его проводом (state._fail_wire — прецедент book/guess);
  попадание позитивной учёбы не трогает, эхо старого знания —
  не промах порождения (чистые слова только);
- ХВОСТ ПОРОЖДЕНИЯ (neurovoice._tail): негатив шагает на том же
  хвосте, от которого порождение строило догадку (срез вопросной
  обвязки — одна валюта — одно место);
- ПОТОЛОК FAIL_CAP слов приговора (4): негатив не дороже позитива,
  старшие слова шагают, хвост молчит;
- ПЕРВОЕ ЯВЛЕНИЕ ОШИБКИ в математике модели: порог уверенности
  (сэмплирование с различимостью счётом) перестаёт быть замкнутым
  кругом «порог требует различимости, различимость требует
  негативного сигнала» — фундамент будущих проб.

Кирпичики (по методике: вход, выход, функция):

- unlearn() — математика шага вниз: счёты опровергнутого падают,
  соседи растут, незнакомое — False;
- wire() — живой провод: промах в живом обороте (догадка звучала,
  урок опроверг) шагает модель вниз; попадание — НЕ шагает;
  без провода (прямые вызовы) — прежний мир побитово;
- clean() — чистые слова промаха: эхо старого знания/правды
  негативного шага не получает (наказывать знание — отравление);
- honest() — честность: потолок FAIL_CAP, пустая догадка — тишина,
  файл меры прежний (приговор живёт мерой, не форматом).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Хвост и правды сцены (валюта пробы 359)
TAIL = "акула дышит "
TRUTH = "ж"


def _score(state, char, context):
    """Счёт символа на контексте в живой модели / None (незнаком)."""
    model = state.neurogen
    trainer = model._trainer
    if char not in model._codes:
        return None
    if any(one not in model._codes for one in context):
        return None
    window = trainer._input(model, context)
    hidden = trainer._hidden(model, window)
    return trainer._scores(model, hidden)[model._codes[char]]


def unlearn() -> None:
    """Математика: шаг вниз опускает опровергнутого, не трогая чужого."""
    from agi.core import neurofail, neurotrain

    state = AppState(ram=True)
    for _ in range(30):
        repl_turn("акула дышит жабрами", state)
    model = state.neurogen
    before = _score(state, TRUTH, TAIL)
    expect("359-шаг: модель живая, счёт «ж» есть",
           before is not None, str(before))
    # негативный шаг по знакомому хвосту — счёт падает
    stepped = neurofail.unlearn_words("акула дышит", ["жабрами"], model)
    after = _score(state, TRUTH, TAIL)
    expect("359-шаг: слово шагнуло вниз (один шаг)",
           stepped == 1 and after is not None and after < before,
           "до {} после {} шагов {}".format(before, after, stepped))
    # незнакомый контекст — честный отказ (шаг по чужому — яд)
    stranger = model.unlearn("зюя не знаю", "ж")
    expect("359-шаг: незнакомый контекст — False (без отравления)",
           stranger is False, str(stranger))
    # незнакомый символ — отказ
    known = model.unlearn(" акула дышит ", "ъ")
    expect("359-шаг: незнакомый символ — False", known is False,
           str(known))
    # пустое слово — пара не строится
    empty = neurofail.negative_chain("акула дышит", "")
    expect("359-шаг: пустое слово — None", empty is None, str(empty))
    # потолок приговора: длиннее FAIL_CAP — младшие молчат
    many = neurofail.unlearn_words(
        "акула дышит",
        ["жабрами", "море", "рыба", "глубина", "пятая"], model)
    expect("359-шаг: потолок FAIL_CAP честен числом",
           neurofail.FAIL_CAP >= 4 and many <= neurofail.FAIL_CAP,
           "шагов {}".format(many))
    # шаг вниз — та же валюта SGD: pairs двигателя растёт
    expect("359-шаг: унисон математики (счётчик пар растёт)",
           model._trainer.pairs > 30, str(model._trainer.pairs))


def wire() -> None:
    """Живой провод: промах шагает модель, попадание — нет."""
    state = AppState(ram=True)
    # сошедшаяся модель: связка «жабрами» звучит на чужом субъекте
    for _ in range(60):
        repl_turn("акула дышит жабрами", state)
    answer = repl_turn("дельфин дышит чем", state)
    expect("359-провод: догадка мусора звучит (сцена пробы)",
           "догадк" in answer, answer.splitlines()[0][:60])
    expect("359-провод: провод приговора подведён",
           state.guess.fail is not None, "провода нет")
    before = _score(state, TRUTH, " дельфин дышит ")
    lesson = repl_turn("дельфин дышит лёгкими", state)
    after = _score(state, TRUTH, " дельфин дышит ")
    expect("359-провод: промах шагнул мусор вниз живым оборотом",
           after is not None and before is not None and after < before,
           "до {} после {}".format(before, after))
    expect("359-провод: мера честна промахом (tried>hits)",
           state.guess.tried() >= 1 and state.guess.hits() == 0,
           "tried {} hits {}".format(state.guess.tried(),
                                      state.guess.hits()))
    # ПОПАДАНИЕ позитивной учёбы не трогает: сравнение МИРОВ —
    # один и тот же сценарий с проводом и без (позитивная учёба
    # урока двигает счёты softmax-конкуренцией САМА: слово
    # «правда» — новые пары; негативный шаг обязан молчать
    # на попадании — разность миров честна, абсолют — нет)
    def _hit_scenario(with_wire: bool):
        world = AppState(ram=True)
        if not with_wire:
            world.guess.fail = None
        for _ in range(60):
            repl_turn("акула дышит жабрами", world)
        repl_turn("акула дышит чем", world)  # догадка «жабрами»
        before = _score(world, TRUTH, TAIL)
        steps = []
        spy = world.guess.fail

        def _spy(tail, words):
            steps.append((tail, list(words)))
            return spy(tail, words) if spy else 0

        world.guess.fail = _spy
        repl_turn("акула дышит жабрами правда", world)  # подтверждение
        after = _score(world, TRUTH, TAIL)
        world.guess.fail = spy
        return before, after, steps

    wired_before, wired_after, wired_steps = _hit_scenario(True)
    bare_before, bare_after, _ = _hit_scenario(False)
    expect("359-провод: попадание шага не даёт (провод молчит)",
           wired_steps == [], "шаги {}".format(wired_steps))
    expect("359-провод: попадание не наказывает правду",
           abs(wired_after - bare_after) < 1e-6,
           "с проводом {} без {}".format(wired_after, bare_after))
    # без провода — прежний мир: прямая сверка без модели не шагает
    bare = AppState(ram=True)
    bare.guess.fail = None
    bare.guess.note("акула дышит чем", ["жабрами"])
    bare.guess.check("акула дышит чем", "лёгкими")
    expect("359-провод: без провода приговор живёт мерой, шага нет",
           bare.guess.tried() == 1 and bare.guess.hits() == 0,
           "tried {} hits {}".format(bare.guess.tried(),
                                      bare.guess.hits()))


def clean() -> None:
    """Чистые слова: эхо знания/правды шаг не получает."""
    from agi.core import embedguess

    state = AppState(ram=True)
    # догадка-эхо старого знания: негатив не наказывает знание
    state.guess.note("море тёплое", ["море"])
    state.guess.check("море тёплое", "море синее", ready=None)
    # known_stems = корни «море» — эхо вычтено, свёрка промахом
    # была; слово «море» чистым не является — шага нет
    expect("359-чистота: эхо сверки не рождает шага",
           state.guess.tried() == 1, "tried {}".format(state.guess.tried()))
    # слово правды в догадке — не промах (наказывать правду — яд)
    state2 = AppState(ram=True)
    stepped = []
    wire = state2.guess.fail
    state2.guess.fail = lambda tail, words: stepped.extend(words) or 0
    state2.guess.note("кит дышит чем", ["лёгкими", "плёнками"])
    # правда приносит «лёгкими» — догадка попала
    state2.guess.check("кит дышит чем", "кит дышит лёгкими")
    expect("359-чистота: попадание шага не даёт",
           stepped == [], "шаги {}".format(stepped))
    # промах с чужим словом — шагают ВСЕ чистые слова промаха
    # («лёгкими» и «водой» обе не в правде «жабрами» — обе
    # опровергнуты, обе шагают вниз: негатив честен всему промаху)
    state2.guess.note("сом дышит чем", ["лёгкими", "водой"])
    state2.guess.check("сом дышит чем", "сом дышит жабрами")
    expect("359-чистота: промах шагает чистые слова",
           sorted(stepped) == ["водой", "лёгкими"],
           "шаги {}".format(sorted(stepped)))
    state2.guess.fail = wire
    # ключ с вопросной обвязкой — хвост срезается той же валютой
    state3 = AppState(ram=True)
    tails = []
    wire3 = state3.guess.fail
    state3.guess.fail = lambda tail, words: tails.append(tail) or 0
    state3.guess.note("щука дышит чем", ["пузырём"])
    state3.guess.check("щука дышит чем", "щука дышит жабрами")
    expect("359-чистота: хвост приговора — срез вопросной обвязки",
           tails == ["щука дышит"], "хвосты {}".format(tails))
    state3.guess.fail = wire3


def honest() -> None:
    """Честность: формат меры прежний, приговор не в файле."""
    from agi.core import embedguess, neurofail

    # формат файла меры НЕ расширен (приговор — поведение, не данные)
    import inspect

    source = inspect.getsource(embedguess.GuessModel._save)
    expect("359-честность: файл меры прежний (приговор не хранится)",
           "fail" not in source, "формат расширен")
    # потолок назван числом
    expect("359-честность: FAIL_CAP — число в коде",
           isinstance(neurofail.FAIL_CAP, int) and neurofail.FAIL_CAP >= 1,
           str(neurofail.FAIL_CAP))
    # негативная цепь: первый символ слова (жадная цепь не доказана)
    pair = neurofail.negative_chain("акула дышит", "жабрами")
    expect("359-честность: шаг — первый символ слова на хвосте",
           pair == (" акула дышит ", "ж"), str(pair))
    # эквивалент: прямой вызов unlearn — то же падение счёта
    state = AppState(ram=True)
    for _ in range(30):
        repl_turn("акула дышит жабрами", state)
    before = _score(state, TRUTH, TAIL)
    state.neurogen.unlearn(TAIL.strip(), TRUTH)
    after = _score(state, TRUTH, TAIL)
    expect("359-честность: делегат модели — тот же шаг",
           after is not None and before is not None and after < before,
           "до {} после {}".format(before, after))


def run_all() -> None:
    """Все проверки этапа 359 (окно контроля: --stage 359)."""
    unlearn()
    wire()
    clean()
    honest()


if __name__ == "__main__":
    run_all()
