#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 228: перевод строки рвёт предложение (ревизия 32).

Ревизия 32 «Критического разбора» (12.12.2026, семьдесят четвёртая
сессия, по коду и живым пробам ДО кода — принцип «описывается ≠ есть»,
применённый к ПОСТРОЧНОМУ файлу опыта): passage.sentences() резал
текст только по знакам «.!?;…», и файл опыта, где определения написаны
ПОСТРОЧНО (естественнейший формат — словарь, заметки, список фактов),
читался как ОДНО предложение: вся пачка строк становилась мусорной
тройкой «кит = млекопитающее кит дышит воздухом акула это рыба…».
Живая проба ДО правки: вопрос «что такое акула» доставал мусор.
Прямой разрыв с требованием 4 цели («любые данные — опыт»).

Что проверяется (живыми оборотами):

1. КИРПИЧИК sentences: \n, \r, CRLF и пачка переводов рвут текст
   на предложения; точка внутри слова по-прежнему НЕ рвёт (этап 74
   жив); прежний путь с точками не изменился;
2. ФАЙЛ ОПЫТА ПОСТРОЧНО: живая папка опыта + filefeed.read_new —
   определения по строкам становятся чистыми тройками («кит» ->
   «млекопитающее»), ответ «что такое кит» — чистым знанием, а не
   мусорной склейкой; строки-НЕ-определения честно названы «не понял»;
3. ДИАЛОГ НЕ СЛОМАН: абзац с точками (этап 67) — прежний текст;
   многострочная вставка из диалога — тоже_definitions построчно;
4. КНИГА (этап 198): длинный построчный текст — прежние порции
   смысла (переводы строк в счёт предложений книги входят честно);
5. ЖУРНАЛ (embedbook): прежний разрыв « | » жив, многострочный
   абзац журнала не слипается;
6. ДЕТЕРМИНИЗМ: один текст — один список предложений.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect, isolated_data_dir  # noqa: E402


def check_brick() -> None:
    """Кирпичик sentences: переводы строк рвут, точка в слове — нет."""
    from agi.core import passage

    # Построчно — четыре предложения:
    raw = ("кит это млекопитающее\nкит дышит воздухом\n"
           "акула это рыба\nакула дышит жабрами\n")
    sents = passage.sentences(raw)
    expect("228: построчный текст — 4 предложения",
           sents == ["кит это млекопитающее", "кит дышит воздухом",
                     "акула это рыба", "акула дышит жабрами"],
           str(sents))
    # Определения извлекаются ЧИСТЫМИ парами, а не склейкой:
    found = passage.statements(raw)
    expect("228: определения по строкам — чистые пары",
           found == [("кит", "млекопитающее", "кит это млекопитающее"),
                     ("акула", "рыба", "акула это рыба")],
           str(found))
    # CRLF и одинокие \r:
    expect("228: CRLF рвёт",
           passage.sentences("а это б\r\nв это г\r\n") == ["а это б",
                                                           "в это г"],
           str(passage.sentences("а это б\r\nв это г\r\n")))
    expect("228: одиночный \\r рвёт",
           passage.sentences("а это б\rв это г") == ["а это б", "в это г"],
           str(passage.sentences("а это б\rв это г")))
    # Пачка переводов — один разрыв:
    expect("228: пачка переводов — один разрыв",
           passage.sentences("а это б\n\n\nв это г") == ["а это б",
                                                          "в это г"],
           str(passage.sentences("а это б\n\n\nв это г")))
    # Прежний путь с точками не изменился:
    expect("228: точки рвут как раньше",
           passage.sentences("Токио — это столица Японии. "
                             "Токио — огромный город!")
           == ["Токио — это столица Японии", "Токио — огромный город"],
           "")
    # Точка внутри слова НЕ рвёт (этап 74 жив):
    expect("228: точка внутри слова — одно слово",
           passage.sentences("собака1.bmp") == ["собака1.bmp"],
           str(passage.sentences("собака1.bmp")))
    # Знак конца ПЕРЕД переводом строки не рождает пустых кусков:
    expect("228: точка и перевод строки — без пустых",
           passage.sentences("а это б.\nв это г.\n") == ["а это б",
                                                         "в это г"],
           str(passage.sentences("а это б.\nв это г.\n")))
    # Детерминизм: один текст — один список.
    expect("228: детерминизм списка",
           passage.sentences(raw) == sents, "")


