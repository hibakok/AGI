# -*- coding: utf-8 -*-
"""Сборка чертежа синтезированной способности: программа -> модуль (этапы 156–158, 164).

Гигиена лимита строк методики (прецедент — blueprint.py из blueprints.py,
этап 130): synthesis.py упёрся в потолок 500 строк ростом этапа 158
(словарь поиска и бутстрап), сборщик чертежа переезжает сюда без
изменения смысла. build(subject, program, examples) пишет код модуля
подстановками из кодов кирпичей (шаблон _CODE) и таблицу проверок —
сами примеры; программа — врождённые имена (найденные способности
разворачиваются ДО сборки, синтезом — модуль самодостаточен).

Этап 164 — ветвление: программа может быть ДЕРЕВОМ выбора
«(условие, ветвь-да, ветвь-нет)». Дерево пишется в модуль ВЛОЖЕННЫМ
литералом PROGRAM (как нашла его — так и хранит: человеку виден
смысл), исполнение — рекурсивный _run, зеркальный synbranch.apply:
кортеж из трёх кортежей — выбор по суждению условия, кортеж строк —
линейная композиция. Линейные программы пишутся прежним списком имён
(код модуля один на все формы программ).

Модуль знает кирпичи (synbricks) и чертёж (blueprint); ни про фразу,
ни про состояние он не знает — чистый производитель кода из данных.
"""
from __future__ import annotations

from typing import List, Tuple

from .synbricks import BRICKS


def _quoted(name: str) -> str:
    """Имя кирпича строковым литералом: «длина» -> '\"длина\"'."""
    return '"{}"'.format(name)


def _tuple_literal(items) -> str:
    """Кортеж строковых литералов: ('\"а\"', '\"б\"') — как Python."""
    return "({},)".format(", ".join(_quoted(name) for name in items)) \
        if len(items) == 1 else \
        "({})".format(", ".join(_quoted(name) for name in items))


def _literal(node) -> str:
    """Литерал узла программы: имя / линейный кортеж / дерево выбора.

    Дерево — «(условие, да, нет)», где каждая сторона — свой литерал:
    линейная сторона обязана быть кортежем ДВУХ форм — одноэлементная
    пишется с запятой ('(\"имя\",)' — иначе Python свернул бы её
    в скобки вокруг строки и дерево потеряло бы ветви); многоэлементная
    — кортеж имён. Форма литерала — та же форма, что нашёл поиск.
    """
    if isinstance(node, str):
        return _quoted(node)
    if (isinstance(node, (tuple, list)) and len(node) == 3
            and all(isinstance(side, (tuple, list)) for side in node)):
        return "({}, {}, {})".format(_literal(node[0]),
                                     _literal(node[1]),
                                     _literal(node[2]))
    return _tuple_literal(node)


def _steps(program) -> str:
    """Подстановка @steps@: ПОЛНЫЙ литерал PROGRAM (со скобками).

    Линейная программа — кортеж имён ('\"переворот\",' — формат
    прежних версий, файлы на диске совместимы); дерево — литерал
    дерева целиком: PROGRAM сам является деревом (без обёрток —
    program_of песочницы возвращает его как есть, бутстрак этапа 158
    видит настоящую программу).
    """
    if (isinstance(program, (tuple, list)) and len(program) == 3
            and all(isinstance(side, (tuple, list)) for side in program)):
        return _literal(program)
    return _tuple_literal(program)


def _names(program) -> List[str]:
    """Все имена кирпичей программы (в порядке встречи, без повторов).

    Дерево обходится вглубь: условие, ветвь-да, ветвь-нет; имена —
    для словаря BRICKS модуля (каждый кирпич программы обязан иметь
    свою функцию, линейные и ветвящиеся программы — один словарь).
    """
    found: List[str] = []

    def _walk(node) -> None:
        if isinstance(node, str):
            if node not in found:
                found.append(node)
            return
        for side in node:
            _walk(side)

    if (isinstance(program, tuple) and len(program) == 3
            and all(isinstance(side, tuple) for side in program)):
        for side in program:
            _walk(side)
    else:
        for name in program:
            _walk(name)
    return found


