# -*- coding: utf-8 -*-
r"""ПОДГОНКА КОНВЕЙЕРОВ: перебор точек и материал предмета
(гигиена потолка 500 строк этапа 345 — слой подгонки переехал
сюда из agi/core/synpipe.py без изменения смысла прежних дверей;
гигиена этапа 348 — история этапов вынесена в agi/core/
synpipefitdoc.py константой DOC, прецедент mindorder.py).

ТРИ двери fit (порядок честности, детерминизм): словарные
селекторы × словарь склеек (этап 324), словарные селекторы ×
выведенные склейки (338), выведенные селекторы × обе двери
склеек (345). Операции: таблица → разворот (346) → сортировка
(347) → замена (348 — пара из ПРЕДМЕТА просьбы, subject_pair).
Род каждой операции доказывает МАТЕРИАЛ примеров (_proven*).
Истину решают ИСХОДНЫЕ примеры: подгонка обязана воспроизвести
ВСЕ и сделать работу (тождество — не имя).
"""
from __future__ import annotations

from typing import Callable, List, Optional, Tuple

# Оси пространства — та же валюта, что у synpipe (одна правда
# о селекторах и склейках); потодки перебора — тоже.
# ОСИ — из данных без импортов (гигиена цикла этапа 348): synpipe больше не в цепи загрузки, порядок импортов свободен.
from .synpipeaxes import MAX_EDGE, MAX_N, SELECTORS, SEP_WORDS


def _op_points(subject: str = ""):
    r"""Операции перебора в детерминированном порядке: без операции,
    головы по возрастанию, круги влево/вправо по возрастанию,
    повторы по возрастанию (данные, не логика: один примитив —
    один yield). ЭТАП 346: разворот — операция растёт из опыта
    (дверь _derived_ops ПОСЛЕ таблицы — точки таблицы пробуются
    первыми, прежние точки побитово прежние). ЭТАП 347: сортировка
    — ВТОРОЙ род из опыта, дверь ПОСЛЕ разворота (порядок
    детерминизма: таблица -> разворот 346 -> сортировка 347).
    ЭТАП 348: замена — ТРЕТИЙ род из опыта, дверь ПОСЛЕ
    сортировки; ПАРА «что → на что» читается из ПРЕДМЕТА
    просьбы (subject_pair, связка «на» между \w-словами:
    у разворота и сортировки параметра нет, у замены он
    живёт в самой просьбе); предмет без пары — замены в
    переборе нет вовсе (честно: род не рождается из воздуха).
    ЭТАП 351: пара — СПИСКИ единиц («замени дом и кот на лес
    и пёс»): списки делятся связкой «на», единицы внутри —
    связкой «и» (subject_pair читает оба списка из предмета).
    """
    yield None
    for head in range(1, MAX_EDGE + 1):
        yield ("голова", head)
    for k in range(1, MAX_EDGE + 1):
        yield ("круг", "влево", k)
    for k in range(1, MAX_EDGE + 1):
        yield ("круг", "вправо", k)
    for count in range(2, MAX_N + 1):
        yield ("повтор", count)
    yield ("разворот",)
    yield ("сортировка",)
    pair = subject_pair(subject)
    if pair is not None:
        yield ("замена", tuple(pair[0]), tuple(pair[1]))


