# -*- coding: utf-8 -*-
"""Проверки этапа 94 (ценность пробела и точный вопрос — R9, шаг 2).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage92_check.py. Способность этапа (ступень R9 «Карта
незнания», docs/Лестница AGI.md): система сама выбирает, что ценнее
узнать, и сама задаёт пользователю точный вопрос по делу. Мера
ценности — из настоящих данных: спрос (сколько слепых зон несут
слово) × 2 + связи (где слово стоит в знании — списки и значения)
+ вопросы (звучало ли в этой встрече). Точный вопрос — подтверждение
гипотезы соседей (analogy.hypothesis: «вы сказали, что москва и париж
— столицы; берлин тоже столица?») или прямой («что такое X?»);
поднятое в баннере не повторяется (анти-повтор Insights), контрпример
не поднимается (этап 50). Ответ на вопрос — путь потока: сказанное
определение становится знанием и закрывает пробел.

Проверяется: мера (спрос главнее, связи и вопросы — поддержка),
выбор (самый ценный поднимается, устойчивый порядок), точный вопрос
(гипотеза есть — подтверждение; нет — прямой), анти-повтор и
контрпримеры, баннер (identity.intro с valuable), карта незнания
показывает самый ценный, живой путь (сказанное слово закрывает
пробел — следующий вопрос другой), замер запуска не тронут.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn


def _state_with_gaps():
    """Состояние примера: зоны разного спроса и связи в знании.

    Зоны пишутся живым путём реплики (repl_learn) — как в диалоге:
    закрытие зон знанием (close_gained, этап 69) работает на пути
    живой реплики, и проверки живого пути честно его видят. Вопрос
    «что такое берлин» зоной НЕ становится: аналогия с двумя соседями
    уже отвечает гипотезой (этап 33) — честное поведение, живой
    спрос «берлин» — одна зона «берлин большой».
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    state.memory.set_fact("города", "москва париж берлин")
    repl_learn("берлин большой", state)
    repl_learn("где находится берлин", state)
    repl_learn("что такое облако", state)
    return state


def check_score_measure() -> None:
    """Мера ценности: спрос × 2 + связи + вопросы, из данных.

    «берлин» — спрос 2 зоны (× 2 = 4) + 1 связь (список «города»);
    «облако» — спрос 1 зона (× 2 = 2), связей нет. Слово со фактом —
    не пробел (мера 0).
    """
    from agi.core import unknownvalue

    state = _state_with_gaps()
    expect("мера: спрос и связи считаются",
           unknownvalue.score(state, "берлин") == 5,
           str(unknownvalue.score(state, "берлин")))
    expect("мера: изолированный пробел — только спрос",
           unknownvalue.score(state, "облако") == 2,
           str(unknownvalue.score(state, "облако")))
    expect("мера: слово со фактом — не пробел",
           unknownvalue.score(state, "москва") == 0,
           str(unknownvalue.score(state, "москва")))


def check_best_choice() -> None:
    """Выбор: самый ценный пробел поднимается, порядок устойчив.

    После факта о «берлин» зоны о нём остаются живыми (вопросы
    «берлин большой» и «где находится берлин» — не вопросы о значении,
    close_answered их честно не закрывает), но само слово «берлин»
    больше не пробел (факт есть); спрос зон переходит словам
    «большой» и «находится» — по одной зоне без связей, «облако»
    с тем же спросом. Порядок при равной мере — алфавит.
    """
    from agi.core import unknownvalue

    state = _state_with_gaps()
    found = unknownvalue.best(state)
    expect("выбор: связанный спрашиваемый пробел — первый",
           found is not None and found[0] == "берлин" and found[1] == 5,
           str(found))
    # Факт о берлине живым путём: слово закрылось, зоны остались
    # (честно), спрос перешёл к словам остаточных зон.
    repl_learn("берлин это столица германии", state)
    after = unknownvalue.best(state)
    expect("выбор: закрытое слово больше не поднимается",
           after is not None and after[0] != "берлин", str(after))
    # ЭТАП 265 (намеренная смена поведения, прецедент — обновление
    # проверки 263 этапом 264): зона «берлин большой» — СКАЗАННАЯ
    # пользователем фраза о незнакомом тогда предмете; тройка
    # «берлин это столица германии» знакомит предмет — и ОТЛОЖЕННЫЙ
    # УРОК срабатывает (закрытие зон зовёт мышление, выслушивание
    # пишет свойство знакомого предмета — слова пользователя стали
    # знанием, зона честно закрылась). Вопросные зоны живут, как
    # прежде: «где находится берлин» и «что такое облако».
    expect("выбор: вопросные зоны честно живы (этап 265)",
           state.gaps.count() == 2
           and "где находится берлин" in [zone for zone, _ in
                                          state.gaps.items()]
           and state.memory.get_fact("берлин большой") == "большой",
           str(state.gaps.items()))