def build(subject: str, program, examples: List[Tuple[str, str]]):
    """Собирает чертёж синтезированной способности: Blueprint.

    Программа — врождённые имена (найденные способности разворачивает
    flatten ДО сборки — этап 158: модуль несёт только врождённые
    кирпичи и самодостаточен, PROGRAM монтированного модуля всегда
    базовый); дерево выбора (этап 164) пишется вложенным литералом.
    Код модуля-кирпичика пишется подстановками (.replace, не .format —
    прецедент чертежей: в коде есть свои скобки) из кодов кирпичей
    композиции: ask узнаёт просьбу по предмету до двоеточия (тот же
    формат, каким учили) — и с этапа 311 ГОЛОЙ формой «предмет вход»
    (граница 4 пробы 309/310), render применяет программу к входу.
    Таблица проверок — сами примеры + две проверки распознавания
    (двоеточие и голая форма; мастер-копия: способность обязана
    воспроизводить примеры всегда, как врождённые проверки чертежей).
    """
    from .blueprint import Blueprint

    code = _CODE
    code = code.replace("@subject@", subject)
    code = code.replace("@steps@", _steps(program))
    code = code.replace("@bricks@", "\n".join(
        '    "{}": {},'.format(name, BRICKS[name][1])
        for name in _names(program)))
    code = code.replace("@ask@", '("{}: {}")'.format(
        subject, examples[0][0]))
    code = code.replace("@ask_expected@", repr((examples[0][0],)))
    checks = [("render", (given,), expected) for given, expected in examples]
    checks.append(("ask", ('{}: {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    # ЭТАП 311: голая форма «предмет вход» — в мастер-копии проверок
    # рядом с двоеточием (распознавание обязано жить всегда).
    checks.append(("ask", ('{} {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    return Blueprint(subject, (subject,), code, tuple(checks),
                     example=examples[0][0])


# Шаблон кода синтезированного кирпичика (протокол текстовых
# кирпичиков: SUBJECT-маркер, ask/render; @subject@, @steps@,
# @bricks@, @ask@, @ask_expected@ подставляются .replace-ами).
# Этап 164: PROGRAM может быть ДЕРЕВОМ выбора — кортеж из трёх
# кортежей «(условие, ветвь-да, ветвь-нет)»; _run рекурсивно
# разбирает обе формы (зеркально поиску: как нашла — так исполняет).
_CODE = '''# -*- coding: utf-8 -*-
# мой кирпичик: @subject@ (синтезировала сама поиском — этап 156)
"""@subject@: способность, найденная поиском из примеров.

Этот модуль написан самой системой (Агни): человек дал примеры
(«вход = ответ»), я перебрала композиции своих кирпичей и приняла
ту, что воспроизводит все примеры. Чертежа у этой способности
не было — программа найдена поиском, а не подставлена в шаблон.
Файл — артефакт научения: переживает перезапуск (реестр
data/synthesis.json), править руками его не нужно.

Формат просьбы: «@subject@: вход» — теми же словами, какими учили.
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

SUBJECT = "@subject@"

# Программа способности (найдена поиском): имена по порядку —
# линейная композиция; или кортеж из трёх кортежей «(условие,
# ветвь-да, ветвь-нет)» — выбор ветви по суждению предиката
# (этап 164: ветвление в синтезе).
PROGRAM = @steps@

# Словарь кирпичей программы: имя -> функция одной операции.
BRICKS = {
@bricks@
}


def _run(program, value):
    """Исполняет программу на входе: результат / None.

    Дерево выбора: условие судит вход («да»/«нет»), исполнение
    уходит в выбранную ветвь (ветвь тоже может быть деревом);
    линейный кортеж — композиция узлов по порядку: имя — кирпич,
    кортеж — подпрограмма (рекурсивно; зеркально synbranch.apply —
    как нашла, так и исполняет). None внутри — программа неприменима,
    результат не выдумывается.
    """
    if (isinstance(program, tuple) and len(program) == 3
            and all(isinstance(side, tuple) for side in program)):
        condition, yes, no = program
        verdict = _run(condition, value)
        if verdict == "да":
            return _run(yes, value)
        if verdict == "нет":
            return _run(no, value)
        return None  # условие неприменимо — не выдумываем результат
    current = value
    for node in program:
        current = (_run(node, current) if isinstance(node, tuple)
                   else BRICKS[node](current))
        if current is None:
            return None
    return current


def _apply(value: str) -> Optional[str]:
    """Применяет программу к входу: результат / None."""
    return _run(PROGRAM, value)


def ask(phrase: str) -> Optional[Tuple[str]]:
    """Узнаёт просьбу своего предмета: (вход,) / None.

    Предмет — до двоеточия (теми же словами, какими учили);
    сравнение в нижнем регистре, знаки (включая дефис «по-своему»)
    убираются — тот же смысл, что у text.normalize синтеза: предмет,
    которым учили, обязан узнаваться в любой записи (находка
    этапа 164: дефис в предмете выкидывался фильтром isalnum,
    «прочитай по-своему: кот кот» не узнавался после учёбы).
    Вход — после двоеточия, регистр ЧЕСТНО СОХРАНЯЕТСЯ: программа
    «строчными» обязана видеть «МИР», чтобы ответить «мир» (валюта
    примеров этапа 156: чистятся знаки, не регистр). Учёба («предмет:
    пример = ответ, …») фразой с «=» не узнаётся: это примеры,
    а не просьба вычислить.
    ЭТАП 311 (граница 4 пробы 309/310, живая проба ДО кода —
    tools/probe311_before.py, сцена А): ГОЛАЯ форма «предмет вход»
    (двоеточия нет) — «посчитай буквы солнце» и «посчитай буквы
    солнце = ?» — та же просьба без двоеточия: человек не выбирает
    форму по правилам программы; предмет узнаётся в любой записи,
    вход после предмета, регистр входа честно сохраняется,
    знаки «= ?» чистятся той же валютой.
    """
    parts = re.split(r"[:：]", phrase, maxsplit=1)
    if len(parts) == 2:
        if " = " in parts[1]:
            return None
        left = " ".join(re.sub(r"[^\\w\\s]", " ", parts[0].lower()).split())
        if left != SUBJECT:
            return None
        given = " ".join(parts[1].split())
        return (given,) if given else None
    # ЭТАП 311: голая форма — предмет теми же словами, вход после
    # него («солнце = ?» чистится до «солнце»); предмет без входа
    # и чужой предмет — честное None.
    flat = " ".join(re.sub(r"[^\\w\\s]", " ", phrase).split())
    if not flat.lower().startswith(SUBJECT + " "):
        return None
    given = flat[len(SUBJECT):].strip()
    return (given,) if given else None


def render(given: str) -> str:
    """Ответ способности: программа, применённая к входу.

    Непригодный вход честно возвращается как есть (способность
    не выдумывает результат) — проверочные примеры всегда сходятся.
    """
    result = _apply(given)
    return result if result is not None else given
'''
