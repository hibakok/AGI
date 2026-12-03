# -*- coding: utf-8 -*-
"""Проверки этапа 65 (формы многословного субъекта и роли «кто», «где», «почему»).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage64_check.py. Способность этапа (ступень R4 — шаг 3):
«назови столицы франции» — многословный субъект в других формах слов
разрешается пословным корнем (новая ветвь agi/core/subjectforms.py,
индекс по корню первого слова), а вопросные слова «кто»/«где»/«почему»
— сигналы, О ЧЁМ спросили: «кто» и «где» спрашивают сущность (значение
раньше субъекта, как с «назови»), «почему» — причину (ответ честно
отличает знание от объяснения), пометка понимания называет роль.
Сюда же: сценарий R4 полной формулировки (перефразировки + роли +
синоним-перефразировка слова субъекта), честность (спорящие сигналы,
два похожих субъекта), скорость и живой запуск. Запускается всё
вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import time

from checklib import expect, repl_learn, run_program


def _state_pairs():
    """Состояние примера: факты-пары (многословный субъект — ключ)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("столица франции", "париж")
    state.memory.set_fact("москва", "столица россии")
    return state


def _state_triples():
    """Состояние примера: факт-тройка (субъект — сторона X до связи)."""
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "столица франции", "город")
    return state


def check_subjectforms_brick() -> None:
    """Кирпичики subjectforms: пословный корень куска, один кандидат."""
    from agi.core import subjectforms
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("столица франции", "париж")
    expect("формы: кусок находит субъект по пословному корню",
           subjectforms.matches(state.memory, "столицы франции")
           == ["столица франции"],
           str(subjectforms.matches(state.memory, "столицы франции")))
    expect("формы: ключ куска-формы — ключ факта",
           subjectforms.key(state.memory, "столицы франции")
           == "столица франции",
           str(subjectforms.key(state.memory, "столицы франции")))
    expect("формы: точное совпадение — дело точного поиска",
           subjectforms.matches(state.memory, "столица франции") == [],
           str(subjectforms.matches(state.memory, "столица франции")))
    expect("формы: одно слово — не дело ветви",
           subjectforms.matches(state.memory, "столицу") == [], "")
    expect("формы: чужой субъект — пусто",
           subjectforms.matches(state.memory, "столицы японии") == [], "")
    # Два похожих субъекта (пара + тройка об одном субъекте) — честно
    # не угадать (правило «один кандидат»; точный путь knows их
    # различает — формам достаточно одной записи).
    two = AppState(ram=True)
    two.memory.set_fact("столица франции", "париж")
    from agi.core import triples as _triples
    _triples.set_triple(two.memory, "столица франции", "город")
    expect("формы: два похожих субъекта — не знает и не разрешает",
           subjectforms.knows(two.memory, "столицы франции") is False
           and subjectforms.key(two.memory, "столицы франции") is None, "")
    # Субъект тройки — тоже субъект (единый взгляд этапа 53).
    triple = _state_triples()
    expect("формы: субъект тройки — тот же субъект",
           subjectforms.key(triple.memory, "столицы франции")
           == "столица франции это город",
           str(subjectforms.key(triple.memory, "столицы франции")))


def check_understand_span_form() -> None:
    """Кирпичик understand: кусок-форма из 2+ слов — субъект (этап 65)."""
    from agi.core import roles

    def knows(span: str) -> bool:
        return False  # точного знания нет — только формы

    def knows_span_form(span: str) -> bool:
        return span == "столицы франции"

    found = roles.understand("опиши столицы франции", knows,
                             knows_span_form=knows_span_form)
    expect("понимание: кусок-форма — субъект, догадка помечена",
           found is not None and found.subject == "столицы франции"
           and found.by_form and found.markers == ("опиши",),
           str(found))
    found = roles.understand("назови столицы франции", knows,
                             knows_span_form=knows_span_form)
    expect("понимание: кусок-форма после глагола значения",
           found is not None and found.subject == "столицы франции"
           and found.markers == ("назови",), str(found))
    expect("понимание: чужой кусок — не понял",
           roles.understand("опиши столицы японии", knows,
                            knows_span_form=knows_span_form) is None, "")


