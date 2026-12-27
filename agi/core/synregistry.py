# -*- coding: utf-8 -*-
"""Реестр синтезированных способностей: чтение, запись, забвение (этапы 156, 160, 164).

Гигиена лимита строк методики (прецедент — synmake.py из synthesis.py,
этап 158): synthesis.py упёрся в потолок 500 строк ростом этапа 160
(переучивание), работа с реестром data/synthesis.json переезжает сюда
без изменения смысла. Реестр — ДАННЫЕ, не код: предмет, врождённые
имена кирпичей программы (развёрнутой — запись самодостаточна) и
примеры; чертёж пересобирается из них детерминированно (build), поэтому
код в реестре не хранится.

Этап 160 добавил путь «назад»: _forget — забвение опровергнутой
записи (снятая программа не воскрешается перезапуском). Запись, чтение
и забвение живут здесь рядом — один реестр, один модуль.

Этап 164 — деревья выбора: программа может быть кортежем из трёх
кортежей «(условие, ветвь-да, ветвь-нет)»; JSON хранит её списками,
tuplify (synbranch) возвращает кортежи, валидация имён рекурсивна.

Модуль знает кирпичи (synbricks.BRICKS — фильтр незнакомых имён при
восстановлении) и сборщик чертежа (synmake.build); ни про фразу,
ни про состояние он не знает — чистая память синтеза.
"""
from __future__ import annotations

import json
from typing import List, Tuple

from ..system import files


def _read(path) -> dict:
    """Читает реестр как словарь (пустой — если нет/битый)."""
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


def remember(state, subject: str, program, examples) -> None:
    """Сохраняет программу в реестр (переживает перезапуск).

    Путь берётся из песочницы состояния (registry): проверки
    и ОЗУ-состояния чужой опыт не пишут. Неудачная запись не роняет
    ветвь: способность живёт в этой встрече (ОЗУ). Этап 164:
    программа может быть ДЕРЕВОМ выбора — JSON не знает кортежей,
    дерево пишется списками (tuplify при восстановлении возвращает
    кортежи — та же форма, что нашёл поиск).
    """
    path = state.sandbox.registry_path()
    if path is None:
        return  # ОЗУ-песочница — реестра нет, способность жива встречей
    data = _read(path)
    data[subject] = {
        "program": list(program),
        "examples": [[given, expected] for given, expected in examples],
    }
    _write(path, data)


def forget(state, subject: str) -> None:
    """Убирает запись способности из реестра (этап 160 — переучивание).

    Снятая программа не должна восстановиться перезапуском: реестр —
    единственный путь воскресения синтезированных способностей, и
    запись опровергнутой программы из него честно уходит. Путь —
    только у песочницы состояния (registry); ОЗУ-встречи реестра
    не имеют, их способности умирают вместе со встречей.
    """
    path = state.sandbox.registry_path()
    if path is None:
        return
    data = _read(path)
    if subject in data:
        del data[subject]
        _write(path, data)


def restore(sandbox, path, state=None) -> None:
    """Восстанавливает синтезированные способности из реестра.

    Зовётся песочницей состояния при первом скане (restore_synthesized
    передаёт свой путь реестра): для каждого предмета реестра чертёж
    пересобирается (build) и монтируется тем же путём (make без
    state — восстановление не событие роста, летопись не шумит).
    Битая запись пропускается честно: одна испорченная способность
    не роняет остальные. Этап 164: запись может быть ДЕРЕВОМ выбора
    (списки после JSON) — tuplify возвращает кортежи, валидация
    имён рекурсивна (имена условия и обеих ветвей обязаны быть
    врождёнными кирпичами — самодостаточность записи).

    ЭТАП 456 (иммунная система, R19): запись проходит ЭКРАН ПОВЕДЕНИЯ
    (immune.admit) — та же рана, что у реестра кузницы (замер 456,
    сцены Б/В): «битая» — не только ошибка разбора, но и ложь
    поведением на живом опыте. Файл реестра не трогается.
    """
    from . import immune, synfamilies
    from .synbricks import BRICKS
    from .synmake import build

    def _valid(node) -> bool:
        """Имена узла — врождённые кирпичи (дерево или список).

        ЭТАП 309: выученный параметрический кирпич («сколько букв о»)
        — законное имя записи: ParamDict решает его при сборке, а
        «in» семьи не спрашивает — валидация зовёт семью явно.
        ЭТАП 314: семей много (буква, сдвиг) — валидация спрашивает
        РЕЕСТР (synfamilies.is_param), не одну семью.
        """
        if isinstance(node, str):
            return node in BRICKS or synfamilies.is_param(node)
        return all(_valid(one) for one in node)

    data = _read(path)
    for subject in sorted(data):
        entry = data[subject]
        try:
            program = _tuplify(entry["program"])
            examples = [(one, two) for one, two in entry["examples"]]
            if not program or len(examples) < 2:
                continue
            if not _valid(program):
                continue  # кирпич незнаком (словарь менялся) — честно мимо
            blueprint = build(subject, program, examples)
            if not immune.admit(blueprint, state):
                continue  # запись лжёт поведением — честно мимо
            sandbox.make(blueprint)
        except Exception:  # битая запись не роняет восстановление
            continue


def _tuplify(node) -> Optional[tuple]:
    """Узел реестра к кортежам: дерево / линейный кортеж / None.

    JSON хранит кортежи списками; tuplify (synbranch) возвращает
    кортежи — форму, которую нашёл поиск (linear или дерево).
    """
    from .synbranch import tuplify

    return tuplify(node)
