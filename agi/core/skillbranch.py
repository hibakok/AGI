# -*- coding: utf-8 -*-
"""Обёртки ветвей реестра: функции-ветви мышления (гигиена этапа 379 —
потолок 500 строк skillreg.py; прецедент — opinionhear из opinion.py
этапа 218: «файл растёт — делим»).

До этапа функции жили в skillreg.py между шапкой реестра и списком
BRANCHES; перенос ДОСЛОВНЫЙ (снят один отступ-контекст, изменён
импорт): ни один текст ответа, ни одно условие не менялись. Каждая
функция честно молчит (None), когда её материала во фразе нет —
реестр (skillreg.BRANCHES) перебирает до первой ответившей.

Кирпичики модуля (по методике: вход, выход, функция): все ветви
принимают (фраза, состояние) и возвращают (ответ, причина,
уверенность, вид) или None — контракт реестра (skillreg.Branch).

Реэкспорт: skillreg зовёт эти функции по прежним именам
(_rule_branch, _fact_branch, ...) — карточки карты кода и проверки
этапов продолжают работать без правки (правило «одно изменение —
минимум мест правки»).
"""
from __future__ import annotations

from typing import Optional, Tuple

from . import (analogy, associations, chainthink, countlearn, disputesolve,
               embedspeak, explainreply, factanswer, facts, freethink,
               gapthink, lessonreply, neurovoice, numbers, opinionbranch,
               perceive, proofthink, recap, recurspeak, reflexes, relforms,
               relthink,
               reversemind, roles, sandbox, selfask, stated, streammind, synapply,
               synthesis, tailask, text, triples, wordsummary, whythink)

# Псевдонимы этапов 1–246 (та же последовательность кодом).
_lesson = lessonreply.lesson_reply
_form_lesson = lessonreply.form_reply


def _rule_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Точное правило пользователя: «когда X -> Y» (этап 8+37)."""
    rule = state.scripts.lookup(phrase)
    if rule is None:
        return None
    reply, condition, forms = rule
    reason = "ваше правило «когда {}»".format(condition)
    confidence = "уверен"
    if forms:
        # Формы слов в правиле (этап 37): совпадение по форме — догадка
        # о словах, честная причина и уверенность не выше «скорее уверен».
        reason += " (по форме слова: {})".format(
            ", ".join("«{}» похожа на «{}»".format(one, word)
                      for one, word in forms))
        confidence = "скорее уверен"
    return reply, reason, confidence, "правило"


def _summary_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Сводка о слове: «что ты знаешь про X» (этап 15)."""
    found = wordsummary.summary(phrase, state)
    if found is None:
        return None
    reply, reason, confidence = found
    return reply, reason, confidence, "сводка"


def _recap_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Память разговора: «о чём мы говорили» (этапы 17–18)."""
    found = recap.recap(phrase, state)
    if found is None:
        return None
    reply, reason, confidence = found
    return reply, reason, confidence, "журнал"


def _fact_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Прямой факт с цепочками; перед ним — тихий вывод аналогии (этапы 10+49)."""
    analogy.commit_phrase(phrase, state.memory,
                          exclude=state.counterexamples.words(),
                          rejected=state.counterexamples.feature_count,
                          bio=state.bio, embed=state.embed)
    return factanswer.reply(phrase, state)


def _relforms_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Вопрос по выученной связи: «где находится париж» (этап 177+207)."""
    related = relforms.question_reply(phrase, state)
    if related is None:
        return None
    return related[0], related[1], related[2], "факт"


def _tail_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Хвостовой вопрос: «акула дышит чем» (этап 236, ревизия 40)."""
    tail = tailask.tail_question(phrase, state)
    if tail is None:
        return None
    return tail[0], tail[1], tail[2], "факт"


def _thinkloop_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Петля мысли: «кот или акула дышит жабрами» — проверка обеих
    гипотез чтением знания (этап 459; АКТ 1 критического анализа
    сессии 252: первый кирпень итеративного мышления — рабочая
    память кандидатов + READ-ONLY шаг проверки)."""
    from . import thinkloop  # лениво: новая ветвь — свой модуль

    found = thinkloop.reply(phrase, state)
    if found is None:
        return None
    return found[0], found[1], found[2], found[3]


def _counted_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Вычисление количества: «сколько будет 2+2» (этапы 56+61+122+248)."""
    counted = numbers.reply(phrase)
    if counted is None:
        return None
    return counted[0], counted[1], counted[2], "факт"


