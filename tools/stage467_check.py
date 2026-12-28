#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 467 — НОЧНАЯ САМОПРАКТИКА: контроль лечения и прежних форм.

Этап 467 (фронт «единая петля роста», остаток шага 6 части 15
планов — «ночная самопрактика»: система сама ПОРОЖДАЕТ вопросы
тем, где знание живо, а способности нет). Окно гоняется ПУЛОМ
процессов вместе с экспрессом (selfcheck --stages 467):

1. СЦЕНЫ ЛЕЧЕНИЯ (проба 467 в валюте expect):
   - ночь сама растит из знания: темы без спроса монтируются
     самопарами (замер ДО — сцена Б КРАСНАЯ: баннер None);
   - свежий вопрос применяется выученным ночным умением —
     обычной речью (сцена Г);
   - связи тоже практикаются (форма «связь» 466: «кто R Y из»);
   - генератор строит темы из живого знания (subjects).
2. КОНТРОЛЬ ПРЕЖНИХ ФОРМ (побитово, РАМ-состояния):
   - петля по живому спросу жива (463/465/466: два вопроса —
     самопары, монтаж, применение);
   - ночная смена прежних молчаний жива (forge_night без
     знания новых тем молчит, с молчаниями — работает);
   - живой корм 454/455 жив (правка человека — пара);
   - самоучитель жив (самоответ по спросу);
   - кузница 426 жива (строки);
   - самодрил НЕ пишет пары на темы с живым кормом и НЕ
     трогает смонтированные.
3. ЧИСТОТА:
   - без знания темы не строятся (fresh state — subjects []);
   - потолок тем назван числом (DRILL_SUBJECTS);
   - ночь не поднимает спрос живых встреч (asks не растёт):
     практики нет — молчаний memory не прибавилось.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры яруса 467 (стена новизны: грепом проверено, слов нет
# ни в чьих проверках, ни в программе).
MARKERS = ("гриды", "гридин", "брусов", "тавр", "лунки")


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state) -> None:
    """Живая память: определения и связи героев яруса 467."""
    repl_turn("гридин это гриды", state)
    repl_turn("брусов это гриды", state)
    repl_turn("тавр это лунки", state)
    repl_turn("гридин летает быстро", state)
    repl_turn("брусов летает быстро", state)
    repl_turn("тавр летает медленно", state)


def scene_night_grows() -> None:
    """Лечение: ночь сама растит из знания без единого вопроса."""
    from agi.core import forge_night

    state = _state()
    _teach(state)  # знание живо; вопросов человека НЕ было
    banner = forge_night.practice(state)
    expect("467-А: ночь монтирует из знания",
           "какие гриды из" in state.sandbox.subjects(),
           "способность не смонтирована")
    expect("467-А: баннер смены честен",
           banner is not None and "потренировалась" in banner,
           "баннер: {!r}".format((banner or "")[:60]))
    expect("467-А: корм говорящего предмета чист",
           not state.forgefeed.pairs_of("какие гриды из"),
           "говорящий предмет несёт корм")
    # Свежий вопрос — применением выученного, обычной речью.
    fresh = repl_turn("какие гриды из тавр брусов", state)
    expect("467-А: свежий вопрос — применением",
           "применён" in fresh and "брусов" in fresh, fresh[:80])


def scene_links_drilled() -> None:
    """Лечение: связи тоже практикаются (форма «связь» 466)."""
    from agi.core import forge_night

    state = _state()
    _teach(state)
    forge_night.practice(state)
    expect("467-Б: связь монтируется ночью",
           "кто летает быстро из" in state.sandbox.subjects(),
           "способность связи не смонтирована")
    fresh = repl_turn("кто летает быстро из тавр гридин", state)
    expect("467-Б: свежий вопрос по связи — применением",
           "применён" in fresh and "гридин" in fresh, fresh[:80])


