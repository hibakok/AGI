# -*- coding: utf-8 -*-
"""Проверки этапа 563 — УМ ЧИТАЕТ: прочитанное становится знанием
(agi/mind/reading.py — орган чтения; mind.py — слух громоздкого текста и вопросы живого
диалога; options.py — путь READ; voice.py — голос ума «прочитано»; store.py — диск).

Что доказывает (только ОЗУ):
1. Орган: строка с темой стоит выше строки без неё (якорь — самый редкий знакомый предмет);
   при равенстве — прочитанная раньше; формы слова («кислорода») находят строку со словом;
   частое слово (свыше COMMON_MIN и COMMON_SHARE строк) темой не бывает; вопрос чужого
   диалога возвращает связанный ответ; вопрос без ответа знанием не считается.
2. Вопросные слова — из опыта, без списков: пара «вопрос -> ответ» помечает исчезнувшее
   («что», «такое»), тема остаётся; «дышит» в вопросе и «дышат» в ответе — одна тема.
3. Отрицательные контроли: единственное незнакомое слово — ум молчит; без чтения путь READ
   молчит; вопрос без темы (все слова частые) молчит; строка ниже READ_MIN не ответ.
4. Ум: громоздкий текст (ветка bulk) даёт кандидата READ первым; сохранение и чтение
   с диска дают тот же ответ; живой оборот (AppState в ОЗУ, repl.turn) через настоящий
   путь искателя (voice.material) показывает ответ из прочитанного с причиной «прочитано»,
   а ДО чтения ум не выдумывает ответа; отказ учителя (и запасной) не становится
   уроком ума; файл опыта обычным путём (порция книги) тоже отвечает чтением; прочитанное
   по теме фразы входит в заземление голоса коры (agi/core/grounding.py) строкой файла опыта.
Запуск: python3 tools/stage563_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AGI_DATA"] = tempfile.mkdtemp(prefix="agi_stage563_")
os.environ["AGI_PRACTICE"] = "0"

import checklib  # noqa: E402
from agi.mind import reading as organ  # noqa: E402
from agi.mind import text as mind_text  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.mind.policy import READ  # noqa: E402

FAILED = []
PASSED = []
BOOK = ("Кислород химический элемент с символом o и атомным номером 8. Он член группы халькогенов "
        "в периодической таблице. Кислород необходим для дыхания большинства живых организмов. "
        "Киты дышат лёгкими и живут в океане. Дельфины тоже дышат лёгкими. Воздух содержит около "
        "21 процента кислорода. Растения выделяют кислород при фотосинтезе. Марс четвёртая планета. "
        "Что такое планета? Кто такие звери? Сколько будет два плюс два?")


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    (PASSED if ok else FAILED).append(name)
    return ok


def _pairs(lex, sentence: str):
    return [(lex.id(name), name) for name, _kind in mind_text.tokens(sentence)]


def _cue(lex, question: str):
    return organ.Reading.items(None, _pairs(lex, question)) if False else \
        organ.Reading(lex).items(_pairs(lex, question))


def _filled():
    """Орган с прочитанной книгой."""
    lex = Lexicon()
    reading = organ.Reading(lex)
    for sentence in BOOK.split(". "):
        reading.add(_pairs(lex, sentence + "."), "файл", mind_text.join([n for n, _ in mind_text.tokens(sentence + ".")]))

    return lex, reading


def check_organ() -> None:
    """1: якорь, порядок, формы слова, частые слова, вопросы чужого диалога."""
    lex, reading = _filled()
    check("прочитано 9 строк", len(reading) == 9, str(len(reading)))
    found = reading.find(_cue(lex, "кислород"), 3)
    check("тема находит строку с ней (покрытие 1,0)", found and found[0][1] == 0 and abs(found[0][0] - 1.0) < 1e-9, str(found[:2]))
    found = reading.find(_cue(lex, "кислорода"), 3)
    check("вопрос формой слова («кислорода») находит строку с ней", found and "кислорода" in reading.texts[found[0][1]], str(found[:2]))
    found = reading.find(_cue(lex, "кислород"), 4)
    check("и наоборот: вопрос «кислород» видит и строку с формой «кислорода» (ниже точных строк)",
          any("кислорода" in reading.texts[r] for _c, r in found) and all("кислород" in reading.texts[r].split() for _c, r in found[:2]), str(found))
    answer = reading.answer(_cue(lex, "кислород"))
    check("ответ — первое упоминание (строка-определение)", answer and answer[0].startswith("кислород химический элемент"), str(answer))
    answer = reading.answer(_cue(lex, "лёгкими"))
    check("вторая тема — своя строка", answer and "дышат лёгкими" in answer[0], str(answer))
    old_min, old_share = organ.COMMON_MIN, organ.COMMON_SHARE
    organ.COMMON_MIN, organ.COMMON_SHARE = 2, 0.05        # малый порог: «кислород» (3 строки из 8) — частое
    try:
        check("частое слово (свыше порогов COMMON_*) темой не бывает — вес 0", reading._weight(lex.id("w:кислород")) == 0.0)
        check("и вопрос из одних частых слов не находит ничего", reading.find(_cue(lex, "кислород")) == [])
    finally:
        organ.COMMON_MIN, organ.COMMON_SHARE = old_min, old_share
    lex2 = Lexicon()
    talk = organ.Reading(lex2)
    talk.add(_pairs(lex2, "Чем дышат киты?"), "человек", "чем дышат киты?")
    row = talk.add(_pairs(lex2, "Киты дышат лёгкими воздухом."), "агни", "киты дышат лёгкими воздухом.")
    check("вопрос чужого диалога связан со следующим предложением другого говорящего", talk.replies.get(0) == row, str(talk.replies))
    answer = talk.answer(_cue(lex2, "чем дышат киты?"))
    check("найденный вопрос возвращает ответ на него", answer and answer[0].startswith("киты дышат лёгкими воздухом"), str(answer))
    alone = organ.Reading(Lexicon())
    alone.add(_pairs(alone.lex, "Что такое жизнь?"), "файл", "что такое жизнь?")
    check("вопрос без ответа знанием не считается", alone.answer(_cue(alone.lex, "жизнь")) is None)


def check_markers() -> None:
    """2: вопросные слова — из пары «вопрос -> ответ»; формы — одна тема."""
    lex, reading = _filled()
    question, reply = _pairs(lex, "что такое кислород?"), _pairs(lex, "Кислород химический элемент.")
    reading.note_ask(question)
    reading.note_pair(question, reply)
    names = {lex.name(i) for i in reading.asked if reading.marker(i)}
    check("исчезнувшее между вопросом и ответом («что», «такое») — вопросные слова", {"w:что", "w:такое"} <= names, str(sorted(names)))
    check("оставшееся в ответе («кислород») — тема, не вопросное слово", not reading.marker(lex.id("w:кислород")))
    lex2 = Lexicon()
    talk = organ.Reading(lex2)
    talk.add(_pairs(lex2, "кто дышит лёгкими?"), "человек", "кто дышит лёгкими?")
    talk.add(_pairs(lex2, "киты дышат лёгкими."), "агни", "киты дышат лёгкими.")
    answer = talk.answer(talk.items(_pairs(lex2, "кто дышит лёгкими?")))
    check("«дышит» в вопросе и «дышат» в ответе — одна тема: пара не помечает её вопросной",
          answer and not talk.marker(lex2.id("w:лёгкими")) and not talk.marker(lex2.id("g:^дыш")), str(answer))


def check_controls() -> None:
    """3: незнакомая тема, нет чтения, пустой вопрос, порог."""
    lex, reading = _filled()
    check("единственное незнакомое слово («зуг») — ум молчит", reading.find(_cue(lex, "что такое зуг?")) == [])
    check("без чтения путь READ молчит", organ.Reading(Lexicon()).answer([1, 2, 3]) is None)
    organ.READ_MIN, before = 0.95, organ.READ_MIN
    try:
        check("строка ниже READ_MIN — не ответ", reading.answer(_cue(lex, "кислород марс")) is None)
    finally:
        organ.READ_MIN = before
    fresh = Mind()
    check("свежий ум без опыта не предлагает «прочитано»", all(one[3] != READ for one in fresh.options([i for i, _ in mind_text.tokens("что такое кислород?")])))


def check_mind() -> None:
    """4: ум, диск, живой оборот."""
    mind = Mind()
    mind.hear(BOOK, "файл", bulk=True)
    check("громоздкий текст услышан счётом и чтением: строк чтения 11", len(mind.reading) == 11, str(len(mind.reading)))
    for question, piece in (("что такое кислород?", "химический элемент"), ("кто дышит лёгкими?", "дышат лёгкими"),
                            ("сколько кислорода в воздухе?", "21 процента")):
        mind.hear(question, "человек")               # живой поток: вопрос сначала услышан (как в обороте)
        candidates = mind.options([item for item, _ in mind_text.tokens(question)])
        check("«{}» — первый кандидат из прочитанного: {}".format(question, piece),
              candidates and candidates[0][3] == READ and piece in candidates[0][0], str(candidates[:1]))
        answer = mind.answer(question)
        check("ум отвечает: {}".format(piece), answer[2] == "прочитано" and piece in answer[0], str(answer))
    check("вопросные слова узнаны из опыта — по прочитанным вопросам («что», «такое», «кто», «сколько»), а темы остались темами",
          all(mind.reading.marker(mind.lex.id("w:" + w)) for w in ("кто", "сколько", "что", "такое"))
          and not any(mind.reading.marker(mind.lex.id("w:" + w)) for w in ("кислород", "лёгкими", "киты")),
          str([w for w in ("кто", "сколько", "что", "такое") if not mind.reading.marker(mind.lex.id("w:" + w))]))
    check("мера «статуса»: прочитано строк и ответы чтением", mind.status()["прочитано"] == 11 and mind.status()["ответы чтением"] == 3,
          str({k: v for k, v in mind.status().items() if "чит" in k}))
    mind.folder = os.environ["AGI_DATA"]
    mind.save()
    again = Mind(mind.folder)
    again.load()
    check("после записи и чтения с диска ответ тот же", again.answer("что такое кислород?") == mind.answer("что такое кислород?"),
          str(again.answer("что такое кислород?")))
    check("счётчики вопросов переживают диск", again.reading.asked_total == mind.reading.asked_total and again.reading.asked == mind.reading.asked)
    _live()


def _live() -> None:
    """Живой оборот: настоящий путь искателя (voice.material) -> repl.turn показывает ответ чтением."""
    from agi.core.state import AppState
    from agi.mind import voice
    state = AppState(ram=True)
    try:
        before = checklib.repl_turn("что такое кварк?", state)          # контроль до чтения: незнакомая тема
        check("ДО чтения живой оборот не выдумывает ответа", "прочитано" not in before, before.splitlines()[0][:70])
        voice.material(BOOK, state)
        after = checklib.repl_turn("что такое кислород?", state)
        first = after.splitlines()[0] if after else ""
        check("ПОСЛЕ чтения живой оборот отвечает из прочитанного", "химический элемент" in first, first[:80])
        check("ответ ума назван своим голосом с причиной «прочитано»", "мой ответ из опыта: прочитано" in after, after.splitlines()[1][:80] if len(after.splitlines()) > 1 else "")
        other = checklib.repl_turn("что такое зуг?", state)
        check("незнакомая тема в живом обороте — без выдумки из чтения", "прочитано" not in other, other.splitlines()[0][:70])
        taught = [r[2] for r in state.mind.episodes.rows if r[1] == "агни" and "нечего ответить" in r[2]]
        check("отказ учителя (в том числе запасной) уроком ума не бывает — не вспомнится вместо ответа", not taught, str(taught)[:80])
        from agi.mind import voice as bridge
        fresh = AppState(ram=True)                 # файл опыта читается порциями ниже порога bulk —
        bridge.file(BOOK, fresh)                   # его предложения всё равно становятся чтением
        piece = checklib.repl_turn("кто дышит лёгкими?", fresh)
        check("файл опыта обычным путём (порция книги): оборот отвечает из прочитанного целым предложением, а не словом-связью",
              "дышат лёгкими и живут в океане" in piece and "прочитано" in piece, piece.splitlines()[0][:70])
        from agi.core import grounding
        from agi.mind.deep import FILE_ROLE
        lines = grounding.lines("что такое кислород?", state)
        check("заземление фразы: прочитанное предложение по теме — строка вида «прочитано», первой",
              lines and lines[0][1] == "прочитано" and "химический элемент" in lines[0][2], str(lines)[:90])
        check("заземление парами для коры: прочитанное — файлом опыта, ближе всех к фразе",
              grounding.pairs("что такое кислород?", state)[-1] == (FILE_ROLE, "кислород химический элемент с символом o и атомным номером 8."),
              str(grounding.pairs("что такое кислород?", state))[:120])
        check("без чтения заземление прочитанного пусто", all(kind != "прочитано" for _n, kind, _t, _a in grounding.lines("кто такой зуг?", state)))
    finally:
        shutil.rmtree(os.environ["AGI_DATA"], ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 563."""
    check_organ()
    check_markers()
    check_controls()
    check_mind()
    print("stage563: проверок {}, провалов {}".format(len(PASSED) + len(FAILED), len(FAILED)))
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
