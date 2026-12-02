# -*- coding: utf-8 -*-
"""Проверки этапа 36 (факт по форме слова): морфология — шаг 1.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage33_check.py. Способность этапа (уровень 7 «Глобальных
планов»): пользователь спрашивает «что такое столицу» — прямой
поиск не находит ключ «столицу», но у него общий корень с фактом
«столица» (грубая морфология, core/morph.py) — Агни показывает факт
с честной оговоркой «похоже на форму слова» и уверенностью не выше
«скорее уверен». Два кандидата в памяти — честно не угадываются;
многословная фраза форм не подбирает.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _capital_state():
    """Состояние примера: столица со ссылкой из Москвы."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("столица", "главный город")
    state.memory.set_fact("москва", "столица россии")
    return state


def check_stem_brick() -> None:
    """Кирпичик stem: корень — слово без самого длинного окончания.

    Косвенные падежи режутся до корня, короткое усечение не делается
    («пара» не превращается в «пар»), чужого окончания нет — слово
    как есть.
    """
    from agi.core import morph

    expect("корень: винительный падеж режется",
           morph.stem("столицу") == "столиц", morph.stem("столицу"))
    expect("корень: дательный падеж режется",
           morph.stem("столице") == "столиц", morph.stem("столице"))
    expect("корень: творительный множественного — длинное окончание",
           morph.stem("столицами") == "столиц", morph.stem("столицами"))
    expect("корень: именительный тоже режется до того же корня",
           morph.stem("столица") == "столиц", morph.stem("столица"))
    expect("корень: короткое усечение не делается — «пара» не «пар»",
           morph.stem("пара") == "пара", morph.stem("пара"))
    expect("корень: без окончания слово как есть",
           morph.stem("стол") == "стол", morph.stem("стол"))
    expect("корень: «году» не режется в «год» — корень короток",
           morph.stem("году") == "году", morph.stem("году"))


def check_alike_brick() -> None:
    """Кирпичик alike: один корень — вероятная форма слова.

    Формы одного слова похожи, разные слова с коротким усечением —
    нет, чужие слова — нет.
    """
    from agi.core import morph

    expect("форма: «столицу» и «столица» — один корень",
           morph.alike("столицу", "столица") is True, "")
    expect("форма: «стол» и «столы» — один корень",
           morph.alike("стол", "столы") is True, "")
    expect("форма: «москва» и «москве» — один корень",
           morph.alike("москва", "москве") is True, "")
    expect("форма: «пара» и «пар» — не форма (корень короток)",
           morph.alike("пара", "пар") is False, "")
    expect("форма: чужие слова — не форма",
           morph.alike("москва", "париж") is False, "")


def check_form_lookup() -> None:
    """Кирпичик form_lookup: единственный кандидат по корню / None.

    «столицу» находит («столица», значение, «столицу»); два кандидата
    («стол» и «столы») — честно None; многословная фраза — None;
    пустая память — None; своё точное слово кандидатом не считается.
    """
    from agi.core import facts
    from agi.core.state import AppState

    state = _capital_state()
    found = facts.form_lookup("что такое столицу", state)
    expect("подбор: форма нашла факт столицы",
           found == ("столица", "главный город", "столицу"), str(found))

    two = AppState(ram=True)
    two.memory.set_fact("стол", "мебель")
    two.memory.set_fact("столы", "мебель множественного")
    expect("подбор: два кандидата — честно не угадывается",
           facts.form_lookup("что такое столе", two) is None, "")

    multi = AppState(ram=True)
    multi.memory.set_fact("стол", "мебель")
    expect("подбор: многословная фраза форм не подбирает",
           facts.form_lookup("что такое красная столица", multi) is None, "")
    expect("подбор: пустая память — None",
           facts.form_lookup("что такое столицу",
                             AppState(ram=True)) is None, "")
    expect("подбор: точное слово — не кандидат для самого себя",
           facts.form_lookup("что такое столица", state) is None, "")


