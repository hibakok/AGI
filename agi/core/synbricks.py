# -*- coding: utf-8 -*-
"""Словарь кирпичей синтеза: одна операция — один кирпич (этапы 156–159, 162, 165).

Синтез программ из примеров (synthesis.py) собирает новые способности
поиском композиций маленьких кирпичей-примитивов. Этот модуль — сам
СЛОВАРЬ: данные, а не логика; один кирпень — одна строка в BRICKS
(как предмет у позиционных систем — параметр, не копия кода). Этап 157
(зонт уровня 9 «Глобальных планов», разрыв 4 разбора: «словарь
кирпичей мал») вырос из 8 строковых операций до трёх семейств,
этап 159 — до ЧЕТЫРЁХ, этап 162 — до ПЯТИ (предикаты), этап 165 —
до ШЕСТИ (порядок слов):

- строки: переворот, регистр, первый, последний, по алфавиту,
  без повторов;
- числа: длина, сумма цифр, номер буквы (числа ходят строками —
  та же валюта, что у примеров «мир = 3»);
- списки и сравнения: слова по алфавиту, гласные, согласные,
  большее, меньшее;
- арифметика (этап 159): сумма, разность, произведение, частное,
  остаток — вход «2 3» становится «5»: впервые кирпичи ВЫЧИСЛЯЮТ
  вход, а не описывают его, и «сложи числа: 2 3 = 5, 4 6 = 10»
  находит настоящую программу поиском;
- предикаты (этап 162): равенство слов входа — «кот кот» -> «да»,
  «кот пес» -> «нет»: впервые кирпич отвечает СУЖДЕНИЕМ об входе
  («равные ли слова»), и класс задач «вход = да/нет» («посчитай
  равные: кот кот = да, кот пес = нет») становится посильным
  поиском — первый кирпич-условие, из которого растёт ветвление;
- порядок слов (этап 165): «слова с конца» — реверс порядка слов
  («мама мыла раму» -> «раму мыла мама»), «первые слова» — первые
  буквы слов («мама мыла раму» -> «м м р»): до этапа порядок слов
  был НЕВЫРАЗИМ ни одной композицией — живая проба сессии ловила
  только ЛОЖНУЮ сцепку «переворот → слова по алфавиту → переворот»
  (та сортирует, а не разворачивает: на двух словах сходится,
  на трёх ломается); кирпичи семейства честны на любом числе слов.

Честные правила словаря (одно на всё):

- функция кирпича принимает str и возвращает str / None — None
  значит «кирпич неприменим к входу» (сумма цифр без цифр,
  номер буквы без буквы), композиция с None не складывается
  и не выдумывает результат;
- код кирпича (лямбда для сборки модуля) обязан совпадать
  с живой функцией ДО БУКВЫ — проверка песочницы гоняется
  на собранном модуле, и расхождение честно краснеет (находка
  отладки этапа 156);
- новый кирпень — одна строка данных с парой «функция + код»:
  поиск, сборка и проверки подхватывают сами (правило методики:
  одно изменение — минимум мест правки).
"""
from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

from .synparam import ParamDict  # этап 309: выученные кирпичи решаются резолвером

# Гласные и согласные русского языка (кирпичи «гласные»/«согласные»).
VOWELS = "аеёиоуыэюя"
CONSONANTS = "бвгджзйклмнпрстфхцчшщ"

# Алфавит для кирпича «номер буквы»: а — 1 … я — 33 (33 буквы).
ALPHABET = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"


def _len_brick(value: str) -> Optional[str]:
    """Кирпич счёта: длина входа числом-строкой («мир» -> «3»)."""
    return str(len(value))


def _rev_brick(value: str) -> Optional[str]:
    """Кирпич переворота: вход задом наперёд («мир» -> «рим»)."""
    return value[::-1]


def _upper_brick(value: str) -> Optional[str]:
    """Кирпич регистра: вход заглавными («мир» -> «МИР»)."""
    return value.upper()


def _lower_brick(value: str) -> Optional[str]:
    """Кирпич регистра: вход строчными («МИР» -> «мир»)."""
    return value.lower()


def _first_brick(value: str) -> Optional[str]:
    """Кирпич начала: первый символ входа («мир» -> «м»)."""
    return value[:1] if value else None


def _last_brick(value: str) -> Optional[str]:
    """Кирпич конца: последний символ входа («мир» -> «р»)."""
    return value[-1:] if value else None


