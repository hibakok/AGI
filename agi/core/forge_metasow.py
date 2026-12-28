# -*- coding: utf-8 -*-
"""Кузница: сам-сеятель — программа сама пишет исходник примитива
своего языка из молчаний (этапы 470/474, шаг 7 части 15 —
R20 «кандидат-правка исходников»).

КОРЕННАЯ РАНА 470 (замер ДО — tools/probe470_before.py, 4/4 сцены
КРАСНЫЕ живым оборотом; разведка — tools/explore470_wounds.py):
сеятель (436/458) растит словарь только двумя РУКОПИСНЫМИ
шаблонами семей; молчание вне семей спит вечно — словарь понятий
пишет человек. Требование 8 цели («самоулучшение СТРУКТУРЫ —
главное требование по определению владельца») не исполняется
нижним слоем языка.

КОРНЕНОЕ ЛЕЧЕНИЕ 470 — САМ-СЕЯТЕЛЬ над грамматикой тел
(forge_grammar): ночь, когда глубокий поиск молчит на ВСЕХ формах
и семьи сеятеля не берут материал, сама перебирает композиции
грамматики и пишет исходник нового примитива.

КОРЕННАЯ РАНА 474 (замер ДО — tools/probe474_before.py, 4/4 сцены
КРАСНЫЕ; первый по ценности остаток шага 7 части 15): грамматика
470 писала только АБСОЛЮТНЫЕ понятия (элемент против статической
константы k) и только для входов-строк. ПОНЯТИЯ-ОТНОШЕНИЯ —
«равный ПЕРВОМУ», «длиннее СРЕДНЕГО» — и тела-ВТОРЫЕ-ШАГИ цепочек
(вход — список: длины слов, первые буквы…) были невыразимы:
«deep»-молчание такого материала спит вечно, все будущие
композиции языка навсегда абсолютны.

ЛЕЧЕНИЕ 474 — САМ-СЕЯТЕЛЬ v2 над грамматикой v2:

- ДИНАМИЧЕСКИЕ предикаты (ссылка «первый/последний/средняя»
  вычисляется из самого входа) сажаются как прежде — телом
  с родом входа «строка»;
- тела со входом-СПИСКОМ сажаются после того, как кандидат
  доказан ЦЕПОЧКОЙ «префикс → тело» (префиксы — ЖИВЫЕ примитивы
  строка→список и их композиции со списочными шагами, открытие
  живьём, без закрытого словаря): сажается ТОЛЬКО ТЕЛО (род
  входа «список»), а всю цепочку собирает ночная смена-2 живым
  поиском — тот же паттерн, что 470: посадка — событие роста
  языка, правду монтирует следующий поиск;
- поведение кандидатов (гейт единственности) меряется на ОДНИХ
  И ТЕХ ЖЕ строковых пробах: тело-строка — напрямую, тело-список
  — через свой префикс: правды разных доменов честно группируются
  и спорят одной валютой.

ГЕЙТЫ (валюта кузницы, порядок прежний):

- ТОЧНОСТЬ на train (свежая пара — последний пример при 4+ —
  вне выбора кандидата);
- СВЕЖАЯ ПАРА (выживший обязан сойтись и на ней);
- ЕДИНСТВЕННОЕ ПОВЕДЕНИЕ на автоматических пробах (расходятся
  правды — посадки нет: спор разрешит различительная пара
  человека, не тишина);
- НЕ-ДУБЛЬ живого языка: тело-строка — против примитивов на
  строковых пробах; тело-список — против примитивов на
  ПРОБАХ-СПИСКАХ (префикс от проб). Цепочки-дубли закрыты самим
  молчанием: «deep» значит, что глубокий поиск уже не нашёл
  цепочку, воспроизводящую материал (граница названа честно).
- Посадка — экран иммунитета внутри forge_vocab.apply (457).

Кирпичики модуля (по методике: вход, выход, функция):

- practice(state) -> строка баннера / None — смена сам-сеятеля;
- _sowable(memory, fingerprint, state) -> живые «deep»-молчания
  текущего отпечатка (не смонтированные);
- _prefixes() -> живые цепочки строка→список (открытие живьём);
- _survivor(subject, examples) -> (имя, исходник, арность, род
  входа, род константы) / None — единственный выживший кандидат;
- _dedupes(func, pair, пробы, предмет, примеры) -> дубль живого
  языка? (пробы — строки ИЛИ списки: род знает вызвавший);
- _plant(имя, исходник, арность, род входа, род константы,
  state) -> посадка.

Модуль — смена над грамматикой и памятью молчаний: знает язык,
словарь и ночь; ни про фразу, ни про консоль он не знает. Зовётся
forge_night._seed_line ПОСЛЕ семей сеятеля (семьи — доказанный
быстрый путь; сам-сеятель — когда семьи молчат).
"""
from __future__ import annotations

