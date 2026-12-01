"""Команды самообучения (этап 11): «чему научиться» и закрытие зон.

Кирпичики для core/gaps.py, живущие в реестре команд (console/
commands.py): показать слепые зоны, подсказать, как их закрыть,
и помочь закрыть сразу (чему научиться 2 = ответ). Так самообучение
не требует от пользователя знания внутренностей: он просто спросит
«чему научиться» — и Агни сам покажет свои слепые зоны с подсказкой
формата. Эти функции — часть консоли (ветвь interface), данные зон —
в ядре (core/gaps.py), а поиск похожих зон — в core/gapgroups.py
(этап 12: частотный анализ, подсказка «одним правилом — несколько зон»).
Этап 13 добавил целостность: знание закрывает зоны (close_answered —
его же зовёт гигиена при старте), а «чему научиться N» раскрывает
зону с частичным знанием по её словам (gap_details).
Этап 14 сделал зоны под рукой: фильтр по слову (zones_word), готовое
правило для зоны (rule_hint_lines) и счётчик закрытого за встречу
(note_closed — общий путь прогресса у всех способов закрытия).
Этап 16 добавил обучение в момент диалога: Агни сам поднимает тему
обучения — точную подсказку по горячей зоне в ответе (repeated_hint:
фразу спрашивают повторно) и самую горячую зону при старте
(hot_zone_line — строка для баннера).
"""
from __future__ import annotations

from typing import List, Tuple

from ..core import gapgroups, mind, text, wordfacts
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


def zones_word(state: AppState, query: str) -> str:
    """Отчёт фильтра зон по словам: «чему научиться <слова>».

    Кирпичик этапа 12, подключён к команде на этапе 14 (зоны под рукой,
    docs/ROADMAP.md): когда зон накопилось много, список не нужно
    просматривать глазами — фильтр показывает только зоны, содержащие
    все слова запроса («чему научиться кофе», «чему научиться кофе
    стоит»). Отбор — кирпичик Gaps.with_words (порядок тот же, что
    в «чему научиться»; потолка TOP_LIMIT нет — фильтр уже сузил
    список). Слова не нашлись ни в одной зоне — честное сообщение
    с подсказкой вернуться к полному списку.
    """
    words = text.normalize(query).split()
    if not words:
        return gaps_report(state)
    shown = " ".join(words)
    word_form = "со словом" if len(words) == 1 else "со словами"
    found = state.gaps.with_words(words)
    if not found:
        return ("Слепых зон {} «{}» нет. Весь список — «чему научиться»."
                .format(word_form, shown))
    lines = ["Зоны {} «{}» ({} из {}):".format(
        word_form, shown, len(found), state.gaps.count())]
    lines += ["— {} (спрашивали {})".format(phrase, _times_word(count))
              for phrase, count in found]
    lines.append("")
    lines.append("Как закрыть: «научи <фраза> = <ответ>» или «когда <слова> = <ответ>»")
    lines.append("      (правило закрывает сразу все зоны, где есть эти слова)")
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
        # Все зоны закрыты — прогресс встречи всё равно виден (этап 14):
        # закрыть последнее — самый приятный момент, он не замалчивается.
        closed = state.counters.value("закрыто зон")
        if closed > 0:
            return ("Слепых зон нет — за эту встречу закрыто зон: {}. "
                    "Напишите что-нибудь новое — если не найду ответ, "
                    "оно появится здесь.".format(closed))
        return ("Слепых зон нет: на всё, что мне писали, я находил ответ. "
                "Напишите что-нибудь новое — если не найду ответ, оно появится здесь.")
    lines = ["Чему мне научиться — слепые зоны ({}):".format(state.gaps.count())]
    # Прогресс встречи (этап 14): учить приятно, когда продвижение видно.
    closed = state.counters.value("закрыто зон")
    if closed > 0:
        lines.append("За эту встречу закрыто зон: {}.".format(closed))
    lines += _zone_lines(state)
    similar = similar_lines(state)
    if similar:
        lines.append("")
        lines.append("Похожие зоны — могут закрыться одним правилом:")
        lines += similar
    # Зон много — список не просматривают глазами: подсказка фильтра
    # (этап 14, зоны под рукой).
    if state.gaps.count() > TOP_LIMIT:
        lines.append("")
        lines.append("Зон много: «чему научиться <слово>» покажет только зоны с этим словом.")
    lines.append("")
    lines.append("Как закрыть зону:")
    lines.append("— «научи <фраза> = <ответ>» — ответ фразой (урок)")
    lines.append("— «запомни <фраза> = <значение>» — сохранить как факт")
    lines.append("— «когда <слова> = <ответ>» — правило по словам")
    lines.append("      (закрывает сразу все зоны, где есть эти слова)")
    return "\n".join(lines)