def subject_pair(subject: str) -> Optional[Tuple[Tuple[str, ...], Tuple[str, ...]]]:
    r"""Пара замены из ПРЕДМЕТА просьбы: (список-что, список-на-что) / None.

    ЭТАП 348: «замени дом на лес» -> (("дом",), ("лес",)). Связка «на»
    между \w-словами предмета; ворота synpipe._pair_words (слова
    из двух и больше знаков, не цифры-токены): одиночные буквы —
    врождённая территория synreplace «замени {буква} на {буква}»
    (этап 315, роды не спорят). Пара одна — первое появление
    (детерминизм); предмет без пары — None (замена в переборе
    не участвует). Служебные слова предмета («замени», «части»)
    не проскакивают: у них нет соседей «на» с двух сторон.

    ЭТАП 351: пара — СПИСКИ единиц, каждый список делится
    связкой «и» («замени дом и кот на лес и пёс» -> (("дом",
    "кот"), ("лес", "пёс"))). Списки ОБЯЗАНЫ быть одной длины
    («замени дом и кот на лес» — пара неполна, None); единицы —
    \w-слова длиннее одной буквы (одиночная буква «и» — связка,
    не единица); потолок MAX_LIST. Обе части живут у ОДНОГО «на»
    (первого — детерминизм); «на» внутри списка — не кандидат
    (ворота не пропустят). Голова просьбы («замени») живёт в
    части-что до «на»: у неё нет соседей связок — отрезается
    честно (та же логика, что у «на» в 348: служебное слово
    без соседей не кандидат).
    """
    from . import synpipe

    words = subject.split()
    cut = None
    for index, word in enumerate(words):
        if word == "на" and 0 < index < len(words) - 1:
            cut = index
            break
    if cut is None:
        return None
    sources = _headless(synpipe._split_units(words[:cut]))
    targets = synpipe._split_units(words[cut + 1:])
    if not sources or not targets or len(sources) != len(targets) \
            or len(sources) > synpipe.MAX_LIST:
        return None
    if any(not synpipe._pair_words(one, "дом")
           for one in sources + targets):
        return None
    return tuple(sources), tuple(targets)


def _headless(units) -> list:
    r"""Единицы части предмета без головы просьбы (этап 351).

    Часть-что предмета несёт голову повеления («замени дом и
    кот»): голова — НЕ единица. Голова одна и стоит ПЕРВОЙ
    (морфология просьбы); единицы после неё. Голова-омоним
    (слово «и»-длины) отрезана воротами _pair_words.
    """
    return units[1:] if units else []


def _proven(selector: str, op, counts: List[int]) -> bool:
    """Род доказан материалом: круг — тремя единицами, повтор —
    двумя (прецеденты 318/320: роды не спорят об однозначных
    примерах — молчание честнее выдумки). ЭТАП 346: разворот —
    минимум ДВУМЯ единицами и НЕ-палиндромом (палиндром не
    отличает разворот от тождества — род обязан быть видим).
    ЭТАП 347: сортировка — минимум ТРЕМЯ единицами (на двух
    перестановка совпадает с кругом/разворотом — неоднозначность
    честно молчит). ЭТАП 348: замена — единицы любого числа
    (род решает не счёт, а сама замена: _proven_replaced)."""
    if op is None or op[0] in ("голова", "замена"):
        return True
    if op[0] == "круг":
        return any(count >= 3 for count in counts)
    if op[0] == "разворот":
        return any(count >= 2 for count in counts)
    if op[0] == "сортировка":
        return any(count >= 3 for count in counts)
    return any(count >= 2 for count in counts)


def _proven_replaced(selector, op, examples: List[Tuple[str, str]]) -> bool:
    """Род замены доказан МАТЕРИАЛОМ примеров (этап 348).

    У хоть одного примера замена REALLY произошла: вход содержит
    искомую единицу (иначе паре нечего менять — «замени море
    на лес» при частях без «море» не доказывает род, сцена Е
    пробы), ответ отличается от входа (тождество род не
    доказывает, прецеденты 318/320) и содержит замену. Пара без
    доказательства — конвейер молчит, а не монтирует ложную
    способность.

    ЭТАП 351: пара — СПИСКИ: единица-что_i меняется на
    единицу-на-что_i; род доказан, когда КАЖДАЯ пара списка
    реально заменилась хоть в одном примере (каждой единице-что
    нужен пример с ней: у_list «море и кот» при частях без
    «море» — пара списка не доказана, сцена Г пробы 351).
    """
    from . import synpipe

    mapping = dict(zip(op[1], op[2]))
    proven = set()
    for given, expected in examples:
        units = synpipe._units_of(selector, given)
        if given == expected:
            continue
        for source in op[1]:
            if source in units and source != mapping[source]:
                proven.add(source)
    return len(proven) == len(set(op[1]))


