#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 471 — ЖИВЫЕ ДВЕРИ КУЗНИЦЫ: контроль лечения и прежних путей.

Этап 471 (фронт «единая петля роста», вход петли — живой корм;
замер раны ДО кода — tools/probe471_before.py: 3/3 сцены КРАСНЫЕ
живым оборотом). Окно гоняется ПУЛОМ процессов вместе с экспрессом
(selfcheck --stages 471):

1. СЦЕНЫ ЛЕЧЕНИЯ (полный живой контур, без единого формата):
   - правка человека после честного «не умею» стала ПАРОЙ корма
     (голова просьбы — вне врождённых пяти слов);
   - полный контур: просьба → правка → пара → способность смонти-
     рована → свежая просьба отвечает применением;
   - вторая голова (счётный состав) — с честным различителем спора
     правд, данным той же естественной речью.
2. ГЕЙТЫ ЧЕСТНОСТИ ШИРОКОЙ ДВЕРИ (юниты):
   - вопросные слова, глаголы речи, заполнители, вводные, контейнеры,
     социальные слова и цифры дверь НЕ открывают (чужие дома);
   - составность: повтор головы — не батарея; врождённая голова
     в хвосте (смешанная форма) — не батарея;
   - врождённый разрез побитово прежний (этапы 454/455);
   - teachable: честное «не умею» — учебная причина; авторитетные
     ответы (факт, кирпичик) правок не ждут; прежние не-ответы —
     прежние.
