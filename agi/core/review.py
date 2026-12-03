# -*- coding: utf-8 -*-
"""Пересмотр фактов: показ кандидата и собственного вывода (гигиена этапа 55).

Вынесено из core/analogy.py по лимиту строк (562 -> в пределах 500;
прецеденты — core/facts.py, core/composite.py, core/lessonreply.py,
core/answerkind.py): аналогия НАХОДИТ закономерность (hypothesis,
candidate, commit), а ЗДЕСЬ живёт её ПОКАЗ — строки для баннера,
карты пробелов и тихого пересмотра, плюс сам пересмотр (reconsider):
найти кандидата → запомнить показанное слово (анти-повтор) →
при достаточной доказательности вписать вывод САМ → собрать строку.

Единый кирпичик всех мест показа (этап 49 — reconsider): баннер
при старте (main.run), карта «чему научиться» (learn.insight_line),
тихий пересмотр на прощании и в середине встречи (repl.quiet_
insight). Обратная зависимость честная: пересмотр зовёт поиск
аналогии (candidate, commit) параметрами — сам модуль аналогии
про показ не знает, показ — не его ветвь.

Правила честности (наследие этапов 41–49):

- кандидат — не знание: строка зовёт научить («запомни …»),
  а не подменяет факт; научили — кандидат исчезает сам;
- вписанный вывод честно помечен «это вывод, не факт» и приглашением
  поправить («неправда» откатит, этап 50);
- показанное слово запоминается (Insights.note): один кандидат
  не звучит дважды ни в одном месте показа (анти-повтор, этап 43);
- закономерностей нет — пустая строка: показ честно молчит.

Модуль знает аналогию (анализ), факт-виды (factkind) и состояние
показа (state.insights, state.counterexamples) — и ни про консоль,
ни про хранение.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import analogy, factkind
from .memory import Memory


def candidate_text(
        found: Optional[Tuple[str, str, List[str], str, str]]) -> str:
    """Строка о найденном кандидате: «» — кандидата нет (этап 43).

    Кирпичик разбора: analogy.candidate находит закономерность,
    candidate_text собирает её строкой — так вызывающий одним взглядом
    и показывает строку, и запоминает слово кандидата (анти-повтор,
    этап 43), не вычисляя кандидата дважды. None — пустая строка
    (показ не шумит). Текст тот же, что был у candidate_line этапа 41.
    """
    if found is None:
        return ""
    word, feature, peers, list_key, list_value = found
    peers_text = " и ".join("«{}»".format(peer) for peer in peers)
    return ("Я заметил закономерность: слова {} из вашего факта «{} = {}» "
            "— с признаком «{}», а «{}» стоит с ними в одном списке. "
            "Возможно, и оно такое? Если верно — научите: "
            "«запомни {} = {} …»."
            .format(peers_text, list_key, list_value, feature, word,
                    word, feature))


def candidate_line(memory: Memory, skip: Optional[set] = None) -> str:
    """Строка о кандидате-факте: «» — закономерности нет (этапы 41+43).

    Тонкая обёртка над candidate_text (кандидат ищется здесь же,
    с пропуском уже поднятых слов — skip, анти-повтор этапа 43).
    Гипотеза не выдаёт себя за знание: она зовёт научить. Пустая
    строка — закономерностей нет: показ не шумит.
    """
    return candidate_text(analogy.candidate(memory, skip))


def commit_text(found: Optional[Tuple[str, str, int]]) -> str:
    """Строка о собственном выводе: «» — вывода нет (этап 49).

    Кирпичик разбора (как candidate_text): analogy.commit вписывает
    вывод, commit_text собирает строку о нём — вызывающий одним
    взглядом и пишет, и говорит, не вычисляя вывод дважды. Честность:
    Агни сам говорит, что вписал и почему («вывел сам: соседи …»),
    пометка «вывод, не факт» и приглашение поправить («неправда»
    откатит, этап 50; научите другому — тоже откат).
    """
    if found is None:
        return ""
    word, feature_word, peers = found
    return ("Я сделал собственный вывод: «{} = {}» — {} сосед{} по списку "
            "с этим признаком (это вывод, не факт). Если я неправ — "
            "скажите «неправда» или научите меня верному."
            .format(word, feature_word, peers,
                    "" if peers == 1 else "а"))


def reconsider(state, skip: Optional[set] = None) -> str:
    """Пересмотр фактов: собственный вывод или кандидат — строкой (этап 49).

    Единый кирпичик всех мест показа (баннер, карта «чему научиться»,
    тихий пересмотр): сначала пробует порог доказательности — слово
    с тремя соседями одного признака вписывается выводом и звучит
    строкой commit_text (ступень R1: знание вписывает сам Агни);
    порог не достигнут — работает показ кандидата, как раньше
    (candidate_text). state — AppState (пересмотру нужны память
    и анти-повтор Insights; единая точка вместо пары аргументов —
    прецедент learn.insight_line). skip — слова, уже поднятые
    (Insights.words): показанное слово запоминается здесь же
    (Insights.note), вписанный вывод — тем более (у слова появился
    факт — кандидат больше не ищется). Пустая строка — закономерностей
    нет: пересмотр честно молчит.
    """
    found = analogy.candidate(state.memory, skip=skip,
                              exclude=state.counterexamples.words())
    if found is None:
        return ""
    word = found[0]
    state.insights.note(word)
    committed = analogy.commit(state.memory, word,
                               exclude=state.counterexamples.words(),
                               rejected=state.counterexamples.feature_count)
    if committed is not None:
        return commit_text(committed)
    return candidate_text(found)