def _proven_reversal(selector, examples: List[Tuple[str, str]]) -> bool:
    """Род разворота доказан МАТЕРИАЛОМ примеров (этап 346).

    Минимум ДВЕ единицы и хотя бы один НЕ-палиндромный вход:
    у палиндрома «дом-мод-дом» разворот равен тождеству —
    такой пример не доказывает род (прецеденты 318/320: роды
    не спорят об однозначных примерах). Единицы считаются
    селектором самой точки.
    """
    from . import synpipe

    for given, _expected in examples:
        units = synpipe._units_of(selector, given)
        if len(units) >= 2 and units != units[::-1]:
            return True
    return False


def _proven_sorted(selector, examples: List[Tuple[str, str]]) -> bool:
    """Род сортировки доказан МАТЕРИАЛОМ примеров (этап 347).

    Минимум ТРИ единицы и хотя бы один НЕупорядоченный вход:
    упорядоченный вход не отличает сортировку от тождества
    (аналог не-палиндрома у разворота 346), а двух единиц
    мало — перестановка двух совпадает с кругом/разворотом
    (неоднозначность честно молчит, прецеденты 318/320).
    Единицы считаются селектором самой точки.
    """
    from . import synpipe

    for given, _expected in examples:
        units = synpipe._units_of(selector, given)
        if len(units) >= 3 and units != sorted(units):
            return True
    return False


def _derived_joiners(examples: List[Tuple[str, str]]) -> Tuple[Tuple[str, str], ...]:
    """Кандидаты выведенной склейки — знаки МАТЕРИАЛА ответов.

    Ось склеек растёт из опыта (этап 338): кандидат — одиночный
    знак ответа (не буква, не пробел, не значение словаря);
    порядок — ПЕРВОЕ ПОЯВЛЕНИЕ в примерах (детерминизм). Кандидат —
    гипотеза: истину решают ИСХОДНЫЕ примеры (подгонка обязана
    воспроизвести ВСЕ); знак вне границ единиц примерами не
    доказывается — гипотеза молчит.
    """
    from . import synpipe

    seen: List[str] = []
    for _given, expected in examples:
        for sign in expected:
            if sign in seen or not synpipe._is_sign(sign):
                continue
            seen.append(sign)
    return tuple((sign, sign) for sign in seen)


def _derived_selectors(examples: List[Tuple[str, str]]) -> Tuple[tuple, ...]:
    """Кандидаты выведенного селектора — знаки МАТЕРИАЛА входов
    (ЭТАП 345 — ось селекторов растёт из опыта, симметрия 338:
    склейка росла из ответов, селектор — из входов).

    Кандидат — одиночный знак входа примера (порядок — ПЕРВОЕ
    ПОЯВЛЕНИЕ, детерминизм); ворота synpipe._cut_sign: не
    буква/цифра/пробел/подчёрк, НЕ КАВЫЧКА/СЛЭШ — код-ЛЯМБДА
    строится строкой и эти знаки ломали бы её сборку (честная
    граница, не риск); значения словаря склеек («дефис») НЕ
    исключены — оси независимы (знак может и резать вход,
    и склеивать ответ). Кандидат — гипотеза: истину решают
    ИСХОДНЫЕ примеры (подгонка обязана воспроизвести ВСЕ
    и сделать работу); разрез тем же знаком, что склейка, без
    операции — тождество, не имя.
    """
    from . import synpipe

    seen: List[str] = []
    for given, _expected in examples:
        for sign in given:
            if sign in seen or not synpipe._cut_sign(sign):
                continue
            seen.append(sign)
    return tuple(("знак", sign) for sign in seen)


