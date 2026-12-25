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
4. РАЗЛИЧИТЕЛЬ НА ПРОБАХ: состояния поиска несут значения не только
   на примерах, но и на АВТОМАТИЧЕСКИХ пробах (поворот слов, сдвиг,
   обрез, +1 к числам, слияние первых чисел — материал самих
   примеров): две программы, СХОДЯЩИЕСЯ на примерах, но РАСХОДЯЩИЕСЯ
   на пробах, — две разные правды (дедупликация их не склеивает —
   урок живого замера: «хвост» и «фильтр» сходятся на примерах
   и различимы только слиянием чисел). Расхождение — честная
   просьба новой пары (та же валюта, что гейт 399 синтеза),
   различитель не рукописный, а порождённый из материала.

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
                          apply_steps, to_text)

# Потолки поиска (честные числа, та же валюта, что у синтеза).
MAX_DEPTH = 4          # шагов в программе
BEAM = 120             # состояний на уровень (луч, круговой по родам)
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
    тот же инвариант, что у перебора синтеза.
    """
    for name in sorted(PRIMITIVES):
        need = KIND[name]
        if need != "любой" and kind != "любой" and need != kind:
            continue
        arity = ARITY[name]
        if arity == 0:
            yield name, ()
        elif arity == 1:
            for one in consts:
                yield name, (one,)
        else:
            for left in consts:
                for right in consts:
                    yield name, (left, right)


def _score(state: tuple, expected: List[str]) -> int:
    """Ранг состояния луча: сверки с ответом + род значения.

    Род меряется ПО ОТВЕТУ (не глобально): «3 3» — список, «20» —
    число, «мод» — строка; состояние того же рода — ближе к правде
    (ранжирование честно при смешанных ответах батареи). Пробные
    позиции состояния в ранге не участвуют — пробы не примеры.
    """
    score = 0
    for value, answer in zip(state, expected):
        if to_text(value) == answer:
            score += 100
        elif " " in answer and isinstance(value, list):
            score += 10
        elif " " not in answer and answer.isdigit() \
                and isinstance(value, int):
            score += 10
        elif " " not in answer and not answer.isdigit() \
                and isinstance(value, str):
            score += 10
    return score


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


def _beam(grown: List[Tuple[tuple, tuple, tuple]],
          expected: List[str]) -> dict:
    """Луч уровня: круговой отбор по РОДАМ значений (детерминизм).

    Ранг внутри рода — свера с ответом (детерминированно: ранг,
    потом порядок появления); ПОРОДНОМ круге каждый род держит
    представительство в луче — промежуточный список не топится
    числовыми состояниями, когда ответ — число (урок живого замера:
    цепочка «фильтр -> произведение» терялась в луче из int-шума).
    """
    by_kind: dict = {}
    for state_key, state, steps in grown:
        by_kind.setdefault(_kind_of_state(state), []).append(
            (-_score(state, expected), state_key, state, steps))
    for pool in by_kind.values():
        pool.sort(key=lambda one: (one[0],))
    picked: List[Tuple[tuple, tuple, tuple]] = []
    while len(picked) < BEAM:
        took = False
        for kind in sorted(by_kind):
            pool = by_kind[kind]
            if not pool:
                continue
            rank, state_key, state, steps = pool.pop(0)
            picked.append((state_key, state, steps))
            took = True
            if len(picked) >= BEAM:
                break
        if not took:
            break
    return {one[0]: (one[1], one[2]) for one in picked}


def _enumerate(tracks: tuple, expected: List[str],
               consts: Tuple[int, ...],
               depth: int) -> List[Tuple[tuple, tuple]]:
    """Программы РОВНО заданной глубины, сходящиеся на примерах.

    Состояние несёт значения на ВСЕХ дорожках (примеры + пробы):
    две программы, сходящиеся на примерах, но расходящиеся на пробах,
    — РАЗНЫЕ состояния (дедупликация их не склеивает — иначе
    различитель умирал бы до своего часа). Луч каждого уровня —
    _beam (круговой по родам). Пустая цепочка (тождество) честно
    участвует — гейт тождества решит её судьбу после перебора.
    """
    level = {_key(tracks): (tracks, ())}
    seen = {_key(tracks)}
    found: List[Tuple[tuple, tuple]] = []
    if depth == 0 and _matches(tracks, expected):
        found.append((tracks, ()))
    for _step_index in range(depth):
        grown: List[Tuple[tuple, tuple, tuple]] = []
        for state_key, (state, steps) in level.items():
            kind = _kind_of_state(state)
            for name, const in _variants(kind, consts):
                new_state = tuple(apply_step(name, const, value)
                                  for value in state)
                if any(value is None for value in new_state):
                    continue
                new_key = _key(new_state)
                if new_key in seen:
                    continue
                seen.add(new_key)
                chained = steps + ((name, const),)
                grown.append((new_key, new_state, chained))
                if _step_index == depth - 1 \
                        and _matches(new_state, expected):
                    found.append((new_state, chained))
        if not grown:
            break
        level = _beam(grown, expected)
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


def find(subject: str, examples: List[_Example]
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
    """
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
    # Итеративное углубление: сначала короткие программы — честнее
    # (меньше шагов, меньше выдумки; та же философия, что «уровень 1»
    # гейта 399 синтеза). Различитель судится среди программ
    # МИНИМАЛЬНОЙ глубины: длинные вариации той же правды — шум
    # хвоста, не спор правд (урок отладки: «взять 2» после «больше 2»
    # расходится на пробах, хотя правда одна).
    for depth in range(1, MAX_DEPTH + 1):
        survivors = [
            steps for _state, steps in _enumerate(
                tracks, expected, consts, depth)
            if _verify_all(steps, examples)]
        survivors = [one for one in survivors
                     if not _is_identity(one, examples)]
        if not survivors:
            continue
        groups: dict = {}
        for steps in survivors:
            groups.setdefault(_behavior(steps, probes), []).append(steps)
        if len(groups) > 1:
            names = [describe(one[0]) for one in
                     sorted(groups.values(), key=lambda pool: repr(pool[0]))]
            return "пара", (len(groups), names[:3])
        subject_numbers = _subject_numbers(subject)
        candidates = [tuple((name, tuple(const)) for name, const in one)
                      for one in groups[next(iter(groups))]]
        canonical = min(candidates,
                        key=lambda one: (len(one), repr(one)))
        canonical = _prefer_subject(canonical, subject_numbers,
                                    examples, probes)
        return "ок", canonical
    return "не нашлось", None


def describe(steps) -> str:
    """Программа глазами человека: «слова -> длиннее 2 -> склей»."""
    return " -> ".join(
        name if not const else
        "{} {}".format(name, " ".join(str(one) for one in const))
        for name, const in steps)


def apply(steps, value):
    """Программа к значению: результат / None (обёртка языка)."""
    return apply_steps(steps, value)
