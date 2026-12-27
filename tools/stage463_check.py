#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 463 — САМОУЧИТЕЛЬ: контроль лечения и прежних форм.

Этап 463 (фронт «единая петля роста», шаг 6 части 15 планов).
Окно гоняется ПУЛОМ процессов вместе с экспрессом (selfcheck
--stages 463) и содержит:

1. СЦЕНЫ ЛЕЧЕНИЯ (проба 463 в валюте expect):
   - самоответ по знанию («какие глим из …») + пара в корм;
   - вторая самопара — монтаж кузницей без человека;
   - свежий материал — применением выученной способности;
   - неживой класс — честное молчание (пары нет);
   - учитель молчит на смонтированной теме (применение, не знание).
2. КОНТРОЛЬ ПРЕЖНИХ ФОРМ (побитово, РАМ-состояния):
   - дверь применения 408 жива («какие первые буквы слов в …» —
     применением, самоучитель не перехватывает: нет «из», тема
     не смонтирована, класс не жив);
   - кузница 426 жива (батарея чисел монтируется как прежде);
   - форма «знание» 462 жива (монтаж из пар, данных вызовом
     try_subject — без самоучителя);
   - живой корм 454/455 жив (правка человека — пара, как прежде);
   - экспресс-инвариант: свежая память без знания — самоучитель
     молчит вовсе (знания нет — пар нет — поведения нет).
3. ЧИСТОТА:
   - самопара не пишется на смонтированную тему;
   - пустой отбор (класс жив, слов его класса в материале нет) —
     молчание, пара не пишется;
   - самопары не создают спроса не-умений (тема — способность
     кузницы, не пробел врождённого).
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
    repl_turn("касс это глим", state)
    repl_turn("морн это зорб", state)
    repl_turn("сульд это глим", state)
    repl_turn("фавн это зорб", state)


def scene_selfanswer() -> None:
    """Лечение: самоответ + самопара (рана Б пробы 463)."""
    state = _state()
    _teach(state)
    reply = repl_turn("какие глим из касс морн сульд", state)
    pairs = state.forgefeed.pairs_of("какие глим из")
    expect("463-А: самоответ по знанию звучит",
           "касс сульд" in reply, reply[:70])
    expect("463-А: самопара в корме",
           pairs == [("касс морн сульд", "касс сульд")],
           "пары: {!r}".format(pairs))
    expect("463-А: попытка кузницы на одной паре молчит (мало)",
           "какие глим из" not in state.sandbox.subjects(),
           "смонтировано на одной паре — гейты обойдены!")


def scene_selfmount() -> None:
    """Лечение: монтаж без человека (рана В пробы 463)."""
    state = _state()
    _teach(state)
    repl_turn("какие глим из касс морн сульд", state)
    reply = repl_turn("какие глим из сульд морн", state)
    expect("463-Б: монтаж САМА после двух самопар",
           "какие глим из" in state.sandbox.subjects(),
           "способность не смонтирована")
    expect("463-Б: текст монтажа дописан к обороту",
           "НАШЛА" in reply, reply[:90])
    expect("463-Б: монтаж чист склад корма",
           not state.forgefeed.pairs_of("какие глим из"),
           "говорящий предмет несёт корм")
    # Применение на СВЕЖЕМ материале — выученной способностью.
    fresh = repl_turn("какие глим из сульд фавн касс", state)
    expect("463-Б: свежий материал — применением",
           "применён" in fresh and "сульд касс" in fresh, fresh[:80])
    # Учитель молчит на смонтированной теме: самоответа «Из моего
    # знания» больше нет — отвечает ученик (дверь применения).
    expect("463-Б: учитель молчит (ученик вырос)",
           "моего знания" not in fresh.lower(), fresh[:80])


def scene_teacher_silent() -> None:
    """Учитель молчит на смонтированной теме без применения."""
    from agi.core import forge

    state = _state()
    _teach(state)
    # Монтаж напрямую петлёй кузницы (без самоучителя): проверка
    # границы theme — смонтированная тема не разбирается вовсе.
    examples = [("касс морн сульд", "касс сульд"),
                ("сульд морн", "сульд")]
    forge.try_subject("какие глим из", examples, state)
    expect("463-В: тема смонтирована (подготовка)",
           "какие глим из" in state.sandbox.subjects(), "нет монтажа")
    from agi.core import forge_selfteach

    found = forge_selfteach.theme("какие глим из касс морн сульд", state)
    expect("463-В: theme молчит на смонтированной теме",
           found is None, "разобрал смонтированную: {!r}".format(found))


