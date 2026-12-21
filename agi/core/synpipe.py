# -*- coding: utf-8 -*-
r"""ПРОСТРАНСТВО КОНВЕЙЕРОВ: правило из ПРИМИТИВОВ собирает ПРОГРАММА
(этап 324, столп «Самоулучшение структуры», требование 8; остаток (г)
планов части 11 — глубокий разрыв ревизии 117 «порождающие семьи
рукописны», следующий шаг за пространствами 322–323).

Человек пишет только МИНИМАЛЬНЫЕ операции над списком единиц
(данные, одна строка на операцию), а точку пространства —
КОНВЕЙЕР «селектор → операция → склейка» — перебирает и
ДОКАЗЫВАЕТ примерами сама ПРОГРАММА. Формулы у пространства
НЕТ: есть таблица примитивов и перебор. Селекторы слово/символ,
операции (без операции, «голова {B}», «круг влево/вправо {K}»,
«повтор {N}», «разворот» 346, «сортировка» 347, «замена X Y»
348), склейки (шесть врождённых значений + выведенный знак
338). ПОДГОНКА — agi/core/synpipefit.py (гигиена этапа 345).

Полная история этапов (324–348), живые пробы, честность
пространства и список кирпичиков — agi/core/synpipedoc.py
(константа DOC; гигиена потолка 500 этапа 348, прецедент
mindorder.py): документация одной константой в своём модуле,
код её не читает.
"""
from __future__ import annotations

from typing import Callable, List, Optional, Tuple

# ОСИ ПРОСТРАНСТВА — данные без импортов (гигиена цикла этапа
# 348: synpipe и synpipefit берут оси из одного места, цикл
# импортов исчез целиком; прецедент mindorder — данные константой
# в своём модуле). Переэкспорт держит старые вызовы живыми: код
# и проверки зовут synpipe.SELECTORS / SEP_WORDS как раньше.
from .synpipeaxes import (  # noqa: F401 — переэкспорт осей
    _NATURAL, _PREFIX, _UNIT_MARKS, MAX_EDGE, MAX_N, SELECTORS,
    SEP_WORDS)


def _natural_of(selector) -> str:
    """Естественная склейка селектора: единицы, склеенные ей,
    дают исходный вход (тождество — не работа, не имя).

    Словарные селекторы — таблицей («слово» -> пробел, «символ»
    -> слитно); ЭТАП 345: выведенный селектор («знак», S) — САМ
    ЗНАК разреза: части, склеенные знаком раскола, дают вход.
    """
    if isinstance(selector, tuple):
        return selector[1]
    return _NATURAL[selector]

# ЭТАП 332: маркеры единицы — публичная валюта для карты (synmap):
# одни на оба пространства (одна правда о материалах просьбы).
UNIT_MARKS = _UNIT_MARKS

# ЭТАП 332: та же таблица — публичная валюта для карты (synmap):
# маркеры единицы предмета — одни на оба пространства (одна правда
# о материалах просьбы; приватное имя остаётся внутри модуля).
UNIT_MARKS = _UNIT_MARKS


def _units_of(selector, value: str) -> list:
    """Единицы входа селектором: слова / символы («дом кот» /
    «д», «о», «м», …); ЭТАП 345 — выведенный селектор режет вход
    ЗНАКОМ материала («дом-кот» -> «дом», «кот»)."""
    if isinstance(selector, tuple):
        return value.split(selector[1])
    return value.split() if selector == "слово" else list(value)


