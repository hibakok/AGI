# -*- coding: utf-8 -*-
"""Параметрический чертёж позиционных систем счисления (этап 125, R18 — шаг 4).

Ступень R18 «Программирование: новые способности» (docs/Лестница
AGI.md, этаж 6 «Собственный код» — столп миссии). Эскиз этапа 125
предлагал третий чертёж-копию («шестнадцатеричные числа тем же
строем»). Критический взгляд на код показал изъян: предметные части
двоичного чертежа (blueprint_binary.py, этап 124) на две трети —
один и тот же код, меняются только ДАННЫЕ: основание, алфавит цифр,
слово системы. Третья копия размножала бы дублирование — против
правила методики «внесение изменения — минимум мест правки».

Поэтому этап 125 переосмыслен: не копия, а КОНСТРУКТОР. Позиционная
система счисления целиком описывается данными (основание, алфавит
цифр, слово системы, стем, префикс) — этот модуль собирает чертёж
Blueprint из них: код кирпичика строится из общих кирпичиков
(brickparts.py: разбор вопроса lead, показ перевода render) и общих
предметных функций (value, обратный перевод, разбор хвоста), в
которые подставляются предметные данные. Двоичная способность
(этап 124) собирается тем же конструктором — проверки этапа 124
обязаны остаться зелёными, это условие переосмысления. Шестнадцатеричная
— первый предмет, добавленный СТРОКОЙ ДАННЫХ, а не файлом кода.

Зачем это цели (требование 9 «всемогущество», ключ — программирование):

- новая позиционная система (восьмеричная, любая) — теперь одна
  строка данных в blueprint_<предмет>.py, а не ~300 строк кода:
  каталог растёт данными, а не копиями;
- это первый шаг «чертежа чертежей» (план уровня 5 «Глобальных
  планов»): система описывает новый чертёж ПАРАМЕТРАМИ, из которых
  код собирается сам. Следующие ступени растят словарь таких
  конструкторов — пока их задаёт человек в коде, но форма уже
  «описание параметрами», а не «копия текста»;
- римские числа остаются отдельным чертежом (blueprint_roman.py):
  римская запись НЕ позиционная (значение буквы зависит от соседа,
  вычитание IV), честно не втискивается в позиционный конструктор —
  разные предметы = разные чертежи.

Честность конструктора (те же правила, что у чертежей этапов 123–124):

- собранный код — полноценный кирпичик по методике (докстринг,
  кирпичики с входом/выходом/функцией, самодостаточен, не
  импортирует agi), маркер первой строки blueprints.MARK;
- слово системы обязательно в вопросе (или префикс записи):
  арабские цифры — родная арифметика (numbers отвечает раньше),
  кирпичик не спорит с родными ветвями. Стем снимает все формы
  слова («двоичное», «в двоичной», «из двоичной» — один стем
  «двоичн»);
- каноническая запись без ведущих нулей («0» — запись нуля);
  префикс («0x») — часть записи, обе формы канонические, префикс
  честно не выдумывается для систем, где его нет (двоичная — «»);
- дроби, знаки, кириллица, чужие цифры — честный None: перевод
  только целых неотрицательных;
- таблица проверок — мастер-копия в модуле предмета (данные),
  прогоняется песочницей на живом коде.

Кирпичик модуля (по методике: вход, выход, функция):

- positional(subject, aliases, base, digits, word, stem, back,
  checks, example, prefix, doc) — данные системы -> Blueprint:
  код собирается подстановками (.replace, не .format: в коде
  есть свои фигурные скобки регексов — прецедент этапа 123).

Модуль — склад чертежей (как brickparts): знает только данные
и тексты; ни про консоль, ни про хранилище путей он не знает.
"""
from __future__ import annotations

import re
from typing import Tuple

from . import brickparts

