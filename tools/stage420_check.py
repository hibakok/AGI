# -*- coding: utf-8 -*-
"""Проверки этапа 420 (раны 420-А/420-Б: гейты честности семейств).

Задача «программа пишет программы» (Наработки/ЗАДАЧА_программы_
из_программ.md, уровень 10 — фронт столпа «Самоулучшение
структуры»). Раны найдены сессией 212 (замер ширины probe420) и
сессией 213 (широкий замер probe420c_sweep: 37 падений замороженных
батарей 309–324 — рост словаря 406–408 выродил их, полный прогон
CI не гонялся; бисекция по коммитам: виновник 406–408).

РАНА 420-А (семейная одиночка без гейта): семейная подгонка
монтировалась БЕЗ ГЕЙТА, когда врождённых кандидатов НОЛЬ (гейт
399 зовёт семьи только при врождённых >= 2, гейт 409 видит лишь
«программа == семейная точка»), и ВРАЛА применением: батарея
«посчитай слова длиннее трёх букв: дом кот бегемот = 1, а бб = 0,
еж далеко = 1» монтировала «сколько букв д» — а букв-кандидатов
ДВЕ («д» И «к» — подгонка многозначна), применение врало живым
оборотом («кот далеко море лес» (правда 2) -> «1»).

РАНА 420-Б (красный CI, четыре класса): (А) гейт 399 считал
атомы-тождества кандидатами — «повтори раз: дом = дом, кот = кот»
давал СЕМЬ «кандидатов», работает один «без повторов»;
(Б) clash 409 сравнивал ИМЕНА, а не РАБОТУ — бутстрап «повтори
трижды» и семья «повтор 3» одной работой, а гейт просил пару;
(В) семейные двойники «сколько букв о» / «карта … о пробел»
гейтились как две правды на однословной батарее; (Г) вырожденные
замороженные батареи данных 309–324 (правка ДАННЫХ различителями,
прецеденты 206/419 — батарея 316 переехала на позицию 4).

ЛЕЧЕНИЕ (ЭТАП 420):

- syngate.candidates — works-флаг (класс А): атом-тождество — не
  кандидат (правило 338: тождество — не работа, кроме IDENTITY);
- _boot_twin (класс Б) — сравнение РАБОТЫ бутстрапа с семейной
  точкой на зонде PROBE (развёртка flatten, как у фильтра (5)
  этапа 418): одна работа — гейт молчит, бутстрап главнее;
- family_candidates/family_clash (рана 420-А) — гейт СЕМЕЙНОЙ
  ОДИНОЧКИ: все подгонки семей (fit_all — полный список),
  двойники одной работы склеиваются на ЗОНЕ БАТАРЕИ (входы без
  ответов — замер 319-А: спор на многословных ответах — вопрос
  ДРУГОЙ просьбы); >= 2 честных кандидатов — просьба пары;
- synparam.fit_all — полный список подгонок (fit — первая
  по алфавиту, обёртка);
- гигиена потолка 500: семейный гейт — НОВЫЙ модуль agi/core/
  synfamilygate.py (прецедент syndeep 415, synpreds 419),
  переэкспорт прежних имён жив (syngate.family_clash и др.).

Что проверяется:

1. КИРПИЧИ: fit_all — полный список (рана: ДВЕ буквы), fit —
   обёртка первой по алфавиту;
2. family_candidates: рана — оба имени; честная батарея — один;
3. family_clash: рана — просьба пары; с различителем — None;
   несемейная программа — None;
4. _boot_twin: бутстрап-двойник — True; разные работы — False;
5. ГЕЙТ ТОЖДЕСТВ (класс А): «повтори раз» — один кандидат;
6. РАНА ЗАКРЫТА (живой оборот): батарея раны просит пару (обе
   правды названы), с различителем «кот = 0» монтируется «сколько
   букв д», применение честно;
7. ГРАНИЦА — ЧЕСТНЫЕ СЕМЬИ: «сколько букв о» монтируется без
   вопросов (различитель не нужен — правда одна);
8. ГРАНИЦА — БУТСТРАП: «произнеси трижды» решается выученным
   «повтори трижды» (гейт молчит — одна работа);
9. ГРАНИЦА — 409-А ЖИВ: честный спор композиции с семьёй
   по-прежнему просит пару;
10. ПЕРЕЭКСПОРТ: syngate.* и synfamilygate.* — одни функции.

Запускается:  python tools/selfcheck.py --stages 420
"""
from __future__ import annotations

