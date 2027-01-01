# -*- coding: utf-8 -*-
"""Проверки этапа 532 — СОСТАВ СМЫСЛА: СВЯЗИ И АНАЛОГИЯ (agi/mind/structure.py).

Что доказывает (секунды, только ОЗУ и временная папка):
1. Связи учатся из фраз в обе стороны и со счётом; частый сосед приглушается.
2. Семья слов: «кит» и «киты» — одна семья; «кит» и «кот» — разные.
3. Похожесть по общим связям: «кит» и «дельфин» похожи (общий «зверь»), «кит» и
   «стол» — нет; одна общая частая связь («это») похожести не даёт.
4. Вопрос — запрос, а не свидетельство: вопрос не создаёт связей.
5. Ум отвечает связями: факт («кит дышат чем?» -> «лёгкими»), обратный вопрос
   («птица это кто?» -> «ворона»), перестановка слов («чем дышат киты?»).
6. Аналогия: после «кит это зверь / киты дышат лёгкими / дельфин это зверь»
   ум отвечает «дельфин дышит чем?» -> «лёгкими» по аналогии с «кит».
7. Честность: «стол дышит чем?» -> «не знаю»; без высказываний те же вопросы —
   «не знаю» (отрицательный контроль: случайный опыт не учит).
8. Рукописное правило «редкий предмет рядом» удалено: причина «это было вместе
   с названным» больше не встречается; «помню ответ» остаётся первым.
9. Запись и чтение сохраняют связи и ответы; меры ума считают связи и ответы.
Запуск: python3 tools/stage532_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind.mind import Mind  # noqa: E402
from agi.mind.structure import MIN_ALIKE, damp  # noqa: E402

FAILED = []
FACTS = ("кит это зверь", "киты дышат лёгкими", "дельфин это зверь", "мой котика зовут барсик",
         "ворона это птица", "птицы откладывают яйца", "стол это мебель")


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def taught(folder=None) -> Mind:
    """Ум, услышавший семь высказываний (факты опыта)."""
    mind = Mind(folder)
    for phrase in FACTS:
        mind.hear(phrase)
    return mind


def live(mind: Mind, question: str):
    """Живой оборот: ум слышит вопрос, затем отвечает на него."""
    mind.hear(question)
    return mind.answer(question)


def check_links() -> None:
    """Связи, семьи, приглушение, похожесть."""
    mind = taught()
    lex, st = mind.lex, mind.structure
    whale, whales, dolphin, table = (lex.id("w:" + w) for w in ("кит", "киты", "дельфин", "стол"))
    check("связь в обе стороны со счётом", st.fwd[whale].get(lex.id("w:зверь")) == 1
          and st.bwd[lex.id("w:зверь")].get(whale) == 1 and st.pairs > 0)
    check("семья: кит и киты — одна", whales in st.family(whale) and whale in st.family(whales))
    check("семья: кит и кот — разные", lex.id("w:кот") not in st.family(whale))
    check("частый сосед приглушается сильнее редкого", damp(50) > 4 * damp(1))
    a = st.alike(st.family(whale), st.family(dolphin))
    b = st.alike(st.family(whale), st.family(table))
    check("кит и дельфин похожи, кит и стол — нет", a >= MIN_ALIKE and b < MIN_ALIKE, "{:.2f} / {:.2f}".format(a, b))
    one = Mind()
    for phrase in ("кит это зверь", "стол это мебель"):
        one.hear(phrase)
    hub = one.structure.alike(one.structure.family(one.lex.id("w:кит")), one.structure.family(one.lex.id("w:стол")))
    check("одна общая частая связь («это») не даёт похожести для аналогии", hub < MIN_ALIKE,
          "{:.2f} < {}".format(hub, MIN_ALIKE))


def check_questions() -> None:
    """Вопрос — запрос, а не свидетельство; ответы связями и аналогией."""
    mind = taught()
    before = mind.structure.pairs
    mind.hear("стол дышит чем?")
    check("вопрос не создаёт связей", mind.structure.pairs == before)
    cases = (("кит дышат чем?", "лёгкими", "связ"), ("птица это кто?", "ворона", "связ"),
             ("чем дышат киты?", "лёгкими", "связ"), ("как зовут кота?", "барсик", "связ"),
             ("кто это мебель?", "стол", "связ"), ("кто дышит лёгкими?", "киты", "связ"))
    for question, expected, _ in cases:
        answer, confidence, reason = live(mind, question)
        check("связи: {} -> {}".format(question, expected), answer == expected and "вместе" in reason,
              "{} ({:.2f}, {})".format(answer, confidence, reason))
    answer, confidence, reason = live(mind, "дельфин дышит чем?")
    check("аналогия: дельфин дышит чем? -> лёгкими по аналогии с кит", answer == "лёгкими" and "аналогии с «кит»" in reason,
          "{} ({:.2f}, {})".format(answer, confidence, reason))
    answer, _, reason = live(mind, "стол дышит чем?")
    check("честность: стол дышит чем? -> не знаю", answer == "" and reason == "не знаю", reason)
    answer, _, reason = live(mind, "кто это зверь?")
    check("честность: бессмысленный вопрос -> не знаю", answer == "", answer or reason)
    status = mind.status()
    check("меры ума считают ответы связями и аналогией", status["ответы связями"] >= 6 and status["ответы аналогией"] >= 1
          and status["связей"] == before, str({k: status[k] for k in ("связей", "ответы связями", "ответы аналогией")}))
    linked = mind.links("котика")
    check("связи слова для осмотра: у котика есть барсик", any(name == "барсик" for name, _ in linked), str(linked))


def check_controls() -> None:
    """Отрицательный контроль, удалённое правило, порядок путей, диск."""
    bare = Mind()
    for question in ("кит дышат чем?", "дельфин дышит чем?", "как зовут кота?"):
        answer, _, reason = live(bare, question)
        check("без опыта {} -> не знаю".format(question), answer == "" and reason == "не знаю", answer or reason)
    mind = taught()
    heard = [live(mind, q)[2] for q in ("кит дышат чем?", "кто дышит лёгкими?", "как зовут кота?", "ворона это кто?")]
    check("рукописное правило «было вместе» удалено", not any("было вместе" in r for r in heard), str(heard))
    mind.hear("сколько будет дважды два?")
    mind.hear("четыре", "агни")
    answer, confidence, reason = live(mind, "сколько будет дважды два?")
    check("помню ответ — первый путь", answer == "четыре" and "помню ответ" in reason, reason)
    folder = tempfile.mkdtemp()
    try:
        mind.folder = folder
        mind.save()
        again = Mind(folder)
        again.load()
        same = all(again.answer(q) == mind.answer(q) for q in ("дельфин дышит чем?", "кто это мебель?", "кит дышат чем?"))
        check("связи переживают запись и чтение", same and again.structure.pairs == mind.structure.pairs
              and again.status()["ответы аналогией"] == mind.status()["ответы аналогией"])
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 532."""
    check_links()
    check_questions()
    check_controls()
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