# Шаблон кода позиционного кирпичика: {subject}, {base}, {digits},
# {canonical}, {word}, {stem}, {prefix}, {back} подставляются
# .replace-ами в positional(). Двойные бэкслеши в регексах —
# экранирование внутри шаблонной строки (в коде кирпичика они
# станут одинарными, как в BINARY_CODE этапа 124).
_TEMPLATE = '''# -*- coding: utf-8 -*-
# мой кирпичик: {subject} (написала сама — песочница новичка, этап 125)
"""{subject}: перевод из позиционной записи и вычисления с ней.

Этот модуль написан самой системой (Агни) в песочнице новичка —
ступень R18 «Программирование: новые способности». Способности
«{subject}» у программы не было: спрос копился в реестре не-умений
— теперь он закрывается петлёй «пробел → сама пишу → сама
проверяю → сама принимаю». Код собран по параметрическому чертежу
позиционных систем счисления (blueprint_base.py, этап 125) из общих
кирпичиков чертежей (brickparts.py: разбор вопроса, показ перевода)
и предметных данных: основание {base}, цифры «{digits}»{prefix_note}.
Файл — артефакт научения: переживает перезапуск, при новой просьбе
песочница может переписать его, править руками его не нужно.

Правила записи: каноническая форма без ведущих нулей («0» — запись
нуля){prefix_rule}. Дробных (запятая), знаков и кириллицы — честный
None: перевод только целых неотрицательных. Честность о родной
ветви: арабские цифры — родная арифметика программы (она вычисляет
«сколько будет 2+2» без всякого кирпичика), поэтому вопрос ОБЯЗАН
назвать систему явно («{word}», «из {genitive}») или префиксом
записи{prefix_rule} — без этого фраза остаётся родной.

Кирпичики модуля (по методике: вход, выход, функция):

- SUBJECT — маркер файла: предмет способности («{subject}»);
- value(token) — запись системы -> число / None (каноническая
  форма, только цифры «{digits}»);
- {back}(number) — целое число >= 0 -> запись системы / None;
- expression(phrase) — вопрос-вычисление со словом системы
  («{example_expr}») -> (a, «+», b) / None; просьба перевода
  («{example_ask}») -> (a, None, None);
- render(a, op, b) — честный текст ответа с показом перевода обеих
  сторон: «{example_render}»
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

SUBJECT = "{subject}"

# Предметные данные позиционной системы: основание и алфавит цифр.
BASE = {base}
DIGITS = "{digits}"

# Каноническая форма записи: ноль целиком, запись с префиксом
# или ведущая ненулевая цифра с цифрами алфавита (без ведущих
# нулей).
_CANONICAL = re.compile(r"{canonical}")

# Слово системы в вопросе: без него (и без префикса записи) родная
# арифметика отвечает раньше — кирпичик не спорит с родными ветвями.
# Стем покрывает все формы слова («{word}», «в {genitive}»).
_WORD = "{word}"
_STEM = "{stem}"
_PREFIX = "{prefix}"


def value(token: str) -> Optional[int]:
    """Запись системы -> число / None.

    «{sample}» -> {sample_number}; не-запись (чужая цифра, ведущий
    ноль, пусто) -> None — каноническая форма одна, выдумывать
    другие нечестно.
    """
    if not _CANONICAL.fullmatch(token):
        return None
    if _PREFIX and token.startswith(_PREFIX):
        token = token[len(_PREFIX):]
    total = 0
    for one in token:
        total = total * BASE + DIGITS.index(one)
    return total


def {back}(number: int) -> Optional[str]:
    """Целое число >= 0 -> запись системы / None.

    {sample_number} -> «{sample}»; -1 -> None (отрицательных
    в беззнаковой записи нет — выдумывать их нечестно).
    """
    if number < 0:
        return None
    if number == 0:
        return DIGITS[0]
    parts = []
    while number:
        parts.append(DIGITS[number % BASE])
        number //= BASE
    return "".join(reversed(parts))

''' + brickparts.LEAD_CODE + '''

def expression(phrase: str) -> Optional[Tuple[int, str, int]]:
    """Вопрос-вычисление со словом системы: (a, знак, b) / None.

    «{example_expr}» -> {expr_answer}; «считай в {genitive} 101
    + 11» -> то же; просьба перевода «{example_ask}» /
    «{example_back}» -> (a, None, None) — вторая сторона пустая,
    знак None (не вычисление, а перевод). Разбор вопроса — общий
    кирпичик lead (сколько будет / считай / переведи), дальше —
    предметный разбор со словом системы. «{example_one}» (одна
    запись с вопросным оборотом — перевода не просят) и «{example_def}»
    (определение) — честный None; без слова системы и префикса —
    тоже None: арабские цифры — родная арифметика, она отвечает
    раньше.
    """
    tail = lead(phrase)
    if tail is None:
        return None
    # Вопросный оборот — не просьба перевода: «сколько будет 101
    # двоичное» — число названо, перевода не просят; перевод живёт
    # только в просьбе («переведи») или вычислении (две записи
    # и операция).
    if phrase.lower().strip().startswith("сколько будет"):
        return _compute_only(tail, _WORD)
    return _expression(tail, _WORD)


def _compute_only(rest: str, word: str) -> Optional[Tuple[int, str, int]]:
    """Вычисление со словом системы: две записи и операция / None.

    «101 двоичное + 11» -> (5, «+», 3); одна запись — None:
    вычислить одно число нечем. Слово системы (или префикс записи)
    обязательно — честность о родной ветви: без него «сколько
    будет 101 + 11» — родная арифметика (numbers отвечает раньше).
    """
    cleaned = re.sub(r"[^\\w\\s+\\-]", " ", rest)
    tokens = cleaned.split()
    kept = [one for one in tokens if one != word and one != "в"
            and one != "из" and not one.startswith(_STEM)]
    system = _system_named(tokens)
    if not any(one != "+" and one != "-" and one != "плюс"
               and one != "минус" and not one.startswith("+")
               and not one.startswith("-")
               for one in kept) or not system:
        return None
    if len(kept) != 3 or kept[1] not in ("+", "плюс", "-", "минус"):
        return None
    a, b = value(kept[0]), value(kept[2])
    if a is None or b is None:
        return None
    return a, ("+" if kept[1] in ("+", "плюс") else "-"), b


def _expression(rest: str, word: str) -> Optional[Tuple[int, str, int]]:
    """Разбор хвоста: слово системы + две записи и операция / перевод.

    Слово системы (стем, с предлогами «из»/«в») снимается из хвоста,
    остаток — два токена с одной операцией (вычисление) или один
    токен-запись (перевод просьбой «переведи»). Не-записи и чужие
    слова — честный None.
    """
    cleaned = re.sub(r"[^\\w\\s+\\-]", " ", rest)
    tokens = cleaned.split()
    # Слово системы снимается где угодно среди токенов (вместе
    # с предлогами — они прилипают к нему в речи).
    kept = [one for one in tokens if one != word and one != "в"
            and one != "из" and not one.startswith(_STEM)]
    if not _system_named(tokens) or not kept:
        return None
    left = right = op = None
    if len(kept) == 3 and kept[1] in ("+", "плюс", "-", "минус"):
        left, op, right = kept[0], kept[1], kept[2]
    elif len(kept) == 1:
        # Просьба перевода: один токен-запись («из {genitive}» уже
        # снято словом системы, «переведи» — оборотом lead).
        compact = kept[0]
        for sign in ("+", "-"):
            if compact.count(sign) == 1:
                left, _sep, right = compact.partition(sign)
                op = sign
                break
        if op is None:
            left, right, op = compact, None, None
    elif len(kept) == 2:
        # «из {genitive} системы 1111» / «в {genitive2} 5»: после
        # снятия слова системы остался предлог и запись — запись
        # берётся одна (перевод, не операция). «в {genitive2} 5» —
        # просьба ОБРАТНОГО перевода: запись здесь — арабское число
        # (родное), ответ показывает его записью системы:
        # (число, None, None).
        records = [one for one in kept if value(one) is not None]
        natives = [one for one in kept if one.isdigit()]
        if len(records) == 1:
            left, right, op = records[0], None, None
        elif len(natives) == 1:
            left, right, op = natives[0], None, None
    if op is None and right is None:
        # Один токен без операции — перевод: (значение, None, None).
        # Направление названо предлогом: «в {genitive2} 255» — просьба
        # ОБРАТНОГО перевода, токен читается родным числом (арабские
        # цифры), даже если выглядит записью системы («255» — и цифры
        # шестнадцатеричной тоже); «из {genitive} ff» — прямой перевод,
        # токен обязан быть записью. Не-запись прямой просьбы («0101»,
        # «12») — честный None: родная ветвь чисел их не спрашивала.
        if left is None:
            return None
        if left.isdigit() and rest.startswith("в"):
            return int(left), None, None
        if value(left) is not None:
            return value(left), None, None
        return None
    if op is None:
        return None
    a, b = value(left), value(right)
    if a is None or b is None:
        return None
    return a, ("+" if op in ("+", "плюс") else "-"), b


def _system_named(tokens: list) -> bool:
    """Правда ли, что система названа: слово системы или префикс.

    «{word}» и «из {genitive}» — слово (стем); «{prefix}ff» —
    префикс записи. Без обоих родная арифметика отвечает раньше.
    """
    if any(one.startswith(_STEM) for one in tokens):
        return True
    return bool(_PREFIX) and any(
        one.startswith(_PREFIX) for one in tokens)

''' + brickparts.RENDER_CODE


