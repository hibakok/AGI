# -*- coding: utf-8 -*-
"""Проверки этапа 177 (связи-глаголы: связь из повтора структуры).

Живая проба сессии (тридцать шестая, по коду): «париж находится
в франции» не выучивалась НИ ОДНИМ механизмом — statement требует
«это», meaninglisten молчит без поддержки ролей; знание о том, ГДЕ
находится Париж, было невыговариваемо в памяти вовсе (лестница R2
планировала тройки с разными связями — реализована была только
«это»). Этап 177 учит связь ПОВТОРОМ СТРУКТУРЫ: общий внутренний
кусок двух фраз («находится в» между «париж»/«москва» и «франции»/
«россии») становится связью сам, третья фраза разбирается сразу,
вопросы «где/что/кто» отвечают по фактам связей.

Что проверяется:

1. ГЕНЕРАЦИОННАЯ ЧЕСТНОСТЬ: первая фраза — прежний запасной ответ
   (связи нет — выучивать нечего), зона живёт;
2. НАУЧЕНИЕ ПОВТОРОМ: вторая фраза с той же структурой выучивает
   связь, ОБЕ фразы становятся фактами, ответ помечает вывод
   («связь понята по повтору — вывод, не факт»);
3. ЗАДНИЙ СЧЁТ: фраза, услышанная ДО выучивания связи, понимается
   задним числом (научение — не только о текущей фразе);
4. ТРЕТЬЯ ФРАЗА СРАЗУ: известная связь разбирает фразу мгновенно,
   без нового повтора (способность растёт от опыта);
5. ВОПРОС ВПЕРЁД: «где находится париж» отвечает «франции»;
6. ВОПРОС НАЗАД: «что/кто находится в франции» отвечает субъектов;
7. ДВУСМЫСЛЕННОСТЬ «ЧТО» РЕШАЕТ ЗНАНИЕ: «что ест кот» — вперёд
   (хвост — субъект), «что ест рыбу» — назад (хвост — значение);
8. ЧЕСТНОЕ НЕЗНАНИЕ: факта нет — зов научить точной фразой, зона
   живёт (причина «связи нет» в no_answer);
9. ВОПРОС НЕ УЧИТ СВЯЗЬ: фраза с вопросным словом не становится
   кандидатом (вопрос — не высказывание);
10. СЛОВА ОБРАТНОЙ ЦЕПОЧКИ НЕ ПЕРЕХВАТЫВАЮТСЯ: «X является Y»
    не пишется фактом связи — вопросная ветвь reversemind живёт;
11. КАНДИДАТЫ НЕ ДУБЛИРУЮТСЯ: повтор фразы не накручивает науку;
12. СВОДКА ВИДИТ СВЯЗИ: «что ты знаешь про X» показывает раздел
    «Связи» (проба этапа: молчала «ничего не знаю»);
13. СПОР ЗНАЧЕНИЙ: разные значения одной пары X R Y честно
    называются спором при записи (та же честность, что у «это»-троек,
    этап 61), вопрос перечисляет обе стороны;
14. ПЕРЕЗАПУСК: связь и факты переживают рестарт (data/
    relations.json + memory.json), вопрос отвечает после;
15. ЖИВАЯ ПРОГРАММА: настоящий запуск (двойной клик) выучивает
    связь в живом диалоге и переживает перезапуск.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_learn


def _fresh_state():
    """Свежее состояние (RAM) — выучивания ещё не было."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _learned_state():
    """Состояние с выученной связью «находится в» (две фразы-свидетеля)."""
    state = _fresh_state()
    repl_learn("париж находится в франции", state)
    repl_learn("москва находится в россии", state)
    return state


def check_first_phrase_fallback() -> None:
    """Первая фраза — запасной ответ: выучивать связь не из чего."""
    state = _fresh_state()
    reply, reason, _confidence = repl_learn("париж находится в франции",
                                            state)
    expect(
        "связь: первая фраза — прежний запасной ответ",
        "нечего ответить" in reply,
        reply)
    expect(
        "связь: первая фраза — причина запасная",
        reason.startswith("ничего не подошло"),
        reason)
    expect(
        "связь: первая фраза — кандидат в складе",
        state.relations.count_candidates() == 1,
        str(state.relations.candidates()))


