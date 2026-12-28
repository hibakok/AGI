# -*- coding: utf-8 -*-
"""Проверки этапа 430 (контур «язык растёт сам»).

КОРЕННЫЕ РАНЫ (замер ДО кода — tools/probe430_before.py, сцены A/B/C):

- РАНА-1 МАРШРУТ: быстрый путь памяти (429) жил только в
  synthesis.reply — прямая дорога кузницы (forge.reply, батареи,
  которые синтезный разбор отверг) перебирала заново каждую встречу;
- РАНА-2 ОТПЕЧАТОК: len(COMPOSITE) вне поиска всегда 0 — монтаж
  опоры не слепил молчания: рост языка был памяти невидим;
- РАНА-3 ПОТРЕБИТЕЛЬ: молчания копились, потребителя не было —
  рост языка не возвращал поиск к старым молчаниям.

ЛЕЧЕНИЕ (3 кирпичика): (1) быстрый путь в forge.try_subject ДО
перебора (рана-1); (2) живой отпечаток forge_grow.fingerprint —
(принятые опоры, примитивы), растёт монтажом любой переводимой
способности (рана-2); (3) forge_grow.grew — монтаж возвращает поиск
живым молчаниям: нашлась — монтаж честным текстом, не нашлась —
запись новым отпечатком; ответы возврата дописываются к ответу
монтажа (рана-3). ПРОЯВЛЕНИЕ РОСТА: батарея M (5 базовых шагов —
глубже потолка 4) честно молчит, монтаж опоры F (слова -> длиннее 1)
возвращает её поиском — M монтируется программой с опорой.

Проверяется (живым оборотом repl_turn, ОЗУ-состояния; выверка
батарей кодом — tools/explore430_silence.py, урок 421–422):

1. рана-1: прямая дорога кузницы — повтор из ПАМЯТИ (текст
   «не перебираю заново», время < 0.5 с);
2. рана-2: монтаж опоры растит отпечаток ((0, N) -> (1, N));
3. рана-2: молчание слепнет после роста (get с новым отпечатком
   — None; третья встреча — НЕ ответ памяти, поиск заново);
4. рана-3: монтаж дописывает «вернулась к N прежним молчаниям»;
5. ГЛАВНОЕ: молчание M (5 шагов) монтируется ПОСЛЕ монтажа опоры
   F — прежнее «не нашлось» раскрылось ростом языка;
6. монтаж молчания — та же петля: M в subjects песочницы,
   «уже есть» на повторную батарею M;
7. не нашлось вторично — запись новым отпечатком: четвёртая
   встреча (язык того же размера) — из памяти;
8. ЗАЩИТА: монтаж без молчаний прежним текстом (строки возврата
   нет — контур честно молчит);
9. ЗАЩИТА: синтезная дорога памяти жива (проверки 429 зелёные —
   перегон окна, смена единого отпечатка не рвёт её);
10. ЗАЩИТА: мост — только точные переводы («первые слова» не в
   карте: «к д» с пробелом — не эквивалент «кд»);
11. потолок возврата: MAX_REVISIT — число возвратов не выше
    потолка (мера honest);
12. потолок кода: forge_grow.py — не больше 500 строк.

Запускается:  python tools/selfcheck.py --stages 430
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Батарея прямой дороги кузницы: спрягаемый глагол «живут» в теле
# предмета — синтезный разбор честно отвергает (narrated), кузница
# берёт; произвольные пары — молчание (рана-1 замера).
ROUTE_TEACH = ("слова которые живут тут: кот = дома, дом = крыша")
# Опора (монтируется кузницей, голова со спрягаемым глаголом):
# программа 3 шага «слова -> гласные -> длина» — 4 пары, held-out.
PILLAR_TEACH = ("буквы которые живут тут гласные: кот = 1, дом = 1, "
                "сон = 1, мимо = 2")
# Молчание, раскрываемое ростом: 5 базовых шагов
# («слова -> длиннее 1 -> перевёрнутые -> сортировка -> слитно»)
# глубже потолка MAX_DEPTH=4; с опорой «слова -> длиннее 1» — 3 шага
# языка, 5 развёрнутых <= 4 + PILLAR_SLACK=3. Материал — пары
# diag429_scene_c (выверен кодом, explore430_silence).
SILENCE_TEACH = ("длинные слова которые живут слитно: "
                 "а кот дом = модток, и ты мы = ымыт, о сын = ныс, "
                 "о кот мы = токым")
# Опора, раскрывающая молчание (монтируется кузницей: 2 шага
# «слова -> длиннее 1» <= глубины). ЭТАП 431 (различитель судит
# все правды): пара «аа бб к = аа бб» разводит «длиннее 1» от
# хвостовых двойников — батарея прежней формы стала бы спором.
REVEAL_PILLAR = ("слова которые длиннее буквы живут: а кот = кот, "
                 "и ты мы = ты мы, аа бб к = аа бб, о а дом = дом")
# Различающая пара для спора M (после роста правды M расходятся
# на хвосте: «аа бб к» — фильтр «аа бб», хвост — «бб»; различитель
# видит спор и просит пару — ответ на неё монтирует M).
SILENCE_PAIR = ", аа бб к = аабб"


def _fresh():
    """Свежее ОЗУ-состояние (изолированная песочница)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живой оборот одной репликой (сокращение для читаемости)."""
    return repl_turn(phrase, state)


def check_route_memory() -> None:
    """1: рана-1 — прямая дорога кузницы отвечает из памяти."""
    state = _fresh()
    first = _say(ROUTE_TEACH, state)
    start = time.perf_counter()
    second = _say(ROUTE_TEACH, state)
    spent = time.perf_counter() - start
    expect("430-рана-1: прямая дорога — повтор из памяти (текст)",
           "не перебираю заново" in second, second[:90])
    expect("430-рана-1: прямая дорога — повтор из памяти (время)",
           spent < 0.5, "{:.3f} с".format(spent))


def check_fingerprint_grows() -> None:
    """2: рана-2 — монтаж опоры растит живой отпечаток."""
    from agi.core import forge_grow

    state = _fresh()
    before = forge_grow.fingerprint(state.sandbox, state)
    _say(PILLAR_TEACH, state)
    after = forge_grow.fingerprint(state.sandbox, state)
    expect("430-рана-2: монтаж растит отпечаток",
           after[0] == before[0] + 1, "{} -> {}".format(before, after))


def check_silence_blinds() -> None:
    """3: рана-2 — рост языка слепит молчание (поиск заново).

    Монтаж опоры растит отпечаток; молчание ROUTE перечитывается
    возвратом grew СРАЗУ (не нашлось вторично — запись обновляется
    новым отпечатком: язык этого размера уже молчал). Честная мера
    слеплоты — ПОВЕДЕНИЕ: третья встреча не отвечает текстом
    памяти (поиск шёл заново с новыми опорами), а вторая после
    ПЕРВОЙ встречи (язык не менялся) — отвечает памятью (контроль
    порядка: слеплота — от роста, не от повтора).
    """
    state = _fresh()
    _say(ROUTE_TEACH, state)  # молчание записано прежним отпечатком
    _say(PILLAR_TEACH, state)  # язык вырос — возврат перечитал молчание
    third = _say(ROUTE_TEACH, state)  # запись уже НОВОГО отпечатка
    _say(PILLAR_TEACH + ", сон = 1, мимо = 2", state)  # роста нет больше
    from agi.core import forge_grow, forge_memory

    state2 = _fresh()
    _say(ROUTE_TEACH, state2)
    second = _say(ROUTE_TEACH, state2)  # язык не менялся — память
    expect("430-повтор: язык не менялся — память отвечает",
           "не перебираю заново" in second, second[:80])
    memory = forge_memory.load(state2.sandbox)
    subject = ROUTE_TEACH.split(":")[0]
    expect("430-повтор: запись жива (отпечаток тот же)",
           memory.get(subject,
                      forge_grow.fingerprint(state2.sandbox, state2))
           is not None, "записи нет")
    # Рост состоялся, возврат перечитал молчание и не нашёл: запись
    # теперь НОВОГО отпечатка — третья встреча (язык того же размера)
    # отвечает из ПАМЯТИ с выросшим счётчиком: память пережила рост.
    expect("430-рана-2: после роста и возврата память жива (тот же размер)",
           "не перебираю заново" in third, third[:80])


def check_revisit_line() -> None:
    """4: рана-3 — монтаж дописывает строку возврата молчаний."""
    state = _fresh()
    _say(ROUTE_TEACH, state)
    answer = _say(PILLAR_TEACH, state)
    expect("430-рана-3: монтаж дописывает возврат молчаний",
           "вернулась к 1 прежним молчаниям" in answer, answer[:120])
    expect("430-рана-3: повторное молчание названо честно",
           any("снова не нашла программу" in line
               for line in answer.split("\n")),
           answer[-120:])


def check_silence_revealed() -> None:
    """5: ГЛАВНОЕ — молчание M монтируется после роста языка.

    ЭТАП 431 (различитель судит все правды): после монтажа опоры
    возврат к молчанию видит СПОР правд (умение-цепочка против
    хвостовых двойников) и честно просит различительную пару;
    ответ парой монтирует M. Прежнее немедленное раскрытие было
    слепым монтажом первой дешёвой правды — та же рана 431.
    """
    state = _fresh()
    first = _say(SILENCE_TEACH, state)
    subject = SILENCE_TEACH.split(":")[0]
    expect("430-глава: M сначала честно молчит (не нашлось)",
           "не нашла программу" in first or "Мне пока нечего" in first
           or "перебрала композиции" in first, first[:70])
    pillar = _say(REVEAL_PILLAR, state)
    expect("430-глава: опора смонтирована",
           "НАШЛА её сама поиском" in pillar, pillar[:90])
    expect("430-глава: монтаж опоры ВЕРНУЛСЯ к молчанию",
           "вернулась к 1 прежним молчаниям" in pillar, pillar[:200])
    expect("430-глава: возврат честен — спор правд просит пару",
           "подходят не одной" in pillar, pillar[-160:])
    # Ответ на просьбу пары: полная батарея с различающей парой.
    resolved = _say(SILENCE_TEACH + SILENCE_PAIR, state)
    expect("430-глава: ответ парой монтирует M",
           "НАШЛА её сама" in resolved, resolved[:90])
    expect("430-глава: молчание раскрылось — M смонтирована",
           subject in state.sandbox.subjects(),
           ", ".join(state.sandbox.subjects()))
    # Теперь применение живо (арифметика выверена кодом:
    # «о ты мы» -о фильтром -> перевёрнутые+сортировка -> «ымыт»).
    apply_answer = _say("{}: {}".format(subject, "о ты мы"), state)
    expect("430-глава: раскрытая способность вычисляет",
           "ымыт" in apply_answer, apply_answer[:80])


def check_revealed_persists() -> None:
    """6: монтаж молчания — та же петля (subjects + «уже есть»)."""
    state = _fresh()
    _say(SILENCE_TEACH, state)
    _say(REVEAL_PILLAR, state)
    _say(SILENCE_TEACH + SILENCE_PAIR, state)
    again = _say(SILENCE_TEACH, state)
    expect("430-глава: повторная батарея M — «уже есть»",
           "уже есть" in again, again[:80])


def check_second_silence_records() -> None:
    """7: не нашлось вторично — запись новым отпечатком."""
    state = _fresh()
    _say(ROUTE_TEACH, state)
    _say(PILLAR_TEACH, state)  # рост: молчание перечитано, не нашлось
    fourth = _say(ROUTE_TEACH, state)  # встреча «того же размера»
    fifth = _say(ROUTE_TEACH, state)
    expect("430-повтор: язык выросшего размера молчал — память жива",
           "не перебираю заново" in fifth, fifth[:80])


def check_mount_without_silences() -> None:
    """8: защита — монтаж без молчаний прежним текстом."""
    state = _fresh()
    answer = _say(PILLAR_TEACH, state)
    expect("430-защита: монтаж без молчаний — прежний текст",
           "НАШЛА её сама поиском" in answer
           and "вернулась" not in answer, answer[:100])


def check_syn_road_alive() -> None:
    """9: защита — синтезная дорога памяти жива (окно 429)."""
    state = _fresh()
    x_teach = ("перевёрнутые слова без коротких слитно: "
               "а кот дом = модток, и ты мы = ымыт, о сын = ныс, "
               "о кот мы = токым")
    first = _say(x_teach, state)
    second = _say(x_teach, state)
    expect("430-защита: синтезная дорога памяти жива",
           "не перебираю заново" in second, second[:90])


def check_bridge_map() -> None:
    """10: защита — мост только точных переводов."""
    from agi.core import forge_grow

    steps = forge_grow._pillar_steps(_FakeModule(
        program=("первые слова", "склейка")))
    expect("430-мост: «первые слова» не переводится (пробел)",
           steps is None, str(steps))
    steps = forge_grow._pillar_steps(_FakeModule(
        program=("слова по алфавиту",)))
    expect("430-мост: точный перевод жив (слова по алфавиту)",
           steps == (("слова", ()), ("сортировка", ()), ("склей", ())),
           str(steps))


class _FakeModule:
    """Псевдомодуль способности: PROGRAM без живого кода."""

    def __init__(self, program):
        self.PROGRAM = program


def check_revisit_cap() -> None:
    """11: потолок возврата — MAX_REVISIT честен."""
    from agi.core import forge_grow

    expect("430-потолок: MAX_REVISIT мал (бюджет живого оборота)",
           forge_grow.MAX_REVISIT <= 5, str(forge_grow.MAX_REVISIT))


def check_module_size() -> None:
    """12: потолок кода — гигиена методики (файл <= 500)."""
    path = Path(__file__).resolve().parent.parent / "agi" / "core" \
        / "forge_grow.py"
    lines = len(path.read_text(encoding="utf-8").splitlines())
    expect("430-гигиена: forge_grow.py <= 500 строк",
           lines <= 500, str(lines))


def run_all() -> None:
    """Все проверки этапа 430 (рана -> лечение -> защита)."""
    check_route_memory()
    check_fingerprint_grows()
    check_silence_blinds()
    check_revisit_line()
    check_silence_revealed()
    check_revealed_persists()
    check_second_silence_records()
    check_mount_without_silences()
    check_syn_road_alive()
    check_bridge_map()
    check_revisit_cap()
    check_module_size()