def make(selector: str, op, joiner: str) -> Tuple[Callable[[str], Optional[str]], str]:
    """Функция и её код-ЛЯМБДА для точки конвейера: (функция, код).

    Конвейер — «селектор → операция → склейка»; код строится ИЗ
    ПРИМИТИВОВ, не из шаблона на всё правило: у пространства нет
    формулы — есть таблица операций и перебор. Пустой вход —
    честная пустота; паритет функции и кода до символа держит
    проверка этапа.
    """

    def pipe_brick(value: str) -> Optional[str]:
        """«дом кот сад» (слово, круг влево 1, пробел) -> «кот сад дом»."""
        units = _units_of(selector, value)
        if op is None:
            pass
        elif op[0] == "голова":
            units = units[:op[1]]
        elif op[0] == "повтор":
            units = [x for u in units for x in [u] * op[1]]
        elif op[0] == "разворот":
            units = units[::-1]  # этап 346: зеркальный порядок единиц
        elif op[0] == "сортировка":
            units = sorted(units)  # этап 347: алфавитный порядок единиц
        elif op[0] == "замена":
            # этап 348: каждая единица-что -> единица-на-что
            units = [op[2] if u == op[1] else u for u in units]
        elif op[1] == "влево":
            k = op[2]
            units = units[k:] + units[:k]
        else:
            k = op[2]
            units = units[-k:] + units[:-k]
        return joiner.join(units)

    if isinstance(selector, tuple):
        # ЭТАП 345: выведенный разрез — знак встраивается в код
        # строкой (ворота _cut_sign кавычку/слэш не пускают).
        sel = "value.split('{}')".format(selector[1])
    elif selector == "слово":
        sel = "value.split()"
    else:
        sel = "list(value)"
    if op is None:
        body = sel
    elif op[0] == "голова":
        body = "{}[0:{}]".format(sel, op[1])
    elif op[0] == "повтор":
        body = "[x for u in ({}) for x in [u] * {}]".format(sel, op[1])
    elif op[0] == "разворот":
        body = "({})[::-1]".format(sel)  # этап 346: разворот списка
    elif op[0] == "сортировка":
        body = "sorted({})".format(sel)  # этап 347: алфавит единиц
    elif op[0] == "замена":
        # ЭТАП 348: замена единицы единицей — ПАРА в коде строкой
        # (ворота _pair_words: только \w-слова — кавычка/слэш
        # не проходят в код-ЛЯМБДУ, собираемую строкой).
        body = "[{} if u == {} else u for u in ({})]".format(
            _literal(op[2]), _literal(op[1]), sel)
    elif op[1] == "влево":
        body = "(lambda u: u[{}:] + u[:{}])({})".format(op[2], op[2], sel)
    else:
        body = "(lambda u: u[-{}:] + u[:-{}])({})".format(op[2], op[2], sel)
    code = "lambda value: '{}'.join({})".format(joiner, body)
    return pipe_brick, code


def _name_of(selector, op, joiner: str) -> str:
    """Имя точки конвейера: «конвейер символ пробел».

    ЭТАП 338: выведенный знак оси (не из словаря) — имя несёт
    САМ ЗНАК («конвейер символ ,»): разрешение имени бессловесно
    (никаких словарей), перезапуск переживается, материал
    примеров виден человеку в описании программы.
    ЭТАП 345: выведенный селектор — имя несёт и ЕГО знак
    («конвейер знак - повтор 2 дефис»): разрез читается
    человеком в описании программы, разрешение бессловесно.
    """
    head = (["знак", selector[1]] if isinstance(selector, tuple)
            else [selector])
    for word, mark in SEP_WORDS:
        if mark == joiner:
            parts = list(head)
            if op is not None:
                parts.extend(str(part) for part in op)
            parts.append(word)
            return _PREFIX + " ".join(parts)
    parts = list(head)
    if op is not None:
        parts.extend(str(part) for part in op)
    parts.append(joiner)
    return _PREFIX + " ".join(parts)


