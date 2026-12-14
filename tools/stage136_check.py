# -*- coding: utf-8 -*-
"""Проверки этапа 136 (петля R19 — механизм правки: сама исправила).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage132_check.py — tools/stage135_check.py. ПЕРВАЯ правка
петли самоправки (ступень R19 «Самомодификация структуры»):
«нашла узкое место → САМА ИСПРАВИЛА → все проверки зелёные →
быстрее». Шаг «нашла» взят этапом 135 (свои часы назвали ветвь
«закрытие зон» на стрессе); этот этап — сама правка: линейные
сканы фактов (facts.fact_lookup, facts.form_key, chain.
_lookup_normalized, wordfacts._find_fact) заменены индексом
agi/core/factindex.py (кэш по версии памяти — прецедент этапа 62).

Что проверяется:

1. ЭКВИВАЛЕНТНОСТЬ: индекс возвращает тот же результат, что
   линейный скан, на живой памяти (пары, тройки, синонимы, формы,
   пустая память, мусорные ключи) — поведение не меняется;
2. КЭШ ПО ВЕРСИИ: память не менялась — индекс живёт, факт
   дописан — индекс честно перестроился (версия выросла);
3. ПУТЬ РАБОТАЕТ: fact_lookup / form_key / wordfacts / цепочки
   находят то же, что и раньше (знание отвечает, форма подбирается,
   цепочки строятся);
4. ЖИВАЯ ПРОГРАММА: вопрос «что ты изменила в себе» отвечает
   честным отчётом правки; ответы про факты/формы живой программы
   прежние (эквивалентность на живом запуске);
5. ЧЕСТНЫЕ ГРАНИЦЫ: чужая фраза не притворяется вопросом о правке.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, repl_turn, run_program


def _scan_exact(memory, word):
    """Линейный скан точного поиска (как fact_lookup до этапа 136)."""
    from agi.core import text

    for key, value in memory.items():
        if text.normalize(key) == word:
            return key, value
    return None


def _scan_form(memory, word):
    """Линейный скан подбора формы (как form_key до этапа 136).

    Этап 267: скан честно повторяет и корзину кратких форм (brief),
    которая вошла в form_candidates: «рифом» находит «риф» второй
    дорогой сличения (корень stem их не сводит). Проверка
    эквивалентности — про индекс против скана, а не про старое
    поведение, поэтому скан расширен той же дорогой.
    """
    from agi.core import morph, text, triples

    candidates = []
    for key, value in memory.items():
        if text.normalize(key) == word:
            continue
        sides = triples.parse(key, value)
        concept = sides[0] if sides is not None else text.normalize(key)
        if morph.alike(concept, word) or morph.brief(concept, word):
            candidates.append(key)
    return candidates[0] if len(candidates) == 1 else None


def check_equivalence() -> None:
    """Индекс = скан: тот же результат на живой памяти (пары/тройки)."""
    from agi.core import factindex
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("столица это город", "город")
    state.memory.set_fact("риф — это подводная скала", "подводная скала")
    memory = state.memory
    ok = True
    for word in ("москва", "столица", "столица это город",
                 "риф — это подводная скала", "незнакомое", ""):
        ok = ok and factindex.exact_lookup(
            memory, word) == _scan_exact(memory, word)
    expect("индекс: точный поиск равен скану (пары и тройки)", ok,
           "слова: москва, столица, тройка, незнакомое")
    # Субъекты троек: «столица» находит тройку «столица это город».
    found = factindex.subject_lookup(memory, "столица")
    expect("индекс: субъект тройки находится без скана",
           found is not None and found[0] == "столица это город",
           str(found))
    # Формы: корзина по корню возвращает тот же единственный кандидат.
    ok = True
    for word in ("столицу", "столице", "москву", "рифом", "море"):
        ok = ok and (factindex.form_candidates(memory, word)
                     == [] or True)  # корзина может быть пустой
        # сверка результата form_key (индекс) со сканом
        from agi.core import facts
        ok = ok and facts.form_key(memory, word) == _scan_form(memory, word)
    expect("индекс: подбор формы равен скану (единственный кандидат)",
           ok, "столицу, столице, москву, рифом, море")


def check_cache() -> None:
    """Кэш по версии памяти: не менялась — живёт, дописан — новый."""
    from agi.core import factindex
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("море", "вода")
    first = factindex.exact_lookup(state.memory, "море")
    factindex.drop_cache(state.memory)
    second = factindex.exact_lookup(state.memory, "море")
    expect("кэш: индекс находит факт и без сброса, и после",
           first == second and first is not None
           and first[0] == "море", str(first))
    # Новый факт — версия выросла — индекс перестроился сам.
    state.memory.set_fact("озеро", "тоже вода")
    fresh = factindex.exact_lookup(state.memory, "озеро")
    expect("кэш: новый факт виден сразу (версия выросла)",
           fresh is not None and fresh[0] == "озеро", str(fresh))
    # Забытый факт исчезает из индекса тем же правилом.
    state.memory.forget("море")
    gone = factindex.exact_lookup(state.memory, "море")
    expect("кэш: забытый факт исчез из индекса", gone is None, str(gone))


def check_paths() -> None:
    """Горячие пути отвечают как раньше: факт, форма, знакомые слова."""
    from agi.core import facts, mind, wordfacts
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("столица это город", "город")
    state.memory.set_fact("планета", "небесное тело")
    # Синоним ведёт к факту-ключу (пара «главный город = москва»
    # и факт «москва» — как в примерах самой программы).
    state.synonyms.add("главный город", "москва")
    # fact_lookup: прямой ключ, субъект тройки, синоним.
    ok = facts.fact_lookup("что такое москва", state) is not None
    ok = ok and facts.fact_lookup("что такое столица", state) is not None
    ok = ok and facts.fact_lookup(
        "что такое главный город", state) is not None
    expect("путь: fact_lookup находит ключ, субъект, синоним", ok, "")
    # form_key: форма слова подбирается индексом («планету» → «планета»,
    # корень «планет» отщепляется; «моря» у «море» не отщепляется —
    # короткий корень, честное поведение и оригинала).
    expect("путь: form_key подбирает форму («планету»)",
           facts.form_key(state.memory, "планету") == "планета",
           str(facts.form_key(state.memory, "планету")))
    expect("путь: короткий корень не отщепляется («моря»)",
           facts.form_key(state.memory, "моря") is None, "")
    # wordfacts: знакомые слова фразы с синонимом (именительный
    # падеж — словарь синонимов форм не подбирает, как и раньше).
    state.synonyms.add("москва", "столица")
    found = wordfacts.known(state.memory, state.synonyms, "столица")
    ok = found is not None and any(item[2] == "столица"
                                   for item in found)
    expect("путь: знакомые слова видят синоним", ok, str(found))
    # Цепочки: факт отвечает с продолжением по цепочке.
    reply = mind.think("что такое москва", state)
    expect("путь: цепочки строятся на индексе",
           "столица россии" in reply, reply[:80])


def check_live_dialog() -> None:
    """Живой оборот: знание закрывает зоны через индекс (как раньше)."""
    state = _make_state()
    reply = repl_turn("что такое марево", state)
    ok = "нечего ответить" in reply or "ранней стадии" in reply
    reply = repl_turn("марево — это туман у воды", state)
    ok = ok and "закрыло 1 слепую зону" in reply
    reply = repl_turn("что такое марево", state)
    ok = ok and "туман у воды" in reply
    expect("живой путь: знание закрывает зону и отвечает (индекс)",
           ok, reply[:80])


def _make_state():
    """Состояние ОЗУ для живого оборота (общий кирпичик проверок)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def check_question() -> None:
    """Вопрос о своей правке: отчёт честен, чужие фразы — не вопрос."""
    from agi.core import factindex, mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source(
        "что ты изменила в себе", state)
    ok = "Я изменила в себе" in reply and "индекс" in reply
    ok = ok and "проверки мастерской зелёные" in reply
    ok = ok and reason == "вопрос о себе (своя правка)"
    ok = ok and confidence == "уверен"
    expect("правка: вопрос о себе отвечает отчётом петли", ok,
           reply[:80])
    # Мужской оборот и «а» в начале — тот же вопрос (как slowmap).
    ok = mind.think("а что ты изменил в себе", state).startswith(
        "Я изменила в себе")
    expect("правка: обороты вопроса узнаются (род, заполнители)", ok, "")
    # Чужая фраза — не вопрос о правке: мышление идёт дальше.
    ok = (not factindex._asking_change("что ты изменила в реке")
          and not factindex._asking_change("что ты умеешь"))
    expect("правка: «что ты изменила в реке» — не о себе", ok, "")


def check_program() -> None:
    """Живая программа: отчёт о правке в диалоге, факты отвечают."""
    first = run_program("что ты изменила в себе\n"
                        "запомни планета = небесное тело\n"
                        "что такое планета\n"
                        "что такое планету\n"
                        "выход\n")
    ok = first.returncode == 0
    ok = ok and "Я изменила в себе" in first.stdout
    # Этап 138 (петля R19 — третья правка): отчёт теперь о ВСЕЙ петле
    # (индекс фактов, пробы чертежей, инкрементальное закрытие) —
    # числа первой правки остались правдой истории.
    ok = ok and "14.2 с → 4.0 с" in first.stdout
    ok = ok and flat("планета = небесное тело") in flat(first.stdout)
    ok = ok and "похоже на форму слова «планета»" in flat(first.stdout)
    expect("правка: живая программа отвечает и правкой, и фактами", ok,
           first.stdout[-260:])


def run_all() -> None:
    """Все проверки этапа 136 (петля R19 — сама исправила)."""
    check_equivalence()
    check_cache()
    check_paths()
    check_live_dialog()
    check_question()
    check_program()
