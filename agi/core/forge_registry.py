# -*- coding: utf-8 -*-
"""Кузница: реестр способностей data/forge.json (этап 434).

Вынесен из forge.py гигиеной потолка 500 строк (файл перерос
потолок — прецедент: шаблоны вынесены в forge_templates). Реестр —
записи принятых программ, переживает перезапуск: плоская цепочка —
шагами, развилка — своей формой (forge_branch.to_json), поэлементная
форма «каждый» — своей (forge_each.to_json, этап 434); сборка при
восстановлении — детерминированная (forge_make), битая запись
честно пропускается (иммунная система жива).

Кирпичики модуля (по методике: вход, выход, функция):

- remember(state, subject, steps, examples) -> None — запись
  программы своей формой;
- forget(state, subject) -> None — снятие записи (снятая программа
  не воскрешается перезапуском);
- restore(sandbox) -> None — пересборка всех способностей при
  старте (тем же make без state — восстановление не событие роста).

Модуль — хранение реестра: знает песочницу и формы языка; ни про
фразу, ни про консоль он не знает. Зовётся forge.try_subject (точки
монтажа/снятия) и forge.restore (точка старта).
"""
from __future__ import annotations

import json
from typing import List, Tuple

from ..system import files
from .state import AppState
from .forge_lang import is_branch  # форма программы (428)

MIN_EXAMPLES = 2  # та же валюта, что у forge.parse

_Example = Tuple[str, str]


# ---- реестр data/forge.json (память кузницы, та же валюта,
# что data/synthesis.json синтеза) ----

def _registry_path(sandbox):
    """Путь реестра кузницы: data/forge.json / None (ОЗУ-песочница)."""
    path = sandbox.registry_path()
    return None if path is None else path.parent / "forge.json"


def _read(path) -> dict:
    """Читает реестр словарём (пустой — если нет/битый)."""
    try:
        raw = files.read_text(path)
        data = json.loads(raw) if raw else {}
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _write(path, data: dict) -> None:
    """Пишет реестр целиком (тихая неудача — память, не механизм)."""
    try:
        files.write_text(path,
                         json.dumps(data, ensure_ascii=False, indent=1))
    except Exception:  # реестр — память, не механизм: тихо живём дальше
        pass


def remember(state: AppState, subject: str, steps, examples) -> None:
    """Сохраняет программу в реестр (переживает перезапуск).

    ЭТАП 428: развилка пишется своей формой (forge_branch.to_json —
    кортежи JSON не держит); ЭТАП 434: поэлементная форма — своей
    (forge_each.to_json); плоская программа — прежними шагами."""
    path = _registry_path(state.sandbox)
    if path is None:
        return  # ОЗУ-песочница — способность жива встречей
    from .forge_branch import to_json as branch_to_json
    from .forge_each import is_each, to_json as each_to_json
    from .forge_knowledge import is_knowledge, to_json as know_to_json
    from .forge_relations import is_relation, to_json as link_to_json

    data = _read(path)
    if is_each(steps):
        data[subject] = {
            "each": each_to_json(steps),
            "examples": [[given, expected] for given, expected in examples],
        }
    elif is_knowledge(steps):
        # ЭТАП 462: форма знания пишется своей формой (запрос
        # класса — декларация, не шаги языка).
        data[subject] = {
            "knowledge": know_to_json(steps),
            "examples": [[given, expected] for given, expected in examples],
        }
    elif is_relation(steps):
        # ЭТАП 466: форма связи пишется своей формой (запрос
        # «связь + значение» — декларация, не шаги языка).
        data[subject] = {
            "relation": link_to_json(steps),
            "examples": [[given, expected] for given, expected in examples],
        }
    elif is_branch(steps):
        data[subject] = {
            "branch": branch_to_json(steps),
            "examples": [[given, expected] for given, expected in examples],
        }
    else:
        data[subject] = {
            "steps": [[name, list(consts)] for name, consts in steps],
            "examples": [[given, expected] for given, expected in examples],
        }
    _write(path, data)


def forget(state: AppState, subject: str) -> None:
    """Убирает запись способности из реестра (снятая программа
    не воскрешается перезапуском — правило этапа 160)."""
    path = _registry_path(state.sandbox)
    if path is None:
        return
    data = _read(path)
    if subject in data:
        del data[subject]
        _write(path, data)


