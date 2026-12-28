# -*- coding: utf-8 -*-
"""Кузница: общий язык программ способностей (этапы 426/428/441/468).


КОРЕННАЯ РАНА (проба ДО — tools/probe426_before.py): орган «программа
пишет программы» (синтез, 156–425) — ЗАМКНУТЫЙ мир строк (47
кирпичей; композиции над числами и списками НЕВЫРАЗИМЫ, каждая
область — новые кирпичи и гейты, спираль ран ~30 syn*). Требование
9 цели требует ОДНОЙ общей основы роста.

ЛЕЧЕНИЕ КОРНЯ — общий язык программ: ортогональные примитивы над
ТИПАМИ (строка/число/список); поиск находит программу, forge_make
пишет Python-модуль, песочница принимает ветвью опыта.
Честность даёт НЕ словарь готовых правд, а четыре универсальных
гейта (forge_search): точность на всех примерах, свежая пара
(held-out), «тождество — не работа», различитель на пробах.

ЕДИНЫЙ ИСТОЧНИК КОДА (прецедент blueprint.probe): примитив — строка
в _SOURCE; живая функция ИСПОЛНЯЕТСЯ из неё, ТА ЖЕ строка едет в
модуль способности — совпадение В ПРИНЦИПЕ (правило 156).

Кирпичики модуля (по методике: вход, выход, функция):

- PRIMITIVES[name] -> живая функция (value, *константы) -> значение /
  None («неприменим»); CODE/ARITY/KIND — её код, арность, род входа;
- to_text(value) -> str / None — значение ответом человеку;
- set_knowledge/reset_knowledge — контекст таблицы знания (468);
- apply_step(name, consts, value) -> значение / None — один шаг.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

# Префикс имён сгенерированных функций совпадает с именами примитивов:
# программа способности читается человеком как цепочка русских слов.

# Префикс кода: общие кирпичики значений (живые функции и каждый
# сгенерированный модуль — самодостаточность 158). ЭТАП 468:
# «знание» — глобал неймспейса ({}): живой язык подменяет его на
# время поиска (set_knowledge), модуль — снимком внутри solve.
_PREAMBLE = (
    "ГЛАСНЫЕ = 'аеёиоуыэюя'\n"
    "СОГЛАСНЫЕ = 'бвгджзйклмнпрстфхцчшщ'\n"
    "\n"
    "знание = {}\n"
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

# Словарь примитивов: имя -> исходник кирпича языка. Правила одни
# на всех: неверный род входа или пустой результат — None («шаг
# неприменим»), программа с None не складывается дальше и не
# выдумывает результат (честность synbricks).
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
    # ЭТАП 441 (честная пустота): «гласные»/«согласные» прежде
    # глушили ПУСТОЙ результат None — «число согласных» было
    # невыразимо (ноль — честное число). Пустой список — честный
    # результат; None — только чужой род; synbricks не тронута.
    "гласные": (
        "def гласные(x):\n"
        "    if not isinstance(x, str):\n"
        "        return None\n"
        "    return [ch for ch in x if ch in ГЛАСНЫЕ]\n"
    ),
    "согласные": (
        "def согласные(x):\n"
        "    if not isinstance(x, str):\n"
        "        return None\n"
        "    return [ch for ch in x if ch in СОГЛАСНЫЕ]\n"
    ),
    # --- число элементов: честный счёт (441; лакуна та же, что у
    # «счёт_символа» 436) --- «длина» глушит ПУСТОТУ, а признаки-
    # числа бывают нулём («а» — ноль согласных): «пусто» от
    # «неприменимо» язык не отличал. «счёт» — структурный примитив:
    # число элементов списка/строки, 0 для пустых, None — чужой род.
    "счёт": (
        "def счёт(x):\n"
        "    if isinstance(x, bool) or not isinstance(x, (str, list)):\n"
        "        return None\n"
        "    return len(x)\n"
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
    # --- с константой: срез ---
    "часть": (
        "def часть(x, i, j):\n"
        "    if not isinstance(x, (str, list)) or i < 1 or j < i:\n"
        "        return None\n"
        "    return x[i - 1:j] or None\n"
    ),
    # --- ПРЕДИКАТЫ (428): вопрос о входе — «да»/«нет» ---
    # Обычный примитив: батарея «вход = да/нет» выразима (рана 428:
    # прежде «да» не выводим никакой цепочкой). Выход — «да»/«нет».
    "число_ли": (
        "def число_ли(x):\n"
        "    if isinstance(x, int) and not isinstance(x, bool):\n"
        "        return 'да'\n"
        "    if not isinstance(x, str) or not x:\n"
        "        return None\n"
        "    words = x.split()\n"
        "    if not words:\n"
        "        return None\n"
        "    ok = all(w.isdigit() for w in words)\n"
        "    return 'да' if ok else 'нет'\n"
    ),
    "слова_равные": (
        "def слова_равные(x):\n"
        "    if not isinstance(x, str) or not x:\n"
        "        return None\n"
        "    words = x.split()\n"
        "    if not words:\n"
        "        return None\n"
        "    return 'да' if all(w == words[0] for w in words) else 'нет'\n"
    ),
    "одно_слово": (
        "def одно_слово(x):\n"
        "    if not isinstance(x, str) or not x:\n"
        "        return None\n"
        "    words = x.split()\n"
        "    if not words:\n"
        "        return None\n"
        "    return 'да' if len(words) == 1 else 'нет'\n"
    ),
    # --- ЗНАНИЕ КАК ТИП (468, шаг 4 части 15; замер ДО —
    # probe468_before, все сцены КРАСНЫЕ): композиция «отбор по
    # классу + фильтр/счёт» была невыразима НИ формой, НИ
    # перебором. «отбор_класса» — примитив со СТРОКОВОЙ константой
    # (механизм 458): слова класса константы остаются СПИСКОМ,
    # пустой отбор — None; таблица — НЕ константа программы (живёт
    # в неймспейсе исполнения: контекст поиска / снимок / дверь).
    "отбор_класса": (
        "def отбор_класса(x, кл):\n"
        "    if not isinstance(x, str) or not isinstance(кл, str):\n"
        "        return None\n"
        "    out = [w for w in x.split() if знание.get(w) == кл]\n"
        "    return out or None\n"
    ),
}

# Живые функции языка: те же строки, что едут в модули.
_NS: Dict[str, Any] = {}
exec(compile(_PREAMBLE, "язык кузницы: общие кирпичики", "exec"), _NS)
for _name, _code in _SOURCE.items():
    exec(compile(_code, "язык кузницы: " + _name, "exec"), _NS)

# Публичная поверхность: имя -> функция; код — для сборки.
PRIMITIVES: Dict[str, Any] = {name: _NS[name] for name in _SOURCE}
CODE: Dict[str, str] = dict(_SOURCE)

# Сколько констант берёт шаг (для поиска).
ARITY: Dict[str, int] = {
    "слова": 0, "буквы": 0, "числа": 0, "гласные": 0, "согласные": 0,
    "склей": 0, "слитно": 0, "верх": 0, "низ": 0, "первая": 0,
    "последняя": 0, "число": 0, "сумма_цифр": 0, "длины": 0,
    "первые_буквы": 0, "перевёрнутые": 0, "чётные": 0, "нечётные": 0,
    "сумма": 0, "произведение": 0, "минимум": 0, "максимум": 0,
    "обрат": 0, "сортировка": 0, "уникальные": 0, "хвост": 0,
    "длина": 0, "к_строке": 0, "счёт": 0,
    "умножить": 1, "прибавить": 1, "длиннее": 1, "короче": 1,
    "больше": 1, "меньше": 1, "взять": 1, "с_конца": 1, "номер": 1,
    "часть": 2,
    "число_ли": 0, "слова_равные": 0, "одно_слово": 0,
    "отбор_класса": 1,
}

# Род входа примитива: «строка», «список», «число» или «любой»
# (отсечение неприменимых шагов поиска).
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
    "счёт": "любой",
    "часть": "любой",
    "число_ли": "любой", "слова_равные": "строка", "одно_слово": "строка",
    "отбор_класса": "строка",
}

# РОД КОНСТАНТЫ (458): чьи k — строки; перебор раздаёт строки только
# таким шагам (рукописные arity-1 ждут целых). 468:
# «отбор_класса» — его строки: КЛАССЫ живой таблицы знания.
CONST_KIND: Dict[str, str] = {
    "отбор_класса": "строка",
}

# Живой кирпичик значения-в-текст (общий с преамбулой модулей).
to_text = _NS["_текст"]

# ---- КОНТЕКСТ ЗНАНИЯ (этап 468) ----
# «отбор_класса» читает таблицу «знание» из неймспейса исполнения:
# живой поиск подменяет её на время перебора (валюта bind/unbind),
# честный finally возвращает пустую; модуль способности несёт СВОЙ
# снимок (слова примеров), живая дверь передаёт полную таблицу —
# код шага один и тот же (строка _SOURCE — единый источник).

def set_knowledge(knowledge: Optional[Dict[str, str]]) -> None:
    """Подменяет таблицу знания языка (None/{} — пустая);
    set/reset симметричны (finally) — знание не течёт."""
    _NS["знание"] = dict(knowledge) if knowledge else {}


def reset_knowledge() -> None:
    """Пустая таблица знания (поиск кончился)."""
    _NS["знание"] = {}


def knowledge_of() -> Dict[str, str]:
    """Живая таблица знания языка (READ-ONLY взгляд для проверок)."""
    return dict(_NS["знание"])

# ---- БУТСТРАП КУЗНИЦЫ (427; опоры — forge_composite, гигиена 428) ----
from .forge_composite import (COMPOSITE, bind, flatten,  # noqa: E402
                              step_arity, step_kind, unbind)

# ---- ФОРМЫ ПРОГРАММ (428; развилка/дверь — forge_program) ----
from .forge_program import (apply_branch, apply_program,  # noqa: E402
                            is_branch)
from .forge_each import (apply_each, is_each,  # noqa: E402
                         split_prim)


def program_kind(program) -> str:
    """Форма именем: «цепочка»/«развилка»/«каждый»/«неизвестная»."""
    if is_each(program):
        return "каждый"
    if is_branch(program):
        return "развилка"
    if isinstance(program, tuple) and program \
            and all(isinstance(one, tuple) and len(one) == 2
                    for one in program):
        return "цепочка"
    return "неизвестная"

def apply_step(name: str, consts: Tuple[int, ...], value: Any) -> Any:
    """Один шаг языка: (имя, константы, значение) -> значение / None.

    Базовый примитив ИЛИ составной шаг (427). Неприменимый шаг —
    None: программа с None не складывается дальше и не выдумывает
    результат (валюта честности кирпичей синтеза)."""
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
    Первый None останавливает цепочку (неприменима — не выдумываем)."""
    current = value
    for name, consts in steps:
        current = apply_step(name, tuple(consts), current)
        if current is None:
            return None
    return current
