# -*- coding: utf-8 -*-
"""Проверки этапа 260: глаголы кажимости — мнение с чистым предметом.

Этап родила живая проба ДО кода (tools/probe260_before.py — честный
остаток ревизии 59): ГЛАГОЛЫ КАЖИМОСТИ («мёд кажется вкусным»,
«море выглядит красивым») не в словаре сильных сигналов мнения —
фраза писалась мнением с МУСОРНЫМ предметом «мёд кажется» (глагол
приклеивался к предмету), обратный порядок («мёд вкусным кажется»)
умирал запасным отказом, а при знакомом предмете фраза жила
кандидатом связей (нить этапа 259), а не мнением. Попрание
требований 2/3 цели: человек говорит настоящее мнение грамматикой
кажимости, а программа копит мусор или молчит.

Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые обороты реплики
через checklib.repl_learn — тот же путь, что у пользователя).

Что проверяется (все — на живом обороте):

1. ПРЯМОЙ ПОРЯДОК: «мёд кажется вкусным» — мнение о «мёд»
   с оценкой «вкусным» (предмет чист, без глагола кажимости).
2. «ВЫГЛЯДИТ» — тот же путь: «море выглядит красивым» — мнение
   о «море».
3. ОБРАТНЫЙ ПОРЯДОК: «мёд вкусным кажется» — мнение (глагол
   в конце — та же философия, что EVAL_VERBS).
4. ОБОРОТ ОТ ПЕРВОГО ЛИЦА: «мне кажется мёд вкусным» — мнение
   о «мёд» (SEEM_LEADS срезается, «мне кажется» в предмет не
   попадает).
5. СИГНАЛ СИЛЬНЫЙ: verb_led на кажимости — правда (врата
   stated.reply этапа 257 отдают фразу мнению, свидетель подлежащего
   этапа 259 больше не крадёт её в кандидаты).
6. БАТАРЕЯ НАСТОЯЩЕГО МНЕНИЯ: «кофе вкусный», «я люблю рыбу
   жареную», «мёд скучный» — мнения, как раньше (правка не
   тронула прежние дороги слуха).
7. КОНТРОЛЬ ЭТАПА 259: «кит это зверь» → «кит дышит лёгкими» —
   кандидат, НЕ мнение (хрупкий корень без глагола кажимости
   прежне хрупок; «дышит» — не глагол кажимости).
8. КОНТРОЛЬ ЗРЕНИЯ: «как выглядит море» — вопрос зрения (lookmind),
   не мнение (глагол кажимости в ВОПРОСЕ — спрос, не высказывание).
9. ГРАНИЦА ХВОСТА: «мёд кажется вкусным мне» — не мнение
   (хвост длиннее слова — честная граница без выдумок);
   «мёд кажется» — недосказ, не мнение.
10. МУСОРНЫЙ ПРЕДМЕТ: «мне кажется что нибудь вкусным» — не
    мнение (junk_subject держит и кажимость).
11. ЧИСТОТА ПРЕДИКАТА: seeming ничего не пишет — склад мнений
    и кандидатов не тронут чистым вызовом.

Запуск: python tools/stage260_check.py (или из selfcheck).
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


def check_seem_orders() -> None:
    """1-5: три порядка слов кажимости — мнение с чистым предметом."""
    from agi.core.opinionhear import seeming, verb_led

    state = _fresh()
    direct = _say("мёд кажется вкусным", state)
    expect("260-прямой порядок: мнение о «мёд»",
           "мнение" in direct.lower()
           and bool(state.views.items("мёд")))
    expect("260-прямой порядок: предмет чист (без «кажется»)",
           not state.views.items("мёд кажется")
           and state.views.subjects() == ["мёд"])
    expect("260-прямая кажимость: оценка дословная",
           state.views.items("мёд") == ["вкусным"])
    looks = _fresh()
    looked = _say("море выглядит красивым", looks)
    expect("260-«выглядит»: мнение о «море»",
           "мнение" in looked.lower()
           and bool(looks.views.items("море"))
           and not looks.views.items("море выглядит"))
    reverse = _fresh()
    back = _say("мёд вкусным кажется", reverse)
    expect("260-обратный порядок: глагол в конце — мнение",
           "мнение" in back.lower()
           and bool(reverse.views.items("мёд")))
    first_person = _fresh()
    mine = _say("мне кажется мёд вкусным", first_person)
    expect("260-оборот от первого лица: «мне кажется» срезан",
           "мнение" in mine.lower()
           and bool(first_person.views.items("мёд"))
           and not first_person.views.items("мне кажется мёд"))
    expect("260-сигнал сильный: verb_led на кажимости — правда",
           verb_led("мёд кажется вкусным")
           and verb_led("море выглядит красивым")
           and verb_led("мёд вкусным кажется"))
    expect("260-предикат: прямой порядок разбирается",
           seeming("мёд кажется вкусным") == ("мёд", "вкусным"))
    expect("260-предикат: оборот первого лица разбирается",
           seeming("мне кажется мёд вкусным") == ("мёд", "вкусным"))


def check_opinion_battery() -> None:
    """6: батарея настоящего мнения прежних форм (обязательна)."""
    state = _fresh()
    for phrase, subject in (("кофе вкусный", "кофе"),
                            ("я люблю рыбу жареную", "рыбу жареную"),
                            ("мёд скучный", "мёд")):
        reply = _say(phrase, state)
        expect("260-мнение живо: «{}»".format(phrase),
               "мнение" in reply.lower()
               and bool(state.views.items(subject)))


def check_witness_control() -> None:
    """7-8: свидетель этапа 259 прежен; вопрос зрения не мнение."""
    witness = _fresh()
    _say("кит это зверь", witness)
    lesson = _say("кит дышит лёгкими", witness)
    expect("260-контроль 259: хрупкий хвост без кажимости — кандидат",
           "кит дышит лёгкими" in witness.relations.candidates()
           and "мнение" not in lesson.lower())
    expect("260-контроль 259: склад мнений пуст",
           not witness.views.items("кит дышит"))
    asked = _fresh()
    question = _say("как выглядит море", asked)
    expect("260-вопрос зрения: «как выглядит» — не мнение",
           "мнение" not in question.lower()
           and not asked.views.subjects())


def check_seem_boundaries() -> None:
    """9-11: границы хвоста, мусорный предмет, чистота предиката."""
    from agi.core.opinionhear import seeming

    state = _fresh()
    long_tail = _say("мёд кажется вкусным мне", state)
    expect("260-хвост длиннее слова: не мнение (честная граница)",
           "мнение" not in long_tail.lower()
           and not state.views.subjects())
    short = _fresh()
    bare = _say("мёд кажется", short)
    expect("260-недосказ: «мёд кажется» — не мнение",
           "мнение" not in bare.lower()
           and not short.views.subjects())
    junk = _fresh()
    nothing = _say("мне кажется что нибудь вкусным", junk)
    expect("260-мусорный предмет: «что нибудь» — не мнение",
           "мнение" not in nothing.lower()
           and not junk.views.subjects())
    before_views = state.views.count()
    before_candidates = list(state.relations.candidates())
    expect("260-предикат чист: seeming ничего не пишет",
           seeming("кит дышит лёгкими") is None
           and seeming("кит кажется полезным") == ("кит", "полезным")
           and state.views.count() == before_views
           and list(state.relations.candidates()) == before_candidates)


def run_all() -> None:
    """Все проверки этапа 260 (живые обороты, ОЗУ-состояние)."""
    check_seem_orders()
    check_opinion_battery()
    check_witness_control()
    check_seem_boundaries()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage260_check: все проверки пройдены")
