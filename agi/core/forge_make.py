# -*- coding: utf-8 -*-
"""Кузница: сборка чертежа способности — программа -> модуль (этап 426).

Гигиена по методике (прецедент — synmake этапа 158: сборщик чертежа
синтеза): forge_search находит программу (цепочку шагов общего
языка с константами), этот модуль собирает по ней НАСТОЯЩИЙ
Python-модуль кирпичика — с solve-цепочкой, протоколом ветви
(ask/render — тот же, что у синтезированных способностей: предмет
до двоеточия, голая форма, стволы повелений — прецеденты этапов
311/325/326/345/350 переиспользованы дословно) и таблицей проверок
(сами примеры + два распознавания — как у synmake.build). Песочница
(sandbox.make) пишет файл, прогоняет проверки и принимает способность
той же петлёй, что и чертежи, — монтаж ветвей опыта, летопись,
снятие не-умений достаются кузнице БЕЗ новых механизмов.

КОД ШАГОВ — из единого источника forge_lang.CODE: строка исходника
примитива исполняется живой функцией языка И едет в модуль без
изменений (совпадение в принципе, не по проверке — прецедент
blueprint.probe этапа 137). solve собирается выражением цепочки:
человек видит программу как настоящий Python.

Кирпичики модуля (по методике: вход, выход, функция):

- _steps_literal(steps) -> литерал STEPS для модуля;
- _expression(steps) -> цепочка вызовов «_склей(_длиннее(...))»;
- build(subject, steps, examples) -> Blueprint чертежа способности.

Модуль — чистый производитель кода из данных: знает язык кузницы
и чертёж; ни про фразу, ни про состояние он не знает.
"""
from __future__ import annotations

from typing import List, Tuple

from .forge_lang import CODE as _PRIM_CODE
from .forge_lang import _PREAMBLE


def _const_literal(consts: Tuple[int, ...]) -> str:
    """Константы шага литералом кортежа: (2,) -> '(2,)', () -> '()'."""
    if not consts:
        return "()"
    return "({},)".format(", ".join(str(one) for one in consts))


def _steps_literal(steps) -> str:
    """Литерал STEPS: (("слова", ()), ("длиннее", (2,))) — форма
    шагов сохранена для интроспекции и реестра. ЭТАП 427: константы —
    ВСЕГДА кортеж (прежде одиночная писалась скаляром — STEPS в
    модуле был невалиден как данные, бутстрап не мог его прочесть)."""
    parts = []
    for name, consts in steps:
        parts.append('("{}", {})'.format(name, _const_literal(consts)))
    return "({},)".format(", ".join(parts)) if len(parts) == 1 \
        else "({})".format(", ".join(parts))


def _expression(steps) -> str:
    """Цепочка вызовов программы: «слова -> длиннее 2» ->
    «длиннее(слова(x), 2)» — solve одной строкой настоящего Python.

    Имена примитивов в модуле совпадают с именами языка (код шага —
    единый источник forge_lang.CODE: функция называется как шаг).
    Константы распаковываются в аргументы вызова (2,) -> 2 —
    единый источник формы с _const_literal не делится: литерал
    STEPS — кортеж (данные интроспекции), вызов — аргументы."""
    expression = "x"
    for name, consts in steps:
        call = "{}({})".format(name, expression)
        if consts:
            call = "{}({}, {})".format(
                name, expression,
                ", ".join(str(one) for one in consts))
        expression = call
    return expression


def _prims_of(steps) -> str:
    """Код использованных примитивов (только они — модуль лёгок)."""
    seen = []
    for name, _consts in steps:
        if name not in seen:
            seen.append(name)
    return "\n\n".join(_PRIM_CODE[name] for name in seen)


