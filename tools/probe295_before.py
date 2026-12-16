#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА ДО КОДА — этап 295, «СМЫСЛ ПОРОЖДЕНИЯ» (столп
«Поглощение без заминок», уровень 10 планов; глубокий разрыв
ревизий 85+92: порождающее ядро — ЦЕПЬ n-грамм, кандидаты прохода
берутся ТОЛЬКО из таблиц встреч, векторы служат лишь развязкой
равных — слово, не встречавшееся после окна, недостижимо
для порождения В ПРИНЦИПЕ; живые ответы РАСТУТ с опытом).

Методика ревизий: анализ не доверяет записям и мерит ФАКТИЧЕСКОЕ
поведение живого оборота ДО правок. Сцены построены на классе
«растущий опыт» — ответы меняются между встречами, эхо отстаёт
на встречу по построению; вопрос пробы — ГДЕ именно ломается
проход и что уже умеет вопросная механика (этапы 282–294).

СЦЕНА А (РОСТ ПОГЛОЩЁННОЙ СВОДКИ): мурена выучена и поглощена
(8 встреч), затем пользователь учит НОВЫЙ ФАКТ («мурена охотится
ночью» — слова «охотится»/«ночью» никогда не звучали в ответах)
и спрашивает снова. Замер: где проход расходится с ответом
(знак конца раньше новых слов? старое продолжение?), фрагмент
или полный, сколько встреч стоит возврат поглощения.

СЦЕНА Б (НОВЫЙ ПРЕДМЕТ ПАРАЛЛЕЛЬНОЙ СТРУКТУРЫ): мурена поглощена,
затем учат осётра ТЕМИ ЖЕ формами («осётр — это рыба», «осётр
живёт в реке» — слова «рыба»/«реке» уже в «отв:»-пространстве
мурены) и спрашивают «что ты знаешь про осётра». Замер: переносится
ли шаблон (кривая [0,1,2,...] — вопросный ключ этапа 282 берёт
вторую встречу) или кривая с нуля.

СЦЕНА В (КОНТРОЛЬ — СТАТИЧНАЯ СВОДКА): те же 8+ встреч без роста
факта: поглощение живо, кривая не падает (проверка, что сцена А
падает именно от роста, а не от шума сцены).

СЦЕНА Г (МАРШРУТ ПО СМЫСЛУ ДЛЯ НОВОГО ПРЕДМЕТА): осётр выучен
фактами, но о нём НИ РАЗУ не спрашивали; «расскажи о осётре» —
фраза без оборота ветви. Замер: кто отвечает (маршрут понимания
/ ветвь / запасной) и ЧЕЙ предмет звучит в поглощённом ответе
(честность маршрута: чужое эхо не должно звучать правдой).

Никаких правок кода: только замер. Итог — замороженные числа
для выбора механизма этапа 295.

Запуск: python tools/probe295_before.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_turn  # noqa: E402

MEETS = 8


def _fresh():
    from agi.core.state import AppState
    return AppState(ram=True)


def _taught_murena():
    """Живое состояние: мурена выучена и опрошена MEETS раз."""
    state = _fresh()
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про мурену", state)
    return state


def _twin_row(state, kind):
    """Склад двойника по виду: (покорневые, всего)."""
    row = state.twin.rows().get(kind) or {}
    return row.get("seqs", 0), row.get("totals", 0)


def _walk_probe(state, kind, reply):
    """Проход двойника против настоящего ответа: где расходится."""
    from agi.core import absorbtwin, ownmodel, twinwalk

    model = state.embed
    tail = state.twin.tail(kind)
    ask = model.own.ask_words()
    walked, complete = twinwalk.walk_state(model, tail, ask)
    words = twinwalk.reply_words(model, reply)
    diffs = [(i, w, t) for i, (w, t) in enumerate(zip(walked, words))
             if w != t]
    mark = ownmodel.OwnModel.MARK
    fresh = [word for word in words
             if not model.knows(mark + word)]
    return {
        "ask": ask, "walked": walked, "words": words,
        "complete": complete, "diffs": diffs, "fresh": fresh,
    }


