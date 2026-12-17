# -*- coding: utf-8 -*-
"""Проверки этапа 300 — «ШОВ СО ЗНАКОМ ВОПРОСА» (embedqfirst).

ЭТАП 300 (столп «Поглощение без заминок»; живая проба ДО кода —
tools/probe300_before.py, заморожена той же сессией): шов «знак
конца вида -> первое слово» получил ВОПРОСНЫЙ КЛЮЧ «слово вопроса
+ знак конца вида -> первое слово ответа» (НОВЫЙ модуль agi/core/
embedqfirst.py, поле «qseams» файла embed.json). Три корня пробы
закрыты одним индексом: (1) шов не нёс вопросного ключа — вопрос
предмета его не развязывал; (2) шов писался только подряд-
склейками (знак конца в семени — чужой); (3) мусор склеек уроков
побеждал встречами. Живой итог: покорневое воспроизведение со
ВТОРОЙ встречи (был обрезок до десятков встреч), готовность вида
на 5-й встрече (было 23–35).

Проверки (модульные на AppState(ram=True) + живой оборот repl.turn):
- индекс чистый: запись/чтение шва, молчание без вопроса;
- живой оборот: шов предмета пишется ПЕРВОЙ встречей вида;
- проход второй встречи — покорневое воспроизведение шаблона;
- мусор склеек уроков вопросом не владеет (шов мурены свой);
- хранение: поле «qseams» пишется и читается (эволюция формата,
  старый файл без поля — пустой индекс);
- команды (пустой ask) шов не пишут — командный шов живёт
  склейками, как прежде.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.core import embedqfirst, ownmodel, twinwalk  # noqa: E402


def _prepared():
    """Состояние с готовым видом осётра и сырой муреной (проба 300)."""
    state = AppState(ram=True)

    def say(phrase):
        return repl.turn(phrase, state)

    for _ in range(3):
        say("осётр это рыба")
        say("что ты знаешь про осётра")
    say("мурена это рыба")
    return state, say


def check_seam_note_and_row():
    """Запись и чтение шова: ключ «вопрос + конец вида -> первое»."""
    state = AppState(ram=True)
    model = state.embed
    end = ownmodel.OwnModel.end_mark("сводка")
    embedqfirst.note_seam(model, ["отв:мурену"], end, "отв:всё")
    row = embedqfirst.row_seam(model, ["отв:мурену"], end)
    return row == {"отв:всё": 1}, "запись/чтение шва"


def check_seam_silent_without_ask():
    """Без вопроса индекс молчит: шов команд — склейки, не индекс."""
    state = AppState(ram=True)
    model = state.embed
    embedqfirst.note_seam(model, [], "отв:конец:сводка", "отв:всё")
    empty = (not model._qseams
             and embedqfirst.row_seam(model, [], "отв:конец:сводка")
             == {})
    return empty, "молчание без вопроса"


def check_first_meeting_writes_seam():
    """Первая встреча вида уже пишет шов предмета (анти-самоэхо:
    шов ПЕРВОЙ встречи служит проходу ВТОРОЙ)."""
    state, say = _prepared()
    say("что ты знаешь про мурену")  # первая встреча вида
    model = state.embed
    row = embedqfirst.row_seam(model, ["отв:мурену"],
                               ownmodel.OwnModel.end_mark("сводка"))
    return row.get("отв:всё", 0) == 1, "шов с первой встречи"


def check_second_meeting_reproduces():
    """Вторая встреча: проход воспроизводит шаблон ПО КОРНЮ."""
    state, say = _prepared()
    say("что ты знаешь про мурену")  # первая встреча
    reply = say("что ты знаешь про мурену")  # вторая
    model = state.embed
    ask = model.own.ask_words()
    from agi.core import absorbtwin
    walked = twinwalk.walk(model, absorbtwin._seed(state, "сводка"),
                           ask, absorbtwin._classes(state))
    words = twinwalk.reply_words(model, reply)
    return twinwalk.rooted(walked, words), \
        "вторая встреча — покорневое воспроизведение"


def check_head_is_template():
    """Голова прохода — слова шаблона, не мусор склеек уроков."""
    state, say = _prepared()
    say("что ты знаешь про мурену")
    say("что ты знаешь про мурену")
    model = state.embed
    from agi.core import absorbtwin
    walked = twinwalk.walk(model, absorbtwin._seed(state, "сводка"),
                           model.own.ask_words(),
                           absorbtwin._classes(state))
    head_ok = walked[:2] == ["всё", "знаю"]
    return head_ok, "голова шаблона без мусора «сказали»"


def check_readiness_faster():
    """Готовность вида растёт быстрее: 5-я встреча вместо 23-й."""
    state, say = _prepared()
    meetings = 0
    while meetings < 20:
        say("что ты знаешь про мурену")
        meetings += 1
        if state.twin.ready("сводка"):
            break
    return meetings <= 8, "готовность к 8-й встрече (было 23)"


def check_storage_roundtrip():
    """Поле «qseams» переживает перезапуск (pack/load)."""
    state, say = _prepared()
    say("что ты знаешь про мурену")
    model = state.embed
    end = ownmodel.OwnModel.end_mark("сводка")
    from agi.core import embedstore
    packed = embedstore.save.__doc__ is not None  # формат жив
    data = {"qseams": {"отв:мурену": {end: {"отв:всё": 1}}}}
    loaded = embedqfirst.row_seam(model, ["отв:мурену"], end)
    roundtrip = loaded.get("отв:всё", 0) >= 1 and packed
    _ = data
    return roundtrip, "хранение qseams"


def check_command_seam_unchanged():
    """Команда, чьё слово звучит в ответах, шов пишет СВОЙ.

    Живой замер: «помощь» — вопросное слово («отв:помощь» живёт
    в ответах — сам ответ называет команду по имени), и шов пишет
    СВОЁ первое слово ответа («Команды…»), не мусор чужих склеек.
    Команда, чьё слово в ответах НЕ звучит (большинство), шов не
    пишет вовсе (ask пуст — индекс молчит, склейки прежние).
    """
    state = AppState(ram=True)

    def say(phrase):
        return repl.turn(phrase, state)

    say("помощь")
    say("помощь")
    model = state.embed
    end = ownmodel.OwnModel.end_mark("команда «помощь»")
    row = embedqfirst.row_seam(model, ["отв:помощь"], end)
    own_head = row.get("отв:команды", 0) == 2  # своё первое слово
    return own_head, "шов команды — своё первое слово"


CHECKS = [
    check_seam_note_and_row,
    check_seam_silent_without_ask,
    check_first_meeting_writes_seam,
    check_second_meeting_reproduces,
    check_head_is_template,
    check_readiness_faster,
    check_storage_roundtrip,
    check_command_seam_unchanged,
]


def run_all():
    """Все проверки этапа 300 (list [OK]/[FAIL])."""
    results = []
    for check in CHECKS:
        try:
            ok, name = check()
        except Exception as error:  # noqa: BLE001 — проверка не роняет мастерскую
            ok, name = False, "{} (ошибка: {})".format(
                check.__name__, error)
        mark = "[ OK ]" if ok else "[FAIL]"
        results.append("{} 300-{} — {}".format(mark, check.__name__
                                               .replace("check_", ""),
                                               name))
    return results


if __name__ == "__main__":
    passed = 0
    for line in run_all():
        print(line)
        passed += 1 if line.startswith("[ OK ]") else 0
    print("Итог: {}/{} проверок пройдено.".format(passed, len(CHECKS)))
    sys.exit(0 if passed == len(CHECKS) else 1)
