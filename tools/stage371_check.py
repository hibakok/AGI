# -*- coding: utf-8 -*-
r"""Проверки этапа 371 — «ЗАПРОС СВОЙСТВА У РОДА "ПРОГРАММЫ НАД
ЗНАНИЕМ"» (0.361.0).

Фронт (1) планов части 11 после этапа 370: «новые запросы рода
(свойство, сосед поля) и бутстрап программы из программ». Живая
проба ДО кода — tools/probe371_before.py (сцены А–Д): свойства
«синяя»/«пресная» в памяти, fit отказывал — слот не наполнял ни
один запрос; сцена Г (перенос «вода быстрая») — молчание рода.

Суть этапа: ТРЕТИЙ запрос слота — СВОЙСТВО ПРЕДМЕТА. Знание
свойств писалось слухом predicatesay тем же фактом «из разговора»
(«море синяя»), но род «программы над знанием» не умел объяснять
материалом свойств ВООБЩЕ: подгонка честно отказывала (гейт (б)
explainmake — слот без запроса). Теперь explainquery.property_of
читает первое свойство предмета одной точкой правды
(predanswer._predicate_tail), порядок подгонки — класс, связь,
свойство (тройка прямее связи, связь прямее прилагательного).

Проверки (живым оборотом repl.turn на ОЗУ, как проба):

1. ЗАПРОС: property_of читает первое свойство; незнакомый — None;
   детерминизм порядка памяти; тройка/связь свойством не мимикрируют.
2. ПОДГОНКА: fit со слотом-свойством рождает программу
   (['вода', None], ['свойство']); слот-свойство в QUERIES третий.
3. ЭКЗАМЕН: «объясни море» отвечает «вода синяя» составленной
   программой; причина называет род («объяснение:»).
4. ПЕРЕНОС: свежий предмет («река быстрая» — примера не было)
   отвечает «вода быстрая» — фраза, никем не сказанная (композиция).
5. ПОРЯДОК ЗАПРОСОВ: двусмыслённый слот (классом и свойством)
   решает порядок — прямое знание главнее.
6. КОНТРОЛЬ: программа со слотом-связью рождается и сегодня
   (границы прежних этапов не тронуты — сцена В пробы).
7. ЧЕСТНОЕ МОЛЧАНИЕ: предмет без свойств и тройки — ветвь молчит,
   прежний путь жив.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import explainmake, explainquery  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Материал свойств (валюта сцены А пробы 371): тройка + свойство.
TEACH = ("море это вода", "море синяя",
         "озеро это вода", "озеро пресная")
EXAMPLES = ("объясни море = вода синяя",
            "объясни озеро = вода пресная")
TRANSFER_TEACH = ("река это вода", "река быстрая")


def _world() -> AppState:
    """Мир со знанием и примерами (учёба — живым оборотом)."""
    state = AppState(ram=True)
    for phrase in TEACH:
        repl_turn(phrase, state)
    for phrase in EXAMPLES:
        repl_turn(phrase, state)
    return state


def query_brick() -> None:
    """1: запрос свойства — чтение, пустота, детерминизм, чистота."""
    state = _world()
    expect("371-запрос: «море» -> «синяя»",
           explainquery.property_of("море", state) == "синяя")
    expect("371-запрос: «озеро» -> «пресная»",
           explainquery.property_of("озеро", state) == "пресная")
    expect("371-запрос: незнакомый предмет — None",
           explainquery.property_of("тритон", state) is None)
    again = explainquery.property_of("море", state)
    expect("371-запрос: детерминизм (первое свойство памяти)",
           again == "синяя", "значение: {}".format(again))
    # Тройка и связь не мимикрируют свойством: предмет только
    # с тройкой/связью свойством пуст.
    link_world = AppState(ram=True)
    for phrase in ("кит это зверь", "кит дышит лёгкими"):
        repl_turn(phrase, link_world)
    expect("371-запрос: тройка/связь — не свойство (None)",
           explainquery.property_of("кит", link_world) is None)


def queries_order() -> None:
    """2: порядок подгонки — класс, связь, свойство (прямота)."""
    names = [name for name, _query in explainquery.QUERIES]
    expect("371-порядок: класс первый",
           names[0] == "класс", "порядок: {}".format(names))
    expect("371-порядок: связь второй",
           names[1] == "связь-объект", "порядок: {}".format(names))
    expect("371-порядок: свойство третий",
           names[2] == "свойство", "порядок: {}".format(names))


def fit_property() -> None:
    """3: подгонка — программа со слотом-свойством рождается."""
    state = _world()
    pairs = list(state.explain.items())
    program = explainmake.fit(pairs, state)
    expect("371-подгонка: склад выровнен двумя примерами",
           pairs == [("море", "вода синяя"), ("озеро", "вода пресная")],
           "склад: {}".format(pairs))
    # ЭТАП 372: запросы — ПАРЫ (имя, глагол); свойство хранит
    # слово скелета перед слотом («вода»), совпадением не пользуется
    # (строка протухла невидимо — счётчик, этап 375).
    expect("371-подгонка: программа — (['вода', слот], свойство-пара)",
           program == (["вода", None], [("свойство", "вода")]),
           "программа: {}".format(program))
    expect("371-подгонка: воспроизведение примеров живо",
           program is not None and explainmake.reproduce(program, pairs,
                                                         state))


def exam_taught() -> None:
    """4: экзамен — вопрос преподаванному предмету составлен."""
    state = _world()
    reply = repl_turn("объясни море", state)
    expect("371-экзамен: «объясни море» — составленное объяснение",
           "вода синяя" in reply,
           "ответ: {}".format(reply[:90]))
    from agi.core import mind
    reason = mind.think_with_source("объясни море", state)[1]
    expect("371-экзамен: причина называет род (объяснение:)",
           reason.startswith("объяснение:"), reason[:80])


def exam_transfer() -> None:
    """5: перенос — свежий предмет без примера (композиция)."""
    state = _world()
    for teach in TRANSFER_TEACH:
        repl_turn(teach, state)
    reply = repl_turn("объясни река", state)
    expect("371-перенос: свежему предмету — его фраза",
           "вода быстрая" in reply,
           "ответ: {}".format(reply[:90]))
    # КОМПОЗИЦИЯ: «вода быстрая» о РЕКЕ не звучала ни разу —
    # программа составила её запросами (класс из тройки + свойство).
    said = TEACH + EXAMPLES + TRANSFER_TEACH
    expect("371-композиция: ответ свежему — никем не сказан",
           all("вода быстрая" not in phrase for phrase in said))


def order_resolves_ambiguity() -> None:
    """6: слот, подгоняемый и классом, и свойством — решает порядок.

    Прямое знание главнее: предмет с тройкой «море это синяя»
    и свойством «море синяя» (одно слово дважды в знании) в слоте
    «синяя» подгоняется КЛАССОМ (первый кандидат), не свойством
    — та же валюта честности, что у мышления (определение
    главнее выученной связи). Слот один и тот же — победитель
    первый по порядку QUERIES.
    """
    state = AppState(ram=True)
    for phrase in ("море это синяя", "море синяя",
                   "озеро это пресная", "озеро пресная"):
        repl_turn(phrase, state)
    pairs = [("море", "синяя"), ("озеро", "пресная")]
    program = explainmake.fit(pairs, state)
    expect("371-порядок: слот подгоняется классом (первый)",
           program is not None and program[1] == [("класс", None)],
           "программа: {}".format(program))


def control_link_alive() -> None:
    """7: контроль — программа со слотом-связью рождается (сцена В)."""
    state = AppState(ram=True)
    for phrase in ("кит это зверь", "кит дышит лёгкими",
                   "акула это рыба", "акула дышит жабрами"):
        repl_turn(phrase, state)
    for phrase in ("объясни кит = зверь что дышит лёгкими",
                   "объясни акула = рыба что дышит жабрами"):
        repl_turn(phrase, state)
    reply = repl_turn("объясни кит", state)
    expect("371-контроль: слот-связь жива («зверь что дышит лёгкими»)",
           "зверь что дышит лёгкими" in reply,
           "ответ: {}".format(reply[:90]))


def honest_silence() -> None:
    """8: предмет без свойств и тройки — ветвь молчит, путь жив."""
    state = _world()
    reply = repl_turn("объясни тритон", state)
    expect("371-молчание: без знания — честный прежний путь",
           "объяснение собрано" not in reply,
           "ответ: {}".format(reply[:90]))


def run_all() -> None:
    """Все проверки этапа 371 (окно контроля: --stage 371)."""
    query_brick()
    queries_order()
    fit_property()
    exam_taught()
    exam_transfer()
    order_resolves_ambiguity()
    control_link_alive()
    honest_silence()


if __name__ == "__main__":
    run_all()
