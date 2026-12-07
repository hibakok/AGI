# -*- coding: utf-8 -*-
"""Проверки этапа 138 (петля R19 — третья правка: экзамен ступени).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage136_check.py. ЭКЗАМЕН СТУПЕНИ R19 «Самомодификация
структуры» (docs/Лестница AGI.md): сценарий ступени проходит живым
запуском на свежей теме. Узкое место нашла сама — свои часы этапа 135
на свежем зерне стресса 138 назвали ветвь «закрытие зон» (60% времени
на 400 репликах, 79% на 800; воспроизводимо: python tools/fuzz.py
--seed 138). Правка — инкрементальное закрытие: журнал свежих фактов
памяти (memory.fresh_since), досягаемость знания словами и корнями
(reach.hint/touched), фильтр в gaps.close_if, знание без фактов —
маркеры, уроки, кирпичики песочницы — копится в свежести (reach.Fresh)
до ближайшего закрытия. Полный прогон мышления на каждом новом знании
больше не гоняется по всем зонам (5880 проверок мышления на 800 реплик
стресса стало 821, время ветви 4.0 с → 1.3 с).

Что проверяется:

1. ЖУРНАЛ ПАМЯТИ: fresh_since возвращает только факты новее версии,
   прочитанное подрезается, drop_fresh чистит, forget журнал не растит;
2. ДОСЯГАЕМОСТЬ: hint — слова и корни ключей и значений + транзитивные
   синонимы; touched — слово или корень фразы; пустая досягаемость
   никого не трогает;
3. ФИЛЬТР: close_if с досягаемостью зовёт мышление только у затронутых
   зон (порядок зон прежний), fresh=None — все зоны, как прежде;
4. СВЕЖЕСТЬ БЕЗ ФАКТОВ: выученный маркер (три почти понятых вопроса,
   два субъекта) копится в свежести и закрывает зону со своим словом
   на ближайшем закрытии — даже когда новый факт из потока слов зоны
   не касается;
5. ЭКВИВАЛЕНТНОСТЬ: инкрементальное закрытие свежим фактом закрывает
   и оставляет ровно то, что полный прогон на равном состоянии;
6. ЖИВОЙ ПУТЬ (свежая тема «бархан»): знание из потока закрывает зону
   баннером как раньше, несвежая зона остаётся, вопрос о своей правке
   отвечает отчётом петли;
7. ЖИВАЯ ПРОГРАММА: та же встреча целой программой — закрытие,
   ответ фактом, свои часы, отчёт о правке.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, repl_turn, run_program


def check_journal() -> None:
    """Журнал памяти: свежие факты по версии, потребление чистит."""
    from agi.core.memory import Memory

    memory = Memory()
    memory.set_fact("море", "синее")
    memory.set_fact("дюна", "песчаный холм")
    ok = memory.fresh_since(1) == [("дюна", "песчаный холм")]
    ok = ok and memory.fresh_since(2) == []  # новее текущей версии нет
    memory.set_fact("рифа", "риф")
    ok = ok and memory.fresh_since(2) == [("рифа", "риф")]
    memory.forget("рифа")
    ok = ok and memory.fresh_since(3) == []  # forget журнал не растит
    memory.drop_fresh()
    memory.set_fact("бархан", "холм песка")
    ok = ok and memory.fresh_since(4) == [("бархан", "холм песка")]
    ok = ok and memory.fresh_since(memory.version) == []
    expect("журнал: свежие факты по версии, потребление чистит", ok, "")


def check_reach() -> None:
    """Досягаемость: слова, корни и синонимы факта; тронутая фраза."""
    from agi.core import morph, reach

    class Пары:
        """Утка со .lookup: синонимы без словаря (транзитивность —
        сами пары «дюна = бархан»)."""

        @staticmethod
        def lookup(word):
            return ["бархан"] if word == "дюна" else []

    hint = reach.hint([("дюна", "песчаный холм")], Пары())
    ok = "дюна" in hint and "песчаный" in hint and "холм" in hint
    ok = ok and morph.stem("песчаного") in hint  # корень значения
    ok = ok and "бархан" in hint  # синоним дюны — досягаем и он
    ok = ok and reach.touched("что такое дюна", hint)
    ok = ok and reach.touched("расскажи про барханы", hint)  # корень фразы
    ok = ok and not reach.touched("что такое море", hint)
    ok = ok and not reach.touched("что такое бархан", reach.hint([]))
    expect("досягаемость: слова, корни, синонимы; пустое не трогает", ok,
           str(sorted(hint))[:80])


def check_filter() -> None:
    """Фильтр: мышление зовётся только у затронутых зон."""
    from agi.core import reach
    from agi.core.gaps import Gaps

    gaps = Gaps()
    for phrase in ("что такое дюна", "что такое море", "что такое бархан"):
        gaps.note(phrase)
    fresh = reach.hint([("дюна", "песчаный холм")])
    asked = []

    def answered(phrase):
        asked.append(phrase)
        return phrase == "что такое дюна"

    closed = gaps.close_if(answered, fresh)
    # Этап 145 (R20 — шаг 3): закрытие несёт тройки (фраза, счётчик,
    # возраст) — возраст сравнивается честно (зона рождена здесь —
    # известен и больше нуля), не точным равенством кортежа.
    ok = (len(closed) == 1 and closed[0][:2] == ("что такое дюна", 1)
          and closed[0][2] > 0)
    ok = ok and asked == ["что такое дюна"]  # только затронутая зона
    ok = ok and gaps.items() == [("что такое море", 1),
                                 ("что такое бархан", 1)]
    # Полный прогон (fresh=None) — все зоны, как прежде.
    asked.clear()
    closed = gaps.close_if(answered, None)
    ok = ok and len(asked) == 2 and closed == []  # ответы прежние
    expect("фильтр: мышление только у затронутых, полный — все", ok,
           str(asked)[:80])


def check_fresh_words() -> None:
    """Свежесть без фактов: выученный маркер закрывает зону со словом."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for phrase in ("запомни море = синее", "запомни обрыв = крутой"):
        repl_turn(phrase, state)
    reply = repl_turn("море плиз", state)
    noted = [phrase for phrase, _count in state.gaps.items()]
    ok = "море плиз" in noted  # зона: маркера «плиз» ещё нет
    # Три почти понятых вопроса, два субъекта — «плиз» выучен маркером
    # (знание БЕЗ факта, версия памяти та же).
    repl_turn("опиши море плиз", state)
    repl_turn("опиши обрыв плиз", state)
    reply = repl_turn("опиши море плиз", state)
    # Новый факт из потока — слов зоны «море плиз» он не касается:
    # зону закрывает СВЕЖЕСТЬ (слово выученного маркера), не факт.
    reply = repl_turn("дюна — песчаный холм", state)
    ok = ok and "Новое знание закрыло" in reply
    left = [phrase for phrase, _count in state.gaps.items()]
    ok = ok and "море плиз" not in left  # зона со словом маркера закрыта
    expect("свежесть: маркер без факта закрывает зону со словом", ok,
           reply[:80])


