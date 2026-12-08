# -*- coding: utf-8 -*-
"""Проверки этапа 169 (свободное «почему»/«докажи» без связки).

Оставшийся предел разрыва 6 критического разбора (docs/Критический
разбор.md, ревизия 08.12.2026): рассуждение отвечало на ПЯТЬ
синтаксисов вопроса — и все требовали связку «это» («почему москва
ЭТО место»). Живая речь говорит короче: «почему москва место» —
и до этапа фраза уходила в вопрос по ролям про «москва» (ответ —
прямой факт «столица россии» + «Объяснить пока не могу»), хотя знание
для пути-причины из 3 фактов было выучено. Обещанный планами
(уровень 10) шаг «объяснение в вопросах „почему“ БЕЗ связки» —
проба подтвердила незакрытость.

Этап 169 закрывает (новый модуль agi/core/freethink.py):

- РАЗБОР: ведущая роль/глагол узнаётся как у вопросов со связкой;
  остаток БЕЗ связки делится на стороны по РОЛЯМ слов выученных
  определений (meaninglisten.role_counts — тот же кирпичик, что
  понимал «париж столица франции» этапом 155, но здесь он служит
  вопросу, а не записи);
- ОДИН ОТВЕТ: стороны собираются в полный оборот и отвечают ТЕ ЖЕ
  whythink.explain / proofthink.proof — путь по графу знания,
  «мой вывод из N фактов», без второй логики;
- ПОРЯДОК ВЕТВЕЙ ПЕРЕНЕСЁН: whythink/proofthink/freethink теперь
  стоят ПЕРЕД вопросом по ролям — выученный маркер near_miss
  («место» из непонятого вопроса становится маркером, этап 66)
  больше не поглощает вопрос причины чужой веткой: живая проба
  сессии нашла, что ПОВТОРНЫЙ «почему москва место» уходил
  в roles-факт вместо пути.

Что проверяется:

1. РАЗБОР: «почему москва место» и «докажи москва место» дают
   стороны («москва», «место»); заполнители («а почему…», «а ну
   докажи…»), союз «что» у глагола; не-вопросы (роль не первая,
   одно слово остатка, чужие слова без ролей) — None;
2. ЧЕСТНОСТЬ РАЗБОРА: двусмысленность (первое слово — и субъект,
   и значение) — None; хвост без роли значения — None; дубль —
   None (как у guessed этапа 155);
3. ПУТЬ: свободный вопрос отвечает путём из N фактов (та же
   лестница, что у «почему X это Y»); прямой факт — «потому что
   вы мне это сказали»; незнание — честное «не знаю почему»;
4. ПОРЯДОК: ПОСЛЕ первой пробы (near_miss выучил «место» маркером)
   повторный вопрос отвечает ПУТЬ-ПРИЧИНОЙ, а не фактом ролей —
   перенос ветвей жив; вопросы со связкой живы как раньше;
5. ЖИВОЙ ОБОРОТ: полный путь repl.turn — мусорная запись в память
   не пишется, фраза-зона честно живёт (no_answer);
6. ГЕНЕРАЦИОННАЯ ЧЕСТНОСТЬ: прошлый код на той же пробе отвечал
   вопросом по ролям (факт вместо причины) — текущий отвечает
   путём; «прошлая версия этого не решала» — мера R20;
7. ЧУЖИЕ ВЕТВИ: вопрос по ролям без причины («москву опиши»),
   «что является» (обратный), цепной «что» — живут как раньше.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_turn


def _teach(state) -> None:
    """Учит лестницу знания: москва → столица → главный город → место."""
    repl_turn("москва это столица россии", state)
    repl_turn("столица россии это главный город", state)
    repl_turn("главный город это место", state)


def check_parse() -> None:
    """Разбор свободного вопроса: стороны по ролям опыта."""
    from agi.core.state import AppState
    from agi.core import freethink

    state = AppState(ram=True)
    _teach(state)
    expect("свободное 169: разбор «почему» без связки",
           freethink.split_sides("москва место", state)
           == ("москва", "место"),
           str(freethink.split_sides("москва место", state)))
    expect("свободное 169: многословное значение",
           freethink.split_sides("москва главный город", state)
           == ("москва", "главный город"),
           str(freethink.split_sides("москва главный город", state)))
    expect("свободное 169: остаток после роли",
           freethink.after_lead("почему москва место") == "москва место",
           str(freethink.after_lead("почему москва место")))
    expect("свободное 169: заполнители перед ролью",
           freethink.after_lead("а почему москва место") == "москва место",
           str(freethink.after_lead("а почему москва место")))
    expect("свободное 169: глагол с союзом «что»",
           freethink.after_lead("а ну докажи что москва место")
           == "москва место",
           str(freethink.after_lead("а ну докажи что москва место")))
    # Не свободный вопрос: чужая роль, одно слово остатка.
    expect("свободное 169: чужая роль — не остаток",
           freethink.after_lead("что такое москва") is None,
           str(freethink.after_lead("что такое москва")))
    expect("свободное 169: роль без остатка",
           freethink.after_lead("почему") is None,
           str(freethink.after_lead("почему")))
    # Чужие слова без ролей опыта не притворяются сторонами.
    expect("свободное 169: незнакомый остаток — None",
           freethink.split_sides("зуквуф кварк", state) is None,
           str(freethink.split_sides("зуквуф кварк", state)))
    expect("свободное 169: одно слово — None",
           freethink.split_sides("москва", state) is None,
           str(freethink.split_sides("москва", state)))


def check_ambiguity() -> None:
    """Двусмысленность и хвост без роли значения — честный None."""
    from agi.core.state import AppState
    from agi.core import freethink

    state = AppState(ram=True)
    _teach(state)
    # «столица россии» видела и роль субъекта («столица россии это
    # главный город»), и роль значения («москва это столица россии»)
    # — кто субъект, не угадывается. «главный город место» — та же
    # двусмысленность («главный» встречался и X, и Y-стороной).
    expect("свободное 169: двусмысленность — None",
           freethink.split_sides("столица россии место", state) is None,
           str(freethink.split_sides("столица россии место", state)))
    expect("свободное 169: двусмысленный субъект — None",
           freethink.split_sides("главный город место", state) is None,
           str(freethink.split_sides("главный город место", state)))
    # Хвост без роли значения: «москва» видела только субъект.
    expect("свободное 169: хвост без роли значения — None",
           freethink.split_sides("москва берлин", state) is None,
           str(freethink.split_sides("москва берлин", state)))
    # Дубль слова в обеих сторонах — не разбиение (как у guessed).
    expect("свободное 169: дубль слова — None",
           freethink.split_sides("москва москва", state) is None,
           str(freethink.split_sides("москва москва", state)))


def check_path_answer() -> None:
    """Путь: свободный вопрос отвечает лестницей фактов."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    reply = repl_turn("почему москва место", state)
    expect("свободное 169: путь из 3 фактов назван",
           "мой вывод из 3 фактов" in reply, reply.splitlines()[0])
    expect("свободное 169: лестница построчна",
           reply.count("— «") >= 3, reply)
    expect("свободное 169: пометка «Вывод, не факт»",
           "Вывод, не факт" in reply, reply[-200:])
    proof = repl_turn("докажи москва место", state)
    expect("свободное 169: доказательство с итогом",
           "Что и требовалось доказать" in proof, proof.splitlines()[0])


