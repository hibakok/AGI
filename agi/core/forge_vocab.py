# -*- coding: utf-8 -*-
"""Кузница: живой словарь выращенных примитивов — язык растёт сам
(этап 436).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe436_before.py): контур
«язык растёт сам» (этапы 430–435) растит ТОЛЬКО опоры — композиции
ИМЕЮЩИХСЯ примитивов. Сам словарь (41 примитив) вписан руками
(forge_lang._SOURCE) и для роста ждёт человека-разработчика:
правда ВНЕ языка («число букв о в слове»: молоко = 3, роман = 1)
неизбежно молчит — никакой бюджет (глубина +1, луч ×16, якорь
конца) не найдёт шаг, которого в языке НЕТ. Молчание помечается
«deep» и спит вечно: единственный механизм роста словаря сегодня —
человек с правкой кода. Для R20 «рекурсивное самоулучшение» это
разрыв нижнего слоя: программа улучшает композиции, но не свой
СОБСТВЕННЫЙ словарь понятий.

ЛЕЧЕНИЕ КОРНЯ — словарь выращенных примитивов, живущий как данные:

1. ХРАНЕНИЕ — data/forge_vocab.json (та же валюта, что реестры
   forge.json и forge_memory.json): имя -> {"family": семейство,
   "code": исходник, "arity": число констант, "kind": род входа}.
   ОЗУ-песочницы (проверки) — словарь только в ОЗУ: чужой опыт
   не затрагивается (прецедент всех реестров).
2. ЖИВАЯ РЕГИСТРАЦИЯ — apply(name, family, code, arity, kind)
   вписывает примитив в ЖИВОЙ язык (forge_lang.PRIMITIVES/CODE/
   ARITY/KIND) теми же ключами, что и рукописные: для поиска и
   сборщика модулей выращенный примимент ОТЛИЧАЕТСЯ ОТ РУКОПИСНОГО
   НИЧЕМ (единый источник — строка исходника: живая функция
   исполняется из неё, она же едет в модуль — правило этапа 156
   «код кирпича обязан совпадать с живой функцией ДО БУКВЫ»).
3. ПЕРЕЗАПУСК — restore(sandbox): при старте словарь читается
   и каждый примитив вписывается в язык ДО поиска (точка та же,
   что forge.restore — песочница сканирует кирпичики); выросший
   язык сразу ищет правды из примитивов, выращенных прошлыми
   сменами. ЭТАП 457 (шов сеятеля, R19): запись проходит ЭКРАН
   ПОВЕДЕНИЯ (immunescreen.screen_vocab) ДО входа в язык —
   приём по поведению, не по структуре (рана замера 457:
   мины под именами выращенных, произвольный код в теле).
   Отвергнутая запись вычищается из файла САМОВРАТОМ: порча
   данных не ночует в памяти роста, имя освобождается для
   честного пересеива ночной сменой.
4. ОТПЕЧАТОК ЯЗЫКА РАСТЁТ ЧЕСТНО: молчания, записанные прежним
   отпечатком (0, 41), слепнут при росте словаря до (0, 43) —
   «deep»-молчание возвращается ночи, выросший язык может его
   раскрыть (тот же дух, что forge_grow.fingerprint: состав
   языка — факт, не версия руками).

ЧЕСТНОСТЬ (прецеденты живы):

- выращенный примитив проходит ТЕ ЖЕ границы, что рукописный:
  код исполняется в отдельном словаре (exec как в forge_lang),
  константы — только целые (арность 1, как «прибавить k»), род
  входа заявлен и проверяется самим кодом (None на чужом роде);
- добавление — событие РОСТА ЯЗЫКА: все молчания прежнего
  отпечатка возвращаются ночи (worth смотрит fingerprint, не
  deep — язык вырос, возврат честен);
- снятия нет: выращенный примимент — опыт, не ветвь мышления
  (санкций на словарь нет и у рукописных).

Кирпичики модуля (по методике: вход, выход, функция):

- apply(name, family, code, arity, kind) -> bool — вписать
  примитив в живой язык (и PRIMITIVES, и CODE/ARITY/KIND);
- restore(sandbox) -> int — пересадить словарь при старте
  (возвращает число выращенных примитивов);
- load(sandbox) -> dict — данные словаря (имя -> запись);
- save(sandbox, data) -> None — запись в файл (ОЗУ — тихо мимо).

Модуль — хранение и посадка словаря: знает песочницу и язык
кузницы; ни про фразу, ни про консоль он не знает. Зовётся
forge_seed (точка выращивания) и sandbox.restore (точка старта).
"""
from __future__ import annotations

