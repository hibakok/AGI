# -*- coding: utf-8 -*-
"""Живая проба ДО кода этапа 271 (ревизия 71 «Критического разбора»,
сто одиннадцатая сессия; запуск — ДО правок, результат в истории
этапа). НЕЗАВИСИМЫЙ анализ по коду: документации не доверяем, меряем
ФАКТИЧЕСКОЕ поведение живой программы (checklib.repl_learn — тот же
оборот, что у пользователя).

ДВА разрыва ревизии 71 (оба — честные остатки прошлых ревизий,
оба измерены живыми репликами ДО всяких правок):

1. ПРИЧИНА БЕСХВОСТОЙ СВЯЗИ В ПРЯМОМ ВЫСКАЗЫВАНИИ ТЕРЯЛАСЬ МОЛЧА.
   Связь без дополнения («камень падает») выучена повтором структуры;
   «камень падает потому что земля тянет» — запасной отказ, ничего
   не писалось НИКУДА (0 из 2 измерений: факт причины, ответ
   «почему»). Причина — асимметрия дорог одного контура обучения:
   зона-путь («почему камень падает» → «потому что земля тянет»)
   понимал пустое значение кирпичиком _relation_sides_state, а
   прямой путь — _portion_parts → parse_known — требовал непустое.
   Прямое попрание требований 2/3: пользователь не обязан «добывать»
   причину вопросом — высказывание учит с первой встречи.

2. ВЫРОЖДЕННЫЕ ОСНОВЫ ИЗ 2 БУКВ («оса»/«осы») НЕ СЛЫШАЛИСЬ ПАДЕЖАМИ.
   «оса это насекомое» → «что такое осы» — запасной отказ (1 из 1):
   корзина кратких форм молчала (BRIEF_BASE=3), корень stem окончания
   «а»/«ы» не режет (остаток «ос» короче MIN_STEM). Честный остаток
   ревизии 67, зафиксированный в планах.

Запуск ДО правок: python tools/probe271_before.py — падения по
обоим разрывам; ПОСЛЕ правок — все измерения зелёные (проверка
этапа tools/stage271_check.py держит поведение навсегда).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import flat, repl_learn  # noqa: E402

FAILS = []


def _check(name, ok, detail=""):
    mark = "[ OK ]" if ok else "[FAIL]"
    print("{} {} {}".format(mark, name, detail))
    if not ok:
        FAILS.append(name)


def _fresh():
    from agi.core.state import AppState

    return AppState(ram=True)


def probe_cause_objectless() -> None:
    """Разрыв 1: причина бесхвостой связи в прямом высказывании."""
    state = _fresh()
    repl_learn("камень падает вниз", state)
    repl_learn("перо падает вниз", state)   # связь «падает» родилась
    reply = repl_learn("камень падает потому что земля тянет", state)
    _check("71-причина: прямое высказывание — не запасной отказ",
           "нечего ответить" not in flat(reply[0]),
           flat(reply[0])[:80])
    _check("71-причина: причина записана в память",
           state.memory.get_fact("камень падает потому что земля тянет")
           == "земля тянет", str(state.memory.items())[:90])
    answer = repl_learn("почему камень падает", state)
    _check("71-причина: вопрос «почему» отвечает причиной",
           "потому что" in flat(answer[0]) and "земля тянет" in flat(answer[0]),
           flat(answer[0])[:80])
    # чистота ключа: двойных пробелов нет
    _check("71-причина: ключ без двойных пробелов",
           all("  " not in key for key, _v in state.memory.items()),
           str([k for k, _v in state.memory.items() if "  " in k]))


def probe_degenerate_forms() -> None:
    """Разрыв 2: вырожденные основы из 2 букв падежами не слышатся."""
    state = _fresh()
    repl_learn("оса это насекомое", state)
    answer = repl_learn("что такое осы", state)
    _check("71-осы: вопрос падежом находит знание «оса»",
           "насекомое" in flat(answer[0]), flat(answer[0])[:90])
    # морфология: чужие вырожденные хвосты корзины не получают
    from agi.core import morph

    _check("71-морфология: «оса»/«осы» — одна вырожденная корзина",
           morph.brief_basket("оса") is not None
           and morph.brief_basket("оса") == morph.brief_basket("осы"),
           "{} / {}".format(morph.brief_basket("оса"),
                            morph.brief_basket("осы")))
    _check("71-морфология: «осёл» — своя корзина, не «оса»",
           morph.brief_basket("осёл") != morph.brief_basket("оса"),
           "{} / {}".format(morph.brief_basket("осёл"),
                            morph.brief_basket("оса")))
    _check("71-морфология: однобуквенный обрывок — честно None",
           morph.brief_basket("я") is None and morph.brief_basket("о") is None)


def main() -> int:
    probe_cause_objectless()
    probe_degenerate_forms()
    print()
    if FAILS:
        print("ПАДЕНИЙ ДО ПРАВОК: {}".format(len(FAILS)))
        return 1
    print("Пробы зелёные — правка уже жива.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
