# -*- coding: utf-8 -*-
"""Кузница: живой словарь опор — бутстрап языка (этап 427; вынесен
из forge_lang гигиеной потолка 500 — этап 428).

Принятая способность становится ШАГОМ языка: имя предмета -> его
базовые шаги. Словарь ЖИВОЙ (не в реестре): на время поиска умения
привязываются bind-ом, после — снимаются unbind-ом. Словарь пуст
в момент импорта: язык без опыта — прежние примитивы; с опытом
язык РАСТЁТ (R20: поиск опирается на принятое им же самим).

Вынесен из forge_lang отдельным модулем (прецедент — forge_rank
из forge_search): язык — примитивы и формы программ, этот модуль —
словарь ОПЫТА над языком. forge_lang переэкспортирует всё публичное
(преждешие импортёры — forge_search, forge_rank — не меняются);
этот модуль НЕ импортирует forge_lang на верхнем уровне (bind/
flatten валидируют имена лениво — цикл импортов невозможен).

Кирпичики модуля (по методике: вход, выход, функция):

- COMPOSITE -> словарь «имя умения -> базовые шаги» (живой, пуст
  при старте);
- bind(name, steps) -> bool — привязка умения шагом языка;
- unbind(name) -> None — снятие привязки (поиск кончился);
- flatten(steps) -> программа / None — развёртка в базовые шаги;
- step_kind(name) -> род входа шага («любой» для составного);
- step_arity(name) -> арность шага (0 для составного).
"""
from __future__ import annotations

from typing import Any, Dict, Optional

# Живой словарь опор: имя умения -> кортеж базовых шагов
# ((примитив, константы), ...). Пуст при импорте — язык без опыта.
COMPOSITE: Dict[str, tuple] = {}


def bind(name: str, steps) -> bool:
    """Привязывает умение как шаг языка: имя -> базовые шаги.

    Возвращает True, если привязка ЖИВА (имя не пустое, шаги —
    кортеж пар (примитив, константы) из словаря PRIMITIVES —
    самодостаточность опоры: составной шаг разворачивается только
    в базовые примитивы, рекурсии умений в умениях нет).
    """
    from .forge_lang import PRIMITIVES, is_branch  # лениво

    if is_branch(steps):
        return False  # развилка — не цепочка, опорой не бывает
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

    ЭТАП 428 (граница названа): развилка ("если", ...) развёрткой
    не обладает — управление не цепочка; flatten возвращает None,
    развилка не становится опорой поиска.
    """
    from .forge_lang import PRIMITIVES, is_branch  # лениво

    if is_branch(steps):
        return None  # развилка — не цепочка, развёртки нет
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
    from .forge_lang import KIND  # лениво

    if name in KIND:
        return KIND[name]
    if name in COMPOSITE:
        return "любой"
    return None


def step_arity(name: str) -> Optional[int]:
    """Арность шага: базового — ARITY, составного — 0 (констант
    не берёт: его константы уже проверены гейтами при принятии)."""
    from .forge_lang import ARITY  # лениво

    if name in ARITY:
        return ARITY[name]
    if name in COMPOSITE:
        return 0
    return None
