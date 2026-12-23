# -*- coding: utf-8 -*-
"""Ветвление в синтезе: предикат выбирает ветвь, а не описывает вход (этап 164).

Разрыв 4 критического разбора (docs/Критический разбор.md), следующий
камень: этап 162 дал предикаты — кирпичи-СУЖДЕНИЯ («кот кот» -> «да»),
но ни одна композиция не могла ВЫБРАТЬ ветвь по суждению: линейный
конвейер str -> str не умеет «если равны — так, иначе — иначе». Человек
такое решает мгновенно; синтез — принципиально не мог. Этап 164
снимает потолок: программа получает ПОТОК УПРАВЛЕНИЯ.

Форма программы — дерево выбора (данные, не код):

    (("равные слова",), ("заглавными",), ("переворот",))

кортеж из трёх кортежей: (условие, ветвь-да, ветвь-нет); каждая
ветвь — обычная композиция кирпичей (может содержать и вложенные
деревья — узел-кортеж внутри линейной стороны исполняется как
подпрограмма). Пустая сторона () — отсутствие изменения: вход
возвращается как есть (тот же смысл, что у render кирпичика).

Кирпичики модуля (по методике: вход, выход, функция):

- apply(program, value, vocab) -> результат / None: исполнение любой
  формы — дерево, линейная, смешанная; None — ветвь неприменима
  (не выдумываем результат);
- search(examples, vocab) -> программа-дерево / None: ПОИСК ветвления
  «разделяй и властвуй» — предикат ДЕЛИТ примеры на стороны «да»/«нет»,
  каждая сторона ищется ЛИНЕЙНЫМ поиском synthesis.search (тем же,
  что находил программы до этапа); найдено всё — дерево собрано;
- gate(program, examples, vocab) -> правда ли дерево ЧЕСТНО (этап
  413): False — у дерева есть одиночная сторона, на чьей единственной
  паре линейный поиск находит ДВЕ и больше правд (совпадение
  не доказано), дерево — вероятная ложь; True — честно (у каждой
  стороны материал, или одиночная сторона с единственной правдой);
- flatten_tree(program, vocab) -> программа с развёрнутыми найденными
  именами, СТРУКТУРА ЖИВА (врождённые имена — самодостаточность
  реестра этапа 158) / None — незнакомое имя;
- describe(program) -> строка вида «если равные слова → заглавными,
  иначе → переворот»: человек видит СМЫСЛ программы, не только имена;
- tuplify(node) -> кортежи после JSON (реестр хранит списки) / None.

Поиск честен потолками: предикатов не больше MAX_PREDICATES (порядок
алфавитный — детерминизм: одна просьба — одна программа), вложенность
дерева не больше MAX_DEPTH_LEVELS; каждая сторона — линейный поиск
со своим потолком MAX_PROGRAMS. Честность наследована от синтеза:
все примеры обязаны сойтись точно; сторона без примеров — честный
None (условие без работы — не программа).

ЭТАП 413 — ГЕЙТ ОДИНОЧНОЙ СТОРОНЫ (рана, замер — tools/
probe413_before.py): батарея из ДВУХ пар делится любым различающим
предикатом 1-на-сторону, и каждая сторона дерева подгоняется
на ОДНОЙ паре — та самая недоопределённость «семья на одном
примере», от которой семьи честно отказывают MIN_EXAMPLES=2,
а дерево до этапа — нет: опечатанная батарея «молоко море = 4,
дом = 0» монтировала «если одинаковые последние → (число
заглавных), иначе → (длины слов → меньшее)» — применение врало
живым оборотом («молоко» -> 0 при правде 3). Гейт (прецедент
духа — гейт 399 «кандидаты спорят → просим различитель»):
дерево с одиночной стороной честно ТОЛЬКО когда линейный поиск
на её единственной паре находит ОДНУ правду; альтернатив две
и больше — правда не доказана, дерево НЕ собирается (сторона
с материалом >= 2 примеров гейтом не трогается — там правда
доказана примерами, замер сцены Б пробы: честное дерево 164
живо побитово).

Модуль знает кирпичи (synbricks.BRICKS) и синтез (synthesis.search —
линейный поиск сторон); ни про фразу, ни про состояние он не знает —
чистый механизм над словарём.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import synthesis
from .synbricks import BRICKS

# Потолки поиска ветвления (честные числа, как MAX_DEPTH синтеза):
# сколько предикатов перебрать (условия «равны/начинаются/кончаются
# одинаково» покрывают класс задач суждения) и глубина вложенности
# деревьев (ветвь, не собравшаяся линейно, ищется деревом глубже).
MAX_PREDICATES = 6
MAX_DEPTH_LEVELS = 2

# Пробные входы для распознавания предикатов: слова, числа, пустота.
PROBES = (
    "кот кот",
    "кот пес",
    "3 5",
    "мама мыла раму",
    "12 12",
    "мир",
    "",
)


def is_branching(program) -> bool:
    """Правда ли программа — дерево выбора: кортеж из трёх кортежей.

    Ветвление — (условие, ветвь-да, ветвь-нет): все три — кортежи.
    Линейная программа — кортеж строк; смешанная (дерево внутри
    линейной стороны) содержит строки — деревом не считается.
    """
    return (isinstance(program, (tuple, list)) and len(program) == 3
            and all(isinstance(side, (tuple, list)) for side in program))


def _is_predicate(name: str, vocab: Dict[str, tuple]) -> bool:
    """Правда ли кирпич — предикат: отвечает «да»/«нет» об входе.

    Предикат определяется ПОВЕДЕНИЕМ на пробах (не списком имён:
    найденная способность тоже может судить — бутстрап): кирпич,
    ответивший «да»/«нет» на любую пробу, — предикат. Битый кирпич
    (упал на пробе) предикатом не считается.
    """
    for probe in PROBES:
        try:
            if vocab[name][0](probe) in ("да", "нет"):
                return True
        except Exception:  # битый кирпич предикатом не считается
            return False
    return False


def predicates(vocab: Dict[str, tuple]) -> List[str]:
    """Имена предикатов словаря поиска (алфавит, потолок MAX_PREDICATES).

    Врождённые предикаты этапа 162 («равные слова», «одинаковые
    первые», «одинаковые последние») + найденные способности, чей
    ответ на пробах — суждение «да»/«нет» (найденный предикат служит
    условием новых деревьев — бутстрап жив и в ветвлении).
    """
    found = [name for name in sorted(vocab) if _is_predicate(name, vocab)]
    return found[:MAX_PREDICATES]


def apply(program, value: str,
          vocab: Optional[Dict[str, tuple]] = None) -> Optional[str]:
    """Исполняет программу любой формы на входе: результат / None.

    Дерево выбора — условие судит вход («да»/«нет»), исполнение
    уходит в выбранную ветвь (ветвь тоже может быть деревом);
    линейная — композиция кирпичей по порядку; смешанная — узлы-кортежи
    внутри линейной стороны исполняются как подпрограммы. None внутри —
    программа неприменима: не выдумываем результат. Словарь по
    умолчанию — врождённые кирпичи.
    """
    bricks = vocab if vocab is not None else BRICKS
    if is_branching(program):
        condition, yes, no = program
        verdict = apply(condition, value, bricks)
        side = yes if verdict == "да" else no if verdict == "нет" else None
        if side is None:
            return None  # условие неприменимо — не выдумываем результат
        return apply(side, value, bricks)
    current = value
    for node in program:
        current = (apply(node, current, bricks)
                   if isinstance(node, (tuple, list))
                   else bricks[node][0](current))
        if current is None:
            return None
    return current


def search(examples: List[Tuple[str, str]],
           vocab: Optional[Dict[str, tuple]] = None) -> Optional[tuple]:
    """Ищет программу с ветвлением: дерево выбора / None.

    Разделяй и властвуй: каждый предикат словаря делит примеры на
    стороны «да»/«нет» (предикат судит ВХОД примера); каждая сторона
    ищется линейным поиском synthesis.search — тем же, что находил
    программы до этапа. Все стороны нашлись — дерево собрано; хоть
    одна нет — предикат честно отвергается. Сторона без примеров —
    честный пропуск (условие без работы — не программа). Порядок
    перебора — алфавит предикатов (детерминизм).

    Вложенность: сторона, не собравшаяся линейно, снова проходит
    этот поиск — до MAX_DEPTH_LEVELS уровней дерева (потолок честно
    ограничивает перебор).
    """
    bricks = vocab if vocab is not None else BRICKS
    return _search(examples, bricks, predicates(bricks), MAX_DEPTH_LEVELS)


def _search(examples, vocab, predicate_names, depth) -> Optional[tuple]:
    """Рекурсивный поиск: деление предикатом, стороны — линейно/глубже."""
    for name in predicate_names:
        yes: List[Tuple[str, str]] = []
        no: List[Tuple[str, str]] = []
        for given, expected in examples:
            verdict = synthesis._apply((name,), given, vocab)
            (yes if verdict == "да" else no).append((given, expected))
        if not yes or not no:
            continue  # предикат не делит: суждение одно и то же
        yes_prog = _side(yes, vocab, predicate_names, depth)
        if yes_prog is None:
            continue
        no_prog = _side(no, vocab, predicate_names, depth)
        if no_prog is None:
            continue
        return ((name,), yes_prog, no_prog)
    return None


def _side(examples, vocab, predicate_names, depth) -> Optional[tuple]:
    """Программа одной стороны: линейная, глубже — дерево (потолок)."""
    linear = synthesis.search(examples, vocab)
    if linear is not None:
        return linear
    if depth <= 1:
        return None  # потолок вложенности: глубже не ищем
    return _search(examples, vocab, predicate_names, depth - 1)


# ЭТАП 413 — гейт одиночной стороны: одиночная сторона дерева
# (материал — один пример) обязана держать ОДНУ работу: две
# расходящиеся работы — совпадение не доказано, дерево не честно.
# Сторона с материалом >= 2 примеров не судится: её правда
# доказана примерами (замер сцены Б пробы 413).


def _side_examples(program, examples, bricks) -> dict:
    """Материал каждой стороны дерева: примеры батареи по суждению.

    Вход — дерево и батарея; выход — словарь «сторона -> [пары]»:
    рекурсивная проводка примеров по узлам (условие судит вход,
    выбранная ветвь собирает пару). Пустая сторона () — материал
    не собирается (нет программы — нет материала). Словарь —
    тот же, которым искали (бутстрап жив и в проводке гейта).
    """
    if not is_branching(program):
        return {}
    _condition, yes, no = program
    yes_pairs: List[Tuple[str, str]] = []
    no_pairs: List[Tuple[str, str]] = []
    for given, expected in examples:
        verdict = synthesis._apply(_condition, given, bricks)
        if verdict == "да":
            yes_pairs.append((given, expected))
        elif verdict == "нет":
            no_pairs.append((given, expected))
    return {side: pairs for side, pairs in
            ((yes, yes_pairs), (no, no_pairs)) if side}


def gate(program, examples,
         vocab: Optional[Dict[str, tuple]] = None) -> bool:
    """Правда ли дерево ЧЕСТНО: одиночные стороны доказаны / недоказаны.

    ЭТАП 413 (рана, проба — tools/probe413_before.py): сторона
    дерева на ОДНОМ примере — подгонка без доказательства; линейный
    поиск на этой паре находит первую правду по алфавиту, а правда
    ли она ОДНА — вопрос жизни дерева. Гейт перечисляет правды
    одиночных сторон (полный перебор уровня 1 и глубже — как поиск):

    - одна работа — сторона доказана единственностью (дерево
      честно: замер сцены Б — «кот кот = КОТ КОТ» держит только
      «заглавными», споры — синонимы той же работы);
    - две расходящиеся работы — совпадение не доказано (сцена А:
      «молоко море = 4» держит «длины слов → меньшее» и «номер
      буквы → последний», на слове входа «молоко» — 6 против 4)
      — дерево НЕ честно.

    Стороны с материалом >= 2 примеров и вложенные деревья
    проходятся рекурсивно: гейт судит КАЖДУЮ одиночную сторону.
    Линейная программа и дерево без одиночных сторон — честны.
    """
    if not is_branching(program) or not examples:
        return True
    bricks = vocab if vocab is not None else BRICKS
    material = _side_examples(program, examples, bricks)
    for side, pairs in material.items():
        if is_branching(side):
            # Вложенное дерево: одиночность меряется его узлами —
            # материал сторон следующего уровня.
            if not gate(side, pairs, bricks):
                return False
            continue
        if len(pairs) >= 2:
            continue  # правда доказана примерами (замер сцены Б)
        if not pairs:
            continue  # сторона без материала — не дерево поиска
        # Одиночная сторона: перечисляем правды уровня 1.
        if not _single_truth(side, pairs[0], bricks):
            return False
    return True


def _single_truth(side, pair, bricks) -> bool:
    """Правда ли у линейной стороны на единственной паре ОДНА правда.

    Перечисление честно breadth-first, как у поиска: программы
    уровня 1 (все кирпичи), затем уровня 2 и глубже — до первой
    РАЗНОЙ работы (две правды — совпадение не доказано, ложь);
    потолок перебора — MAX_PROGRAMS поиска (та же валюта: не
    доказано за потолком — не честно). Первая найденная правда
    обязана совпасть со стороной: поиск детерминирован (алфавит),
    сторона — его первый ответ; не совпала — батарея и дерево
    не из этого поиска (чужая программа — не честно).

    СИНОНИМЫ НЕ СПОРЯТ (падение первой редакции на замере сцены
    Б: «кот кот = КОТ КОТ» держат «заглавными» и «без цифр →
    заглавными» — «без цифр» на входе без цифр — тождество,
    работы одной правды две записи; прецедент syngate 409 —
    «синонимы работы не спрашиваются»). Спор — только РАСХОЖДЕНИЕ
    работ на материале пары (вход и слова входа — проводка
    _same_work): две правды, отвечающие РАЗНО на один материал,
    — совпадение не доказано.
    """
    from collections import deque

    given, expected = pair
    first = None
    tried = 0
    stack = deque([()])
    names = sorted(bricks)
    while stack:
        program = stack.popleft()
        if program:
            tried += 1
            made = synthesis._apply(program, given, bricks)
            if made == expected and made != given:
                if first is None:
                    first = program
                elif not _same_work(first, program, bricks, pair):
                    return False  # работы расходятся — спор правд
        if len(program) < synthesis.MAX_DEPTH:
            if tried > synthesis.MAX_PROGRAMS:
                break  # потолок перебора: недоказанное — не честно
            stack.extend(program + (name,) for name in names)
    return first is not None and first == tuple(side)


def _same_work(one, two, bricks,
               pair: Tuple[str, str]) -> bool:
    """Правда ли две программы — синонимы ОДНОЙ работы на материале.

    Материал — пара человека: ВХОД и слова входа. Ответ — не
    материал: он ВЫХОД правды, не свежий вход, и спор о нём не
    доказан учёбой (замер вложенного дерева пробы: «переворот»
    и «слова по алфавиту → переворот» на паре «гроза гром =
    морг азорг» расходятся только на ответе, а на входе и его
    словах сходятcя — дерево честно, проверка 164 заморозила
    его правду). Синонимы отвечают ОДИНАКОВО на всём материале;
    расхождение хотя бы на одном куске — две правды (прецедент
    syngate.distinct, та же проводка; замер сцены А: «длины
    слов → меньшее» и «номер буквы → последний» расходятся
    на слове входа «молоко» — 6 против 4). Молчание (None) — не
    расхождение: молчащая на куске правда не врёт на нём, спорят
    только два ОТВЕТА (замер сцены Б: «переворот» против «первые
    буквы местами → переворот» — вторая на одиночном слове
    молчит, работы на материале пары одна). Материал — только
    пара человека: гейт не выдумывает входов.
    """
    given, _expected = pair
    pieces = [given]
    pieces.extend(given.split())
    for piece in pieces:
        if not piece:
            continue
        left = synthesis._apply(one, piece, bricks)
        right = synthesis._apply(two, piece, bricks)
        if left is None or right is None:
            continue  # молчание — не спор: не врут на этом куске
        if left != right:
            return False  # работы расходятся — две правды
    return True


def flatten_tree(program, vocab: Optional[Dict[str, tuple]] = None):
    """Разворачивает найденные имена, СТРУКТУРА ЖИВА: программа / None.

    Правило самодостаточности этапа 158 (реестр несёт только врождённые
    имена) распространено на деревья: найденный кирпич внутри стороны
    заменяется своей программой — линейная раскладывается именами,
    дерево/смешанная встраивается узлом (структура сохранена — запись
    реестра воспроизводит примеры и без других записей). None —
    незнакомое имя (словарь изменился): программа не собирается.
    """
    bricks = vocab if vocab is not None else BRICKS
    if is_branching(program):
        sides = [flatten_tree(side, bricks) for side in program]
        if any(side is None for side in sides):
            return None
        return tuple(sides)
    flat = []
    for node in program:
        if isinstance(node, (tuple, list)):
            inner = flatten_tree(node, bricks)
            if inner is None:
                return None
            flat.append(inner)
        elif node in BRICKS:
            flat.append(node)
        elif node in bricks:
            sub = bricks[node][1]
            if isinstance(sub, (tuple, list)) and all(
                    isinstance(one, str) for one in sub):
                flat.extend(sub)  # линейная найденная — раскладывается
            else:
                inner = flatten_tree(sub, bricks)
                if inner is None:
                    return None
                flat.append(inner)  # дерево/смешанная — узлом
        else:
            return None
    return tuple(flat)


def describe(program) -> str:
    """Текст программы: человек видит смысл, а не только имена.

    Линейная — имена через «→» (как показывал синтез до этапа);
    дерево — «если <условие> → <да>, иначе → <нет>», ветви рекурсивно;
    смешанная — узлы-кортежи описываются своими текстами в скобках.
    """
    if is_branching(program):
        condition, yes, no = program
        return "если {} → ({}), иначе → ({})".format(
            describe(condition), describe(yes), describe(no))
    parts = [describe(node) if isinstance(node, (tuple, list)) else node
             for node in program]
    return " → ".join(parts)


def tuplify(node) -> Optional[tuple]:
    """Приводит узел дерева к кортежам (после JSON): программа / None.

    Реестр хранит программу списками (JSON не знает кортежей);
    восстановление обязано вернуть кортежи — та же форма, что
    у найденного поиском. None — узел не дерево и не список имён.
    """
    if isinstance(node, (tuple, list)):
        if node and all(isinstance(one, str) for one in node):
            return tuple(node)
        sides = [tuplify(one) for one in node]
        if sides and all(side is not None for side in sides):
            return tuple(sides)
    return None
