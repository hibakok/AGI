#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 450 (порождение длинной речи: рассказ из разговора).

КОРНЕВАЯ ЛОГИКА ЭТАПА (акт критического анализа сессии 244 —
Наработки/СЕССИЯ_244/РАЗМЫШЛЕНИЯ_АКТ1/2.md): все ветви мышления
отвечали ОДНОЙ строкой, а повествование не задерживалось в памяти
вовсе (живой замер ДО кода: из 8 фраз истории в память попадала
ОДНА — определение «мару это девочка»; «котёнок подрос» умирал
по всем дорогам: тройка требует «это», связь — 3+ слов и пары,
действие — непустой хвост, свойство — признак в конце; просьба
«расскажи историю про мару» получала МЕТА-РАЗБОР фразы —
разговор О своих знаниях вместо повествования). Лечение — ДВА
кирпичика: agi/core/storylisten.py (слух эпизодов — последняя
дорога выслушивания: фраза-событие о герое, который уже в
разговоре, пишется целиком видом «из разговора») и agi/core/
storytell.py (ветвь «рассказ»: сборка связного рассказа из
услышанного — тройки, эпизоды, действия, кандидаты связей;
прямые цитаты, ничего не выдумывается). Проба ДО кода — tools/
probe450_before.py (2 КРАСНЫХ + зелёный гейт честности).

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449, не снимки
чужих состояний):

1. ГЛАВНОЕ: рассказ жив ЖИВЫМ ОБОРОТОМ — после 8 реплик истории
   «расскажи историю про мару» отвечает связным рассказом
   (3+ факта истории, БЕЗ мета-разбора о своих знаниях).
2. ПЕРЕНОС ГЕРОЯ: «расскажи, что ты знаешь про котёнка» — рассказ
   о втором герое (эпизоды «котёнок подрос» живы, падеж просьбы
   честен префиксным корнем same_hero).
3. ГЕЙТ ЧЕСТНОСТИ: незнакомец («расскажи историю про зинбуля»)
   — НЕ выдумка: рассказ не звучит (молчание ветви, прежние
   дороги честно зовут научить).
4. СЛУХ ЭПИЗОДОВ: фраза-событие пишется в память («котёнок
   подрос» => ключ-фраза, значение-хвост); НЕ пишется: вопрос,
   просьба, незнакомец-без-упоминания, повтор, кандидат-дубль
   действия; свидетель двухродный (знание ИЛИ упоминание —
   курица-яйцо первого упоминания закрыта).
5. РАЗБОР: episode_sides («котёнок подрос» -> герой+хвост;
   «море синее» -> None — свойство чужой дорогой; «мару это
   девочка» -> None — тройка) и story_request (обороты истории
   знают «про/о» и «что ты знаешь»; «что ты знаешь про X» без
   «расскажи» — НЕ наш оборот: сводка жива).
6. ИЗОЛЯЦИЯ + ДЕТЕРМИНИРОВАННОСТЬ: своё ОЗУ-состояние и своя
   временная папка AGI_DATA (после прогона убирается, чужое
   значение возвращается); два прогона — один итог дословно.
7. ПОТОЛКИ: модули этапа не перерастают 500 строк методики.

Запускается:  python tools/selfcheck.py --stages 450
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Слова-маркеры окна (не из экзамена и не из чужих проверок).
MARKERS = ("расскажи историю про", "историю про")

# История пробы (та же, что в probe450_before.py — прецедент
# замороженных батарей: один материал с пробой этапа).
STORY = [
    "мару это девочка",
    "мару гуляла в лесу",
    "мару нашла котёнка",
    "котёнок был маленький",
    "мару принесла котёнка домой",
    "мама удивилась",
    "котёнок подрос",
    "котёнок стал любимцем семьи",
]

# Маркеры МЕТА-разбора (критерий пробы 450: рассказ НЕ содержит
# разговоров О своих знаниях — «я знаю», «нейро-модель», «догадка»).
META_WORDS = ("я знаю", "не знаю", "нейро-модель", "догадка",
              "встречаемость", "вывод, не факт")


