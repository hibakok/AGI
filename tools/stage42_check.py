# -*- coding: utf-8 -*-
"""Проверки этапа 42 (факт по форме слов): морфология — шаг 6.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage33_check.py. Способность этапа (уровень 7 «Глобальных
планов»): многословный ключ факта, спросимый в других формах слов,
находится — «что такое столице франции» при факте «столица франции
= париж» получит факт с честной пометкой «похоже на формы слов».
Пословное сравнение вынесено в общий кирпичик morph.match_words
(им же пользуется и поиск уроков, этап 40) — одно место правила.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _france_state():
    """Состояние примера: факт о столице Франции."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("столица франции", "париж")
    return state


def check_match_words_brick() -> None:
    """Кирпичик morph.match_words: пословное сравнение, честные границы.

    Формы — все слова совпали точно или корнем, хоть одно формой;
    разное число слов — None; чужое слово — None; все точны — None;
    короткий корень — не форма.
    """
    from agi.core import morph

    expect("слова: фразы в других формах — список пар",
           morph.match_words(["столице", "франции"], ["столица", "франция"])
           == [("столице", "столица"), ("франции", "франция")], "")
    expect("слова: часть слов точно, часть формой",
           morph.match_words(["столица", "франции"], ["столица", "франция"])
           == [("франции", "франция")], "")
    expect("слова: разное число слов — None",
           morph.match_words(["столице", "франции", "красивой"],
                             ["столица", "франция"]) is None, "")
    expect("слова: чужое слово — None",
           morph.match_words(["столице", "италии"], ["столица", "франция"])
           is None, "")
    expect("слова: все слова точны — None",
           morph.match_words(["столица", "франции"], ["столица", "франции"])
           is None, "")
    expect("слова: короткий корень — не форма",
           morph.match_words(["утра", "доброго"], ["утро", "доброе"])
           is None, "")


def check_form_phrase_lookup() -> None:
    """Кирпичик form_phrase_lookup: границы честного поиска.

    Многословная фраза в формах — найдено; одно слово — дело
    form_lookup (None); два кандидата — честно None; точная фраза —
    дело точного поиска (None); пустая память — None.
    """
    from agi.core import facts
    from agi.core.state import AppState

    state = _france_state()
    expect("поиск: многословный ключ по формам слов",
           facts.form_phrase_lookup("что такое столице франции", state)
           == ("столица франции", "париж", "столице франции",
               [("столице", "столица")]), "")
    expect("поиск: одно слово — дело form_lookup",
           facts.form_phrase_lookup("что такое столицу", state) is None, "")
    expect("поиск: точная фраза — не форма",
           facts.form_phrase_lookup("что такое столица франции", state)
           is None, "")
    expect("поиск: пустая память — None",
           facts.form_phrase_lookup(
               "что такое столице франции",
               AppState(ram=True)) is None, "")

    two = AppState(ram=True)
    two.memory.set_fact("столица франции", "париж")
    two.memory.set_fact("столицу франции", "лион")
    expect("поиск: два кандидата — честно None",
           facts.form_phrase_lookup("что такое столице франции", two)
           is None, "")

    planet = AppState(ram=True)
    planet.memory.set_fact("красная планета", "марс")
    expect("поиск: обе формы слов — обе в списке",
           facts.form_phrase_lookup("что такое красной планете", planet)
           == ("красная планета", "марс", "красной планете",
               [("красной", "красная"), ("планете", "планета")]), "")


def check_form_phrase_reply() -> None:
    """Кирпичик form_phrase_reply: оговорка, причина, уверенность."""
    from agi.core import facts

    state = _france_state()
    reply, reason, confidence = facts.form_phrase_reply(
        "столица франции", "париж", "столице франции",
        [("столице", "столица")], state)
    expect("ответ: оговорка о формах слов",
           reply.startswith("«столице франции» — похоже на формы слов "
                            "«столица франции», которые я знаю:"), reply)
    expect("ответ: сам факт при оговорке",
           "Я это помню: столица франции = париж." in reply, reply)
    expect("ответ: причина называет формы пословно",
           reason == "факт из памяти «столица франции» "
                     "(по форме слов: «столице» похожа на «столица»)",
           reason)
    expect("ответ: уверенность не выше «скорее уверен»",
           confidence == "скорее уверен", confidence)


def check_thinking_path() -> None:
    """Путь мышления: факт по форме слов в живом вопросе.

    «что такое столице франции» — факт с пометкой и уверенностью
    «скорее уверен»; фраза закрывается (не слепая зона); точная фраза
    — прежний точный факт; форма одного слова работает как раньше
    (этап 36); однословный вопрос не мешает многословному факту.
    """
    from agi.core import mind

    state = _france_state()
    state.memory.set_fact("столица", "главный город")
    reply, reason, confidence = mind.think_with_source(
        "что такое столице франции", state)
    expect("путь: ответ с пометкой форм слов",
           "похоже на формы слов «столица франции»" in reply
           and "Я это помню: столица франции = париж." in reply, reply)
    expect("путь: причина с формами",
           "(по форме слов: «столице» похожа на «столица»)" in reason,
           reason)
    expect("путь: уверенность «скорее уверен»",
           confidence == "скорее уверен", confidence)
    expect("путь: фраза закрывается (не слепая зона)",
           mind.no_answer(reason) is False, reason)

    exact = mind.think_with_source("что такое столица франции", state)
    expect("путь: точная фраза — точный факт без пометки",
           "Я это помню: столица франции = париж." in exact[0]
           and "форм" not in exact[1], exact[1])

    single = mind.think_with_source("что такое столицу", state)
    expect("путь: форма одного слова — прежний путь этапа 36",
           "похоже на форму слова «столица», которое я знаю" in single[0],
           single[0])


def check_form_phrase_e2e() -> None:
    """Сквозная проверка (этап 42): факт по форме слов вживую.

    Пользователь учит многословный факт и спрашивает его в других
    формах слов — Агни честно отвечает фактом с пометкой.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage42_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        talk = ("запомни столица франции = париж\n"
                "что такое столице франции\n"
                "почему\n"
                "выход\n")
        live = run_program(talk)
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: факт по форме слов вживую с пометкой",
               "«столице франции» — похоже на формы слов «столица "
               "франции», которые я знаю:" in live.stdout
               and "Я это помню: столица франции = париж." in live.stdout,
               live.stdout[-500:])
        expect("сквозная: «почему» честно называет формы",
               "по форме слов: «столице» похожа на «столица»"
               in live.stdout,
               live.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 42 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_match_words_brick()
    check_form_phrase_lookup()
    check_form_phrase_reply()
    check_thinking_path()
    check_form_phrase_e2e()