def _sandbox_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Способность из песочницы по чертежу (этап 123, R18 — шаг 2)."""
    crafted = sandbox.reply(phrase, state)
    if crafted is None:
        return None
    return crafted[0], crafted[1], crafted[2], "кирпичик"


def _synthesis_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Синтез программы из примеров (этап 156, разрыв 4)."""
    synthesized = synthesis.reply(phrase, state)
    if synthesized is None:
        return None
    return synthesized[0], synthesized[1], synthesized[2], "кирпичик"


def _countlearn_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Знание рождает способность: «посчитай гласные» (этап 130, R18 — шаг 9)."""
    learned = countlearn.reply(phrase, state)
    if learned is None:
        return None
    return learned[0], learned[1], learned[2], "кирпичик"


def _form_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Факт по форме слова: «что такое столицу» (этап 36, шаг 1)."""
    by_form = facts.form_lookup(phrase, state)
    if by_form is None:
        return None
    reply, reason, confidence = facts.form_reply(*by_form, state)
    return reply, reason, confidence, "факт"


def _form_phrase_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Факт по форме слов: «что такое столице франции» (этап 42, шаг 6)."""
    by_forms = facts.form_phrase_lookup(phrase, state)
    if by_forms is None:
        return None
    reply, reason, confidence = facts.form_phrase_reply(*by_forms, state)
    return reply, reason, confidence, "факт"


def _synonym_form_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Синоним по форме слова (этап 39, шаг 4)."""
    by_synonym_form = facts.synonym_form_lookup(phrase, state)
    if by_synonym_form is None:
        return None
    reply, reason, confidence = facts.synonym_form_reply(*by_synonym_form, state)
    return reply, reason, confidence, "факт"


def _why_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Причина: «почему X это Y» (этапы 166–167, 199; 253 — причина из опыта)."""
    # Этап 253 (ревизия 53, живая проба ДО кода — tools/
    # probe253_before.py): причина из ОПЫТА главнее факта-как-причины:
    # «почему X R Y» сначала ищет записанную причину («камень падает
    # потому что земля тянет камень» — causelisten.cause_reply),
    # потом — прежний путь whythink (факт, граф, «не знаю»).
    # Причины нет — ветвь whythink та же: одна валюта честности.
    from . import causelisten  # лениво: без цикла импортов

    cause = causelisten.cause_reply(phrase, state)
    if cause is not None:
        return cause[0], cause[1], cause[2], "факт"
    why = whythink.reply(state.memory, phrase, state)
    if why is None:
        return None
    return why[0], why[1], why[2], "факт"


def _proof_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Доказательство: «докажи что X это Y» (этап 167)."""
    proof = proofthink.reply(state.memory, phrase, state)
    if proof is None:
        return None
    return proof[0], proof[1], proof[2], "факт"


def _why_free_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Свободное «почему» без связки (этап 169)."""
    free = freethink.why_free(phrase, state)
    if free is None:
        return None
    return free[0], free[1], free[2], "факт"


def _proof_free_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Свободное «докажи» без связки (этап 169)."""
    free = freethink.proof_free(phrase, state)
    if free is None:
        return None
    return free[0], free[1], free[2], "факт"


def _roles_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Вопрос по ролям: смысл без ключевых слов (этапы 63–65, R4)."""
    by_roles = roles.reply(phrase, state)
    if by_roles is None:
        return None
    return by_roles[0], by_roles[1], by_roles[2], "факт"


def _explain_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Объяснение программой над знанием: «объясни X» (этап 369).

    ЭТАП 369 (задача «новый род — программы над знанием», шаг 5 —
    монтаж; живая проба ДО кода — tools/probe369_before.py): ветвь
    стоит РЕЖЕ «вопрос по ролям» — «объясни X» — вопрос её головного
    глагола, и рождённая программой ответ главнее генерического
    класса ролей; программы нет — ветвь молчит, роли отвечают,
    как всегда. Состав мышления — данные: ветвь в реестре, не
    в мышлении (прецедент этапа 247).
    """
    explained = explainreply.reply(phrase, state)
    if explained is None:
        return None
    return explained[0], explained[1], explained[2], "факт"


