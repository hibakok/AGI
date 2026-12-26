# -*- coding: utf-8 -*-
"""Кузница: формы программ — исполнение любой программы языка
(этап 428; вынесено из forge_lang гигиеной потолка 500).

Язык кузницы имеет ДВЕ формы программ:

- ЦЕПОЧКА ((имя, константы), ...) — плоский конвейер над одним
  значением (форма этапов 426–427, исполнение — forge_lang.apply_
  steps);
- РАЗВИЛКА ("если", (имя, константы), да-шаги, нет-шаги) —
  условное исполнение (этап 428): предикат судит вход («да»/«нет»),
  выбранная ветвь исполняется своей цепочкой (пустая ветвь — вход
  возвращается сам: тождество — честная ветвь, работу делает
  другая сторона).

Этот модуль — единая дверь исполнения (для поиска, реестра и
сгенерированных модулей): is_branch различает формы, apply_program
исполняет любую. Модуль НЕ импортирует forge_lang на верхнем
уровне (лениво внутри функций — цикл импортов невозможен:
forge_lang переэкспортирует всё публичное этого модуля).

Кирпичики модуля (по методике: вход, выход, функция):

- is_branch(program) -> bool — форма программы: развилка?;
- apply_branch(branch, value) -> значение / None;
- apply_program(program, value) -> значение / None — цепочка ИЛИ
  развилка (неизвестная форма — None, честное молчание).
"""
from __future__ import annotations

from typing import Any, Optional, Tuple


def is_branch(program) -> bool:
    """Программа — развилка? (форма, а не имя: кортеж из четырёх,
    голова — маркер «если»)."""
    return (isinstance(program, tuple) and len(program) == 4
            and program[0] == "если"
            and isinstance(program[1], tuple)
            and isinstance(program[2], tuple)
            and isinstance(program[3], tuple))


def _judge_of(step: Tuple[str, Tuple[int, ...]], value: Any
              ) -> Optional[bool]:
    """Суждение предиката: «да» -> True, «нет» -> False, иначе None
    (не «да» и не «нет» — судить нельзя: предикат неприменим)."""
    from .forge_lang import apply_step

    verdict = apply_step(step[0], tuple(step[1]), value)
    if verdict == "да":
        return True
    if verdict == "нет":
        return False
    return None


def apply_branch(branch, value: Any) -> Any:
    """Развилка к значению: результат выбранной ветви / None.

    Судьба решается суждением предиката (истина — да-шаги, ложь —
    нет-шаги); ветвь исполняется своей цепочкой (пустая — вход
    возвращается сам: тождество — честная ветвь). Предикат молчит
    (None) ИЛИ ветвь неприменима — развилка неприменима: программа
    с None не выдумывает результат (та же валюта честности, что
    apply_steps).
    """
    from .forge_lang import apply_steps

    _marker, predicate, yes, no = branch
    verdict = _judge_of(predicate, value)
    if verdict is None:
        return None
    return apply_steps(yes if verdict else no, value)


def apply_program(program, value: Any) -> Any:
    """Любая форма программы языка к значению: цепочка, развилка
    ИЛИ «каждый» (этап 434).

    Единая дверь применения (для поиска, реестра и модулей): плоская
    программа — apply_steps, развилка — apply_branch, поэлементная
    — apply_each. Неизвестная форма — None (честное молчание).
    """
    from .forge_lang import apply_steps
    from .forge_each import apply_each, is_each

    if is_each(program):
        return apply_each(program, value)
    if is_branch(program):
        return apply_branch(program, value)
    return apply_steps(program, value)
