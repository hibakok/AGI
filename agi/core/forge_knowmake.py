# -*- coding: utf-8 -*-
"""Кузница: сборка знание-программ — снимок + живая таблица (этап 468).

Вынесено из forge_make гигиеной потолка 500 строк (прецедент —
forge_templates из forge_make, этап 434; forge_make дорос до 596
строк блоком знание-сборки этапа 468).

ЗНАНИЕ КАК ТИП В ПЕРЕБОРЕ (фронт «единая петля роста», шаг 4 части
15): программа цепочки может нести шаг «отбор_класса» — слова
входа, чей класс в таблице знания равен константе, остаются
списком (дальше — любые шаги языка: фильтр, счёт, переворот).
Такой модуль собирается ПРОИЗВОДНЫМ шаблоном от плоского TEMPLATE
(мастер-копия протокола одна — решение этапа 434; меняются только
solve-шов знания и шапка):

- KNOWLEDGE = True — дверь применения (synapply) передаёт ЖИВУЮ
  таблицу вторым аргументом forge_apply/solve;
- «знание = <снимок>» — глобал модуля стартует снимком слов
  ПРИМЕРОВ (та же валюта, что форма 462: модуль проверяется на
  своей логике, файл не растёт вместе с памятью фактов);
- solve(x, таблица) — без таблицы честное молчание (None):
  знание не выдумывается; render без таблицы — молчание, НЕ эхо
  (эхо для знания — ложь о своей способности; паттерн 462):
  ветвь опыта молчит в живой речи, отвечает дверь применения с
  живой таблицей — новый факт виден способности сразу.

Кирпичики модуля (по методике: вход, выход, функция):

- knowledge_template() -> шаблон модуля знание-программы;
- build_with_knowledge(subject, steps, examples, knowledge)
  -> Blueprint — чертёж со снимком и флагом KNOWLEDGE.

Модуль — чистый производитель кода из данных: знает шаблон
кузницы и снимок; ни про фразу, ни про состояние он не знает.
"""
from __future__ import annotations

from typing import List, Tuple

from .forge_templates import TEMPLATE
from .forge_lang import _PREAMBLE


def _knowledge_template() -> str:
    """Шаблон модуля знание-программы на основе TEMPLATE (мастер-копия
    протокола одна — решение этапа 434; меняются только solve-шов
    знания и шапка)."""
    code = TEMPLATE
    code = code.replace(
        "(кузница — нашла поиском на общем языке, этап 426)",
        "(кузница — нашла поиском на общем языке с ЖИВЫМ ЗНАНИЕМ, "
        "этап 468)")
    code = code.replace(
        "@subject@: способность кузницы, найденная поиском из примеров.",
        "@subject@: способность кузницы над живым знанием "
        "(композиция «отбор_класса» с шагами языка).")
    code = code.replace(
        "цепочку, воспроизводящую все примеры, свежую пару и различитель\n"
        "проб.",
        "цепочку, воспроизводящую все примеры, свежую пару и различитель\n"
        "проб; шаг «отбор_класса» читает классы слов из ЖИВОЙ таблицы\n"
        "знания (факты «X это Y»).")
    # Шов знания (паттерн 462): solve честно молчит без таблицы
    # (словарь-аргумент), render без таблицы — молчание, НЕ эхо
    # (эхо для знания — ложь о своей способности); ветвь опыта
    # молчит в живой речи, отвечает дверь применения (synapply)
    # с ЖИВОЙ таблицей — новый факт виден способности сразу.
    code = code.replace(
        "def solve(x):\n"
        "    \"\"\"Программа способности: цепочка шагов общего языка.\"\"\"\n"
        "    return @solve@",
        "def solve(x, знание_таблица=None):\n"
        "    \"\"\"Программа способности: цепочка шагов общего языка;\n"
        "    шаг «отбор_класса» читает переданную таблицу знания\n"
        "    (живую — дверь применения; снимок — проверки чертежа).\n"
        "    Без таблицы — честное молчание: знание не выдумывается.\"\"\"\n"
        "    global знание\n"
        "    if not isinstance(знание_таблица, dict):\n"
        "        return None\n"
        "    знание = знание_таблица\n"
        "    return @solve@")
    # Дверь применения (synapply) передаёт живую таблицу вторым
    # аргументом (флаг KNOWLEDGE); проверки зовут render со снимком.
    code = code.replace(
        "def forge_apply(material: str) -> Optional[str]:",
        "def forge_apply(material: str, знание_живое=None) "
        "-> Optional[str]:")
    code = code.replace(
        "    value = solve(material)\n"
        "    return _текст(value) if value is not None else None",
        "    value = solve(material, знание_живое)\n"
        "    return _текст(value) if value is not None else None")
    code = code.replace(
        "def render(given: str) -> str:",
        "def render(given: str, знание=None) -> Optional[str]:")
    code = code.replace(
        "    result = forge_apply(given)\n"
        "    return result if result is not None else given",
        "    # ЭТАП 468: без таблицы — честное молчание (не эхо):\n"
        "    # живая речь идёт дверью применения с живым знанием.\n"
        "    result = forge_apply(given, знание)\n"
        "    return result")
    return code