import json
from typing import Dict, Optional

# Поля записи словаря (JSON — те же имена, что у живых реестров).
_FIELDS = ("family", "code", "arity", "kind")
# Поле рода константы (этап 458): пустое — константы целые (как
# счёт_символа), «строка» — словесные образцы («сколько_раз»).
CONST_FIELD = "const"

# Максимальная длина исходника примитива (потолок назван числом:
# выращенный кирпич — маленький, как и рукописные; та же валюта,
# что MAX_CONSTS поиска).
MAX_CODE_LINES = 30


def _vocab_path(sandbox) -> Optional[object]:
    """Путь словаря data/forge_vocab.json / None (ОЗУ-песочница)."""
    path = sandbox.registry_path()
    return None if path is None else path.parent / "forge_vocab.json"


def load(sandbox) -> Dict[str, dict]:
    """Читает словарь выращенных примитивов (пустой — если нет/битый)."""
    path = _vocab_path(sandbox)
    if path is None:
        return {}
    from ..system import files

    try:
        raw = files.read_text(path)
        data = json.loads(raw) if raw else {}
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    return {name: entry for name, entry in data.items()
            if isinstance(name, str) and isinstance(entry, dict)
            and all(field in entry for field in _FIELDS)}


def save(sandbox, data: Dict[str, dict]) -> None:
    """Пишет словарь целиком (ОЗУ — тихо мимо: память, не механизм)."""
    path = _vocab_path(sandbox)
    if path is None:
        return
    from ..system import files

    try:
        files.write_text(path,
                         json.dumps(data, ensure_ascii=False, indent=1))
    except Exception:  # словарь — память, не механизм: тихо живём
        pass


def apply(name: str, family: str, code: str, arity: int,
          kind: str, const: str = "") -> bool:
    """Вписывает примитив в живой язык: True, если посадка жива.

    Посадка честна границами рукописных примитивов (forge_lang):
    код исполняется в чистом словаре над преамбулой языка; функция
    обязана назваться именем примитива (единый источник — код);
    арность и род входа заявлены записью и валидны границами
    (арность 0/1; род — «строка»/«список»/«число»/«любой»).

    ЭТАП 457 (шов сеятеля, R19): живая посадка проходит ЭКРАН
    ПОВЕДЕНИЯ (immunescreen.screen_vocab) — приём по ПОВЕДЕНИЮ,
    не по структуре (рана замера 457: мины под именами
    выращенных, произвольный код в теле записи). Та же валюта,
    что швы реестров этапа 456: три среза (контракт чистоты
    AST, зонд поведения, споры имён) ДО входа в живой язык.

    ЭТАП 458 (род константы): запись с полем const «строка»
    объявляет строковые константы (forge_lang.CONST_KIND —
    перебор раздаёт слова-образцы предмета только таким шагам;
    рукописные arity-1 ждут целых, строка им None — замер
    урока 458 показал взрыв перебора на общих строках).
    """
    from . import forge_lang, immunescreen

    cleaned = " ".join(name.split()) if isinstance(name, str) else ""
    if not cleaned or not isinstance(code, str):
        return False
    if arity not in (0, 1) or kind not in ("строка", "список",
                                           "число", "любой"):
        return False
    if len(code.splitlines()) > MAX_CODE_LINES:
        return False  # выращенный кирпич — маленький (потолок жив)
    if cleaned in forge_lang.PRIMITIVES or cleaned in forge_lang.CODE:
        # Имя занято: сверка кода ДО БУКВЫ — честный дубль
        # выращенного (уже посажен, новой посадки не нужно)
        # или спор двух работ (язык не двоится) — мимо.
        grown = forge_lang.CODE.get(cleaned, "")
        if " ".join(grown.split()) == " ".join(code.split()):
            return False  # уже жив — посадка не нужна
        return False  # чужая работа под живым именем — не двоим
    if "\u0000" in code:
        return False  # мусорную строку в язык не сажаем
    if not immunescreen.screen_vocab(cleaned, family, code,
                                     arity, kind).accept:
        return False  # запись лжёт поведением — в язык не входит
    namespace: Dict[str, object] = {}
    preamble = forge_lang._PREAMBLE
    try:
        exec(compile(preamble, "язык кузницы: общие кирпичики", "exec"),
             namespace)
        exec(compile(code, "язык кузницы: " + cleaned, "exec"),
             namespace)
        function = namespace.get(cleaned)
        if not callable(function):
            return False
    except Exception:
        return False  # код не исполним — в язык не сажается
    forge_lang.PRIMITIVES[cleaned] = function
    forge_lang.CODE[cleaned] = code
    forge_lang.ARITY[cleaned] = arity
    forge_lang.KIND[cleaned] = kind
    if const == "строка":
        forge_lang.CONST_KIND[cleaned] = "строка"  # этап 458: k — слова
    return True


