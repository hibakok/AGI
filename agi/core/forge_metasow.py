# -*- coding: utf-8 -*-
"""Кузница: сам-сеятель — программа сама пишет исходник примитива
своего языка из молчаний (этап 470, первый кирпень шага 7 части 15
— R20 «кандидат-правка исходников»).

КОРЕННАЯ РАНА (замер ДО — tools/probe470_before.py, 4/4 сцены
КРАСНЫЕ живым оборотом; разведка — tools/explore470_wounds.py):
сеятель (436/458) растит словарь только двумя РУКОПИСНЫМИ
шаблонами семей; молчание вне семей спит вечно — словарь понятий
пишет человек. Требование 8 цели («самоулучшение СТРУКТУРЫ —
главное требование по определению владельца») не исполняется
нижним слоем языка.

ЛЕЧЕНИЕ — САМ-СЕЯТЕЛЬ над грамматикой тел (forge_grammar): ночь,
когда глубокий поиск молчит на ВСЕХ формах и семьи сеятеля не
берут материал, сама перебирает композиции грамматики (разборщик
× предикат × свёртка × константа материала) и пишет исходник
нового примитива, который:

- воспроизводит материал ОБУЧЕНИЯ (train), а при 4+ примерах —
  и свежую пару (последний пример вне выбора кандидата — та же
  валюта, что гейты кузницы);
- единственен по поведению на автоматических пробах (расходятся
  правды — посадки нет: спор разрешит различительная пара
  человека, не тишина — валюта гейта 399);
- не дублирует живой язык (поведение на пробах против каждого
  примитива словаря с константами материала — дубль не работа);
- проходит экран иммунитета при посадке (forge_vocab.apply:
  контракт чистоты AST, зонд поведения, спор имён — этап 457).

Посадка — событие роста ЯЗЫКА: отпечаток меняется, молчания
просыпаются, СЛЕДУЮЩАЯ ночная смена находит правду новым
примитивом и монтирует способность той же честной петлёй
(try_subject). Полный контур без человека: молчание -> сама
написала исходник -> посадила -> ночь нашла правду -> способность.

ЧЕСТНОСТЬ:

- сев — только по «deep»-молчаниям ТЕКУЩЕГО отпечатка (язык уже
  доказал бессилие: все формы поиска этим составом молчали);
- одна посадка за смену (после неё язык вырос — остальные молчания
  ещё не доказаны против выросшего языка: их сначала переберёт
  глубокий поиск следующей смены, как велит worth);
- спор правд и материал тоньше двух примеров — честное молчание
  сам-сеятеля (никаких посадок на догадках);
- сгенерированное тело — общая функция с константой на вызове:
  материал сеет ЗНАЧЕНИЕ, не код; тело проходит экран и переживает
  перезапуск (запись forge_vocab, экран на restore).

Кирпичики модуля (по методике: вход, выход, функция):

- practice(state) -> строка баннера / None — смена сам-сеятеля;
- _sowable(memory, fingerprint, state) -> живые «deep»-молчания
  текущего отпечатка (не смонтированные);
- _survivor(subject, examples) -> (имя, исходник, арность, род
  константы) / None — единственный выживший кандидат;
- _dedupes(имя, константа, пробы, предмет, примеры) -> дубль
  живого языка?
- _plant(имя, исходник, арность, род константы, state) -> посадка.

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


def practice(state) -> Optional[str]:
    """Смена сам-сеятеля: вырастила и посадила — строка баннера.

    Читает живые «deep»-молчания ТЕКУЩЕГО отпечатка (язык доказал
    бессилие на их материале), для каждого перебирает грамматику
    тел; выживший кандидат (точность train + свежая пара +
    единственное поведение на пробах + не-дубль) сажается через
    forge_vocab.apply (экран иммунитета). Одна посадка за смену —
    язык вырос, остальные молчания сначала честно переберёт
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
        name, code, arity, kind = survivor
        if not _plant(name, code, arity, kind, state):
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


