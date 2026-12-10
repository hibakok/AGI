# -*- coding: utf-8 -*-
"""Проверки этапа 206 (закладки длинных абзацев: позиция вставленного текста).

Остаток этапа 198 (шаг 9 столпа «Обучаемая основа», признан честно
в «Глобальных планах»): потолок книги был построен только для ФАЙЛОВ
опыта, а ВСТАВЛЕННЫЙ абзац (живая речь, не файл) длиннее
SENTENCE_CAP=128 предложений терял хвост для ученика навсегда —
живой корм давал голову, консолидация журнала при каждом старте
перечитывала ту же голову с нуля, хвост не входил в пространство
смысла вовсе. Этап 206 строит ту же механику, что у файловых книг:
ЗАКЛАДКА (data/bookmarks.json, новый модуль embedbook.py) — живая
встреча кормит порцию и ставит закладку, каждый перезапуск
продолжает со следующей порции, книга дочитана — закладка снята.

Что проверяется (живыми пробами по коду):

1. ГЛАВНОЕ — хвост входит в смысл по частям: книга 300 предложений
   кормится тремя порциями (живая встреча + две консолидации),
   слова хвоста входят в словарь модели только своей порцией;
2. ДОГОВОР О ЧАСТЯХ ЧЕСТЕН: отчёт живой встречи обещает продолжение
   («прочитаю по частям»), закладка переживает перезапуск файлом;
3. ФАКТЫ — ЦЕЛИКОМ С ПЕРВОЙ ВСТРЕЧИ (как у файлов): определение
   из конца книги отвечает сразу, смысл — по частям;
4. КОРОТКИЙ АБЗАЦ — ПРЕЖНЕЕ ПОВЕДЕНИЕ ДО БУКВЫ: без закладки,
   повтор кормит заново (как повтор любой речи);
5. КЛЮЧ — САМИ ПРЕДЛОЖЕНИЯ: живая многострочная вставка и её запись
   в журнале (« | ») дают один ключ, правка текста — новую книгу;
6. БЕЗ СКЛАДА — СТАРОЕ ПОВЕДЕНИЕ (регресс старых вызовов): без
   закладок корм всегда с нуля;
7. СКЛАД ЧЕСТЕН: перезапуск читает позицию, «дочитано» снимает
   запись, битый файл — пустой склад;
8. ЖИВАЯ ПРОГРАММА: настоящий запуск с длинной вставкой — договор
   о частях в ответе, закладка в данных; вторая встреча отвечает
   фактом из конца книги (факты пережили перезапуск).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from checklib import expect, flat, isolated_data_dir, mind_reply, run_program

from agi.core import embedbook, embedtext, passage
from agi.core.state import AppState


def _book(count: int) -> str:
    """Абзац-книга: count определений «темаN это словоN» (смысловые)."""
    return " ".join("тема{} это слово{}.".format(one, one)
                    for one in range(1, count + 1))


def check_live_book() -> None:
    """Главное: живая встреча кормит порцию и ставит закладку."""
    state = AppState(ram=True)
    text = _book(300)
    answer = passage.reply(text, state)
    expect("книга: отчёт живой встречи обещает части",
           answer is not None and "по частям" in answer[0]
           and "128 предложений" in answer[0],
           answer[0].splitlines()[-1] if answer else "None")
    key = embedbook.key_of(text)
    expect("книга: закладка поставлена позицией 128",
           state.bookmarks.count() == 1
           and state.bookmarks.position(key) == 128,
           str(state.bookmarks.count()))
    expect("книга: слова головы — в модели",
           state.embed.knows("слово50"), "")
    expect("книга: хвост ещё не скормлен",
           not state.embed.knows("слово150"), "")


def check_portions() -> None:
    """Консолидации продолжают книгу со закладки, конец снимает её."""
    state = AppState(ram=True)
    text = _book(300)
    passage.reply(text, state)
    fed = embedbook.replay_paragraph(state.embed, state.bookmarks, text)
    expect("порции: вторая порция — со закладки (128)",
           fed == 128 and state.embed.knows("слово150")
           and state.embed.knows("слово250"),
           str(fed))
    fed = embedbook.replay_paragraph(state.embed, state.bookmarks, text)
    expect("порции: хвост дочитан (44), закладка снята",
           fed == 44 and state.embed.knows("слово290")
           and state.bookmarks.count() == 0,
           "{} закладок: {}".format(fed, state.bookmarks.count()))


def check_facts_whole() -> None:
    """Факты — целиком с первой встречи (как у файловых книг)."""
    state = AppState(ram=True)
    passage.reply(_book(300), state)
    reply = mind_reply(state, "что такое тема290")
    expect("факты: определение из конца книги отвечает сразу",
           "слово290" in flat(reply), flat(reply))


def check_short_paragraph() -> None:
    """Короткий абзац — прежнее поведение: без закладки, повтор кормит."""
    state = AppState(ram=True)
    short = "заря это ранний свет. мороз это лёд."
    first = passage.reply(short, state)
    expect("короткий: без закладки",
           first is not None and state.bookmarks.count() == 0,
           str(state.bookmarks.count()))
    before = state.embed.sense_count()
    passage.reply(short, state)
    expect("короткий: повтор кормит заново (как повтор речи)",
           state.embed.sense_count() > before,
           "{}/{}".format(before, state.embed.sense_count()))


def check_keys() -> None:
    """Ключ — сами предложения: живая вставка и журнал — одна книга."""
    multi = "тема1 это слово1.\nтема2 это слово2."
    journal = "тема1 это слово1. | тема2 это слово2."
    expect("ключ: живая вставка и запись журнала — один",
           embedbook.key_of(multi) == embedbook.key_of(journal),
           "{}/{}".format(embedbook.key_of(multi),
                          embedbook.key_of(journal)))
    expect("ключ: правка текста — новая книга",
           embedbook.key_of(multi) != embedbook.key_of(
               "тема1 это иное."),
           "")


def check_old_callers() -> None:
    """Без склада — прежнее поведение (регресс старых вызовов)."""
    state = AppState(ram=True)
    text = _book(200)
    fed = embedbook.replay_paragraph(state.embed, None, text)
    fed_again = embedbook.replay_paragraph(state.embed, None, text)
    expect("старые вызовы: без закладок корм всегда с нуля",
           fed == 128 and fed_again == 128 and state.embed.knows("слово50")
           and not state.embed.knows("слово150"),
           "{}/{}".format(fed, fed_again))
    # Публичный кирпичик порции консолидации жив (embedtext.replay_portion).
    plain = AppState(ram=True)
    portion = embedtext.replay_portion(plain.embed,
                                       passage.sentences(_book(3)), 0)
    expect("старые вызовы: replay_portion — порция без счётчика",
           portion[0] == 3 and portion[2] is False, str(portion))


def check_store() -> None:
    """Склад закладок: перезапуск, «дочитано», битый файл."""
    folder = isolated_data_dir()
    try:
        path = Path(folder) / "bookmarks.json"
        marks = embedbook.Bookmarks(path=path)
        marks.note("abc", 128)
        again = embedbook.Bookmarks(path=path)
        expect("склад: позиция переживает перезапуск",
               again.position("abc") == 128, "")
        again.done("abc")
        expect("склад: «дочитано» снимает запись",
               again.count() == 0 and again.position("abc") == 0, "")
        path.write_text("мусор не список", encoding="utf-8")
        expect("склад: битый файл — пустой склад",
               embedbook.Bookmarks(path=path).count() == 0, "")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        os.environ.pop("AGI_DATA", None)


def check_live_program() -> None:
    """Живая программа: длинная вставка в настоящем диалоге."""
    folder = isolated_data_dir()
    try:
        text = _book(300)
        first = run_program(text + "\nвыход\n")
        expect("живая: договор о частях в ответе",
               "по частям" in flat(first.stdout), flat(first.stdout)[-200:])
        marks = Path(folder) / "bookmarks.json"
        expect("живая: закладка в данных пережила встречу",
               marks.exists(), str(marks))
        second = run_program("что такое тема290\nвыход\n")
        expect("живая: факт из конца книги живёт после перезапуска",
               "слово290" in flat(second.stdout),
               flat(second.stdout)[-200:])
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        os.environ.pop("AGI_DATA", None)


def run_all() -> None:
    """Прогоняет проверки этапа 206 (закладки длинных абзацев)."""
    check_live_book()
    check_portions()
    check_facts_whole()
    check_short_paragraph()
    check_keys()
    check_old_callers()
    check_store()
    check_live_program()
