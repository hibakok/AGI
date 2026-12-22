# -*- coding: utf-8 -*-
"""Реестр ветвей мышления: состав и порядок мышления — ДАННЫЕ (этап 247).

Столп «Единое ядро» (ревизия 50 «Критического разбора», открыт по коду
и живой пробе tools/probe247_reality.py): до этапа порядок ответа был
КОДОМ — 36 последовательных «if» в mind._single_answer, каждая
способность вписана в файл мышления вручную. Для AGI это тупик
двумя сторонами: новая способность требует правки САМОГО файла
мышления (способность = код, а не опыт), и никакой механизм не может
ни переупорядочить ветви по своей статистике, ни mounts новых ветвей
на ходу — мышление не вырастает из собственного опыта. Реестр делает
первый шаг к общему ядру: ветвь — ДАННЫЕ (имя + функция), порядок —
список; мышление (mind._single_answer) — один цикл по списку.

Что НЕ изменилось (честность этапа): порядок ветвей побитово прежний
(порядок этапов 1–246, константа-документация mindorder.ORDER_DOC),
тексты ответов и причин прежние, запасной ответ остаётся в mind.py —
реестр перечисляет СПОСОБНОСТИ, запасной — их отсутствие. Проверка
эквивалентности — живая батарея tools/stage247_check.py: набор фраз
отвечает дословно как до правки (эталон снят ДО кода пробой
tools/probe247_battery.py), плюс все 5423 проверки selfcheck.

Дальние шаги столпа (Глобальные планы, уровень 10): роутер — порядок
ветвей выбирается статистикой исходов (outcome.py уже копит промахи
по видам); монтаж — песочница встраивает НОВЫЕ ветви в реестр на ходу
(способность = данные, не правка кода); план — план think декомпозиции
видит список способностей (что я умею — одним взглядом); поглощение —
ветви учатся, а не вписываются.

Каждая функция ветви честно молчит (None), когда её материала во фразе
нет: реестр перебирает до первой ответившей. Функции не знают ни про
консоль, ни про файлы — только фраза и состояние, как ветви в mind.py
прежде. Побочный вывод analogy.commit_phrase (вписать вывод по порогу
соседей) живёт в ветви прямого факта: он срабатывает ТОЛЬКО когда
мышление дошло до этой ветви — порядок побочных эффектов побитово
прежний.
"""
from __future__ import annotations

from typing import Callable, List, Optional, Tuple

from . import (analogy, associations, chainthink, countlearn, disputesolve,
               embedspeak, explainreply, factanswer, facts, freethink,
               gapthink, lessonreply, neurovoice, numbers, perceive,
               proofthink, recap, reflexes, relforms, relthink, reversemind,
               roles, sandbox, selfask, stated, synapply, synthesis, tailask,
               text, triples, wordsummary, whythink)

# Одна ветвь реестра: (имя, функция). Функция: (фраза, состояние) ->
# (ответ, причина, уверенность, вид) или None (молчание). Имя — для
# планов, роутера и «что я умею» (один взгляд на способности); вид
# ответа остаётся в четвёртой позиции кортежа (старые потребители).
Branch = Tuple[str, Callable]

# Имена в порядке мышления. Документация порядка (этапы 1–246) —
# mindorder.ORDER_DOC; список ниже — та же последовательность кодом.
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


def _perceive_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Группа восприятия и действия: картинки, звук, видео, игра, не-умение."""
    return perceive.reply(phrase, state)


def _synapply_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Свободное применение способности (этап 176)."""
    applied = synapply.reply(phrase, state)
    if applied is None:
        return None
    return applied[0], applied[1], applied[2], "кирпичик"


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
BRANCHES: List[Branch] = [
    ("урок", _lesson_branch),
    ("правило", _rule_branch),
    ("вопрос о себе", lambda phrase, state: selfask.reply(phrase, state)),
    ("сводка о слове", _summary_branch),
    ("память разговора", _recap_branch),
    ("прямой факт", _fact_branch),
    ("вопрос по связи", _relforms_branch),
    ("хвостовой вопрос", _tail_branch),
    ("вычисление", _counted_branch),
    ("синтез", _synthesis_branch),
    ("песочница", _sandbox_branch),
    ("предмет из знания", _countlearn_branch),
    ("факт по форме слова", _form_branch),
    ("факт по форме слов", _form_phrase_branch),
    ("синоним по форме", _synonym_form_branch),
    ("причина", _why_branch),
    ("доказательство", _proof_branch),
    ("свободное почему", _why_free_branch),
    ("свободное докажи", _proof_free_branch),
    ("объяснение", _explain_branch),
    ("вопрос по ролям", _roles_branch),
    ("похожий урок", _similar_lesson_branch),
    ("урок по форме", _lesson_form_branch),
    ("наследование", _inherit_branch),
    ("вывод из 2 фактов", _derive_branch),
    ("цепной вывод", _chain_branch),
    ("обратная цепочка", _reverse_branch),
    ("мост-незнание", _gap_branch),
    ("вывод по связи", _relthink_branch),
    ("спор", _dispute_branch),
    ("выслушивание", _stated_branch),
    ("восприятие", _perceive_branch),
    ("применение способности", _synapply_branch),
    ("обратный факт", _reverse_lookup_branch),
    ("рефлексы", _reflex_branch),
    ("смысл по опыту", _associations_branch),
    ("порождение", _spoken_branch),
    ("порождение символами", _symbolic_branch),
]


def names() -> List[str]:
    """Имена ветвей в порядке мышления (для планов и «что я умею»).

    Этап 255 (столп «Единое ядро», шаг 5 — МОНТАЖ ВЕТВЕЙ): состав
    мышления растёт из опыта — имена врождённого реестра + имена
    принятых способностей песочницы (монтаж agi/core/mount.py,
    лениво: пустая песочница — список побитово врождённый).
    """
    from . import mount  # лениво: монтаж — опыт, не код реестра

    return mount.names(None)


def names_innate() -> List[str]:
    """Имена ВОЖДЁННЫХ ветвей (без опыта — для монтажа и проверок).

    Этап 255: монтаж зовёт имена без песочницы (state=None) — тот же
    список, что прежде (врождённый реестр); публичное имя оставлено
    проверкам эквивалентности (порядок этапов 1–246 не тронут).
    """
    return [name for name, _ in BRANCHES]


def answer(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Первая ответившая ветвь реестра: (ответ, причина, уверенность, вид).

    Молчание всех ветвей — None: запасной ответ и его вид — дело
    мышления (mind._single_answer), не реестра способностей.

    Этап 254 (столп «Единое ядро», шаг 4 — РОУТЕР ПО ИСХОДАМ; живая
    проба ДО кода — tools/probe254_before.py): порядок перебора —
    не константа реестра, а роутер (agi/core/router.py) — ярусы
    честности вечны (точное главнее угаданного), ВНУТРИ яруса
    порядок растёт из методстата: вид с большей долей уверенных
    ответов выше, остывший вид (поправки систематические) — вниз.
    Методстата нет (свежая память) — порядок побитово врождённый
    (первый оборот: роутер нейтрален, ветви на местах этапов 1–246).

    Этап 255 (шаг 5 — МОНТАЖ ВЕТВЕЙ ИЗ ОПЫТА): перебор — состав
    мышления (mount.answer): врождённые ветви порядком роутера,
    за ними — ветви принятых способностей (новая способность
    начинается с низу состава; ярусы поднимут её опытом).
    """
    from . import mount  # лениво: реестр — данные монтажа, не импорт

    return mount.answer(phrase, state)