def repeated_hint(phrase: str, asked: int) -> str:
    """Точная подсказка по горячей зоне: фразу спрашивают повторно.

    Кирпичик этапа 16 docs/ROADMAP.md (обучение в момент диалога).
    Счётчик зоны уже считает вопросы — Gaps.note возвращает его после
    записи (включая прошлые встречи: зоны долговременные), — а цикл
    диалога раньше это число выбрасывал. Теперь Агни сам замечает
    повтор и прямо в ответ называет фразу с числом вопросов и просит
    научить именно её. Пустая строка — фразу спрашивают впервые
    (asked < 2): точной подсказки нет, работает прежняя общая
    (repl.learn_hint — она про все зоны разом).
    """
    if asked < 2:
        return ""
    key = text.normalize(phrase)
    return ("Вы спрашиваете «{}» уже {} — научите: «научи {} = ответ» "
            "(весь список пробелов — «чему научиться»)."
            .format(key, _times_word(asked), key))


def hot_zone_line(state: AppState) -> str:
    """Строка баннера о самой горячей слепой зоне (этап 16).

    Обучение в момент диалога: если какая-то фраза спрашивалась больше
    одного раза (счётчик зоны, включая прошлые встречи), Агни сам
    поднимает её при старте — пользователю не нужно помнить
    про «чему научиться». Самая горячая зона — первая в порядке Gaps.top
    (от частых к редким). Пустая строка — горячей зоны нет: либо зон
    нет вовсе, либо каждую спрашивали по одному разу (баннер честно
    не шумит). Гигиена зон (close_answered) уже отработала к этому
    моменту — зона показывается живой.
    """
    top = state.gaps.top(1)
    if not top:
        return ""
    phrase, count = top[0]
    if count < 2:
        return ""
    return ("Меня уже спрашивали: «{}» — {}. Научите: «научи {} = ответ» "
            "(остальные пробелы — «чему научиться»)."
            .format(phrase, _times_word(count), phrase))


def note_closed(state: AppState, count: int) -> None:
    """Помнит закрытые зоны встречи: счётчик «закрыто зон» (этап 14).

    Одно место, где закрытие зоны становится видимым прогрессом:
    «чему научиться» и «дневник» показывают, сколько зон закрыла эта
    встреча. Зовётся всеми способами закрытия: уроком («научи», «чему
    научиться N = ответ» — close_zone), правилом («когда» — команды)
    и знанием («запомни», «синоним», гигиена при старте — close_
    answered). 0 — ничего не менять (без закрытых зон счётчик молчит).
    """
    if count > 0:
        state.counters.add("закрыто зон", count)


def close_zone(state: AppState, phrase: str) -> int:
    """Закрывает зону фразы уроком и помнит прогресс: сколько закрыто.

    Кирпичик этапа 14: «научи» и «чему научиться N = ответ» закрывают
    зону одним путём — и прогресс сразу виден в счётчике встречи
    (note_closed). Возвращает 1, если зона была и закрылась, иначе 0:
    команда сама решает, хвастаться ли этим в ответе.
    """
    closed = 1 if state.gaps.resolve(phrase) else 0
    note_closed(state, closed)
    return closed


def close_answered(state: AppState) -> int:
    """Закрывает слепые зоны, которые теперь отвечаются: сколько закрыто.

    Кирпичик этапа 13 docs/ROADMAP.md (знание закрывает зоны): новое
    знание — факт («запомни») или пара синонимов («синоним») — может
    закрыть фразы, которые раньше были слепыми зонами. Правило закрытия
    одно на все источники: фраза закрыта, если у мышления есть теперь
    полный ответ (mind.answered — то же правило, что у самих зон).
    Команда честно сообщит число (closed_zones рядом).

    Тот же кирпичик работает при старте программы (main.run) — гигиена
    зон: данные могли поменяться вне диалога (файлы правили вручную,
    принесли из старой версии), и зона может уже отвечаться — тогда
    она закрывается сама, а баннер сообщает число вычищенного.
    Закрытое честно считается прогрессом встречи (note_closed, этап 14).
    """
    closed = state.gaps.resolve_if(lambda phrase: mind.answered(phrase, state))
    note_closed(state, closed)
    return closed