def check_form_reply() -> None:
    """Кирпичики form_reply и _downgrade: оговорка, причина, уверенность.

    Ответ честно оговаривается формой («похоже на форму слова»),
    причина называет и факт, и форму, «уверен» понижается до «скорее
    уверен», «не уверен» не трогается (ниже некуда — цепочка уже
    ослабила), цепочки и ссылки работают как у прямого факта.
    """
    from agi.core import facts
    from agi.core.state import AppState

    state = _capital_state()
    reply, reason, confidence = facts.form_reply(
        "столица", "главный город", "столицу", state)
    expect("ответ: оговорка о форме перед фактом",
           reply.startswith("«столицу» — похоже на форму слова "
                            "«столица», которое я знаю:"), reply[:70])
    expect("ответ: сам факт назван", "столица = главный город" in reply, reply)
    expect("ответ: ссылка вверх работает как у прямого",
           "На «столица» ссылаются:" in reply, reply)
    expect("ответ: причина называет форму",
           reason == "факт из памяти «столица» "
                     "(по форме слова: «столицу» похожа на «столица»)",
           reason)
    expect("ответ: уверенность понижена до «скорее уверен»",
           confidence == "скорее уверен", confidence)

    expect("ответ: «не уверен» понижать незачем",
           facts._downgrade("не уверен") == "не уверен",
           facts._downgrade("не уверен"))
    expect("ответ: «скорее уверен» не меняется",
           facts._downgrade("скорее уверен") == "скорее уверен",
           facts._downgrade("скорее уверен"))
    expect("ответ: «уверен» понижается",
           facts._downgrade("уверен") == "скорее уверен",
           facts._downgrade("уверен"))

    deep = AppState(ram=True)
    deep.memory.set_fact("столица", "главный город")
    deep.memory.set_fact("главный", "большой важный")
    deep.memory.set_fact("большой", "огромный размер")
    _reply, _reason, deep_confidence = facts.form_reply(
        "столица", "главный город", "столицу", deep)
    expect("ответ: длинная цепочка — уверенность «не уверен» и так",
           deep_confidence == "не уверен", deep_confidence)


def check_morph_path() -> None:
    """Путь мышления: факт по форме в приоритете, честные границы.

    «что такое столицу» — факт по форме с оговоркой (не обратная
    цепочка и не запасной); фраза закрывается (no_answer False — зона
    не создаётся); точное слово отвечает точным фактом без оговорки;
    чужое слово — запасной ответ.
    """
    from agi.core import mind
    from agi.core.state import AppState

    state = _capital_state()
    reply, reason, confidence = mind.think_with_source(
        "что такое столицу", state)
    expect("путь: ответ по форме с оговоркой",
           reply.startswith("«столицу» — похоже на форму слова"),
           reply[:60])
    expect("путь: причина называет форму",
           "(по форме слова: «столицу» похожа на «столица»)" in reason,
           reason)
    expect("путь: уверенность — скорее уверен",
           confidence == "скорее уверен", confidence)
    expect("путь: фраза закрыта — слепой зоны нет",
           mind.no_answer(reason) is False, reason)

    exact = mind.think_with_source("что такое столица", state)
    expect("путь: точное слово — точный факт без оговорки",
           exact[0].startswith("Я это помню: столица = главный город"),
           exact[0][:60])

    strange = mind.think_with_source(
        "что такое фывапролдж", AppState(ram=True))
    expect("путь: чужое слово — запасной ответ",
           mind.is_fallback(strange[1]) is True, strange[1])

    # Приоритет над опечаткой урока: форма — законный язык, опечатка —
    # случайность. Факт «столы» по корню «стол» побеждает урок «стол»
    # с расстоянием 2 правок.
    both = AppState(ram=True)
    both.memory.set_fact("столы", "мебель множественного")
    both.lessons.teach("стол", "мебель")
    by_form = mind.think_with_source("что такое столом", both)
    expect("путь: форма главнее опечатки урока",
           by_form[0].startswith("«столом» — похоже на форму слова «столы»"),
           by_form[0][:60])


def check_morph_e2e() -> None:
    """Сквозная проверка (этап 36): форма слова в живом диалоге.

    Пользователь учит факт про столицу и спрашивает в другом падеже —
    Агни отвечает фактом с честной оговоркой; «почему» объясняет
    подбор формы.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage36_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        talk = ("запомни столица = главный город\n"
                "что такое столицу\n"
                "почему\n"
                "выход\n")
        live = run_program(talk)
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: форма слова нашла факт вживую",
               "«столицу» — похоже на форму слова «столица»"
               in live.stdout
               and "столица = главный город" in live.stdout,
               live.stdout[-400:])
        expect("сквозная: «почему» объясняет подбор формы",
               "по форме слова: «столицу» похожа на «столица»"
               in live.stdout, live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 36 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_stem_brick()
    check_alike_brick()
    check_form_lookup()
    check_form_reply()
    check_morph_path()
    check_morph_e2e()