def _call(func, pair: Optional[tuple], given: str):
    """Вызов кандидата на входе (константа — значением, не кодом)."""
    try:
        if pair:
            return func(given, pair[0])
        return func(given)
    except Exception:
        return None  # кандидат обязан быть полным: ошибка = неприменим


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
              ) -> Optional[Tuple[str, str, int, str]]:
    """Единственный выживший кандидат грамматики / None.

    Гейты по порядку (валюта кузницы): ТОЧНОСТЬ на train (свежая
    пара — последний пример при 4+ — вне выбора), СВЕЖАЯ ПАРА
    (выживший обязан сойтись и на ней), ЕДИНСТВЕННОЕ ПОВЕДЕНИЕ на
    автоматических пробах (расходятся правды — спор, посадки нет),
    НЕ-ДУБЛЬ живого языка. Канон среди равных: меньше строк тела,
    потом имя (детерминизм; «короче — честнее» той же валютой).
    """
    from . import forge_grammar, forge_lang, forge_search

    train = examples[:-1] if len(examples) >= MIN_FRESH else examples
    probes = forge_search._probes(train) or ("кот дом",)
    survivors = []
    for combo in forge_grammar.combos():
        code, arity, kind = forge_grammar.render(*combo)
        name = forge_grammar.name_of(*combo)
        function = _compile(code, name)
        if function is None:
            continue
        for value in forge_grammar.const_values(kind, subject,
                                                examples):
            pair = (value,) if kind else None
            if not all(forge_lang.to_text(
                    _call(function, pair, given)) == expected
                    for given, expected in train):
                continue  # точность обучения: пара вне выбора
            if not all(forge_lang.to_text(
                    _call(function, pair, given)) == expected
                    for given, expected in examples):
                continue  # свежая пара обязана сойтись
            behavior = tuple(forge_lang.to_text(
                _call(function, pair, probe)) for probe in probes)
            survivors.append((name, code, arity, kind, pair,
                              behavior, len(code.splitlines())))
    if not survivors:
        return None
    groups = {}
    for one in survivors:
        groups.setdefault(one[5], []).append(one)
    if len(groups) > 1:
        return None  # спор правд — различительную пару даст человек
    pool = groups[next(iter(groups))]
    for one in sorted(pool, key=lambda item: (item[6], item[0])):
        if _dedupes(_compile(one[1], one[0]), one[4], probes,
                    subject, examples):
            continue  # дубль живого языка — следующий кандидат
        return (one[0], one[1], one[2], one[3])
    return None  # вся группа — дубли (не работа)


def _dedupes(func, pair: Optional[tuple],
             probes: Tuple[str, ...], subject: str,
             examples: List[_Example]) -> bool:
    """Кандидат — поведенческий дубль примитива живого языка?

    Мера: поведение на пробах. Кандидат мерится СВОЕЙ функцией
    (она ещё не в языке — посадка после гейта), живой язык —
    примитивами PRIMITIVES с константой из материала (слова
    предмета для строковых, 1/2/3 для числовых). Полное совпадение
    на ВСЕХ пробах — дубль (посадка была бы вторым именем той же
    работы). Ограничение названо честно: пробы конечны, глубина
    сравнения — один шаг языка (композиции судит само молчание:
    составная правда нашлась бы поиском, молчания бы не было).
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
                    probes: Tuple[str, ...]) -> Optional[tuple]:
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


def _plant(name: str, code: str, arity: int, kind: str,
           state) -> bool:
    """Посадка выращенного тела в живой словарь (экран иммунитета
    внутри apply) и запись в data/forge_vocab.json; False — имя
    занято (уже выращен — дубль не работа) или экран забраковал.

    РОД КОНСТАНТЫ (458): «строка» объявляет словесные образцы —
    перебор поиска раздаёт их только строковым шагам (CONST_KIND);
    «ord»/«число» — целые, как у рукописных arity-1 (общий пул).
    """
    from . import forge_vocab

    if not forge_vocab.apply(name, "грамматика", code, arity,
                             "строка",
                             const="строка" if kind == "строка" else ""):
        return False
    data = forge_vocab.load(state.sandbox)
    entry = {
        "family": "грамматика",
        "code": code,
        "arity": arity,
        "kind": "строка",
    }
    if kind == "строка":
        entry["const"] = "строка"  # k — образец-слово предмета
    data[name] = entry
    forge_vocab.save(state.sandbox, data)
    return True
