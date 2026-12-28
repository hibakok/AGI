#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 465 — ЧЛЕНЫ КЛАССА: контроль лечения и прежних форм.

Этап 465 (фронт «единая петля роста», шаг 2 части 15 планов —
«форма „члены класса“», обратная правда знания). Окно гоняется
ПУЛОМ процессов вместе с экспрессом (selfcheck --stages 465)
и содержит:

1. СЦЕНЫ ЛЕЧЕНИЯ (проба 465 в валюте expect):
   - обратный вопрос «кто X из …» — самоответ по знанию + пара
     в корм (рана Б пробы);
   - вторая самопара — монтаж кузницей без человека;
   - свежий материал — применением выученной способности
     (рана Г пробы: «кто» не была головой применения);
   - учитель молчит на смонтированной теме;
   - «кто X из …» и «какие X из …» — одна правда, разные головы
     (предметы разные, отбор один).
2. КОНТРОЛЬ ПРЕЖНИХ ФОРМ (побитово, РАМ-состояния):
   - прямая правда «какие X из …» жива (этап 463);
   - дверь применения 408 жива с прежними головами («какие»,
     «напиши»): «кто» её не ломает;
   - вопросы по связям «кто R Y» живы (relquestion): «кто»
     в применении не съедает их путь (хвост без «из» —
     не выбор, ветвь молчит);
   - кузница 426 и форма «знание» 462 живы;
   - живой корм 454/455 жив (правка человека — пара, как прежде);
   - экспресс-инвариант: свежая память без знания — theme
     молчит вовсе.
3. ЧИСТОТА:
   - самопара не пишется на смонтированную тему;
   - пустой отбор (класс жив, слов его класса в материале нет) —
     молчание, пара не пишется;
   - «кто»-вопрос БЕЗ «из» (не форма выбора) — ветвь молчит,
     прежний путь жив.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state) -> None:
    """Живая память: определения выдуманных героев."""
    repl_turn("сульм это мард", state)
    repl_turn("вэрн это мард", state)
    repl_turn("кель это пруф", state)


def scene_reverse_answer() -> None:
    """Лечение: обратный вопрос — самоответ + самопара (рана Б)."""
    state = _state()
    _teach(state)
    reply = repl_turn("кто мард из сульм вэрн кель", state)
    first = reply.splitlines()[0]
    tail = first.rsplit(":", 1)[-1].lower()
    expect("465-А: самоответ обратного вопроса звучит",
           "сульм" in tail and "вэрн" in tail
           and "кель" not in tail, first[:70])
    pairs = state.forgefeed.pairs_of("кто мард из")
    expect("465-А: самопара в корме",
           pairs == [("сульм вэрн кель", "сульм вэрн")],
           "пары: {!r}".format(pairs))
    expect("465-А: монтаж на одной паре молчит (мало)",
           "кто мард из" not in state.sandbox.subjects(),
           "смонтировано на одной паре — гейты обойдены!")


def scene_reverse_mount() -> None:
    """Лечение: обратная способность монтируется без человека."""
    state = _state()
    _teach(state)
    repl_turn("кто мард из сульм вэрн кель", state)
    reply = repl_turn("кто мард из кель сульм", state)
    expect("465-Б: монтаж САМА после двух самопар",
           "кто мард из" in state.sandbox.subjects(),
           "способность не смонтирована")
    expect("465-Б: текст монтажа дописан к обороту",
           "НАШЛА" in reply, reply[:90])
    # Применение на СВЕЖЕМ материале — выученной способностью.
    fresh = repl_turn("кто мард из кель вэрн сульм", state)
    expect("465-Б: свежий материал — применением",
           "применён" in fresh and "вэрн сульм" in fresh, fresh[:80])
    expect("465-Б: учитель молчит (ученик вырос)",
           "моего знания" not in fresh.lower(), fresh[:80])


def scene_two_heads() -> None:
    """Одна правда, две головы: предметы разные, отбор один."""
    state = _state()
    _teach(state)
    # Прямая голова (463) и обратная (465): разные предметы,
    # один и тот же отбор по классу — правда знания одна.
    straight = repl_turn("какие мард из сульм вэрн кель", state)
    reverse = repl_turn("кто мард из сульм вэрн кель", state)
    tail_s = straight.splitlines()[0].rsplit(":", 1)[-1].lower()
    tail_r = reverse.splitlines()[0].rsplit(":", 1)[-1].lower()
    expect("465-В: прямая голова — тот же отбор",
           "сульм вэрн" in tail_s, straight[:70])
    expect("465-В: обратная голова — тот же отбор",
           "сульм вэрн" in tail_r, reverse[:70])
    expect("465-В: предметы разные (темы отдельны)",
           state.forgefeed.pairs_of("какие мард из")
           and state.forgefeed.pairs_of("кто мард из"),
           "темы не разделились")


def scene_teacher_silent() -> None:
    """Учитель молчит на смонтированной теме (разбор темы)."""
    from agi.core import forge

    state = _state()
    _teach(state)
    examples = [("сульм вэрн кель", "сульм вэрн"),
                ("кель сульм", "сульм")]
    forge.try_subject("кто мард из", examples, state)
    expect("465-Г: тема смонтирована (подготовка)",
           "кто мард из" in state.sandbox.subjects(), "нет монтажа")
    from agi.core import forge_selfteach

    found = forge_selfteach.theme("кто мард из сульм вэрн кель", state)
    expect("465-Г: theme молчит на смонтированной теме",
           found is None, "разобрал смонтированную: {!r}".format(found))


