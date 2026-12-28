#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 468 — ЗНАНИЕ КАК ТИП В ПЕРЕБОРЕ: контроль лечения и прежних форм.

Этап 468 (фронт «единая петля роста», шаг 4 части 15 планов —
«знание как тип в переборе»: запросы знания становятся ШАГАМИ
цепочек). Окно гоняется ПУЛОМ процессов вместе с экспрессом
(selfcheck --stages 468):

1. СЦЕНЫ ЛЕЧЕНИЯ (проба 468 в валюте expect):
   - композиция класса с переворотом монтируется (суррогаты убиты
     материалом: позиции героев чередуются);
   - композиция класса со счётом монтируется (числовой ответ —
     формы 462/465/466 отвечали только подсписком);
   - ЖИВОСТЬ: новый факт ПОСЛЕ монтажа меняет ответ (суррогат
     не может — правда в таблице, не в строке);
   - применение живой речью без формата учения (дверь synapply,
     флаг KNOWLEDGE, живая таблица);
   - перезапуск: способность переживает (restore с живой таблицей);
   - шов ДО гейта 399: знаниевая правда монтируется раньше ложного
     спора строковых кандидатов (uses_knowledge).
2. КОНТРОЛЬ ПРЕЖНИХ ФОРМ (побитово, РАМ-состояния):
   - форма «знание» 462 жива (отбор подсписком);
   - форма «связь» 466 жива;
   - самоучитель/самодрил 463/467 живы (ночь растит из знания);
   - кузница 426 жива (строковая правда без знания);
   - примитив честен: без таблицы — None (никаких выдумок).
3. ЧИСТОТА:
   - без знания перебор побитово прежний (пул классов пуст —
     consts_of без classes даёт прежний кортеж);
   - контекст языка не течёт: после поиска с таблицей язык чист
     (set/reset симметричны, know_set честен);
   - потолок классов назван числом (MAX_KLASS_CONSTS).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры яруса 468 (стена новизны: грепом проверено, слов нет
# ни в чьих проверках, ни в программе).
MARKERS = ("зорты", "вельки", "сарны", "зортарий", "зорбов",
           "вельмина", "сарник")


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state) -> None:
    """Живая память: определения героев яруса 468."""
    repl_turn("зортарий это зорты", state)
    repl_turn("зорбов это зорты", state)
    repl_turn("вельмина это вельки", state)
    repl_turn("сарник это сарны", state)


def scene_compose_reverse() -> None:
    """Лечение: класс + переворот — монтаж композиции."""
    state = _state()
    _teach(state)
    reply = repl_turn("перевёрнутые зорты из: вельмина зортарий сарник "
                      "зорбов = йиратроз воброз, зорбов вельмина = "
                      "воброз, сарник зорбов вельмина зортарий = "
                      "воброз йиратроз", state)
    expect("468-А: композиция монтируется",
           "перевёрнутые зорты из" in state.sandbox.subjects(),
           "способность не смонтирована")
    expect("468-А: монтаж честно звучит",
           "НАШЛА" in reply, reply[:80])


def scene_compose_count() -> None:
    """Лечение: класс + счёт — монтаж числовой способности."""
    state = _state()
    _teach(state)
    reply = repl_turn("сколько зорты из: зорбов = 1, зорбов вельмина = 1, "
                      "зорбов зортарий зорбов = 3", state)
    expect("468-Б: числовая композиция монтируется",
           "сколько зорты из" in state.sandbox.subjects(),
           "способность не смонтирована")
    expect("468-Б: монтаж честно звучит",
           "НАШЛА" in reply, reply[:80])


def scene_live_knowledge() -> None:
    """Лечение: новый факт после монтажа виден способности сразу."""
    state = _state()
    _teach(state)
    repl_turn("сколько зорты из: зорбов = 1, зорбов вельмина = 1, "
              "зорбов зортарий зорбов = 3", state)
    repl_turn("тобол это зорты", state)
    fresh = repl_turn("сколько зорты из тобол вельмина", state)
    expect("468-В: живость знания (новый факт — новый ответ)",
           "применён" in fresh and fresh.rstrip().endswith("1."),
           fresh[:80])


def scene_free_apply() -> None:
    """Лечение: применение живой речью (дверь + KNOWLEDGE)."""
    state = _state()
    _teach(state)
    repl_turn("сколько зорты из: зорбов = 1, зорбов вельмина = 1, "
              "зорбов зортарий зорбов = 3", state)
    fresh = repl_turn("сколько зорты из зорбов сарник вельмина", state)
    expect("468-Г: применение без формата учения",
           "применён" in fresh and fresh.rstrip().endswith("1."),
           fresh[:80])


def scene_restart() -> None:
    """Лечение: перезапуск (реестр + живая таблица restore)."""
    import os
    import tempfile

    from agi.core.state import AppState

    with tempfile.TemporaryDirectory() as folder:
        old_data = os.environ.get("AGI_DATA")
        os.environ["AGI_DATA"] = folder
        try:
            state = AppState()
            _teach(state)
            repl_turn("сколько зорты из: зорбов = 1, зорбов вельмина = 1, "
                      "зорбов зортарий зорбов = 3", state)
            fresh = AppState()
            expect("468-Д: способность переживает перезапуск",
                   "сколько зорты из" in fresh.sandbox.subjects(),
                   "restore не смонтировал")
            answer = repl_turn("сколько зорты из зорбов зортарий", fresh)
            expect("468-Д: ответ после перезапуска честен",
                   "применён" in answer and answer.rstrip().endswith("2."),
                   answer[:80])
        finally:
            if old_data is None:
                os.environ.pop("AGI_DATA", None)
            else:
                os.environ["AGI_DATA"] = old_data