def _sort_brick(value: str) -> Optional[str]:
    """Кирпич порядка: символы входа по алфавиту («мир» -> «имир»)."""
    return "".join(sorted(value))


def _uniq_brick(value: str) -> Optional[str]:
    """Кирпич повтора: символы входа без повторов («ааб» -> «аб»)."""
    return "".join(dict.fromkeys(value))


def _tail_brick(value: str) -> Optional[str]:
    """Кирпич хвоста: вход без первого символа («брат» -> «рат»).

    ЭТАП 398 (задача «программа пишет программы», замер пробы 398,
    сцена Б): «вторая буква» была недостижима — «первый»/«последний»
    есть, входа без первого символа не было; теперь «вторая буква»
    — композиция «первый после хвоста» (глубина 2). Вход короче
    двух символов — None (хвоста нет).
    """
    return value[1:] if len(value) > 1 else None


def _glue_brick(value: str) -> Optional[str]:
    """Кирпич склейки: слова входа без пробелов («мама мыла» -> «мамамыла»).

    ЭТАП 398: ДВЕ естественные просьбы были недостижимы ОДНИМ
    отсутствием — «аббревиатура» (начала есть: «первые слова» дают
    «м м р», склейки не было) и «убери пробелы» (замер пробы 398,
    сцена Б). Пробелов нет — None (склеивать нечего).
    """
    if " " not in value:
        return None
    return "".join(value.split()) or None


def _wordcount_brick(value: str) -> Optional[str]:
    """Кирпич счёта слов: число слов входа («мама мыла раму» -> «3»).

    ЭТАП 398: «посчитай слова» была недостижима — «длина» считает
    только символы (замер пробы 398, сцена Б). Слов нет — None.
    """
    words = _words_of(value)
    return str(len(words)) if words else None


def _twice_brick(value: str) -> Optional[str]:
    """Кирпич повтора: вход дважды подряд («кот» -> «коткот»).

    ЭТАП 398: «повтори дважды» была недостижима — повтора строки
    не было вовсе (замер пробы 398, сцена Б). Пустой вход — None.
    """
    return value + value if value else None


def _digitsum_brick(value: str) -> Optional[str]:
    """Кирпич цифр: сумма цифр входа («12» -> «3», «45» -> «9»)."""
    digits = [int(ch) for ch in value if ch.isdigit()]
    return str(sum(digits)) if digits else None


def _letterindex_brick(value: str) -> Optional[str]:
    """Кирпич алфавита: номер первой буквы («а» -> «1», «я» -> «33»)."""
    first = value[:1].lower()
    return str(ALPHABET.index(first) + 1) if first in ALPHABET else None


def _vowels_brick(value: str) -> Optional[str]:
    """Кирпич гласных: гласные входа по порядку («мир» -> «и»)."""
    found = "".join(ch for ch in value.lower() if ch in VOWELS)
    return found or None


def _cons_brick(value: str) -> Optional[str]:
    """Кирпич согласных: согласные входа по порядку («мир» -> «мр»)."""
    found = "".join(ch for ch in value.lower() if ch in CONSONANTS)
    return found or None


def _words_brick(value: str) -> Optional[str]:
    """Кирпич списка: слова входа по алфавиту («зоя аня» -> «аня зоя»)."""
    return " ".join(sorted(value.split())) or None


def _max_brick(value: str) -> Optional[str]:
    """Кирпич сравнения: большее из чисел входа («3 5» -> «5»)."""
    numbers = [int(word) for word in value.split() if word.isdigit()]
    return str(max(numbers)) if numbers else None


def _min_brick(value: str) -> Optional[str]:
    """Кирпич сравнения: меньшее из чисел входа («3 5» -> «3»)."""
    numbers = [int(word) for word in value.split() if word.isdigit()]
    return str(min(numbers)) if numbers else None


# ---- семейство арифметики (этап 159: числа — ДЕЙСТВИЯ, не только ----
# ---- признаки; вход — числа-слова, ответ — число-строка)        ----

# Общий кирпичик разбора: числа входа одним выражением (для лямбд
# сборки — тот же список в каждом коде; живые функции зовут
# _numbers_of, коды повторяют выражение — паритет до буквы на пробах
# держит проверка этапа).
_NUMBERS_EXPR = "[int(w) for w in value.split() if w.isdigit()]"