def check_learn_by_repeat() -> None:
    """Повтор структуры выучивает связь; обе фразы — факты; пометка вывода."""
    state = _fresh_state()
    repl_learn("париж находится в франции", state)
    reply, reason, confidence = repl_learn("москва находится в россии",
                                           state)
    expect(
        "связь: вторая фраза выучена (тон выслушивания)",
        "Услышал и запомнил: «москва» — находится в — «россии»." in reply,
        reply)
    expect(
        "связь: пометка честности — вывод из повтора",
        "повторилась в двух" in reply and "вывод, не факт" in reply,
        reply)
    expect(
        "связь: причина — из разговора",
        reason.startswith("из разговора"),
        reason)
    expect(
        "связь: уверенность услышанного",
        confidence == "скорее уверен",
        confidence)
    expect(
        "связь: связь в складе",
        ("находится", "в") in state.relations.list_relations(),
        str(state.relations.list_relations()))
    expect(
        "связь: обе фразы стали фактами",
        state.memory.get_fact("париж находится в франции") == "франции"
        and state.memory.get_fact("москва находится в россии") == "россии",
        str([k for k, _ in state.memory.items()]))
    expect(
        "связь: кандидаты ушли (поняты)",
        state.relations.count_candidates() == 0,
        str(state.relations.candidates()))


def check_backlog() -> None:
    """Третья фраза ДО выучивания понимается задним числом."""
    state = _fresh_state()
    repl_learn("кот ест рыбу", state)          # кандидат 1
    repl_learn("пёс ест мясо", state)          # кандидат 2 -> связь «ест»
    repl_learn("берлин находится в франции", state)  # кандидат 3 (другая связь)
    repl_learn("лион находится в франции", state)   # связь «находится в»
    # Задний счёт: «берлин находится в франции» должен был стать фактом
    # при выучивании «находится в» (разбор известной связью).
    expect(
        "связь: задний счёт — прошлый кандидат понят",
        state.memory.get_fact("берлин находится в франции") == "франции",
        str([k for k, _ in state.memory.items()
             if "берлин" in k]))
    expect(
        "связь: обе связи выучены",
        len(state.relations.list_relations()) == 2,
        str(state.relations.list_relations()))


def check_known_relation() -> None:
    """Известная связь разбирает третью фразу сразу (без повтора)."""
    state = _learned_state()
    reply, _reason, _confidence = repl_learn("берлин находится в германии",
                                             state)
    expect(
        "связь: третья фраза разбирается сразу",
        "Услышал и запомнил: «берлин» — находится в — «германии»." in reply,
        reply)
    expect(
        "связь: третья фраза без пометки научения",
        "повторилась" not in reply,
        reply)


def check_forward_question() -> None:
    """«где R X» — вперёд: значение факта субъекта без связи."""
    state = _learned_state()
    reply, reason, confidence = repl_learn("где находится париж", state)
    expect(
        "связь: вопрос вперёд отвечает значением",
        "«париж» — находится в — «франции» (из разговора)." in reply,
        reply)
    expect(
        "связь: причина вопросная — знание",
        reason.startswith("связь: где"),
        reason)
    expect(
        "связь: уверенность знания из разговора",
        confidence == "скорее уверен",
        confidence)


def check_reverse_question() -> None:
    """«что R Y» / «кто R Y» — назад: субъекты фактов со значением Y."""
    state = _learned_state()
    what = repl_learn("что находится в франции", state)[0]
    who = repl_learn("кто находится в франции", state)[0]
    expect(
        "связь: вопрос назад (что) называет субъектов",
        "«париж»" in what and "из разговора" in what,
        what)
    expect(
        "связь: вопрос назад (кто) — та же дорога",
        "«париж»" in who,
        who)


def check_ambiguity_by_knowledge() -> None:
    """«что ест кот» — вперёд; «что ест рыбу» — назад: знание решает."""
    state = _fresh_state()
    repl_learn("кот ест рыбу", state)
    repl_learn("пёс ест мясо", state)
    forward = repl_learn("что ест кот", state)[0]
    reverse = repl_learn("что ест рыбу", state)[0]
    expect(
        "связь: «что» с субъектом-хвостом — вперёд",
        "«кот» — ест — «рыбу»" in forward,
        forward)
    expect(
        "связь: «что» со значением-хвостом — назад",
        "«кот»" in reverse and "ест «рыбу»" in reverse,
        reverse)


def check_honest_unknown() -> None:
    """Факта нет — честный зов научить, зона живёт (no_answer)."""
    from agi.core import answerkind

    state = _learned_state()
    reply, reason, confidence = repl_learn("где находится лондон", state)
    expect(
        "связь: незнание честно зовёт научить",
        "Не знаю, где «лондон»" in reply and "запомню" in reply,
        reply)
    expect(
        "связь: причина незнания — зона живёт",
        answerkind.no_answer(reason),
        reason)
    expect(
        "связь: уверенность незнания",
        confidence == "не уверен",
        confidence)


def check_question_not_candidate() -> None:
    """Фраза с вопросным словом не становится кандидатом."""
    state = _fresh_state()
    repl_learn("что ты видел про кот", state)
    repl_learn("где находится париж", state)
    expect(
        "связь: вопросы не копятся кандидатами",
        state.relations.count_candidates() == 0,
        str(state.relations.candidates()))


