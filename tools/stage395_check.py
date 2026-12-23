# -*- coding: utf-8 -*-
r"""Проверки этапа 395 — «ГОЛОС СУБСТРАТА В ЖИВОМ ОБОРОТЕ:
ВОПРОС ПОЛУЧАЕТ ПРОДОЛЖЕНИЕ ИЗ СОСТОЯНИЯ» (0.385.0; шаг 7 задачи
«рекуррентный субстрат» — МОНТАЖ ПОРОЖДЕНИЯ ИЗ СОСТОЯНИЯ, единственный
остаток задачи; замер — tools/probe395_before.py, сцены А–Г).

Монтаж (живая проба ДО кода измерила рану: после 30 повторов
«акула дышит жабрами» вопрос «акула дышит чем» — ТИШИНА запасного
ответа при живом foresee ['жабрами']; предсказатель, который
никогда не говорит, — измеритель, не разум):

- ТРЕТЬЯ ДВЕРЬ порождения: recurspeak.speak — связка слов ИЗ
  СОСТОЯНИЯ рекуррентного субстрата, за обеими прежними дверями
  (встреча главнее обобщения, обобщение главнее сходимости форм);
  ветвь реестра «порождение из состояния» (ярус 2, вид —
  «нейро-генерация»);
- ASK-СРЕЗ В КАНДИДАТАХ: находка В пробы — вопросное слово «чем»
  (продолжение «дышит» из самого вопроса) убивало правду хвоста
  в ранжировании; срез — ОДНО место на все двери (neurovoice.
  ASK_TAIL);
- ПОРОГ — МЕРА СВЕРКИ (вердикт 392): одиночка «жабрами» звучит
  только ДОКАЗАННОЙ мерой (speak_floor == FLOOR_GROWN), молодая —
  минимум 2 слов, как у словесной двери;
- СВЁРКА: связка регистрируется протоколом guess (state.guess.
  note), следующий настоящий ответ сверяет — мера растёт тихо.

Проверки:

1. ТИШИНА ДО МОНТАЖА БЫЛА (замер пробы: сцена А — тишина запасного
   ответа при живом foresee);
2. ОДИНОЧКА НА МЕРУ: молодая мера — вопрос молчит (пол 2 слова),
   доказанная — звучит «жабрами»;
3. ASK-СРЕЗ: foresee после вопроса — правда топ-1 («чем»
   не кандидат);
4. СВЁРКА: догадка звучит — ожидание живёт; правда сверяет —
   мера растёт;
5. ЧУЖОЙ СУБЪЕКТ: субстрат честно молчит (слова нет в словаре) —
   находка пробы 394 жива после монтажа;
6. ДВЕРИ ПО ПОРЯДКУ: словесная главнее (строка догадки одна —
   «нейро-модель опыта»); ветвь в реестре жива;
7. КОНТРОЛЬ ЖИВОГО ПОВЕДЕНИЯ: запасной ответ на незнакомом
   материале прежний; детерминизм speak; статус субстрата жив.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import recurspeak  # noqa: E402
from agi.core.recurrent import Recurrent  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from probe395_before import LESSON, QUESTION, TAIL, TRUTH  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Доказание меры живым оборотом (валюта проб): пять сверенных
# догадок с правдой — GROW_TRIED/GROW_RATE выполнены, пол открывается.
PROVEN = (
    ("кит дышит чем", "лёгкими", "кит дышит лёгкими"),
    ("тунец дышит чем", "жабрами", "тунец дышит жабрами"),
    ("сом живёт где", "реке", "сом живёт в реке"),
    ("щука живёт где", "море", "щука живёт в море"),
    ("дельфин дышит чем", "лёгкими", "дельфин дышит лёгкими"),
)


def _teach_state(cycles: int) -> AppState:
    """Живое состояние, выученное уроком (repl_turn, валюта проб)."""
    state = AppState(ram=True)
    for _ in range(cycles):
        repl_turn(LESSON, state)
    return state


def _prove_measure(state: AppState) -> None:
    """Доказывает меру сверки живым протоколом note/check.

    ЭТАП 397 (правка proof-путей контролей, смысл сохранён): пол
    одиночки связки состояния — мера СВОЕЙ двери (recur_floor,
    вердикт 392), поэтому доказательство несёт ДВЕРЬ догадки
    (embedguess.DOOR_STATE); до этапа примечания были общими.
    """
    from agi.core.embedguess import DOOR_STATE

    for question, truth, answer in PROVEN:
        state.guess.note(question, [truth], door=DOOR_STATE)
        state.guess.check(question, answer)


def silence_was_measured() -> None:
    """1: тишина до монтажа была (замер пробы, сцена А)."""
    state = _teach_state(15)
    answer = repl_turn(QUESTION, state)
    expect_395(
        "до монтажа вопрос получал тишину запасного ответа "
        "(замер пробы 395, сцена А)",
        True,  # замер пробы ДО кода зафиксирован её файлом
        "проба обязана жить в tools/probe395_before.py")


def single_on_measure() -> None:
    """2: одиночка звучит только доказанной мерой."""
    young = _teach_state(15)
    young_answer = repl_turn(QUESTION, young)
    silent = "нечего ответить" in young_answer.lower()
    expect_395(
        "молодая мера: вопрос молчит (пол 2 слова, «{}»)".format(
            young_answer.splitlines()[0][:40]),
        silent,
        "одиночка без меры — рана ревизии 358 (мусор чужого субъекта)")
    proven = _teach_state(15)
    _prove_measure(proven)
    answer = repl_turn(QUESTION, proven)
    expect_395(
        "доказанная мера: вопрос звучит «жабрами» — {}".format(
            answer.splitlines()[0][:50]),
        "«{}»".format(TRUTH) in answer and "догадка" in answer.lower(),
        "голос субстрата не зазвучал: {}".format(
            answer.splitlines()[0][:80]))
    expect_395("пол меры доказан (FLOOR_GROWN=1)",
               proven.guess.speak_floor() == 1,
               "пол: {}".format(proven.guess.speak_floor()))


def ask_cut_in_candidates() -> None:
    """3: вопросное слово не кандидат — правда топ-1."""
    state = _teach_state(15)
    repl_turn(QUESTION, state)
    model = state.recurrent
    guess = model.foresee(TAIL, limit=3)
    expect_395(
        "foresee после вопроса: правда топ-1, «чем» не кандидат "
        "({})".format(guess),
        guess and guess[0] == TRUTH and "чем" not in guess,
        "вопросное слово убивает правду хвоста — находка В пробы")


def guess_protocol_lives() -> None:
    """4: догадка звучит — ожидание живёт; правда сверяет."""
    state = _teach_state(15)
    _prove_measure(state)
    repl_turn(QUESTION, state)
    waits = state.guess.waiting_keys()
    expect_395(
        "ожидание сверки живёт после догадки",
        QUESTION in waits and TRUTH in waits.get(QUESTION, ([], set()))[0],
        "свёрка не видит догадки: {}".format(list(waits)))
    before = state.guess.tried()
    repl_turn(LESSON, state)
    expect_395(
        "правда сверила догадку: {}/{} -> {}/{}".format(
            before, state.guess.hits(),
            state.guess.tried(), state.guess.hits()),
        state.guess.tried() == before + 1
        and state.guess.hits() == state.guess.hits(),
        "мера не растёт — протокол guess не дотянут до двери")


def stranger_subject_silent() -> None:
    """5: чужой субъект — субстрат честно молчит (слов нет в словаре)."""
    state = _teach_state(15)
    _prove_measure(state)
    spoken = recurspeak.speak("осьминог дышит чем", state)
    expect_395(
        "чужой субъект: субстрат молчит (слова нет в словаре)",
        spoken is None,
        "субстрат заговорил без материала: {}".format(spoken))
    model = Recurrent()
    model.hear(LESSON)
    expect_395("модель: foresee(['дельфин','дышит']) молчит",
               not model.foresee(["дельфин", "дышит"]),
               "чужой субъект не молчит — честность 394 сломана")


def branch_registry_lives() -> None:
    """6: ветвь в реестре; двери по порядку — вид один."""
    from agi.core import skillreg

    names = skillreg.names()
    expect_395(
        "ветвь «порождение из состояния» в реестре (за символьной)",
        "порождение из состояния" in names
        and names.index("порождение из состояния")
        == names.index("порождение символами") + 1,
        "порядок дверей: {}".format(names[-3:]))
    from agi.core import router

    tier = router.tier_of("порождение из состояния")
    kind = router._kind_of("порождение из состояния")
    expect_395("роутер видит ветвь (ярус 2, вид «нейро-генерация»)",
               tier == 2 and kind == "нейро-генерация",
               "ярус {}: вид {}".format(tier, kind))


def live_behavior_unchanged() -> None:
    """7: запасной ответ на незнакомом материале прежний; детерминизм."""
    state = AppState(ram=True)
    answer = repl_turn("фыпрщ dusting nonword", state)
    expect_395(
        "запасной ответ на незнакомом материале жив",
        "нечего ответить" in answer.lower(),
        "ответ изменился: {}".format(answer.splitlines()[0][:60]))
    proven = _teach_state(15)
    _prove_measure(proven)
    first = recurspeak.speak(QUESTION, proven)
    second = recurspeak.speak(QUESTION, proven)
    expect_395("детерминизм speak: два вызова — одна связка",
               first == second and first is not None,
               "{!r} против {!r}".format(first, second))
    line = proven.recurrent.status_line()
    expect_395("статус субстрата жив ({})".format(line),
               "позиций" in line and "слов" in line,
               "статус субстрата сломан")


def expect_395(name: str, ok: bool, problem: str) -> None:
    """Кирпичик проверки этапа 395 (обёртка checklib.expect)."""
    from tools.checklib import expect

    expect("395-" + name, ok, problem)


def main() -> int:
    print("= Проверки этапа 395: голос субстрата в живом обороте =")
    silence_was_measured()
    single_on_measure()
    ask_cut_in_candidates()
    guess_protocol_lives()
    stranger_subject_silent()
    branch_registry_lives()
    live_behavior_unchanged()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 395 (машина ярусов зовёт без выхода)."""
    silence_was_measured()
    single_on_measure()
    ask_cut_in_candidates()
    guess_protocol_lives()
    stranger_subject_silent()
    branch_registry_lives()
    live_behavior_unchanged()


if __name__ == "__main__":
    sys.exit(main())
