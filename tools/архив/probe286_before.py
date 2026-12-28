# -*- coding: utf-8 -*-
"""Живая проба ДО кода: вопросы без предмета в хвосте (Шаг 3 столпа
«Поглощение без заминок», остаток № 1 ревизии 84).

Материал столпа (docs/части/Глобальные_планы_10.md): вопросный ключ
прохода двойника живёт хвостом вопроса в «отв:»-пространстве
(ownmodel.ask_words: «отв:осётра»), и вопросы БЕЗ такого хвоста
ключа не дают вовсе — фолбэк парным каскадом, развязка шаблона
между предметами для них не живёт. Ревизия 84 называет две живые
формы: «расскажи о море» (стоп-слово «о») и «что умеешь» (хвоста
нет вовсе).

Проба меряет ФАКТИЧЕСКОЕ поведение ЖИВЫМ оборотом (repl_learn —
тот же цикл диалога, что у живой реплики) в трёх сценах:

СЦЕНА А (падеж хвоста): мурена поглощена (12 встреч «что ты знаешь
про мурену»), затем тот же вопрос в другой форме — «что ты знаешь
О мурене» (оборот сводки жив, но хвост — предложный падеж
«мурене», а ответы звучали винительным «отв:мурену»). Ожидание
ДО правки: knows(«отв:мурене») ложен — ask_words() пуст, вопросный
этаж каскада молчит, парный каскад развязывает узел «всё знаю»
встречами ЧУЖИХ предметов (порог осётра в столкновении этапа 282
держался вопросом; без него — узел общий).

СЦЕНА Б (форма без оборота): мурена поглощена, затем вопрос той
же сути, но БЕЗ оборота сводки — «расскажи о мурене». Проба меряет,
какая ветвь (или запасной) отвечает и видит ли двойник вопрос
вовсе.

СЦЕНА В (хвоста нет): свежее состояние, «что умеешь» — вопрос без
единого смыслового слова (content пуст), какой вид отвечает и что
остаётся двойнику.

Все сцены заморожены ДО правок: числа здесь — эталон «до» для
проверок этапа (шаг 3), решение о правке — по этим замерам.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _absorbed():
    """Живое состояние: мурена выучена и ПОГЛОЩЕНА (12 встреч)."""
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    for _ in range(12):
        repl_learn("что ты знаешь про мурену", state)
    return state


def _ask_words(state):
    """Маркированный хвост вопроса — тем же кирпичиком живого оборота."""
    return state.embed.own.ask_words()


def _twin_row(state, kind):
    """Склад двойника по виду: (дословные, всего)."""
    row = state.twin.rows().get(kind) or {}
    return row.get("seqs", 0), row.get("totals", 0)


def scene_a() -> None:
    """СЦЕНА А: падеж хвоста («о мурене» против «про мурену»)."""
    print("=== СЦЕНА А: вопрос в другой форме падежа ===")
    state = _absorbed()
    reply0, reason0, _ = repl_learn("что ты знаешь про мурену", state)
    print("А.0 контроль (про мурену):", repr(reply0[:48]), "|", reason0[:40])
    from agi.core import ownmodel
    mark = ownmodel.OwnModel.MARK
    print("А.0 knows(отв:мурену):", state.embed.knows(mark + "мурену"),
          "| knows(отв:мурене):", state.embed.knows(mark + "мурене"))
    state.embed.own.asked("что ты знаешь о мурене")
    print("А.0 ask_words(о мурене):", _ask_words(state))
    for meeting in range(1, 7):
        reply, reason, _ = repl_learn("что ты знаешь о мурене", state)
        state.embed.own.asked("что ты знаешь о мурене")
        ask = _ask_words(state)
        seqs, totals = _twin_row(state, "сводка")
        print("А.{}: ответ={!r} причина={!r} ask={} склад={}/{}".format(
            meeting, reply[:52], reason[:44], ask, seqs, totals))


def scene_b() -> None:
    """СЦЕНА Б: форма без оборота сводки («расскажи о мурене»)."""
    print("=== СЦЕНА Б: вопрос сути без оборота ветви ===")
    state = _absorbed()
    for phrase in ("расскажи о мурене", "расскажи про мурену"):
        reply, reason, _ = repl_learn(phrase, state)
        state.embed.own.asked(phrase)
        ask = _ask_words(state)
        print("Б: фраза={!r} ответ={!r} причина={!r} ask={}".format(
            phrase, reply[:52], reason[:52], ask))


def scene_c() -> None:
    """СЦЕНА В: хвоста нет («что умеешь»)."""
    print("=== СЦЕНА В: вопрос без смысловых слов ===")
    state = _fresh()
    for phrase in ("что умеешь", "что ты умеешь", "умеешь"):
        reply, reason, _ = repl_learn(phrase, state)
        state.embed.own.asked(phrase)
        ask = _ask_words(state)
        print("В: фраза={!r} ответ={!r} причина={!r} ask={}".format(
            phrase, reply[:52], reason[:52], ask))


def main() -> None:
    scene_a()
    scene_b()
    scene_c()


if __name__ == "__main__":
    main()
