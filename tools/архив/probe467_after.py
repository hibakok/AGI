#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАМЕР 467 (ПОСЛЕ кода) — НОЧНАЯ САМОПРАКТИКА: рост без спроса жив.

Лечение этапа 467: НОВЫЙ agi/core/forge_selfdrill.py (самодрил —
генератор вопросов из живого знания) + шов forge_night.practice
(смена самопрактики — после глубокого поиска молчаний и сеятеля).

СЦЕНЫ (та же валюта замера ДО — probe467_before.py):
- А (контроль): петля по живому спросу жива (побитово прежняя);
- Б (лечение): ночь сама растит из знания — темы без спроса
  монтируются самопарами (было КРАСНО: баннер None, 0 способностей);
- В (контроль): генератор существует и честен;
- Г (применение): свежий вопрос применяется выученным ночным
  умением — обычной речью, без форматов;
- Д (чистота): смонтированная тема не практикается; темы с живым
  кормом не дублируются; без знания практики нет;
- Е (перезапуск): самопары переживают перезапуск складом корма
  (запись на диске), монтаж — реестром forge.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state) -> None:
    """Живая память: определения и связи свежих героев яруса 467."""
    repl_turn("гридин это гриды", state)
    repl_turn("брусов это гриды", state)
    repl_turn("тавр это лунки", state)
    repl_turn("гридин летает быстро", state)
    repl_turn("брусов летает быстро", state)
    repl_turn("тавр летает медленно", state)


def scene_a() -> None:
    """Контроль: петля по живому спросу жива (463/465/466)."""
    state = _state()
    _teach(state)
    repl_turn("какие гриды из гридин брусов тавр", state)
    repl_turn("какие гриды из тавр гридин", state)
    mounted = "какие гриды из" in state.sandbox.subjects()
    print("СЦЕНА А: смонтирована «какие гриды из»: {}".format(mounted))
    print("  {} (петля по спросу жива)".format(
        "ЗЕЛЁНАЯ" if mounted else "КРАСНАЯ"))


def scene_b() -> None:
    """Лечение: ночь сама растит из знания без единого вопроса."""
    from agi.core import forge_night

    state = _state()
    _teach(state)  # знание живо; вопросов НЕ было
    banner = forge_night.practice(state)
    mounted = "какие гриды из" in state.sandbox.subjects()
    pairs = len(state.forgefeed.pairs_of("какие гриды из"))
    print("СЦЕНА Б: баннер ночи: {!r}".format(
        (banner or "")[:70] if banner else None))
    print("  смонтировано: {}; пар корма: {}".format(mounted, pairs))
    # Монтаж стирает свой предмет из корма (говорящий предмет не
    # несёт — правило 463-Б): мера жива, склад чист — валюта та же.
    ok = mounted and banner is not None
    print("  {} (ночь сама растит из знания)".format(
        "ЗЕЛЁНАЯ (рана излечена)" if ok else "КРАСНАЯ"))


def scene_c() -> None:
    """Контроль: генератор существует и честен (subjects/materials)."""
    from agi.core import forge_selfdrill

    state = _state()
    _teach(state)
    themes = forge_selfdrill.subjects(state)
    ok = any(theme == "какие гриды из" for theme, _kind in themes)
    print("СЦЕНА В: темы генератора: {}".format(
        [theme for theme, _k in themes]))
    print("  {} (генератор строит темы из живого знания)".format(
        "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))


def scene_d() -> None:
    """Применение: свежий вопрос — выученным ночным умением, речью."""
    from agi.core import forge_night

    state = _state()
    _teach(state)
    forge_night.practice(state)
    fresh = repl_turn("какие гриды из тавр брусов", state)
    first = fresh.splitlines()[0]
    print("СЦЕНА Г: ответ: {!r}".format(first[:90]))
    ok = "применён" in first and "брусов" in first
    print("  {} (выученное применяется без форматов)".format(
        "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))


def scene_e() -> None:
    """Чистота: смонтированное не практикается, корм не дублируется."""
    from agi.core import forge_selfdrill, forge_night

    state = _state()
    _teach(state)
    forge_night.practice(state)
    after = forge_selfdrill.subjects(state)
    ok_mounted = "какие гриды из" not in [t for t, _k in after]
    # Живой корм главнее: пара человека — ночь тему не трогает.
    state2 = _state()
    _teach(state2)
    repl_turn("какие гриды из гридин брусов тавр", state2)  # живой спрос
    themes2 = forge_selfdrill.subjects(state2)
    ok_feed = "какие гриды из" not in [t for t, _k in themes2]
    # Без знания практики нет.
    state3 = _state()
    ok_empty = not forge_selfdrill.subjects(state3)
    print("СЦЕНА Д: смонтированное пропущено: {}; корм не дублирован: "
          "{}; без знания тем: {}".format(ok_mounted, ok_feed, ok_empty))
    ok = ok_mounted and ok_feed and ok_empty
    print("  {} (чистота практики)".format(
        "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))


def scene_f() -> None:
    """Перезапуск: ночной монтаж переживает перезагрузку реестром."""
    import os

    from agi.core.state import AppState
    from checklib import isolated_data_dir

    folder = isolated_data_dir()
    old = os.environ.get("AGI_DATA")
    try:
        state = AppState()
        _teach(state)
        from agi.core import forge_night

        forge_night.practice(state)
        state2 = AppState()  # свежий запуск над той же папкой данных
        mounted = "какие гриды из" in state2.sandbox.subjects()
        print("СЦЕНА Е: после перезапуска смонтировано: {}".format(mounted))
        print("  {} (ночной монтаж переживает перезапуск)".format(
            "ЗЕЛЁНАЯ" if mounted else "КРАСНАЯ"))
    finally:
        if old is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = old
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def main() -> None:
    print("=== ЗАМЕР 467 (ПОСЛЕ кода): рост из знания жив без спроса ===")
    scene_a()
    scene_b()
    scene_c()
    scene_d()
    scene_e()
    scene_f()


if __name__ == "__main__":
    main()
