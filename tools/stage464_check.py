#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 464 — ЧЕСТНАЯ ОЦЕНКА ПРИМЕНИМОСТИ: контроль лечения и прежних форм.

Этап 464 (фронт «единая петля роста», часть 15 планов — гейт
контейнера-темы + обучающая причина векторного применения).
Окно гоняется ПУЛОМ процессов вместе с экспрессом (selfcheck
--stages 464) и содержит:

1. СЦЕНЫ ЛЕЧЕНИЯ (рана пробы 464 в валюте expect):
   - А: корень-контейнер тему НЕ поднимает («сколько букв в слове
     стол» при живой «перевёрнутые слова» — НЕ переворот);
   - Б: правки человека на провалах КОПЯТСЯ парами корма (контур
     454/455 жив на дороге рифмы);
   - В: полный сценарий — правки различителем решают спор правд,
     кузница монтирует «сколько букв в слове», свежий вопрос
     применяется выученной способностью.
2. КОНТРОЛЬ ПРЕЖНИХ ФОРМ (побитово, РАМ-состояния):
   - применение по СИЛЬНОЙ теме живо («покажи слова длиннее…»);
   - дверь применения 408 жива («какие первые буквы слов…»);
   - векторная тема причины «по смыслу» — обучающая (no_answer):
     правка на неё пишется парой корма (455 того же духа);
   - применение по живому корню — авторитет (no_answer = False).
3. ЧИСТОТА:
   - контейнер-рифма не создаёт молчание «не нашлось» в памяти
     кузницы (ворота применимости — до поиска, не после).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def scene_gate() -> None:
    """Лечение А: корень-контейнер тему не поднимает."""
    state = _state()
    taught = repl_turn("перевёрнутые слова: сон = нос, кот = ток", state)
    expect("464-А: подготовка — способность смонтирована",
           "НАШЛА" in taught, taught[:60])
    reply = repl_turn("сколько букв в слове стол", state)
    expect("464-А: чужая рифма — НЕ переворот",
           "лотс" not in reply, reply[:80])
    expect("464-А: применения нет вовсе (ворота до ответа)",
           "кирпичик" not in reply, reply[:80])


def scene_corrections() -> None:
    """Лечение Б: правки человека копятся парами корма."""
    state = _state()
    repl_turn("перевёрнутые слова: сон = нос, кот = ток", state)
    for word, answer in (("дом", "3"), ("стол", "4")):
        repl_turn("сколько букв в слове {}".format(word), state)
        repl_turn(answer, state)
    pairs = state.forgefeed.pairs_of("сколько букв в слове")
    expect("464-Б: пары корма копятся на дороге рифмы",
           pairs == [("дом", "3"), ("стол", "4")],
           "пары: {!r}".format(pairs))


def scene_full_loop() -> None:
    """Лечение В: правки → спор правд → монтаж → применение."""
    state = _state()
    repl_turn("перевёрнутые слова: сон = нос, кот = ток", state)
    for word, answer in (("дом", "3"), ("стол", "4"), ("мыло", "4")):
        repl_turn("сколько букв в слове {}".format(word), state)
        repl_turn(answer, state)
    expect("464-В: способность смонтирована из правок",
           "сколько букв в слове" in state.sandbox.subjects(),
           "смонтированных: {!r}".format(list(
               state.sandbox.subjects())))
    fresh = repl_turn("сколько букв в слове слон", state)
    expect("464-В: свежий вопрос — применением выученного",
           "4" in fresh.split("\n")[0], fresh[:80])


def scene_strong_theme() -> None:
    """Контроль: сильная тема работает как прежде (побитово)."""
    state = _state()
    taught = repl_turn(
        "слова длиннее трёх: кот дом стол = стол, мур молоко = молоко",
        state)
    expect("464-Г: подготовка — способность смонтирована",
           "НАШЛА" in taught, taught[:60])
    answer = repl_turn("покажи слова длиннее трёх слон мыло стол", state)
    expect("464-Г: применение по сильной теме живо",
           "стол" in answer, answer[:80])


def scene_apply_door() -> None:
    """Контроль: дверь применения 408 жива (побитово)."""
    state = _state()
    taught = repl_turn(
        "напиши первые буквы слов: мама мыла раму = ммр, дом ива = ди",
        state)
    expect("464-Д: способность 408 смонтирована (подготовка)",
           "НАШЛА" in taught, taught[:60])
    answer = repl_turn("какие первые буквы слов в мама мыла раму", state)
    expect("464-Д: «какие … в …» — применением",
           "применён" in answer and "ммр" in answer, answer[:80])


def scene_vector_teachable() -> None:
    """Контроль: векторное применение — обучающая причина."""
    from agi.core import answerkind

    state = _state()
    repl_turn(
        "слова длиннее трёх: кот дом стол = стол, мур молоко = молоко",
        state)
    # Векторная тема: «словах» — соседи смысла «слов», корень-рифма
    # приглушена, тема опознаётся вектором — причина «по смыслу».
    reply = repl_turn("покажи слова длиннее трёх в словах слон мыла стол",
                      state)
    reason = state.last_reason
    vector = "по смыслу" in reason
    if vector:
        expect("464-Е: векторная причина — обучающая (no_answer)",
               answerkind.no_answer(reason),
               "причина: {!r}".format(reason))
        return
    # Корневая тема нашлась — тоже честный путь: причина авторитетна.
    expect("464-Е: корневая тема — авторитет (no_answer = False)",
           not answerkind.no_answer(reason),
           "причина: {!r}".format(reason))


def scene_root_authority() -> None:
    """Контроль: применение по живому корню — авторитет."""
    from agi.core import answerkind

    state = _state()
    repl_turn(
        "слова длиннее трёх: кот дом стол = стол, мур молоко = молоко",
        state)
    repl_turn("покажи слова длиннее трёх слон мыло стол", state)
    reason = state.last_reason
    expect("464-Ж: применение по корню — авторитет",
           not answerkind.no_answer(reason), "причина: {!r}".format(reason))


def scene_no_silence() -> None:
    """Чистота: контейнер-рифма не копит молчание поиска."""
    from agi.core import forge_memory

    state = _state()
    repl_turn("перевёрнутые слова: сон = нос, кот = ток", state)
    repl_turn("сколько букв в слове стол", state)
    memory = forge_memory.load(state.sandbox)
    silences = [subject for subject, entry in memory.pending_silences()
                if subject == "сколько букв в слове"]
    expect("464-З: молчание поиска на рифме — не пишется",
           not silences, "молчания: {!r}".format(silences))


def run_all() -> None:
    """Все сцены окна (валюта реестра окон — stages.run_stage_checks)."""
    print("=== ОКНО 464: честная оценка применимости ===")
    scene_gate()
    scene_corrections()
    scene_full_loop()
    scene_strong_theme()
    scene_apply_door()
    scene_vector_teachable()
    scene_root_authority()
    scene_no_silence()
    print("Окно этапа 464: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
