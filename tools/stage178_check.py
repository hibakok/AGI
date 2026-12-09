# -*- coding: utf-8 -*-
"""Проверки этапа 178 (цепной вывод по связям: транзитивность из опыта).

Шаг 7 столпа «Единое семантическое пространство» (Глобальные планы —
уровень 10): связи-глаголы выучены (этап 177), но вывод по ним ходил
только на прямой факт — «москва находится в россии» + «россия
находится на земле» не соединялись вовсе. Этап 178 даёт цепной вывод
ПО СВЯЗЯМ с транзитивностью, ВЫУЧЕННОЙ опытом (два свидетеля-пути
«X R M» + «M R Z» + «X R Z» в памяти — не константа в коде), и чинит
обещание цепного вывода: «если верно — просто скажите мне» теперь
сдержано — повтор фразы подтверждает, выведенное становится фактом
(кирпичик pending; живая находка пробы: до этапа повтор получал тот
же вывод, обещание было невыполнимым — у обеих семей цепей).

Что проверяется:

1. ГЕНЕРАЦИОННАЯ ЧЕСТНОСТЬ: свежее состояние — цепи нет, фраза
   выслушивается фактом как раньше;
2. ЛОЖНЫХ ЦЕПЕЙ НЕТ: семейство без свидетелей («ест») не выводит
   «кот ест червяка» из «кот ест рыбу» + «рыба ест червяка» — фраза
   выслушивается фактом (транзитивность НЕ константа);
3. ОДИН СВИДЕТЕЛЬ — НЕ ЗАКОНОМЕРНОСТЬ: witnesses == 1 — семейство
   не транзитивно (та же честность, что MIN_REPEAT/MIN_PEERS);
4. ДВА СВИДЕТЕЛЯ — ЦЕПЬ ОТВЕЧАЕТ: путь построчно, «мой вывод из 2
   фактов», «Вывод, не факт»;
5. ПАДЕЖИ НЕ РВУТ ГРАФ: «в британии» (значение) и «британия»
   (субъект) — одно понятие по корням (morph.stem);
6. ВОПРОС — НЕ ЦЕПЬ: «где находится X» живёт своей дорогой
   (relquestion), цепным выводом не становится;
7. ЗОНА ЖИВЁТ: причина «вывод по связи» — no_answer, фраза остаётся
   зоной до научения/подтверждения;
8. ПОДТВЕРЖДЕНИЕ ПОВТОРОМ (связи): повтор фразы — «мой вывод стал
   фактом от ваших слов», факт записан, обещание снято (pending
   пуст), третий раз отвечает сам факт;
9. ПОДТВЕРЖДЕНИЕ ПОВТОРОМ («это»): починенное обещание цепного
   этапа 161 — повтор подтверждает, факт записан;
10. ВОПРОС ВИДИТ ВСЁ СЕМЕЙСТВО: «где находится лондон» показывает
    обе связи («в британии»; «на земле») — подтверждённая цепью
    связь невидимой не остаётся;
11. ВИДЫ ОТВЕТОВ: «вывод по связи» и «подтверждение вывода» — своими
    строками в словаре видов (статистика методов, модель ветвей);
12. ПОТОЛОК ГЛУБИНЫ: путь длиннее DEPTH — честный None, не вечный
    поиск;
13. ПЕРЕЗАПУСК: обещание (pending) переживает рестарт — подтверждение
    работает в следующей сессии;
14. ЖИВАЯ ПРОГРАММА: настоящий запуск (двойной клик) выучивает
    свидетелей, отвечает цепью, подтверждает повтором; после
    перезапуска подтверждённый факт отвечает вопросом.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_learn


def _fresh_state():
    """Свежее состояние (RAM) — научения ещё не было."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach_chainable(state):
    """Живое научение: семейство «находится» выучено транзитивным.

    Порядок честный (как живой диалог): связи «находится в»
    и «находится на» выучиваются повтором структуры; ДВА свидетеля-
    пути (москва и берлин — каждый «X R M» + «M R Z» + «X R Z»)
    выучивают семейство транзитивным; лондон и британия — новый
    материал для цепи (пути через них есть, итогов нет).
    """
    for phrase in (
        "париж находится в франции",     # кандидат связи «находится в»
        "москва находится в россии",     # связь «находится в» выучена
        "берлин находится на земле",     # кандидат связи «находится на»
        "париж находится на земле",      # связь «находится на» выучена
        "россия находится на земле",     # путь свидетеля 1 (середина)
        "москва находится на земле",     # свидетель 1: итог пути москва
        "берлин находится в германии",   # путь свидетеля 2 (начало)
        "германия находится на земле",   # путь свидетеля 2 (середина)
        "берлин находится на земле",     # свидетель 2: итог пути берлин
        "лондон находится в британии",   # новый материал цепи
        "британия находится на земле",   # новый материал цепи
    ):
        repl_learn(phrase, state)
    return state


