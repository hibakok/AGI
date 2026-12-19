# -*- coding: utf-8 -*-
"""Реестр семей выученных кирпичей: одна дверь для всех семейств
(этап 314, столп «Самоулучшение структуры»).

Этап 309 открыл рост словаря синтеза ИЗ ОПЫТА первой семьёй —
«сколько букв {буква}» (agi/core/synparam.py): параметр подгоняется
примерами, кирпич входит в словарь поиска обычным именем. Этап 314
добавляет вторую семью — «сдвиг по алфавиту {N}» (agi/core/
synshift.py) — и рост перестаёт быть единичным случаем: КАЖДАЯ
новая семья не должна требовать правки мест монтажа (правило
методики: одно изменение — минимум мест правки).

До этапа 314 монтаж семьи был ВПИСАН в synthesis.reply (import
synparam; fit; entry — три строки на семью): вторая семья продубли-
ровала бы их, третья — превратила бы в хаос. Здесь — РЕЕСТР: список
FAMILIES (данные, не логика) и пять тонких проекций, каждая — один
вопрос ко всем семьям сразу:

- fit(examples) -> имя / None: первая подходящая семья (порядок
  реестра — детерминизм);
- resolve(name) -> (функция, код-лямбда) / None: чьё это имя;
- is_param(name) -> bool: имя чьё-либо из семей;
- entry(name) -> (функция, (имя,)): запись словаря поиска;
- contains(program) -> bool: программа содержит семейный кирпич
  (описание способности честно называет происхождение).

Протокол семьи (что обязана дать каждая — кирпичики, как у
synparam/synshift): fit / resolve / is_param / entry / contains.
Новая семья — ОДНА строка данных в FAMILIES (как кирпень
в synbricks.BRICKS): все места монтажа видят её без правки.

Честность реестра:

- семью вызывает ТОЛЬКО синтез (примеры «вход = ответ»): ни
  консоль, ни мышление не знают про семьи;
- порядок семей — данные: смена порядка меняет победителя при
  совпадении (обоим семьям одинаковые примеры не подгоняются —
  валюты разные: буква и число; порядок — формальность);
- ParamDict (synbricks) спрашивает ВСЕ семьи через resolve —
  применение, бутстрап, сборка модуля и валидация реестра видят
  выученные кирпичи без правки (переэкспорт resolve здесь держит
  ту же дверь открытой).

Модуль — данные синтеза (как сами семьи): ни про консоль, ни про
состояние, ни про файлы он не знает.
"""
from __future__ import annotations

from typing import Callable, List, Optional, Tuple

# Реестр семей: новая семья — одна строка (модуль с протоколом
# fit/resolve/is_param/entry/contains). Порядок — детерминизм
# подгонки: семьи с разными валютами (буква, число, пара) не
# спорят об одних примерах. ЭТАП 322: synrule — ПРОСТРАНСТВО
# ПРАВИЛ (один механизм вместо рукописных родов, ревизия 117
# остаток (г)); стоит ПОСЛЕДНИМ — точки семей 317–319 («двойник
# символов/слов», «повтор входа») достаются своим семьям порядком
# реестра, пространство берёт только НОВЫЕ сочетания осей
# (единица × N × разделитель), которых ни одна семья не покрывает.
FAMILIES = (
    "synparam",    # этап 309: «сколько букв {буква}»
    "synshift",    # этап 314: «сдвиг по алфавиту {N}»
    "synreplace",  # этап 315: «замени {буква} на {буква}»
    "synposition",  # этап 316: «буква на месте {N}»
    "syndouble",   # этап 317: «удвой {через X}» — ПЕРВАЯ ПОРОЖДАЮЩАЯ
    "synwords",    # этап 318: «двойник слов {через X}» — вторая порождающая
    "synrepeat",   # этап 319: «повтор {N}» — третья порождающая
    "synrotate",   # этап 320: «сдвиг слов {K}» — четвёртая порождающая
    "syncut",      # этап 321: «слова с места {N}» — пятая порождающая
    "synrule",     # этап 322: ПРОСТРАНСТВО правил «единица × N × разделитель»
    "synslice",    # этап 323: ПРОСТРАНСТВО срезов «единица с A по B» (две границы)
    "synpipe",     # этап 324: ПРОСТРАНСТВО конвейеров «селектор × операция ×
                   # склейка» — правило из ПРИМИТИВОВ собирает программа
    "synmap",      # этап 332: ПРОСТРАНСТВО карт «примени {кирпич} к каждой
                   # единице» — НОВАЯ операция ИЗ ОПЫТА (тело P выводит
                   # сам поиск по парам единиц; хвост разрыва 117 — таблица
                   # операций растёт из примеров, не из строк человека)
)