def build(subject: str, steps, examples: List[Tuple[str, str]]):
    """Собирает чертёж способности кузницы: Blueprint.

    Программа — шаги общего языка с константами (форма, которую нашёл
    поиск). Таблица проверок — сами примеры (render) + два
    распознавания ask (двоеточие и голая форма — та же мастер-копия,
    что у synmake.build: способность обязана воспроизводить примеры
    всегда). Псевдоним-тема — предмет без глагола (cantdo.ask_subject,
    прецедент этапа 312): принятие снимает спрос того же ключа, каким
    его копит реестр не-умений.
    """
    from . import cantdo  # лениво: ворота темы, цикл порвать нельзя
    from .blueprint import Blueprint

    code = _TEMPLATE
    code = code.replace("@subject@", subject)
    code = code.replace("@steps@", _steps_literal(steps))
    code = code.replace("@preamble@", _PREAMBLE.strip("\n"))
    code = code.replace("@prims@", _prims_of(steps))
    code = code.replace("@solve@", _expression(steps))
    code = code.replace("@ask@", '"{}: {}"'.format(
        subject, examples[0][0]))
    code = code.replace("@ask_expected@", repr((examples[0][0],)))
    checks = [("render", (given,), expected) for given, expected in examples]
    checks.append(("ask", ('{}: {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    checks.append(("ask", ('{} {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    theme = cantdo.ask_subject(subject)
    aliases = () if not theme or theme == subject else (theme,)
    return Blueprint(subject, aliases, code, tuple(checks),
                     example=examples[0][0])


# Шаблон модуля способности кузницы: маркер первой строки (правило
# песочницы: монтируются только СВОИ файлы), протокол ask/render —
# дословно протокол синтезированных способностей (этапы 156/311/326/
# 350: предмет до двоеточия узнаётся в любой записи, голая форма
# «предмет вход» — та же просьба, чистка входа валютой примеров).
_TEMPLATE = '''# мой кирпичик: @subject@ (кузница — нашла поиском на общем языке, этап 426)
"""@subject@: способность кузницы, найденная поиском из примеров.

Этот модуль написан самой системой (Агни): человек дал примеры
«вход = ответ», кузница перебрала композиции примитивов общего
языка (строки / числа / списки — forge_lang, этап 426) и приняла
цепочку, воспроизводящую все примеры, свежую пару и различитель
проб. Файл — артефакт научения: переживает перезапуск (реестр
data/forge.json), править руками его не нужно.

Формат просьбы: «@subject@: вход» — теми же словами, какими учили.
Программа: solve = @solve@
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

SUBJECT = "@subject@"

# Кузница: у способности есть программа общего языка (не имена
# кирпичей синтеза — своя форма, свой реестр).
FORGE = True

# Программа способности (найдена поиском кузницы): шаги с константами.
STEPS = @steps@

@preamble@

@prims@


def solve(x):
    """Программа способности: цепочка шагов общего языка."""
    return @solve@


def forge_apply(material: str) -> Optional[str]:
    """Программа к материалу: ответ / None (вход неприменим).

    Дверь свободного применения (synapply): синтезированные
    способности разворачиваются PROGRAM синтеза, кузничные —
    этой функцией; None — честное молчание, без выдумок.
    """
    value = solve(material)
    return _текст(value) if value is not None else None


def ask(phrase: str) -> Optional[Tuple[str]]:
    """Узнаёт просьбу своего предмета: (вход,) / None.

    Протокол синтезированных способностей (этапы 156/311/326/350),
    переиспользован дословно: предмет — до двоеточия (в любой записи,
    стволом повеления), вход — после (регистр честно хранится, знаки
    чистятся валютой примеров); голая форма «предмет вход» — та же
    просьба; учёба («предмет: пример = ответ») фразой с « = »
    просьбой не считается.
    """
    parts = re.split(r"[:：]", phrase, maxsplit=1)
    if len(parts) == 2:
        if " = " in parts[1]:
            return None
        left = " ".join(re.sub(r"[^\\w\\s]", " ", parts[0].lower()).split())
        if not _same_request(left, SUBJECT):
            return None
        given = " ".join(parts[1].split())
        return (given,) if given else None
    flat = " ".join(re.sub(r"[^\\w\\s]", " ", phrase).split())
    words = flat.split()
    take = len(SUBJECT.split())
    if len(words) <= take:
        return None
    head = " ".join(words[:take]).lower()
    if not _same_request(head, SUBJECT):
        return None
    raw_words = phrase.split()
    cut = None
    seen = 0
    for index, word in enumerate(raw_words):
        seen += len(re.sub(r"[^\\w\\s]", " ", word).split())
        if seen == take:
            cut = index + 1
            break
        if seen > take:
            break  # граница внутри слова — прежняя чистка
    tail = " ".join(raw_words[cut:]) if cut is not None \\
        else " ".join(words[take:])
    given = _clean_input(tail)
    return (given,) if given else None


# Повелительные хвосты — омонимы одного ствола (этап 326).
_IMPER_TAILS = ("й", "и", "ь")


def _clean_input(tail: str) -> str:
    """Чистка входа голой формы ВАЛЮТОЙ ПРИМЕРОВ (этап 350).

    Та же функция, что чистка сторон примеров (synparse 338/350):
    внутренние цепочки знаков между знаками слова — МАТЕРИАЛ,
    знак у пробела и на краю — пунктуация человека. Одна валюта
    у учёбы и применения — иначе монтаж краснеет на проверке ask.
    """
    tail = re.sub(r"(?<!\\w)\\.|\\.(?!\\w)", " ", tail)
    out = []
    index = 0
    while index < len(tail):
        ch = tail[index]
        if ch.isspace() or ch in "-+." or ch.isalnum() or ch == "_":
            out.append(ch)
            index += 1
            continue
        end = index
        while end < len(tail) and not (
                tail[end].isspace() or tail[end] in "-+."
                or tail[end].isalnum() or tail[end] == "_"):
            end += 1
        inner = index > 0 and end < len(tail) \\
            and (tail[index - 1].isalnum() or tail[index - 1] == "_") \\
            and (tail[end].isalnum() or tail[end] == "_")
        out.append(tail[index:end] if inner else " ")
        index = end
    return " ".join("".join(out).split())


def _stem(text: str) -> str:
    """Предмет со стволом головы-повеления («вырежи» -> «выреж»)."""
    words = text.split()
    if not words:
        return ""
    head = words[0]
    if len(head) > 3 and head.endswith(_IMPER_TAILS):
        head = head[:-1]
    return " ".join([head] + words[1:])


def _same_request(left: str, right: str) -> bool:
    """Один предмет просьбы: головы-повеления — стволами."""
    return _stem(left) == _stem(right)


def render(given: str) -> str:
    """Ответ способности: программа, применённая к входу.

    Непригодный вход честно возвращается как есть (способность
    не выдумывает результат) — проверочные примеры всегда сходятся.
    """
    result = forge_apply(given)
    return result if result is not None else given
'''