def restore(sandbox) -> int:
    """Пересаживает выращенные примитивы при старте; число посадок.

    Зовётся из sandbox.restore (точка та же, что forge.restore —
    язык растёт ДО первого поиска). Битая запись честно
    пропускается (иммунная система жива); имя, занятое рукописным
    словарём, — честно мимо (посадка двоих не бывает).

    ЭТАП 457 (САМОВРАТ СЛОВАРЯ — способность, которой нет ни у
    одного шва приёма): запись, отвергнутая экраном поведения
    (мина, произвольный код, угон, двойник), ВЫЧИЩАЕТСЯ ИЗ ФАЙЛА
    самой системой — порча данных не живёт вечно (прецедент:
    сцена 2 окна 456, где честная просьба переписывает подменённый
    файл кирпичика начисто). Файл словаря — память роста: мёртвая
    запись — мусор памяти; вычищенное имя СВОБОДНО, следующая
    ночная смена сеет честный примитив заново (гейт не-дубля
    больше не заперт ядом — рана «вечной блокировки лечения»
    закрыта на корне). Число посадок — валюта этапа 436
    побитово прежняя (сеятель и проверки звали это число).
    """
    data = load(sandbox)
    planted = 0
    dirty = False
    for name, entry in sorted(data.items()):
        if apply(name, entry.get("family", ""),
                 str(entry.get("code", "")),
                 int(entry.get("arity", 0)),
                 str(entry.get("kind", "любой")),
                 str(entry.get(CONST_FIELD, ""))):
            planted += 1
        else:
            del data[name]  # самоврат: яд не ночует в памяти роста
            dirty = True
    if dirty:
        save(sandbox, data)  # файл чист — рестарт не встретит яд
    return planted


def has_grown() -> bool:
    """Живой язык вырос над рукописным словарём? (этап 436).

    Меряется ФАКТОМ живого языка (forge_lang.PRIMITIVES против
    рукописного _SOURCE — единый источник рукописного словаря):
    примитив, живущий в PRIMITIVES, но не в _SOURCE, — выращен.
    Пул буквенных констант поиска (consts_of) честно живёт только
    при выросшем языке: рукописной батареи перебор побитово прежний.
    """
    from . import forge_lang

    handwritten = set(forge_lang._SOURCE)
    return any(name not in handwritten
               for name in forge_lang.PRIMITIVES)


def reset() -> int:
    """Снимает выращенные примитивы живого языка; число снятий.

    Язык кузницы — процесс-глобальный (как и рукописный словарь:
    почва одна, песочницы — опыт). Проверки этапов живут в ОДНОМ
    процессе с РАЗНЫМИ папками данных: примитив, выращенный сценой
    соседнего этапа, протекал бы в чужие поиски (константы-символы
    искажали бы перебор). reset возвращает языку рукописный состав
    — сцена, зовущая его ДО своего потока, честно начинает с нуля
    (файл словаря её папки — источник истины её опыта; restore
    посадит из него при первом же AppState).
    """
    from . import forge_lang

    handwritten = set(forge_lang._SOURCE)
    planted = [name for name in forge_lang.PRIMITIVES
               if name not in handwritten]
    for name in planted:
        forge_lang.PRIMITIVES.pop(name, None)
        forge_lang.CODE.pop(name, None)
        forge_lang.ARITY.pop(name, None)
        forge_lang.KIND.pop(name, None)
        forge_lang.CONST_KIND.pop(name, None)  # этап 458: род константы
    return len(planted)
