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

from .forge_branch import branch_name, from_json, to_json  # noqa: F401
from .forge_lang import CODE as _PRIM_CODE
from .forge_lang import _PREAMBLE
from .forge_templates import (BRANCH_TEMPLATE, EACH_TEMPLATE,  # noqa: E402
                               TEMPLATE)


def _const_literal(consts: Tuple[int, ...]) -> str:
    """Константы шага литералом кортежа: (2,) -> '(2,)', () -> '()'."""
    if not consts:
        return "()"
    return "({},)".format(", ".join(repr(one) for one in consts))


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
    STEPS — кортеж (данные интроспекции), вызов — аргументы.
    ЭТАП 458 (строковые константы): константа-СТРОКА («на» в
    «сколько_раз(x, «на»)») пишется repr() — голое str() рвало
    модуль NameError'ом (имя «на» без кавычек не существует),
    проверки чертежа краснели, монтаж умирал тихо. Числа прежние
    (repr(2) == str(2)); кортежи — тоже (repr сохраняет вид)."""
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
    """Код использованных примитивов (только они — модуль лёгок).

    ЭТАП 458 (снапшот-дубль): код читается из ЖИВОГО forge_lang.CODE,
    не из снапшота на импорте — выращенный примитив садится в язык
    ПОСЛЕ импорта forge_make (посадка 436/458), KeyError снапшота
    убивал монтаж тихо (снежный слой источника — единый источник)."""
    from . import forge_lang

    seen = []
    for name, _consts in steps:
        if name not in seen:
            seen.append(name)
    return "\n\n".join(forge_lang.CODE[name] for name in seen)


def build(subject: str, steps, examples: List[Tuple[str, str]],
          knowledge=None):
    """Собирает чертёж способности кузницы: Blueprint.

    Программа — шаги общего языка с константами (форма, которую нашёл
    поиск). Таблица проверок — сами примеры (render) + два
    распознавания ask (двоеточие и голая форма — та же мастер-копия,
    что у synmake.build: способность обязана воспроизводить примеры
    всегда). Псевдоним-тема — предмет без глагола (cantdo.ask_subject,
    прецедент этапа 312): принятие снимает спрос того же ключа, каким
    его копит реестр не-умений.

    ЭТАП 468 (знание как тип в переборе): программа может нести
    знание-шаг «отбор_класса» — тогда модуль собирается ПРОИЗВОДНЫМ
    шаблоном (KNOWLEDGE=True, вшитый снимок слов примеров — та же
    валюта, что форма 462: модуль проверяется на своей логике, файл
    не растёт с памятью): solve подменяет модульный глобал «знание»
    перед исполнением цепочки; дверь применения (synapply) передаёт
    живую таблицу — новый факт виден способности сразу. Без
    знание-шагов сборка побитово прежняя (путь knowledge=None).
    """
    from . import cantdo  # лениво: ворота темы, цикл порвать нельзя
    from .blueprint import Blueprint

    if knowledge and any(name == "отбор_класса"
                         for name, _consts in steps):
        # Гигиена потолка (этап 468): знание-сборка вынесена в
        # forge_knowmake (прецедент — forge_templates, этап 434).
        from .forge_knowmake import build_with_knowledge

        return build_with_knowledge(subject, steps, examples, knowledge)
    code = TEMPLATE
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


def _branch_expression(branch) -> str:
    """Выражение развилки: настоящий Python if/else.

    «если одно_слово: обрат, иначе: слова -> перевёрнутые -> слитно»
    -> «обрат(x) if одно_слово(x) else слитно(перевёрнутые(слова(x)))».
    Пустая ветвь — честный «x» (тождество — работа другой стороны).
    Условие — цепочка шагов до судьи (последний шаг отвечает
    да/нет); шаги до судьи оборачивают вход."""
    _marker, (name, consts), yes, no = branch
    judge = _expression(((name, consts),))
    yes_expr = _expression(yes) if yes else "x"
    no_expr = _expression(no) if no else "x"
    return "{} if {} == 'да' else {}".format(
        yes_expr, judge, no_expr)


def _prims_of_branch(branch) -> str:
    """Код примитивов развилки: судья + обе ветви (только они).

    ЭТАП 458 (снапшот-дубль): живой forge_lang.CODE — выращенный
    примитив садится после импорта (та же рана, что _prims_of)."""
    from . import forge_lang

    _marker, (name, consts), yes, no = branch
    seen = [name]
    for step_name, _consts in list(yes) + list(no):
        if step_name not in seen:
            seen.append(step_name)
    return "\n\n".join(forge_lang.CODE[one] for one in seen)


def each_expression(program) -> str:
    """Выражение формы «каждый»: настоящий Python генератором списка.

    «каждый: слова -> [верх -> первая] -> склей» ->
    «склей([первая(верх(w)) for w in слова(x)])» — программа
    читается человеком как настоящий Python (требование 9: код —
    артефакт). Константы внутренних шагов распаковываются
    аргументами (та же форма, что _expression).
    """
    from .forge_each import split_prim

    splitter, inner, joiner = split_prim(program)
    chain = "w"
    for name, consts in inner:
        if consts:
            chain = "{}({}, {})".format(
                name, chain,
                ", ".join(repr(one) for one in consts))
        else:
            chain = "{}({})".format(name, chain)
    head = "{}(x)".format(splitter[0])
    if splitter[1]:
        head = "{}(x, {})".format(
            splitter[0], ", ".join(repr(one) for one in splitter[1]))
    tail = "{}(out)".format(joiner[0])
    if joiner[1]:
        tail = "{}(out, {})".format(
            joiner[0], ", ".join(repr(one) for one in joiner[1]))
    return "{}([{} for w in {}])".format(tail, chain, head)


def _solve_text(program) -> str:
    """Solve-строка формы одним выражением (докстринг модуля):
    «склей([часть(w, 2, 2) for w in слова(x)])»."""
    from .forge_each import split_prim

    splitter, inner, joiner = split_prim(program)
    chain = "w"
    for name, consts in inner:
        if consts:
            chain = "{}({}, {})".format(
                name, chain,
                ", ".join(repr(one) for one in consts))
        else:
            chain = "{}({})".format(name, chain)
    head = "{}(x)".format(splitter[0])
    tail = "{}(out)".format(joiner[0])
    return "{}([{} for w in {}])".format(tail, chain, head)


def _prims_of_each(program) -> str:
    """Код примитивов формы: разбить + внутренние + собрать."""
    from .forge_each import split_prim

    splitter, inner, joiner = split_prim(program)
    seen = [splitter[0], joiner[0]]
    for name, _consts in inner:
        if name not in seen:
            seen.append(name)
    return "\n\n".join(_PRIM_CODE[one] for one in seen)


def filter_expression(program) -> str:
    """Выражение формы «фильтр»: настоящий Python генератором списка.

    «фильтр: слова -> [согласные -> счёт] -> меньше 3 -> склей» ->
    «склей([w for w in слова(x) if счёт(согласные(w)) < 3])» —
    программа читается человеком (требование 9: код — артефакт).
    Оператор — структурная операция формы над числом (не примитив
    языка: примитив «меньше» — фильтр списков, не предикат).
    """
    from .forge_filter import split_prim

    splitter, inner, (op, op_consts), joiner = split_prim(program)
    chain = "w"
    for name, consts in inner:
        if consts:
            chain = "{}({}, {})".format(
                name, chain, ", ".join(repr(one) for one in consts))
        else:
            chain = "{}({})".format(name, chain)
    head = "{}(x)".format(splitter[0])
    if splitter[1]:
        head = "{}(x, {})".format(
            splitter[0], ", ".join(repr(one) for one in splitter[1]))
    k = op_consts[0] if op_consts else 0
    if op == "меньше":
        condition = "{} < {}".format(chain, k)
    elif op == "больше":
        condition = "{} > {}".format(chain, k)
    elif op == "не_больше":
        condition = "{} <= {}".format(chain, k)
    else:
        condition = "{} >= {}".format(chain, k)
    return "склей([w for w in {} if {}])".format(head, condition)


def _prims_of_filter(program) -> str:
    """Код примитивов формы «фильтр»: разбить + внутренние + оператор
    + собрать (только они — модуль лёгок)."""
    from .forge_filter import split_prim

    splitter, inner, (op, _consts), joiner = split_prim(program)
    seen = [splitter[0], joiner[0]]  # оператор — не примитив языка
    for name, _consts in inner:
        if name not in seen:
            seen.append(name)
    return "\n\n".join(_PRIM_CODE[one] for one in seen)


# ЭТАП 441: шаблон формы «фильтр» — ПРОИЗВОДНЫЙ от EACH_TEMPLATE
# (мастер-копия протокола ask/render/чисток одна на все формы:
# меняется только заголовок докстринга и цикл solve — решение
# этапа 434 «одна мастер-копия протокола» соблюдено; сам шаблон
# «каждого» не тронут).
def _filter_template() -> str:
    """Шаблон модуля формы «фильтр» на основе EACH_TEMPLATE."""
    code = EACH_TEMPLATE
    code = code.replace(
        "(кузница — поэлементная форма «каждый», найденная поиском "
        "на общем языке, этап 434)",
        "(кузница — форма «фильтр», найденная поиском на общем "
        "языке, этап 441)")
    code = code.replace(
        "@subject@: способность кузницы — поэлементная форма языка.",
        "@subject@: способность кузницы — форма языка «фильтр».")
    code = code.replace(
        "«вход = ответ», кузница свела каждый элемент входа к его части "
        "ответа (само сопоставление, без ключевых слов) и нашла внутреннюю "
        "программу элемента поиском на общем языке (строки / числа /",
        "«вход = ответ», кузница вывела из материала, какие элементы "
        "проходят отбор, нашла признак-цепочку и порог поиском на общем "
        "языке (строки / числа /")
    code = code.replace(
        "# Поэлементная форма (этап 434): [«каждый», разбить, внутренние, собрать].",
        "# Форма языка (этап 441): [«фильтр», разбить, внутренние, оператор, собрать].")
    # Цикл solve меняется подбором: заголовок докстринга — строкой,
    # тело цикла — обычной заменой (вложенных тройных кавычек нет).
    code = code.replace(
        '"""Программа способности: к каждому элементу — внутренние шаги."""',
        '"""Программа способности: отбор элементов по вычисленному '
        'признаку."""')
    code = code.replace(
        "        out.append(one)\n"
        "    return @join_call@",
        "        if not @condition@:\n"
        "            continue\n"
        "        out.append(w)\n"
        "    if not out:\n"
        "        return None\n"
        "    return @join_call@")
    return code