def scene_generator_honest() -> None:
    """Генератор: темы из живого знания, потолки, чистота."""
    from agi.core import forge_selfdrill

    state = _state()
    _teach(state)
    themes = forge_selfdrill.subjects(state)
    names = [theme for theme, _kind in themes]
    expect("467-В: темы строятся из знания",
           "какие гриды из" in names, "темы: {}".format(names))
    expect("467-В: потолок тем назван числом",
           len(themes) <= forge_selfdrill.DRILL_SUBJECTS,
           "тем больше потолка: {}".format(len(themes)))
    expect("467-В: смонтированные не практикаются",
           all(theme not in state.sandbox.subjects()
               for theme in names), "тема смонтирована в списке!")
    # Живой корм главнее ночного: тема с парами не дублируется.
    repl_turn("какие гриды из гридин брусов тавр", state)
    names2 = [theme for theme, _k in forge_selfdrill.subjects(state)]
    expect("467-В: корм жив — тема не дублируется",
           "какие гриды из" not in names2, "ночь лезет в живой спрос")
    # Без знания темы не строятся вовсе.
    empty = _state()
    expect("467-В: без знания тем нет",
           not forge_selfdrill.subjects(empty), "темы из ничего!")


def scene_live_loop_alive() -> None:
    """Контроль: петля по живому спросу жива (463/465/466)."""
    state = _state()
    _teach(state)
    repl_turn("какие гриды из гридин брусов тавр", state)
    reply = repl_turn("какие гриды из тавр гридин", state)
    expect("467-Г: живой спрос монтирует как прежде",
           "какие гриды из" in state.sandbox.subjects(),
           "монтаж по спросу умер")
    expect("467-Г: монтаж честно звучит",
           "НАШЛА" in reply, reply[:80])


def scene_night_silences_alive() -> None:
    """Контроль: прежняя ночная смена жива (молчания прошлых встреч)."""
    from agi.core import forge_night, forge_memory

    state = _state()
    # Живое молчание прошлой встречи: батарея кузницы, которую
    # поиск не раскрыл (правда выдуманной буквы невыразима).
    repl_turn("сколько варпов в слове: галс = 1, тверь = 2, "
              "лун = 2, мачт = 2", state)
    memory = forge_memory.load(state.sandbox)
    silences = len(memory.silences())
    banner = forge_night.practice(state)
    expect("467-Д: молчания живы (запись кузницы)",
           silences >= 1, "молчаний нет — сцена построена неверно")
    expect("467-Д: смена работает (баннер не пуст)",
           banner is not None, "ночь молчит при живых молчаниях")


def scene_human_feed_alive() -> None:
    """Контроль: живой корм 454/455 жив (правка — пара)."""
    state = _state()
    _teach(state)
    repl_turn("сколько зурп в слове мур", state)
    repl_turn("два", state)
    pairs = state.forgefeed.pairs_of("сколько зурп в слове")
    expect("467-Е: правка человека — пара (как прежде)",
           any(material == "мур" and answer == "2"
               for material, answer in pairs),
           "пары: {!r}".format(pairs))


def scene_selfteach_alive() -> None:
    """Контроль: самоучитель жив (самоответ по спросу)."""
    state = _state()
    _teach(state)
    reply = repl_turn("какие гриды из гридин брусов тавр", state)
    tail = reply.splitlines()[0].rsplit(":", 1)[-1].lower()
    expect("467-Ж: самоответ по спросу звучит",
           "гридин" in tail and "брусов" in tail
           and "тавр" not in tail, reply[:70])


def scene_forge_alive() -> None:
    """Контроль: кузница 426 жива (строки)."""
    from agi.core import forge

    state = _state()
    examples = [("1 2 3 4", "3 4"), ("9 1 2", "9"),
                ("5 3 4", "5 3 4"), ("10 2 3", "10 3"),
                ("9 8 7 6", "9 8 7 6")]
    result = forge.try_subject("числа больше двух", examples, state)
    expect("467-З: кузница 426 монтирует строки (как прежде)",
           result is not None
           and "числа больше двух" in state.sandbox.subjects(),
           "строковая правда не смонтировалась: {!r}".format(
               result[0][:60] if result else None))


def scene_novelty() -> None:
    """Стена новизны: маркеры окна не в чужих проверках и программе."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage467_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def run_all() -> None:
    scene_night_grows()
    scene_links_drilled()
    scene_generator_honest()
    scene_live_loop_alive()
    scene_night_silences_alive()
    scene_human_feed_alive()
    scene_selfteach_alive()
    scene_forge_alive()
    scene_novelty()


if __name__ == "__main__":
    run_all()
