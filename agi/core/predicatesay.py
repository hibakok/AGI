# -*- coding: utf-8 -*-
"""Слух урока свойства: гейты честности и запись (этапы 264–266,
265, 364; вынесен из predicatehear гигиеной потолка этапа 364 —
прецедент predanswer этапа 360: код дословный, старые вызовы
predicatehear.heard / predicatehear.subject_witness живут
переэкспортом).

Кирпичики (по методике: вход, выход, функция):

- heard(фраза, state) -> (текст, причина, уверенность) / None —
  выслушать предикатный урок «X Y» с гейтами честности (ждущий
  вопрос ИЛИ свидетель предмета), отрицание — прежде позитива;
- subject_witness(предмет, state) -> bool — свидетель предмета:
  тройка, свойство, связь — довод, что фраза урок, а не мусор;
- _zone_awaits(предмет, state) -> bool — ждёт ли свойственный
  вопрос об этом предмете (зона без ответа).
"""
from __future__ import annotations

from typing import Optional, Tuple

from . import factindex, morph, roleparse, text, triples
from .opinionhear import eval_word
from .predicatehear import phrase_sides
from .state import AppState


def heard(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Услышать предикатный урок: (текст, причина, уверенность) / None.

    ГЕЙТ ЧЕСТНОСТИ (урок 60 упавших проверок полного прогона):
    урок свойства пишется ТОЛЬКО ответом на ЖДУЩИЙ свойственный
    вопрос (зона «море какое?» стояла — та же философия, что урок
    зоны этапа 237) ИЛИ — ЭТАП 265 — о ЗНАКОМОМ предмете
    (subject_witness: свидетель предмета, та же философия, что
    свидетель подлежащего этапа 259 у связей: «море это вода» →
    «море синее» — человек УЖИ учит о предмете, знание о нём —
    довод, что фраза — урок, а не мусор). ЭТАП 266: прежде
    позитивного слуха выслушивается ОТРИЦАНИЕ свойства
    («море не синее» — predicatenegate.denied, зеркало
    relatenegate этапа 252: поправка убирает позитив, отрицание
    пишется видом «отрицание»). Без свидетелей фраза живёт
    прежним путём (связь-пара, зона, запасной) — мусор фаззинга
    и дороги связей не трогаются вовсе. Свойство пишется фактом
    «из разговора» ключом-фразой «X Y» со значением «Y» —
    единый вход памяти, переживает перезапуск; повтор урока
    отвечает знанием (fact_lookup точного ключа — «Я это
    помню»). None — нет свидетеля или фраза не предикат.
    """
    from . import factkind, predicatenegate, questionspot  # лениво

    denial = predicatenegate.denied(phrase, state)
    if denial is not None:
        return denial  # этап 266: «море не синее» — поправка/отрицание
    # ЭТАП 364 (фронт (1а) ревизии 158): выученные существительные
    # (state.nounwords — тройка «сигнал это знак» вывела корень)
    # видны разбору свойства: «сигнал громкий» парсится, хвост
    # «ал» больше не ложно глагольный для выученного слова.
    sides = phrase_sides(phrase, state.nounwords.entries())
    if sides is None:
        return None
    subject, sign = sides
    if not _zone_awaits(subject, state) \
            and not subject_witness(subject, state):
        return None  # ни вопроса, ни знакомого предмета — прежний путь
    key = " ".join([subject, sign])
    if state.memory.kind(key) == factkind.TALK:
        return None  # уже услышано — ответит прямой факт выше
    state.memory.set_fact(key, sign, factkind.TALK)
    state.bio.note("из разговора", subject)
    return ("Услышал свойство: «{}» — {}. Знание из разговора — "
            "вывод, не факт команды.".format(subject, sign),
            "свойство из разговора: вы сказали «{}» — {}"
            .format(subject, sign),
            "скорее уверен")


def subject_witness(subject: str, state: AppState) -> bool:
    """Свидетель предмета: предмету уже есть знание / bool (этап 265).

    Правда, если предмет урока знаком ПАМЯТИ как предмет разговора
    (прецедент — свидетель подлежащего этапа 259 у связей: знание
    о подлежащем — довод, что говорят УРОК о нём, а не оценку;
    здесь та же честность для свойств):
    - субъект тройки (factindex.subject_lookup — определение
      «море это вода» писало тройку с этим субъектом, цельным
      или группой);
    - живое знание о предмете в памяти: ключ-свойство (хвост
      после предмета — одно слово, _predicate_tail: «море синее»
      знакомит «море» — свойства накапливаются) или ключ
      выученной связи (relationlisten.parse_known: «красное
      море граничит с египтом» знакомит группу «красное море»).

    Честные границы (живой пробой этапа — Замер 4 пробы): нить
    предмета НЕ свидетель — она замечает подлежащее САМОЙ фразы
    до мышления, и голое свойство о любом существительном
    «само-представлялось бы» (мусор фаззинга писался бы фактом);
    предмет, знакомый только нитью или кандидатом связей (знания
    в памяти ещё нет), живёт прежним путём. Чистый предикат:
    ничего не пишет. Пустой предмет — ложь.
    """
    from . import factindex, predanswer, relationlisten  # лениво

    if not subject:
        return False
    if factindex.subject_lookup(state.memory, subject) is not None:
        return True
    prefix = subject + " "
    from . import predicatenegate  # лениво: отрицательное знание
    for key, _value in state.memory.items():
        if not key.startswith(prefix):
            continue
        if predanswer._predicate_tail(key, subject, state) is not None:
            return True  # свойство предмета уже живёт
        if predicatenegate.negative_tail(key, subject) is not None:
            return True  # отрицание — тоже знание о предмете (266)
        if relationlisten.parse_known(key.split(), state.relations) \
                is not None:
            return True  # связь о предмете живёт
    return False


def _zone_awaits(subject: str, state: AppState) -> bool:
    """Ждёт ли свойственный вопрос об этом предмете: правда/ложь.

    Зона — фраза-вопрос без ответа (state.gaps): (а) свойственная
    форма («море какое?», questionspot.property_ask) с головой,
    равной предмету, ИЛИ (б) уточняющая форма («красное море
    какого цвета?» — вопросное слово в середине): слова зоны без
    вопросных начинаются предметом урока. Требование «в зоне есть
    вопросное слово» отсеивает фаззинг-мусор и чужие зоны
    («где находится берлин» — не начинается предметом). Чистый
    предикат: ничего не пишет.
    """
    from . import roleparse  # лениво: словарь вопросных слов

    wanted = subject.split()
    for asked, _count in state.gaps.items():
        words = text.normalize(asked).split()
        if not any(word in roleparse.QUESTION_WORDS for word in words):
            continue  # зона без вопросной формы — не ждущий спрос
        kept = [word for word in words
                if word not in roleparse.QUESTION_WORDS]
        if kept[:len(wanted)] == wanted:
            return True
    return False
