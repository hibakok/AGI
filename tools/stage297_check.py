# -*- coding: utf-8 -*-
"""Проверки этапа 297 (0.288.0): КОПИЛКА ГОЛОСА ПО ПРЕДМЕТАМ.

Столп «Поглощение без заминок» (уровень 10 «Глобальных планов»;
живая проба ДО кода — tools/probe297_before.py, заморожена той же
сессией; движение честного остатка № 2 ревизий 87+91+92 — «голос
последнего ответа»): карточка голоса вида перезаписывалась
предметом КАЖДОЙ встречи — после осётра карточка «сводки» несла
только его слова (замер сцены Е: мурена=0, осётр=4) — прежний
предмет вида терял голос ЦЕЛИКОМ (маршрут понимания читает
карточку ПОСЛЕДНЕЙ встречи ветви: чужие разрезы чужой карты).

Закрыто этапом 297 КОПИЛКОЙ: ключ карточки — «вид :: корень
предмета вопроса» (разделитель «::» — нормализация речи срезает,
прецедент ключа глубины embedq3 этапа 293): каждый предмет держит
СВОЮ корзину, перезапись жива только внутри предмета. Пустой
предмет (команды — ask пуст) — прежний ключ вида, прежнее
поведение. Старый файл (ключи без «::») читается прежними
карточками вида: предмет без своей карточки честно берёт
карточку вида (эволюция формата, не слом).

Что проверяется:

1. КОПИЛКА РАЗДЕЛЬНА (сцена Е пробы): после осётра карточка
   мурены ЖИВА своими словами (прежде: мурена=0).
2. ЖИВОЕ ПОГЛОЩЕНИЕ ПРЕЖНЕЕ: вопросная форма «что ты знаешь
   про мурену» после осётра звучит картой МУРЕНЫ (двоеточие
   шапки, разрезы её строк), кривая склада не тронута.
3. ФОРМЫ ПАДЕЖА — ОДНА КОРЗИНА: «мурену» и «мурене» пишут
   и читают один ключ «мурен» (морфология той же корзины,
   что у покорневой сверки twinwalk.rooted).
4. ПРЕДМЕТ КОПИЛКИ: корень слова вопроса живым кирпичиком
   voice_subject; команда (ask пуст) — пустой предмет,
   ключ вида.
5. ЧУЖОЙ КАРТОЧКИ НЕТ: предмет без своей встречи в свежей
   памяти честно молчит знаками (карточка вида не пишется вовсе
   — чужие разрезы не навешиваются).
6. СТАРЫЙ ФАЙЛ: карточки вида (ключи без «::») читаются;
   предмет без своей корзины падает к карточке вида.
7. КОМАНДЫ ПРЕЖНИЕ: ключ вида пишет карточку без предмета.

Запуск: python tools/stage297_check.py (или из selfcheck).
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, repl_turn  # noqa: E402

MEETS = 8


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState
    return AppState(ram=True)


def _absorbed_two():
    """Мурена и осётр выучены и поглощены (осётр ПОСЛЕ мурены)."""
    state = _fresh()
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про мурену", state)
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)
    return state


def _voice_words(state, kind, subject):
    """Предметные слова карточки копилки по ключу предмета."""
    from agi.core import absorbtwin

    card = state.twin.voice(kind, subject)
    return [row.get("word") for row in card.get("signs", {}).values()
            if isinstance(row, dict) and row.get("word")]


def check_piggy_bank() -> None:
    """Сцена Е пробы: копилка раздельна, перезапись внутри предмета."""
    state = _absorbed_two()
    murena = _voice_words(state, "сводка", "мурен")
    osotr = _voice_words(state, "сводка", "осётр")
    expect("297-копилка: карточка мурены жива после осётра",
           any("мурен" in word for word in murena),
           str(murena[:4]))
    expect("297-копилка: карточка осётра жива своими словами",
           any("осётр" in word for word in osotr),
           str(osotr[:4]))
    expect("297-копилка: корзины раздельны (осётра нет у мурены)",
           not any("осётр" in word for word in murena),
           str(murena[:4]))


def check_absorption_alive() -> None:
    """Живое поглощение прежнее: карта предмета, кривая склада."""
    state = _absorbed_two()
    reply = repl_turn("что ты знаешь про мурену", state)
    expect("297-живое: мурена звучит своей картой (двоеточие)",
           reply.startswith("всё, знаю мурену:"),
           reply[:60])
    expect("297-живое: разрезы карты мурены живы",
           "\n" in reply and "факты форме слова:" in reply,
           reply[:100])
    row = state.twin.rows().get("сводка") or {}
    # Кривая честна: первая встреча КАЖДОГО предмета — промах
    # (мурена: девственная структура, сцена Б пробы; осётр: сырой
    # предмет при живом шаблоне — чужой предмет из парных таблиц,
    # сцена А пробы), остальные MEETS-1 поглощены: 2*(MEETS-1)+1.
    expect("297-живое: кривая склада не тронута (2*MEETS-1/2*MEETS+1)",
           row.get("seqs", 0) == 2 * MEETS - 1 and
           row.get("totals", 0) == 2 * MEETS + 1,
           str(row))


def check_case_forms() -> None:
    """Формы падежа — одна корзина («мурену» и «мурене»)."""
    from agi.core import absorbtwin

    state = _fresh()
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про мурену", state)
    # Форма «о мурене» пишет ту же корзину «мурен», что «про мурену»:
    # до правки — одна карточка вида, после — одна корзина предмета.
    before = state.twin.voice("сводка", "мурен")
    expect("297-падеж: корзина «мурен» жива до формы «о мурене»",
           before.get("signs") or before.get("breaks"),
           str(before)[:60])
    reply = repl_turn("расскажи о мурене", state)
    after = state.twin.voice("сводка", "мурен")
    expect("297-падеж: форма «о мурене» не расщепила корзину",
           after == before or after.get("breaks") == before.get("breaks"),
           "{}/{}".format(str(before)[:40], str(after)[:40]))
    expect("297-падеж: поглощение формы живо (двоеточие шапки)",
           reply.startswith("всё, знаю мурену:"),
           reply[:60])


def check_subject_brick() -> None:
    """Кирпичик voice_subject: корень вопроса, команда — пусто."""
    from agi.core import absorbtwin

    state = _fresh()
    repl_turn("мурена — это рыба", state)
    repl_turn("что ты знаешь про мурену", state)
    state.embed.own.asked("что ты знаешь про мурену")
    expect("297-предмет: корень вопроса «мурену» — корзина «мурен»",
           absorbtwin.voice_subject(state) == "мурен",
           absorbtwin.voice_subject(state))
    state.embed.own.asked("что ты знаешь о мурене")
    expect("297-предмет: форма «мурене» — та же корзина «мурен»",
           absorbtwin.voice_subject(state) == "мурен",
           absorbtwin.voice_subject(state))
    state.embed.own.asked("статус")
    expect("297-предмет: слово команды не звучит — предмет пуст",
           absorbtwin.voice_subject(state) == "",
           absorbtwin.voice_subject(state))


def check_foreign_silent() -> None:
    """Чужой карточки нет: свежая память честно молчит знаками."""
    state = _fresh()
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)
    # Мурены не было вовсе: её корзины нет, карточки вида НЕТ
    # (в свежей памяти вид пишет только корзины предметов) —
    # чужие разрезы не навешиваются, голос молчит.
    card = state.twin.voice("сводка", "мурен")
    expect("297-чужой: предмет без встречи — тишина знаков",
           card == {"signs": {}, "breaks": []},
           str(card)[:60])
    osotr = _voice_words(state, "сводка", "осётр")
    expect("297-чужой: свой предмет при этом звучит",
           any("осётр" in word for word in osotr),
           str(osotr[:4]))


def check_old_format() -> None:
    """Старый формат файла: карточки вида читаются, предмет падает."""
    from agi.core import absorbtwin, twinvoice

    with tempfile.TemporaryDirectory() as room:
        path = Path(room) / "twin.json"
        card = twinvoice.hear("Всё: знаю — мурену.",
                              ["всё", "знаю", "мурену"])
        path.write_text(json.dumps(
            {"kinds": {"сводка": {"seqs": 3, "totals": 4}},
             "voices": {"сводка": card}}, ensure_ascii=False),
            encoding="utf-8")
        old = absorbtwin.TwinStore(path=path)
        expect("297-формат: карточка вида (ключ без «::») жива",
               old.voice("сводка").get("signs") == card.get("signs"),
               str(old.voice("сводка"))[:60])
        expect("297-формат: предмет без корзины падает к виду",
               old.voice("сводка", "мурен").get("signs")
               == card.get("signs"),
               str(old.voice("сводка", "мурен"))[:60])
        # Новая запись предметом не ломает старую карточку вида.
        old.note_voice("сводка", "осётр", twinvoice.hear(
            "Всё: знаю — осётра.", ["всё", "знаю", "осётра"]))
        expect("297-формат: корзина предмета пишется рядом с видом",
               old.voice("сводка", "осётр").get("signs")
               and old.voice("сводка").get("signs") == card.get("signs"),
               str(old.voice("сводка", "осётр"))[:40])


def check_commands_old() -> None:
    """Команды прежние: ключ вида без предмета."""
    from agi.core import absorbtwin, twinvoice

    with tempfile.TemporaryDirectory() as room:
        store = absorbtwin.TwinStore(path=Path(room) / "twin.json")
        card = twinvoice.hear("Что умею (2):\n— считать",
                              ["умею", "2", "считать"])
        store.note_voice("команда", "", card)
        expect("297-команды: пустой предмет — ключ вида (карточка жива)",
               store.voice("команда").get("signs") == card.get("signs"),
               str(store.voice("команда"))[:60])


def run_all() -> None:
    """Все проверки этапа 297 одним запуском."""
    check_piggy_bank()
    check_absorption_alive()
    check_case_forms()
    check_subject_brick()
    check_foreign_silent()
    check_old_format()
    check_commands_old()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    sys.exit(1 if FAIL else 0)