import time
from typing import List, Optional, Tuple

_Example = Tuple[str, str]

# Потолки смены (средний ПК — требование 12): сколько молчаний
# перечитать и сколько стены дать перебору грамматики.
SOW_MAX = 4
SOW_SECONDS = 8.0

# Свежая пара: при 4+ примерах последний — вне выбора кандидата.
MIN_FRESH = 4

# Пробы открытия префиксов (474): живой примитив — кандидат
# в префиксы, если хоть на одной пробе даёт СПИСОК; буквы и цифры
# — обе жизни (длины живут на словах, числа — на цифрах).
_PREFIX_PROBES = ("ива дом", "42 7")


def practice(state) -> Optional[str]:
    """Смена сам-сеятеля: вырастила и посадила — строка баннера.

    Читает живые «deep»-молчания ТЕКУЩЕГО отпечатка (язык доказал
    бессилие на их материале), для каждого перебирает грамматику
    тел (вход-строка — напрямую, вход-список — цепочкой
    «префикс → тело»); выживший кандидат (точность train + свежая
    пара + единственное поведение на пробах + не-дубль) сажается
    через forge_vocab.apply (экран иммунитета). Одна посадка за
    смену — язык вырос, остальные молчания сначала честно переберёт
    глубокий поиск. None — сеять нечего: молчаний нет, все спорны
    или всё уже посажено.
    """
    from . import forge_grow, forge_memory

    fingerprint = forge_grow.fingerprint(state.sandbox, state)
    memory = forge_memory.load(state.sandbox)
    queue = _sowable(memory, fingerprint, state)
    if not queue:
        return None
    started = time.monotonic()
    for _asks, subject, entry in queue[:SOW_MAX]:
        if time.monotonic() - started > SOW_SECONDS:
            break  # потолок стены: смена честно уходит спать
        examples = [(given, expected)
                    for given, expected in entry.get("examples", [])]
        if len(examples) < 2:
            continue  # одна пара — совпадение, не закономерность
        survivor = _survivor(subject, examples)
        if survivor is None:
            continue  # истина спорна/вне грамматики — честно молчим
        name, code, arity, input_kind, kind = survivor
        if not _plant(name, code, arity, input_kind, kind, state):
            continue  # имя занято — уже выращен (дубль не работа)
        return ("Пока вас не было: моё молчание «{}» показало правду "
                "ВНЕ моего языка — я САМА написала исходник нового "
                "примитива «{}» (грамматика тел: разборщик, предикат, "
                "свёртка) и посадила его в свой словарь: язык вырос "
                "без человека. Следующая ночь проверит его поиском — "
                "спросите «{}: ...» — вычислю.".format(
                    subject, name, subject))
    return None


def _sowable(memory, fingerprint: tuple, state) -> List[tuple]:
    """Живые «deep»-молчания текущего отпечатка, по убыванию спроса.

    Отпечаток записи равен текущему — глубокий поиск ЭТИМ составом
    языка уже молчал на этом материале (иначе молчание ждало бы
    повторного поиска, а не сеяния). Смонтированные предметы молчать
    не могут (успех стирает запись — страховка честна).
    """
    out = []
    for subject, entry in memory.deep_silences():
        if subject in state.sandbox.subjects():
            continue  # говорящий предмет — не молчание
        if tuple(entry.get("fingerprint", ())) != tuple(fingerprint):
            continue  # язык вырос — молчание ждёт глубокого повтора
        out.append((memory.asked(subject), subject, entry))
    out.sort(key=lambda one: (-one[0], one[1]))  # спрос, потом алфавит
    return out


def _call(func, pair: Optional[tuple], value):
    """Вызов кандидата на значении (константа — значением, не кодом)."""
    try:
        if pair:
            return func(value, pair[0])
        return func(value)
    except Exception:
        return None  # кандидат обязан быть полным: ошибка = неприменим


