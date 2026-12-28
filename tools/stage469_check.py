#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 469 — ПРИОРИТЕТ ЗНАНИЯ В ДВЕРЯХ И ЖИВОЙ ОТПЕЧАТОК: контроль
лечения и прежних дорог.

Этап 469 (фронт «единая петля роста», задел 468 — остаток шага 4
части 15 планов). Окно гоняется ПУЛОМ процессов вместе с экспрессом
(selfcheck --stages 469):

1. СЦЕНЫ ЛЕЧЕНИЯ (проба 469 в валюте expect):
   - ДВЕРИ: суррогатопроницаемая батарея при живых связях
     монтирует ФОРМУ «связь» (не строковый суррогат «первое
     слово»); свежий вопрос отвечает правдой;
   - ПАМЯТЬ: суррогатонепроницаемая батарея честно молчит без
     знания, после роста знания ТА ЖЕ батарея монтирует форму
     (молчание просыпается — отпечаток несёт знание);
   - ЖИВОСТЬ: новый факт ПОСЛЕ монтажа сразу виден способности;
   - ПЕРЕЗАПУСК: форма переживает рестарт и отвечает правдой.
2. ГРАНИЦЫ ЧЕСТНОСТИ ШВА:
   - чисто строчная батарея при живом знании — двери как были
     (знание не касалось батареи — перехвата нет);
   - БЕЗ знания суррогатопроницаемая батарея — двери как были
     (побитово прежний путь пустого знания);
   - спор форм («пара»: две связи воспроизводят) — НЕ перехват:
     правда не доказана, двери монтируют строку как раньше.
3. ЕДИНИЦЫ:
   - declares_knowledge без знания — False (прямой вызов);
   - отпечаток меняется от факта (учить = будить молчания) и
     стабилен без изменений;
   - кузница строк жива (сосед 426).
4. НОВИЗНА: маркеры окна не в чужих проверках и программе.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры яруса 469 (стена новизны: грепом проверено ДО прогона;
# первые кандидаты героев заняты чужими окнами и морфологией —
# отвергнуты целиком, их имена здесь не звучат).
MARKERS = ("авлос", "уклос", "норла", "полда", "чадло",
           "мьурк", "лавес", "гронд", "пыльца", "тирма")

# Предмет ран (один на сцены дверей — «из»-голова связи).
SUBJECT = "кто летает быстро из"


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state) -> None:
    """Живая память: факты связей яруса 469."""
    repl_turn("авлос летает быстро", state)
    repl_turn("уклос летает быстро", state)
    repl_turn("норла летает медленно", state)
    repl_turn("полда летает медленно", state)
    repl_turn("чадло летает медленно", state)


def _kind(state, subject: str) -> str:
    """Что смонтировано: «связь» / «строка» / «нет» / «иное»."""
    if subject not in set(state.sandbox.subjects()):
        return "нет"
    module = state.sandbox.mounted_module(subject)
    steps = getattr(module, "STEPS", None)
    if isinstance(steps, list) and steps and steps[0] == "связь":
        return "связь"
    if getattr(module, "PROGRAM", None) is not None:
        return "строка"
    return "иное"


def _permeable(state) -> str:
    """Суррогатопроницаемая батарея: ответы — первые слова И слова
    связи (строковая правда «первое слово» проходит примеры)."""
    return repl_turn("кто летает быстро из: авлос норла = авлос, "
                     "уклос чадло = уклос, авлос полда = авлос", state)


def scene_doors() -> None:
    """Лечение раны-1: форма связи раньше суррогата дверей."""
    state = _state()
    _teach(state)
    answer = _permeable(state)
    expect("469-А: смонтирована форма «связь» (не суррогат)",
           _kind(state, SUBJECT) == "связь",
           "смонтировано: {} (ответ: {!r})".format(
               _kind(state, SUBJECT), answer[:70]))
    fresh = repl_turn("кто летает быстро из норла авлос", state)
    expect("469-А: свежий вопрос отвечает правдой (авлос)",
           fresh.rstrip(".").endswith("авлос"), fresh[:90])


def scene_silence_wakes() -> None:
    """Лечение раны-2: рост знания будит спящее молчание."""
    state = _state()
    battery = ("кто летает быстро из: норла авлос чадло = авлос, "
               "уклос норла полда = уклос, норла уклос чадло = уклос")
    first = repl_turn(battery, state)
    expect("469-Б: без знания — честное «не нашлось»",
           "ни одна не воспроизводит" in first, first[:80])
    _teach(state)
    second = repl_turn(battery, state)
    expect("469-Б: после роста знания — форма «связь»",
           _kind(state, SUBJECT) == "связь",
           "смонтировано: {} (ответ: {!r})".format(
               _kind(state, SUBJECT), second[:70]))


def scene_pure_string() -> None:
    """Граница: чисто строчная батарея — двери как были."""
    state = _state()
    _teach(state)
    answer = repl_turn("первое слово из: мьурк лавес = мьурк, "
                       "гронд пыльца = гронд", state)
    expect("469-В: чистая строка монтируется дверями",
           _kind(state, "первое слово из") == "строка",
           "смонтировано: {} (ответ: {!r})".format(
               _kind(state, "первое слово из"), answer[:70]))


def scene_no_knowledge_bits() -> None:
    """Граница: без знания суррогатопроницаемая батарея — двери
    как были (побитово прежний путь пустого знания)."""
    state = _state()
    answer = _permeable(state)
    expect("469-Г: без знания — строковый монтаж дверей",
           _kind(state, SUBJECT) == "строка",
           "смонтировано: {} (ответ: {!r})".format(
               _kind(state, SUBJECT), answer[:70]))