def _similar_lesson_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Урок с опечаткой: 1–2 правки Левенштейна (этап 11)."""
    similar = state.lessons.lookup_similar(phrase)
    if similar is None:
        return None
    return _lesson(*similar)


def _lesson_form_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Урок по форме слов (этап 40, шаг 5)."""
    lesson_form = state.lessons.lookup_form(phrase)
    if lesson_form is None:
        return None
    return _form_lesson(*lesson_form)


def _inherit_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Наследование по структуре списка (этап 54, R2 — шаг 2)."""
    inheritance = triples.inherit_reply(
        state.memory, facts.strip_question(text.normalize(phrase)))
    if inheritance is None:
        return None
    return inheritance[0], inheritance[1], inheritance[2], "факт"


def _derive_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Вывод из 2 фактов: «X это M» + «M это Y» (этап 55, R3 — шаг 1)."""
    derived = triples.derive_reply(state.memory, phrase)
    if derived is None:
        return None
    return derived[0], derived[1], derived[2], "факт"


def _chain_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Цепной вывод по графу знания (этап 161, разрыв 6)."""
    chained = chainthink.reply(state.memory, phrase, state)
    if chained is None:
        return None
    return chained[0], chained[1], chained[2], "факт"


def _reverse_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Обратная цепочка: «что это X» (этап 33)."""
    backwards = reversemind.reverse_reply(state.memory, phrase)
    if backwards is None:
        return None
    return backwards[0], backwards[1], backwards[2], "факт"


def _gap_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Мост-незнание: «каких фактов не хватает» (этап 168)."""
    gap = gapthink.reply(phrase, state)
    if gap is None:
        return None
    return gap[0], gap[1], gap[2], "факт"


def _story_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ветвь рассказа: «расскажи историю про X» — порождение
    связной речи из услышанных событий героя (ЭТАП 450, фронт
    «порождение длинной речи»; живая проба ДО кода — tools/
    probe450_before.py).

    До этапа все ветви отвечали ОДНОЙ строкой, и просьба истории
    получала МЕТА-РАЗБОР («Про «мару» я знаю…: мару это
    девочка = девочка…») — разговор о своих знаниях вместо
    повествования. Ветвь собирает рассказ из УСЛЫШАННОГО
    (эпизоды этапа 450, действия 353, кандидаты связей, тройки) —
    прямые цитаты, ничего не выдумывается (тот же закон, что
    пересказ журнала recap). Гейты: герой знакомо вратами знания
    (wordknown — как маршрут этапа 295), событий 2+ (одно —
    факт, не история), молчание — прежние дороги живут.
    Ветвь стоит ПОСЛЕ моста-незнания: рассказ — не guess (весь
    из прямых цитат), но и не точное знание (порядок событий —
    порядок знания, не хронология: честная пометка в ответе).
    """
    from . import storytell  # лениво: ветвь этапа 450

    story = storytell.reply(phrase, state)
    if story is None:
        return None
    return story


def _relthink_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Цепной вывод по связям-глаголам (этап 178, шаг 7)."""
    chained_relation = relthink.reply(phrase, state)
    if chained_relation is None:
        return None
    return (chained_relation[0], chained_relation[1],
            chained_relation[2], "факт")


def _dispute_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Разрешение спора речью (этап 210, ревизия 19)."""
    solved = disputesolve.reply(phrase, state)
    if solved is None:
        return None
    return solved[0], solved[1], solved[2], "факт"


def _stated_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Выслушивание определений: «X это Y» (этап 57, R5)."""
    heard = stated.reply(phrase, state)
    if heard is None:
        return None
    return heard[0], heard[1], heard[2], "факт"


def _opinion_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ветвь мнений: услышать «кофе вкусный» / вопрос «что ты
    думаешь про кофе» (этап 379 — вынос из выслушивания и сводки,
    прецедент statetalk/relationlisten)."""
    found = opinionbranch.reply(phrase, state)
    if found is None:
        return None
    return found


def _perceive_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Группа восприятия и действия: картинки, звук, видео, игра, не-умение."""
    return perceive.reply(phrase, state)


def _synapply_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Свободное применение способности (этап 176)."""
    applied = synapply.reply(phrase, state)
    if applied is None:
        return None
    return applied[0], applied[1], applied[2], "кирпичик"