def _prefixes() -> Tuple[Tuple[str, ...], ...]:
    """Живые цепочки-префиксы строка → список (для тел-вторых-шагов).

    Открытие ЖИВОЕ (закрытых словарей нет — валюта этапа 471):
    одношаговые — примитивы рода «строка» арности 0, дающие СПИСОК
    хоть на одной пробе («слова», «буквы», «числа», «гласные»…);
    двухшаговые — «строка→список» × живой «список→список» арности
    0 («длины» после «слов», «первые_буквы», «перевёрнутые»…).
    Выращенные примитивы входят сами: язык растёт — префиксы растут.
    Порядок сортирован — детерминизм перебора.
    """
    from . import forge_lang

    def _yields_list(name: str, value) -> bool:
        function = forge_lang.PRIMITIVES.get(name)
        if not callable(function):
            return False
        try:
            return isinstance(function(value), list)
        except Exception:
            return False

    firsts = []
    for name in sorted(forge_lang.PRIMITIVES):
        if forge_lang.ARITY.get(name) != 0:
            continue
        if forge_lang.KIND.get(name) != "строка":
            continue
        if any(_yields_list(name, probe) for probe in _PREFIX_PROBES):
            firsts.append(name)
    out = [(name,) for name in firsts]
    for second in sorted(forge_lang.PRIMITIVES):
        if forge_lang.ARITY.get(second) != 0:
            continue
        if forge_lang.KIND.get(second) != "список":
            continue
        for first in firsts:
            alive = False
            for probe in _PREFIX_PROBES:
                head = forge_lang.apply_step(first, (), probe)
                if head is None:
                    continue
                if _yields_list(second, head):
                    alive = True
                    break
            if alive:
                out.append((first, second))
    return tuple(sorted(out))


def _carry(prefix: Optional[Tuple[str, ...]], func, pair: Optional[tuple],
           value):
    """Кандидат на значении материала: тело-строка — напрямую,
    тело-список — цепочкой «префикс → тело» (префикс — живые
    шаги, тело — кандидат; None — неприменимость, не выдумка)."""
    if prefix is None:
        return _call(func, pair, value)
    from . import forge_lang

    head = forge_lang.apply_steps(
        tuple((step, ()) for step in prefix), value)
    if head is None:
        return None
    return _call(func, pair, head)


def _compile(code: str, name: str):
    """Кандидат в изолированном словаре (преамбула языка + тело),
    БЕЗ входа в живой язык; None — тело не исполнимо."""
    from . import forge_lang

    namespace = {}
    try:
        exec(compile(forge_lang._PREAMBLE,
                     "грамматика кузницы: общие кирпичики", "exec"),
             namespace)
        exec(compile(code, "грамматика кузницы: " + name, "exec"),
             namespace)
        function = namespace.get(name)
    except Exception:
        return None
    return function if callable(function) else None


def _survivor(subject: str, examples: List[_Example]
              ) -> Optional[Tuple[str, str, int, str, str]]:
    """Единственный выживший кандидат грамматики / None.

    Гейты по порядку (валюта кузницы): ТОЧНОСТЬ на train (свежая
    пара — последний пример при 4+ — вне выбора), СВЕЖАЯ ПАРА
    (выживший обязан сойтись и на ней), ЕДИНСТВЕННОЕ ПОВЕДЕНИЕ на
    автоматических пробах (расходятся правды — спор, посадки нет;
    пробы — СТРОКИ для всех доменов: тело-список меряется через
    свой префикс — правды разных доменов спорят одной валютой),
    НЕ-ДУБЛЬ живого языка. Канон среди равных: меньше строк тела,
    потом имя (детерминизм; «короче — честнее» той же валютой).
    """
    from . import forge_grammar, forge_lang, forge_search

    train = examples[:-1] if len(examples) >= MIN_FRESH else examples
    probes = forge_search._probes(train) or ("кот дом",)
    pools = {kind: forge_grammar.const_values(kind, subject, examples)
             for kind in ("строка", "число", "ord")}
    survivors = []
    for combo in forge_grammar.combos():
        code, arity, kind, input_kind = forge_grammar.render(*combo)
        name = forge_grammar.name_of(*combo)
        function = _compile(code, name)
        if function is None:
            continue
        carriers: List[Optional[Tuple[str, ...]]] = [None]
        if input_kind == "список":
            carriers = list(_prefixes())  # вход-список: префикс обязателен
        # ЭТАП 474: динамические предикаты БЕЗ константы (арность 0,
        # ссылка — из самого входа) — один проход с pair=None; в 470
        # все комбинации несли константу, случай не возникал.
        const_pool: Tuple[Optional[object], ...] = (
            pools.get(kind, ()) if kind else (None,))
        for prefix in carriers:
            for value in const_pool:
                pair = (value,) if kind else None
                if not all(forge_lang.to_text(
                        _carry(prefix, function, pair, given)) == expected
                        for given, expected in train):
                    continue  # точность обучения: пара вне выбора
                if not all(forge_lang.to_text(
                        _carry(prefix, function, pair, given)) == expected
                        for given, expected in examples):
                    continue  # свежая пара обязана сойтись
                behavior = tuple(forge_lang.to_text(
                    _carry(prefix, function, pair, probe))
                    for probe in probes)
                survivors.append((name, code, arity, kind, input_kind,
                                  pair, behavior, len(code.splitlines()),
                                  prefix))
    if not survivors:
        return None
    groups = {}
    for one in survivors:
        groups.setdefault(one[6], []).append(one)
    if len(groups) > 1:
        return None  # спор правд — различительную пару даст человек
    pool = groups[next(iter(groups))]
    for one in sorted(pool, key=lambda item: (item[7], item[0])):
        func = _compile(one[1], one[0])
        if one[8] is None:
            dedup = _dedupes(func, one[5], probes, subject, examples)
        else:
            # Тело-список: пробы-СПИСКИ (префикс от строковых проб).
            list_probes = []
            for probe in probes:
                head = forge_lang.apply_steps(
                    tuple((step, ()) for step in one[8]), probe)
                if head is not None:
                    list_probes.append(head)
            dedup = (not list_probes) or _dedupes(
                func, one[5], list_probes, subject, examples)
        if dedup:
            continue  # дубль живого языка — следующий кандидат
        return (one[0], one[1], one[2], one[4], one[3])
    return None  # вся группа — дубли (не работа)