def check_direct_fact() -> None:
    """Прямой факт: «потому что вы мне это сказали»."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    reply = repl_turn("почему москва столица россии", state)
    expect("свободное 169: прямой факт — «потому что»",
           "потому что вы мне это сказали" in reply, reply)
    expect("свободное 169: без «вывода»",
           "мой вывод" not in reply, reply)


def check_unknown() -> None:
    """Незнание: пути нет — честное «не знаю почему»."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    # «берлин» не учили: роли значения у «берлин» нет — вопрос
    # не разбирается, путь живого отказа прежний (запасной ответ).
    reply = repl_turn("почему берлин место", state)
    expect("свободное 169: незнакомый хвост не разбирается",
           "не знаю" in reply or "нечего ответить" in reply,
           reply[:120])


def check_live_dialog() -> None:
    """Живой оборот: мусора нет, зона живёт, повтор разбирается."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    before = len(state.memory.items())
    reply = repl_turn("почему москва место", state)
    after = state.memory.items()
    expect("свободное 169: живой ответ — путь",
           "мой вывод из 3 фактов" in reply, reply.splitlines()[0])
    expect("свободное 169: мусорная запись не родилась",
           len(after) == before
           and "почему москва место" not in dict(after),
           str([key for key, _value in after]))
    # ПОРЯДОК ВЕТВЕЙ: первая проба могла выучить «место» маркером
    # (near_miss этапа 66) — повтор обязан отвечать ПУТЬ-причину,
    # а не факт ролей (живая находка сессии: перенос ветвей).
    again = repl_turn("почему москва место", state)
    expect("свободное 169: повторный вопрос — путь, не факт ролей",
           "мой вывод из 3 фактов" in again, again.splitlines()[0])
    third = repl_turn("докажи москва место", state)
    expect("свободное 169: повторное «докажи» — путь",
           "мой вывод из 3 фактов" in third, third.splitlines()[0])


def check_generational() -> None:
    """Генерационная честность: прошлый код отвечал фактом ролей."""
    from agi.core.state import AppState
    from agi.core import roles

    state = AppState(ram=True)
    _teach(state)
    # Прошлый порядок (до этапа 169): вопрос по ролям стоял РАНЬШЕ
    # почему-ветки — «почему москва место» уходил в roles-ветку
    # (живая проба сессии по коду). В чистой памяти roles на этой
    # фразе молчит («место» — не маркер), но смысл переноса виден
    # на ответе: старый порядок отдал бы ФАКТ субъекта, текущий —
    # ПУТЬ-причину. Проверяем признак переноса: why-ветка отвечает
    # раньше ролей.
    from agi.core import mind
    reply, _reason, _confidence = mind.think_with_source(
        "почему москва место", state)
    expect("генерация 169: текущий ответ — путь-причина",
           "мой вывод из 3 фактов" in reply, reply.splitlines()[0])
    # И на вопросе СО связкой — тот же признак (whythink раньше ролей).
    reply2, _r2, _c2 = mind.think_with_source(
        "почему москва это место", state)
    expect("генерация 169: вопрос со связкой — путь-причина",
           "мой вывод из 3 фактов" in reply2, reply2.splitlines()[0])
    expect("генерация 169: факт ролей не поглощает причину",
           "Объяснить пока не могу" not in reply2
           and "Объяснить пока не могу" not in reply,
           reply2.splitlines()[0])


def check_other_branches() -> None:
    """Порядок ветвей: чужие вопросы живут как раньше."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    described = repl_turn("москву опиши", state)
    expect("свободное 169: вопрос по ролям жив",
           "столица россии" in described, described[:120])
    back = repl_turn("что является место", state)
    expect("свободное 169: обратный вывод жив",
           "главный город" in back, back[:120])
    chain = repl_turn("москва это место", state)
    expect("свободное 169: цепной вывод «что» жив",
           "мой вывод из 3 фактов" in chain, chain.splitlines()[0])
    stated = repl_turn("берлин это столица германии", state)
    expect("свободное 169: выслушивание живо",
           "Услышал" in stated, stated[:120])


def run_all() -> None:
    """Все проверки этапа 169 — одной строкой для tools/selfcheck.py."""
    check_parse()
    check_ambiguity()
    check_path_answer()
    check_direct_fact()
    check_unknown()
    check_live_dialog()
    check_generational()
    check_other_branches()