def _chainable_state():
    """Состояние RAM с транзитивно выученным семейством «находится»."""
    return _teach_chainable(_fresh_state())


def check_generational_honesty() -> None:
    """Свежее состояние: цепи нет, фраза — кандидат, как раньше."""
    state = _fresh_state()
    repl_learn("париж находится в франции", state)
    reply, reason, _confidence = repl_learn("москва находится в россии",
                                            state)
    expect(
        "цепь: до научения связей — прежний тон выслушивания",
        "Услышал и запомнил" in reply,
        reply)
    lone = repl_learn("лондон находится на земле", state)[0]
    expect(
        "цепь: без выученной связи фраза — кандидат, не вывод",
        "нечего ответить" in lone and "мой вывод из" not in lone,
        lone)
    expect(
        "цепь: кандидат ждёт повтора структуры",
        state.relations.count_candidates() == 1,
        str(state.relations.candidates()))


def check_no_false_chains() -> None:
    """Семейство без свидетелей не выводит ложную цепь («ест»)."""
    state = _fresh_state()
    for phrase in ("кот ест селёдку",      # кандидат
                   "пёс ест мясо",         # связь «ест» выучена
                   "селёдка ест червяка"):  # путь без итога — не свидетель
        repl_learn(phrase, state)
    reply, reason, _confidence = repl_learn("кот ест червяка", state)
    expect(
        "цепь: «ест» не транзитивно — цепи нет",
        "Услышал и запомнил: «кот» — ест — «червяка»" in reply,
        reply)
    expect(
        "цепь: причина — выслушивание, не вывод по связи",
        reason.startswith("из разговора"),
        reason)
    # Честное следствие: записанный факт стал ПЕРВЫМ свидетелем «ест»
    # (кот -> селёдк + селёдк -> червяка + кот -> червяка; стороны
    # сводятся корнями — короткие слова морфология не объединяет,
    # её честный предел MIN_STEM) — научение транзитивности
    # продолжается от опыта, вторая такая встреча решит.
    from agi.core import relthink

    expect(
        "цепь: записанный итог — первый свидетель «ест»",
        relthink.witnesses(state, "ест") == 1,
        str(relthink.witnesses(state, "ест")))


def check_witness_learning() -> None:
    """Свидетели учат транзитивность: один — нет, два — да."""
    from agi.core import factkind, relthink

    state = _fresh_state()
    state.relations.learn(("находится", "в"), "свидетель")
    state.relations.learn(("находится", "на"), "свидетель")
    expect(
        "цепь: пустое семейство — свидетелей нет",
        relthink.witnesses(state, "находится") == 0, "0")
    state.memory.set_fact("москва находится в россии", "россии",
                          factkind.TALK)
    state.memory.set_fact("россия находится на земле", "земле",
                          factkind.TALK)
    state.memory.set_fact("москва находится на земле", "земле",
                          factkind.TALK)
    expect(
        "цепь: один свидетель — не закономерность",
        relthink.witnesses(state, "находится") == 1
        and not relthink.chainable(state, "находится"),
        str(relthink.witnesses(state, "находится")))
    state.memory.set_fact("берлин находится в германии", "германии",
                          factkind.TALK)
    state.memory.set_fact("германия находится на земле", "земле",
                          factkind.TALK)
    state.memory.set_fact("берлин находится на земле", "земле",
                          factkind.TALK)
    expect(
        "цепь: два свидетеля — семейство транзитивно",
        relthink.witnesses(state, "находится") == 2
        and relthink.chainable(state, "находится"),
        str(relthink.witnesses(state, "находится")))


def check_chain_answer() -> None:
    """Два свидетеля — цепь отвечает путём, честной длиной и пометкой."""
    state = _chainable_state()
    reply, reason, confidence = repl_learn("лондон находится на земле",
                                            state)
    expect(
        "цепь: ответ — вывод из 2 фактов",
        "мой вывод из 2 фактов" in reply,
        reply)
    expect(
        "цепь: путь построчно — оба факта с видом знания",
        "«лондон» — находится в — «британии» (из разговора)" in reply
        and "«британия» — находится на — «земле» (из разговора)" in reply,
        reply)
    expect(
        "цепь: пометка и обещание подтверждения",
        "Вывод, не факт" in reply and "просто скажите мне" in reply,
        reply)
    expect(
        "цепь: причина — вывод по связи",
        reason.startswith("вывод по связи"),
        reason)
    expect(
        "цепь: уверенность выведенного",
        confidence == "не уверен",
        confidence)
    expect(
        "цепь: обещание ждёт в складе",
        state.pending.count() == 1,
        str(state.pending.phrases()))


