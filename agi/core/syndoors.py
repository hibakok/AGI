# -*- coding: utf-8 -*-
"""Двери поиска синтеза: порядок, в котором программа ищется (этап 413).

Гигиена потолка 500 строк (прецедент — synreply этапа 399):
synthesis.py упёрся в потолок блоком дверей reply (линейный поиск
→ деревья → семейная достройка → деревья снова); блок переехал
сюда БЕЗ изменения порядка и смысла — synthesis.reply зовёт
doors одним вызовом, проверка «сильнейший движок перебора не
проигрывает слабейшей подгонке» (инвариант этапа 401) жива здесь.

ПОРЯДОК ДВЕРЕЙ (этап 401; рана порядка, замер — tools/
probe401_before.py: вырожденная семейная карта «первые слова →
замени Б на Р» глушила правду бутстрапа, ложь жила в обороте:
«банан» -> «Р»):

1. ЛИНЕЙНЫЙ ПОИСК (врождённые кирпичи + бутстрап): композиции
   до MAX_DEPTH — честный search.
2. ДЕРЕВЬЯ ВЕТВЛЕНИЯ (этап 164): предикат делит примеры, стороны
   ищутся линейно. ЭТАП 413 — ГЕЙТ ОДИНОЧНОЙ СТОРОНЫ: дерево
   с одиночной недоказанной стороной вырезано (две расходящиеся
   работы на одной паре — совпадение не доказано, применение
   врело бы; замер — tools/probe413_before.py, лечение и критерий
   синонимов — synbranch.gate/_same_work).
3. СЕМЕЙНАЯ ДОСТРОЙКА (этап 401: прежде жила ДО поиска — теперь
   честная последняя дверь): подходящие параметрические кирпичи
   («сколько букв о») становятся именами словаря — с предметом
   (fit_subject, этап 316) и парой (synfit.pair, этап 331) —
   и перебор решает сам.
4. ДЕРЕВЬЯ СНОВА (достроенный словарь): дерево + гейт 413.

Кирпичики модуля (по методике: вход, выход, функция):

- doors(subject, examples, vocab) -> (программа, словарь,
  вырезано-дерево) / None: программа первой двери, которая
  нашлась (гейты честности — syngate 399/402/409 — НЕ здесь:
  они живут в reply после дверей; здесь только гейт деревьев
  413 — он часть самого поиска правды). None — не нашлось
  вовсе. Словарь возвращается: семейная достройка меняла его
  (монтаж и сверки зовут по именам).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple


def doors(subject: str, examples: List[Tuple[str, str]],
          vocab: Dict[str, tuple]
          ) -> Tuple[Optional[tuple], Dict[str, tuple], bool]:
    """Все двери поиска по порядку: (программа, словарь, cut) / None.

    Возвращает найденную программу (как искалась — с именами
    найденных кирпичей), словарь (возможно, достроенный семьями)
    и флаг cut: гейт 413 вырезал честно найденное дерево — отказ
    такому дереву свой (synreply.refuse_tree: просьба ещё пары),
    не общий «не нашлось».
    """
    program = _linear(examples, vocab, subject)
    if program is None:
        program, cut = _tree(examples, vocab)
        if program is None:
            if cut:
                return None, vocab, True
            program = _families(subject, examples, vocab)
            if program is None:
                program, cut = _tree(examples, vocab)
                return program, vocab, cut
        return program, vocab, cut
    return program, vocab, False


def _linear(examples, vocab, subject: str = "") -> Optional[tuple]:
    """Дверь 1: линейный поиск по словарю (врождённые + бутстрап)."""
    from . import synthesis

    return synthesis.search(examples, vocab, subject)


def _tree(examples, vocab) -> Tuple[Optional[tuple], bool]:
    """Дверь деревьев: поиск дерева + гейт одиночной стороны (413).

    Возвращает (программа / None, вырезано-ли-гейтом). Дерево
    найдено и гейт молчит — программа; найдено и гейт режет —
    (None, True): правда не доказана, но путь назван.
    """
    from . import synbranch

    program = synbranch.search(examples, vocab)
    if program is None:
        return None, False
    if not synbranch.gate(program, examples, vocab):
        return None, True
    return program, False


def _families(subject, examples, vocab) -> Optional[tuple]:
    """Дверь 3: семейная достройка словаря + линейный поиск снова."""
    from . import synfamilies, synfit, synthesis

    fitted = synfit.fit_subject(subject, examples)
    if fitted is not None and fitted not in vocab:
        vocab[fitted] = synfamilies.entry(fitted)
    paired = synfit.pair(subject, examples)
    if paired is not None:
        for one in paired:
            if one not in vocab:
                vocab[one] = synfamilies.entry(one)
    return synthesis.search(examples, vocab)
