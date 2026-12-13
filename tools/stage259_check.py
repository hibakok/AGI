# -*- coding: utf-8 -*-
"""Проверки этапа 259: свидетель подлежащего — первый урок живёт кандидатом.

Этап родила живая проба ДО кода (tools/probe259_before.py — главный
остаток ревизии 58): ПЕРВОЕ высказывание новой связи с оценочным
корнем хвоста («кит дышит лёгкими» ДО всякой пары) падало в МНЕНИЕ
— корень «лёгк» оценочного «лёгкий» совпал с «лёгкими» (творительный
«лёгкое», орган дыхания), факт не писался, кандидат не хранился,
связь не рождалась никогда: вторая фраза пары оставалась без
свидетеля. Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые обороты
реплики через checklib.repl_learn — тот же путь, что у пользователя).

Что проверяется (все — на живом обороте):

1. ПЕРВЫЙ УРОК ЖИВЁТ КАНДИДАТОМ: «кит это зверь» + «кит дышит
   лёгкими» — фраза кандидатом склада, НЕ мнением (склад мнений
   пуст, факт не притворяется).
2. ПАРА ЗАМЫКАЕТСЯ С ПЕРВОЙ ВСТРЕЧИ: «акула дышит жабрами» после
   кандидата — связь «дышит» рождена, ОБА факта «из разговора»
   (первый — задним числом).
3. БАТАРЕЯ НАСТОЯЩЕГО МНЕНИЯ (обязательна по плану этапа): «кофе
   вкусный», «я люблю рыбу жареную», «москва очень красивая»,
   «кофе с молоком вкусный», «мёд скучный» — мнения, как раньше.
4. НОМИНАТИВНЫЙ ПРЕДИКАТ НЕ ХРУПКОК: «мёд это сладость» + «мёд
   вкусный» — мнение о знакомом предмете (сигнал не хрупкий).
5. БЕЗ ЗНАНИЯ О ПОДЛЕЖАЩЕМ СВИДЕТЕЛЬ МОЛЧИТ: «тюлень дышит
   лёгкими» первой репликой — прежнее поведение (мнение):
   знание о предмете — довод урока, его нет — и свидетеля нет.
6. КРАТКАЯ ФОРМА НЕ ХРУПКА: «рыба вкусна» — мнение (краткое
   прилагательное — предикат, не объект действия).
7. АНАФОРА + СВИДЕТЕЛЬ: «он дышит лёгкими» после «кит это зверь»
   без пары — кандидат с настоящим предметом «кит» (разрешение
   этапа 258 кормит свидетеля этапа 259).
8. ВОПРОС НЕ СВИДЕТЕЛЬСТВУЕТСЯ: «кит дышит лёгкими?» — не кандидат
   и не мнение (расспрос живёт вопросом).
9. ХРУПКИЙ ХВОСТ — ЧИСТЫЙ ПРЕДИКАТ: fragile_tail ничего не пишет,
   границы окончаний честны (номинатив силён, косвенные хрупки,
   краткие и канонические — не хрупки).
10. СВИДЕТЕЛЬ ЧИСТ: subject_witness ничего не пишет (склад
    кандидатов и мнений не тронут).
11. КОНТРОЛЬ ЭТАПА 177: повтор структуры без оценочного корня —
    прежний путь («находится в»).
12. ЭКВИВАЛЕНТНОСТЬ ЭТАПА 257: установленная связь и пара
    кандидатов живут как до этапа (свидетель — четвёртая дорога,
    первые три не тронуты).

Запуск: python tools/stage259_check.py (или из selfcheck).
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


def check_first_lesson_lives() -> None:
    """1-2: первый урок — кандидат; пара замыкает контур."""
    state = _fresh()
    _say("кит это зверь", state)
    first = _say("кит дышит лёгкими", state)
    expect("259-первый урок: живёт кандидатом, не мнением",
           "кит дышит лёгкими" in state.relations.candidates()
           and "мнение" not in first.lower())
    expect("259-первый урок: склад мнений пуст",
           not state.views.items("кит дышит"))
    expect("259-первый урок: факт не притворяется (ждёт пары)",
           state.memory.get_fact("кит дышит лёгкими") is None)
    second = _say("акула дышит жабрами", state)
    expect("259-пара: связь «дышит» рождена",
           ("дышит",) in state.relations.list_relations()
           and "связь" in second.lower())
    expect("259-пара: оба факта «из разговора» (первый — задним числом)",
           state.memory.get_fact("кит дышит лёгкими") == "лёгкими"
           and state.memory.get_fact("акула дышит жабрами") == "жабрами")
    answer, reason, _confidence = repl_learn("кит дышит чем", state)
    expect("259-вопрос: спрос получает знание", "«лёгкими»" in flat(answer))
    expect("259-вопрос: причина — связь", reason.startswith("связь"))


def check_opinion_battery() -> None:
    """3-6: батарея настоящего мнения (обязательна по плану этапа)."""
    state = _fresh()
    for phrase, subject in (("кофе вкусный", "кофе"),
                            ("я люблю рыбу жареную", "рыбу жареную"),
                            ("москва очень красивая", "москва очень"),
                            ("кофе с молоком вкусный", "кофе с молоком"),
                            ("мёд скучный", "мёд")):
        reply = _say(phrase, state)
        expect("259-мнение живо: «{}»".format(phrase),
               "мнение" in reply.lower()
               and bool(state.views.items(subject)))
    known = _fresh()
    _say("мёд это сладость", known)
    nominative = _say("мёд вкусный", known)
    expect("259-номинативный предикат на знакомом предмете — мнение",
           "мнение" in nominative.lower()
           and bool(known.views.items("мёд")))
    expect("259-номинатив: кандидатом не украден",
           "мёд вкусный" not in known.relations.candidates())
    unknown = _fresh()
    lonely = _say("тюлень дышит лёгкими", unknown)
    expect("259-без знания о предмете свидетель молчит — мнение",
           "мнение" in lonely.lower()
           and bool(unknown.views.items("тюлень дышит")))
    short = _fresh()
    brief = _say("рыба вкусна", short)
    expect("259-краткая форма — предикат мнения, не хрупкий хвост",
           "мнение" in brief.lower()
           and bool(short.views.items("рыба")))


def check_anaphora_bridge() -> None:
    """7-8: анафора кормит свидетеля; вопрос не свидетельствуется."""
    state = _fresh()
    _say("кит это зверь", state)
    lesson = _say("он дышит лёгкими", state)
    expect("259-анафора: первый урок местоимением — кандидат"
           " с настоящим предметом",
           "кит дышит лёгкими" in state.relations.candidates()
           and "мнение" not in lesson.lower())
    asked = _fresh()
    _say("кит это зверь", asked)
    question = _say("кит дышит лёгкими?", asked)
    expect("259-вопрос: расспрос — не кандидат и не мнение",
           "кит дышит лёгкими" not in asked.relations.candidates()
           and "мнение" not in question.lower()
           and not asked.views.items("кит дышит"))


def check_predicate_bricks() -> None:
    """9-10: чистота предикатов и границы окончаний."""
    from agi.core import relationwitness
    from agi.core.opinionhear import fragile_tail

    state = _fresh()
    _say("кит это зверь", state)
    before_candidates = list(state.relations.candidates())
    before_views = state.views.count()
    expect("259-хрупкий хвост: косвенная форма («лёгкими»)",
           fragile_tail("лёгкими"))
    expect("259-хрупкий хвост: косвенная форма («вкусным»)",
           fragile_tail("вкусным"))
    expect("259-номинатив силён: «вкусный» не хрупок",
           not fragile_tail("вкусный"))
    expect("259-номинатив силён: «красивая» не хрупка",
           not fragile_tail("красивая"))
    expect("259-номинатив после шипящей: «плохой» не хрупок",
           not fragile_tail("плохой"))
    expect("259-краткая форма: «вкусна» не хрупка",
           not fragile_tail("вкусна"))
    expect("259-чужой корень: «жабрами» не хрупок",
           not fragile_tail("жабрами"))
    expect("259-свидетель чист: кандидаты не тронуты",
           relationwitness.subject_witness("кит дышит лёгкими", state)
           is True
           and list(state.relations.candidates()) == before_candidates
           and state.views.count() == before_views)
    expect("259-свидетель: без знания о предмете — ложь",
           relationwitness.subject_witness("тюлень дышит лёгкими",
                                            state) is False)
    expect("259-свидетель: номинативный хвост — ложь",
           relationwitness.subject_witness("кит вкусный", state) is False)
    expect("259-свидетель: вопрос — ложь",
           relationwitness.subject_witness("кит дышит лёгкими?",
                                            state) is False)
    expect("259-свидетель: местоимение в голове — ложь",
           relationwitness.subject_witness("он дышит лёгкими", state)
           is False)


def check_equivalence() -> None:
    """11-12: контроль этапа 177 и дорог этапа 257."""
    control = _fresh()
    _say("париж находится в франции", control)
    second = _say("москва находится в россии", control)
    expect("259-контроль 177: повтор структуры жив",
           ("находится", "в") in control.relations.list_relations()
           and "связь" in second.lower())
    known = _fresh()
    _say("акула дышит жабрами", known)
    _say("кит это зверь", known)
    born = _say("кит дышит лёгкими", known)
    expect("259-эквивалентность 257: пара кандидатов рождает связь"
           " с первой встречи",
           ("дышит",) in known.relations.list_relations()
           and "связь" in born.lower())
    sova = _say("сова дышит лёгкими", known)
    expect("259-эквивалентность 257: установленная связь разбирает"
           " сразу (мнение молчит)",
           known.memory.get_fact("сова дышит лёгкими") == "лёгкими"
           and "мнение" not in sova.lower())
    pair = _fresh()
    first = _say("париж находится в франции", pair)
    second = _say("москва находится в россии", pair)
    expect("259-эквивалентность 257: пара кандидатов рождает связь",
           ("находится", "в") in pair.relations.list_relations()
           and "связь" in second.lower()
           and "мнение" not in first.lower())


def run_all() -> None:
    """Все проверки этапа 259 (живые обороты, ОЗУ-состояние)."""
    check_first_lesson_lives()
    check_opinion_battery()
    check_anaphora_bridge()
    check_predicate_bricks()
    check_equivalence()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage259_check: все проверки пройдены")