def _search(examples: List[Tuple[str, str]], sep_words,
            selectors=SELECTORS, subject: str = "") -> Optional[str]:
    """Перебор точек конвейера: имя / None.

    Тело прежнего fit (этап 324) без изменений смысла: селекторы,
    операции таблицей, склейки словарём; первый конвейер, чья
    работа воспроизводит ВСЕ примеры точно и ДЕЛАЕТ работу
    (тождество — не правило), — ответ. ЭТАП 345: селекторы —
    ПАРАМЕТР двери (словарь или выведенные знаком); естественная
    склейка селектора — общий кирпичик synpipe._natural_of (у
    выведенного селектора — САМ ЗНАК разреза: части, склеенные
    знаком раскола, дают исходный вход). ЭТАП 348: предмет —
    ПАРАМЕТР перебора: замена читает свою пару из предмета
    (subject_pair), остальные операции предмета не знают (их
    валюта — примеры и числа).
    """
    from . import synpipe

    for selector in selectors:
        counts = [len(synpipe._units_of(selector, given))
                  for given, _expected in examples]
        for op in _op_points(subject):
            if op is not None and op[0] == "голова" \
                    and selector == "символ" and op[1] == 1:
                continue  # первый символ — врождённый «первый»
            if op is not None and op[0] == "разворот":
                # ЭТАП 346: разворот живёт ТОЛЬКО на выведенном
                # селекторе («знак»): разворот СЛОВ — врождённая
                # территория «слова с конца» (этап 165), разворот
                # СИМВОЛОВ — врождённого «переворота» (семья 314):
                # система не плодит правил там, где уже умеет
                # (прецеденты 315/321). Род разворота обязан быть
                # доказан материалом (не-палиндром — палиндром
                # не отличает разворот от тождества).
                if not isinstance(selector, tuple):
                    continue
                if not _proven_reversal(selector, examples):
                    continue
            if op is not None and op[0] == "сортировка":
                # ЭТАП 347: сортировка живёт ТОЛЬКО на выведенном
                # селекторе («знак») — сортировка СЛОВ врождённая
                # территория «слова по алфавиту», СИМВОЛОВ — «по
                # алфавиту» (роды не спорят, прецедент разворота
                # 346); род обязан быть доказан материалом (три
                # единицы и НЕупорядоченный вход — упорядоченный
                # не отличает сортировку от тождества, две единицы
                # неоднозначны с кругом/разворотом).
                if not isinstance(selector, tuple):
                    continue
                if not _proven_sorted(selector, examples):
                    continue
            if op is not None and op[0] == "замена":
                # ЭТАП 348: замена живёт ТОЛЬКО на выведенном
                # селекторе — замена БУКВ врождённая территория
                # семьи synreplace «замени {буква} на {буква}»
                # (этап 315, роды не спорят, прецеденты 315/321/
                # 346/347); род обязан быть доказан материалом
                # (пара реально заменила единицу хоть в одном
                # примере — «замени море на лес» при частях без
                # «море» не доказывает род, сцена Е пробы).
                if not isinstance(selector, tuple):
                    continue
                if not _proven_replaced(selector, op, examples):
                    continue
            if not _proven(selector, op, counts):
                continue
            for _word, joiner in sep_words:
                if op is None and joiner == synpipe._natural_of(selector):
                    continue  # тождество — не работа
                work = synpipe.make(selector, op, joiner)[0]
                if all(work(given) == expected
                       for given, expected in examples) \
                        and any(work(given) != given
                                for given, _expected in examples):
                    return synpipe._name_of(selector, op, joiner)
    return None