def scene_dead_class() -> None:
    """Чистота: неживой класс и пустой отбор — молчание."""
    state = _state()
    _teach(state)
    reply = repl_turn("какие зурн из касс морн", state)
    expect("463-Г: неживой класс — самоучитель молчит",
           "моего знания" not in reply.lower(), reply[:70])
    expect("463-Г: пары не пишутся",
           not state.forgefeed.pairs_of("какие зурн из"),
           "пара на выдуманном классе!")
    # Пустой отбор: класс жив, слов его класса в материале нет.
    reply2 = repl_turn("какие зорб из касс сульд", state)
    expect("463-Г: пустой отбор — честное молчание",
           "моего знания" not in reply2.lower(), reply2[:70])
    expect("463-Г: пустой отбор — пары нет",
           not state.forgefeed.pairs_of("какие зорб из"),
           "пара пустого отбора!")


def scene_apply_door() -> None:
    """Контроль: дверь применения 408 жива (побитово)."""
    state = _state()
    taught = repl_turn(
        "напиши первые буквы слов: мама мыла раму = ммр, дом ива = ди",
        state)
    expect("463-Д: способность 408 смонтирована (подготовка)",
           "НАШЛА" in taught, taught[:60])
    answer = repl_turn("какие первые буквы слов в мама мыла раму", state)
    expect("463-Д: «какие … в …» — применением (не самоучителем)",
           "применён" in answer and "ммр" in answer, answer[:80])


def scene_forge_alive() -> None:
    """Контроль: кузница 426 и форма знания 462 живы."""
    from agi.core import forge, forge_knowledge

    state = _state()
    # Батарея 426 в честной форме (та же, что окно 426: разведённый
    # материал убивает строки-двойники, held-out держит свежесть).
    examples = [("1 2 3 4", "3 4"), ("9 1 2", "9"),
                ("5 3 4", "5 3 4"), ("10 2 3", "10 3"),
                ("9 8 7 6", "9 8 7 6")]
    result = forge.try_subject("числа больше двух", examples, state)
    expect("463-Е: кузница 426 монтирует строки (как прежде)",
           result is not None
           and "числа больше двух" in state.sandbox.subjects(),
           "строковая правда не смонтировалась: {!r}".format(
               result[0][:60] if result else None))
    # Форма «знание» 462 напрямую (без самоучителя).
    state2 = _state()
    _teach(state2)
    examples2 = [("касс морн сульд", "касс сульд"), ("сульд морн", "сульд")]
    found = forge_knowledge.find("какие глим из", examples2, state2)
    expect("463-Е: форма знания 462 находится поиском (как прежде)",
           found is not None and found[0] == "ок",
           "форма молчит: {!r}".format(found))


def scene_human_feed() -> None:
    """Контроль: живой корм 454/455 жив (правка человека — пара)."""
    state = _state()
    _teach(state)
    # Вопрос-вычисление умирает без ответа — ждущий вопрос; правка
    # человека — пара (прежний путь, самоучитель его не трогает:
    # нет классовой формы).
    repl_turn("сколько зурп в слове мур", state)
    repl_turn("два", state)
    pairs = state.forgefeed.pairs_of("сколько зурп в слове")
    expect("463-Ж: правка человека — пара (как прежде)",
           any(material == "мур" and answer == "2"
               for material, answer in pairs),
           "пары: {!r}".format(pairs))


def scene_fresh_memory() -> None:
    """Экспресс-инвариант: без знания самоучитель не существует."""
    from agi.core import forge_selfteach

    state = _state()  # свежая память: троек нет
    found = forge_selfteach.theme("какие глим из касс морн сульд", state)
    expect("463-З: свежая память — theme молчит (знания нет)",
           found is None, "разобрал без знания: {!r}".format(found))
    reply = forge_selfteach.reply("какие глим из касс морн сульд", state)
    expect("463-З: свежая память — reply молчит",
           reply is None, "ответил без знания: {!r}".format(reply))


def run_all() -> None:
    """Все сцены окна (валюта реестра окон — stages.run_stage_checks)."""
    print("=== ОКНО 463: самоучитель (петля роста без человека) ===")
    scene_selfanswer()
    scene_selfmount()
    scene_teacher_silent()
    scene_dead_class()
    scene_apply_door()
    scene_forge_alive()
    scene_human_feed()
    scene_fresh_memory()
    print("Окно этапа 463: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
