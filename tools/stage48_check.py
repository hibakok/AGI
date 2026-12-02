# -*- coding: utf-8 -*-
"""Проверки этапа 48 (формы слов в синонимах многословных фраз):
морфология — шаг 8 (уровень 7 «Глобальных планов»).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage39_check.py. Способность этапа: стороны пар синонимов бывают
многословными («столица = главный город»), и их формы тоже честно
подбираются — «что такое главному городу» найдёт факт «столица» через
сторону «главный город» пословно по корню (общий кирпичик
morph.match_words, тот же, что у уроков и фактов). Ровное совпадение
и два кандидата — честно None; оговорка и причина согласуют число
слов («форма слова» / «формы слов»).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _city_state():
    """Состояние примера: пара «столица = главный город», факт «столица»."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.synonyms.add("столица", "главный город")
    state.memory.set_fact("столица", "центр государства")
    return state


def check_form_pair_brick() -> None:
    """Кирпичик Synonyms.form_pair: форма многословной стороны.

    «главному городу» найдёт сторону «главный город» (пословно по
    корню); однословная форма работает как раньше (этап 39); ровное
    совпадение и чужие слова — None; два кандидата — честно None.
    """
    from agi.core.state import AppState

    state = _city_state()
    expect("кирпичик: многословная форма находит сторону",
           state.synonyms.form_pair("главному городу") == "главный город",
           str(state.synonyms.form_pair("главному городу")))
    expect("кирпичик: однословная форма — как раньше (этап 39)",
           state.synonyms.form_pair("столицей") == "столица", "")
    expect("кирпичик: ровная сторона — None (дело точного поиска)",
           state.synonyms.form_pair("главный город") is None, "")
    expect("кирпичик: чужая фраза — None",
           state.synonyms.form_pair("маленький посёлок") is None, "")
    expect("кирпичик: другое число слов — None",
           state.synonyms.form_pair("главному городу столицы") is None, "")

    two = _city_state()
    two.synonyms.add("главному городу", "посёлок")
    expect("кирпичик: два кандидата — честно None",
           two.synonyms.form_pair("главными городами") is None, "")

    empty = AppState(ram=True)
    expect("кирпичик: пустой словарь — None",
           empty.synonyms.form_pair("главному городу") is None, "")


def check_lookup_brick() -> None:
    """Кирпичик synonym_form_lookup: факт через многословную сторону.

    «что такое главному городу» найдёт факт «столица» через сторону
    «главный город»; два синонима с фактами — честно None; у синонима
    нет факта — None; чужое слово — None.
    """
    from agi.core import facts
    from agi.core.state import AppState

    state = _city_state()
    expect("поиск: факт через многословную сторону",
           facts.synonym_form_lookup("что такое главному городу", state)
           == ("столица", "центр государства", "главному городу",
               "главный город"), "")

    two = _city_state()
    two.synonyms.add("главный город", "центр")
    two.memory.set_fact("центр", "середина")
    expect("поиск: два синонима с фактами — честно None",
           facts.synonym_form_lookup("что такое главному городу", two)
           is None, "")

    no_fact = AppState(ram=True)
    no_fact.synonyms.add("столица", "главный город")
    expect("поиск: у синонима нет факта — None",
           facts.synonym_form_lookup("что такое главному городу", no_fact)
           is None, "")

    expect("поиск: чужое слово — None",
           facts.synonym_form_lookup("что такое кофе", state) is None, "")


def check_reply_brick() -> None:
    """Кирпичик synonym_form_reply: согласование числа слов.

    Многословная форма — «похоже на формы слов», причина — «по формам
    слов ... похоже»; однословная — прежний текст этапа 39 («форма
    слова», «похожа»), оговорка и уверенность — как раньше.
    """
    from agi.core import facts

    state = _city_state()
    reply, reason, confidence = facts.synonym_form_reply(
        "столица", "центр государства", "главному городу",
        "главный город", state)
    expect("ответ: многословная оговорка — формы слов",
           reply.startswith("«главному городу» — похоже на формы слов "
                            "«главный город», синонима «столица»"), reply)
    expect("ответ: причина согласована с числом слов",
           reason == "факт из памяти «столица» (по формам слов: "
                     "«главному городу» похоже на «главный город» — "
                     "синоним «столица»)", reason)
    expect("ответ: уверенность — скорее уверен",
           confidence == "скорее уверен", confidence)

    single = _city_state()
    single.synonyms.add("москва", "столица")
    single.memory.set_fact("москва", "столица россии")
    reply, reason, _confidence = facts.synonym_form_reply(
        "москва", "столица россии", "столицей", "столица", single)
    expect("ответ: однословная оговорка — как раньше (этап 39)",
           reply.startswith("«столицей» — похоже на форму слова "
                            "«столица», синонима «москва»"), reply)
    expect("ответ: однословная причина — как раньше",
           reason == "факт из памяти «москва» (по форме слова: "
                     "«столицей» похожа на «столица» — синоним "
                     "«москва»)", reason)


def check_think_path() -> None:
    """Путь мышления: «что такое главному городу» — факт с оговоркой."""
    from checklib import mind_reply
    from agi.core.state import AppState

    state = _city_state()
    reply = mind_reply(state, "что такое главному городу")
    expect("мышление: факт находится через многословную форму",
           "Я это помню: столица = центр государства." in reply, reply)
    expect("мышление: оговорка честно помечает догадку",
           "похоже на формы слов «главный город», синонима «столица»"
           in reply, reply)


def check_synonym_form_e2e() -> None:
    """Сквозная проверка (этап 48): многословная форма в живом диалоге.

    Живой запуск: пользователь заводит пару «столица = главный город»
    и факт о «столице», спрашивает «что такое главному городу» —
    Агни находит факт через сторону пары пословно по корню, честно
    помечает догадку, а «почему» называет всю цепочку.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage48_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "синоним столица = главный город\n"
            "запомни столица = центр государства\n"
            "что такое главному городу\n"
            "почему\nвыход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: факт найден через многословную форму",
               "Я это помню: столица = центр государства." in live.stdout,
               live.stdout[-500:])
        expect("сквозная: оговорка о формах слов",
               "похоже на формы слов «главный город»" in live.stdout,
               live.stdout[-500:])
        expect("сквозная: «почему» называет цепочку догадки",
               "по формам слов" in live.stdout, live.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 48 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_form_pair_brick()
    check_lookup_brick()
    check_reply_brick()
    check_think_path()
    check_synonym_form_e2e()
