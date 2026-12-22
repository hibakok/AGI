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
               gapthink, lessonreply, neurovoice, numbers, opinionbranch,
               perceive, proofthink, recap, reflexes, relforms, relthink,
               reversemind, roles, sandbox, selfask, stated, synapply,
               synthesis, tailask, text, triples, wordsummary, whythink)

# Одна ветвь реестра: (имя, функция). Функция: (фраза, состояние) ->
# (ответ, причина, уверенность, вид) или None (молчание). Имя — для
# планов, роутера и «что я умею» (один взгляд на способности); вид
# ответа остаётся в четвёртой позиции кортежа (старые потребители).
Branch = Tuple[str, Callable]

# Имена в порядке мышления. Документация порядка (этапы 1–246) —
# mindorder.ORDER_DOC; список ниже — та же последовательность кодом.
_lesson = lessonreply.lesson_reply
_form_lesson = lessonreply.form_reply



from .skillbranch import (  # гигиена этапа 379: обёртки — свой модуль
    _associations_branch, _chain_branch, _counted_branch,
    _countlearn_branch, _derive_branch, _dispute_branch, _explain_branch,
    _fact_branch, _form_branch, _form_phrase_branch, _gap_branch,
    _inherit_branch, _lesson_branch, _lesson_form_branch, _opinion_branch,
    _perceive_branch,
    _proof_branch, _proof_free_branch, _recap_branch,
    _recurrent_branch, _reflex_branch,
    _relforms_branch, _relthink_branch, _reverse_branch,
    _reverse_lookup_branch, _roles_branch, _rule_branch, _sandbox_branch,
    _similar_lesson_branch, _spoken_branch, _stated_branch, _summary_branch,
    _symbolic_branch, _synapply_branch, _synonym_form_branch,
    _synthesis_branch, _tail_branch, _why_branch, _why_free_branch,
)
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
    # ЭТАП 379 (фронт (5) планов части 11 — «СВОЯ ВЕТВЬ МНЕНИЙ»):
    # своя ветвь мнений ПЕРЕД выслушиванием — мнение не тройка
    # и не связь, и в порядке дорог выслушивания оно шло ПОСЛЕ
    # причин и урока зоны (этапы 253/238), но ДО смысла ролей
    # и связей: ветвь встаёт на то же место порядка мышления.
    ("мнение", _opinion_branch),
    ("выслушивание", _stated_branch),
    ("восприятие", _perceive_branch),
    ("применение способности", _synapply_branch),
    ("обратный факт", _reverse_lookup_branch),
    ("рефлексы", _reflex_branch),
    ("смысл по опыту", _associations_branch),
    ("порождение", _spoken_branch),
    ("порождение символами", _symbolic_branch),
    # ЭТАП 395 (шаг 7 задачи «рекуррентный субстрат»): третья
    # дверь порождения — связка слов ИЗ СОСТОЯНИЯ рекуррентного
    # субстрата (правда хвоста с первой встречи — за обеими
    # прежними дверьми: иерархия встреч).
    ("порождение из состояния", _recurrent_branch),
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