def check_reverse_links_free() -> None:
    """«X является Y» не пишется фактом связи — ветвь reversemind своя."""
    state = _fresh_state()
    repl_learn("москва является столицей", state)
    expect(
        "связь: «является» не кандидат и не факт связи",
        state.relations.count_candidates() == 0
        and state.memory.get_fact("москва является столицей") is None,
        str(state.relations.candidates()))


def check_no_duplicate_candidates() -> None:
    """Повтор фразы — один кандидат (дубль не накручивает науку)."""
    state = _fresh_state()
    repl_learn("париж находится в франции", state)
    repl_learn("париж находится в франции", state)
    expect(
        "связь: дубль фразы — один кандидат",
        state.relations.count_candidates() == 1,
        str(state.relations.candidates()))


def check_summary_sees_relations() -> None:
    """Сводка о слове показывает раздел «Связи»."""
    state = _learned_state()
    reply, reason, _confidence = repl_learn("что ты знаешь про париж", state)
    expect(
        "связь: сводка видит факты-связи",
        "Связи:" in reply
        and "«париж» — находится в — «франции»" in reply,
        reply)
    expect(
        "связь: причина сводки называет источник",
        "связи" in reason,
        reason)


def check_status_line() -> None:
    """«статус» честно называет выученные связи числом."""
    from agi.console import commands

    state = _learned_state()
    reply = commands.cmd_status("", state)
    expect(
        "связь: статус видит выученные связи",
        "связей-глаголов выучено: 1" in reply,
        reply)


def check_dispute_noted() -> None:
    """Спор значений одной пары X R Y называется в момент записи (этап 61 — та же честность)."""
    state = _learned_state()
    reply = repl_learn("париж находится в италии", state)[0]
    expect(
        "связь: спор значений назван при записи",
        "Мои факты спорят" in reply and "«италии»" in reply
        and "«франции»" in reply and "какой из них верен" in reply,
        reply)
    other = repl_learn("лион находится в франции", state)[0]
    expect(
        "связь: другой субъект — спора нет",
        "спорят" not in other,
        other)
    question = repl_learn("где находится париж", state)[0]
    expect(
        "связь: вопрос при споре перечисляет обе стороны",
        "«италии»" in question and "«франции»" in question,
        question)


def check_persistence() -> None:
    """Связь и факты переживают перезапуск: вопрос отвечает после."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        repl_learn("париж находится в франции", state)
        repl_learn("москва находится в россии", state)
        del state
        # Новый процесс состояния: склад и память читаются с диска.
        restarted = AppState()
        expect(
            "связь: склад пережил перезапуск",
            ("находится", "в") in restarted.relations.list_relations(),
            str(restarted.relations.list_relations()))
        reply, _reason, _confidence = repl_learn(
            "где находится париж", restarted)
        expect(
            "связь: вопрос отвечает после перезапуска",
            "«франции»" in reply,
            reply)
        instant = repl_learn("берлин находится в германии", restarted)[0]
        expect(
            "связь: третья фраза после перезапуска — сразу",
            "«берлин» — находится в — «германии»" in instant,
            instant)
        del restarted
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_live_program() -> None:
    """Живой запуск (двойной клик): выучивание и вопрос в настоящем цикле."""
    from checklib import run_program

    data = isolated_data_dir()
    try:
        first = run_program(
            "париж находится в франции\n"
            "москва находится в россии\n"
            "где находится париж\n"
            "выход\n")
        expect(
            "связь: живой запуск выучил связь",
            "поняла сама" in first.stdout
            and "повторилась в двух" in first.stdout,
            first.stdout[-400:])
        expect(
            "связь: живой вопрос ответил значением",
            "«париж» — находится в — «франции»" in first.stdout,
            first.stdout[-400:])
        second = run_program(
            "что находится в франции\n"
            "выход\n")
        expect(
            "связь: перезапуск — вопрос назад отвечает субъектом",
            "«париж»" in second.stdout
            and "находится в «франции»" in second.stdout,
            second.stdout[-400:])
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 177 одной командой."""
    check_first_phrase_fallback()
    check_learn_by_repeat()
    check_backlog()
    check_known_relation()
    check_forward_question()
    check_reverse_question()
    check_ambiguity_by_knowledge()
    check_honest_unknown()
    check_question_not_candidate()
    check_reverse_links_free()
    check_no_duplicate_candidates()
    check_summary_sees_relations()
    check_status_line()
    check_dispute_noted()
    check_persistence()
    check_live_program()


if __name__ == "__main__":
    run_all()
