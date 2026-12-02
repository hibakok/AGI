# -*- coding: utf-8 -*-
"""Проверки этапа 39 (формы слов в синонимах): морфология — шаг 4.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage33_check.py. Способность этапа (уровень 7 «Глобальных
планов»): слово без точного факта, без синонима и без формы среди
ключей памяти находит факт через словарь синонимов по корню —
«что такое столицей» с парой «москва = столица» и фактом «москва»
получит факт с честной пометкой «похоже на форму слова … синонима …»
вместо пустого «мне нечего ответить».
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _capital_state():
    """Состояние примера: факт о Москве и пара синонимов со «столицей»."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.synonyms.add("москва", "столица")
    return state


def check_form_pair_brick() -> None:
    """Кирпичик Synonyms.form_pair: форма находит словарное слово.

    Корень совпал у одного словарного слова — оно и вернулось; точное
    слово — не кандидат (дело точного поиска); чужое слово — None;
    два словарных слова с тем же корнем — честно None; пустой словарь —
    None.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.synonyms.add("москва", "столица")
    expect("форма: словарное слово по корню",
           state.synonyms.form_pair("столицей") == "столица", "")
    expect("форма: точное слово — не кандидат",
           state.synonyms.form_pair("столица") is None, "")
    expect("форма: чужое слово — None",
           state.synonyms.form_pair("кофе") is None, "")

    two = AppState(ram=True)
    two.synonyms.add("москва", "столица")
    two.synonyms.add("столицы", "главный город")
    expect("форма: два кандидата — честно None",
           two.synonyms.form_pair("столицей") is None, "")

    expect("форма: пустой словарь — None",
           AppState(ram=True).synonyms.form_pair("столицей") is None, "")


def check_synonym_form_lookup() -> None:
    """Кирпичик synonym_form_lookup: границы честного поиска.

    Один синоним с фактом — найдено; многословная фраза без подходящей
    стороны — None (этап 48 научил словарь многословным формам сторон);
    два синонима с фактами — честно None; у синонима нет факта — None;
    чужое слово — None.
    """
    from agi.core import facts
    from agi.core.state import AppState

    state = _capital_state()
    expect("поиск: факт через синоним по форме",
           facts.synonym_form_lookup("что такое столицей", state)
           == ("москва", "столица россии", "столицей", "столица"), "")
    expect("поиск: многословная фраза без подходящей стороны — None",
           facts.synonym_form_lookup("что такое столицей россии", state)
           is None, "")
    expect("поиск: чужое слово — None",
           facts.synonym_form_lookup("что такое кофе", state) is None, "")

    two_facts = _capital_state()
    two_facts.memory.set_fact("город", "населённый пункт")
    two_facts.synonyms.add("столица", "город")
    expect("поиск: два синонима с фактами — честно None",
           facts.synonym_form_lookup("что такое столицей", two_facts)
           is None, "")

    no_fact = AppState(ram=True)
    no_fact.synonyms.add("москва", "столица")
    expect("поиск: у синонима нет факта — None",
           facts.synonym_form_lookup("что такое столицей", no_fact)
           is None, "")


def check_synonym_form_reply() -> None:
    """Кирпичик synonym_form_reply: оговорка, причина, уверенность."""
    from agi.core import facts

    state = _capital_state()
    reply, reason, confidence = facts.synonym_form_reply(
        "москва", "столица россии", "столицей", "столица", state)
    expect("ответ: оговорка о форме и синониме",
           reply.startswith("«столицей» — похоже на форму слова "
                            "«столица», синонима «москва»"), reply)
    expect("ответ: сам факт при оговорке",
           "Я это помню: москва = столица россии." in reply, reply)
    expect("ответ: причина называет всю цепочку",
           reason == "факт из памяти «москва» (по форме слова: "
                     "«столицей» похожа на «столица» — синоним «москва»)",
           reason)
    expect("ответ: уверенность не выше «скорее уверен»",
           confidence == "скорее уверен", confidence)


def check_thinking_path() -> None:
    """Путь мышления: синоним по форме в живом вопросе.

    «что такое столицей» — факт с честной пометкой и уверенностью
    «скорее уверен»; фраза закрывается (не слепая зона); точный
    синоним «что такое столица» — прежний ответ без пометки формы;
    форма ключа важнее формы синонима (факт «столица» в памяти
    отвечает сам).
    """
    from agi.core import mind

    state = _capital_state()
    reply, reason, confidence = mind.think_with_source(
        "что такое столицей", state)
    expect("путь: ответ с пометкой формы и синонима",
           "похоже на форму слова «столица», синонима «москва»" in reply
           and "Я это помню: москва = столица россии." in reply, reply)
    expect("путь: причина с формой и синонимом",
           "(по форме слова: «столицей» похожа на «столица» — "
           "синоним «москва»)" in reason, reason)
    expect("путь: уверенность «скорее уверен»",
           confidence == "скорее уверен", confidence)
    expect("путь: фраза закрывается (не слепая зона)",
           mind.no_answer(reason) is False, reason)

    exact = mind.think_with_source("что такое столица", state)
    expect("путь: точный синоним — прежний ответ без пометки формы",
           "«столица» — синоним «москва» по вашему словарю." in exact[0]
           and "похоже на форму" not in exact[0], exact[0])

    direct = _capital_state()
    direct.memory.set_fact("столица", "главный город")
    key_form = mind.think_with_source("что такое столицей", direct)
    expect("путь: форма ключа важнее формы синонима",
           "похоже на форму слова «столица», которое я знаю" in key_form[0],
           key_form[0])


def check_synonym_form_e2e() -> None:
    """Сквозная проверка (этап 39): синоним по форме вживую.

    Пользователь заводит факт и пару синонимов, спрашивает слово
    в падежной форме — Агни честно отвечает фактом с пометкой.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage39_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        talk = ("запомни москва = столица россии\n"
                "синоним москва = столица\n"
                "что такое столицей\n"
                "почему\n"
                "выход\n")
        live = run_program(talk)
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: синоним по форме вживую с пометкой",
               "похоже на форму слова «столица», синонима «москва»"
               in live.stdout
               and "Я это помню: москва = столица россии." in live.stdout,
               live.stdout[-400:])
        expect("сквозная: «почему» честно называет форму и синонима",
               "по форме слова: «столицей» похожа на «столица» — "
               "синоним «москва»" in live.stdout, live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 39 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_form_pair_brick()
    check_synonym_form_lookup()
    check_synonym_form_reply()
    check_thinking_path()
    check_synonym_form_e2e()