from checklib import expect, repl_turn

# Батарея раны (арифметика проверена кодом: «дом кот бегемот» —
# 1 слово длиннее трёх («бегемот»), «а бб» — 0, «еж далеко» — 1;
# «кот далеко море лес» — 2; «дом кот» — 0; букв «д» — 1/0/1/1/1,
# букв «к» — 1/0/1/2/1 — обе буквы проходят батарею, рана жива).
# ЭТАП 422 (гигиена данных, прецедент 206): новая семья «слова
# длиннее {N}» проходит батарею раны ЧЕСТНО (истинная семантика
# просьбы: 1/0/1) — пара «дк кд = 2» её убивает (слов длиннее
# трёх — ноль; д = 2, к = 2 — обе буквы живы; первые буквы «д»,
# «к» РАЗНЫЕ — дерева случаев не рождает), «хвост → первый →
# буквы без пробелов» на ней расходится — линейный конкурент
# тоже мёртв. Арифметика кодом — tools/probe420_battery.py.
WOUND = ("посчитай слова длиннее трёх букв: "
         "дом кот бегемот = 1, а бб = 0, еж далеко = 1, дк кд = 2")
WOUND_PAIRS = [("дом кот бегемот", "1"), ("а бб", "0"),
               ("еж далеко", "1"), ("дк кд", "2")]
DISCRIMINATED = WOUND + ", кот = 0"
# Честная батарея одной правды (probe420b, сцена В).
HONEST = "сколько букв о: молоко = 3, дорога = 2"


def check_bricks() -> None:
    """1–4: кирпичи семейного гейта — по коду."""
    from agi.core import synfamilygate, synparam

    both = synparam.fit_all(WOUND_PAIRS)
    expect("420-кирпичи: fit_all раны — ДВЕ буквы",
           both == ["сколько букв д", "сколько букв к"], str(both))
    expect("420-кирпичи: fit — обёртка первой по алфавиту",
           synparam.fit(WOUND_PAIRS) == "сколько букв д")
    found = synfamilygate.family_candidates(
        "посчитай слова длиннее трёх букв", WOUND_PAIRS)
    expect("420-кирпичи: family_candidates раны — обе правды",
           found == ["сколько букв д", "сколько букв к"], str(found))
    honest = synfamilygate.family_candidates(
        "сколько букв о", [("молоко", "3"), ("дорога", "2")])
    expect("420-кирпичи: честная батарея — один кандидат",
           honest == ["сколько букв о"], str(honest))


def check_clash() -> None:
    """3: family_clash — просьба пары / молчание."""
    from agi.core import synfamilygate
    from agi.core.state import AppState

    state = AppState(ram=True)
    clash = synfamilygate.family_clash(
        "посчитай слова длиннее трёх букв", WOUND_PAIRS,
        ("сколько букв д",), state, WOUND)
    expect("420-кирпичи: family_clash раны — просьба пары",
           clash is not None and "Дайте ещё" in clash[0],
           str(clash)[:90] if clash else "None")
    with_pair = WOUND_PAIRS + [("кот", "0")]
    silent = synfamilygate.family_clash(
        "посчитай слова длиннее трёх букв", with_pair,
        ("сколько букв д",), AppState(ram=True), DISCRIMINATED)
    expect("420-кирпичи: с различителем — гейт молчит",
           silent is None)
    alien = synfamilygate.family_clash(
        "посчитай слова длиннее трёх букв", WOUND_PAIRS,
        ("хвост", "первый"), AppState(ram=True), WOUND)
    expect("420-кирпичи: несемейная программа — гейт молчит",
           alien is None)


