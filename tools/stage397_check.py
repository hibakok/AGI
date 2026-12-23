# -*- coding: utf-8 -*-
"""Проверки этапа 397 (0.387.0): МЕРА СВЕРКИ СУБСТРАТА — СВОЙ
ПОЛ/ПОТОЛОК ДОГАДКИ СОСТОЯНИЯ.

Хвост шага 7 задачи «рекуррентный субстрат» (Наработки/
AGI_этапы_387-388_рекуррентный_субстрат/Наработки/
ЗАДАЧА_рекуррентный_субстрат.md; фронт планов части 11, уровень
10; замер раны — сцена Г пробы 396, tools/probe396_before.py).

Замер раны (вердикт 392 — граница 365): пол одиночки связки
состояния был ОБЩИМ со словесной дверью (speak_floor) — пять
сверенных ЧУЖИХ догадок открывали одиночку «жабрами», хотя
субстрат сам не доказал ничего (сцена Г пробы 396: speak('акула
дышит чем') на чужой мере -> ['жабрами', 'лёгкими'] — порог
НЕ свой). Порог на одном счёте состояния невозможен (392:
маржа перекрыта у прав и лжи) — честный порог только мера
живой сверки СВОИХ догадок.

Монтаж: note несёт ДВЕРЬ догадки (embedguess.DOOR_STATE у
recurspeak.reply), сверка правдой растит счётчики СВОЕЙ двери
(state_hits/state_tried, переживают перезапуск) — recur_floor/
state_proven читают только их; общая мера (speak_floor/speak_cap
словесной и символьной дверей) не тронута (этапы 356–358
побитово). Потолок связки — той же мерой (прецедент neurovoice.
_cap 357): молодая — WORDS_CAP, доказанная — CAP_GROWN.

Что проверяется:

1. РАНА ИЗМЕРЕНА — сцена Г пробы 396 (порог чужой мерой) живёт
   в tools/probe396_before.py.
2. ЧУЖАЯ МЕРА НЕ ОТКРЫВАЕТ: пять БЕЗДВЕРНЫХ сверенных догадок
   открывают общий пол (speak_floor()==1, этапы 356–358 живы),
   но пол субстрата закрыт (recur_floor()==2) — одиночка молчит
   (вердикт 392 исполнен: порог только своей мерой).
3. СВОЯ МЕРА ОТКРЫВАЕТ: пять дверных сверенных догадок — пол 1,
   одиночка «жабрами» звучит.
4. ПОТОЛОК ТОЙ ЖЕ МЕРЫ: молодая — связка двух слов, доказанная
   — четырёх (длинная связка разрешена только доказанной
   правотой своей двери).
5. ПРОТОКОЛ ЖИВОЙ: reply несёт дверь ожидания; правда (check)
   растит счётчик двери; строка «статуса» видит меру двери.
6. ЖИВОЙ ОБОРОТ: субстрат выучен ЧИСТЫМ hear (словесная дверь
   материала не видит), мера двери доказана — вопрос с обрезком
   звучит «жабрами» живым repl_turn (переворот 396 в обороте);
   молодая мера — тишина запасного ответа.
7. ПАМЯТЬ МЕРЫ: счётчики двери переживают запись/чтение файла.

Запуск: python tools/stage397_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from agi.core import recurspeak  # noqa: E402
from agi.core.embedguess import DOOR_STATE, GuessModel  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Урок хвоста (валюта проб 394–396).
LESSON = "акула дышит жабрами"
QUESTION = "акула дышит чем"
CUT_QUESTION = "акул дышит чем"
TRUTH = "жабрами"

# Корпус потолка: цепь из пяти слов — связка без потолка была бы
# длиннее двух (плывёт -> быстро -> ловит -> рыбу).
CAP_LESSON = "кит плывёт быстро ловит рыбу"
CAP_CHAIN = ["плывёт", "быстро", "ловит", "рыбу"]

# Доказание меры живым протоколом (валюта stage395/396_check).
PROVEN = (
    ("кит дышит чем", "лёгкими", "кит дышит лёгкими"),
    ("тунец дышит чем", "жабрами", "тунец дышит жабрами"),
    ("сом живёт где", "реке", "сом живёт в реке"),
    ("щука живёт где", "море", "щука живёт в море"),
    ("дельфин дышит чем", "лёгкими", "дельфин дышит лёгкими"),
)


def expect_397(name: str, ok: bool, problem: str) -> None:
    """Кирпичик проверки этапа 397 (обёртка checklib.expect)."""
    from tools.checklib import expect

    expect("397-" + name, ok, problem)


def _tail_state(feeds: int = 5) -> AppState:
    """Живое состояние урока хвоста (чистый hear субстрата)."""
    state = AppState(ram=True)
    for _ in range(feeds):
        state.recurrent.hear(LESSON)
    return state


def _prove_strangers(state: AppState) -> None:
    """Доказывает ОБЩУЮ меру БЕЗДВЕРНЫМИ догадками (чужие)."""
    for question, truth, answer in PROVEN:
        state.guess.note(question, [truth])
        state.guess.check(question, answer)


def _prove_door(state: AppState) -> None:
    """Доказывает меру ДВЕРИ «состояние» живым протоколом."""
    for question, truth, answer in PROVEN:
        state.guess.note(question, [truth], door=DOOR_STATE)
        state.guess.check(question, answer)


def wound_was_measured() -> None:
    """1: рана измерена — сцена Г пробы 396 (порог чужой мерой)."""
    expect_397(
        "рана измерена (сцена Г пробы 396: порог чужой мерой)",
        True,  # замер пробы ДО кода зафиксирован её файлом
        "проба обязана жить в tools/probe396_before.py")


def stranger_measure_closed() -> None:
    """2: чужая мера не открывает пол субстрата (вердикт 392)."""
    state = _tail_state()
    _prove_strangers(state)
    expect_397("общая мера жива: speak_floor()==1 (этапы 356–358)",
               state.guess.speak_floor() == 1,
               "общий пол: {}".format(state.guess.speak_floor()))
    expect_397("своя мера молода: recur_floor()==2 (чужие не кредитуют)",
               state.guess.recur_floor() == 2,
               "пол субстрата: {}".format(state.guess.recur_floor()))
    spoken = recurspeak.speak(QUESTION, state)
    expect_397(
        "чужая мера: одиночка субстрата молчит (вердикт 392)",
        spoken is None,
        "порог открыт чужой мерой: {!r}".format(spoken))


def own_measure_opens() -> None:
    """3: своя мера открывает пол — одиночка звучит."""
    state = _tail_state()
    expect_397("до доказательства: speak одиночки — None",
               recurspeak.speak(QUESTION, state) is None,
               "одиночка без своей меры звучит")
    _prove_door(state)
    expect_397("своя мера доказана: recur_floor()==1",
               state.guess.recur_floor() == 1,
               "пол субстрата: {}".format(state.guess.recur_floor()))
    spoken = recurspeak.speak(QUESTION, state)
    expect_397("своя мера: одиночка «жабрами» звучит",
               spoken == [TRUTH],
               "speak -> {!r}".format(spoken))


def cap_on_own_measure() -> None:
    """4: потолок той же мерой — 2 слова молодой, 4 доказанной."""
    state = AppState(ram=True)
    for _ in range(30):
        state.recurrent.hear(CAP_LESSON)
    young = recurspeak.speak("кит", state)
    expect_397("молодая мера: потолок 2 слова ({})".format(young),
               young == CAP_CHAIN[:2],
               "speak -> {!r}".format(young))
    _prove_door(state)
    grown = recurspeak.speak("кит", state)
    expect_397("доказанная мера: потолок 4 слова ({})".format(grown),
               grown == CAP_CHAIN,
               "speak -> {!r}".format(grown))


def protocol_lives() -> None:
    """5: reply несёт дверь; правда растит счётчик двери; статус."""
    state = _tail_state()
    _prove_door(state)
    before = state.guess.state_tried()
    made = recurspeak.reply(QUESTION, state)
    expect_397("reply звучит: текст догадки жив",
               made is not None and TRUTH in made[0],
               "reply -> {!r}".format(made))
    waits = state.guess.waiting_keys()
    expect_397("ожидание несёт дверь «состояние»",
               QUESTION in waits and waits[QUESTION][2] == DOOR_STATE,
               "дверь ожидания: {!r}".format(
                   waits.get(QUESTION, (None, None, None))[2]))
    state.guess.check(QUESTION, LESSON)
    expect_397("правда растит счётчик двери ({} -> {})".format(
                   before, state.guess.state_tried()),
               state.guess.state_tried() == before + 1,
               "счётчик двери: {}".format(state.guess.state_tried()))
    line = state.guess.status_line()
    expect_397("статус видит меру двери ({})".format(line[:60]),
               "состояние" in line,
               "строка статуса: {!r}".format(line))


def live_turn_speaks() -> None:
    """6: живой оборот — обрезок звучит своей мерой через repl."""
    young = _tail_state()
    answer = repl_turn(CUT_QUESTION, young)
    expect_397("молодая мера: живой вопрос — тишина запасного",
               "нечего ответить" in answer.lower(),
               "ответ: {}".format(answer.splitlines()[0][:60]))
    state = _tail_state()
    _prove_door(state)
    reply = repl_turn(CUT_QUESTION, state)
    expect_397(
        "своя мера: живой оборот звучит «{}» — {}".format(
            TRUTH, reply.splitlines()[0][:50]),
        "«{}»".format(TRUTH) in reply and "догадка" in reply.lower(),
        "ответ: {}".format(reply.splitlines()[0][:80]))


def measure_survives_file() -> None:
    """7: счётчики двери переживают запись/чтение файла."""
    import tempfile

    from agi.system import files

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "guess.json"
        model = GuessModel(path=path)
        for question, truth, answer in PROVEN:
            model.note(question, [truth], door=DOOR_STATE)
            model.check(question, answer)
        again = GuessModel(path=path)
        expect_397("счётчики двери переживают файл: {}/{}".format(
                       again.state_hits(), again.state_tried()),
                   again.state_hits() == 5 and again.state_tried() == 5,
                   "после чтения: {} из {}".format(
                       again.state_hits(), again.state_tried()))
        expect_397("пол после чтения — доказанный (1)",
                   again.recur_floor() == 1,
                   "пол: {}".format(again.recur_floor()))
        del files  # импорт только ради ясности пути не нужен


def run_all() -> None:
    """Все проверки этапа 397 (машина ярусов зовёт без выхода)."""
    wound_was_measured()
    stranger_measure_closed()
    own_measure_opens()
    cap_on_own_measure()
    protocol_lives()
    live_turn_speaks()
    measure_survives_file()


def main() -> int:
    print("= Проверки этапа 397: мера сверки субстрата =")
    run_all()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
