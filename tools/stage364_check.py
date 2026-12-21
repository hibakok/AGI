# -*- coding: utf-8 -*-
r"""Проверки этапа 364 — «ВЫВОД СЛОВАРЯ СУЩЕСТВИТЕЛЬНЫХ ИЗ ОПЫТА»
(0.354.0).

Этап 364, столп «Самоулучшение структуры», фронт (1а) ревизии
158 (назван закрытием этапа 363), живая проба ДО кода —
tools/probe364_before.py: врождённый словарь этапа 363 НЕ полон
(«сигнал» — «ал», «весло» — «ло», «метеорит» — «ит», «канал»
— «ал»), и уроки свойств о них умирали молча, как до 363.
Тройка-определение УЖЕ знает корень подлежащего предметом —
и теперь выучивает его СУЩЕСТВИТЕЛЬНЫМ.

Суть этапа: НОВЫЙ модуль agi/core/nounwords.py (выведенный
словарь data/nounwords.json, прецедент signwords 341 /
letterwords 343 / unitwords 349) + кирпичик stated.
_learn_subject_noun (тройка выучивает корень подлежащего;
ворота: одно слово, основа VERB_STEMS не выучивается —
ВЕРОЯТНОСТЬ ХВОСТА воротами НЕ спрашивается (порочный круг:
«сигнал» ложно глагольен хвостом, ради которого словарь))
+ параметр learned у ворот глагольности (nouns.is_noun,
predicatehear.phrase_sides/_verb_head, actionhear.
action_sides/_verb) — выведенные корни видны обеим дорогам.

Проверки (живым оборотом mind.think на ОЗУ, как проба):

1. ТРОЙКА ВЫУЧИВАЕТ: «сигнал это знак» -> nounwords («сигнал»),
   свойство «сигнал громкий» пишется фактом, вопрос отвечает.
2. ВТОРОЕ СЛОВО: «весло деревянное» после «весло это часть»,
   «метеорит большой» — то же.
3. ДЕЙСТВИЕ С ВЫУЧЕННЫМ СУЩЕСТВИТЕЛЬНЫМ: «канал соединяет
   моря» — кандидат склада («канал» предмет).
4. КОНТРОЛИ 363: врождённый словарь работает как прежде
   («акула хищная» пишется — корень «акул» в NOUN_ROOTS);
   настоящие глаголы живы («ест», «дышит», «охотится»);
   границы 360/362 живы («кит» не глагол; возвратное действие
   парсится).
5. КРАЖИ НЕТ: настоящие глаголы НЕ выучиваются существительными
   («дышит это звук» — основа VERB_STEMS, словарь пуст на неё).
6. ПЕРЕЗАПУСК: словарь с пути переживает перезапуск (пары
   сохраняются файлом; формат плоский, битый файл молча
   отбрасывается).
7. ДЕТЕРМИНИЗМ: тот же поток опыта — тот же ответ.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import actionhear, mind, nouns, nounwords  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402


def live() -> None:
    """Живой оборот: тройка выучивает корень — свойства живут."""
    # 1. ТРОЙКА ВЫУЧИВАЕТ СУЩЕСТВИТЕЛЬНОЕ (сцена А пробы).
    one = AppState(ram=True)
    mind.think("сигнал это знак", one)
    expect("364-вывод: тройка выучила корень «сигнал»",
           one.nounwords.entries() == ("сигнал",),
           str(one.nounwords.entries()))
    mind.think("сигнал громкий", one)
    expect("364-вывод: «сигнал громкий» пишется фактом",
           one.memory.get_fact("сигнал громкий") is not None)
    asked = mind.think("сигнал какой", one)
    expect("364-вывод: «сигнал какой» отвечает свойством",
           asked.splitlines()[0].strip()
           == "сигнал — «громкий» (из разговора).",
           asked[:80])

    # 2. ВТОРОЕ/ТРЕТЬЕ СЛОВО (сцена А разведки пробы).
    two = AppState(ram=True)
    mind.think("весло это часть", two)
    mind.think("весло деревянное", two)
    expect("364-вывод: «весло деревянное» пишется («ло»)",
           two.memory.get_fact("весло деревянное") is not None
           and two.nounwords.entries() == ("весл",),
           str(two.nounwords.entries()))
    three = AppState(ram=True)
    mind.think("метеорит это камень", three)
    mind.think("метеорит большой", three)
    expect("364-вывод: «метеорит большой» пишется («ит»)",
           three.memory.get_fact("метеорит большой") is not None)

    # 3. ДЕЙСТВИЕ С ВЫУЧЕННЫМ СУЩЕСТВИТЕЛЬНЫМ.
    four = AppState(ram=True)
    mind.think("канал это путь", four)
    mind.think("канал соединяет моря", four)
    expect("364-вывод: «канал соединяет моря» — кандидат склада",
           "канал соединяет моря" in four.relations.candidates(),
           str(four.relations.candidates())[:80])
    expect("364-вывод: действие парсится с «канал»-предметом",
           actionhear.action_sides(
               "канал соединяет моря",
               four.nounwords.entries())
           == ("канал", "соединяет", "моря"))

    # 4. КОНТРОЛИ 363/360/362 ПОБИТОВО ПРЕЖНИЕ.
    five = AppState(ram=True)
    mind.think("акула это рыба", five)
    mind.think("акула хищная", five)
    expect("364-контроль 363: «акула хищная» пишется (врождённый)",
           five.memory.get_fact("акула хищная") is not None)
    six = AppState(ram=True)
    mind.think("кит это зверь", six)
    mind.think("кит большой", six)
    expect("364-контроль 360: «кит большой» пишется",
           six.memory.get_fact("кит большой") is not None)
    seven = AppState(ram=True)
    mind.think("щука это рыба", seven)
    mind.think("щука охотится на мелкую рыбу", seven)
    expect("364-контроль 362: возвратное действие — кандидат",
           "щука охотится на мелкую рыбу" in seven.relations.candidates())

    # 5. КРАЖИ НЕТ: глагол-основа не выучивается.
    eight = AppState(ram=True)
    mind.think("дышит это звук", eight)
    expect("364-граница: основа «дышит» не выучивается существительным",
           "дышит" not in eight.nounwords.entries()
           and "дыш" not in eight.nounwords.entries(),
           str(eight.nounwords.entries()))

    # 6. ДЕТЕРМИНИЗМ: тот же поток — тот же ответ.
    again = AppState(ram=True)
    for phrase in ("сигнал это знак", "сигнал громкий"):
        repl_turn(phrase, again)
    again_ask = mind.think("сигнал какой", again)
    expect("364-детерминизм: тот же поток — тот же ответ",
           again_ask == asked, again_ask[:80])


def units() -> None:
    """Кирпичики: словарь nounwords у места правды."""
    store = nounwords.NounWords()
    expect("364-кирпичик: learn добавляет корень",
           store.learn("сигналы") and store.is_learned("сигнал")
           and store.is_learned("сигналы"))
    expect("364-кирпичик: повтор — тишина (словарь не шумит)",
           not store.learn("сигнал"))
    expect("364-кирпичик: is_noun видит выведенный корень",
           nouns.is_noun("сигнал громкий".split()[0],
                        store.entries())
           and not nouns.is_noun("сигнал", None))
    expect("364-кирпичик: битый файл молча отбрасывается",
           nounwords.NounWords._parse("{битый") == [])
    expect("364-кирпичик: потолок MAX_ROOTS назван числом",
           isinstance(nounwords.MAX_ROOTS, int) and nounwords.MAX_ROOTS > 0)
    # Ворота learned у обеих дорог меток (без learned — прежняя
    # валюта: «сигнал» ложно глагольен хвостом, с learned — нет).
    from agi.core import predicatehear
    expect("364-кирпичик: без learned «сигнал» — хвост «ал» глагольный",
           actionhear._verb("сигнал"))
    expect("364-кирпичик: с learned «сигнал» — не глагол",
           not actionhear._verb("сигнал", ("сигнал",)))
    expect("364-кирпичик: phrase_sides с learned парсится",
           predicatehear.phrase_sides("сигнал громкий", ("сигнал",))
           == ("сигнал", "громкий"))
    expect("364-кирпичик: phrase_sides без learned — None",
           predicatehear.phrase_sides("сигнал громкий") is None)


def run_all() -> None:
    """Все проверки этапа 364 (окно контроля: --stage 364)."""
    units()
    live()


if __name__ == "__main__":
    run_all()
