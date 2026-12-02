"""Проверки этапа 22 (темы разговора по нескольким словам): альтернативы «и».

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage21_check.py. Способность этапа: слова фильтра тем, соединённые
союзом «и», — альтернативы: «о чём мы говорили больше всего про кофе
и зонт» — темы только по вопросам со словом «кофе» или «зонт» (слова
одной группы — все сразу, как у фильтра без «и»). Составной вопрос
не делится по «и», когда «и» сидит внутри фильтра тем (кирпичик
mind._split_composite), — обычные составные вопросы делятся как раньше.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply, run_program


def _reason(state, phrase: str) -> str:
    """Причина ответа на фразу (для проверки «почему» у тем с «и»)."""
    from agi.core import mind

    return mind.think_with_source(phrase, state)[1]


def check_alternatives_unit() -> None:
    """Кирпичики этапа 22: группы фильтра и деление составного вопроса.

    «кофе и зонт» — две группы альтернатив; многословная часть остаётся
    одной группой («красная планета»); без «и» — одна группа (как
    раньше); пустой фильтр — группы пусты. Вопрос подходит, если в нём
    есть все слова любой группы; без групп — подходят все. Составной
    вопрос с «и» внутри фильтра тем не делится; обычный — делится.
    """
    from agi.core import mind, topics

    expect("альтернативы: «кофе и зонт» делится на группы",
           topics._filter_groups("кофе и зонт") == [["кофе"], ["зонт"]],
           str(topics._filter_groups("кофе и зонт")))
    expect("альтернативы: многословная группа остаётся вместе",
           topics._filter_groups("красная планета и зонт")
           == [["красная", "планета"], ["зонт"]],
           str(topics._filter_groups("красная планета и зонт")))
    expect("альтернативы: без «и» — одна группа из всех слов",
           topics._filter_groups("красная планета") == [["красная", "планета"]],
           str(topics._filter_groups("красная планета")))
    expect("альтернативы: пустой фильтр — пустые группы",
           topics._filter_groups("") == [],
           str(topics._filter_groups("")))
    expect("альтернативы: вопрос подходит по любой группе",
           topics._in_groups("Где купить КОФЕ?", [["кофе"], ["зонт"]]))
    expect("альтернативы: чужой вопрос не подходит",
           not topics._in_groups("какая погода", [["кофе"], ["зонт"]]))
    expect("альтернативы: без групп подходят все вопросы",
           topics._in_groups("любой вопрос", []))
    whole = "о чём мы говорили больше всего про кофе и зонт"
    expect("альтернативы: составной вопрос с «и» в фильтре тем не делится",
           mind._split_composite(whole) == [whole],
           str(mind._split_composite(whole)))
    expect("альтернативы: обычный составной вопрос делится как раньше",
           len(mind._split_composite("что такое москва и что такое париж")) == 2,
           str(mind._split_composite("что такое москва и что такое париж")))


def check_alternatives_topics() -> None:
    """Темы по альтернативам (этап 22): «про кофе и зонт» — обе стороны.

    Темы считаются по вопросам со словом «кофе» или «зонт» (заголовок
    называет обе группы), чужой темы в ответе нет; «почему» называет
    фильтр с «или». Регрессы: один фильтр и темы без фильтра работают
    как раньше; чужих слов — честное «не было».
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_user("сколько стоит кофе")
    state.journal.write_user("где купить кофе")
    state.journal.write_user("сколько стоит зонт")
    state.journal.write_user("какая сегодня погода")
    phrase = "о чём мы говорили больше всего про кофе и зонт"
    reply = mind_reply(state, phrase)
    expect("альтернативы: темы по вопросам обеих групп",
           "«кофе» — 2 вопроса" in reply and "«зонт» — 1 вопрос" in reply,
           reply[-300:])
    expect("альтернативы: заголовок называет обе группы",
           "вопросы со словами «кофе» или «зонт»" in reply, reply[-300:])
    expect("альтернативы: чужая тема не попадает в ответ",
           "«погода»" not in reply, reply[-300:])
    expect("альтернативы: «почему» называет фильтр с «или»",
           _reason(state, phrase).endswith("(фильтр: кофе или зонт)"),
           _reason(state, phrase))
    single = mind_reply(state, "о чём мы говорили больше всего про кофе")
    expect("альтернативы: регресс — один фильтр как раньше",
           "вопросы со словом «кофе»" in single and "«зонт»" not in single,
           single[-300:])
    miss = mind_reply(state, "о чём мы говорили больше всего про чай и солнце")
    expect("альтернативы: чужих слов — честное «не было» с подсказкой",
           "не было" in miss
           and "«о чём мы говорили больше всего» покажет" in miss,
           miss[-300:])


def check_alternatives_e2e() -> None:
    """Сквозная проверка (этап 22): альтернативы в живых запусках.

    Живые запуски в собственной папке данных: первая встреча задаёт
    вопросы про кофе, зонт и погоду — во второй темы по фильтру
    «про кофе и зонт» называются по вопросам обеих групп (без слова
    «погода»).
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage22_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program("сколько стоит кофе\nгде купить зонт\n"
                            "какая сегодня погода\nвыход\n")
        expect("альтернативы: первая встреча прошла чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        second = run_program("о чём мы говорили больше всего про кофе и зонт\n"
                             "выход\n")
        expect("альтернативы: вторая встреча прошла чисто",
               second.returncode == 0, second.stderr.strip()[:200])
        expect("альтернативы: темы вживую по вопросам обеих групп",
               "«кофе» — 1 вопрос" in second.stdout
               and "«зонт» — 1 вопрос" in second.stdout
               and "погода" not in second.stdout,
               second.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 22 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в main()
    добавляются только две строки — импорт и вызов.
    """
    check_alternatives_unit()
    check_alternatives_topics()
    check_alternatives_e2e()