def fit(examples: List[Tuple[str, str]],
        subject: str = "") -> Optional[str]:
    """Имя конвейера, воспроизводящего все примеры / None.

    Перебор пространства детерминизмом порядком. ЭТАП 338 — ДВЕ
    ДВЕРИ СКЛЕЙКИ (порядок честности): СЛОВАРЬ шести врождённых
    значений первый (точки прежних этапов побитово прежние);
    ЗАТЕМ — знак из МАТЕРИАЛА ответов («конвейер символ ,»).
    ЭТАП 345 — ТРЕТЬЯ дверь (селектор из МАТЕРИАЛА входов —
    разрез одиночным знаком, «конвейер знак - повтор 2 дефис»).
    ЭТАП 346 — операция «разворот» в переборе ПОСЛЕ операций
    таблицы: точки таблицы пробуются первыми (побитово прежние),
    разворот живёт ТОЛЬКО на выведенном селекторе (врождённые
    «слова с конца»/«переворот» — своя территория) и требует
    не-палиндромного доказательства рода. ЭТАП 347 — операция
    «сортировка» ПОСЛЕ разворота (второй род из опыта): та же
    территория врождённых кирпичей («слова по алфавиту»/«по
    алфавиту» — селектор только выведенный), род требует трёх
    единиц и неупорядоченного входа. ЭТАП 348 — операция
    «замена» ПОСЛЕ сортировки (третий род из опыта): пара
    читается из ПРЕДМЕТА просьбы (subject: «замени дом на лес»),
    род требует реально состоявшейся замены в примерах.
    """
    if not examples:
        return None
    known = _search(examples, SEP_WORDS, subject=subject)
    if known is not None:
        return _po_checked(known, examples, subject)
    by_joiner = _search(examples, _derived_joiners(examples),
                        subject=subject)
    if by_joiner is not None:
        return _po_checked(by_joiner, examples, subject)
    joiners = SEP_WORDS + _derived_joiners(examples)
    return _po_checked(
        _search(examples, joiners,
                selectors=_derived_selectors(examples),
                subject=subject),
        examples, subject)


def _po_checked(name: Optional[str],
                examples: List[Tuple[str, str]],
                subject: str) -> Optional[str]:
    """Сверка «по N» — размер групп против материала примеров (424).

    ЭТАП 424 (зона 3 раны 338-«по 3» красного хвоста; замер —
    tools/probe424_before.py, сцена Г): «голова N» (захват первых
    N единиц ОДНОЙ группой) ложно сходилась с «по N» (ГРУППЫ по N
    единиц) — на коротком входе «дом» захват N = 3 равен всей
    строке, монтаж ложно проживал и конвейером, и КАРТОЙ (дверь
    ПЕРЕД достройки: «повтор» удваивает вход, карта несёт тот же
    ложный конвейер внутри имени). Сверка живёт в fit — её
    спрашивает ЛЮБОЙ потребитель (карты, достройки, бутстрапы),
    а не только прямая fit_subject. Правило по ПРИМЕРАМ (материал
    человека, не имя): названо «по N», а какая-то полная группа
    ответа (кроме последней — она бывает короче) не несёт N
    единиц — работа противоречит материалу, честный None.
    Группы читает разбор ответа знаком склейки конвейера
    («д,о,м» -> [«д», «о», «м»]); чужое имя / не названо «по N» /
    ответ пуст — имя живёт прежним порядком.
    """
    if name is None or " по " not in " " + subject + " ":
        return name
    from . import numbers, synpipe

    named = numbers.named(subject)
    if not named:
        return name
    joiner = _joiner_of_name(name)
    if joiner is None:
        return name  # имя без знака склейки — групп не бывает
    size = max(named)
    for _given, expected in examples:
        if not expected:
            continue
        groups = expected.split(joiner) if joiner else [expected]
        full = [g for g in groups if g]
        if full and any(len(g) < size for g in full[:-1]):
            return None  # группа короче названного размера — подмена
    return name


def _joiner_of_name(name: str) -> Optional[str]:
    """Знак склейки ПО ПРИМЕНЕНИЮ: конвейер ИЛИ карта (ЭТАП 424).

    Конвейер («конвейер символ , …») — synpipe._parse; карта
    («карта слово … пробел») — synmap._parse, но знак ГРУПП
    ответа у карты живёт в ТЕЛЕ (конвейер применяет склейку
    к каждой единице: «д,о,м» режется запятой тела, не пробелом
    склейки слов карты). Тело карты из ОДНОГО конвейера — знак
    его склейки; тело из врождённых кирпичей — знак склейки
    карты (врождённые кирпичи не режут). Чужое имя — None:
    групп не бывает, сверке нечего сверять.
    """
    from . import synmap, synpipe

    if name.startswith("конвейер"):
        parsed = synpipe._parse(name)
        return None if parsed is None else parsed[2]
    if name.startswith("карта"):
        parsed = synmap._parse(name)
        if parsed is None:
            return None
        _selector, bricks, joiner = parsed
        if len(bricks) == 1 and bricks[0].startswith("конвейер"):
            inner = synpipe._parse(bricks[0])
            if inner is not None:
                return inner[2]  # группы режет тело-конвейер
        return joiner
    return None