def check_span_reply() -> None:
    """Ответ по форме куска: пометка «формы слов», факт называет значение."""
    from agi.core import roles

    state = _state_pairs()
    reply, reason, confidence = roles.reply("опиши столицы франции", state)
    expect("кусок: пометка — формы слов, не одного слова",
           reply.startswith("«опиши столицы франции» — понял как вопрос "
                            "про «столицы франции», похоже на формы слов "
                            "«столица франции»:"), reply[:120])
    expect("кусок: факт назван", "столица франции = париж" in reply, reply)
    expect("кусок: причина честно называет формы",
           "формы слов" in reason and "«столиц франции»" not in reason,
           reason)
    expect("кусок: уверенность — не выше «скорее уверен»",
           confidence == "скорее уверен", confidence)
    # Глагол значения не мешает: значения не нашлось — путь субъекта.
    reply, _reason, _confidence = roles.reply("назови столицы франции", state)
    expect("кусок: «назови» честно пробует путь субъекта",
           "столица франции = париж" in reply
           and "формы слов" in reply, reply[:120])
    # Тройка: субъект-форма разрешается в тройку, понятие для показа — X.
    triple = _state_triples()
    reply, _reason, _confidence = roles.reply("опиши столицы франции", triple)
    expect("кусок: тройка отвечает своей строкой",
           "«столица франции» — это — «город»" in reply, reply)
    # Многословный вопрос на паре-значении («москва = столица россии»)
    # — форма куска «столицу россии» не перебивает смысл вопроса
    # о значении этапа 64.
    mixed = _state_pairs()
    reply, _reason, _confidence = roles.reply("назови столицу россии", mixed)
    expect("кусок: вопрос о значении жив (этап 64 — регресс)",
           "москва = столица россии" in reply
           and "про значение" in reply, reply[:120])


def check_roles_brick() -> None:
    """Кирпичики ролей: role_word, roles_in_markers, asks_identity."""
    from agi.core import roles

    expect("роли: слово -> каноническая роль",
           roles.role_word("кому") == "кто"
           and roles.role_word("куда") == "где"
           and roles.role_word("отчего") == "почему"
           and roles.role_word("что") is None, "")
    expect("роли: сигналы схлопываются в одну",
           roles.roles_in_markers(("кто", "мне", "кому")) == {"кто"}, "")
    expect("роли: без сигналов — пусто",
           roles.roles_in_markers(("что", "мне")) == set(), "")
    expect("роли: спорящие сигналы — два",
           roles.roles_in_markers(("кто", "где")) == {"кто", "где"}, "")
    expect("роли: «кто» — слово сущности, «почему» — нет",
           roles.asks_identity("кто столица россии")
           and roles.asks_identity("где москва")
           and not roles.asks_identity("почему москва")
           and not roles.asks_identity("опиши москва"), "")


def check_roles_reply() -> None:
    """Ответы различают роль: «где» — субъект, «кто» — значение, «почему» — причина."""
    from agi.core import roles
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "москва", "столица россии")
    reply, reason, _confidence = roles.reply("где москва", state)
    expect("роли: пометка называет роль «где»",
           reply.startswith("«где москва» — понял как вопрос «где» "
                            "про «москва»:"), reply[:80])
    expect("роли: причина называет роль",
           "(вопрос понял по ролям: «где» — про «москва»)" in reason, reason)
    reply, _reason, _confidence = roles.reply("кто столица россии", state)
    expect("роли: «кто» — сущность: значение раньше субъекта",
           "«кто столица россии» — понял как вопрос «кто» про значение "
           "«столица россии»" in reply
           and "«москва» — это — «столица россии»" in reply, reply[:150])
    # «Почему» без объяснения — честная строка вместо выдумки.
    reply, _reason, _confidence = roles.reply("почему москва", state)
    expect("роли: «почему» без цепочки — честное признание",
           "Объяснить пока не могу" in reply, reply)
    # «Почему» с цепочкой — цепочка показана, признания нет.
    chained = AppState(ram=True)
    chained.memory.set_fact("москва", "столица россии")
    chained.memory.set_fact("столица", "главный город")
    reply, _reason, _confidence = roles.reply("почему москва", chained)
    expect("роли: «почему» с цепочкой — объяснение показано",
           "Ещё по цепочке: столица = главный город." in reply
           and "Объяснить пока не могу" not in reply, reply[:200])
    # Регресс: без рольных слов пометка прежняя (этап 63 — жив).
    reply, _reason, _confidence = roles.reply("москва это что", state)
    expect("роли: без сигналов пометка прежняя",
           reply.startswith("«москва это что» — понял как вопрос "
                            "про «москва»:"), reply[:80])


def check_roles_honesty() -> None:
    """Честность: спорящие сигналы не угадываются, роли не выдумывают."""
    from agi.core import roles, mind
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "москва", "столица россии")
    expect("честность: «кто где москва» — спор сигналов, не понял",
           roles.reply("кто где москва", state) is None, "")
    # Повтор вопроса с формой сущности — тоже не выдумывает.
    expect("честность: «где кто москва» — тот же спор",
           roles.reply("где кто москва", state) is None, "")
    # Через мышление фраза честно уходит прежним путям (не молчит
    # о факте — но и не выдаёт спор сигналов за понимание).
    reply, reason, _confidence = mind.think_with_source(
        "кто где москва", state)
    expect("честность: мышление не называет роль в споре",
           "понял как вопрос" not in reply, reply[:120])