3. ЭКОСИСТЕМА:
   - ритуальная батарея прежним путём (широкая дверь не мешает
     ритуалу двоеточия);
   - пары переживают перезапуск (AGI_DATA, изолированная папка);
   - ждущий вопрос — ОЗУ одного оборота (неответ убивает шанс);
   - невыучиваемый материал честно не монтируется (гейты кузницы
     судят широкий корм той же валютой).
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры яруса 471 (стена новизны: греп в обе стороны — слов нет
# ни в чьих батареях, ни в программе; окно 471 — владелец легально).
MARKERS = ("зумпа", "кларь", "вельга", "орнит", "азмпу", "аклрь",
           "авгель")

SUBJECT_SORT = "отсортируй буквы слова"
SUBJECT_VOWELS = "посчитай гласные в слове"


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def scene_pair() -> None:
    """Лечение-1: правка после честного «не умею» стала парой корма."""
    state = _state()
    first = repl_turn("отсортируй буквы слова зумпа", state)
    expect("471-А: просьба без врождённой головы — честное «не умею»",
           "не умею" in first, first[:70])
    repl_turn("азмпу", state)
    pairs = state.forgefeed.pairs_of(SUBJECT_SORT)
    expect("471-А: правка человека стала парой корма",
           pairs == [("зумпа", "азмпу")], str(pairs))


def scene_full_loop() -> None:
    """Лечение-2: полный контур без формата — способность выросла
    из живых правок и применяется свежей просьбой."""
    state = _state()
    for request, fix in (("отсортируй буквы слова зумпа", "азмпу"),
                         ("отсортируй буквы слова кларь", "аклрь"),
                         ("отсортируй буквы слова зумпа кларь",
                          "азмпу аклрь")):
        repl_turn(request, state)
        repl_turn(fix, state)
    expect("471-Б: способность смонтирована из живого корма",
           SUBJECT_SORT in state.sandbox.subjects(),
           str([s for s in state.sandbox.subjects() if "сорт" in s]))
    reply = repl_turn("отсортируй буквы слова вельга", state)
    expect("471-Б: свежая просьба — применением",
           "авгель" in reply, reply[:70])


def scene_second_head() -> None:
    """Лечение-3: вторая голова (счётный состав) — различитель
    спора правд той же естественной речью."""
    state = _state()
    for request, fix in (("посчитай гласные в слове вельга", "2"),
                         ("посчитай гласные в слове кларь", "1"),
                         ("посчитай гласные в слове орнит", "2")):
        repl_turn(request, state)
        repl_turn(fix, state)
    expect("471-В: вторая голова смонтирована",
           SUBJECT_VOWELS in state.sandbox.subjects(),
           str([s for s in state.sandbox.subjects() if "гласн" in s]))
    reply = repl_turn("посчитай гласные в слове зумпа", state)
    expect("471-В: свежая просьба — применением",
           "2" in reply.split(), reply[:70])


def scene_gates() -> None:
    """Гейты честности широкой двери: чужие дома и составность."""
    from agi.core import forge_feed

    wide = forge_feed.split_question
    expect("471-Г: вопросное слово дверь не открывает (факт-вопрос)",
           wide("что такое зумпа", wide=True) is None,
           str(wide("что такое зумпа", wide=True)))
    expect("471-Г: «где» — тоже дом факт-вопросов",
           wide("где живёт зумпа", wide=True) is None, "")
    expect("471-Г: глагол речи — дом роль-вопросов",
           wide("назови столицы зумпы", wide=True) is None, "")
    expect("471-Г: заполнитель — не голова",
           wide("про зумпу буквы кларь", wide=True) is None, "")
    expect("471-Г: вводное слово — не голова",
           wide("скажи буквы слова зумпа", wide=True) is None, "")
    expect("471-Г: контейнер — не голова",
           wide("в слове зумпа буквы", wide=True) is None, "")
    expect("471-Г: социальное слово — не голова",
           wide("спасибо за помощь зумпе", wide=True) is None, "")
    expect("471-Г: цифра — материал, не голова",
           wide("5 плюс 3 будет", wide=True) is None, "")
    expect("471-Г: повтор головы — составной вопрос, не батарея",
           wide("отсортируй буквы зумпа и отсортируй буквы кларь",
                wide=True) is None, "")
    expect("471-Г: врождённая голова в хвосте — смешанная форма",
           wide("отсортируй сколько зумпа", wide=True) is None, "")
    expect("471-Г: короткая фраза — не просьба",
           wide("отсортируй зумпа", wide=True) is None, "")
    expect("471-Г: хвост-связка — материала нет",
           wide("отсортируй буквы зумпа в", wide=True) is None, "")
    expect("471-Г: широкий разрез режет контейнерно",
           wide("отсортируй буквы слова зумпа", wide=True)
           == (SUBJECT_SORT, "зумпа"),
           str(wide("отсортируй буквы слова зумпа", wide=True)))
    # Врождённый разрез — побитово прежний (этапы 454/455).
    expect("471-Г: врождённый разрез прежний (454)",
           wide("сколько букв в слове стол")
           == ("сколько букв в слове", "стол"),
           str(wide("сколько букв в слове стол")))
    expect("471-Г: врождённый разрез прежний (455)",
           wide("сколько сумма у 7 и 8")
           == ("сколько сумма у", "7 и 8"),
           str(wide("сколько сумма у 7 и 8")))
    expect("471-Г: врождённая голова не стала кандидатом",
           wide("сколько буквы слова зумпа", wide=True) is None, "")


def scene_teachable() -> None:
    """teachable: честное «не умею» — учебная причина; авторитет —
    прежний; не-ответы — прежние."""
    from agi.core import forge_feed

    teach = forge_feed.teachable
    expect("471-Д: «не умею» — учебная причина (рана 471)",
           teach("не-умение: буквы слова зумпа (способности нет, "
                 "спрос записан)"),
           "")
    expect("471-Д: факт — авторитетный, правки не ждёт",
           not teach("прямой факт"), "")
    expect("471-Д: применение — авторитетное",
           not teach("мой кирпичик «подсчёт»: применён к «зумпа»"),
           "")
    expect("471-Д: синтез-отказ батареи — не корм (ритуал живёт "
           "своим контуром)",
           not teach("синтез: программы не нашлось (спрос записан)"),
           "")
    expect("471-Д: запасной ответ — прежний учебный",
           teach("ничего не подошло — запасной ответ"), "")
    expect("471-Д: нейро-догадка — прежняя учебная",
           teach("нейро-основа: соседи по смыслу"), "")
    expect("471-Д: порождение — прежнее учебное",
           teach("нейро-генерация: продолжение из опыта"), "")


def scene_ecosystem() -> None:
    """Экосистема: ритуал прежним путём, перезапуск, ОЗУ оборота,
    честность невыучиваемого материала."""
    from agi.core import forge_feed

    # Ритуальная батарея прежним путём (двоеточие — дом ритуала);
    # третья пара — различитель спора правд (многословный вход).
    state = _state()
    reply = repl_turn("отсортируй буквы: зумпа = азмпу, "
                      "кларь = аклрь, зумпа кларь = азмпу аклрь",
                      state)
    expect("471-Е: ритуальная батарея прежним путём",
           "отсортируй буквы" in state.sandbox.subjects()
           and "НАШЛА" in reply, reply[:70])
    # Ждущий вопрос — ОЗУ одного оборота: неответ убивает шанс.
    state = _state()
    repl_turn("отсортируй буквы слова зумпа", state)
    repl_turn("а что ты вообще умеешь делать", state)  # не ответ
    pairs = state.forgefeed.pairs_of(SUBJECT_SORT)
    expect("471-Е: неответ убивает ждущий вопрос (один шанс)",
           pairs == [], str(pairs))
    # Невыучиваемый материал честно не монтируется, пары живут
    # до монтажа (материал ночи).
    state = _state()
    state.forgefeed.note_pair("переведи слово зумпа", "зумпа", "кьо")
    state.forgefeed.note_pair("переведи слово зумпа", "кларь", "вфр")
    grown = forge_feed.attempt(state)
    expect("471-Е: невыучиваемый материал не монтируется",
           "переведи слово зумпа" not in state.sandbox.subjects(),
           (grown or "")[:70])
    expect("471-Е: пары честно живут до монтажа",
           len(state.forgefeed.pairs_of("переведи слово зумпа")) == 2,
           str(state.forgefeed.pairs_of("переведи слово зумпа")))
    # Перезапуск: пары широкого корма переживают файл (AGI_DATA).
    old = os.environ.get("AGI_DATA")
    folder = None
    try:
        import tempfile

        from agi.core.state import AppState

        folder = tempfile.mkdtemp(prefix="agi_stage471_")
        os.environ["AGI_DATA"] = folder
        live = AppState(ram=False)
        repl_turn("отсортируй буквы слова вельга", live)
        repl_turn("авгель", live)
        reboot = AppState(ram=False)
        expect("471-Е: пары широкого корма переживают перезапуск",
               reboot.forgefeed.pairs_of(SUBJECT_SORT)
               == [("вельга", "авгель")],
               str(reboot.forgefeed.pairs_of(SUBJECT_SORT)))
    finally:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
        if old is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = old


def scene_markers() -> None:
    """Стена маркеров яруса чиста (батареи и код программы)."""
    import exam_facts

    leaks = exam_facts.marker_leaks(
        MARKERS, skip=("stage471_check.py", "probe471_before.py"))
    agi_leaks = exam_facts.agi_marker_leaks(MARKERS)
    expect("471-Ж: стена маркеров батарей чиста", not leaks,
           "утечки: {}".format(leaks[:3]))
    expect("471-Ж: код программы чист", not agi_leaks,
           "утечки: {}".format(agi_leaks[:3]))


def run_all() -> None:
    """Все проверки окна (детерминизм: сцены лечения прежде)."""
    scene_pair()
    scene_full_loop()
    scene_second_head()
    scene_gates()
    scene_teachable()
    scene_ecosystem()
    scene_markers()


if __name__ == "__main__":
    run_all()
