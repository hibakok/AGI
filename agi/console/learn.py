"""Команды самообучения (этап 11): «чему научиться» и закрытие зон.

Кирпичики для core/gaps.py, живущие в реестре команд (console/
commands.py): показать слепые зоны, подсказать, как их закрыть,
и помочь закрыть сразу (чему научиться 2 = ответ). Так самообучение
не требует от пользователя знания внутренностей: он просто спросит
«чему научиться» — и Агни сам покажет свои слепые зоны с подсказкой
формата. Эти функции — часть консоли (ветвь interface), данные зон —
в ядре (core/gaps.py), а поиск похожих зон — в core/gapgroups.py
(этап 12: частотный анализ, подсказка «одним правилом — несколько зон»).
"""
from __future__ import annotations

from typing import List, Tuple

from ..core import gapgroups, mind
from ..core.state import AppState

# Сколько зон показывать в «чему научиться»: длинные списки утомляют.
TOP_LIMIT = 10


def _times_word(count: int) -> str:
    """Слово «раз» в нужной форме: 1 раз, 2 раза, 5 раз, 21 раз.

    Кирпичик русской грамматики (как paths_word в core/facts.py):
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


def zones_word(state: AppState, word: str) -> str:
    """Зоны, содержащие слово: «сколько стоит кофе» найдёт слово «кофе».

    Кирпичик этапа 12: подсказка правила в «чему научиться» называет
    слово, а пользователь может захотеть увидеть все зоны со словом.
    Пустая строка — слова нет ни в одной зоне.
    """
    wanted = word.strip().lower()
    if not wanted:
        return ""
    lines: List[str] = []
    for phrase, _count in state.gaps.items():
        if wanted in phrase.split():
            lines.append("— " + phrase)
    return "\n".join(lines)


def _zones_count_word(count: int) -> str:
    """Слово «зона» в нужной форме после числа: 1 зона, 2 зоны, 5 зон.

    Кирпичик русской грамматики (как _times_word рядом).
    """
    if count % 100 in (11, 12, 13, 14):
        return "зон"
    if count % 10 == 1:
        return "зона"
    if 2 <= count % 10 <= 4:
        return "зоны"
    return "зон"


def closed_zones(count: int) -> str:
    """«N слепых зон» в винительном падеже: для сообщения о закрытии.

    «когда» закрывает зоны и сообщает число: «Оно закрыло 1 слепую
    зону», «…2 слепые зоны», «…5 слепых зон» — согласование как
    у _times_word, падеж винительный (закрыло кого/что).
    """
    if count % 100 in (11, 12, 13, 14):
        return "{} слепых зон".format(count)
    if count % 10 == 1:
        return "{} слепую зону".format(count)
    if 2 <= count % 10 <= 4:
        return "{} слепые зоны".format(count)
    return "{} слепых зон".format(count)


def similar_lines(state: AppState) -> List[str]:
    """Строки похожих зон: «— кофе (2 зоны): фраза; фраза».

    Кирпичик этапа 12 (частотный анализ): зоны, объединённые общим
    словом, закрываются одним правилом — это подсказка «чему научиться».
    Порядок групп — по пользе (см. gapgroups.by_word); список пуст,
    если похожих зон нет.
    """
    lines: List[str] = []
    for word, phrases in gapgroups.by_word(state.gaps):
        lines.append("— слово «{}» ({} {}): {}".format(
            word, len(phrases), _zones_count_word(len(phrases)),
            "; ".join(phrases)))
    return lines


def gaps_report(state: AppState) -> str:
    """Текст команды «чему научиться»: карта слепых зон с подсказками."""
    if state.gaps.count() == 0:
        return ("Слепых зон нет: на всё, что мне писали, я находил ответ. "
                "Напишите что-нибудь новое — если не найду ответ, оно появится здесь.")
    lines = ["Чему мне научиться — слепые зоны ({}):".format(state.gaps.count())]
    lines += _zone_lines(state)
    similar = similar_lines(state)
    if similar:
        lines.append("")
        lines.append("Похожие зоны — могут закрыться одним правилом:")
        lines += similar
    lines.append("")
    lines.append("Как закрыть зону:")
    lines.append("— «научи <фраза> = <ответ>» — ответ фразой (урок)")
    lines.append("— «запомни <фраза> = <значение>» — сохранить как факт")
    lines.append("— «когда <слова> = <ответ>» — правило по словам")
    lines.append("      (закрывает сразу все зоны, где есть эти слова)")
    return "\n".join(lines)


def close_answered(state: AppState) -> int:
    """Закрывает слепые зоны, которые теперь отвечаются: сколько закрыто.

    Кирпичик этапа 13 docs/ROADMAP.md (знание закрывает зоны): новое
    знание — факт («запомни») или пара синонимов («синоним») — может
    закрыть фразы, которые раньше были слепыми зонами. Правило закрытия
    одно на все источники: фраза закрыта, если у мышления есть теперь
    полный ответ (mind.answered — то же правило, что у самих зон).
    Команда честно сообщит число (closed_zones рядом).
    """
    return state.gaps.resolve_if(lambda phrase: mind.answered(phrase, state))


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