def scene_a() -> None:
    """СЦЕНА А: рост поглощённой сводки новым фактом."""
    print("=== СЦЕНА А: новый факт в поглощённую сводку ===")
    state = _taught_murena()
    kind = "сводка"
    seqs, totals = _twin_row(state, kind)
    print("А.0 до роста: склад={}/{} готовность={}".format(
        seqs, totals, state.twin.ready(kind)))
    reply = repl_turn("мурена охотится ночью", state)
    print("А.1 урок нового факта: {!r}".format(reply[:60]))
    # Первая встреча ПОСЛЕ роста: замер прохода ДО учёбы этого ответа.
    reply = repl_turn("что ты знаешь про мурену", state)
    print("А.2 ответ ветви: {!r}".format(reply[:70]))
    probe = _walk_probe(state, kind, reply)
    print("А.2 проход: {} слов, ответ: {} слов, завершён: {}".format(
        len(probe["walked"]), len(probe["words"]), probe["complete"]))
    print("А.2 расхождений: {} из {}".format(
        len(probe["diffs"]), len(probe["words"])))
    for i, w, t in probe["diffs"][:4]:
        print("    поз {}: порождение «{}» / ответ «{}»".format(i, w, t))
    print("А.2 свежих слов ответа вне «отв:»: {} {}".format(
        len(probe["fresh"]), probe["fresh"][:6]))
    print("А.2 knows(отв:охотится): {}".format(
        state.embed.knows("отв:охотится")))
    print("А.2 публично seen(охотится): {}".format(
        __import__("agi.core.embedwords", fromlist=["seen"]).seen(
            state.embed, "охотится")))
    # Кривая возврата: сколько встреч стоит возврат поглощения.
    for meeting in range(1, 6):
        reply = repl_turn("что ты знаешь про мурену", state)
        seqs, totals = _twin_row(state, kind)
        probe = _walk_probe(state, kind, reply)
        print("А.3.{} склад={}/{} расхождений={} из {}".format(
            meeting, seqs, totals, len(probe["diffs"]),
            len(probe["words"])))


def scene_b() -> None:
    """СЦЕНА Б: новый предмет параллельной структуры (осётр)."""
    print("=== СЦЕНА Б: параллельный новый предмет ===")
    state = _taught_murena()
    kind = "сводка"
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    from agi.core import ownmodel
    mark = ownmodel.OwnModel.MARK
    print("Б.0 после уроков: knows(отв:осётра)={} knows(отв:рыба)={}"
          .format(state.embed.knows(mark + "осётра"),
                  state.embed.knows(mark + "рыба")))
    curve = []
    for meeting in range(1, 7):
        reply = repl_turn("что ты знаешь про осётра", state)
        seqs, totals = _twin_row(state, kind)
        probe = _walk_probe(state, kind, reply)
        curve.append((seqs, len(probe["diffs"]), len(probe["words"])))
        if meeting <= 3:
            print("Б.{} ответ={!r}".format(meeting, reply[:56]))
            print("    склад={}/{} расхождений={} из {} ask={}".format(
                seqs, totals, len(probe["diffs"]), len(probe["words"]),
                probe["ask"]))
            for i, w, t in probe["diffs"][:3]:
                print("    поз {}: порождение «{}» / ответ «{}»".format(
                    i, w, t))
    print("Б.кривая (склад/расхождения/слов): {}".format(curve))


def scene_c() -> None:
    """СЦЕНА В: контроль — статичная сводка не падает."""
    print("=== СЦЕНА В: контроль без роста ===")
    state = _taught_murena()
    kind = "сводка"
    for meeting in range(1, 4):
        reply = repl_turn("что ты знаешь про мурену", state)
        seqs, totals = _twin_row(state, kind)
        print("В.{} склад={}/{} готовность={}".format(
            meeting, seqs, totals, state.twin.ready(kind)))


def scene_d() -> None:
    """СЦЕНА Г: маршрут по смыслу для выученного, но неопрошенного."""
    print("=== СЦЕНА Г: «расскажи о осётре» без оборота ветви ===")
    state = _taught_murena()
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    for phrase in ("расскажи о осётре", "расскажи про осётра"):
        reply = repl_turn(phrase, state)
        seqs, totals = _twin_row(state, "сводка")
        print("Г: фраза={!r}".format(phrase))
        print("    ответ={!r}".format(reply[:90]))
        print("    склад сводки={}/{}".format(seqs, totals))


def main() -> int:
    print("ПРОБА 295 ДО КОДА — смысл порождения (растущий опыт)\n")
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    print()
    scene_d()
    print("\nИТОГ: числа заморожены — выбор механизма этапа 295"
          " по этим замерам.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