def check_morphology() -> None:
    """Падежи не рвут граф: «в британии» и «британия» — одно понятие."""
    from agi.core import relthink

    state = _chainable_state()
    walked = relthink.path(state, "находится", "лондон", "земле")
    expect(
        "цепь: путь через падежные формы найден",
        walked is not None and len(walked) == 2,
        str(walked))
    expect(
        "цепь: поверхности рёбер показываются как записаны",
        walked is not None
        and walked[0][2] == "британии" and walked[1][0] == "британия",
        str(walked))


def check_question_not_chain() -> None:
    """Вопрос живёт своей дорогой — цепным выводом не становится."""
    state = _chainable_state()
    reply, reason, _confidence = repl_learn("где находится лондон",
                                             state)
    expect(
        "цепь: вопрос отвечает знанием, не выводом",
        "«британии»" in reply and "мой вывод из" not in reply,
        reply)
    expect(
        "цепь: причина вопросная — связь, не цепь",
        reason.startswith("связь: где"),
        reason)


def check_zone_lives() -> None:
    """Причина «вывод по связи» — честное незнание, зона живёт."""
    from agi.core import answerkind

    state = _chainable_state()
    _reply, reason, _confidence = repl_learn("лондон находится на земле",
                                              state)
    expect(
        "цепь: вывод по связи — не ответ (зона живёт)",
        answerkind.no_answer(reason),
        reason)
    confirmed, confirm_reason, _c = repl_learn(
        "лондон находится на земле", state)
    expect(
        "цепь: подтверждение — настоящий ответ (зона закрыта)",
        not answerkind.no_answer(confirm_reason)
        and "мой вывод стал фактом" in confirmed,
        confirmed)


def check_confirm_by_repeat() -> None:
    """Повтор фразы подтверждает цепь: факт, спор, снятое обещание."""
    from agi.core import factkind, relationlisten

    state = _chainable_state()
    repl_learn("лондон находится на земле", state)  # цепь + обещание
    reply, reason, confidence = repl_learn("лондон находится на земле",
                                            state)
    expect(
        "цепь: повтор — подтверждение словами человека",
        "Услышал и подтверждаю: «лондон» — находится на — «земле» — "
        "мой вывод стал фактом от ваших слов." in reply,
        reply)
    expect(
        "цепь: причина — подтверждение цепного вывода",
        reason.startswith("подтверждение цепного вывода"),
        reason)
    expect(
        "цепь: уверенность подтверждения",
        confidence == "уверен",
        confidence)
    key = relationlisten.fact_key("лондон", ("находится", "на"), "земле")
    expect(
        "цепь: факт записан — выведенное стало знанием",
        state.memory.get_fact(key) == "земле"
        and state.memory.kind(key) == factkind.FACT,
        key)
    expect(
        "цепь: обещание снято (третьего подтверждения не бывает)",
        state.pending.count() == 0,
        str(state.pending.phrases()))
    third = repl_learn("лондон находится на земле", state)[0]
    expect(
        "цепь: третий раз — отвечает сам факт",
        "Я это помню" in third,
        third)


def check_its_chain_confirm() -> None:
    """Обещание «это»-цепи (этап 161) сдержано: повтор — факт."""
    from agi.core import factkind, triples

    state = _fresh_state()
    for phrase in ("москва это столица россии",
                   "столица россии это главный город",
                   "главный город это место"):
        repl_learn(phrase, state)
    reply, _reason, _confidence = repl_learn("москва это место", state)
    expect(
        "цепь: «это»-вывод отвечает путём и обещает подтверждение",
        "мой вывод из 3 фактов" in reply and "просто скажите мне" in reply,
        reply)
    expect(
        "цепь: «это»-обещание ждёт",
        state.pending.count() == 1,
        str(state.pending.phrases()))
    confirmed, reason, _c = repl_learn("москва это место", state)
    expect(
        "цепь: «это»-повтор — подтверждение",
        "мой вывод стал фактом от ваших слов" in confirmed,
        confirmed)
    expect(
        "цепь: «это»-факт записан",
        state.memory.kind(triples.triple_key("москва", "место"))
        == factkind.FACT,
        triples.triple_key("москва", "место"))
    expect(
        "цепь: «это»-причина — подтверждение",
        reason.startswith("подтверждение цепного вывода"),
        reason)