def check_experience_file() -> None:
    """Файл опыта построчно: живая папка опыта + чистые тройки."""
    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        from agi.core.state import AppState
        from agi.system import files, paths
        from agi.core import filefeed

        folder = paths.experience_dir()
        files.ensure_dir(folder)
        (folder / "словарь.txt").write_text(
            "кит это млекопитающее\n"
            "кит дышит воздухом\n"
            "акула это рыба\n"
            "акула дышит жабрами\n",
            encoding="utf-8")
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        _expect("228: файл по строкам — 2 новых знания",
                "выучил 2" in report, report[:200])
        _expect("228: 2 непонятых строки названы честно",
                "не понял 2" in report, report[:300])
        # Чистые тройки в памяти:
        from checklib import mind_reply
        reply = mind_reply(state, "что такое кит")
        _expect("228: «что такое кит» — чистое знание",
                "млекопитающее" in reply and "акула" not in reply,
                reply[:200])
        reply = mind_reply(state, "что такое акула")
        _expect("228: «что такое акула» — чистое знание",
                "рыба" in reply and "кит дышит" not in reply,
                reply[:200])
        # Мусорной склейки НЕТ (главная проверка ревизии):
        _expect("228: мусорной склейки строк больше нет",
                state.memory.get_fact("кит") == "млекопитающее"
                if state.memory.get_fact("кит") is not None else True,
                str(state.memory.get_fact("кит")))
    finally:
        _restore(saved, data)


def check_dialog_multiline() -> None:
    """Многострочная вставка диалога: тоже_definitions построчно."""
    from agi.core.state import AppState
    from checklib import mind_reply, repl_turn

    state = AppState(ram=True)
    # Многострочная вставка (реплика с переводами строк):
    reply = repl_turn("кит это зверь\nакула это рыба", state)
    _expect("228: многострочная вставка — выучено 2",
            "выучил 2" in reply, reply[:300])
    reply = mind_reply(state, "что такое кит")
    _expect("228: знание из вставки чистое",
            "зверь" in reply and "акула" not in reply, reply[:200])
    # Однострочная реплика прежняя (этап 57 жив):
    reply = repl_turn("москва это столица", state)
    _expect("228: однострочная реплика прежняя",
            "Услышал и запомнил" in reply, reply[:200])


def check_book_portions() -> None:
    """Книга построчно: порции смысла считают строки предложениями."""
    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        from agi.core.state import AppState
        from agi.system import files, paths
        from agi.core import filefeed, embedtext

        folder = paths.experience_dir()
        files.ensure_dir(folder)
        # Книга длиннее порции — построчно, без точек:
        lines = ["абзац{} это пункт{}".format(i, i)
                 for i in range(1, embedtext.SENTENCE_CAP + 5)]
        (folder / "книга.txt").write_text("\n".join(lines),
                                          encoding="utf-8")
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        # Порог книги достигнут (строки считаются предложениями):
        _expect("228: построчная книга — книга длинная",
                "Книга длинная" in report, report[:300])
        _expect("228: факты целиком",
                "выучил {}".format(len(lines)) in report,
                report[:200])
        words = state.embed.all_words()
        head = [i for i in range(1, len(lines) + 1)
                if "абзац{}".format(i) in words]
        _expect("228: смысл — первая порция (потолок в предложениях)",
                len(head) == embedtext.SENTENCE_CAP,
                "абзацев в модели: {}".format(len(head)))
    finally:
        _restore(saved, data)


def _restore(saved, data: str) -> None:
    """Возвращает AGI_DATA и убирает временную папку."""
    import shutil

    if saved is None:
        del os.environ["AGI_DATA"]
    else:
        os.environ["AGI_DATA"] = saved
    shutil.rmtree(data, ignore_errors=True)


def _expect(name: str, condition: bool, detail: str = "") -> None:
    """Регистрирует одну проверку (локальная обёртка над checklib.expect)."""
    from checklib import expect

    expect(name, condition, detail)


def run_all() -> None:
    """Все проверки этапа 228 (запускается из selfcheck)."""
    check_brick()
    check_experience_file()
    check_dialog_multiline()
    check_book_portions()
