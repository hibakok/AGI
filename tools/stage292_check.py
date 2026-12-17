# -*- coding: utf-8 -*-
"""Проверки этапа 292 (0.283.0): СКЛЕЙКА ГОЛОСА ЧИСЕЛ.

Честный остаток планов этапа 291 (столп «Поглощение без заминок»,
уровень 10; живая проба ДО кода — tools/probe292_before.py, сцены
А–Б): карточка голоса умела ДВИГАТЬ позицию склейкой (_glued,
этап 291), но форму чанка не хранила — apply возвращал слова
ПО ОДНОМУ, и версия ветви «0.282.0» звучала поглощением «0 282 0»
(точки-разделители терялись; даты и время рассыпались так же).

Все проверки — живым оборотом (repl_turn) и карточками: этап
меняет ПОВЕДЕНИЕ голоса, а не только кирпичики.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import expect, repl_turn  # noqa: E402


def _fresh():
    from agi.core.state import AppState
    return AppState(ram=True)


def check_hear_glues() -> None:
    """1: карточка хранит склейки — форма живого чанка."""
    from agi.core import twinvoice

    card = twinvoice.hear("Я — Агни 0.282.0, универсальный",
                          ["агни", "0", "282", "0", "универсальный"])
    expect("292-карточка: склейка версии записана",
           card.get("glues", {}).get("1") == "0.282.0,",
           str(card.get("glues")))
    expect("292-карточка: знак запятой при последнем слове склейки",
           card["signs"].get("3") == {"sign": ",", "word": "0"},
           str(card["signs"]))
    # Дата без знака — тоже склейка
    card2 = twinvoice.hear("Сегодня 16.12.2026 день",
                           ["сегодня", "16", "12", "2026", "день"])
    expect("292-карточка: дата без знака — склейка жива",
           card2.get("glues", {}).get("1") == "16.12.2026",
           str(card2.get("glues")))
    # carries_signs: карточка только со склейками — не пустой голос
    expect("292-карточка: склейки — тоже голос (carries_signs)",
           twinvoice.carries_signs(card2), str(card2))


def check_apply_glues() -> None:
    """2: apply восстанавливает чанк одним куском."""
    from agi.core import twinvoice

    card = {"signs": {"3": {"sign": ",", "word": "0"}},
            "breaks": [], "glues": {"1": "0.282.0,"}}
    text = twinvoice.apply(card, ["агни", "0", "282", "0",
                                  "универсальный"])
    expect("292-применение: версия восстановлена с точками",
           text == "агни 0.282.0, универсальный", repr(text))
    # Время с двоеточиями — двойное двоеточие внутри чанка
    card2 = {"signs": {}, "breaks": [],
             "glues": {"0": "16:05:49"}}
    text2 = twinvoice.apply(card2, ["16", "05", "49"])
    expect("292-применение: время восстановлено с двоеточиями",
           text2 == "16:05:49", repr(text2))
    # Честность: чужие слова склейкой не склеиваются
    card3 = {"signs": {}, "breaks": [],
             "glues": {"0": "0.282.0"}}
    text3 = twinvoice.apply(card3, ["мурена", "живёт", "в море"])
    expect("292-применение: чужие слова НЕ склеиваются",
           text3 == "мурена живёт в море", repr(text3))
    # Короткий проход: склейка за пределами срезается
    card4 = {"signs": {}, "breaks": [],
             "glues": {"5": "0.282.0"}}
    text4 = twinvoice.apply(card4, ["агни", "0", "282"])
    expect("292-применение: склейка за пределами прохода срезана",
           text4 == "агни 0 282", repr(text4))


def check_live_version() -> None:
    """3: СЦЕНА А — поглощённый «кто» несёт версию с точками."""
    state = _fresh()
    for _ in range(13):
        repl_turn("кто", state)
    reply = repl_turn("кто", state)
    expect("292-живой: 14-я «кто» — поглощение",
           state.last_reason.startswith("поглощение порождением"),
           state.last_reason[:50])
    from agi.core import identity

    expect("292-живой: версия звучит с точками (как identity)",
           identity.VERSION in reply, repr(reply[:60]))
    # Контроль этапа 291 жив: запятые, скобка, строки
    expect("292-живой: голос этапа 291 жив (запятая и скобка)",
           "," in reply and "агни)" not in reply and "agi)" in reply,
           repr(reply[:60]))


def check_persistence() -> None:
    """4: склейки переживают перезапуск файлом склада."""
    import json
    import os
    import tempfile

    from agi.core import identity, twinvoice
    from agi.core.state import AppState

    folder = tempfile.mkdtemp(prefix="agi_stage292_")
    try:
        os.environ["AGI_DATA"] = folder
        state = AppState()
        for _ in range(13):
            repl_turn("кто", state)
        # Карточка в ОЗУ несёт склейку версии
        voice = state.twin.voice("команда «кто»")
        expect("292-перезапуск: карточка в ОЗУ несёт склейку",
               any(identity.VERSION in chunk
                   for chunk in voice.get("glues", {}).values()),
               str(voice.get("glues")))
        # Читаем файл: glues сохранены
        raw = json.load(open(os.path.join(folder, "twin.json"),
                             encoding="utf-8"))
        saved = (raw.get("voices", {}).get("команда «кто»", {})
                 .get("glues", {}))
        expect("292-перезапуск: файл склада несёт склейки",
               any(identity.VERSION in chunk for chunk in saved.values()),
               str(saved))
        # Новый склад из файла: голос читается со склейками
        state2 = AppState()
        voice2 = state2.twin.voice("команда «кто»")
        expect("292-перезапуск: новый склад читает склейки",
               any(identity.VERSION in chunk
                   for chunk in voice2.get("glues", {}).values()),
               str(voice2.get("glues")))
    finally:
        del os.environ["AGI_DATA"]
        import shutil
        shutil.rmtree(folder, ignore_errors=True)


def check_form_honesty() -> None:
    """5: прежние границы голоса живы (этапы 289/291 + 296)."""
    from agi.core import twinvoice

    # ЭТАП 296 (ЗНАК ПО КОРНЮ, намеренное обновление контракта,
    # прецедент 263->264): «мурену» карточки и «мурене» прохода —
    # одна корзина корня (морфология поглощения этапа 286), знак
    # звучит; чужой корень по-прежнему молчит.
    card = {"signs": {"2": {"sign": ":", "word": "мурену"}},
            "breaks": [3]}
    text = twinvoice.apply(card, ["всё", "знаю", "мурене", "факты"])
    expect("292-граница: знак той же корзины корня звучит (296)",
           text == "всё знаю мурене:\nфакты", repr(text))
    # Чужой корень — знак молчит (навешивания нет)
    foreign = {"signs": {"2": {"sign": ":", "word": "осётра"}},
               "breaks": [3]}
    out = twinvoice.apply(foreign, ["всё", "знаю", "мурене", "факты"])
    expect("292-граница: чужой корень знака не несёт",
           out == "всё знаю мурене\nфакты", repr(out))
    # Пустая карточка — сухой ответ
    empty = {"signs": {}, "breaks": []}
    expect("292-граница: пустая карточка — сухой ответ",
           twinvoice.apply(empty, ["здравствуй", "агни"])
           == "здравствуй агни",
           repr(twinvoice.apply(empty, ["здравствуй", "агни"])))


def check_control() -> None:
    """6: контроль — «правила» и приветствие живы."""
    state = _fresh()
    for _ in range(13):
        repl_turn("правила", state)
    reply = repl_turn("правила", state)
    expect("292-контроль: «правила» — поглощение с голосом",
           state.last_reason.startswith("поглощение")
           and ":" in reply and reply.rstrip().endswith("."),
           repr(reply[:40]))
    state2 = _fresh()
    for _ in range(7):
        repl_turn("привет", state2)
    reply2 = repl_turn("привет", state2)
    expect("292-контроль: 8-е приветствие — поглощение СО ЗНАКАМИ",
           reply2 == "здравствуй! агни. чем могу помочь?",
           repr(reply2))


def run_all() -> None:
    """Все проверки этапа одной функцией (регистрация в stages.py)."""
    check_hear_glues()
    check_apply_glues()
    check_live_version()
    check_persistence()
    check_form_honesty()
    check_control()


if __name__ == "__main__":
    run_all()