def check_family_question() -> None:
    """«Где»-вопрос видит все связи семейства, не победителя алфавита."""
    state = _chainable_state()
    repl_learn("лондон находится на земле", state)  # цепь
    repl_learn("лондон находится на земле", state)  # подтверждение
    reply, _reason, _confidence = repl_learn("где находится лондон",
                                              state)
    expect(
        "цепь: вопрос видит обе связи семейства",
        "находится в — «британии»" in reply
        and "находится на — «земле»" in reply,
        reply)


def check_answer_kinds() -> None:
    """Словарь видов видит ветвь: вывод и подтверждение — своими."""
    from agi.core import answerkind

    state = _chainable_state()
    _reply, reason, _c = repl_learn("лондон находится на земле", state)
    expect(
        "цепь: вид вывода по связи",
        answerkind.kind(reason) == "вывод по связи",
        answerkind.kind(reason))
    _reply, confirm_reason, _c = repl_learn("лондон находится на земле",
                                            state)
    expect(
        "цепь: вид подтверждения вывода",
        answerkind.kind(confirm_reason) == "подтверждение вывода",
        answerkind.kind(confirm_reason))


def check_depth_ceiling() -> None:
    """Путь длиннее потолка — честный None, не вечный поиск."""
    from agi.core import factkind, relthink

    state = _fresh_state()
    state.relations.learn(("находится", "в"), "свидетель")
    letters = ["а", "б", "в", "г", "д", "е"]
    for one, two in zip(letters, letters[1:]):
        state.memory.set_fact(
            "{} находится в {}".format(one, two), two, factkind.TALK)
    expect(
        "цепь: глубже потолка — пути нет",
        relthink.path(state, "находится", "а", "е") is None,
        str(relthink.path(state, "находится", "а", "е")))
    walked = relthink.path(state, "находится", "а", "г")
    expect(
        "цепь: в пределах потолка — путь найден",
        walked is not None and len(walked) == 3,
        str(walked))


def check_persistence() -> None:
    """Обещание переживает перезапуск: подтверждение в новой сессии."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = _teach_chainable(AppState())
        reply, _reason, _confidence = repl_learn(
            "лондон находится на земле", state)
        expect(
            "цепь: перезапуск — цепь ответила (данные с диска)",
            "мой вывод из 2 фактов" in reply,
            reply)
        del state
        restarted = AppState()
        expect(
            "цепь: обещание пережило перезапуск",
            restarted.pending.count() == 1,
            str(restarted.pending.phrases()))
        confirmed = repl_learn("лондон находится на земле", restarted)[0]
        expect(
            "цепь: подтверждение работает после перезапуска",
            "мой вывод стал фактом" in confirmed,
            confirmed)
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_live_program() -> None:
    """Живой запуск (двойной клик): свидетели, цепь, подтверждение."""
    from checklib import run_program

    data = isolated_data_dir()
    try:
        first = run_program(
            "париж находится в франции\n"
            "москва находится в россии\n"
            "берлин находится на земле\n"
            "париж находится на земле\n"
            "россия находится на земле\n"
            "москва находится на земле\n"
            "берлин находится в германии\n"
            "германия находится на земле\n"
            "берлин находится на земле\n"
            "лондон находится в британии\n"
            "британия находится на земле\n"
            "лондон находится на земле\n"
            "лондон находится на земле\n"
            "выход\n")
        expect(
            "цепь: живой запуск — цепь ответила выводом",
            "мой вывод из 2 фактов" in first.stdout,
            first.stdout[-400:])
        expect(
            "цепь: живой запуск — повтор подтвердил",
            "мой вывод стал фактом" in first.stdout,
            first.stdout[-400:])
        second = run_program(
            "где находится лондон\n"
            "выход\n")
        expect(
            "цепь: перезапуск — подтверждённый факт отвечает",
            "находится на — «земле»" in second.stdout,
            second.stdout[-400:])
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 178 одной командой."""
    check_generational_honesty()
    check_no_false_chains()
    check_witness_learning()
    check_chain_answer()
    check_morphology()
    check_question_not_chain()
    check_zone_lives()
    check_confirm_by_repeat()
    check_its_chain_confirm()
    check_family_question()
    check_answer_kinds()
    check_depth_ceiling()
    check_persistence()
    check_live_program()


if __name__ == "__main__":
    run_all()