def _parse(name: str):
    """Имя -> (селектор, операция, склейка) / None (чужое имя).

    Тождество («конвейер слово пробел» без операции), «голова 1
    символов» (первый символ врождённо умеет «первый») и числа за
    потолком — не имена: честные границы, замороженные проверкой.
    ЭТАП 338: последний токен может быть САМИМ ЗНАКОМ выведенной
    склейки (одиночный знак: не буква/цифра/пробел/подчёрк,
    не значение словаря — у значений словаря имена словами).
    ЭТАП 345: первый токен «знак» — ВЫВЕДЕННЫЙ селектор: за ним
    знак разреза (ворота _cut_sign — строже знака склейки:
    кавычка/слэш ломают код-ЛЯМБДУ, собираемую строкой);
    селектор без операции — минимум три токена («знак», знак,
    склейка); естественная склейка выведенного селектора — САМ
    ЗНАК (разрез и склейка одним знаком без операции — тождество,
    не имя).
    """
    if not name.startswith(_PREFIX):
        return None
    tail = name[len(_PREFIX):].split()
    if len(tail) >= 3 and tail[0] == "знак" and _cut_sign(tail[1]):
        selector = ("знак", tail[1])  # разрез знаком — из опыта 345
        body = tail[2:]  # операция и склейка
    else:
        if len(tail) < 2 or tail[0] not in SELECTORS:
            return None
        selector = tail[0]
        body = tail[1:]
    joiner = None
    for known, mark in SEP_WORDS:
        if known == body[-1]:
            joiner = mark
    if joiner is None and _is_sign(body[-1]):
        joiner = body[-1]  # выведенный знак — сам знак именем
    if joiner is None:
        return None
    mid = body[:-1]
    if not mid:
        return (selector, None, joiner) \
            if joiner != _natural_of(selector) else None
    if mid[0] == "голова":
        if len(mid) != 2 or not mid[1].isdigit():
            return None
        head = int(mid[1])
        if not 1 <= head <= MAX_EDGE:
            return None
        if selector == "символ" and head == 1:
            return None  # врождённый «первый» — роды не спорят
        return selector, ("голова", head), joiner
    if mid[0] == "круг":
        if len(mid) != 3 or mid[1] not in ("влево", "вправо") \
                or not mid[2].isdigit():
            return None
        k = int(mid[2])
        if not 1 <= k <= MAX_EDGE:
            return None
        return selector, ("круг", mid[1], k), joiner
    if mid[0] == "повтор":
        if len(mid) != 2 or not mid[1].isdigit():
            return None
        count = int(mid[1])
        if not 2 <= count <= MAX_N:
            return None
        return selector, ("повтор", count), joiner
    if mid == ["разворот"]:
        # ЭТАП 346: разворот списка единиц — операция растёт из
        # опыта (дверь подгонки ПОСЛЕ операций таблицы). Живая
        # точка — ТОЛЬКО на выведенном селекторе («знак»): разворот
        # СЛОВ — врождённая территория «слова с конца» (этап 165),
        # разворот СИМВОЛОВ — врождённого «переворота» (семья 314):
        # система не плодит правил там, где уже умеет (прецеденты
        # «голова 1 символов», N = 1 у повтора).
        if not isinstance(selector, tuple):
            return None
        return selector, ("разворот",), joiner
    if mid == ["сортировка"]:
        # ЭТАП 347: сортировка списка единиц — ВТОРОЙ род операций
        # из опыта (дверь ПОСЛЕ разворота). Та же территория, что
        # у разворота: сортировка СЛОВ — врождённое «слова по
        # алфавиту», СИМВОЛОВ — врождённое «по алфавиту» (synbricks):
        # живая точка — ТОЛЬКО на выведенном селекторе («знак»);
        # род доказывается материалом (три единицы и неупорядоченный
        # вход — замер и границы у подгонки synpipefit).
        if not isinstance(selector, tuple):
            return None
        return selector, ("сортировка",), joiner
    if mid[0] == "замена" and len(mid) == 3 \
            and _pair_words(mid[1], mid[2]):
        # ЭТАП 348: замена единицы единицей — ТРЕТИЙ род операций
        # из опыта (дверь ПОСЛЕ сортировки). Имя несёт САМУ ПАРУ
        # («замена дом лес») — разрешение бессловесно, перезапуск
        # переживается без словарей. Живая точка — ТОЛЬКО на
        # выведенном селекторе: замена БУКВ — врождённая территория
        # семьи synreplace «замени {буква} на {буква}» (этап 315;
        # роды не спорят, прецеденты 315/321/346/347). Ворота
        # _pair_words: только \w-слова из БОЛЬШЕЙ одной буквы —
        # код-ЛЯМБДА строится строкой, и одиночные буквы остались
        # бы семье замены букв.
        if not isinstance(selector, tuple):
            return None
        return selector, ("замена", mid[1], mid[2]), joiner
    return None


def is_param(name: str) -> bool:
    """Имя принадлежит пространству конвейеров: оси в имени."""
    return _parse(name) is not None


def resolve(name: str) -> Optional[Tuple[Callable, str]]:
    """Параметрическое имя -> (функция, код-ЛЯМБДА) / None.

    None — имя не пространства (чужие имена не выдумываются:
    ParamDict поднимет обычный KeyError, поведение прежних путей
    не меняется). Числа за потолком — тоже None.
    """
    parsed = _parse(name)
    if parsed is None:
        return None
    return make(*parsed)


def entry(name: str) -> Tuple[Callable, Tuple[str, ...]]:
    """Запись словаря поиска: (функция, (имя,)) — как кирпич synbricks."""
    return resolve(name)[0], (name,)


