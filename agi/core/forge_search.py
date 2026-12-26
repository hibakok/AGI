# -*- coding: utf-8 -*-
"""Кузница: поиск программы по примерам (этап 426).

Индуктивный синтез на общем языке (forge_lang): программа — цепочка
шагов «(примитив, константы)», применяемая к входу примера; поиск
перебирает цепочки с наблюдательной эквивалентностью и лучом
состояний (BEAM) — на среднем ПК поиск занимает доли секунды или
честно отказывается (потолки названы числами, та же валюта, что
потолки синтеза MAX_DEPTH/MAX_PROGRAMS).

Честность — ЧЕТЫРЕ универсальных гейта (вместо десятков предметных
гейтов замкнутого словаря — корень спирали ран синтеза закрыт
архитектурой):

1. ТОЧНОСТЬ: программа воспроизводит ВСЕ примеры (не «почти»);
2. СВЕЖАЯ ПАРА: примеров 4+ — последний НЕ УЧАСТВУЕТ в поиске,
   программа обязана сойтись и на нём (held-out; при 2–3 примерах
   гейт честно не работает — граница названа в докстринге find);
3. ТОЖДЕСТВО — НЕ РАБОТА: программа, возвращающая вход примера
   на всех примерах, способностью не считается (правило этапа 412
   синтеза, возведённое в универсальный гейт);
4. РАЗЛИЧИТЕЛЬ НА ПРОБАХ (ЭТАП 431 — ГЛАВНЫЙ ГЕЙТ): состояния
   поиска несут значения не только на примерах, но и на
   АВТОМАТИЧЕСКИХ пробах (поворот слов, сдвиг, обрез, +1 к числам,
   слияние первых чисел — материал самих примеров): две программы,
   СХОДЯЩИЕСЯ на примерах, но РАСХОДЯЩИЕСЯ на пробах, — две разные
   правды. Расхождение — честная просьба новой пары (та же валюта,
   что гейт 399 синтеза). ЭТАП 431 (рана — tools/probe431_before.py,
   сцена A): различитель обязан судить ВСЕ выжившие программы ДО
   гейта цены — прежде фильтр минимальной цены вырезал дорогие
   правды ДО спора, и кузница молча монтировала ЛОЖНУЮ способность
   («сумма чисел» = сумма_цифр: «10 20» -> «3», выживших правд 18 —
   замер tools/explore431_neighbors.py). Цена после различителя —
   только канон среди правд одного поведения (дешевизна — не
   аргумент истины).

Кирпичики модуля (по методике: вход, выход, функция):

- consts_of(subject, examples) -> (число, ...) — константы шагов:
  цифры предмета и примеров + числа-словом предмета («двух» -> 2)
  + 1, 2, 3; потолок MAX_CONSTS;
- find(subject, examples) -> (статус, данное):
  («ок», шаги) / («пара», None) / («не нашлось», None);
- apply(steps, value) -> значение / None — обёртка forge_lang;
- describe(steps) -> «слова -> длиннее 2 -> склей» — программа
  глазами человека.

Модуль — чистый поиск: ни про фразу, ни про состояние, ни про
файлы он не знает.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from .forge_lang import (ARITY, KIND, PRIMITIVES, apply_step,
                          apply_steps, bind, flatten, step_arity,
                          step_kind, to_text, unbind)

# Потолки поиска (честные числа, та же валюта, что у синтеза).
MAX_DEPTH = 4          # шагов в программе
BEAM = 120             # состояний на уровень (луч, круговой по родам)
PILLAR_BEAM = 30       # мест для опорных состояний (этап 427)
PILLAR_BONUS = 5       # бонус ранга за опорный шаг (этап 427)
LOOKAHEAD_BONUS = 40   # бонус «шаг до правды» в круге опор (427)
PILLAR_SLACK = 3       # запас развёрнутой цены для опорных программ
SEARCH_EXAMPLES = 4    # примеров в поиске (проверка — все)
MAX_CONSTS = 8         # констант шага
PROBE_CAP = 4          # автоматических проб различителя
MIN_EXAMPLES = 2       # та же валюта, что synparse

# Формы чисел-слов (именительный + падежи; точное совпадение —
# без префиксов: «дверь» не притворяется «двумя»).
_WORD_NUMBERS = {
    "один": 1, "одна": 1, "одно": 1, "одну": 1, "одной": 1,
    "одному": 1, "одним": 1,
    "два": 2, "две": 2, "двух": 2, "двум": 2, "двумя": 2,
    "двоих": 2, "двойка": 2,
    "три": 3, "трёх": 3, "трех": 3, "трем": 3, "трём": 3, "тремя": 3,
    "четыре": 4, "четырёх": 4, "четырех": 4, "четырём": 4,
    "четырем": 4, "четырьмя": 4,
    "пять": 5, "пяти": 5, "пятью": 5,
    "шесть": 6, "шести": 6, "шестью": 6,
    "семь": 7, "семи": 7, "семью": 7,
    "восемь": 8, "восьми": 8, "восемью": 8,
    "девять": 9, "девяти": 9, "девятью": 9,
    "десять": 10, "десяти": 10, "десятью": 10,
}

_Step = Tuple[str, Tuple[int, ...]]
_Example = Tuple[str, str]


def _word_number(word: str) -> Optional[int]:
    """Число-слово предмета: «двух» -> 2 / None (не число-слово)."""
    cleaned = "".join(ch for ch in word.lower() if ch.isalnum())
    return _WORD_NUMBERS.get(cleaned)


def _subject_numbers(subject: str) -> set:
    """Числа самой просьбы: цифры-токены + числа-слова («двух» -> 2)."""
    found = set()
    for token in subject.split():
        if token.isdigit() and len(token) <= 3:
            found.add(int(token))
        number = _word_number(token)
        if number is not None:
            found.add(number)
    return found


def consts_of(subject: str, examples: List[_Example]) -> Tuple[int, ...]:
    """Константы шагов из материала: цифры предмета и примеров +
    числа-слова предмета («слова длиннее ДВУХ букв» — константа 2
    живёт в самой просьбе) + 1, 2, 3 (частые фильтры); потолок
    MAX_CONSTS. Порядок возрастающий — детерминизм.
    """
    found = _subject_numbers(subject) | set((1, 2, 3))
    for given, expected in examples:
        for text in (given, expected):
            for token in text.split():
                if token.isdigit() and len(token) <= 3:
                    found.add(int(token))
    return tuple(sorted(found)[:MAX_CONSTS])


def _kind_of_state(state: tuple) -> str:
    """Род значений состояния: «строка»/«список»/«число»/«любой»."""
    kinds = set()
    for value in state:
        if isinstance(value, str):
            kinds.add("строка")
        elif isinstance(value, list):
            kinds.add("список")
        elif isinstance(value, int):
            kinds.add("число")
    if len(kinds) == 1:
        return kinds.pop()
    return "любой"


def _variants(kind: str, consts: Tuple[int, ...]):
    """Шаги, применимые к роду состояния: ((имя, константы), ...).

    Порядок детерминирован (имена и константы по алфавиту/возрасту) —
    тот же инвариант, что у перебора синтеза. ЭТАП 427: составные
    шаги (принятые умения) живут в том же переборе наравне с
    примитивами — род и арность через step_kind/step_arity (живой
    словарь COMPOSITE).
    """
    for name in sorted(set(PRIMITIVES) | set(_composite_names())):
        need = step_kind(name)
        if need is None:
            continue  # имя не живого языка (устаревшая привязка)
        if need != "любой" and kind != "любой" and need != kind:
            continue
        arity = step_arity(name)
        if arity is None:
            continue
        if arity == 0:
            yield name, ()
        elif arity == 1:
            for one in consts:
                yield name, (one,)
        else:
            for left in consts:
                for right in consts:
                    yield name, (left, right)


def _composite_names() -> tuple:
    """Живые составные шаги поиска (имена привязанных умений)."""
    from . import forge_lang

    return tuple(forge_lang.COMPOSITE)


def _matches(state: tuple, expected: List[str]) -> bool:
    """Состояние воспроизводит ответы всех примеров поиска
    (пробные позиции не сверяются — пробы не примеры)."""
    return all(to_text(value) == answer
               for value, answer in zip(state, expected))


def _freeze(value):
    """Значение в ключ состояния: список -> кортеж (хешируемый)."""
    if isinstance(value, list):
        return tuple(value)
    return value


def _key(state: tuple) -> tuple:
    """Ключ состояния: значения заморожены (наблюдательная
    эквивалентность меряется по ЗНАЧЕНИЯМ, не по типу контейнера)."""
    return tuple(_freeze(value) for value in state)


def _enumerate(tracks: tuple, expected: List[str],
               consts: Tuple[int, ...],
               depth: int, width: Optional[int] = None
               ) -> List[Tuple[tuple, tuple]]:
    """Программы РАЗВЁРНУТОЙ цены ДО заданной, сходящиеся на примерах.

    Состояние несёт значения на ВСЕХ дорожках (примеры + пробы):
    две программы, сходящиеся на примерах, но расходящиеся на пробах,
    — РАЗНЫЕ состояния (дедупликация их не склеивает — иначе
    различитель умирал бы до своего часа). Луч каждого уровня —
    _beam (круговой по родам). Пустая цепочка (тождество) честно
    участвует — гейт тождества решит её судьбу после перебора.

    ЭТАП 427: цена программы — развёрнутая (опора стоит свои базовые
    шаги, _step_cost); перебор — ОДИН проход до бюджета depth: чисто
    примитивные программы доходят до прежних 4 шагов, опорные —
    до 4 + PILLAR_SLACK развёрнутых (7) — потолок назван числом,
    перебор не взрывается. Формы вызова прежние: find зовёт
    _enumerate с depth = MAX_DEPTH (+slack внутри для опорных);
    программы РОВНО длины и ДО длины различаются гейтом тождества
    и каноном «короче — честнее» (найденные свёрнутые не длиннее
    найденных развёрнутых — та же честность, что итеративное
    углубление этапа 426).

    ЭТАП 429 (мягкие пробы; замер ДО кода — tools/probe429_before.py,
    сцена C, диагностика tools/diag429_scene_c.py): None на ПРОБЕ —
    НАБЛЮДАЕМОЕ ПОВЕДЕНИЕ, не смерть программы. Прежде неприменимость
    шага к ПРОБЕ (обрезок «а» из «а кот»: фильтр «длиннее 1» от
    одно-короткого слова пуст -> None) убивала программу ЦЕЛИКОМ —
    честная батарея «слова длиннее одной буквы» не монтировалась,
    а с ней и рост языка опорой (сцена C: Y-опора не собиралась).
    Замысел проб («ими меряют РАСХОЖДЕНИЕ выживших», docstring
    _probes) не требовал их исполнимости — докстринг и код
    разошлись, верит замеру код. Теперь None на пробе живёт
    в состоянии (значение дорожки; различитель честно видит его
    поведением, дальше от None шаги дают None — дорожка замерла),
    а None на ПРИМЕРЕ остаётся фатальной прежним порядком:
    _matches сверки примера с ответом None не переживает.
    """
    n_examples = len(expected)
    level = {_key(tracks): (tracks, ())}
    seen = {_key(tracks)}
    found: List[Tuple[tuple, tuple]] = []
    if depth == 0 and _matches(tracks, expected):
        found.append((tracks, ()))
    budget = depth + (PILLAR_SLACK if _composite_names() else 0)
    spent = 0
    reach: dict = {}  # кэш зоркого луча на ВЕСЬ поиск (этап 433)
    while spent < budget:
        grown: List[Tuple[tuple, tuple, tuple]] = []
        for state_key, (state, steps) in level.items():
            kind = _kind_of_state(state)
            for name, const in _variants(kind, consts):
                new_state = tuple(apply_step(name, const, value)
                                  for value in state)
                if any(value is None
                       for value in new_state[:n_examples]):
                    continue  # пример неприменим — программа не та
                new_key = _key(new_state)
                if new_key in seen:
                    continue
                seen.add(new_key)
                chained = steps + ((name, const),)
                grown.append((new_key, new_state, chained))
                if _matches(new_state, expected):
                    found.append((new_state, chained))
        if not grown:
            break
        from . import forge_rank

        level = forge_rank.beam(grown, expected, width, reach)
        spent += 1
    return found


def _probes(train: List[_Example]) -> List[str]:
    """Автоматические пробы различителя из материала примеров.

    Проба — та же форма входа, другой порядок/состав: поворот слов,
    сдвиг, обрез последнего; числовой вход — все числа +1 И слияние
    первых двух чисел (разводит «хвост» и «фильтр»: «1 4 5» и
    «14 5» для них разные правды). Пробы НЕ сверяются с ответами —
    ими меряют РАСХОЖДЕНИЕ выживших программ.
    """
    probes: List[str] = []
    for given, _ in train[:3]:
        words = given.split()
        if all(word.isdigit() for word in words) and words:
            probes.append(" ".join(str(int(w) + 1) for w in words))
            if len(words) >= 2:
                merged = words[0] + words[1]
                probes.append(" ".join([merged] + words[2:]))
            continue
        if len(words) >= 2:
            probes.append(" ".join(reversed(words)))
            probes.append(" ".join(words[1:] + words[:1]))
            probes.append(" ".join(words[:-1]))
        elif words:
            probes.append(words[0][::-1])
    out: List[str] = []
    for probe in probes:
        if probe not in out:
            out.append(probe)
    return out[:PROBE_CAP]


def _verify_all(steps, examples: List[_Example]) -> bool:
    """Программа воспроизводит ВСЕ примеры (включая свежую пару)."""
    return all(to_text(apply_steps(steps, given)) == expected
               for given, expected in examples)


def _is_identity(steps, examples: List[_Example]) -> bool:
    """Программа — тождество: ответ каждого примера равен входу.

    Правило этапа 412 синтеза («тождество — не работа»), возведённое
    в универсальный гейт: программа, возвращающая вход, работы
    не делает — способностью не считается.
    """
    return all(to_text(apply_steps(steps, given)) == given
               for given, _ in examples)


def _behavior(steps, probes: List[str]) -> tuple:
    """Поведение программы на пробах: значения ответов кортежем."""
    return tuple(to_text(apply_steps(steps, probe))
                 for probe in probes)


def _prefer_subject(steps, subject_numbers: set,
                    examples: List[_Example], probes: List[str]):
    """Константы из слов просьбы честнее выдуманных.

    «слова длиннее ДВУХ букв» с примерами, где нет слова длины 2, —
    фильтры 1 и 2 сходятся на материале (обе правды живы); канон
    берёт константу из САМОЙ просьбы (человек сказал «двух» — беру 2),
    если замена воспроизводит все примеры и НЕ меняет поведение
    на пробах. Жадно, по порядку шагов — детерминизм.
    """
    best = tuple(steps)
    if not subject_numbers:
        return best
    for index, (name, consts) in enumerate(best):
        for position, value in enumerate(consts):
            for candidate in sorted(subject_numbers):
                if candidate == value:
                    continue
                changed = consts[:position] + (candidate,) \
                    + consts[position + 1:]
                trial = best[:index] + ((name, changed),) \
                    + best[index + 1:]
                if _verify_all(trial, examples) \
                        and _behavior(trial, probes) \
                        == _behavior(best, probes):
                    best = trial
    return best


def find(subject: str, examples: List[_Example],
         skills: Optional[Tuple[Tuple[str, tuple], ...]] = None,
         budget: Optional[Tuple[int, int]] = None
         ) -> Tuple[str, Optional[tuple]]:
    """Поиск программы: («ок», шаги) / («пара», None) /
    («не нашлось», None).

    Гейты по порядку: материал (пар достаточно, входы различны,
    ответы различны — иначе правда одна, честная просьба пары);
    поиск (train = все примеры, при 4+ последний — свежая пара:
    в поиске не участвует, сверка обязана сойтись; при 2–3 парах
    гейт свежей пары не работает — названная граница честности,
    как SEARCH_EXAMPLES синтеза); тождество — не работа;
    различитель на пробах — выжившие с расходящимся поведением
    просят новую пару; единственная правда — каноническая программа
    (константы из слов просьбы, короче — честнее).

    ЭТАП 427 (бутстрап): skills — принятые умения ((предмет, шаги),
    ...), на время поиска привязываются как составные шаги языка
    (bind), после — снимаются (unbind, честный finally: язык живёт
    только внутри поиска). Опровергаемый предмет (сам искомый) —
    НЕ опора (сам-не-опора). Возвращённая программа может нести
    составные шаги; развёрнутая версия (flatten) доступна звоном —
    запись в реестр и модуль идёт развёрнутой (инвариант
    самодостаточности, прецедент — flatten синтеза этапа 158).

    ЭТАП 432 (ночная смена): budget = (глубина, ширина луча) —
    потолки живого поиска по умолчанию; ночной возврат к молчаниям
    ищет глубже и шире (те же гейты, тот же канон — растёт только
    бюджет, не честность).
    """
    bound: List[str] = []
    try:
        for name, steps in (skills or ()):
            if name == subject:
                continue  # сам искомый — не опора себе
            if bind(name, steps):
                bound.append(" ".join(name.split()))
        return _find_locked(subject, examples, budget)
    finally:
        for name in bound:
            unbind(name)


def _find_locked(subject: str, examples: List[_Example],
                 budget: Optional[Tuple[int, int]] = None
                 ) -> Tuple[str, Optional[tuple]]:
    """Сам поиск (живой словарь составных шагов уже привязан)."""
    if len(examples) < MIN_EXAMPLES:
        return "мало", None
    if len(set(given for given, _ in examples)) < MIN_EXAMPLES:
        return "мало", None  # один вход дважды — противоречие или эхо
    if len(set(answer for _, answer in examples)) < MIN_EXAMPLES:
        return "мало", None  # одна правда: совпадение, не смысл (399)
    train = examples[:-1] if len(examples) >= 4 else examples
    consts = consts_of(subject, examples)
    probes = _probes(train)
    tracks = tuple(given for given, _ in train) + tuple(probes)
    expected = [answer for _, answer in train]
    # ЭТАП 432: глубина/ширина — бюджет вызова (живой потолок —
    # по умолчанию; ночная смена этапа 432 ищет глубже). Один
    # проход до развёрнутого бюджета (этап 427): программы ДО
    # глубины, не РОВНО глубины — короткая честнее длинной той же
    # фильтрацией выживших по минимальной развёрнутой цене.
    depth = MAX_DEPTH if budget is None else budget[0]
    width = None if budget is None else budget[1]
    survivors = [
        steps for _state, steps in _enumerate(
            tracks, expected, consts, depth, width)
        if _verify_all(steps, examples)]
    survivors = [one for one in survivors
                 if not _is_identity(one, examples)]
    if survivors:
        # ЭТАП 431 (рана слепого фильтра цены — probe431_before,
        # сцена A; замер соседей — explore431_neighbors): различитель
        # судит ВСЕ выжившие программы ДО гейта цены — прежде фильтр
        # минимальной цены вырезал дорогие правды ДО их спора, и
        # кузница молча монтировала ЛОЖЬ («сумма чисел» = сумма_цифр:
        # «10 20» -> «3»), ложь становилась опорой будущих поисков.
        # Теперь спор всех правд решает различитель, цена выбирает
        # лишь ЗАПИСЬ среди правд одного поведения (дешевизна — не
        # аргумент истины).
        groups: dict = {}
        for steps in survivors:
            groups.setdefault(_behavior(steps, probes), []).append(steps)
        if len(groups) > 1:
            from . import forge_rank

            pools = sorted(
                groups.values(),
                key=lambda pool: (
                    min(forge_rank.cost(one) for one in pool),
                    repr(pool[0])))
            names = [describe(min(pool, key=lambda one: (
                forge_rank.cost(one), repr(one)))) for pool in pools]
            return "пара", (len(groups), names[:3])
        subject_numbers = _subject_numbers(subject)
        from . import forge_rank

        pool = [tuple((name, tuple(const)) for name, const in one)
                for one in groups[next(iter(groups))]]
        # ЭТАП 427: канон — РАЗВЁРНУТАЯ программа (только базовые
        # шаги): запись в реестр и модуль самодостаточны, переживают
        # перезапуск без живого словаря. Развёртка — честная мера
        # длины (составной шаг короче, но РАБОТЫ в нём больше):
        # короче — честнее — меряется развёрнутой ценой, потом
        # числом шагов, потом алфавитом (детерминизм прежний).
        flattened = []
        for one in pool:
            flat = flatten(one)
            if flat is not None and all(
                    name in PRIMITIVES for name, _const in flat):
                flattened.append(flat)
        candidates = flattened or pool
        canonical = min(candidates,
                        key=lambda one: (forge_rank.cost(one), len(one),
                                         repr(one)))
        canonical = _prefer_subject(canonical, subject_numbers,
                                    examples, probes)
        return "ок", canonical
    return "не нашлось", None


def describe(steps) -> str:
    """Программа глазами человека: «слова -> длиннее 2 -> склей».

    ЭТАП 427: составной шаг показывается скобками развёртки —
    «умение «слова длиннее двух букв»» не скрывает своей работы.
    """
    from . import forge_lang

    parts = []
    for name, const in steps:
        if name in forge_lang.COMPOSITE:
            inner = describe(forge_lang.COMPOSITE[name])
            parts.append("умение «{}» [{}]".format(name, inner))
            continue
        parts.append(name if not const else
                     "{} {}".format(name,
                                    " ".join(str(one) for one in const)))
    return " -> ".join(parts)


def apply(steps, value):
    """Программа к значению: результат / None (обёртка языка)."""
    return apply_steps(steps, value)