def zone_known_lines(state: AppState, phrase: str) -> List[str]:
    """Строки частичного знания зоны: что уже известно по её словам.

    Кирпичик этапа 13 docs/ROADMAP.md: зона может частично отвечаться —
    часть её слов знакома (есть факты, может и через синоним).
    Эти строки показывают знакомые слова с их фактами и незнакомые
    слова — учить не вслепую: видно, какое слово известно, а какого
    не хватает. Пустой список — знакомых слов нет вовсе (или у них
    нет фактов): подсказывать нечего, показывается только зона.
    """
    found = wordfacts.lookup(state.memory, state.synonyms, phrase)
    if found is None:
        return []
    facts, unknown = found
    if not facts:
        return []
    lines: List[str] = []
    for key, value, via in facts:
        if via is not None:
            lines.append("— про «{}» я знаю (это синоним «{}»): {} = {}."
                         .format(via, key, key, value))
        else:
            lines.append("— про «{}» я знаю: {} = {}.".format(key, key, value))
    if unknown:
        lines.append("— а про {} — не знаю.".format(
            ", ".join("«{}»".format(word) for word in unknown)))
    return lines


def rule_hint_lines(state: AppState, phrase: str) -> List[str]:
    """Строки готового правила для зоны (этап 14): «когда слова = ответ».

    Зона под рукой: Агни сам собирает условие правила из осмысленных
    слов зоны (отбор тот же, что у групп похожих зон — wordfacts.
    _key_words: стоп-слова и короткие слова в условие не идут, «что
    такое» правилом не станет) и честно называет, сколько зон это
    правило закроет (Gaps.with_words — ровно те зоны, что закроет
    настоящее «когда»). Если слово зоны объединяет группу похожих
    (gapgroups), подсказывается и широкое правило — вся группа
    закрывается разом: смысл подсказки похожих зон раскрывается здесь
    на конкретной зоне, не дублируясь. Осмысленных слов нет — список
    пуст: условие нечему собираться.
    """
    words = wordfacts._key_words(phrase)
    if not words:
        return []
    condition = " ".join(words)
    would_close = len(state.gaps.with_words(words))
    lines = ["Готовое правило: «когда {} = ваш ответ» —".format(condition),
             "закроет все зоны с этими словами (сейчас таких: {}).".format(would_close)]
    # Широкое правило: слово зоны с самой большой группой закрывает
    # все её зоны разом (та же группа, что в подсказке похожих зон).
    groups = dict(gapgroups.by_word(state.gaps, limit=0))
    grouped = [(word, groups[word]) for word in words if word in groups]
    if grouped:
        word, phrases = max(grouped, key=lambda pair: len(pair[1]))
        lines.append("Слово «{}» объединяет {} {} — «когда {} = ваш ответ» "
                     "закроет их разом.".format(
                         word, len(phrases), _zones_count_word(len(phrases)), word))
    return lines


def gap_details(state: AppState, number: int, phrase: str) -> str:
    """Текст «чему научиться N»: зона + известное + правило + закрытие.

    Кирпичик этапа 13 + этап 14 docs/ROADMAP.md: пользователь открыл
    зону из списка — показать и фразу, и частичное знание по словам
    зоны (zone_known_lines: знакомые слова с фактами, незнакомые —
    честно), и готовое правило из её слов (rule_hint_lines, этап 14:
    видно, чем закрыть сразу несколько зон), и способ закрытия.
    Так учить не вслепую.
    """
    lines = ["Эта зона — «{}».".format(phrase)]
    known = zone_known_lines(state, phrase)
    if known:
        lines.append("Что уже известно по словам зоны:")
        lines += known
    rule = rule_hint_lines(state, phrase)
    if rule:
        lines += rule
    lines.append("Закройте её так: чему научиться {} = ваш ответ "
                 "(или «научи {} = ваш ответ»).".format(number, phrase))
    return "\n".join(lines)


def close_gap(state: AppState, phrase: str, reply: str) -> str:
    """Закрывает слепую зону уроком: «чему научиться 2 = ответ»."""
    if not state.lessons.teach(phrase, reply):
        return "Фраза и ответ не должны быть пустыми."
    close_zone(state, phrase)
    return "Зона закрыта: «{}» -> «{}» — теперь эта фраза отвечает.".format(
        " ".join(phrase.split()), " ".join(reply.split())
    )


def gap_by_number(state: AppState, number: int) -> Tuple[bool, str]:
    """Зона по номеру из списка «чему научиться»: (найдена, фраза)."""
    zones = state.gaps.top(TOP_LIMIT)
    if 1 <= number <= len(zones):
        return True, zones[number - 1][0]
    return False, ""
