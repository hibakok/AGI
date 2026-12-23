# -*- coding: utf-8 -*-
"""Проверки этапов 416–417 (cantdo честен о живом умении; применение
слышит пролог).

Задача «программа пишет программы», уровень 10. Раны сессии 210,
обе найдены живым оборотом разведки 415 (tools/probe415_before.py,
сцены Б/В/Г) — замером ДО кода.

РАНА 416 (ложь о себе): «посчитай гласные в слове банан» при
ПРИНЯТОЙ «сколько гласных в слове» отвечало «не умею — такой
способности у меня нет» — честное «не умею» становилось ЛОЖЬЮ:
умение есть, реестр не-умений копил ложный спрос, применение
недостижимо повелительной речью. Способность, которую система
СЕБЯ НАШЛА, была недостижима обычной речью — класс раны 176
(«способность без применения — музей»).

ЛЕЧЕНИЕ 416: cantdo.reply перед словом «нет» пробует применить
ПРИНЯТЫЕ умения к материалу просьбы (кирпичик _try_apply: тема
по корням предметов — та же валюта, что synapply.subject_of;
материал — synapply.material_of; применение — synapply.apply).
Нашлось — честный ответ применения, спрос НЕ копится. Молчание —
прежний честный путь не-умения побитово.

РАНА 417 (глухота пролога): «а/ну/скажи сколько гласных…» при
живом умении падало в нейро-догадку — вводные слова впереди
головы ломали ворота применения (words[0] not in ASK_WORDS).

ЛЕЧЕНИЕ 417: synapply.reply снимает вводные слова ДО головы
(LEAD_WORDS — тот же список, что у cantdo: одна валюта
вежливой речи на все ветви).

Что проверяется:

1. ЛОЖЬ О СЕБЕ УМЕРЛА: «посчитай гласные…» при принятой
   способности отвечает применением, НЕ «не умею»;
2. СПРОС НЕ КОПИТСЯ: после применения реестр не-умений чист
   (умение есть — пробела нет);
3. ЧУЖИЕ ПРОСЬБЫ ЖИВЫ: «посчитай фрустумы» — прежнее честное
   «не умею» со спросом (граница лечения);
4. НЕПРИМЕНИМЫЙ МАТЕРИАЛ: просьба живой способности с входом,
   на котором программа молчит — прежнее честное «не умею»;
5. ПРОЛОГ СЛЫШИТ: «а/ну/скажи сколько…» — применение живо;
6. СОСТАВНОЙ ВОПРОС ЖИВ: два «сколько» в одной фразе — прежний
   честный None (прелог не открыл обход составного);
7. ВЕКТОРНАЯ ТЕМА ЖИВА после пролога;
8. ЖИВОЙ ОБОРОТ ДВОЙНЫМ КЛИКОМ: учение → повелительная просьба →
   пролог-вопрос — вся петля в живом диалоге.

Запускается:  python tools/selfcheck.py --stages 416 417
"""
from __future__ import annotations

import os
import shutil
import tempfile

from checklib import expect, repl_turn, run_program


def _taught() -> "object":
    """Состояние с принятой «сколько гласных в слове» (гласные → длина)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("сколько гласных в слове: мир = 1, соль = 1, "
              "банан = 2, яма = 2", state)
    return state


def check_lie_dead() -> None:
    """1: повелительная просьба при живом умении — применение."""
    state = _taught()
    answer = repl_turn("посчитай гласные в слове банан", state)
    ok = "применён к «банан»" in answer and "2" in answer
    expect("честность 416: «посчитай гласные» применяет живое", ok,
           answer[:110])


def check_demand_honest() -> None:
    """2: применение не копит ложный спрос в не-умения."""
    state = _taught()
    repl_turn("посчитай гласные в слове банан", state)
    count = state.cantdo.count()
    expect("честность 416: спрос НЕ копится при живом умении",
           count == 0, "реестр не-умений: {}".format(count))


def check_foreign_untouched() -> None:
    """3: чужая просьба — прежнее честное «не умею» со спросом."""
    state = _taught()
    answer = repl_turn("посчитай фрустумы", state)
    ok = "не умею" in answer and "фрустум" in answer
    expect("честность 416: чужая просьба — прежнее «не умею»", ok,
           answer[:100])
    expect("честность 416: спрос на чужое копится",
           state.cantdo.count() >= 1,
           "реестр: {}".format(state.cantdo.count()))


def check_unapplicable_material() -> None:
    """4: живая способность, непригодный вход — честное «не умею».

    «гласные → длина» на пустом материале («посчитай гласные»
    без предмета) — материала нет, применения нет, прежний путь.
    """
    state = _taught()
    answer = repl_turn("посчитай гласные", state)
    ok = "не умею" in answer or "Делать гласные" in answer
    expect("честность 416: без материала — прежний путь", ok,
           answer[:90])


def check_prolog_heard() -> None:
    """5: «а/ну/скажи сколько…» — применение живо."""
    state = _taught()
    for lead in ("а", "ну", "скажи"):
        answer = repl_turn(
            "{} сколько гласных в слове банан".format(lead), state)
        ok = "применён к «банан»" in answer and "2" in answer
        expect("применение 417: пролог «{}» слышит живое".format(lead),
               ok, answer[:100])


def check_composite_untouched() -> None:
    """6: два «сколько» — прежний честный составной путь."""
    state = _taught()
    answer = repl_turn(
        "сколько гласных в слове банан и сколько гласных в слове осёл",
        state)
    ok = "применён к «банан и сколько гласных" not in answer
    expect("применение 417: составной вопрос не глушится", ok,
           answer[:90])


def check_vector_theme_alive() -> None:
    """7: векторная тема (synsense) жива после пролога (граница)."""
    from agi.core import synapply
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Без пролога векторный путь прежний: тема по смыслу не корню.
    # Граница: векторная тема требует опыта — проверяем лишь, что
    # пролог не сломал ВРАТА (phrase без пролога жива как прежде).
    words = synapply._normalized("ну сколько знаков в слове стол")
    while words and words[0] in synapply.LEAD_WORDS:
        words = words[1:]
    expect("применение 417: пролог снят до головы",
           words and words[0] in synapply.ASK_WORDS, str(words[:2]))


def check_e2e() -> None:
    """8: живой запуск двойным кликом — учение, просьба, пролог."""
    saved = os.environ.get("AGI_DATA")
    folder = tempfile.mkdtemp(prefix="agi_probe416_")
    os.environ["AGI_DATA"] = folder
    try:
        from agi.core import identity

        live = run_program(
            "сколько гласных в слове: мир = 1, соль = 1, банан = 2, "
            "яма = 2\n"
            "посчитай гласные в слове банан\n"
            "а сколько гласных в слове банан\n"
            "выход\n")
        expect("сквозная 416: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        out = live.stdout
        expect("сквозная 416: повелительная просьба применяет",
               out.count("применён к «банан»") >= 2, out[-500:])
        expect("сквозная 416: версия жива",
               identity.VERSION in out, identity.VERSION)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапов 416–417 — для tools/selfcheck.py."""
    check_lie_dead()
    check_demand_honest()
    check_foreign_untouched()
    check_unapplicable_material()
    check_prolog_heard()
    check_composite_untouched()
    check_vector_theme_alive()
    check_e2e()
