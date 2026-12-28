#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРОБА 474 ПОСЛЕ — относительные понятия: язык растёт сам.

Та же метода, что у пробы ДО (tools/probe474_before.py, там —
живой замер кода ДО правок: 4/4 КРАСНЫЕ). Здесь — лечение живым
оборотом: каждая сцена — своё чистое состояние; батарея -> ночная
смена x2 -> свежая батарея.

Лечение (этап 474): НОЧЬ-1 глубокий поиск молчит -> семьи сеятеля
молчат (материал вне семей) -> САМ-СЕЯТЕЛЬ v2 пишет исходник
нового примитива грамматикой тел v2 (ДИНАМИЧЕСКИЙ предикат —
ссылка «первый/последний/средняя» из самого входа; ИЛИ тело со
входом-СПИСКОМ, доказанное цепочкой «префикс -> тело») и сажает
его в живой словарь (экран иммунитета внутри forge_vocab.apply);
язык ВЫРОС. НОЧЬ-2: отпечаток изменился, молчание проснулось,
глубокий поиск находит правду (телом напрямую ИЛИ цепочкой
«префикс -> тело») и монтирует способность. Свежая батарея
отвечает применением («уже есть»).

Итог ПОСЛЕ: все сцены ЗЕЛЁНЫЕ — относительные понятия вырастают
без человека.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402
from probe474_before import SCENES  # noqa: E402 — одна метода


def main() -> int:
    from agi.core import forge_night, forge_vocab

    green = 0
    for battery, fresh in SCENES:
        subject = battery.split(":")[0].strip()
        from agi.core.state import AppState

        state = AppState(ram=True)
        repl_turn(battery, state)          # живая батарея учения
        banners = [forge_night.practice(state)
                   for _shift in (1, 2)]   # две ночные смены
        grown = forge_vocab.has_grown()
        mounted = subject in state.sandbox.subjects()
        reply = repl_turn(fresh, state)    # свежая батарея
        flat = " ".join(reply.split())
        healthy = grown and mounted and "уже есть" in flat
        print("[{}] {} | вырос={} смонтировано={} ночи={}".format(
            "ЗЕЛЁНО" if healthy else "КРАСНО", subject, grown,
            mounted, [len(b or "") > 0 for b in banners]))
        if healthy:
            green += 1
        forge_vocab.reset()  # язык процесс-глобален — сцены честны
    print("ИТОГ ПОСЛЕ: {} зелёных сцен из {} (все зелёные — рана "
          "излечена: относительные понятия вырастают сами)".format(
              green, len(SCENES)))
    return 0 if green == len(SCENES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
