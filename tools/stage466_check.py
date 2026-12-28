#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 466 — СВЯЗЬ: контроль лечения и прежних форм.

Этап 466 (фронт «единая петля роста», шаг 3 части 15 планов —
«программы над глагольными связями», форма языка «связь»).
Окно гоняется ПУЛОМ процессов вместе с экспрессом (selfcheck
--stages 466) и содержит:

1. СЦЕНЫ ЛЕЧЕНИЯ (проба 466 в валюте expect):
   - самоответ по связи («кто дышит жабрами из …») + пара в корм;
   - вторая самопара — монтаж кузницей без человека (форма «связь»);
   - свежий материал — применением выученной способности;
   - учитель молчит на смонтированной теме;
   - «из»-гейт врождённой ветви: вопрос со связкой уходит
     самоучителю (None у relquestion, ответ — знанием).
2. КОНТРОЛЬ ПРЕЖНИХ ФОРМ (побитово, РАМ-состояния):
   - врождённая правда связей жива: «кто дышит жабрами» БЕЗ «из»
     — relquestion как прежде (перечисление субъектов);
   - форма «знание» 462 жива (классы, прямой и обратный вход);
   - самоучитель 463/465 жив (классы обеих голов);
   - кузница 426 жива (строки);
   - живой корм 454/455 жив (правка человека — пара);
   - сериализация формы «связь»: to_json/from_json — туда и обратно.
3. ЧИСТОТА:
   - самопара не пишется на смонтированную тему;
   - пустой отбор (связь жива, слов её связи в материале нет) —
     молчание, пара не пишется;
   - неживая связь (не в таблице) — молчание, пара не пишется;
   - форма «связь» ищется ПОСЛЕ «знания»: классы главнее связей.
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
    """Живая память: связи-глаголы (двое с жабрами — ответы разные)."""
    repl_turn("акула дышит жабрами", state)
    repl_turn("кит дышит жабрами", state)
    repl_turn("кот дышит лёгкими", state)


def scene_selfanswer() -> None:
    """Лечение: самоответ по связи + самопара (рана Б пробы 466)."""
    state = _state()
    _teach(state)
    reply = repl_turn("кто дышит жабрами из кот акула", state)
    first = reply.splitlines()[0]
    tail = first.rsplit(":", 1)[-1].lower()
    expect("466-А: самоответ по связи звучит",
           "акула" in tail and "кот" not in tail, first[:70])
    pairs = state.forgefeed.pairs_of("кто дышит жабрами из")
    expect("466-А: самопара в корме",
           pairs == [("кот акула", "акула")],
           "пары: {!r}".format(pairs))
    expect("466-А: монтаж на одной паре молчит (мало)",
           "кто дышит жабрами из" not in state.sandbox.subjects(),
           "смонтировано на одной паре — гейты обойдены!")


def scene_selfmount() -> None:
    """Лечение: обратная способность по связи монтируется без человека."""
    state = _state()
    _teach(state)
    repl_turn("кто дышит жабрами из кот акула", state)
    reply = repl_turn("кто дышит жабрами из кот кит", state)
    expect("466-Б: монтаж САМА после двух самопар",
           "кто дышит жабрами из" in state.sandbox.subjects(),
           "способность не смонтирована")
    expect("466-Б: текст монтажа дописан к обороту",
           "НАШЛА" in reply, reply[:90])
    expect("466-Б: монтаж чист склад корма",
           not state.forgefeed.pairs_of("кто дышит жабрами из"),
           "говорящий предмет несёт корм")
    # Применение на СВЕЖЕМ материале — выученной способностью.
    fresh = repl_turn("кто дышит жабрами из кот кит акула", state)
    expect("466-Б: свежий материал — применением",
           "применён" in fresh and "кит акула" in fresh, fresh[:80])
    expect("466-Б: учитель молчит (ученик вырос)",
           "моего знания" not in fresh.lower(), fresh[:80])


def scene_from_gate() -> None:
    """«из»-гейт врождённой ветви: вопрос со связкой уходит учителю."""
    from agi.core import relquestion

    state = _state()
    _teach(state)
    found = relquestion.question_reply(
        "кто дышит жабрами из кот акула", state)
    expect("466-В: relquestion молчит на «из»-вопросе",
           found is None, "перехватил: {!r}".format(
               found[0][:60] if found else None))
    # Без «из» — врождённая правда как прежде.
    answer = relquestion.question_reply("кто дышит жабрами", state)
    expect("466-В: relquestion жив без «из»",
           answer is not None and "акула" in answer[0],
           "прежде: {!r}".format(
               answer[0][:60] if answer else None))


def scene_teacher_silent() -> None:
    """Учитель молчит на смонтированной теме (разбор link_theme)."""
    from agi.core import forge

    state = _state()
    _teach(state)
    examples = [("кот акула", "акула"), ("кот кит", "кит")]
    forge.try_subject("кто дышит жабрами из", examples, state)
    expect("466-Г: тема смонтирована (подготовка)",
           "кто дышит жабрами из" in state.sandbox.subjects(),
           "нет монтажа")
    from agi.core import forge_selfteach

    found = forge_selfteach.link_theme(
        "кто дышит жабрами из кот акула", state)
    expect("466-Г: link_theme молчит на смонтированной теме",
           found is None, "разобрал смонтированную: {!r}".format(found))


