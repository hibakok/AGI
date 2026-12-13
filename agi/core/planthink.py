# -*- coding: utf-8 -*-
"""План задачи: многошаговая просьба раскладывается на шаги (этап 249).

Столп «Единое ядро» (ревизия 50 «Критического разбора», блокатор 6
«НЕТ ПЛАНИРОВАНИЯ» — открыт живой пробой tools/probe247_reality.py):
«сначала посчитай 2+2, потом умножь результат на 3» получала запасной
отказ — мышление не видело в фразе ЗАДАЧУ из шагов, только одну
реплику. Цель-слова и цели-пары (этапы 98, 175) — обязательства
научиться; декомпозиции «что делать по порядку» не было ни в одной
ветви. Теперь план — первая КОМПОЗИЦИОННАЯ способность: фраза делится
на шаги словами порядка («потом», «затем», «после этого»), каждый шаг
проходит НАСТОЯЩИМ мышлением (think_with_source — весь реестр ветвей),
а результат прошлого шага подставляется в слова-ссылки следующего
(«результат» -> «4»): шаги связаны, а не просто перечислены.

Принципы честности (та же методика, что у всех ветвей):

- план строится ТОЛЬКО из слов порядка: «потом»/«затем»/«после
  этого» — сами разделители; зачин «сначала»/«сперва» — порядок,
  не содержание, срезается; меньше двух шагов — не план (None);
- каждый шаг отвечает сам: мышление шага — тот же реестр ветвей,
  никаких особых режимов; шаг без ответа честно называется
  безответным, а не выдумывается;
- ни один шаг не ответил — план молчит (None): фраза живёт обычным
  путём (составной вопрос, запасной ответ, слепая зона), ничего
  не притворяется планом;
- результат шага — цифра его вычисления («= 4»), не текст ответа:
  подстановка работает только там, где она честна (вычислила —
  могу передать число дальше);
- уверенность плана — слабейшая из шагов: план не увереннее
  своего худшего шага;
- план в плане не строится (защита _PLANNING): шаг — простая
  просьба, вложенная декомпозиция — будущий шаг столпа.

Модуль знает только фразу, состояние и мышление (mind.think_
with_source) — про консоль и файлы не знает, как ветви реестра.
Живёт ДО составного вопроса (think_with_source): задача из шагов
важнее деления по «и» — составной вопрос отвечает части НЕЗАВИСИМО,
план — ПО ПОРЯДКУ со связью шагов; «потом» в вопросе — всегда
порядок, не союз перечисления.
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from . import answerkind

# Разделители шагов: слова порядка речи. «а потом» — тот же порядок
# с союзом речи; запятые и точки вокруг слов порядка — пунктуация.
SEPARATORS = r"потом|затем|после этого"

# Зачины первого шага: порядок, не содержание — срезаются.
LEADS = ("сначала", "сперва")

# Слова-ссылки на результат прошлого шага: только «результат»
# (его падежи); «оно»/«это» слишком спорны — не подставляются.
REFERENCES = ("результат", "результату", "результатом")

# Цифра-результат шага: после «=» (вычисление) или последняя цифра
# ответа (вычисление в другом тексте).
_RESULT = re.compile(r"= (-?\d+)")
_DIGITS = re.compile(r"-?\d+")

# Защита от плана в плане: шаги исполняются мышлением, мышление
# может снова дойти до плана — вложенность молчит.
_PLANNING = False


def steps(phrase: str) -> Optional[List[str]]:
    """Делит фразу на шаги: «сначала X, потом Y» -> [X, Y] / None.

    Разделители — слова порядка (потом/затем/после этого, возможно
    с «а» и пунктуацией вокруг); зачин «сначала»/«сперва» срезается.
    Меньше двух непустых шагов — не план (None): одна просьба живёт
    обычным путём мышления.
    """
    lowered = phrase.lower().strip()
    for lead in LEADS:
        if lowered.startswith(lead + " "):
            lowered = lowered[len(lead) + 1:]
            break
    parts = re.split(
        r"[.,;]?\s*(?:а\s+)?(?:потом|затем|после\s+этого)\b[.,;]?\s*",
        lowered)
    parts = [one.strip(" .!?") for one in parts]
    parts = [one for one in parts if one]
    if len(parts) < 2:
        return None
    return parts


def _number_of(reply: str) -> Optional[str]:
    """Цифра-результат шага: после «=» или последняя цифра ответа."""
    found = _RESULT.search(reply)
    if found:
        return found.group(1)
    digits = _DIGITS.findall(reply)
    return digits[-1] if digits else None


def _substitute(step: str, value: str) -> str:
    """Заменяет слова-ссылки шага на цифру прошлого шага."""
    for word in REFERENCES:
        step = re.sub(r"\b{}\b".format(word), value, step)
    return step


def _weakest(confidences: List[str]) -> str:
    """Слабейшая уверенность шагов: план не увереннее худшего шага."""
    if "не уверен" in confidences:
        return "не уверен"
    if "скорее уверен" in confidences:
        return "скорее уверен"
    return "уверен"


def reply(phrase: str, state) -> Optional[Tuple[str, str, str]]:
    """Многошаговая просьба — план из шагов: (ответ, причина, уверенность)/None.

    Шаги исполняются настоящим мышлением по порядку; «результат»
    в шаге подставляется цифрой прошлого шага. Ответ нумерует шаги
    и называет ответы каждого; шаги без ответа честно названы
    безответными. Ни один шаг не ответил — None (фраза живёт обычным
    путём). Уверенность — слабейшая из ответивших шагов.
    """
    global _PLANNING
    parts = steps(phrase)
    if parts is None or _PLANNING:
        return None
    from . import mind  # отложенный: мышление зовёт план, план — мышление
    _PLANNING = True
    try:
        done: List[Tuple[str, str, str, str]] = []  # (шаг, ответ, причина, уверенность)
        failed: List[str] = []
        carried: Optional[str] = None  # цифра прошлого шага
        for step in parts:
            material = step if carried is None else _substitute(step, carried)
            answer, reason, confidence = mind.think_with_source(
                material, state)
            if answerkind.no_answer(reason):
                failed.append(material)
                continue
            done.append((material, answer, reason, confidence))
            carried = _number_of(answer)
    finally:
        _PLANNING = False
    if not done:
        return None
    total = len(parts)
    head = "План из {} шагов — выполнила по порядку:".format(total)
    if failed:
        head = "План из {} шагов — выполнила {} из {}:".format(
            total, len(done), total)
    lines = []
    for index, (step, answer, _, _) in enumerate(done, start=1):
        lines.append("{}) «{}» — {}".format(index, step, answer))
    for index, step in enumerate(failed, start=len(done) + 1):
        lines.append("{}) «{}» — мне пока нечего ответить.".format(
            index, step))
    reason = "план: {} шаг{}".format(
        total, "а" if total < 5 else "ов")
    if failed:
        reason += " ({} без ответа)".format(
            "1 шаг" if len(failed) == 1 else "{} шага".format(len(failed)))
    confidence = _weakest([one[3] for one in done])
    return "\n".join([head] + lines), reason, confidence