def fit_subject(subject: str,
                examples: List[Tuple[str, str]]) -> Optional[str]:
    """Подгонка с МАТЕРИАЛОМ предмета: имя / None (честный отказ).

    ДВЕ валюты материала (прецедент «место 9» этапа 316): ЧИСЛО
    («по 2» -> 2, «на 3» -> 3, «дважды» -> 2) сверяется с числом
    операции общим кирпичиком numbers.named — названо число,
    которого операция не несёт (или конвейер без операции), —
    честный отказ; ЕДИНИЦА — по корню предмета («слов» -> слово,
    «букв» -> символ): человек, просящий слова, не должен получить
    растяжение букв. ЭТАП 345: выведенный селектор («знак -»)
    ЕДИНИЦАМ СЛОВАРЯ не равен — «повтори слова дважды» при
    разрезе знаком честно отказывает (подмена просьбы, сцена Ж
    пробы 345); слово единицы предмета вне словаря («части») не
    сверяется — истину решают примеры (граница v1, прецедент
    «миражами» 339). Материал не сходится с конвейером — честный
    отказ: учиться единице или числу, которых человек не просил,
    — подмена просьбы. ЭТАП 348: ПАРА замены — ТРЕТЬЯ валюта
    материала: «замени дом на лес» живёт парой в предмете,
    перебор читает её (subject_pair), а примеры ДОКАЗЫВАЮТ.
    """
    from . import synpipe

    fitted = fit(examples, subject)
    if fitted is None:
        return None
    selector, op, _joiner = synpipe._parse(fitted)
    for mark, marked in synpipe.UNIT_MARKS:
        if mark in subject and marked != selector:
            return None
    from . import numbers

    if op is None:
        op_numbers: set = set()
    elif op[0] == "круг":
        op_numbers = {op[2]}
    elif op[0] in ("разворот", "сортировка"):
        op_numbers = set()  # этап 346/347: у рода операции числа нет
    elif op[0] == "замена":
        op_numbers = set()  # этап 348: у пары замены числа нет
    else:  # «голова» и «повтор» — число второй позицией
        op_numbers = {op[1]}
    named = numbers.named(subject)
    if any(one not in op_numbers for one in named):
        return None
    # ЭТАП 424 — ЗОНА 3 (рана 338-«по 3» красного хвоста; замер —
    # tools/probe424_before.py, сцена Г): «голова N» (захват первых
    # N единиц ОДНОЙ группой) ложно сходилась с «по N» (ГРУППЫ по N
    # единиц) в сверке чисел — на коротком входе «дом» (3 буквы)
    # захват N = 3 равен всей строке, и монтаж ложно проживал.
    # СЕМАНТИКА ЧИСЛА РАЗЛИЧНА: «по N» в предмете растяжки задаёт
    # РАЗМЕР ГРУППЫ — в ответе каждая группа, кроме последней,
    # обязана нести N единиц; «голова N» собирает ОДНУ группу из
    # N первых единиц. Проверка — ПО ПРИМЕРАМ (материал человека,
    # не имя): названо «по N», а какая-то полная группа ответа
    # короче N — работа противоречит материалу, честный отказ.
    # Группы читает разбор ответа тем же знаком склейки (запятая
    # «д,о,м» -> [«д», «о», «м»]; пустых групп нет — не выдумывать).
    if " по " in " " + subject + " " and examples:
        for _given, expected in examples:
            if not expected:
                continue
            groups = expected.split(_joiner_of(fitted)) \
                if _joiner_of(fitted) else [expected]
            full = [g for g in groups if g]
            if full and any(len(g) < max(named) for g in full[:-1]):
                return None  # группа короче названного размера — подмена
    return fitted


def _joiner_of(name: str) -> Optional[str]:
    """Знак склейки конвейера по имени: «,» / None (чужое имя)."""
    from . import synpipe

    parsed = synpipe._parse(name)
    return None if parsed is None else parsed[2]