def scene_pair_no_intercept() -> None:
    """Граница: спор форм («пара») — НЕ перехват.

    Две связи («летает» и «парит») обе воспроизводят батарею:
    правда не доказана, шов молчит — двери монтируют строковую
    правду «первое слово» как раньше.
    """
    state = _state()
    repl_turn("авлос летает быстро", state)
    repl_turn("уклос летает быстро", state)
    repl_turn("авлос парит быстро", state)
    repl_turn("уклос парит быстро", state)
    answer = _permeable(state)
    expect("469-Д: спор связей — не перехват, дверь монтирует",
           _kind(state, SUBJECT) == "строка",
           "смонтировано: {} (ответ: {!r})".format(
               _kind(state, SUBJECT), answer[:70]))


def scene_live_table() -> None:
    """Живость: новый факт после монтажа сразу виден способности."""
    state = _state()
    _teach(state)
    _permeable(state)
    repl_turn("тирма летает быстро", state)
    answer = repl_turn("кто летает быстро из тирма норла", state)
    expect("469-Е: свежий факт жив в смонтированной форме",
           answer.rstrip(".").endswith("тирма"), answer[:90])


def scene_restart() -> None:
    """Перезапуск: форма переживает рестарт и отвечает правдой."""
    import os
    import tempfile

    from agi.core.state import AppState

    with tempfile.TemporaryDirectory() as folder:
        old_data = os.environ.get("AGI_DATA")
        os.environ["AGI_DATA"] = folder
        try:
            state = AppState()
            _teach(state)
            _permeable(state)
            fresh = AppState()
            expect("469-Ж: форма переживает перезапуск",
                   SUBJECT in set(fresh.sandbox.subjects()))
            answer = repl_turn("кто летает быстро из норла авлос",
                               fresh)
            expect("469-Ж: ответ после перезапуска — правда",
                   answer.rstrip(".").endswith("авлос"), answer[:90])
        finally:
            if old_data is None:
                os.environ.pop("AGI_DATA", None)
            else:
                os.environ["AGI_DATA"] = old_data


def scene_relearn_replaces() -> None:
    """Каскад (разведка tools/explore470_relearn.py): смонтированный
    ДО роста знания суррогат замещается формой «связь» на первой же
    противоречащей батарее — шов 469 + relearned=True (лечен скрытый
    баг: format-строка forge_text.relearn_text валила реплику)."""
    state = _state()
    repl_turn("кто летает быстро из: авлос норла = авлос, "
              "уклос чадло = уклос, авлос полда = авлос", state)
    expect("469-каскад: до знания — строковый суррогат",
           _kind(state, SUBJECT) == "строка",
           "смонтировано: {}".format(_kind(state, SUBJECT)))
    _teach(state)
    answer = repl_turn("кто летает быстро из: норла авлос = авлос, "
                       "чадло уклос = уклос", state)
    expect("469-каскад: противоречие замещает суррогат формой",
           _kind(state, SUBJECT) == "связь",
           "смонтировано: {} (ответ: {!r})".format(
               _kind(state, SUBJECT), answer[:70]))
    expect("469-каскад: ответ переучивания честен (не краш)",
           "не воспроизводила новые примеры" in answer, answer[:80])
    fresh = repl_turn("кто летает быстро из норла авлос", state)
    expect("469-каскад: свежий вопрос — правда формы",
           fresh.rstrip(".").endswith("авлос"), fresh[:90])


def scene_units() -> None:
    """Единицы: шов без знания молчит; отпечаток несёт знание."""
    from agi.core import forge_declare, forge_grow

    state = _state()
    examples = [("норла авлос", "авлос"), ("уклос чадло", "уклос")]
    expect("469-И: declares_knowledge без знания — False",
           not forge_declare.declares_knowledge(SUBJECT, examples,
                                                state),
           "шов сработал на пустом знании!")
    before = forge_grow.fingerprint(state.sandbox, state)
    expect("469-И: отпечаток с пустым знанием 4-местный",
           len(before) == 4, "отпечаток: {!r}".format(before))
    _teach(state)
    after = forge_grow.fingerprint(state.sandbox, state)
    expect("469-И: факт меняет отпечаток (молчания просыпаются)",
           before != after,
           "отпечаток не чувствует знание: {!r}".format(after))
    again = forge_grow.fingerprint(state.sandbox, state)
    expect("469-И: без изменений отпечаток стабилен",
           after == again, "отпечаток дрожит: {!r} {!r}".format(
               after, again))


def scene_forge_strings_alive() -> None:
    """Контроль: кузница 426 жива (строки, без знания)."""
    from agi.core import forge

    state = _state()
    examples = [("1 2 3 4", "3 4"), ("9 1 2", "9"),
                ("5 3 4", "5 3 4"), ("10 2 3", "10 3"),
                ("9 8 7 6", "9 8 7 6")]
    result = forge.try_subject("числа больше двух", examples, state)
    expect("469-К: кузница 426 жива (строки)",
           result is not None
           and "числа больше двух" in state.sandbox.subjects(),
           "строковая правда не смонтировалась: {!r}".format(
               result[0][:60] if result else None))


def scene_novelty() -> None:
    """Стена новизны: маркеры окна не в чужих проверках и программе."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage469_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def run_all() -> None:
    scene_doors()
    scene_silence_wakes()
    scene_pure_string()
    scene_no_knowledge_bits()
    scene_pair_no_intercept()
    scene_live_table()
    scene_restart()
    scene_relearn_replaces()
    scene_units()
    scene_forge_strings_alive()
    scene_novelty()


if __name__ == "__main__":
    run_all()
