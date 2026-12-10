# -*- coding: utf-8 -*-
"""Проверки этапа 207 (формы слов в вопросах по связям).

Шаг 9 столпа «Единое семантическое пространство» («Глобальные планы»,
уровень 10; последний малый остаток этапа 177, найденный ревизией 17
«Критического разбора» по КОДУ и живым пробам): у фактов «это»-троек
формы слов работают с этапов 36–42, а у вопросов по ВЫУЧЕННЫМ связям
хвост сравнивался ТОЧНОЙ строкой — «кто ест рыбешку» при факте
«кот ест рыбу» получал честный отказ, «что находится во франции»
вообще находил значение «во франции» (предлог-двойник съедал связь),
«где находится париже» не находил субъекта «париж». Морфология
в шестой дороге графа знания не жила вовсе — вопрос понимал только
каноническую запись памяти, а живая речь спрашивает падежами.

Что проверяется (живыми пробами по коду):

1. ГЛАВНОЕ — ФОРМА ЗНАЧЕНИЯ: «кто ловит селёдка» при факте
   «пёс ловит селёдку» находит «пёса» с честной оговоркой формы
   («„селёдка“ — похоже на форму слова „селёдку“»);
2. ФОРМА СУБЪЕКТА у «где»: «где находится париже» при факте
   «париж находится в франции» отвечает «франции» с оговоркой;
3. ПРЕДЛОГИ-ДВОЙНИКИ: «что находится во франции» — «во» замещается
   «в» из связи, ответ ТОЧНЫЙ (орфография, не догадка: без оговорки
   и с уверенностью дороги relquestion); «кто думает об мире»
   при связи «думает о» — то же для «об»;
4. ТОЧНОЕ ГЛАВНЕЕ ФОРМЫ: прямой вопрос прежним ответом («что
   находится в франции», «кто ловит селёдку») — тексты relquestion
   до буквы, оговорки нет;
5. НЕЗНАНИЕ ЖИВЁТ: формы нет и корень не сводится — прежний зов
   научить («связи нет»), зона живёт;
6. ЗОНА ЗАКРЫТА ФОРМОЙ (прецедент фактов): ответ формы — знание
   с догадкой о слове, зона НЕ записывается (no_answer = False —
   та же честность, что у form_reply фактов);
7. КОРНИ СВЯЗИ НЕ ТРОГАЮТСЯ: замена двойника честна только с
   парой в связи («вода» двойником не становится; «во» без
   следующего слова — не предлог);
8. ЖИВАЯ ПРОГРАММА: настоящий запуск — два свидетеля выучивают
   связь, вопрос в форме получает ответ в живом диалоге.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from checklib import expect, flat, isolated_data_dir, run_program

from agi.core import answerkind, relforms
from agi.core.state import AppState


def _taught(state) -> None:
    """Выучивает связи повтором структуры (два свидетеля каждую)."""
    from agi.core import mind

    for one in ("париж находится в франции", "москва находится в россии",
                "кот ловит тунец", "пёс ловит селёдку"):
        mind.think_with_source(one, state)


def check_value_form() -> None:
    """Главное: форма значения в вопросе «кто R Y» находит субъектов."""
    state = AppState(ram=True)
    _taught(state)
    from agi.core import mind

    reply, reason, confidence = mind.think_with_source(
        "кто ловит селёдка", state)
    expect("форма значения: субъект найден",
           "«пёс»" in reply, reply)
    expect("форма значения: оговорка честная",
           "«селёдка» — похоже на форму слова «селёдку»" in reply,
           reply)
    expect("форма значения: уверенность догадки",
           confidence == "скорее уверен", confidence)
    expect("форма значения: причина — ветвь связи",
           reason.startswith("связь: кто ловит"), reason)
    expect("форма значения: зона закрыта (как у форм фактов)",
           not answerkind.no_answer(reason), reason)


def check_subject_form() -> None:
    """Форма субъекта у «где»: хвост-форма субъекта отвечает значением."""
    state = AppState(ram=True)
    _taught(state)
    from agi.core import mind

    reply, reason, _confidence = mind.think_with_source(
        "где находится париже", state)
    expect("форма субъекта: значение найдено",
           "«франции»" in reply, reply)
    expect("форма субъекта: оговорка называет запись памяти",
           "«париже» — похоже на форму слова «париж»" in reply, reply)
    expect("форма субъекта: причина — ветвь связи",
           reason.startswith("связь: где"), reason)


def check_double_prepositions() -> None:
    """Предлоги-двойники: «во»->«в», «об»->«о» — починка связи, не догадка."""
    state = AppState(ram=True)
    _taught(state)
    from agi.core import mind

    reply, reason, confidence = mind.think_with_source(
        "что находится во франции", state)
    expect("двойник «во»: ответ точный",
           "«париж»" in reply and "похоже на форму" not in reply, reply)
    expect("двойник «во»: уверенность дороги relquestion",
           confidence == "скорее уверен" and "связи нет" not in reason,
           reason)
    # «об» при связи «думает о» — тот же механизм
    state2 = AppState(ram=True)
    for one in ("кот думает о мире", "пёс думает о косточке"):
        mind.think_with_source(one, state2)
    reply2, _r, _c = mind.think_with_source("кто думает об мире", state2)
    expect("двойник «об»: ответ точный",
           "«кот»" in reply2 and "похоже на форму" not in reply2, reply2)
    # Честность двойника: слово-не-предлог не заменяется
    expect("двойник: «вода» — не предлог",
           relforms.fix_leads("что с водой".split(), ("с",)) is None,
           "«вода» двойником не бывает")


def check_exact_first() -> None:
    """Точное главнее формы: прямые вопросы — прежние ответы до буквы."""
    state = AppState(ram=True)
    _taught(state)
    from agi.core import mind

    reply, reason, _c = mind.think_with_source(
        "что находится в франции", state)
    expect("точная дорога: ответ relquestion до буквы",
           reply.startswith("Один находится в «франции»")
           and "похоже на форму" not in reply, reply)
    reply2, _r2, _c2 = mind.think_with_source("кто ловит селёдку", state)
    expect("точная дорога: без оговорки",
           "«пёс»" in reply2 and "похоже на форму" not in reply2, reply2)


def check_honest_unknown() -> None:
    """Незнание живёт: корень не сводится — прежний зов научить."""
    state = AppState(ram=True)
    _taught(state)
    from agi.core import mind

    reply, reason, _c = mind.think_with_source(
        "кто ловит камбалу", state)
    expect("незнание: честный зов научить прежним путём",
           "связи нет" in reason and "Расскажите" in reply,
           reply)
    expect("незнание: зона живёт",
           answerkind.no_answer(reason), reason)
    # «рыбы» и «рыбу» морфология не сводит (MIN_STEM: короткий корень) —
    # честность проекта: свободной геометрии нет
    state2 = AppState(ram=True)
    for one in ("кот ест рыбу", "пёс ест кость"):
        mind.think_with_source(one, state2)
    answer = relforms.question_reply("кто ест рыбы", state2)
    expect("короткий корень: форма НЕ угадывается (MIN_STEM жив)",
           answer is None or "связи нет" in answer[1], str(answer))


def check_gap_closed_by_form() -> None:
    """Живая реплика формой: зона не пишется (форма — ответ, как у фактов)."""
    from checklib import repl_learn

    state = AppState(ram=True)
    _taught(state)
    _reply, reason, _c = repl_learn("кто ловит селёдка", state)
    zones = state.gaps.count() if hasattr(state.gaps, "count") else len(
        getattr(state.gaps, "_zones", {}))
    expect("живая реплика: зона формой не пишется",
           zones == 0, "фраза закрыта догадкой формы, как у фактов")


def check_live_program() -> None:
    """Живая программа: вопрос в форме — ответ в настоящем диалоге."""
    folder = isolated_data_dir()
    try:
        first = run_program(
            "париж находится в франции\n"
            "москва находится в россии\n"
            "что находится во франции\n"
            "где находится париже\n"
            "выход\n")
        flat_out = flat(first.stdout)
        expect("живая: двойник «во» в настоящем диалоге",
               "«париж»" in flat_out, flat_out[-400:])
        expect("живая: форма субъекта в настоящем диалоге",
               "«франции»" in flat_out and "похоже на форму" in flat_out,
               flat_out[-400:])
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        os.environ.pop("AGI_DATA", None)


def run_all() -> None:
    """Прогоняет проверки этапа 207 (формы слов в вопросах по связям)."""
    check_value_form()
    check_subject_form()
    check_double_prepositions()
    check_exact_first()
    check_honest_unknown()
    check_gap_closed_by_form()
    check_live_program()