def check_commands_give_questions() -> None:
    """Команды не съедают вопросы: «кто …», «почему …», «чему …» идут мышлению (этап 65).

    Стражи команд: «кто», «почему» и «чему» перехватывали любой вопрос
    с тем же первым словом («кто столица россии» получал рассказ
    о себе) — вопрос не доходил до мышления. Теперь команда отвечает
    только на канонический вызов, а вопрос уходит мышлению.
    """
    from agi.console import commands
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "москва", "столица россии")
    expect("команды: «кто столица россии» — не команда, мышление",
           commands.try_handle("кто столица россии", state) is None, "")
    expect("команды: «почему москва» — не команда, мышление",
           commands.try_handle("почему москва", state) is None, "")
    expect("команды: «чему равно два» — не команда, мышление",
           commands.try_handle("чему равно два", state) is None, "")
    # Канонические вызовы команд живы.
    expect("команды: «кто ты» — по-прежнему рассказ о себе",
           "Я — Агни" in commands.try_handle("кто ты", state),
           str(commands.try_handle("кто ты", state))[:80])
    expect("команды: голое «кто» — по-прежнему рассказ о себе",
           "Я — Агни" in commands.try_handle("кто", state), "")
    expect("команды: голое «почему» — объясняет последний ответ",
           "ещё не было моих ответов" in commands.try_handle("почему", state),
           str(commands.try_handle("почему", state))[:80])
    expect("команды: «чему научиться» — по-прежнему зоны",
           "Слепых зон" in commands.try_handle("чему научиться", state), "")
    # Через мышление вопрос доходит до ролей (живой путь консоли).
    from agi.core import mind
    reply, reason, _confidence = mind.think_with_source(
        "кто столица россии", state)
    expect("команды: вопрос доходит до ролей и отвечает фактом",
           "«кто» — про значение" in reason
           and "«москва» — это — «столица россии»" in reply, reply[:120])


def check_ladder_scenario() -> None:
    """Сценарий R4 полной формулировки: перефразировки + роли + синоним."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.synonyms.add("сити", "москва")
    # Перефразировки без общих корней с «что такое» + роли + формы
    # куска + синоним-перефразировка слова субъекта: все дают факт.
    phrases = (
        "москва это что",
        "опиши москву",
        "москву мне покажи",
        "назови столицу россии",
        "кто столица россии",
        "где москва",
        "почему москва",
        "опиши сити",
    )
    for phrase in phrases:
        reply, reason, _confidence = mind.think_with_source(phrase, state)
        expect("сценарий: «{}» получает факт".format(phrase),
               "москва = столица россии" in reply
               and "вопрос понял по ролям" in reason,
               reply[:100] + " / " + reason[:100])
    # Многословный субъект в других формах — тот же сценарий.
    spans = AppState(ram=True)
    spans.memory.set_fact("столица франции", "париж")
    for phrase in ("опиши столицы франции", "назови столицы франции"):
        reply, reason, _confidence = mind.think_with_source(phrase, spans)
        expect("сценарий: «{}» — форма куска получает факт".format(phrase),
               "столица франции = париж" in reply
               and "вопрос понял по ролям" in reason,
               reply[:100] + " / " + reason[:100])


def check_speed() -> None:
    """Скорость: сотни фактов — вопросы с формами куска мгновенны."""
    from agi.core import roles
    from agi.core.state import AppState

    state = AppState(ram=True)
    for number in range(100):
        state.memory.set_fact("столица франции {}".format(number),
                              "город {}".format(number))
    started = time.monotonic()
    for number in range(20):
        roles.reply("опиши столицы франции {}".format(number), state)
    elapsed = time.monotonic() - started
    expect("скорость: 20 вопросов с формой куска по 100 фактам — "
           "быстрее 0.5 с", elapsed < 0.5, "{:.3f} с".format(elapsed))


def check_e2e() -> None:
    """Сквозная проверка (этап 65): формы куска и роли живым запуском."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage65_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни столица франции = париж\n"
            "опиши столицы франции\n"
            "запомни москва это столица россии\n"
            "где москва\n"
            "почему\n"
            "кто столица россии\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: форма куска отвечает вживую",
               "похоже на формы слов «столица франции»" in live.stdout
               and "столица франции = париж" in live.stdout,
               live.stdout[-800:])
        expect("сквозная: роль «где» названа вживую",
               "понял как вопрос «где» про «москва»" in live.stdout,
               live.stdout[-800:])
        expect("сквозная: роль «кто» называет ключ вживую",
               "понял как вопрос «кто» про значение" in live.stdout
               and "«москва» — это — «столица россии»" in live.stdout,
               live.stdout[-800:])
        expect("сквозная: «почему» объясняет понимание ролей",
               "«где» — про «москва»" in live.stdout, live.stdout[-800:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 65 — одной строкой для tools/selfcheck.py."""
    check_subjectforms_brick()
    check_understand_span_form()
    check_span_reply()
    check_roles_brick()
    check_roles_reply()
    check_roles_honesty()
    check_commands_give_questions()
    check_ladder_scenario()
    check_speed()
    check_e2e()
