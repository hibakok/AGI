# -*- coding: utf-8 -*-
"""Сборка чертежа синтезированной способности: программа -> модуль (этапы 156–158).

Гигиена лимита строк методики (прецедент — blueprint.py из blueprints.py,
этап 130): synthesis.py упёрся в потолок 500 строк ростом этапа 158
(словарь поиска и бутстрап), сборщик чертежа переезжает сюда без
изменения смысла. build(subject, program, examples) пишет код модуля
подстановками из кодов кирпичей (шаблон _CODE) и таблицу проверок —
сами примеры; программа — врождённые имена (найденные способности
разворачиваются ДО сборки, синтезом — модуль самодостаточен).

Модуль знает кирпичи (synbricks) и чертёж (blueprint); ни про фразу,
ни про состояние он не знает — чистый производитель кода из данных.
"""
from __future__ import annotations

from typing import List, Tuple

from .synbricks import BRICKS


def build(subject: str, program: Tuple[str, ...],
          examples: List[Tuple[str, str]]):
    """Собирает чертёж синтезированной способности: Blueprint.

    Программа — врождённые имена (найденные способности разворачивает
    flatten ДО сборки — этап 158: модуль несёт только врождённые
    кирпичи и самодостаточен, PROGRAM монтированного модуля всегда
    базовый). Код модуля-кирпичика пишется подстановками (.replace,
    не .format — прецедент чертежей: в коде есть свои скобки) из
    кодов кирпичей композиции: ask узнаёт просьбу по предмету до
    двоеточия (тот же формат, каким учили), render применяет
    программу к входу. Таблица проверок — сами примеры + одна
    проверка распознавания (мастер-копия: способность обязана
    воспроизводить примеры всегда, как врождённые проверки чертежей).
    """
    from .blueprint import Blueprint

    code = _CODE
    code = code.replace("@subject@", subject)
    code = code.replace("@steps@", ", ".join(
        '"{}"'.format(name) for name in program))
    code = code.replace("@bricks@", "\n".join(
        '    "{}": {},'.format(name, BRICKS[name][1])
        for name in program))
    code = code.replace("@ask@", '("{}: {}")'.format(
        subject, examples[0][0]))
    code = code.replace("@ask_expected@", repr((examples[0][0],)))
    checks = [("render", (given,), expected) for given, expected in examples]
    checks.append(("ask", ('{}: {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    return Blueprint(subject, (subject,), code, tuple(checks),
                     example=examples[0][0])


# Шаблон кода синтезированного кирпичика (протокол текстовых
# кирпичиков: SUBJECT-маркер, ask/render; @subject@, @steps@,
# @bricks@, @ask@, @ask_expected@ подставляются .replace-ами).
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

# Программа способности: кирпичи по порядку (найдена поиском).
PROGRAM = (@steps@,)

# Словарь кирпичей программы: имя -> функция одной операции.
BRICKS = {
@bricks@
}


def _apply(value: str) -> Optional[str]:
    """Применяет программу к входу: результат / None."""
    current = value
    for name in PROGRAM:
        current = BRICKS[name](current)
        if current is None:
            return None
    return current


def ask(phrase: str) -> Optional[Tuple[str]]:
    """Узнаёт просьбу своего предмета: (вход,) / None.

    Предмет — до двоеточия (теми же словами, какими учили);
    сравнение в нижнем регистре (предмет — слова, регистр речи
    не смысл). Вход — после двоеточия, регистр ЧЕСТНО СОХРАНЯЕТСЯ:
    программа «строчными» обязана видеть «МИР», чтобы ответить
    «мир» (валюта примеров этапа 156: чистятся знаки, не регистр).
    Учёба («предмет: пример = ответ, …») фразой с «=» не узнаётся:
    это примеры, а не просьба вычислить.
    """
    parts = re.split(r"[:：]", phrase, maxsplit=1)
    if len(parts) != 2 or " = " in parts[1]:
        return None
    left = " ".join(
        word for word in parts[0].lower().split() if word.isalnum())
    if left != SUBJECT:
        return None
    given = " ".join(parts[1].split())
    return (given,) if given else None


def render(given: str) -> str:
    """Ответ способности: программа, применённая к входу.

    Непригодный вход честно возвращается как есть (способность
    не выдумывает результат) — проверочные примеры всегда сходятся.
    """
    result = _apply(given)
    return result if result is not None else given
'''