def _family(name: str):
    """Модуль семьи по имени (лениво — цикл импортов семьи и
    synbricks не рвут друг друга: synbricks зовёт resolve отсюда)."""
    from . import synshift  # noqa: F401 — регистрация импортом

    if name == "synparam":
        from . import synparam

        return synparam
    if name == "synreplace":
        from . import synreplace

        return synreplace
    if name == "synposition":
        from . import synposition

        return synposition
    if name == "syndouble":
        from . import syndouble

        return syndouble
    if name == "synwords":
        from . import synwords

        return synwords
    if name == "synrepeat":
        from . import synrepeat

        return synrepeat
    if name == "synrotate":
        from . import synrotate

        return synrotate
    if name == "syncut":
        from . import syncut

        return syncut
    if name == "synrule":
        from . import synrule

        return synrule
    if name == "synslice":
        from . import synslice

        return synslice
    if name == "synpipe":
        from . import synpipe

        return synpipe
    if name == "synmap":
        from . import synmap

        return synmap
    return synshift


def fit(examples: List[Tuple[str, str]],
        skip: Optional[str] = None) -> Optional[str]:
    """Имя подходящего семейного кирпича / None (все семьи мимо).

    Семьи спрашиваются по порядку реестра; каждая возвращает своё
    имя или None. Примеры — единственная правда: семьи не выдумывают
    параметров, которых примеры не доказывают. skip — имя модуля
    семьи, которую НЕ спрашивать (ЭТАП 334: synmap ищет ТЕЛО карты
    семейной подгонкой по парам единиц и исключает СЕБЯ — карта
    внутри карты не ищется v1, а рекурсия подгонки имени именем
    исключена самим пропуском); None — спрашиваются все.
    """
    for name in FAMILIES:
        if name == skip:
            continue  # названная семья пропущена (гость исключил)
        found = _family(name).fit(examples)
        if found is not None:
            return found
    return None


def fit_subject(subject: str, examples: List[Tuple[str, str]]) -> Optional[str]:
    """Подгонка с МАТЕРИАЛОМ предмета: имя / None (честный отказ).

    ЭТАП 316 (сцена В пробы 316: «выдели букву на месте 9: молоко
    = о, дорога = о» подгонялся местом 2 — примеры честно сходятся,
    но применение читало бы место 2, а не 9): число в предмете —
    МАТЕРИАЛ просьбы, и семья позиций обязана сверять его
    с параметром примеров. Реестр спрашивает семью с предметом
    тем же порядком (fit_subject каждой семьи; семьи без материала
    в предмете — прежний fit: их валюта примерами). Число названо
    и не сходится — честный отказ ВСЕГО реестра (материал предмета
    не перевешивается примерами: учиться месту, которого человек
    не просил, — подмена просьбы). Первый род материала в предмете,
    снятый сверкой (остаток (б) планов части 11: «спрос
    с материалом» — здесь число, буквенный материал — материал
    будущих проб).
    """
    for name in FAMILIES:
        family = _family(name)
        asker = getattr(family, "fit_subject", None)
        found = asker(subject, examples) if asker is not None \
            else family.fit(examples)
        if found is not None:
            return found
    return None


def resolve(name: str) -> Optional[Tuple[Callable, str]]:
    """Чьё имя -> (функция, код-лямбда) / None (ничьё)."""
    for family in FAMILIES:
        found = _family(family).resolve(name)
        if found is not None:
            return found
    return None


def is_param(name: str) -> bool:
    """Имя принадлежит какой-либо семье."""
    return resolve(name) is not None


def entry(name: str) -> Tuple[Callable, Tuple[str, ...]]:
    """Запись словаря поиска: (функция, (имя,)) — как кирпич synbricks."""
    for family in FAMILIES:
        module = _family(family)
        if module.is_param(name):
            return module.entry(name)
    raise KeyError(name)  # чужое имя — не выдумывается


def contains(program) -> bool:
    """Программа (линейная или дерево) содержит семейный кирпич.

    Описание принятой способности честно называет происхождение:
    «выучен подгонкой параметра из ваших примеров» — семья сказала,
    чем стал кирпич (не «найден поиском»).
    """
    for family in FAMILIES:
        if _family(family).contains(program):
            return True
    return False


def learned_line(vocab: dict) -> str:
    """Строка выученного словаря для отказа: « Мои найденные: …» / «».

    Отказ синтеза честно называет весь словарь поиска: найденные
    способности — собственный опыт (бутстрап этапа 158), семейные
    кирпичи — выученные параметрами (этап 309/314); человек видит,
    на что опирался поиск. ЭТАП 314 (гигиена потолка строк):
    кирпичик переехал из synthesis.py (файл упёрся в потолок 500)
    сюда — к реестру, который и знает, что выучено.
    """
    learned = [name for name in sorted(vocab)
               if name not in ("",) and not _innate(name)]
    if not learned:
        return ""
    return " Мои найденные способности тоже кирпичи: {}.".format(
        ", ".join(learned))


def _innate(name: str) -> bool:
    """Имя врождённое (в synbricks «in» честен: константы кода)."""
    from .synbricks import BRICKS

    return name in BRICKS
