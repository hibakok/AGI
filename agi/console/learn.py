"""Команды самообучения (этап 11): «чему научиться» и закрытие зон.

Кирпичики для core/gaps.py, живущие в реестре команд (console/
commands.py): показать слепые зоны, подсказать, как их закрыть,
и помочь закрыть сразу (чему научиться 2 = ответ). Так самообучение
не требует от пользователя знания внутренностей: он просто спросит
«чему научиться» — и Агни сам покажет свои слепые зоны с подсказкой
формата. Эти функции — часть консоли (ветвь interface), данные зон —
в ядре (core/gaps.py).
"""
from __future__ import annotations

from typing import List, Tuple

from ..core.state import AppState

# Сколько зон показывать в «чему научиться»: длинные списки утомняют.
TOP_LIMIT = 10


def _times_word(count: int) -> str:
    """Слово «раз» в нужной форме: 1 раз, 2 раза, 5 раз, 21 раз.

    Кирпичик русской грамматики (как _paths_word в core/mind.py):
    смотрим остаток всего числа, а не последнюю цифру — «11 раз»
    и «21 раз» требуют разной логики.
    """
    if count % 100 in (11, 12, 13, 14):
        return "{} раз".format(count)
    if count % 10 == 1:
        return "{} раз".format(count)
    if 2 <= count % 10 <= 4:
        return "{} раза".format(count)
    return "{} раз".format(count)


def _zone_lines(state: AppState, limit: int = TOP_LIMIT) -> List[str]:
    """Строки списка зон: «— фраза (спрашивали N раз/раза)»."""
    lines: List[str] = []
    for phrase, count in state.gaps.top(limit):
        lines.append("— {} (спрашивали {})".format(phrase, _times_word(count)))
    return lines


def gaps_report(state: AppState) -> str:
    """Текст команды «чему научиться»: карта слепых зон с подсказками."""
    if state.gaps.count() == 0:
        return ("Слепых зон нет: на всё, что мне писали, я находил ответ. "
                "Напишите что-нибудь новое — если не найду ответ, оно появится здесь.")
    lines = ["Чему мне научиться — слепые зоны ({}):".format(state.gaps.count())]
    lines += _zone_lines(state)
    lines.append("")
    lines.append("Как закрыть зону:")
    lines.append("— «научи <фраза> = <ответ>» — ответ фразой (урок)")
    lines.append("— «запомни <фраза> = <значение>» — сохранить как факт")
    lines.append("— «когда <слова> = <ответ>» — правило по словам")
    return "\n".join(lines)


def close_gap(state: AppState, phrase: str, reply: str) -> str:
    """Закрывает слепую зону уроком: «чему научиться 2 = ответ»."""
    if not state.lessons.teach(phrase, reply):
        return "Фраза и ответ не должны быть пустыми."
    state.gaps.resolve(phrase)
    return "Зона закрыта: «{}» -> «{}» — теперь эта фраза отвечает.".format(
        " ".join(phrase.split()), " ".join(reply.split())
    )


def gap_by_number(state: AppState, number: int) -> Tuple[bool, str]:
    """Зона по номеру из списка «чему научиться»: (найдена, фраза)."""
    zones = state.gaps.top(TOP_LIMIT)
    if 1 <= number <= len(zones):
        return True, zones[number - 1][0]
    return False, ""
