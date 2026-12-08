# -*- coding: utf-8 -*-
"""Реестр синтезированных способностей: чтение, запись, забвение (этапы 156, 160).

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


def remember(state, subject: str, program: Tuple[str, ...],
              examples: List[Tuple[str, str]]) -> None:
    """Сохраняет программу в реестр (переживает перезапуск).

    Путь берётся из песочницы состояния (registry): проверки
    и ОЗУ-состояния чужой опыт не пишут. Неудачная запись не роняет
    ветвь: способность живёт в этой встрече (ОЗУ).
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


def restore(sandbox, path) -> None:
    """Восстанавливает синтезированные способности из реестра.

    Зовётся песочницей состояния при первом скане (restore_synthesized
    передаёт свой путь реестра): для каждого предмета реестра чертёж
    пересобирается (build) и монтируется тем же путём (make без
    state — восстановление не событие роста, летопись не шумит).
    Битая запись пропускается честно: одна испорченная способность
    не роняет остальные.
    """
    from .synbricks import BRICKS
    from .synmake import build

    data = _read(path)
    for subject in sorted(data):
        entry = data[subject]
        try:
            program = tuple(entry["program"])
            examples = [(one, two) for one, two in entry["examples"]]
            if not program or len(examples) < 2:
                continue
            if any(name not in BRICKS for name in program):
                continue  # кирпич незнаком (словарь менялся) — честно мимо
            sandbox.make(build(subject, program, examples))
        except Exception:  # битая запись не роняет восстановление
            continue
