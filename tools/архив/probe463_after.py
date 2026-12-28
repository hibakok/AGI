#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАМЕР 463 (ПОСЛЕ кода) — САМОУЧИТЕЛЬ: СИСТЕМА САМА ДАЁТ ПАРЫ КУЗНИЦЕ.

Те же сцены, что в probe463_before.py (валюта замера — дословные
ответы repl_turn; маркеры — выдуманные герои, чисты грепом ДО).

СЦЕНА А (контроль знания, ЗЕЛЁНАЯ ДО и ПОСЛЕ): учим 4 определения;
«что такое касс» отвечает фактом «глим».
СЦЕНА Б (рана ДО: вопрос умирал без пар): та же память; вопрос
«какие глим из касс морн сульд» — ПОСЛЕ: самоответ по знанию
(«касс сульд») + ПАРА в корм; способность ещё не смонтирована
(одна пара), но материал учения копится.
СЦЕНА В (рана ДО: пары мог дать только человек): второй вопрос
той же темы с другим материалом — вторая самопара; минимум
примеров достигнут — кузница монтирует способность САМА, без
человека; текст монтажа дописан к обороту.
СЦЕНА Г (дверь применения, была ЗЕЛЁНАЯ): свежий материал «какие
глим из сульд фавн касс» — выученная способность отвечает
применением («сульд касс»), учитель молчит (тема смонтирована).
СЦЕНА Д (контроль чистоты, ЗЕЛЁНАЯ ДО и ПОСЛЕ): вопрос с НЕЖИВЫМ
классом («какие зурн из касс морн») — самоучитель молчит (нет
знания — нет пары, не выдумка); прежний путь жив.
СЦЕНА Е (перезапуск): самопары и монтаж переживают рестарт —
склад корма и реестр кузницы долгосрочные (проверка файловой
валюты: data/forge_feed.json + data/forge.json).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import isolated_data_dir, repl_turn  # noqa: E402


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state) -> None:
    """Живая память: определения выдуманных героев."""
    repl_turn("касс это глим", state)
    repl_turn("морн это зорб", state)
    repl_turn("сульд это глим", state)
    repl_turn("фавн это зорб", state)


def _ok(name: str, ok: bool, note: str) -> None:
    print("  {} {}".format("ЗЕЛЁНАЯ" if ok else "КРАСНАЯ", name))
    if not ok:
        print("    ! {}".format(note))


def scene_a() -> None:
    """Контроль: знание живо и читается ветвью фактов."""
    state = _state()
    _teach(state)
    reply = repl_turn("что такое касс", state)
    print("СЦЕНА А: ответ: {!r}".format(reply.splitlines()[0][:90]))
    _ok("знание живо: касс = глим", "глим" in reply.lower(), reply[:90])


def scene_b() -> None:
    """Лечение раны Б: самоответ + пара в корм."""
    state = _state()
    _teach(state)
    reply = repl_turn("какие глим из касс морн сульд", state)
    pairs = state.forgefeed.pairs_of("какие глим из")
    print("СЦЕНА Б: ответ: {!r}".format(reply.splitlines()[0][:90]))
    print("  пар корма: {}".format(len(pairs)))
    first = reply.splitlines()[0].lower()
    # Правда — в хвосте после «класса „глим“»:» (материал вопроса
    # обязан звучать в самом вопросе — урок 252 о строгости пробы).
    tail = first.rsplit("класса", 1)[-1]
    ok = ("касс" in tail and "сульд" in tail and "морн" not in tail
          and pairs and pairs[0] == ("касс морн сульд", "касс сульд"))
    _ok("самоответ по знанию + пара в корм", ok,
        "пары: {!r}".format(pairs))


def scene_c() -> None:
    """Лечение раны В: вторая самопара — монтаж без человека."""
    state = _state()
    _teach(state)
    repl_turn("какие глим из касс морн сульд", state)
    reply = repl_turn("какие глим из сульд морн", state)
    mounted = "какие глим из" in state.sandbox.subjects()
    pairs = state.forgefeed.pairs_of("какие глим из")
    print("СЦЕНА В: ответ: {!r}".format(reply[:110]))
    print("  смонтировано: {}; пар корма: {}".format(mounted, len(pairs)))
    # Монтаж честно чистит склад (говорящий предмет корма не несёт —
    # валюта forge_feed.clear): пары жили ДО монтажа, сверяется монтаж
    # и его текст, а не пустой после очистки склад.
    ok = mounted and "НАШЛА" in reply
    _ok("минимум пар — кузница смонтировала сама (без человека)", ok,
        "смонтировано: {}, ответ: {!r}".format(mounted, reply[:80]))
    _ok("монтаж чист корм (говорящий предмет)", not pairs,
        "склад после монтажа: {!r}".format(pairs))


def scene_d() -> None:
    """Дверь применения: свежий материал — выученная способность."""
    state = _state()
    _teach(state)
    repl_turn("какие глим из касс морн сульд", state)
    repl_turn("какие глим из сульд морн", state)
    reply = repl_turn("какие глим из сульд фавн касс", state)
    first = reply.splitlines()[0]
    print("СЦЕНА Г: ответ: {!r}".format(first[:110]))
    tail = first.rsplit(":", 1)[-1].lower()
    ok = ("применён" in first.lower()
          and "сульд" in tail and "касс" in tail and "фавн" not in tail)
    _ok("свежий материал — применением способности", ok, first[:110])


def scene_e() -> None:
    """Контроль чистоты: неживой класс — молчание, пар нет."""
    state = _state()
    _teach(state)
    reply = repl_turn("какие зурн из касс морн", state)
    pairs = state.forgefeed.pairs_of("какие зурн из")
    print("СЦЕНА Д: ответ: {!r}".format(reply.splitlines()[0][:90]))
    print("  пар корма: {}".format(len(pairs)))
    ok = "моего знания" not in reply.lower() and not pairs
    _ok("неживой класс — честное молчание (не выдумка)", ok,
        "ответ: {!r}; пары: {!r}".format(reply[:80], pairs))


def scene_f() -> None:
    """Перезапуск: самопары и монтаж переживают рестарт."""
    import os

    folder = isolated_data_dir()
    try:
        os.environ["AGI_DATA"] = folder
        # Перезагружаем пути под новую папку (импорт уже был — чистим).
        import importlib

        from agi.system import paths

        importlib.reload(paths)
        from agi.core.state import AppState

        state = AppState()
        _teach(state)
        repl_turn("какие глим из касс морн сульд", state)
        repl_turn("какие глим из сульд морн", state)
        mounted_before = "какие глим из" in state.sandbox.subjects()
        # Рестарт: новое состояние на той же папке данных.
        state2 = AppState()
        mounted_after = "какие глим из" in state2.sandbox.subjects()
        print("СЦЕНА Е: монтаж до рестарта: {}; после: {}".format(
            mounted_before, mounted_after))
        _ok("монтаж и корм переживают рестарт", mounted_after,
            "после рестарта способности нет")
    finally:
        import shutil

        shutil.rmtree(folder, ignore_errors=True)
        os.environ.pop("AGI_DATA", None)


def main() -> None:
    print("=== ЗАМЕР 463 (ПОСЛЕ кода): самоучитель — петля без человека ===")
    scene_a()
    scene_b()
    scene_c()
    scene_d()
    scene_e()
    scene_f()


if __name__ == "__main__":
    main()