def _const_literal(consts: Tuple[int, ...]) -> str:
    """Константы шага литералом кортежа: (2,) -> '(2,)', () -> '()'."""
    if not consts:
        return "()"
    return "({},)".format(", ".join(repr(one) for one in consts))


def _steps_literal(steps) -> str:
    """Литерал STEPS (та же форма, что forge_make._steps_literal)."""
    parts = []
    for name, consts in steps:
        parts.append('("{}", {})'.format(name, _const_literal(consts)))
    return "({},)".format(", ".join(parts)) if len(parts) == 1 \
        else "({})".format(", ".join(parts))


def _expression(steps) -> str:
    """Цепочка вызовов программы (та же форма, что forge_make)."""
    expression = "x"
    for name, consts in steps:
        call = "{}({})".format(name, expression)
        if consts:
            call = "{}({}, {})".format(
                name, expression,
                ", ".join(repr(one) for one in consts))
        expression = call
    return expression


def _prims_of(steps) -> str:
    """Код использованных примитивов (живой forge_lang.CODE — 458)."""
    from . import forge_lang

    seen = []
    for name, _consts in steps:
        if name not in seen:
            seen.append(name)
    return "\n\n".join(forge_lang.CODE[name] for name in seen)


def build_with_knowledge(subject: str, steps,
                         examples: List[Tuple[str, str]], knowledge):
    """Чертёж знание-программы: снимок слов примеров вшит, живая
    таблица — аргументом solve (дверь synapply по флагу KNOWLEDGE).

    Снимок — та же валюта, что форма 462 (forge_knowledge._snapshot):
    слова примеров с их классами; проверки render зовутся со снимком
    (модуль проверяется на СВОЕЙ логике), применение живой речи —
    с полной таблицей. Модуль самодостаточен (правило 158): снимок
    вшит данными, знание приходит ЗНАЧЕНИЕМ, не импортом.
    """
    from . import cantdo
    from .blueprint import Blueprint
    from .forge_knowledge import _snapshot

    snapshot = _snapshot(examples, knowledge)
    code = _knowledge_template()
    code = code.replace("@subject@", subject)
    # Шов снимка ВСТАВЛЯЕТСЯ ДО подстановки @steps@ (маркер блока
    # содержит @steps@ внутри — иначе он уже съеден и флаг KNOWLEDGE
    # не попадает в модуль; находка отладки пробы ПОСЛЕ, сцена Г).
    code = code.replace(
        "STEPS = @steps@",
        "STEPS = @steps@\n\n"
        "# Знание-шаг в программе: дверь применения передаёт ЖИВУЮ\n"
        "# таблицу (synapply, флаг KNOWLEDGE); проверки чертежа зовут\n"
        "# render со снимком слов примеров — модуль проверяется на\n"
        "# своей логике, файл не растёт вместе с памятью фактов.\n"
        "KNOWLEDGE = True\n"
        "знание = @snapshot@")
    code = code.replace("@steps@", _steps_literal(steps))
    code = code.replace("@preamble@", _PREAMBLE.strip("\n"))
    code = code.replace("@prims@", _prims_of(steps))
    code = code.replace("@solve@", _expression(steps))
    code = code.replace("@snapshot@", repr(snapshot))
    code = code.replace("@ask@", '"{}: {}"'.format(
        subject, examples[0][0]))
    checks = [("render", (given, snapshot), expected)
              for given, expected in examples]
    checks.append(("ask", ('{}: {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    checks.append(("ask", ('{} {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    theme = cantdo.ask_subject(subject)
    aliases = () if not theme or theme == subject else (theme,)
    return Blueprint(subject, aliases, code, tuple(checks),
                     example=examples[0][0])