def _fresh_state():
    """Своё ОЗУ-состояние (изоляция проверок, прецедент 448)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach_story(state) -> None:
    """Выучить историю живым оборотом (те же 8 реплик пробы)."""
    for phrase in STORY:
        repl_turn(phrase, state)


def _is_meta(reply: str) -> bool:
    """Ответ — мета-разбор, не рассказ (валюта пробы 450)."""
    low = reply.lower()
    return any(word in low for word in META_WORDS)


def check_markers_new() -> None:
    """Сцена 0: маркеры окна живут в своей зоне батарей (правило 449)."""
    from tools import exam_facts

    # ЭТАП 451 (перегон за фактом, прецедент 424): «расскажи историю
    # про» — ГРАММАТИКА ветви рассказа (единственный оборот просьбы),
    # а не материал окна 450. ЭТАП 452: сиблинг stage452_check той
    # же семьи (вопросы порядка той же ветвью): его сцена разбора
    # честно проверяет, что просьба истории — НЕ вопрос порядка,
    # и для этого обязана содержать оборот. Легитимные сиблинги
    # добавлены в зону стены: утечки нет, есть общая грамматика.
    hits = exam_facts.marker_leaks(
        MARKERS,
        skip=("stage450_check.py", "stage451_check.py", "stage452_check.py"))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))


def check_listen() -> None:
    """Сцена 1: слух эпизодов — запись и гейты."""
    from agi.core import storylisten

    state = _fresh_state()
    _teach_story(state)
    pairs = storylisten.episodes("котёнок", state)
    tails = {key: tail for tail, key in pairs}
    expect("слух: эпизод героя жив в памяти",
           tails.get("котёнок подрос") == "подрос",
           str(sorted(tails))[:120])
    expect("слух: эпизод со связкой жив",
           "котёнок был маленький" in tails,
           str(sorted(tails))[:120])
    # Разбор: чужие дороги не тронуты
    expect("разбор: свойство — не эпизод",
           storylisten.episode_sides("море синее") is None)
    expect("разбор: тройка — не эпизод",
           storylisten.episode_sides("мару это девочка") is None)
    expect("разбор: вопрос — не эпизод",
           storylisten.episode_sides("котёнок подрос?") is None)
    expect("разбор: просьба — не эпизод",
           storylisten.episode_sides("расскажи про котёнка") is None)
    expect("разбор: событие разобрано",
           storylisten.episode_sides("котёнок подрос")
           == ("котёнок", "подрос"))
    # Гейты записи: незнакомец без упоминания — не пишется
    fresh = _fresh_state()
    silent = storylisten.heard("зинбуль подрос", fresh)
    expect("гейт: незнакомец — молчание", silent is None)
    expect("гейт: незнакомец не записан",
           fresh.memory.get_fact("зинбуль подрос") is None)
    # Упоминание открывает героя (курица-яйцо закрыта)
    from agi.core import relationlisten

    mention_state = _fresh_state()
    relationlisten.heard("мару нашла котёнка", mention_state)
    opened = storylisten.heard("котёнок подрос", mention_state)
    expect("гейт: упоминание открывает героя",
           opened is not None
           and mention_state.memory.get_fact("котёнок подрос")
           == "подрос")
    # Повтор не перезаписывает
    again = storylisten.heard("котёнок подрос", mention_state)
    expect("гейт: повтор — молчание записи", again is None)


def check_story_request() -> None:
    """Сцена 2: разбор просьбы истории — один источник правды."""
    from agi.core import storytell

    expect("разбор: историю про",
           storytell.story_request("расскажи историю про мару")
           == "мару")
    expect("разбор: историю о",
           storytell.story_request("расскажи историю о мару")
           == "мару")
    expect("разбор: что ты знаешь про",
           storytell.story_request("расскажи что ты знаешь про котёнка")
           == "котёнка")
    expect("разбор: сводка без расскажи — НЕ наш оборот",
           storytell.story_request("что ты знаешь про котёнка") is None)
    expect("разбор: чужая фраза — None",
           storytell.story_request("что такое москва") is None)


def check_live_story() -> None:
    """Сцена 3: рассказ живым оборотом + детерминированность."""
    saved = os.environ.get("AGI_DATA")
    folder = None
    try:
        folder = os.path.join(os.environ.get("AGI_DATA", "/tmp"),
                              "_stage450_live")
        os.environ["AGI_DATA"] = folder

        def _run() -> str:
            state = _fresh_state()
            _teach_story(state)
            return " ".join(str(repl_turn("расскажи историю про мару",
                                          state)).split())

        first = _run()
        second = _run()
        low = first.lower()
        facts = sum(word in low for word in
                    ("мару", "девочка", "гуляла", "нашла", "принесла"))
        expect("живой оборот: рассказ собран (4+ факта)",
               facts >= 4, "фактов: {}".format(facts))
        expect("живой оборот: без мета-разбора",
               not _is_meta(low), first[:160])
        expect("живой оборот: пометка честности",
               "рассказ из разговора" in low, first[:160])
        expect("детерминированность: два прогона — один итог",
               first == second)
        # Перенос героя (падеж просьбы честен корню)
        state = _fresh_state()
        _teach_story(state)
        moved = " ".join(str(repl_turn(
            "расскажи, что ты знаешь про котёнка", state)).split())
        expect("перенос героя: рассказ о котёнке собран",
               ("подрос" in moved.lower()
                and "маленький" in moved.lower()
                and not _is_meta(moved.lower())),
               moved[:160])
        # Гейт честности: незнакомец — не выдумка
        stranger = " ".join(str(repl_turn(
            "расскажи историю про зинбуля", state)).split())
        expect("гейт честности: незнакомец — без выдумки",
               "любимцем" not in stranger.lower()
               and "гуляла" not in stranger.lower(),
               stranger[:160])
        # Одно событие — не история (ветвь молчит, живёт дорога факта)
        single = _fresh_state()
        repl_turn("мару это девочка", single)
        one_fact = " ".join(str(repl_turn(
            "расскажи историю про мару", single)).split())
        expect("гейт полноты: один факт — не рассказ",
               "рассказ из разговора" not in one_fact.lower(),
               one_fact[:160])
    finally:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved


def check_line_caps() -> None:
    """Сцена 4: потолки строк методики (модули не перерастают)."""
    core = Path(__file__).resolve().parent.parent / "agi" / "core"
    for name, cap in (("storylisten.py", 500), ("storytell.py", 500)):
        path = core / name
        lines = path.read_text(encoding="utf-8").splitlines()
        expect("потолок: {} <= {} строк".format(name, cap),
               len(lines) <= cap, "сейчас {}".format(len(lines)))
    own = Path(__file__).resolve().read_text(encoding="utf-8")
    own_lines = own.splitlines()
    expect("потолок: окно этапа <= 500 строк",
           len(own_lines) <= 500, "сейчас {}".format(len(own_lines)))


def run_all() -> None:
    """Окно этапа 450: все сцены одним прогоном."""
    check_markers_new()
    check_listen()
    check_story_request()
    check_live_story()
    check_line_caps()
    print("Окно этапа 450: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