def check_question_kinds() -> None:
    """Точный вопрос: гипотеза — подтверждение, без — прямой.

    У «берлин» соседи списка с общим признаком «столица» — вопрос
    подтверждения; у «облако» соседей нет — прямой вопрос. Оба зовут
    путь потока (сказать одну фразу), не команды.
    """
    from agi.core import unknownvalue

    state = _state_with_gaps()
    with_hypothesis = unknownvalue.question(state, "берлин")
    expect("вопрос: гипотеза соседей — подтверждение",
           "москва" in with_hypothesis and "столица" in with_hypothesis
           and "тоже" in with_hypothesis, with_hypothesis)
    direct = unknownvalue.question(state, "облако")
    expect("вопрос: без гипотезы — прямой вопрос",
           direct.startswith("Что такое «облако»?"), direct)


def check_line_and_antirepeat() -> None:
    """Строка баннера: мера + вопрос; анти-повтор не повторяет слово.

    После «берлин» (мера 5) анти-повтор поднимает следующее по мере;
    контрпримеры (этап 50) не поднимаются вовсе.
    """
    from agi.core import unknownvalue

    state = _state_with_gaps()
    line = unknownvalue.line(state, skip=set())
    expect("строка: пробел с мерой и вопросом",
           line.startswith("Самый важный мой пробел: «берлин»")
           and "спрос: 2 зоны" in line and "связи: 1" in line, line)
    expect("строка: поднятое слово запомнено",
           state.insights.known("берлин"), str(state.insights.words()))
    # Анти-повтор: следующая строка поднимает другой пробел
    # (все остаточные слова — по мере 2, берлин не возвращается).
    again = unknownvalue.line(state, skip=state.insights.words())
    expect("строка: анти-повтор — другой пробел",
           again != "" and "«берлин»" not in again, again)
    # Контрпример: отвергнутые слова не поднимаются (этап 50) —
    # помечаем всех кандидатов (включая берлин), строка честно пуста.
    for word in ("берлин", "большой", "находится", "облако"):
        state.counterexamples.note(word, "столица")
    rejected = unknownvalue.line(state, skip=set())
    expect("строка: контрпримеры не поднимаются",
           rejected == "", rejected)


def check_banner_and_map() -> None:
    """Баннер и карта: ценный пробел с вопросом в обоих местах."""
    from agi.core import identity, unknownmap, unknownvalue
    from agi.core.state import AppState

    state = _state_with_gaps()
    banner = identity.intro(facts=3, valuable=unknownvalue.line(
        state, skip=state.insights.words()))
    expect("баннер: блок ценного пробела в приветствии",
           "Самый важный мой пробел: «берлин»" in banner, banner)
    lines = "\n".join(unknownmap.map_lines(state))
    expect("карта: самый ценный показан с мерой",
           "самый ценный: «берлин»" in lines
           and "спрос: 2 зоны" in lines, lines)
    reply, reason, _confidence = unknownmap.reply("чего ты не знаешь", state)
    expect("карта: причина называет и ценность",
           "самый ценный" in reason, reason)


def check_stream_closes() -> None:
    """Живой путь: ответ на вопрос (без команды) закрывает пробел.

    Вопрос баннера про «берлин» — пользователь отвечает обычной
    фразой «берлин это столица германии» — знание «из разговора»,
    слово «берлин» больше не пробел (у него факт), «почему»
    называет источник «из разговора»; зоны остаточных вопросов
    честно живы (не вопросы о значении).
    """
    from agi.core import unknownvalue

    state = _state_with_gaps()
    first = unknownvalue.best(state)
    expect("путь: до ответа ценный — берлин",
           first is not None and first[0] == "берлин", str(first))
    reply, reason, _confidence = repl_learn(
        "берлин это столица германии", state)
    expect("путь: сказанное стало знанием из разговора",
           "Услышал и запомнил" in reply
           and "из разговора" in reason, reply[:120])
    after = unknownvalue.best(state)
    expect("путь: слово с фактом больше не пробел",
           after is not None and after[0] != "берлин", str(after))


def run_all() -> None:
    """Открывает проверки этапа 94 (см. докстринг модуля)."""
    check_score_measure()
    check_best_choice()
    check_question_kinds()
    check_line_and_antirepeat()
    check_banner_and_map()
    check_stream_closes()
