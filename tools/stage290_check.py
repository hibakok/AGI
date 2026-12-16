# -*- coding: utf-8 -*-
"""Проверки этапа 290 (0.281.0): ПОТОЧНОСТЬ ПОГЛОЩЕНИЯ — длинные
ответы порождением частями с продолжением.

Шаг 5 столпа «Поглощение без заминок» (уровень 10 «Глобальных
планов»; живая проба ДО кода — tools/probe290_before.py, заморожена
сессией этапа 289): валюта двойника срезалась WORD_CAP=12, и ворота
этапа 279 («работа берётся ответом, воспроизводимым ЦЕЛИКОМ»)
сверялись с ОБРЕЗКОМ — 5-фактная сводка поглощалась 12 словами
из 17 (факты терялись), маршрут умений отвечал 3 строками из 95.

Закрыто этапом 290 пятью кирпичиками:

- ПОЛНАЯ ВАЛЮТА: embed.content(phrase, cap) — потолок ПАРАМЕТР
  чистки (None — полный список); twinwalk.reply_words мерит ВЕСЬ
  ответ — сравнение честно ПРОВАЛИВАЕТСЯ для невоспроизводимого
  (провалом сверки, а не срезанием сравнения);
- ПОТОЛОК ЦЕПИ: ownmodel.CHAIN_CAP=60 (пять порций WORD_CAP) —
  цепь модели себя учит первые 60 смысловых слов ответа; полный
  список умений (1599 уникальных слов) съел бы 40% словаря
  VOCAB_CAP — честная цена памяти;
- ПОТОК ПРОХОДА: absorbtwin.TWIN_STEPS = ownmodel.CHAIN_CAP —
  одна правда на пару «сколько учу — столько могу пройти»;
  ЗНАК КОНЦЯ приписывается ТОЛЬКО поместившемуся целиком ответу:
  срезанный — честно незавершён;
- ВОРОТА ПОЛНОТЫ МАРШРУТА: twinwalk.walk_state (флаг завершённости
  знаком конца) + absorbtwin.routed_taken — маршрут берёт работу
  только ПОЛНЫМ проходом, фрагмент не выдаётся за ответ;
- ГОЛОС ДЛИННЫХ ОТВЕТОВ: twinvoice._BREAK_CAP 12 -> 60 — карточка
  несёт разрезы строк многострочных ответов;
- ИЗОЛЯЦИЯ МАСШТАБА НЕГАТИВОВ (embedtrain._scaled_negatives):
  рост словаря «отв:»-пространства больше не меняет публичную
  математику (найдено живым контролём этапа 227 при подъёме
  потолка цепи).

Что проверяется:

1. ПОЛНАЯ ВАЛЮТА: content с потолком и без; reply_words — весь
   ответ (20 слов из 20, а не 12).
2. ПОТОЛКИ: CHAIN_CAP=60 == TWIN_STEPS (одна правда); цепь учит
   первые 60 слов длинного ответа (61-е в «отв:»-пространстве
   не живёт); знак конца пишется ТОЛЬКО поместившемуся ответу.
3. ФЛАГМАН — ПОТОЧНАЯ СВОДКА: 5 фактов, 8 вопросов — поглощение
   ЦЕЛИКОМ (все смысловые слова ветви, все строки, факты живы).
4. НЕВОСПРОИЗВОДИМОЕ ЗА ВОРОТАМИ: список умений (3309 слов) и
   «статус» (168) — склад честно копит промахи, вид не готов,
   ветвь отвечает как прежде.
5. МАРШРУТ БЕЗ ФРАГМЕНТОВ: walk_state завершён только знаком
   конца; routed_taken отдаёт работу готовому завершаемому виду
   и молчит на фрагменте; «что умеешь» после 8 команд — прежний
   запасной ответ (не обрезок).
6. ГОЛОС: карточка несёт разрезы 19-строчного ответа (потолок
   12 срезал бы), поглощённая сводка звучит строками.
7. ПЕРЕЗАПУСК: поточное поглощение переживает рестарт (склад +
   цепь) — первая встреча новой сессии отвечает ЦЕЛИКОМ.
8. ПРЕЖНИЕ КЛАССЫ ЦЕЛЫ: приветствие поглощается со знаками
   (голос этапа 289 жив), контроль 2-фактной сводки — ЦЕЛИКОМ.

Запуск: python tools/stage290_check.py (или из selfcheck).
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, repl_learn, repl_turn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _full_words(reply: str) -> list:
    """Смысловые слова ответа без потолка (валюта двойника)."""
    from agi.core import embed

    return embed._content(reply, cap=None)


def check_currency() -> None:
    """1: полная валюта — потолок стал параметром, не приговором."""
    from agi.core import embed, twinwalk

    twenty = " ".join("слово{}".format(one) for one in range(20))
    expect("290-валюта: чистка по умолчанию — прежний потолок 12",
           len(embed._content(twenty)) == embed.WORD_CAP,
           str(len(embed._content(twenty))))
    expect("290-валюта: cap=None — полный список",
           len(embed._content(twenty, cap=None)) == 20, "")
    expect("290-валюта: cap=5 — явный потолок",
           len(embed._content(twenty, cap=5)) == 5, "")
    state = _fresh()
    words = twinwalk.reply_words(state.embed, twenty)
    expect("290-валюта: двойник мерит ВЕСЬ ответ (20 из 20)",
           len(words) == 20, str(len(words)))


def check_caps() -> None:
    """2: потолки цепи и прохода — одна правда; знак конца честен.

    ЭТАП 293 (намеренное обновление контракта, прецедент 263->264;
    «СЛОВАРНАЯ ЦЕНА ЦЕПИ»): потолок цепи перестал быть вечной
    константой — длинный ответ поднимает флаг честного роста,
    и ВТОРАЯ встреча учит уже 84 слова (CHAIN_CAP 60 + OWN_STEP 24).
    Проверка фиксирует слово за ЖИВЫМ потолком (после двух встреч
    это индекс 84+), а не за базой: рост — новое честное поведение,
    слово за живым потолком по-прежнему не живёт (честность
    прежняя — цепь не учит дальше потолка).
    """
    from agi.core import absorbtwin, ownmodel

    expect("290-потолки: CHAIN_CAP = 60 (пять порций WORD_CAP)",
           ownmodel.CHAIN_CAP == 60, str(ownmodel.CHAIN_CAP))
    expect("290-потолки: TWIN_STEPS == CHAIN_CAP (одна правда)",
           absorbtwin.TWIN_STEPS == ownmodel.CHAIN_CAP, "")
    # Цепь учит первые ЖИВЫЕ cap слов длинного ответа — за ними
    # не живёт. Две встречи «что ты умеешь»: первая подняла флаг
    # длинного опыта, вторая вырастила потолок 60 -> 84.
    from agi.core import identity

    words = _full_words(identity.skills_text())
    state = _fresh()
    for _ in range(2):
        repl_turn("что ты умеешь", state)
    mark = ownmodel.OwnModel.MARK
    cap = state.embed.own.cap_value()
    tail_index = cap
    while words[tail_index] in words[:cap]:
        tail_index += 1  # первое слово за ЖИВЫМ потолком, прежде не виденное
    expect("290-потолки: 60-е слово длинного ответа в цепи живёт",
           state.embed.knows(mark + words[59]),
           mark + words[59])
    expect("290-потолки: потолок вырос живым опытом (больше базы)",
           cap > ownmodel.CHAIN_CAP, str(cap))
    expect("290-потолки: слово за ЖИВЫМ потолком не живёт (этап 293)",
           not state.embed.knows(mark + words[tail_index]),
           mark + words[tail_index])
    # Знак конца — только поместившемуся: длинный ответ НЕ пишет
    # знак (цепь честно незавершена), короткая команда — пишет.
    # ЭТАП 291 (намеренное обновление контракта, прецедент 263->264;
    # ВИД ПО КОМАНДЕ): знак конца несёт ГРАНУЛЯРНЫЙ вид команды —
    # «отв:конец:команда «умеешь»» / «отв:конец:команда «правила»».
    end = ownmodel.OwnModel.end_mark("команда «умеешь»")
    expect("290-знак конца: срезанный ответ знака НЕ пишет",
           not state.embed.knows(end), end)
    short = _fresh()
    for _ in range(2):
        repl_turn("правила", short)
    end_short = ownmodel.OwnModel.end_mark("команда «правила»")
    expect("290-знак конца: поместившийся ответ знак пишет",
           short.embed.knows(end_short), end_short)


def _murena_state():
    """Живое состояние: мурена с пятью фактами (сводка длиннее 12)."""
    state = _fresh()
    for lesson in ("мурена — это рыба", "мурена живёт в реке",
                   "мурена умеет плавать быстро",
                   "мурена охотится ночью",
                   "мурена любит тёплую воду"):
        repl_learn(lesson, state)
    return state


def check_streamed_summary() -> None:
    """3: ФЛАГМАН — 5-фактная сводка поглощается ЦЕЛИКОМ."""
    state = _murena_state()
    branch = ""
    reply = ""
    reason = ""
    for _ in range(8):
        reply, reason, _ = repl_learn("что ты знаешь о мурене", state)
        if "погло" not in reason:
            branch = reply
    expect("290-флагман: сводка поглощена (порог достигнут)",
           reason.startswith("поглощение порождением"), reason[:50])
    expect("290-флагман: ВСЕ смысловые слова ветви (не обрезок)",
           len(_full_words(reply)) == len(_full_words(branch)),
           "{}/{}".format(len(_full_words(reply)),
                          len(_full_words(branch))))
    expect("290-флагман: строки сводки живы (4 из 4)",
           len(reply.splitlines()) == len(branch.splitlines()),
           "{}/{}".format(len(reply.splitlines()),
                          len(branch.splitlines())))
    flat_reply = " ".join(reply.split())
    # Ветка сводки для «что ты знаешь» несёт определение и похожие
    # формы (связи живёт/охотится — работа ветвей связей, не сводки):
    # поглощённый ответ обязан звучать фактом ВЕТВИ («рыба»).
    expect("290-флагман: факт ветви звучит («рыба»)",
           "рыб" in flat_reply, flat_reply[:80])


def check_long_behind_gates() -> None:
    """4: невоспроизводимое — за ветвью, склад честен."""
    from agi.core import identity

    state = _fresh()
    replies = [repl_turn("что ты умеешь", state) for _ in range(8)]
    branch = identity.skills_text()
    expect("290-ворота: список умений отвечает ветвью (95 строк)",
           all(len(one.splitlines()) == len(branch.splitlines())
               for one in replies),
           str([len(one.splitlines()) for one in replies]))
    expect("290-ворота: шапка списка жива («Что я уже умею»)",
           all("Что я уже умею" in one for one in replies), "")
    # ЭТАП 291 (намеренное обновление контракта, прецедент 263->264;
    # ВИД ПО КОМАНДЕ): склад читается ГРАНУЛЯРНЫМ видом команды
    # («команда «умеешь»», «команда «статус»») — общий вид «команда»
    # ушёл вместе со смешением чужих готовностей.
    row = state.twin.rows().get("команда «умеешь»") or {}
    expect("290-ворота: длинный ответ — честные промахи (0 корней)",
           row.get("seqs", 0) == 0, str(row))
    expect("290-ворота: вид длинного ответа не готов",
           not state.twin.ready("команда «умеешь»"), str(row))
    status = _fresh()
    for _ in range(6):
        repl_turn("статус", status)
    row_s = status.twin.rows().get("команда «статус»") or {}
    expect("290-ворота: «статус» (168 слов) — тоже за ветвью",
           not status.twin.ready("команда «статус»"), str(row_s))


def check_route_gates() -> None:
    """5: маршрут — только ПОЛНЫЙ проход; фрагмент не выдаётся."""
    from agi.core import absorbtwin, twinwalk

    state = _murena_state()
    for _ in range(8):
        repl_learn("что ты знаешь о мурене", state)
    expect("290-маршрут: вид сводки готов", state.twin.ready("сводка"),
           str(state.twin.rows().get("сводка")))
    walked, complete = twinwalk.walk_state(
        state.embed, absorbtwin._seed(state, "сводка"),
        state.embed.own.ask_words())
    expect("290-маршрут: walk_state завершён ЗНАКОМ КОНЦА",
           complete and walked, str((len(walked), complete)))
    routed = absorbtwin.routed_taken(state, "сводка")
    expect("290-маршрут: готовому виду работа отдаётся ЦЕЛИКОМ",
           routed is not None and "мурен" in routed[0],
           "None" if routed is None else routed[0][:40])
    # Фрагмент: длинный вид не готов — маршрут молчит (не обрезок).
    skilled = _fresh()
    for _ in range(8):
        repl_turn("что ты умеешь", skilled)
    reply = repl_turn("что умеешь", skilled)
    expect("290-маршрут: «что умеешь» — НЕ обрезок (запасной)",
           not (skilled.last_reason or "").startswith("поглощение")
           and reply.startswith("Мне пока нечего ответить"),
           (skilled.last_reason or "")[:40])


def check_voice_long() -> None:
    """6: голос несёт разрезы длинных ответов (потолок 60)."""
    from agi.core import twinvoice

    lines = ["строка {} говорит своё".format(one) for one in range(20)]
    reply = "\n".join(lines)
    words = _full_words(reply)
    card = twinvoice.hear(reply, words)
    expect("290-голос: карточка несёт разрезы всех 19 границ строк",
           len(card["breaks"]) == 19, str(card["breaks"]))
    sounded = twinvoice.apply(card, words)
    expect("290-голос: применение возвращает 20 строк",
           len(sounded.splitlines()) == 20, str(len(sounded.splitlines())))


def check_restart() -> None:
    """7: поточное поглощение переживает перезапуск."""
    saved = os.environ.get("AGI_DATA")
    folder = tempfile.mkdtemp(prefix="agi_stage290_")
    os.environ["AGI_DATA"] = folder
    try:
        from agi.core.state import AppState

        first = AppState()
        for lesson in ("мурена — это рыба", "мурена живёт в реке",
                       "мурена умеет плавать быстро",
                       "мурена охотится ночью",
                       "мурена любит тёплую воду"):
            repl_learn(lesson, first)
        for _ in range(8):
            repl_learn("что ты знаешь о мурене", first)
        first.embed.flush()
        second = AppState()
        reply, reason, _ = repl_learn("что ты знаешь о мурене", second)
        expect("290-перезапуск: первая встреча — поглощение",
               reason.startswith("поглощение порождением"), reason[:40])
        expect("290-перезапуск: сводка ЦЕЛИКОМ (17 смысловых слов)",
               len(_full_words(reply)) == 17,
               str(len(_full_words(reply))))
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_short_class_intact() -> None:
    """8: прежние классы целы — приветствие со знаками, контроль."""
    state = _fresh()
    reply = ""
    for _ in range(8):
        reply = repl_turn("привет", state)
    expect("290-прежнее: 8-е приветствие — поглощение со знаками",
           (state.last_reason or "").startswith("поглощение")
           and "!" in reply and "?" in reply,
           "{}/{}".format(reply[:40], (state.last_reason or "")[:30]))
    control = _fresh()
    repl_learn("мурена — это рыба", control)
    repl_learn("мурена живёт в реке", control)
    branch = ""
    for _ in range(8):
        reply, reason, _ = repl_learn("что ты знаешь о мурене",
                                      control)
        if "погло" not in reason:
            branch = reply
    expect("290-контроль: 2-фактная сводка — ЦЕЛИКОМ",
           len(_full_words(reply)) == len(_full_words(branch)),
           "{}/{}".format(len(_full_words(reply)),
                          len(_full_words(branch))))


def run_all() -> None:
    """Все проверки этапа 290 (запускается из selfcheck)."""
    check_currency()
    check_caps()
    check_streamed_summary()
    check_long_behind_gates()
    check_route_gates()
    check_voice_long()
    check_restart()
    check_short_class_intact()


if __name__ == "__main__":
    run_all()