def positional(subject: str, aliases: Tuple[str, ...], base: int,
               digits: str, word: str, stem: str, back: str,
               checks: tuple, example: str, prefix: str = "",
               genitive: str = "", genitive2: str = "",
               doc: dict = None) -> Blueprint:
    """Данные позиционной системы -> чертёж Blueprint.

    subject — главный предмет («двоичные числа»); aliases —
    псевдонимы; base — основание; digits — алфавит цифр по
    возрастанию («01», «0123456789abcdef»: первый знак — ноль);
    word — слово системы в вопросе («двоичное»); stem — стем,
    покрывающий все формы слова («двоичн»); back — имя функции
    обратного перевода в коде кирпичика (binary, hexa);
    checks — мастер-копия таблицы проверок предмета; example —
    пример-подсказка предмета; prefix — префикс записи («0x»),
    у систем без префикса честно пустая строка; genitive /
    genitive2 — родительные формы для докстринга («двоичной»);
    doc — предметные примеры докстринга (sample, sample_number,
    example_expr, example_ask, example_back, example_render,
    expr_answer, example_one, example_def).
    """
    zero = digits[0]
    nonzero = "".join(one for one in digits if one != zero)
    prefix_part = (re.escape(prefix) + "[" + digits + "]+|"
                   if prefix else "")
    canonical = (zero + "|" + prefix_part + "[" + nonzero + "]["
                 + digits + "]*")
    prefix_note = (", префикс записи «{0}»".format(prefix)
                   if prefix else "")
    prefix_rule = (", запись с префиксом («{0}ff») — тоже каноническая"
                   .format(prefix) if prefix else "")
    text = _TEMPLATE
    for old, new in (("{subject}", subject), ("{base}", str(base)),
                     ("{digits}", digits), ("{canonical}", canonical),
                     ("{word}", word), ("{stem}", stem),
                     ("{prefix}", prefix), ("{back}", back),
                     ("{prefix_note}", prefix_note),
                     ("{prefix_rule}", prefix_rule),
                     ("{genitive}", genitive or word),
                     ("{genitive2}", genitive2 or genitive or word)):
        text = text.replace(old, new)
    if doc:
        for key, value in doc.items():
            text = text.replace("{" + key + "}", str(value))
    # Класс Blueprint берётся в момент вызова, не при импорте
    # модуля (гигиена этапа 128): прямой импорт модуля конструктора
    # был циклическим через реестр blueprints — падал, хотя штатный
    # путь через пакет работал. Тот же фикс, что в blueprint_text.
    from .blueprints import Blueprint

    return Blueprint(subject, aliases, text, checks, example)