def scene_find_and_serialization() -> None:
    """Форма «связь»: поиск по примерам + сериализация туда-обратно."""
    from agi.core import forge_relations

    state = _state()
    _teach(state)
    examples = [("кот акула", "акула"), ("кот кит", "кит")]
    found = forge_relations.find("кто дышит жабрами из", examples, state)
    expect("466-Д: форма находит правду связей",
           found is not None and found[0] == "ок"
           and found[1] == ("связь", ("дышит", "жабрами")),
           "форма молчит: {!r}".format(found))
    program = found[1]
    expect("466-Д: имя формы для человека",
           forge_relations.name(program) == "связь: дышит жабрами",
           forge_relations.name(program))
    data = forge_relations.to_json(program)
    back = forge_relations.from_json(data)
    expect("466-Д: сериализация туда-обратно",
           back == program, "{!r} -> {!r}".format(data, back))
    expect("466-Д: битая запись — честный None",
           forge_relations.from_json(["связь"]) is None,
           "битая форма прошла!")
    # Приоритет: классы главнее связей — «знание» ищется ПЕРВЫМ.
    state2 = _state()
    _teach(state2)
    repl_turn("парда это свирн", state2)  # классы живы и со связями
    examples_class = [("парда волк", "парда"), ("волк парда", "волк")]
    found_class = forge_relations.find("какие свирн из", examples_class,
                                       state2)
    expect("466-Д: классовая правда не монтируется формой «связь»",
           found_class is None, "форма связей съела классы: {!r}".format(
               found_class))


def scene_dead_link() -> None:
    """Чистота: неживая связь и пустой отбор — молчание."""
    state = _state()
    _teach(state)
    reply = repl_turn("кто летает высоко из кот акула", state)
    expect("466-Е: неживая связь — самоучитель молчит",
           "моего знания" not in reply.lower(), reply[:70])
    expect("466-Е: пары не пишутся",
           not state.forgefeed.pairs_of("кто летает высоко из"),
           "пара на выдуманной связи!")
    # Пустой отбор: связь жива, слов её связи в материале нет.
    reply2 = repl_turn("кто дышит лёгкими из акула кит", state)
    expect("466-Е: пустой отбор — честное молчание",
           "моего знания" not in reply2.lower(), reply2[:70])
    expect("466-Е: пустой отбор — пары нет",
           not state.forgefeed.pairs_of("кто дышит лёгкими из"),
           "пара пустого отбора!")


def scene_straight_forms_alive() -> None:
    """Контроль: формы 462/463/465 живы (побитово)."""
    state = _state()
    repl_turn("парда это свирн", state)
    repl_turn("волк это свирн", state)
    repl_turn("лис это мурк", state)
    reply = repl_turn("какие свирн из парда волк лис", state)
    expect("466-Ж: «какие X из …» — самоответ как прежде",
           "парда волк" in reply.lower(), reply[:70])
    reply2 = repl_turn("кто свирн из парда волк лис", state)
    tail = reply2.splitlines()[0].rsplit(":", 1)[-1].lower()
    expect("466-Ж: «кто X из …» — самоответ как прежде",
           "парда волк" in tail, reply2[:70])


def scene_relation_question_alive() -> None:
    """Контроль: врождённый «кто R Y» (без «из») жив."""
    state = _state()
    _teach(state)
    reply = repl_turn("кто дышит жабрами", state)
    expect("466-З: «кто дышит жабрами» — врождённой ветвью",
           "акула" in reply.lower() and "кит" in reply.lower(),
           reply[:80])


def scene_forge_alive() -> None:
    """Контроль: кузница 426 жива (строки)."""
    from agi.core import forge

    state = _state()
    examples = [("1 2 3 4", "3 4"), ("9 1 2", "9"),
                ("5 3 4", "5 3 4"), ("10 2 3", "10 3"),
                ("9 8 7 6", "9 8 7 6")]
    result = forge.try_subject("числа больше двух", examples, state)
    expect("466-И: кузница 426 монтирует строки (как прежде)",
           result is not None
           and "числа больше двух" in state.sandbox.subjects(),
           "строковая правда не смонтировалась: {!r}".format(
               result[0][:60] if result else None))


def scene_human_feed() -> None:
    """Контроль: живой корм 454/455 жив (правка человека — пара)."""
    state = _state()
    _teach(state)
    repl_turn("сколько зурп в слове мур", state)
    repl_turn("два", state)
    pairs = state.forgefeed.pairs_of("сколько зурп в слове")
    expect("466-К: правка человека — пара (как прежде)",
           any(material == "мур" and answer == "2"
               for material, answer in pairs),
           "пары: {!r}".format(pairs))


def scene_fresh_memory() -> None:
    """Экспресс-инвариант: без связей форма не существует."""
    from agi.core import forge_selfteach

    state = _state()  # свежая память: связей нет
    found = forge_selfteach.link_theme(
        "кто дышит жабрами из кот акула", state)
    expect("466-Л: свежая память — link_theme молчит (связей нет)",
           found is None, "разобрал без связей: {!r}".format(found))


def run_all() -> None:
    scene_selfanswer()
    scene_selfmount()
    scene_from_gate()
    scene_teacher_silent()
    scene_find_and_serialization()
    scene_dead_link()
    scene_straight_forms_alive()
    scene_relation_question_alive()
    scene_forge_alive()
    scene_human_feed()
    scene_fresh_memory()


if __name__ == "__main__":
    run_all()