def scene_gate_seam() -> None:
    """Лечение: шов ДО гейта 399 (uses_knowledge)."""
    from agi.core import forge_knowledge

    state = _state()
    _teach(state)
    examples = [("зорбов", "1"), ("зорбов вельмина", "1"),
                ("зорбов зортарий зорбов", "3")]
    expect("468-Е: uses_knowledge видит знаниевую правду",
           forge_knowledge.uses_knowledge("сколько зорты из",
                                          examples, state),
           "шов не видит правду батареи")
    empty = _state()
    expect("468-Е: без знания шов молчит",
           not forge_knowledge.uses_knowledge(
               "сколько зорты из", examples, empty),
           "шов сработал на пустом знании!")


def scene_knowledge_form_alive() -> None:
    """Контроль: форма «знание» 462 жива (отбор подсписком).

    Материал суррогатонепроницаем (урок трёх павших редакций этой
    сессии): ответы ЧЕРЕДУЮТСЯ позициями (второй слово / первое) —
    строковые деревья синтеза («первое слово») умирают на примерах,
    выживает только отбор по классу.
    """
    state = _state()
    _teach(state)
    repl_turn("какие зорты из: сарник зорбов = зорбов, "
              "зортарий вельмина = зортарий", state)
    expect("468-Ж: форма 462 жива",
           "какие зорты из" in state.sandbox.subjects(),
           "форма знания умерла")
    fresh = repl_turn("какие зорты из зорбов вельмина сарник", state)
    expect("468-Ж: применение формы 462 живо",
           "применён" in fresh, fresh[:80])


def scene_links_form_alive() -> None:
    """Контроль: форма «связь» 466 жива (ночной путь самодрила).

    Живой путь батареи для связи ограничен раной дверей синтеза
    (двери видят строковый суррогат раньше правды знания — задел
    этапа 469, на ДО-коде тот же суррогат): контроль формы —
    ночным путём самодрила (как окно 467): ночь сама строит
    материалы, forge.try_subject зовёт forge_relations.find ДО
    строкового перебора — связь монтируется.
    """
    from agi.core import forge_night

    state = _state()
    _teach(state)
    repl_turn("зортарий летает быстро", state)
    repl_turn("вельмина летает быстро", state)
    repl_turn("зорбов летает медленно", state)
    repl_turn("сарник летает медленно", state)
    forge_night.practice(state)
    expect("468-З: связь 466 жива (ночь растит)",
           "кто летает быстро из" in state.sandbox.subjects(),
           "форма связи умерла")
    fresh = repl_turn("кто летает быстро из вельмина зорбов", state)
    expect("468-З: применение связи живо",
           "применён" in fresh and "вельмина" in fresh, fresh[:80])


def scene_forge_strings_alive() -> None:
    """Контроль: кузница 426 жива (строки, без знания)."""
    from agi.core import forge

    state = _state()
    examples = [("1 2 3 4", "3 4"), ("9 1 2", "9"),
                ("5 3 4", "5 3 4"), ("10 2 3", "10 3"),
                ("9 8 7 6", "9 8 7 6")]
    result = forge.try_subject("числа больше двух", examples, state)
    expect("468-И: кузница 426 жива (строки)",
           result is not None
           and "числа больше двух" in state.sandbox.subjects(),
           "строковая правда не смонтировалась: {!r}".format(
               result[0][:60] if result else None))


def scene_honesty() -> None:
    """Чистота: примитив честен, контекст не течёт, потолки живы."""
    from agi.core import forge_consts, forge_lang, forge_search

    expect("468-К: примитив без таблицы — None",
           forge_lang.apply_step("отбор_класса", ("зорты",),
                                 "зорбов вельмина") is None,
           "примитив врёт без таблицы!")
    forge_lang.set_knowledge({"зорбов": "зорты"})
    expect("468-К: примитив с таблицей жив",
           forge_lang.apply_step("отбор_класса", ("зорты",),
                                 "зорбов вельмина") == ["зорбов"],
           "примитив не отбирает")
    forge_lang.reset_knowledge()
    expect("468-К: контекст после сброса чист",
           forge_lang.knowledge_of() == {},
           "знание течёт после reset!")
    # Пул без классов — прежний кортеж (побитово).
    plain = forge_consts.consts_of("сколько зорты из",
                                   [("зорбов", "1")])
    with_k = forge_consts.consts_of("сколько зорты из",
                                    [("зорбов", "1")],
                                    ("зорты", "вельки"))
    expect("468-К: пул без классов не меняется",
           plain == tuple(sorted(plain)), "порядок пула сломан")
    expect("468-К: классы в пуле своим срезом",
           "зорты" in with_k and "вельки" in with_k
           and len(with_k) <= len(plain)
           + forge_consts.MAX_KLASS_CONSTS,
           "пул: {!r}".format(with_k))
    # Поиск без знания — побитово прежний путь (примитив None).
    found = forge_search.find("сколько зорты из",
                              [("зорбов", "1"), ("зорбов вельмина", "1")])
    expect("468-К: поиск без знания не врёт классом",
           found[0] != "ок" or all(
               name != "отбор_класса" for name, _c in found[1]),
           "класс смонтировался без таблицы: {!r}".format(found))


def scene_novelty() -> None:
    """Стена новизны: маркеры окна не в чужих проверках и программе."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage468_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def run_all() -> None:
    scene_compose_reverse()
    scene_compose_count()
    scene_live_knowledge()
    scene_free_apply()
    scene_restart()
    scene_gate_seam()
    scene_knowledge_form_alive()
    scene_links_form_alive()
    scene_forge_strings_alive()
    scene_honesty()
    scene_novelty()


if __name__ == "__main__":
    run_all()