def build_filter(subject: str, program, examples: List[Tuple[str, str]]):
    """Собирает чертёж формы «фильтр»: Blueprint.

    Программа — форма языка ("фильтр", разбить, внутренние,
    оператор+константа, собрать). Таблица проверок и протокол
    ask/render — мастер-копия форм (build_each): способность
    обязана воспроизводить примеры всегда, голая форма — та же
    просьба."""
    from . import cantdo  # лениво: ворота темы, цикл порвать нельзя
    from .blueprint import Blueprint
    from .forge_filter import split_prim, to_json

    splitter, inner, (op, op_consts), joiner = split_prim(program)
    split_call = "{}(x)".format(splitter[0])
    if splitter[1]:
        split_call = "{}(x, {})".format(
            splitter[0], ", ".join(repr(one) for one in splitter[1]))
    inner_chain = "w"
    for name, consts in inner:
        if consts:
            inner_chain = "{}({}, {})".format(
                name, inner_chain,
                ", ".join(repr(one) for one in consts))
        else:
            inner_chain = "{}({})".format(name, inner_chain)
    # ЭТАП 441: оператор — структурная операция формы над числом
    # (меньше/больше/не_больше/не_меньше), не примитив языка.
    k = op_consts[0] if op_consts else 0
    if op == "меньше":
        condition = "{} < {}".format(inner_chain, k)
    elif op == "больше":
        condition = "{} > {}".format(inner_chain, k)
    elif op == "не_больше":
        condition = "{} <= {}".format(inner_chain, k)
    else:
        condition = "{} >= {}".format(inner_chain, k)
    join_call = "{}(out)".format(joiner[0])
    if joiner[1]:
        join_call = "{}(out, {})".format(
            joiner[0], ", ".join(repr(one) for one in joiner[1]))
    code = _filter_template()
    code = code.replace("@subject@", subject)
    code = code.replace("@steps@", repr(to_json(program)))
    code = code.replace("@preamble@", _PREAMBLE.strip("\n"))
    code = code.replace("@prims@", _prims_of_filter(program))
    code = code.replace("@split_call@", split_call)
    code = code.replace("@inner_chain@", inner_chain)
    code = code.replace("@condition@", condition)
    code = code.replace("@join_call@", join_call)
    code = code.replace("@solve@", filter_expression(program))
    code = code.replace("@ask@", '"{}: {}"'.format(
        subject, examples[0][0]))
    checks = [("render", (given,), expected) for given, expected in examples]
    checks.append(("ask", ('{}: {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    checks.append(("ask", ('{} {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    theme = cantdo.ask_subject(subject)
    aliases = () if not theme or theme == subject else (theme,)
    return Blueprint(subject, aliases, code, tuple(checks),
                     example=examples[0][0])




def build_each(subject: str, program, examples: List[Tuple[str, str]]):
    """Собирает чертёж формы «каждый»: Blueprint.

    Программа — поэлементная форма языка ("каждый", разбить,
    внутренние, собрать). Таблица проверок и протокол ask/render —
    те же, что у плоской build (мастер-копия протокола одна:
    способность обязана воспроизводить примеры всегда, голая
    форма — та же просьба)."""
    from . import cantdo
    from .blueprint import Blueprint
    from .forge_each import split_prim, to_json

    splitter, inner, joiner = split_prim(program)
    split_call = "{}(x)".format(splitter[0])
    if splitter[1]:
        split_call = "{}(x, {})".format(
            splitter[0], ", ".join(repr(one) for one in splitter[1]))
    inner_chain = "w"
    for name, consts in inner:
        if consts:
            inner_chain = "{}({}, {})".format(
                name, inner_chain,
                ", ".join(repr(one) for one in consts))
        else:
            inner_chain = "{}({})".format(name, inner_chain)
    join_call = "{}(out)".format(joiner[0])
    if joiner[1]:
        join_call = "{}(out, {})".format(
            joiner[0], ", ".join(repr(one) for one in joiner[1]))
    code = EACH_TEMPLATE
    code = code.replace("@subject@", subject)
    code = code.replace("@steps@", repr(to_json(program)))
    code = code.replace("@preamble@", _PREAMBLE.strip("\n"))
    code = code.replace("@prims@", _prims_of_each(program))
    code = code.replace("@split_call@", split_call)
    code = code.replace("@inner_chain@", inner_chain)
    code = code.replace("@join_call@", join_call)
    code = code.replace("@solve@", _solve_text(program))
    code = code.replace("@ask@", '"{}: {}"'.format(
        subject, examples[0][0]))
    checks = [("render", (given,), expected) for given, expected in examples]
    checks.append(("ask", ('{}: {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    checks.append(("ask", ('{} {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    theme = cantdo.ask_subject(subject)
    aliases = () if not theme or theme == subject else (theme,)
    return Blueprint(subject, aliases, code, tuple(checks),
                     example=examples[0][0])




def build_branch(subject: str, branch, examples: List[Tuple[str, str]]):
    """Собирает чертёж РАЗВИЛКИ кузницы: Blueprint.

    Программа — развилка языка ("если", судья, да, нет). Таблица
    проверок и протокол ask/render — те же, что у плоской build
    (мастер-копия протокола одна: способность обязана воспроизводить
    примеры всегда, голая форма — та же просьба)."""
    from . import cantdo
    from .blueprint import Blueprint

    code = BRANCH_TEMPLATE
    code = code.replace("@subject@", subject)
    code = code.replace("@steps@", repr(to_json(branch)))
    code = code.replace("@preamble@", _PREAMBLE.strip("\n"))
    code = code.replace("@prims@", _prims_of_branch(branch))
    code = code.replace("@solve@", _branch_expression(branch))
    code = code.replace("@ask@", '"{}: {}"'.format(
        subject, examples[0][0]))
    checks = [("render", (given,), expected) for given, expected in examples]
    checks.append(("ask", ('{}: {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    checks.append(("ask", ('{} {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    theme = cantdo.ask_subject(subject)
    aliases = () if not theme or theme == subject else (theme,)
    return Blueprint(subject, aliases, code, tuple(checks),
                     example=examples[0][0])


# песочницы: монтируются только СВОИ файлы), протокол ask/render —
# дословно протокол синтезированных способностей (этапы 156/311/326/
# 350: предмет до двоеточия узнаётся в любой записи, голая форма
# «предмет вход» — та же просьба, чистка входа валютой примеров).
