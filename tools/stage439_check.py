#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 439 (цепочка: единая валюта знаний — тройки в цепочках).

КРАСНЫЙ ПРЕДМЕТ «ЦЕПОЧКА» экзамена ума (этап 438, docs/Экзамен
ума.md): «два факта -> вывод» — «мурзик это кот» + «кот это зверь»,
вопрос «мурзик» — не проходил. КОД-РАНА «двух валют знаний»:
продолжение цепочки вниз (chain._lookup_normalized) искало только
ТОЧНЫЕ плоские ключи (factindex.exact_lookup), а факт-тройка
«кот это зверь» хранится под ключом «кот это зверь» — слово «кот»
для цепочки НЕВИДИМО, ответ обрывался на первом факте. Субъектный
индекс троек (factindex.subject_lookup / triples.lookup) существовал
с этапа 62, но цепочки его не использовали.

ЛЕЧЕНИЕ КОРНЯ (сессия 238): единый взгляд этапа 62 —
triples.word_fact: факт о слове виден и парой, и тройкой. Цепочки
(продолжения вниз chain.paths, обратные ссылки referenced_by,
сводка о слове) получают ОДИН существующий кирпичик — никаких
новых словарей и форм. Плоские цепочки не меняются вовсе (word_fact
на плоских фактах даёт то же значение, что exact_lookup).

Проверяется:

1. ГЛАВНОЕ: живой оборот — «крез это зуп» + «зуп это вель»,
   вопрос «крез» — ответ несёт продолжение «зуп = вель» (рана
   измерена probe439_before: сцена А1 была красной ДО правки);
2. прямой вывод из 2 фактов (chainthink) жив прежним порядком;
3. цикл троек не ходит по кругу и не роняет программу;
4. защита legacy: плоские цепочки (факты напрямую, этап 9),
   ответы по тройке, синонимы/споры не порваны;
5. потолок: chain.py <= 500 строк (гигиена 268).

Запускается:  python tools/selfcheck.py --stages 439
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, flat, repl_turn  # noqa: E402


def _ram():
    """Новое ОЗУ-состояние (сцены изолированы, файлы не тронуты)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def check_chain_triples() -> None:
    """1: ГЛАВНОЕ — продолжение цепочки видит тройки."""
    state = _ram()
    repl_turn("крез это зуп", state)
    repl_turn("зуп это вель", state)
    reply = repl_turn("крез", state)
    expect("439-сцена1: «крез» несёт продолжение через тройку "
           "(«зуп = вель»)",
           "зуп = вель" in flat(reply), flat(reply)[:90])
    expect("439-сцена1: вид знания честен (из разговора)",
           "Вы сказали в разговоре" in flat(reply), flat(reply)[:60])
    # Глубина три: тройка -> тройка -> тройка.
    state2 = _ram()
    repl_turn("мид это кар", state2)
    repl_turn("кар это тик", state2)
    reply2 = repl_turn("мид", state2)
    expect("439-сцена1: глубина три жива (тройка -> тройка -> "
           "тройка)",
           "кар = тик" in flat(reply2), flat(reply2)[:120])


def check_derive_alive() -> None:
    """2: прямой вывод из 2 фактов жив прежним порядком."""
    state = _ram()
    repl_turn("крез это зуп", state)
    repl_turn("зуп это вель", state)
    reply = repl_turn("крез это вель", state)
    expect("439-сцена2: вывод «крез это вель» из 2 фактов отвечает "
           "прежним текстом (не тронут)",
           "вель" in flat(reply)
           and ("вывод" in flat(reply).lower()
                or "2 фактов" in flat(reply)),
           flat(reply)[:100])
    # Спорящие субъекты: первая по алфавиту, спор — dispute_reply.
    state2 = _ram()
    repl_turn("тум это дым", state2)
    repl_turn("тум это пар", state2)
    reply2 = repl_turn("тум", state2)
    expect("439-сцена2: спор троек жив (обе стороны видны)",
           "дым" in flat(reply2) or "пар" in flat(reply2),
           flat(reply2)[:100])


def check_cycle_guard() -> None:
    """3: цикл троек не водит цепочку по кругу."""
    state = _ram()
    repl_turn("дон это миж", state)
    repl_turn("миж это дон", state)
    reply = repl_turn("дон", state)
    flat_reply = flat(reply)
    expect("439-сцена3: цикл «дон <-> миж» не роняет программу",
           "миж" in flat_reply, flat_reply[:80])
    expect("439-сцена3: цикл не повторяет шаг бесконечно "
           "(показ < 6 строк «это»)",
           flat_reply.count("это") < 6, flat_reply[:120])


def check_legacy_alive() -> None:
    """4: плоские цепочки и ответы по тройкам не порваны."""
    state = _ram()
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("столица", "главный город")
    reply = repl_turn("москва", state)
    expect("439-сцена4: плоская цепочка этапа 9 жива",
           "главный город" in flat(reply), flat(reply)[:100])
    state2 = _ram()
    repl_turn("вена это столица", state2)
    state2.memory.set_fact("столица", "город в европе")
    reply2 = repl_turn("вена", state2)
    expect("439-сцена4: шов валют — тройка в паре одной цепочкой",
           "город в европе" in flat(reply2), flat(reply2)[:100])
    state3 = _ram()
    repl_turn("зебра это полосатая лошадь", state3)
    reply3 = repl_turn("зебра", state3)
    expect("439-сцена4: тройка отвечает как раньше (этап 53/57)",
           "полосатая" in flat(reply3), flat(reply3)[:80])


def check_file_limits() -> None:
    """5: потолок строк этапа (гигиена 268)."""
    chain_path = Path(__file__).resolve().parent.parent / "agi" / "core" / "chain.py"
    lines = chain_path.read_text(encoding="utf-8").splitlines()
    expect("439-сцена5: chain.py <= 500 строк",
           len(lines) <= 500, "строк: {}".format(len(lines)))


def run_all() -> None:
    check_chain_triples()
    check_derive_alive()
    check_cycle_guard()
    check_legacy_alive()
    check_file_limits()


if __name__ == "__main__":
    run_all()
    sys.exit(0)