def _grown_state():
    """Выращенное состояние: факты, зоны, синоним (детерминированно)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for key, value in (("море", "синее"), ("обрыв", "крутой"),
                       ("гавань", "тихая")):
        state.memory.set_fact(key, value)
    for phrase in ("что такое дюна", "что такое бархан",
                   "что такое лимонник"):
        state.gaps.note(phrase)
    state.synonyms.add("дюна", "сыпучий холм")
    return state


def check_equivalence() -> None:
    """Эквивалентность: инкрементальное закрытие == полный прогон."""
    from agi.console import remind

    one = _grown_state()
    two = _grown_state()
    # Одно и то же новое знание: инкрементальному — журналом, полному —
    # всей памятью; закрытое и оставшееся обязаны совпасть дословно.
    one.memory.set_fact("дюна", "песчаный холм")
    two.memory.set_fact("дюна", "песчаный холм")
    incremental = remind.close_answered_list(
        one, fresh=[("дюна", "песчаный холм")])
    full = remind.close_answered_list(two)
    # Этап 145 (R20 — шаг 3): закрытие несёт возраст зоны (третья
    # поле тройки) — у двух прогонов он разный (жёлтые метки секунд),
    # поэтому равенство честное: фразы и счётчики дословно, возрасты
    # известны и положительны в обоих (зоны рождены здесь же).
    same = ([item[:2] for item in incremental]
            == [item[:2] for item in full]
            == [("что такое дюна", 1)])
    same = same and all(item[2] > 0 for item in incremental + full)
    ok = same and one.gaps.items() == two.gaps.items()
    ok = ok and one.memory.fresh_since(0) == []  # журнал потреблён
    expect("эквивалентность: инкрементальное == полный прогон", ok, "")


def check_live_dialog() -> None:
    """Живой путь: свежая тема — закрытие и отчёт как раньше."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply = repl_turn("что такое бархан", state)
    ok = "ранней стадии" in reply
    reply = repl_turn("бархан — песчаный холм", state)
    ok = ok and "Новое знание закрыло 1 слепую зону." in reply
    reply = repl_turn("что такое бархан", state)
    ok = ok and "песчаный холм" in reply
    reply = repl_turn("что такое дюна", state)  # несвежая зона остаётся
    ok = ok and "ранней стадии" in reply
    ok = ok and [phrase for phrase, _c in state.gaps.items()] == [
        "что такое дюна"]
    reply = repl_turn("что ты изменила в себе", state)
    ok = ok and reply.startswith("Я изменила в себе")
    expect("живой путь: свежая тема — закрытие и отчёт прежние", ok,
           reply[:80])


def check_program() -> None:
    """Живая программа: экзамен свежей темой одной встречей."""
    first = run_program("что такое бархан\n"
                        "бархан — песчаный холм\n"
                        "что такое бархан\n"
                        "что ты изменила в себе\n"
                        "что у тебя медленно\n"
                        "выход\n")
    ok = first.returncode == 0
    ok = ok and "Новое знание закрыло 1 слепую зону." in flat(first.stdout)
    ok = ok and "песчаный холм" in flat(first.stdout)
    ok = ok and "Я изменила в себе" in flat(first.stdout)
    ok = ok and "Моя самая медленная ветвь ответа" in flat(first.stdout)
    expect("живая программа: экзамен свежей темой прошёл", ok,
           first.stdout[-200:])


def run_all() -> None:
    """Все проверки этапа 138 (петля R19 — третья правка: экзамен)."""
    check_journal()
    check_reach()
    check_filter()
    check_fresh_words()
    check_equivalence()
    check_live_dialog()
    check_program()
