# -*- coding: utf-8 -*-
"""Кузница: имя программы для человека (этап 434).

Вынесено из forge_search гигиеной потолка 500 строк. Одна дверь
имени для ВСЕХ форм языка (поэлементная форма — своим именем
«каждый: ...», развилка — своим, цепочка — цепочкой шагов):
и тексты монтажа, и споры правд зовут одно имя — программа не
может зваться по-разному в разных местах (инвариант одной валюты).

Кирпичики модуля (по методике: вход, выход, функция):

- describe(program) -> «слова -> длиннее 2 -> склей» — любая форма
  языка именем для человека;
- apply(steps, value) -> значение / None — программа к значению.

Модуль — чистая надстройка языка: знает формы кузницы; ни про
поиск, ни про состояние он не знает.
"""
from __future__ import annotations


def describe(steps) -> str:
    """Программа глазами человека: «слова -> длиннее 2 -> склей».

    ЭТАП 427: составной шаг показывается скобками развёртки —
    «умение «слова длиннее двух букв»» не скрывает своей работы.
    ЭТАП 434: поэлементная форма — своим именем (forge_each.name),
    развилка — своим (forge_branch.branch_name): имя программы —
    валюта одной двери для всех форм языка.
    """
    from .forge_each import is_each, name as each_name
    from .forge_lang import COMPOSITE

    if is_each(steps):
        return each_name(steps)
    from .forge_branch import branch_name

    parts = []
    for name, const in steps:
        if name in COMPOSITE:
            inner = describe(COMPOSITE[name])
            parts.append("умение «{}» [{}]".format(name, inner))
            continue
        parts.append(name if not const else
                     "{} {}".format(name,
                                    " ".join(str(one) for one in const)))
    return " -> ".join(parts)


def apply(steps, value):
    """Программа к значению: результат / None (обёртка языка)."""
    from .forge_lang import apply_steps

    return apply_steps(steps, value)