def _dedupes(func, pair: Optional[tuple],
             probes: Tuple, subject: str,
             examples: List[_Example]) -> bool:
    """Кандидат — поведенческий дубль примитива живого языка?

    Мера: поведение на пробах (пробы — строки ИЛИ списки: род
    знает вызвавший; чужой род отвечает None — не совпадение).
    Кандидат мерится СВОЕЙ функцией (она ещё не в языке — посадка
    после гейта), живой язык — примитивами PRIMITIVES с константой
    из материала (слова предмета для строковых, 1/2/3 для числовых).
    Полное совпадение на ВСЕХ пробах — дубль (посадка была бы
    вторым именем той же работы). Ограничение названо честно:
    пробы конечны, глубина сравнения — один шаг языка (цепочки
    судит само молчание: «deep» — глубокий поиск цепочку уже
    искал и не нашёл).
    """
    from . import forge_grammar, forge_lang

    if func is None:
        return False  # кандидат не исполним — не нам судить о дубле
    mine = []
    for probe in probes:
        value = _call(func, pair, probe)
        if value is None:
            return False  # неприменим на пробах — не дубль
        mine.append(forge_lang.to_text(value))
    mine = tuple(mine)
    for other in sorted(forge_lang.PRIMITIVES):
        if forge_lang.ARITY.get(other) != (1 if pair else 0):
            continue  # чужая арность — разная работа
        values: Tuple[Optional[tuple], ...] = ((),)
        if pair:
            if forge_lang.CONST_KIND.get(other, "") == "строка":
                values = tuple((v,) for v in
                               forge_grammar.const_values(
                                   "строка", subject, examples))
            else:
                values = ((1,), (2,), (3,))
        for value in values:
            if pair and not value:
                continue  # арность не сходится
            theirs = _probe_behavior(other, value, probes)
            if theirs is not None and theirs == mine:
                return True
    return False


def _probe_behavior(name: str, pair: Optional[tuple],
                    probes: Tuple) -> Optional[tuple]:
    """Поведение кандидата на пробах: ответы кортежем / None.

    None — неприменим на пробах (чужой род): честное молчание,
    не совпадение. Ошибка вызова — тоже None (кирпичи полны).
    """
    from . import forge_lang

    function = forge_lang.PRIMITIVES.get(name)
    if not callable(function):
        return None
    out = []
    for probe in probes:
        try:
            if pair:
                value = function(probe, pair[0])
            else:
                value = function(probe)
        except Exception:
            return None
        out.append(forge_lang.to_text(value))
    return tuple(out)


def _plant(name: str, code: str, arity: int, input_kind: str,
           kind: str, state) -> bool:
    """Посадка выращенного тела в живой словарь (экран иммунитета
    внутри apply) и запись в data/forge_vocab.json; False — имя
    занято (уже выращен — дубль не работа) или экран забраковал.

    РОД ВХОДА (474): «строка» — тело живёт первым шагом программы;
    «список» — ВТОРЫМ (после живого префикса: «слова», «длины»…),
    поиск сочинит цепочку сам. РОД КОНСТАНТЫ (458/474): «строка»
    объявляет словесные образцы — перебор поиска раздаёт их только
    строковым шагам (CONST_KIND); «ord»/«число» — целые, как у
    рукописных arity-1 (общий пул).
    """
    from . import forge_vocab

    if not forge_vocab.apply(name, "грамматика", code, arity,
                             input_kind,
                             const="строка" if kind == "строка" else ""):
        return False
    data = forge_vocab.load(state.sandbox)
    entry = {
        "family": "грамматика",
        "code": code,
        "arity": arity,
        "kind": input_kind,
    }
    if kind == "строка":
        entry["const"] = "строка"  # k — образец-слово предмета
    data[name] = entry
    forge_vocab.save(state.sandbox, data)
    return True
