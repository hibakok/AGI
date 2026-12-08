# -*- coding: utf-8 -*-
"""Переэкспорты мышления: старые имена продолжают работать (гигиена этапа 157).

Гигиена лимита строк (правило методики: файл растёт — делим): этапы
155–156 добавили ветви в mind.py, и он перешагнул потолок 500 строк.
Блок переэкспортов (имена, переехавшие в свои модули на этапах 42,
55, 101, 122, но продолжающие жить как mind.<имя> для старого кода
и проверок) переезжает сюда целиком — по прецеденту переноса самих
ветвей (lessonreply этапа 55, answerwhy этапа 101). mind.py импортирует
этот модуль одной строкой; поведение то же дословно, все старые
имена работают.

Модуль — только переэкспорты: ни про консоль, ни про хранение он
не знает (как и модули, чьи имена несёт).
"""
from __future__ import annotations

from . import analogy, answerkind, answerwhy, composite, lessonreply, reflexes

# Переэкспорт (гигиена этапа 101, лимит строк): объяснение конфликтов
# («почему» называет проигравшие источники) переехало в core/answerwhy.py;
# старый код и проверки зовут mind._also_matched / mind._priority_note.
_also_matched = answerwhy.also_matched
_priority_note = answerwhy.priority_note

# Переэкспорт: рефлексы — старый код зовёт mind.REFLEXES.
Reflex = reflexes.Reflex
REFLEXES = reflexes.REFLEXES
_matches = reflexes._matches

# Переэкспорт этапа 42 (гигиена лимита строк): разбор составных вопросов
# переехал в core/composite.py, старый код и проверки зовут
# mind._split_composite — имя продолжает работать.
_split_composite = composite.split

# Переэкспорт (гигиена этапа 55, лимит строк): ответы по урокам переехали
# в core/lessonreply.py, старый код и проверки зовут mind._lesson_reply
# и mind._form_lesson_reply — имена продолжают работать (прецедент —
# _split_composite = composite.split этапа 42). Этап 122: рядом ответы
# частей составного вопроса (composite.answers_for) — mind._answers_for.
_lesson_reply = lessonreply.lesson_reply
_form_lesson_reply = lessonreply.form_reply
_answers_for = composite.answers_for

# Переэкспорт (гигиена этапа 55, лимит строк): запасной ответ и правила
# «ответил ли ответ» (вид ответа по причине) переехали в core/
# answerkind.py, старый код зовёт mind.fallback / is_fallback /
# no_answer / is_farewell — имена продолжают работать (прецедент —
# _split_composite = composite.split этапа 42).
fallback = answerkind.fallback
is_fallback = answerkind.is_fallback
no_answer = answerkind.no_answer
is_farewell = answerkind.is_farewell

# Причастный к переэкспортам импорт аналогии сохранён для целостности
# блока (mindimports — дом имён, а не логики).
_ = analogy  # noqa: F401 — аналогия живёт своим модулем
