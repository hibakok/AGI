# -*- coding: utf-8 -*-
"""Кузница: общий язык программ способностей (этап 426).

КОРЕННАЯ РАНА (измерена живой пробой ДО кода — tools/probe426_
before.py): единственный орган «программа пишет программы» (синтез,
этапы 156–425) — ЗАМКНУТЫЙ мир строк. Его словарь — 47 готовых
строковых кирпичей: фильтр списка («слова длиннее двух букв»),
карта («длины слов»), свёртка («произведение чисел»), композиции
над числами и списками НЕВЫРАЗИМЫ ни одной композицией — проба ДО
код: отказ «перебрала композиции» или запасной ответ. Каждая новая
область требует новых рукописных кирпичей и новых гейтов честности
(спираль: ~30 модулей syn*, каждая правка гейта рождает новые раны).
Путь к требованию 9 цели («всемогущество — программирование»)
так не сходится: способность расти должна из ОДНОЙ общей основы.

ЛЕЧЕНИЕ КОРНЯ — общий язык программ: маленькие ОРТОГОНАЛЬНЫЕ
примитивы над ТИПАМИ (строка / число / список), из которых
композиция выражает ЛЮБУЮ способность этого мира — поиск по
примерам (forge_search) находит программу, forge_make пишет
настоящий Python-модуль, песочница принимает как ветвь опыта.
Честность даёт НЕ словарь готовых правд, а четыре универсальных
гейта (все — в forge_search): точное воспроизведение всех примеров,
свежая пара (held-out), «тождество — не работа», различитель
на автоматических пробах (две расходящиеся на пробах программы —
честная просьба новой пары, та же валюта, что гейт 399 синтеза).

ЕДИНЫЙ ИСТОЧНИК КОДА (прецедент blueprint.probe — исполненный код):
каждый примитив — строка исходника в _SOURCE; живая функция
ИСПОЛНЯЕТСЯ из этой строки при импорте, и ТА ЖЕ строка едет
в сгенерированный модуль способности. Живая функция и код модуля
совпадают В ПРИНЦИПЕ (не «по проверке»): расхождение исключено
конструкцией — прецедент правила этапа 156 («код кирпича обязан
совпадать с живой функцией ДО БУКВЫ»), доведённый до структуры.

Кирпичики модуля (по методике: вход, выход, функция):

- PRIMITIVES[name] -> живая функция (value, *константы) -> значение /
  None («неприменим» — та же валюта, что у кирпичей синтеза);
- CODE[name] -> исходник примитива (для сборки модуля);
- ARITY[name] -> сколько констант берёт шаг (0 / 1 / 2);
- KIND[name] -> род входа («строка» / «список» / «число» / «любой»)
  — данные для отсечения заведомо неприменимых шагов поиска;
- to_text(value) -> str / None — значение ответом человеку
  (число — цифрой, список — через пробел, строка — собой);
- apply_step(name, consts, value) -> значение / None — один шаг.

Модуль — чистые данные и функции языка: ни про фразу, ни про
состояние, ни про консоль он не знает (самый нижний слой кузницы).
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

# Префикс имён сгенерированных функций совпадает с именами примитивов:
# программа способности читается человеком как цепочка русских слов.

# Префикс кода: общие кирпичики значений, исполняются и здесь (живые
# функции ссылаются на них), и в каждом сгенерированном модуле
# (модуль самодостаточен — правило этапа 158).
_PREAMBLE = (
    "ГЛАСНЫЕ = 'аеёиоуыэюя'\n"
    "СОГЛАСНЫЕ = 'бвгджзйклмнпрстфхцчшщ'\n"
    "\n"
    "\n"
    "def _все_строки(items):\n"
    "    return bool(items) and all(isinstance(i, str) for i in items)\n"
    "\n"
    "\n"
    "def _все_числа(items):\n"
    "    return bool(items) and all(\n"
    "        isinstance(i, int) and not isinstance(i, bool)\n"
    "        for i in items)\n"
    "\n"
    "\n"
    "def _текст(value):\n"
    "    if value is None:\n"
    "        return None\n"
    "    if isinstance(value, str):\n"
    "        return value\n"
    "    if isinstance(value, int):\n"
    "        return str(value)\n"
    "    if isinstance(value, list) and value:\n"
    "        return ' '.join(str(i) for i in value)\n"
    "    return None\n"
)

# Словарь примитивов: имя -> исходник одного кирпича языка.
# Правила языка (одно на всех): функция принимает значение и свои
# константы; неверный род входа или пустой результат — None («шаг
# неприменим»), программа с None внутри не складывается дальше
# и не выдумывает результат (та же честность, что у synbricks).
_SOURCE = {
    # --- строка -> список ---
    "слова": (
        "def слова(x):\n"
        "    return x.split() if isinstance(x, str) and x.split() else None\n"
    ),
    "буквы": (
        "def буквы(x):\n"
        "    return list(x) if isinstance(x, str) and x else None\n"
    ),
    "числа": (
        "def числа(x):\n"
        "    if not isinstance(x, str):\n"
        "        return None\n"
        "    found = [int(t) for t in x.split() if t.isdigit()]\n"
        "    return found or None\n"
    ),
    "гласные": (
        "def гласные(x):\n"
        "    if not isinstance(x, str):\n"
        "        return None\n"
        "    found = [ch for ch in x if ch in ГЛАСНЫЕ]\n"
        "    return found or None\n"
    ),
    "согласные": (
        "def согласные(x):\n"
        "    if not isinstance(x, str):\n"
        "        return None\n"
        "    found = [ch for ch in x if ch in СОГЛАСНЫЕ]\n"
        "    return found or None\n"
    ),
    # --- список -> строка ---
    "склей": (
        "def склей(x):\n"
        "    if not isinstance(x, list) or not x:\n"
        "        return None\n"
        "    if not all(isinstance(i, (str, int)) for i in x):\n"
        "        return None\n"
        "    return ' '.join(str(i) for i in x)\n"
    ),
    "слитно": (
        "def слитно(x):\n"
        "    if not _все_строки(x):\n"
        "        return None\n"
        "    return ''.join(x)\n"
    ),
    # --- строка -> строка ---
    "верх": (
        "def верх(x):\n"
        "    return x.upper() if isinstance(x, str) and x else None\n"
    ),
    "низ": (
        "def низ(x):\n"
        "    return x.lower() if isinstance(x, str) and x else None\n"
    ),
    "первая": (
        "def первая(x):\n"
        "    return x[:1] if isinstance(x, str) and x else None\n"
    ),
    "последняя": (
        "def последняя(x):\n"
        "    return x[-1:] if isinstance(x, str) and x else None\n"
    ),
    "число": (
        "def число(x):\n"
        "    return int(x) if isinstance(x, str) and x.isdigit() else None\n"
    ),
    "сумма_цифр": (
        "def сумма_цифр(x):\n"
        "    if not isinstance(x, str):\n"
        "        return None\n"
        "    found = [int(ch) for ch in x if ch.isdigit()]\n"
        "    return sum(found) if found else None\n"
    ),
    # --- список -> список ---
    "длины": (
        "def длины(x):\n"
        "    if not _все_строки(x):\n"
        "        return None\n"
        "    return [len(w) for w in x]\n"
    ),
    "первые_буквы": (
        "def первые_буквы(x):\n"
        "    if not _все_строки(x) or not all(x):\n"
        "        return None\n"
        "    return [w[:1] for w in x]\n"
    ),
    "перевёрнутые": (
        "def перевёрнутые(x):\n"
        "    if not _все_строки(x):\n"
        "        return None\n"
        "    return [w[::-1] for w in x]\n"
    ),
    "чётные": (
        "def чётные(x):\n"
        "    if not _все_числа(x):\n"
        "        return None\n"
        "    return [i for i in x if i % 2 == 0] or None\n"
    ),
    "нечётные": (
        "def нечётные(x):\n"
        "    if not _все_числа(x):\n"
        "        return None\n"
        "    return [i for i in x if i % 2 != 0] or None\n"
    ),
    # --- свёртки списка -> число ---
    "сумма": (
        "def сумма(x):\n"
        "    return sum(x) if _все_числа(x) else None\n"
    ),
    "произведение": (
        "def произведение(x):\n"
        "    if not _все_числа(x):\n"
        "        return None\n"
        "    out = 1\n"
        "    for i in x:\n"
        "        out *= i\n"
        "    return out\n"
    ),
    "минимум": (
        "def минимум(x):\n"
        "    return min(x) if _все_числа(x) else None\n"
    ),
    "максимум": (
        "def максимум(x):\n"
        "    return max(x) if _все_числа(x) else None\n"
    ),
    # --- над любым родом (строка И список) ---
    "обрат": (
        "def обрат(x):\n"
        "    if isinstance(x, str) and x:\n"
        "        return x[::-1]\n"
        "    if isinstance(x, list) and x:\n"
        "        return list(reversed(x))\n"
        "    return None\n"
    ),
    "сортировка": (
        "def сортировка(x):\n"
        "    if isinstance(x, str) and x:\n"
        "        return ''.join(sorted(x))\n"
        "    if isinstance(x, list) and x:\n"
        "        try:\n"
        "            return sorted(x) or None\n"
        "        except TypeError:\n"
        "            return None\n"
        "    return None\n"
    ),
    "уникальные": (
        "def уникальные(x):\n"
        "    if isinstance(x, str) and x:\n"
        "        return ''.join(dict.fromkeys(x))\n"
        "    if isinstance(x, list) and x:\n"
        "        return list(dict.fromkeys(x))\n"
        "    return None\n"
    ),
    "хвост": (
        "def хвост(x):\n"
        "    if isinstance(x, (str, list)) and len(x) > 1:\n"
        "        return x[1:]\n"
        "    return None\n"
    ),
    "длина": (
        "def длина(x):\n"
        "    if isinstance(x, (str, list)) and x:\n"
        "        return len(x)\n"
        "    return None\n"
    ),
    "к_строке": (
        "def к_строке(x):\n"
        "    return _текст(x)\n"
    ),
    # --- с константой: число -> число ---
    "умножить": (
        "def умножить(x, n):\n"
        "    if isinstance(x, int) and not isinstance(x, bool):\n"
        "        return x * n\n"
        "    return None\n"
    ),
    "прибавить": (
        "def прибавить(x, n):\n"
        "    if isinstance(x, int) and not isinstance(x, bool):\n"
        "        return x + n\n"
        "    return None\n"
    ),
    # --- с константой: фильтры списка ---
    "длиннее": (
        "def длиннее(x, n):\n"
        "    if not _все_строки(x):\n"
        "        return None\n"
        "    return [w for w in x if len(w) > n] or None\n"
    ),
    "короче": (
        "def короче(x, n):\n"
        "    if not _все_строки(x):\n"
        "        return None\n"
        "    return [w for w in x if len(w) < n] or None\n"
    ),
    "больше": (
        "def больше(x, n):\n"
        "    if not _все_числа(x):\n"
        "        return None\n"
        "    return [i for i in x if i > n] or None\n"
    ),
    "меньше": (
        "def меньше(x, n):\n"
        "    if not _все_числа(x):\n"
        "        return None\n"
        "    return [i for i in x if i < n] or None\n"
    ),
    "взять": (
        "def взять(x, n):\n"
        "    if not isinstance(x, list) or n < 1:\n"
        "        return None\n"
        "    return x[:n] or None\n"
    ),
    "с_конца": (
        "def с_конца(x, n):\n"
        "    if not isinstance(x, list) or n < 1:\n"
        "        return None\n"
        "    return x[-n:] or None\n"
    ),
    "номер": (
        "def номер(x, i):\n"
        "    if not isinstance(x, list) or not 1 <= i <= len(x):\n"
        "        return None\n"
        "    return x[i - 1]\n"
    ),
    # --- с двумя константами: срез ---
    "часть": (
        "def часть(x, i, j):\n"
        "    if not isinstance(x, (str, list)) or i < 1 or j < i:\n"
        "        return None\n"
        "    return x[i - 1:j] or None\n"
    ),
}

# Живые функции языка: исполняются из тех же строк, что едут
# в сгенерированные модули (совпадение в принципе, не по проверке).
_NS: Dict[str, Any] = {}
exec(compile(_PREAMBLE, "язык кузницы: общие кирпичики", "exec"), _NS)
for _name, _code in _SOURCE.items():
    exec(compile(_code, "язык кузницы: " + _name, "exec"), _NS)

# Публичная поверхность: имя -> живая функция; код — для сборки.
PRIMITIVES: Dict[str, Any] = {name: _NS[name] for name in _SOURCE}
CODE: Dict[str, str] = dict(_SOURCE)

# Сколько констант берёт шаг (для поиска: варианты шага).
ARITY: Dict[str, int] = {
    "слова": 0, "буквы": 0, "числа": 0, "гласные": 0, "согласные": 0,
    "склей": 0, "слитно": 0, "верх": 0, "низ": 0, "первая": 0,
    "последняя": 0, "число": 0, "сумма_цифр": 0, "длины": 0,
    "первые_буквы": 0, "перевёрнутые": 0, "чётные": 0, "нечётные": 0,
    "сумма": 0, "произведение": 0, "минимум": 0, "максимум": 0,
    "обрат": 0, "сортировка": 0, "уникальные": 0, "хвост": 0,
    "длина": 0, "к_строке": 0,
    "умножить": 1, "прибавить": 1, "длиннее": 1, "короче": 1,
    "больше": 1, "меньше": 1, "взять": 1, "с_конца": 1, "номер": 1,
    "часть": 2,
}

# Род входа примитива (для отсечения неприменимых шагов поиска):
# «строка», «список», «число» или «любой».
KIND: Dict[str, str] = {
    "слова": "строка", "буквы": "строка", "числа": "строка",
    "гласные": "строка", "согласные": "строка", "верх": "строка",
    "низ": "строка", "первая": "строка", "последняя": "строка",
    "число": "строка", "сумма_цифр": "строка",
    "склей": "список", "слитно": "список", "длины": "список",
    "первые_буквы": "список", "перевёрнутые": "список",
    "чётные": "список", "нечётные": "список", "сумма": "список",
    "произведение": "список", "минимум": "список", "максимум": "список",
    "длиннее": "список", "короче": "список", "больше": "список",
    "меньше": "список", "взять": "список", "с_конца": "список",
    "номер": "список",
    "умножить": "число", "прибавить": "число",
    "обрат": "любой", "сортировка": "любой", "уникальные": "любой",
    "хвост": "любой", "длина": "любой", "к_строке": "любой",
    "часть": "любой",
}

# Живой кирпичик значения-в-текст (общий с преамбулой модулей).
to_text = _NS["_текст"]

# ---- БУТСТРАП КУЗНИЦЫ (этап 427) ----
# Принятая способность становится ШАГОМ языка: имя предмета -> его
# базовые шаги. Живой словарь (не в реестре): на время поиска умения
# привязываются bind-ом, после — снимаются unbind-ом. Словарь пуст
# в момент импорта: язык без опыта — прежние 38 примитивов; с опытом
# язык РАСТЁТ (R20: поиск опирается на принятое им же самим).
COMPOSITE: Dict[str, tuple] = {}


def bind(name: str, steps) -> bool:
    """Привязывает умение как шаг языка: имя -> базовые шаги.

    Возвращает True, если привязка ЖИВА (имя не пустое, шаги —
    кортеж пар (примитив, константы) из словаря PRIMITIVES —
    самодостаточность опоры: составной шаг разворачивается только
    в базовые примитивы, рекурсии умений в умениях нет).
    """
    cleaned = " ".join(name.split()) if isinstance(name, str) else ""
    if not cleaned:
        return False
    frozen = tuple((step_name, tuple(consts))
                   for step_name, consts in steps)
    if not frozen or any(step_name not in PRIMITIVES
                         for step_name, _consts in frozen):
        return False
    COMPOSITE[cleaned] = frozen
    return True


def unbind(name: str) -> None:
    """Снимает привязку умения (поиск кончился — язык прежний)."""
    COMPOSITE.pop(" ".join(name.split()) if isinstance(name, str)
                   else "", None)


def flatten(steps):
    """Программа в базовых шагах: составные шаги развёрнуты.

    Инвариант самодостаточности (прецедент — flatten синтеза, этап
    158): в реестр и модуль пишется ТОЛЬКО развёрнутая программа —
    запись переживает перезапуск без живого словаря, модуль не зовёт
    чужие умения. Составной шаг без привязки — ошибка вызова:
    разворачивать нечего, возвращаем None.
    """
    out = []
    for name, consts in steps:
        if name in COMPOSITE:
            if consts:
                return None  # составной шаг констант не берёт
            out.extend(COMPOSITE[name])
        elif name in PRIMITIVES:
            out.append((name, tuple(consts)))
        else:
            return None  # имя не языка — разворачивать нечего
    return tuple(out)


def step_kind(name: str) -> Optional[str]:
    """Род входа шага: базового — KIND, составного — «любой».

    Род составного шага честно не сужается: его базовая программа
    может принимать любой род (сверять роды по всем путям — ложная
    точность; отсечение честно пропускает широкий шаг).
    """
    if name in KIND:
        return KIND[name]
    if name in COMPOSITE:
        return "любой"
    return None


def step_arity(name: str) -> Optional[int]:
    """Арность шага: базового — ARITY, составного — 0 (констант
    не берёт: его константы уже проверены гейтами при принятии)."""
    if name in ARITY:
        return ARITY[name]
    if name in COMPOSITE:
        return 0
    return None


def apply_step(name: str, consts: Tuple[int, ...], value: Any) -> Any:
    """Один шаг языка: (имя, константы, значение) -> значение / None.

    Базовый примитив ИЛИ составной шаг (этап 427: разворачивается
    в свои базовые шаги — констант не берёт). Неприменимый шаг
    (не тот род входа, пустой результат) — None: программа с None
    внутри не складывается дальше и не выдумывает результат — та же
    валюта честности, что у кирпичей синтеза.
    """
    if name in COMPOSITE:
        if consts:
            return None  # составной шаг констант не берёт
        return apply_steps(COMPOSITE[name], value)
    if name not in PRIMITIVES:
        return None
    try:
        return PRIMITIVES[name](value, *consts)
    except Exception:  # шаг обязан быть полным: ошибка = неприменим
        return None


def apply_steps(steps, value: Any) -> Any:
    """Цепочка шагов: ((имя, константы), ...) -> значение / None.

    Шаги применяются по порядку; первый None останавливает цепочку
    (программа неприменима к этому входу — не выдумываем результат).
    """
    current = value
    for name, consts in steps:
        current = apply_step(name, tuple(consts), current)
        if current is None:
            return None
    return current
