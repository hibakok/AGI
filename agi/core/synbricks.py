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

# ЭТАП 400 (гигиена потолка, два семейства одним шагом):
# арифметика этапа 159 — synarith.py, семейство этапа 400 —
# synword.py (synwords.py занят семьёй «двойник слов» этапа 318);
# словарь BRICKS держит их строками данных здесь.
from .synarith import (_NUMBERS_EXPR, _add_brick, _div_brick, _mod_brick,
                       _mul_brick, _sub_brick)
from .synword import (_average_brick, _capital_brick, _countupper_brick,
                       _even_brick, _letters_brick, _meanlen_brick,
                       _nodigits_brick, _onlydigits_brick, _onlyupper_brick,
                       _parity_brick, _sortwords_brick, _swapfirst_brick,
                       _wordfirst_brick, _wordlast_brick, _wordlens_brick)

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
    # ЭТАП 400 (ШАГ 3 той же задачи, разведка probe399w; функции —
    # agi/core/synword.py: гигиена потолка 500, прецедент embedparts
    # 208 — словарь один, строки данных здесь, функции в семействе).
    "первое слово": (
        _wordfirst_brick,
        "lambda value: value.split()[0] "
        "if value.split() else None"),
    "последнее слово": (
        _wordlast_brick,
        "lambda value: value.split()[-1] "
        "if value.split() else None"),
    "длины слов": (
        _wordlens_brick,
        'lambda value: (lambda ws: " ".join(str(len(w)) for w in ws) '
        "if ws else None)({})".format(_WORDS_EXPR)),
    "только цифры": (
        _onlydigits_brick,
        'lambda value: "".join(ch for ch in value if ch.isdigit()) '
        "or None"),
    "без цифр": (
        _nodigits_brick,
        'lambda value: "".join(ch for ch in value '
        "if not ch.isdigit()) or None"),
    "с большой буквы": (
        _capital_brick,
        "lambda value: value[:1].upper() + value[1:] "
        "if value and value[:1].upper() != value[:1] else None"),
    "среднее чисел": (
        _average_brick,
        "lambda value: (lambda ns: str(sum(ns) // len(ns)) "
        "if ns else None)({})".format(_NUMBERS_EXPR)),
    "чётное число": (
        _even_brick,
        'lambda value: (lambda ns: "да" if ns and ns[0] % 2 == 0 '
        'else ("нет" if ns else None))({})'.format(_NUMBERS_EXPR)),
    # ЭТАП 405 (разведка probe403_before, сцена Б; функции —
    # agi/core/synword.py, прецедент этапа 400: строка данных здесь,
    # функция в семействе).
    "буквы по алфавиту в словах": (
        _sortwords_brick,
        'lambda value: (lambda ws: " ".join("".join(sorted(w)) '
        "for w in ws) if ws else None)({})".format(_WORDS_EXPR)),
    # ЭТАП 407 (разведка probe406_before, сцена В; функции —
    # agi/core/synword.py, прецедент этапов 400/405: строка данных
    # здесь, функция в семействе). Пять кирпичей по списку молчаний:
    # разложение, счёт и отбор заглавных, обмен голов слов,
    # средняя длина слов.
    "буквы через пробел": (
        _letters_brick,
        'lambda value: (lambda bs: " ".join(bs) if bs else None)'
        "([ch for ch in value if ch.isalpha()])"),
    "число заглавных": (
        _countupper_brick,
        "lambda value: str(sum(1 for ch in value if ch.isupper()))"),
    "только заглавные": (
        _onlyupper_brick,
        'lambda value: "".join(ch for ch in value if ch.isupper()) '
        "or None"),
    "первые буквы местами": (
        _swapfirst_brick,
        'lambda value: (lambda ws: " ".join(([ws[-1][0]] '
        "+ [w[0] for w in ws[:-1]])[i] + w[1:] "
        "for i, w in enumerate(ws)) "
        "if len(ws) >= 2 and all(ws) else None)"
        "({})".format(_WORDS_EXPR)),
    "средняя длина слов": (
        _meanlen_brick,
        "lambda value: (lambda ws: str(sum(len(w) for w in ws) "
        "// len(ws)) if ws else None)({})".format(_WORDS_EXPR)),
    # ЭТАП 411 (разведка probe411_before, молчания probe410/406;
    # функция — agi/core/synword.py, прецедент этапов 400/405/407:
    # строка данных здесь, функция в семействе). Чётность СЛОВОМ:
    # «чётное или нечётное число букв: дом = нечёт, море = чёт»
    # — валюта «да/нет» предиката 400 не переводится в «чёт/
    # нечёт» ни одной композицией; словарь растёт строкой данных.
    "чёт или нечёт": (
        _parity_brick,
        'lambda value: "чёт" if value and len(value) % 2 == 0 '
        "else (\"нечёт\" if value else None)"),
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
    # Этап 159 — семейство арифметики (функции — agi/core/
    # synarith.py, гигиена этапа 400: словарь один, строки здесь):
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