def _numbers_of(value: str) -> Optional[List[int]]:
    """Числа входа как список: [2, 3] / None (этап 159).

    Общий кирпичик семейства арифметики (как VOWELS у гласных):
    «2 3» -> [2, 3], «кот 7» -> [7], «мир» -> None. Каждое число —
    целое слово из цифр; нецелые и отрицательные записи честно
    неприменимы (не выдумывать результат).
    """
    numbers = [int(word) for word in value.split() if word.isdigit()]
    return numbers or None


def _add_brick(value: str) -> Optional[str]:
    """Кирпич суммы: сложить все числа входа («2 3» -> «5»)."""
    numbers = _numbers_of(value)
    return str(sum(numbers)) if numbers else None


def _sub_brick(value: str) -> Optional[str]:
    """Кирпич разности: из первого вычесть сумму остальных («10 4» -> «6»)."""
    numbers = _numbers_of(value)
    return str(numbers[0] - sum(numbers[1:])) if numbers else None


def _mul_brick(value: str) -> Optional[str]:
    """Кирпич произведения: перемножить все числа входа («2 3» -> «6»)."""
    numbers = _numbers_of(value)
    if not numbers:
        return None
    result = 1
    for one in numbers:
        result *= one
    return str(result)


def _div_brick(value: str) -> Optional[str]:
    """Кирпич частного: первое число нацело на второе («12 3» -> «4»).

    Деление на ноль и одно число без пары — неприменимость (None):
    кирпич не выдумывает результат. Целочисленное деление — та же
    валюта, что у примеров «12 3 = 4» (не «4.0»).
    """
    numbers = _numbers_of(value)
    if not numbers or len(numbers) < 2 or numbers[1] == 0:
        return None
    return str(numbers[0] // numbers[1])


def _mod_brick(value: str) -> Optional[str]:
    """Кирпич остатка: первое по модулю второго («7 3» -> «1»)."""
    numbers = _numbers_of(value)
    if not numbers or len(numbers) < 2 or numbers[1] == 0:
        return None
    return str(numbers[0] % numbers[1])


# ---- семейство предикатов (этап 162: суждение об входе, ----
# ---- «вход = да/нет»; первый кирпич-условие для ветвления) ----

# Общий кирпичик разбора: слова входа одним выражением (паритет кода
# и живых функций — как _NUMBERS_EXPR у арифметики).
_WORDS_EXPR = "value.split()"


def _words_of(value: str) -> List[str]:
    """Слова входа как список: [«кот», «кот»] / None (этап 162).

    Общий кирпичик семейства предикатов: «кот кот» -> [«кот», «кот»],
    «мир» -> [«мир»] (одно слово — тоже список), «» -> None. Слова —
    целые алфавитно-цифровые куски по пробелам (как _numbers_of
    у арифметики: та же валюта, один разбор на всё).
    """
    words = value.split()
    return words or None


# ---- семейство порядка слов (этап 165: слова как СТРУКТУРА, ----
# ---- а не только строка; вход-кортеж по смыслу, не по протоколу) ----

def _wordrev_brick(value: str) -> Optional[str]:
    """Кирпич порядка: слова входа с конца («мама мыла раму» -> «раму мыла мама»).

    Этап 165 (зонт уровня 9, разрыв 4 разбора): до этапа порядок слов
    был НЕВЫРАЗИМ ни одной композицией — живая проба сессии: «обращение
    слов» находило только ЛОЖНУЮ сцепку «переворот → слова по алфавиту
    → переворот» (та сортирует, а не разворачивает: на двух словах
    сходится, на трёх ломается). Кирпич честен на любом числе слов;
    одно слово — честный возврат как есть (порядок один), пустой вход —
    None (неприменимость, не выдумка).
    """
    words = _words_of(value)
    if not words:
        return None
    return " ".join(words[::-1])


def _wordfirsts_brick(value: str) -> Optional[str]:
    """Кирпич начал: первые буквы слов через пробел («мама мыла раму» -> «м м р»).

    Этап 165: класс задач «первые буквы слов» был второй живой
    нерешаемой пробой сессии — ни одна композиция не выражала «по одной
    букве от каждого слова». Пустой вход — None; буква берётся
    по нормали юникода (срез [:1], как у «первый»).
    """
    words = _words_of(value)
    if not words:
        return None
    return " ".join(word[:1] for word in words)


def _same_brick(value: str) -> Optional[str]:
    """Кирпич равенства: все слова входа одинаковы («кот кот» -> «да»).

    Предикат-суждение (этап 162): вход «кот кот» -> «да», «кот пес» ->
    «нет». Одно слово — честное «да» (себе оно равно; пустой вход —
    None: неприменимость, не «да» о пустоте). Ответы «да»/«нет» —
    та же строковая валюта, что у примеров: поиск сверяет их точно.
    """
    words = _words_of(value)
    if not words:
        return None
    return "да" if all(word == words[0] for word in words) else "нет"


def _samefirst_brick(value: str) -> Optional[str]:
    """Кирпич первых букв: слова входа начинаются одинаково («мама мыла» -> «да»)."""
    words = _words_of(value)
    if not words:
        return None
    first = words[0][:1]
    return "да" if all(word[:1] == first for word in words) else "нет"


def _samelast_brick(value: str) -> Optional[str]:
    """Кирпич последних букв: слова входа кончаются одинаково («труд бегемот» -> «да»)."""
    words = _words_of(value)
    if not words:
        return None
    last = words[0][-1:]
    return "да" if all(word[-1:] == last for word in words) else "нет"


# Словарь кирпичей: имя -> (живая функция, код лямбды для сборки).
# Новый кирпень — одна строка здесь (данные, не логика). Код и живая
# функция обязаны совпадать до буквы (паритет проверяет мастерская;
# находка отладки этапа 156: код «без повторов» sorted(set(...))
# менял порядок — «ммии» давал «им», а не «ми»).
# ЭТАП 309 (столп «Самоулучшение структуры»): словарь — ParamDict
# (словарь с резолвером параметрических имён): обращение по имени
# выученного кирпича («сколько букв о») решается семьёй synparam —
# применение, бутстрап, сборка модуля и деревья видят выученные
# кирпичи без правки своих мест; «in» семью не спрашивает (врождённое
# имя — врождённое: словари поиска добавляют выученное явно).
BRICKS: Dict[str, Tuple[Callable[[str], Optional[str]], str]] = ParamDict({
    "длина": (_len_brick, "lambda value: str(len(value))"),
    "переворот": (_rev_brick, "lambda value: value[::-1]"),
    "заглавными": (_upper_brick, "lambda value: value.upper()"),
    "строчными": (_lower_brick, "lambda value: value.lower()"),
    "первый": (_first_brick, "lambda value: value[:1] if value else None"),
    "последний": (_last_brick, "lambda value: value[-1:] if value else None"),
    "по алфавиту": (_sort_brick, 'lambda value: "".join(sorted(value))'),
    # Код «без повторов» — dict.fromkeys: сохраняет порядок первых
    # вхождений (sorted(set(...)) менял порядок — проверка песочницы
    # честно краснела; находка отладки этапа 156).
    "без повторов": (_uniq_brick, 'lambda value: "".join(dict.fromkeys(value))'),
    # ЭТАП 398 (задача «программа пишет программы», замер пробы 398):
    # четыре примитива, закрывающие ПЯТЬ естественных просьб.
    "хвост": (
        _tail_brick,
        "lambda value: value[1:] if len(value) > 1 else None"),
    "склейка": (
        _glue_brick,
        'lambda value: "".join(value.split()) or None '
        'if " " in value else None'),
    "число слов": (
        _wordcount_brick,
        "lambda value: str(len(value.split())) "
        "if value.split() else None"),
    "повтор": (
        _twice_brick,
        "lambda value: value + value if value else None"),
    # Этап 157 — числа, списки, сравнения (зонт уровня 9).
    "сумма цифр": (
        _digitsum_brick,
        "lambda value: str(sum(int(ch) for ch in value if ch.isdigit())) "
        "if any(ch.isdigit() for ch in value) else None"),
    "номер буквы": (
        _letterindex_brick,
        'lambda value: str("абвгдеёжзийклмнопрстуфхцчшщъыьэюя"'
        ".index(value[:1].lower()) + 1) "
        'if value[:1].lower() in "абвгдеёжзийклмнопрстуфхцчшщъыьэюя" '
        "else None"),
    "гласные": (
        _vowels_brick,
        'lambda value: "".join(ch for ch in value.lower() '
        'if ch in "аеёиоуыэюя") or None'),
    "согласные": (
        _cons_brick,
        'lambda value: "".join(ch for ch in value.lower() '
        'if ch in "бвгджзйклмнпрстфхцчшщ") or None'),
    "слова по алфавиту": (
        _words_brick,
        'lambda value: " ".join(sorted(value.split())) or None'),
    "большее": (
        _max_brick,
        "lambda value: str(max(int(word) for word in value.split() "
        "if word.isdigit())) if any(word.isdigit() "
        "for word in value.split()) else None"),
    "меньшее": (
        _min_brick,
        "lambda value: str(min(int(word) for word in value.split() "
        "if word.isdigit())) if any(word.isdigit() "
        "for word in value.split()) else None"),
    # Этап 159 — семейство арифметики (зонт уровня 9 «Глобальных
    # планов», разрыв 4 разбора: кирпичи синтеза не умели числа-
    # ДЕЙСТВИЯ). Вход — числа-слова, ответ — число-строка; без чисел,
    # без пары (частное/остаток) и при делении на ноль — честный None.
    # Код — ОДНО выражение (протокол лямбд этапа 156: проверка паритета
    # исполняет код режимом eval); общий разбор чисел — выражение
    # _NUMBERS_EXPR, живые функции зовут _numbers_of — паритет до
    # буквы на пробах держит проверка этапа.
    "сумма чисел": (
        _add_brick,
        "lambda value: (lambda ns: str(sum(ns)) if ns else None)"
        "({})".format(_NUMBERS_EXPR)),
    "разность чисел": (
        _sub_brick,
        "lambda value: (lambda ns: str(ns[0] - sum(ns[1:])) "
        "if ns else None)({})".format(_NUMBERS_EXPR)),
    "произведение чисел": (
        _mul_brick,
        "lambda value: (lambda ns: str(__import__('math').prod(ns)) "
        "if ns else None)({})".format(_NUMBERS_EXPR)),
    "частное чисел": (
        _div_brick,
        "lambda value: (lambda ns: str(ns[0] // ns[1]) "
        "if ns and len(ns) > 1 and ns[1] != 0 else None)"
        "({})".format(_NUMBERS_EXPR)),
    "остаток чисел": (
        _mod_brick,
        "lambda value: (lambda ns: str(ns[0] % ns[1]) "
        "if ns and len(ns) > 1 and ns[1] != 0 else None)"
        "({})".format(_NUMBERS_EXPR)),
    # Этап 162 — семейство предикатов (зонт уровня 9 «Глобальных
    # планов», разрыв 4 разбора: до этапа кирпичи только описывали
    # или вычисляли вход — задачи-суждения «вход = да/нет» были
    # непосильны вовсе). Ответ — «да»/«нет» строкой: та же валюта,
    # что у примеров, поиск сверяет точно. Коды — одно выражение
    # (протокол лямбд этапа 156), общий разбор слов — _WORDS_EXPR.
    "равные слова": (
        _same_brick,
        'lambda value: (lambda ws: "да" if ws and all(w == ws[0] '
        "for w in ws) else (\"нет\" if ws else None))"
        "({})".format(_WORDS_EXPR)),
    "одинаковые первые": (
        _samefirst_brick,
        'lambda value: (lambda ws: "да" if ws and all(w[:1] == '
        'ws[0][:1] for w in ws) else ("нет" if ws else None))'
        "({})".format(_WORDS_EXPR)),
    "одинаковые последние": (
        _samelast_brick,
        'lambda value: (lambda ws: "да" if ws and all(w[-1:] == '
        'ws[0][-1:] for w in ws) else ("нет" if ws else None))'
        "({})".format(_WORDS_EXPR)),
    # Этап 165 — семейство порядка слов (зонт уровня 9 «Глобальных
    # планов», разрыв 4 разбора: до этапа порядок слов был невыразим —
    # «обращение слов» ловило только ложную сцепку с сортировкой).
    # «слова с конца» — реверс списка слов, «первые слова» — первые
    # буквы слов через пробел; протокол str -> str прежний, разбор
    # слов — общий _WORDS_EXPR (паритет кода и живых функций).
    "слова с конца": (
        _wordrev_brick,
        'lambda value: (lambda ws: " ".join(ws[::-1]) if ws else None)'
        "({})".format(_WORDS_EXPR)),
    "первые слова": (
        _wordfirsts_brick,
        'lambda value: (lambda ws: " ".join(w[:1] for w in ws) '
        "if ws else None)({})".format(_WORDS_EXPR)),
})