def contains(program) -> bool:
    """Программа (линейная или дерево) содержит кирпич пространства.

    Протокол семьи (как synparam…synslice): описание принятой
    способности честно называет происхождение — «конвейер слово
    круг влево 1 пробел» собран поиском по примитивам из примеров,
    а не найден перебором композиций врождённых кирпичей.
    """
    from . import synbranch  # дерево выбора — та же проверка узлов

    def _inside(node) -> bool:
        if isinstance(node, str):
            return is_param(node)
        return any(_inside(one) for one in node)

    if synbranch.is_branching(program):
        return any(_inside(side) for side in program)
    return _inside(program)


def _is_sign(token: str) -> bool:
    r"""Токен — одиночный ЗНАК выведенной склейки (этап 338).

    Не буква/цифра (слова — имена словаря), не пробел (пробел
    склейки — слово «пробел»), не подчёрк (он \w и живёт словарём),
    не значение словаря (у значений имена словами — «дефис»
    главнее литерала, синонимов нет). «;» — разделитель примеров
    (synparse), до имени дойти не может вовсе.
    """
    if len(token) != 1 or token.isspace() or token.isalnum() \
            or token == "_":
        return False
    return token not in {mark for _word, mark in SEP_WORDS}


def _cut_sign(token: str) -> bool:
    r"""Токен — одиночный ЗНАК выведенного РАЗРЕЗА (этап 345).

    Не буква/цифра (слова — имена словаря), не пробел (разрез
    пробелом — селектор «слово»), не подчёрк (он \w); кавычки
    и слэш — ЗАПРЕЩЕНЫ: код-ЛЯМБДА строится строкой (знак
    встраивается в "value.split('…')") и эти знаки ломали бы
    её сборку. В ОТЛИЧИЕ от знака склейки (_is_sign, 338)
    значения словаря склеек НЕ исключены: «дефис» — имя СКЛЕЙКИ,
    а «знак -» — РАЗРЕЗ, оси независимы (знак может и резать
    вход, и склеивать ответ: «конвейер знак - повтор 2 дефис» —
    главный замер пробы: части «дом-кот» режутся дефисом).
    """
    if len(token) != 1 or token.isspace() or token.isalnum() \
            or token == "_" or token in "'\"/\\":
        return False
    return True


def _pair_words(source: str, target: str) -> bool:
    r"""Пара замены — два \w-СЛОВА из БОЛЬШЕЙ одной буквы (этап 348).

    Ворота пары единиц: только \w-токены (буквы/цифры/подчёрк —
    слова единиц разреза), НЕ одиночные буквы (одиночная буква —
    валюта семьи synreplace «замени {буква} на {буква}», этап
    315: роды не спорят), НЕ цифры-токены (число — валюта
    операций «голова/повтор», грамматика имени читается
    человеком). Кавычки/слэш не проходят в код-ЛЯМБДУ, но
    \w-ворота их отсекают сами (не \w — не пара).
    """
    return all(one and len(one) >= 2 and not one.isdigit()
               and all(char.isalnum() or char == "_"
                       for char in one)
               for one in (source, target))


def _literal(word: str) -> str:
    r"""Слово пары -> литерал кода-ЛЯМБДЫ (этап 348).

    \w-ворота _pair_words гарантируют, что кавычка/слэш в слово
    не попадут (код строится строкой); литерал — просто в кавычках.
    """
    return "'{}'".format(word)


# ПОДГОНКА КОНВЕЙЕРОВ — СВОЙ МОДУЛЬ (гигиена потолка 500 строк
# этапа 345: synpipe.py упёрся в потолок ростом оси селекторов;
# прецедент — synmapfit из synmap.py, synmake/synparse/synvocab
# из synthesis.py). Переэкспорт держит старые вызовы живыми:
# реестр synfamilies и проверки мастерской зовут synpipe.fit /
# synpipe.fit_subject / synpipe._derived_joiners как раньше
# (кирпичики подгонки — тоже: проверки этапа 338 зовут их по
# старому пути). ЭТАП 345 — ТРЕТЬЯ дверь fit живёт там: селектор
# из МАТЕРИАЛА входов («конвейер знак - повтор 2 дефис»).
from .synpipefit import (  # noqa: E402,F401
    _derived_joiners, _derived_selectors, _op_points, _proven,
    _search, fit, fit_subject)