def restore(sandbox, state=None) -> None:
    """Восстанавливает способности кузницы из реестра при старте.

    Зовётся песочницей состояния при первом скане (та же точка, что
    restore синтеза): чертёж пересобирается детерминированно (build),
    монтаж — тем же make без state (восстановление не событие роста).
    Битая запись пропускается честно; имена шагов обязаны жить
    в словаре языка (самодостаточность записи). ЭТАП 428: запись
    развилки ("branch") собирается build_branch-ом.

    ЭТАП 456 (иммунная система, R19): запись проходит ЭКРАН ПОВЕДЕНИЯ
    (immune.admit) ПОСЛЕ сборки чертежа и ДО монтажа. «Битая» прежде
    значила только ошибку РАЗБОРА; теперь «битая» — и запись, чьё
    ПОВЕДЕНИЕ противоречит опыту программы (врёт на живых парах
    корма, хватает чужие темы): рана замера 456, сцены Б/В. Файл
    реестра не трогается (восстановление не правка данных);
    state — состояние песочницы (корм читается честно, ОЗУ проверок
    с ram-складом — прежний уровень без корма).
    """
    from . import forge_lang, forge_make, immune

    path = _registry_path(sandbox)
    if path is None:
        return
    data = _read(path)
    for subject in sorted(data):
        entry = data[subject]
        try:
            examples = [(given, expected)
                        for given, expected in entry["examples"]]
            if len(examples) < MIN_EXAMPLES:
                continue
            blueprint = None
            if "each" in entry:
                from .forge_each import from_json as each_from_json

                program = each_from_json(entry["each"])
                if program is None:
                    continue  # битая/устаревшая форма — честно мимо
                blueprint = forge_make.build_each(
                    subject, program, examples)
            elif "knowledge" in entry:
                # ЭТАП 462: запись формы знания собирается со
                # СВОЕЙ живой таблицей (state=None — честно пустая:
                # экран иммунитета ниже увидит молчание без знания
                # и не пропустит запись в мышление).
                from .forge_knowledge import from_json as know_from_json

                program = know_from_json(entry["knowledge"])
                if program is None:
                    continue  # битая форма знания — честно мимо
                from . import forge_knowledge

                if state is None:
                    continue  # без состояния нет живой таблицы — мимо
                blueprint = forge_knowledge.build_knowledge(
                    subject, program, examples,
                    forge_knowledge.table(state))
            elif "relation" in entry:
                # ЭТАП 466: запись формы связи собирается со СВОЕЙ
                # живой таблицей связей (state=None — честно мимо:
                # без состояния нет живой таблицы).
                from .forge_relations import from_json as link_from_json

                program = link_from_json(entry["relation"])
                if program is None:
                    continue  # битая форма связи — честно мимо
                from . import forge_relations

                if state is None:
                    continue  # без состояния нет живой таблицы — мимо
                blueprint = forge_relations.build_relation(
                    subject, program, examples,
                    forge_relations.table(state))
            elif "branch" in entry:
                from .forge_branch import from_json

                branch = from_json(entry["branch"])
                if branch is None:
                    continue  # битая/устаревшая развилка — честно мимо
                blueprint = forge_make.build_branch(
                    subject, branch, examples)
            else:
                steps = tuple((name, tuple(consts))
                              for name, consts in entry["steps"])
                if not steps or any(name not in forge_lang.PRIMITIVES
                                    for name, _consts in steps):
                    continue  # язык менялся — честно мимо
                # ЭТАП 468 (знание как тип в переборе): плоская запись
                # с шагом «отбор_класса» собирается со СВОЕЙ живой
                # таблицей (та же валюта, что формы 462/466: state=None
                # — честно мимо, без состояния нет живой таблицы).
                if state is not None and any(
                        name == "отбор_класса"
                        for name, _consts in steps):
                    from . import forge_knowledge

                    blueprint = forge_make.build(
                        subject, steps, examples,
                        knowledge=forge_knowledge.table(state))
                else:
                    blueprint = forge_make.build(subject, steps, examples)
            if blueprint is None or not immune.admit(blueprint, state):
                continue  # запись лжёт поведением — честно мимо
            sandbox.make(blueprint)
        except Exception:  # битая запись не роняет восстановление
            continue