def check_boot_twin() -> None:
    """4: _boot_twin — двойник бутстрапа по РАБОТЕ (класс Б)."""
    from agi.core import synthesis, synfamilygate, synfamilies
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("повтори трижды: дом = дом дом дом, "
              "море = море море море", state)
    vocab = synthesis.vocabulary(state)
    work = synfamilies.entry("повтор 3")[0]
    expect("420-кирпичи: бутстрап «повтори трижды» — двойник семьи",
           synfamilygate._boot_twin(("повтори трижды",), work, vocab))
    lettered = synfamilies.entry("сколько букв о")[0]
    expect("420-кирпичи: разные работы — НЕ двойники",
           not synfamilygate._boot_twin(("гласные", "длина"),
                                         lettered, vocab))


def check_identities() -> None:
    """5: класс А — атомы-тождества не кандидаты (правило 338)."""
    from agi.core import syngate

    found = syngate.candidates([("дом", "дом"), ("кот", "кот")])
    expect("420-гейт: тождества не кандидаты — «повтори раз» "
           "одним «без повторов»",
           found == ["без повторов"], str(found))


def check_wound_closed() -> None:
    """6: рана 420-А закрыта живым оборотом."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = repl_turn(WOUND, state)
    expect("420-рана: гейт честно просит пару (обе правды названы)",
           "Дайте ещё" in first
           and "сколько букв д" in first
           and "сколько букв к" in first,
           first.splitlines()[0][:110])
    taught = repl_turn(DISCRIMINATED, state)
    expect("420-рана: с различителем монтируется «сколько букв д»",
           "НАШЛА" in taught and "сколько букв д" in taught,
           taught.splitlines()[0][:110])
    for fresh, truth in (("кот далеко море лес", "1"),
                         ("дом кот", "1"),
                         ("мама папа", "0")):
        answer = repl_turn("посчитай слова длиннее трёх букв: "
                           + fresh, state)
        expect("420-рана: применение «{}» -> «{}»".format(
                   fresh, truth),
               answer.strip() == truth, answer[:50])


def check_boundaries() -> None:
    """7–9: честные семьи, бутстрап и 409-А — прежние границы."""
    from agi.core.state import AppState

    honest_state = AppState(ram=True)
    honest = repl_turn(HONEST, honest_state)
    expect("420-граница: честная семья монтируется без вопросов",
           "НАШЛА" in honest and "сколько букв о" in honest,
           honest.splitlines()[0][:100])
    boot_state = AppState(ram=True)
    repl_turn("повтори трижды: дом = дом дом дом, "
              "море = море море море", boot_state)
    boot = repl_turn("произнеси трижды: дом = дом дом дом, "
                     "кот = кот кот кот", boot_state)
    expect("420-граница: бутстрап решает новую просьбу без вопросов",
           "НАШЛА" in boot and "повтори трижды" in boot,
           boot.splitlines()[0][:100])
    dispute = AppState(ram=True)
    asked = repl_turn("сосчитай все буквы о в фразе: "
                      "молоко = 3, пол = 1", dispute)
    expect("420-граница: 409-А жив — честный спор просит пару",
           "двум моим правдам" in asked or "Дайте ещё" in asked,
           asked.splitlines()[0][:90])


def check_reexport() -> None:
    """10: переэкспорт — прежние имена живы (гигиена 500)."""
    from agi.core import syngate, synfamilygate

    expect("420-переэкспорт: family-гейт жив под прежним именем",
           syngate.family_clash is synfamilygate.family_clash
           and syngate.family_candidates
           is synfamilygate.family_candidates
           and syngate._boot_twin is synfamilygate._boot_twin)


def run_all() -> None:
    """Все проверки этапа 420 (машина ярусов зовёт без выхода)."""
    check_bricks()
    check_clash()
    check_boot_twin()
    check_identities()
    check_wound_closed()
    check_boundaries()
    check_reexport()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    raise SystemExit(1 if FAIL else 0)
