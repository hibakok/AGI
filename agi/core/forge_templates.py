# -*- coding: utf-8 -*-
"""Кузница: шаблоны сгенерированных модулей способностей (этап 434).

Вынесены из forge_make гигиеной потолка 500 строк (файл с тремя
шаблонами перерос потолок — прецедент: тексты ответов вынесены
в forge_text). Шаблоны — ЧИСТЫЕ ДАННЫЕ (строки с окошками @...@):
сборщик (forge_make) подставляет предмет, программу, примитивы
и проверки; сами шаблоны ни про что не знают.

Три формы языка — три шаблона:

- TEMPLATE — плоская цепочка (этап 426);
- BRANCH_TEMPLATE — развилка «если судья: да-шаги, иначе: нет-шаги»
  (этап 428);
- EACH_TEMPLATE — поэлементная форма «каждый» (этап 434).

Протокол ask/render у всех один (мастер-копия протокола — плоский
шаблон этапа 426, дословно переиспользован): предмет до двоеточия,
голая форма «предмет вход», чистка входа валютой примеров.
"""
from __future__ import annotations

EACH_TEMPLATE = '''# мой кирпичик: @subject@ (кузница — поэлементная форма «каждый», найденная поиском на общем языке, этап 434)
"""@subject@: способность кузницы — поэлементная форма языка.

Этот модуль написан самой системой (Агни): человек дал примеры
«вход = ответ», кузница свела каждый элемент входа к его части
ответа (само сопоставление, без ключевых слов) и нашла внутреннюю
программу элемента поиском на общем языке (строки / числа /
списки — forge_lang). Файл — артефакт научения: переживает
перезапуск (реестр data/forge.json), править руками его не нужно.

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

# Поэлементная форма (этап 434): [«каждый», разбить, внутренние, собрать].
STEPS = @steps@

@preamble@

@prims@


def solve(x):
    """Программа способности: к каждому элементу — внутренние шаги."""
    out = []
    for w in @split_call@:
        one = @inner_chain@
        if one is None:
            return None
        out.append(one)
    return @join_call@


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

BRANCH_TEMPLATE = '''# мой кирпичик: @subject@ (кузница — развилка, найденная поиском на общем языке, этап 428)
"""@subject@: способность кузницы — развилка (условное исполнение).

Этот модуль написан самой системой (Агни): человек дал примеры
«вход = ответ», кузница нашла развилку («если <суждение>: <работа>,
иначе: <работа>») на общем языке (строки / числа / списки —
forge_lang) и приняла её, когда она воспроизвела все примеры,
свежую пару и различитель проб. Файл — артефакт научения: переживает
перезапуск (реестр data/forge.json), править руками его не нужно.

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

# Развилка языка (этап 428): ["если", судья, да-шаги, нет-шаги].
STEPS = @steps@

@preamble@

@prims@


def solve(x):
    """Программа способности: развилка общего языка."""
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

TEMPLATE = '''# мой кирпичик: @subject@ (кузница — нашла поиском на общем языке, этап 426)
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