def _selfteach_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Самоучитель: выбор по классу из знания + пара в корм (этап 463).

    Фронт «единая петля роста», шаг 6 части 15 планов: врождённое
    знание учит орган роста без человека. Стоит сразу ПОСЛЕ
    применения способности: смонтированная тема
    (выучена кузницей) отвечает дверью применения РАНЬШЕ учителя —
    ученик вырос, учитель молчит (theme честно не разбирает
    смонтированные темы).
    """
    from . import forge_selfteach  # лениво: модуль молодой ветви

    taught = forge_selfteach.reply(phrase, state)
    if taught is None:
        return None
    return taught


def _reverse_lookup_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Обратный поиск значения + гипотеза аналогии (этапы 33–34)."""
    reverse = facts.reverse_lookup(phrase, state)
    if reverse is None:
        return None
    reply, reason, confidence = facts.reverse_reply(*reverse)
    reply, reason = analogy.enrich(state.memory, reply, reason, reverse[0])
    return reply, reason, confidence, "факт"


def _reflex_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Врождённые рефлексы: «привет», «пока» (этап 3)."""
    words = set(text.normalize(phrase).split())
    for reflex in reflexes.REFLEXES:
        if reflexes._matches(reflex, words):
            return (reflex.respond(phrase),
                    "врождённый рефлекс «{}»".format(reflex.name),
                    "скорее уверен", "рефлекс")
    return None


def _classguess_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Вывод по классу: гипотеза о новом слове по соседям нити (этап 443)."""
    from . import classguess  # лениво: ветвь этапа 443

    found = classguess.reply(phrase, state)
    if found is None:
        return None
    return found


def _spoken_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Порождение из нейро-основы: догадка словами опыта (этап 190)."""
    spoken = embedspeak.reply(phrase, state)
    if spoken is None:
        return None
    return spoken[0], spoken[1], spoken[2], "нейро-генерация"


def _symbolic_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Порождение символами: связка слов из распределения опыта (этап 355).

    Фронт «символьная модель без голоса» (ревизия 149 разбора):
    символьная модель (этап 302) училась каждым живым оборотом,
    но ни одна ветвь мышления её не спрашивала. Ветвь — ПОСЛЕ
    словесного порождения: где догадка целыми словами молчит,
    звучит связка, порождённая символами (neurovoice.reply);
    ворота и свёрка — один протокол догадок (embedspeak.guess).
    """
    spoken = neurovoice.reply(phrase, state)
    if spoken is None:
        return None
    return spoken[0], spoken[1], spoken[2], "нейро-генерация"


def _recurrent_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Порождение из состояния: связка слов рекуррентного субстрата
    (ЭТАП 395 — шаг 7 задачи «рекуррентный субстрат», монтаж
    порождения из состояния; живая проба ДО кода — tools/
    probe395_before.py, сцены А–Г).

    Фронт планов части 11 (столп «Самоулучшение структуры»):
    субстрат (этапы 387–393) предсказывал хвостовую правду
    с первой встречи (проба 394), но ни одна ветвь мышления
    его не спрашивала — вопрос «акула дышит чем» получал тишину
    запасного ответа ПРИ ЖИВОМ foresee ['жабрами'] (рана «измеритель,
    не разум», повторение ревизии 5). Ветвь — ПОСЛЕ связки
    символов: иерархия дверей — иерархия встреч (слово индексов
    главнее обобщения, обобщение главнее сходимости форм,
    состояние — честнейшая: чужой субъект молчит, вердикт 394).
    Ворота и свёрка — один протокол догадок (embedspeak.guess:
    пол меры speak_floor, вопросная обвязка ASK_TAIL, эхо —
    recurspeak.speak).
    """
    spoken = recurspeak.reply(phrase, state)
    if spoken is None:
        return None
    return spoken[0], spoken[1], spoken[2], "нейро-генерация"


def _associations_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Группа смысла по опыту: поле, соседи, знакомые слова, аналогия (этапы 12–179)."""
    return associations.reply(phrase, state)


def _lesson_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Точный урок пользователя (этапы 1–2)."""
    learned = state.lessons.lookup(phrase)
    if learned is None:
        return None
    key = text.normalize(phrase)
    return _lesson(key, learned, 0)


# Реестр: порядок ветвей мышления побитово прежний (mind.py до этапа
# 247, документация — mindorder.ORDER_DOC). Запасной ответ здесь нет:
# он — отсутствие ответа, живёт в mind._single_answer после цикла.


def _stream_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ответ предсказанием единой обучаемой модели (Поток): молчит без опыта."""
    return streammind.reply(phrase, state)


def _recall_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ответ по быстрой памяти эпизодов (согласка вопроса с услышанным)."""
    return streammind.recall_reply(phrase, state)