def scene_dead_class() -> None:
    """Чистота: неживой класс и пустой отбор — молчание."""
    state = _state()
    _teach(state)
    reply = repl_turn("кто зурн из сульм вэрн", state)
    expect("465-Д: неживой класс — самоучитель молчит",
           "моего знания" not in reply.lower(), reply[:70])
    expect("465-Д: пары не пишутся",
           not state.forgefeed.pairs_of("кто зурн из"),
           "пара на выдуманном классе!")
    # Пустой отбор: класс жив, слов его класса в материале нет.
    reply2 = repl_turn("кто пруф из сульм вэрн", state)
    expect("465-Д: пустой отбор — честное молчание",
           "моего знания" not in reply2.lower(), reply2[:70])
    expect("465-Д: пустой отбор — пары нет",
           not state.forgefeed.pairs_of("кто пруф из"),
           "пара пустого отбора!")


def scene_no_from() -> None:
    """«кто»-вопрос без «из» — не форма выбора: прежний путь жив."""
    state = _state()
    _teach(state)
    reply = repl_turn("кто мард", state)
    expect("465-Е: без «из» — самоучитель молчит",
           "моего знания" not in reply.lower(), reply[:70])
    expect("465-Е: пары нет",
           not state.forgefeed.pairs_of("кто мард"),
           "пара без формы!")


def scene_straight_463() -> None:
    """Контроль: прямая правда 463 жива (побитово)."""
    state = _state()
    _teach(state)
    reply = repl_turn("какие мард из сульм вэрн кель", state)
    expect("465-Ж: «какие X из …» — самоответ как прежде",
           "сульм вэрн" in reply.lower(), reply[:70])
    pairs = state.forgefeed.pairs_of("какие мард из")
    expect("465-Ж: пары прямой правды пишутся",
           pairs == [("сульм вэрн кель", "сульм вэрн")],
           "пары: {!r}".format(pairs))


def scene_apply_door_408() -> None:
    """Контроль: дверь применения 408 жива с прежними головами."""
    state = _state()
    taught = repl_turn(
        "напиши первые буквы слов: мама мыла раму = ммр, дом ива = ди",
        state)
    expect("465-З: способность 408 смонтирована (подготовка)",
           "НАШЛА" in taught, taught[:60])
    answer = repl_turn("какие первые буквы слов в мама мыла раму", state)
    expect("465-З: «какие … в …» — применением",
           "применён" in answer and "ммр" in answer, answer[:80])


def scene_relquestion_alive() -> None:
    """Контроль: «кто R Y» без «из» — живой путь вопросов по связям."""
    state = _state()
    repl_turn("акула дышит жабрами", state)
    repl_turn("кот дышит лёгкими", state)
    reply = repl_turn("кто дышит жабрами", state)
    expect("465-И: «кто дышит жабрами» — связью (не применением)",
           "акула" in reply.lower() and "применён" not in reply.lower(),
           reply[:80])


def scene_forge_alive() -> None:
    """Контроль: кузница 426 и форма знания 462 живы."""
    from agi.core import forge, forge_knowledge

    state = _state()
    examples = [("1 2 3 4", "3 4"), ("9 1 2", "9"),
                ("5 3 4", "5 3 4"), ("10 2 3", "10 3"),
                ("9 8 7 6", "9 8 7 6")]
    result = forge.try_subject("числа больше двух", examples, state)
    expect("465-К: кузница 426 монтирует строки (как прежде)",
           result is not None
           and "числа больше двух" in state.sandbox.subjects(),
           "строковая правда не смонтировалась: {!r}".format(
               result[0][:60] if result else None))
    state2 = _state()
    _teach(state2)
    examples2 = [("сульм вэрн кель", "сульм вэрн"), ("кель сульм", "сульм")]
    found = forge_knowledge.find("кто мард из", examples2, state2)
    expect("465-К: форма знания 462 находит правду (тот же отбор)",
           found is not None and found[0] == "ок",
           "форма молчит: {!r}".format(found))


def scene_human_feed() -> None:
    """Контроль: живой корм 454/455 жив (правка человека — пара)."""
    state = _state()
    _teach(state)
    repl_turn("сколько зурп в слове мур", state)
    repl_turn("два", state)
    pairs = state.forgefeed.pairs_of("сколько зурп в слове")
    expect("465-Л: правка человека — пара (как прежде)",
           any(material == "мур" and answer == "2"
               for material, answer in pairs),
           "пары: {!r}".format(pairs))


def scene_fresh_memory() -> None:
    """Экспресс-инвариант: без знания самоучитель не существует."""
    from agi.core import forge_selfteach

    state = _state()  # свежая память: троек нет
    found = forge_selfteach.theme("кто мард из сульм вэрн кель", state)
    expect("465-М: свежая память — theme молчит (знания нет)",
           found is None, "разобрал без знания: {!r}".format(found))


def run_all() -> None:
    scene_reverse_answer()
    scene_reverse_mount()
    scene_two_heads()
    scene_teacher_silent()
    scene_dead_class()
    scene_no_from()
    scene_straight_463()
    scene_apply_door_408()
    scene_relquestion_alive()
    scene_forge_alive()
    scene_human_feed()
    scene_fresh_memory()


if __name__ == "__main__":
    run_all()
