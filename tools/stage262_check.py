# -*- coding: utf-8 -*-
"""Проверки этапа 262: общий префикс-группа в повторе структуры.

Этап родила живая проба ДО кода (tools/probe262_before.py — честный
остаток ревизии 61): повтор структуры на группах-подлежащих учил
связь по общему СЕРЕДИННОМУ куску («красное море тёплое» + «красное
море глубокое» -> связь «море» — МУСОР: «море» — существительное,
часть ИМЕНИ группы), а не по общему ПРЕФИКСУ («красное море»).
Мусорная связь рвала все будущие группы («чёрное море штормовое»
писалась субъектом «чёрное») и глотала настоящие связи («море
граничит с» вместо «граничит с» с субъектом-группой).

Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые обороты реплики
через checklib.repl_learn — тот же путь, что у пользователя).

Что проверяется (все — на живом обороте, если не сказано иное):

1. МУСОРНАЯ СВЯЗЬ НЕ РОЖДАЕТСЯ: пара свойств известной группы
   («красное море тёплое» + «красное море глубокое») не учит
   «море» связью — обе фразы живут кандидатами.
2. НОВЫЕ ГРУППЫ НЕ РВУТСЯ: «чёрное море штормовое» после пары
   свойств группы не пишется субъектом «чёрное» (факта нет).
3. ПАРА ЧЕРЕЗ МЕСТОИМЕНИЕ ЧИСТА: «оно глубокое» (нить 261 даёт
   кандидату настоящую группу) не рождает «море».
4. НАСТОЯЩАЯ СВЯЗЬ ПОСЛЕ ГРУППЫ РОЖДАЕТСЯ С СУБЪЕКТОМ-ГРУППОЙ:
   «красное море граничит с египтом» + «красное море граничит
   с суданом» -> связь «граничит с», факты о «красное море»;
   местоимение после пары («оно граничит с ливией») пишет факт
   группой; вопрос «красное море граничит с чем» отвечает знанием.
5. НИТЬ — ИСТОЧНИК ГРУППЫ: группа, знакомая выученной связью
   («красное море находится в египте»), тоже защищает пару
   свойств (subject_lookup тройки не пишет — нить знает).
6. КОНТРОЛИ ПРЕЖНИЕ: «кот ест рыбу» + «кот ест мясо» (с однословным
   определением и без) и «париж находится в франции» +
   «москва находится в россии» — связи рождаются, как раньше.
7. КИРПИЧИКИ ЧИСТЫ: segment без полов — прежний кусок (расширение
   опционально), с полами — кусок после группы; group_head —
   предикат (0 без знания, 2 с ним, ничего не пишет); mentioned —
   предикат нити.

Запуск: python tools/stage262_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_no_garbage_relation() -> None:
    """1-3: мусорная связь не рождается, группы не рвутся."""
    state = _fresh()
    _say("красное море это море", state)
    _say("красное море тёплое", state)
    _say("красное море глубокое", state)
    expect("262-мусор: связь «море» не рождается",
           ("море",) not in state.relations.list_relations())
    # ЭТАП 265 (намеренная смена поведения, прецедент — обновление
    # проверки 263 этапом 264): пара свойств ЗНАКОМОЙ группы живёт
    # ЗНАНИЕМ свойств (predicatehear.subject_witness: тройка знакомит
    # группу — свидетель предмета), не кандидатом склада: фраза
    # получила ответ, и гигиена этапа 177 честно забывает кандидата.
    # Суть этапа 262 цела: мусорная связь «море» не рождается.
    expect("262-мусор: обе фразы живут знанием свойств (этап 265)",
           state.memory.get_fact("красное море тёплое") == "тёплое"
           and state.memory.get_fact("красное море глубокое")
           == "глубокое")
    expect("262-мусор: разорванных субъектов нет",
           state.memory.get_fact("красное глубокое") is None
           and state.memory.get_fact("красное тёплое") is None)
    expect("262-нить: группа держится после пары",
           state.thread.last() == "красное море")
    # Новые группы не рвутся: мусорной связи нет — разбора
    # «чёрное» — море — «штормовое» не происходит вовсе.
    _say("чёрное море штормовое", state)
    expect("262-разрыв групп: нового факта мусором нет",
           state.memory.get_fact("чёрное море штормовое") is None)
    expect("262-разрыв групп: связь «море» так и не родилась",
           ("море",) not in state.relations.list_relations())
    # Пара через местоимение (нить этапа 261 даёт настоящую группу):
    # ЭТАП 265 — разрешённая фраза о знакомой группе пишется знанием
    # свойства ЦЕЛИКОМ (ключ-группа), мусорная связь не рождается.
    pronoun = _fresh()
    _say("красное море это море", pronoun)
    _say("красное море тёплое", pronoun)
    _say("оно глубокое", pronoun)
    expect("262-местоимение: мусор через анафору не рождается",
           ("море",) not in pronoun.relations.list_relations()
           and pronoun.memory.get_fact("красное море глубокое")
           == "глубокое"
           and pronoun.memory.get_fact("красное глубокое") is None)


def check_group_subject_relation() -> None:
    """4: настоящая связь после группы — с субъектом-группой."""
    state = _fresh()
    _say("красное море это море", state)
    _say("красное море граничит с египтом", state)
    _say("красное море граничит с суданом", state)
    expect("262-связь: рождается «граничит с», не «море граничит с»",
           ("граничит", "с") in state.relations.list_relations()
           and ("море", "граничит", "с") not in
           state.relations.list_relations())
    expect("262-связь: факты с субъектом-группой",
           state.memory.get_fact("красное море граничит с египтом")
           == "египтом"
           and state.memory.get_fact("красное море граничит с суданом")
           == "суданом")
    expect("262-связь: разорванного субъекта нет",
           state.memory.get_fact("красное граничит с египтом") is None)
    # Местоимение после рождения связи: нить + связь пишут факт группой.
    _say("оно граничит с ливией", state)
    expect("262-арка: местоимение пишет факт группой",
           state.memory.get_fact("красное море граничит с ливией")
           == "ливией")
    # Спрос по выученной связи отвечает знанием о группе.
    answer = _say("красное море граничит с чем", state)
    expect("262-спрос: знание о группе достижимо вопросом",
           "египт" in answer or "судан" in answer or "ливи" in answer)


def check_thread_group_source() -> None:
    """5: нить — источник группы (тройки в памяти нет, нить знает)."""
    state = _fresh()
    _say("париж находится в франции", state)
    _say("москва находится в россии", state)
    _say("красное море находится в египте", state)
    expect("262-нить-источник: группа знакома связью",
           state.thread.last() == "красное море")
    _say("красное море тёплое", state)
    _say("красное море глубокое", state)
    expect("262-нить-источник: мусорная связь не рождается",
           ("море",) not in state.relations.list_relations())
    # ЭТАП 265 (намеренная смена поведения): группа, знакомая СВЯЗЬЮ
    # (ключ факта «красное море находится в египте» — свидетель
    # предмета), свойством живёт знанием — не мусорной связью.
    expect("262-нить-источник: свойство группы знанием (этап 265)",
           state.memory.get_fact("красное море глубокое") == "глубокое"
           and state.memory.get_fact("красное глубокое") is None)


def check_classic_pairs_intact() -> None:
    """6: контроли — классические пары прежние."""
    cat = _fresh()
    _say("кот ест рыбу", cat)
    _say("кот ест мясо", cat)
    expect("262-контроль: связь «ест» без определений прежняя",
           ("ест",) in cat.relations.list_relations()
           and cat.memory.get_fact("кот ест рыбу") == "рыбу")
    defined = _fresh()
    _say("кот это зверь", defined)
    _say("кот ест рыбу", defined)
    _say("кот ест мясо", defined)
    expect("262-контроль: однословное определение не мешает паре",
           ("ест",) in defined.relations.list_relations()
           and defined.memory.get_fact("кот ест мясо") == "мясо")
    paris = _fresh()
    _say("париж находится в франции", paris)
    _say("москва находится в россии", paris)
    expect("262-контроль: многословная связь «находится в» прежняя",
           ("находится", "в") in paris.relations.list_relations()
           and paris.memory.get_fact("москва находится в россии")
           == "россии")


def check_bricks_pure() -> None:
    """7: кирпичики — предикаты, расширение segment опционально."""
    from agi.core import anaphora, relationlisten, relationwitness
    from agi.core.relationlisten import segment

    warm = ["красное", "море", "тёплое"]
    deep = ["красное", "море", "глубокое"]
    expect("262-segment: без полов — прежний серединный кусок",
           segment(warm, deep)[0] == ("море",))
    expect("262-segment: пол группы глушит кусок внутри имени",
           segment(warm, deep, 2, 2) is None)
    border_a = ["красное", "море", "граничит", "с", "египтом"]
    border_b = ["красное", "море", "граничит", "с", "суданом"]
    found = segment(border_a, border_b, 2, 2)
    expect("262-segment: кусок после группы — настоящая связь",
           found is not None and found[0] == ("граничит", "с")
           and found[1] == ["красное", "море"])
    expect("262-segment: без полов — кусок глотает имя группы",
           segment(border_a, border_b)[0]
           == ("море", "граничит", "с"))
    # group_head: предикат знания о группе-голове.
    state = _fresh()
    _say("красное море это море", state)
    expect("262-group_head: известная группа в голове — 2",
           relationwitness.group_head(warm, state) == 2)
    expect("262-group_head: незнакомая группа — 0",
           relationwitness.group_head(["чёрное", "море", "штормовое"],
                                       state) == 0)
    expect("262-group_head: короткий префикс не группа",
           relationwitness.group_head(["кот", "ест", "рыбу"], state) == 0)
    before_facts = sorted(state.memory.items())
    before_candidates = list(state.relations.candidates())
    before_thread = state.thread.last()
    relationwitness.group_head(["красное", "море", "тёплое"], state)
    expect("262-group_head: предикат ничего не пишет",
           sorted(state.memory.items()) == before_facts
           and list(state.relations.candidates()) == before_candidates
           and state.thread.last() == before_thread)
    # mentioned: предикат нити (проверка кирпичика напрямую).
    thread = anaphora.SubjectThread()
    thread.note("красное море")
    expect("262-mentioned: предмет нити известен, чужой — нет",
           thread.mentioned("красное море")
           and not thread.mentioned("красное")
           and not thread.mentioned("чёрное море"))


def run_all() -> None:
    """Все проверки этапа 262 (живые обороты, ОЗУ-состояние)."""
    check_no_garbage_relation()
    check_group_subject_relation()
    check_thread_group_source()
    check_classic_pairs_intact()
    check_bricks_pure()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage262_check: все проверки пройдены")
