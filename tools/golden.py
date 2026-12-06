#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Золотые диалоги: записанные ответы, которые не должны меняться (этап 133).

Это инструмент мастерской ИИ (папка tools/), не часть программы.
Иммунная система будущей самомодификации (ступень R19 «Самомодификация
структуры» — первый шаг по «Глобальным планам», уровень 5: страховка
прежде всего): прежде чем система получит право править свой код, её
СЕГОДНЯШНЕЕ поведение фиксируется золотом — записанными репликами
живого диалога. Любая правка (человека или самой системы) обязана
сохранить золотые ответы дословно: изменилось золото — изменилось
поведение — правка либо ошибочна, либо намеренна; намеренная —
перезаписывает золото тем же шагом и честно называется в отчёте
этапа (запускайте «python tools/golden.py update»).

Золото — не «идеальные» ответы, а СЕГОДНЯШНИЕ: оно фиксирует поведение,
а не оценивает его. Путь реплики — настоящий оборот диалога
(checklib.repl_turn → repl.turn, этап 132), состояние — ОЗУ
(AppState(ram=True)), данные — изолированная папка: диалог зависит
только от самих реплик, не от времени и файлов (время и числа сессии
в сценарии «статус» не входят — они честно живые). Каждый сценарий
прогоняется дважды: ответы обязаны совпасть и между прогонами
(детерминизм), и с записью (стабильность поведения).

Сценарии (имя → реплики) живут в этом модуле списком SCENARIOS;
записанные ответы — в tools/golden.json. Новый сценарий добавляется
одной строкой в SCENARIOS, после чего золото перезаписывается
«update»; изменились реплики существующего — verify честно скажет
«сценарий изменился» (золото перезаписывается только вдумчиво).

Запуск из корня репозитория:
  python tools/golden.py           — сверка (выход 0 — совпало)
  python tools/golden.py update   — перезапись золота (только когда
                                    поведение меняется НАМЕРЕННО)
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

from checklib import repl_turn

# Записанное золото лежит рядом с инструментом.
GOLDEN_PATH = Path(__file__).resolve().parent / "golden.json"

# Сценарии: имя → реплики. Одна строка — один сценарий; порядок
# устойчив (порядок списка). Реплики — только детерминированные пути:
# без «статуса» и «дневника» (живые числа и часы), без файлов опыта.
SCENARIOS: List[Tuple[str, List[str]]] = [
    ("приветствие и прощание", [
        "привет",
        "как дела",
        "пока",
    ]),
    ("знание из разговора", [
        "москва — столица россии",
        "что такое москва",
        "назови столицу россии",
        "москву опиши",
        "где москва",
    ]),
    ("спор фактов", [
        "москва это столица россии",
        "москва это столица франции",
        "что такое москва",
    ]),
    ("арифметика", [
        "сколько будет 2+2",
        "дважды два",
        "сколько будет 14 плюс 6",
    ]),
    ("слепые зоны и прощание", [
        "тритон это кто",
        "где тритон",
        "тритон прыгает",
        "тритон снова",
        "чем тритон ловит",
        "какой тритон",
        "тритон зимой",
        "тритон в невесомости",
        "пока",
    ]),
    ("составной вопрос", [
        "москва это столица россии",
        "париж это столица франции",
        "что такое москва и париж",
    ]),
    ("текст как опыт", [
        "Гидра — пресноводный полип. Гидра живёт в озёрах.",
    ]),
    ("способность из просьбы", [
        "сколько будет XIV + VI",
        "переведи из двоичной 1101",
    ]),
    ("мнение и перемена", [
        "кофе это напиток",
        "кофе вкусный",
        "что ты думаешь про кофе",
        "передумал кофе скучный",
        "что ты думаешь про кофе",
    ]),
    ("команды памяти", [
        "запомни город = Москва",
        "вспомни город",
        "синоним город = грат",
        "что такое грат",
        "несиноним город",
        "вспомни город",
        "забудь город",
        "вспомни город",
    ]),
]


def _play(phrases: List[str]) -> List[str]:
    """Прогоняет реплики живым оборотом на свежем изолированном состоянии.

    Один сценарий — одна встреча: AppState(ram=True) и изолированная
    папка AGI_DATA на сценарий (свежая встреча не зависит от соседних
    сценариев и от прошлого прогона), ответы — только от реплик.
    """
    saved = os.environ.get("AGI_DATA")
    folder = tempfile.mkdtemp(prefix="golden_")
    os.environ["AGI_DATA"] = folder
    try:
        from agi.core.state import AppState

        state = AppState(ram=True)
        return [repl_turn(phrase, state) for phrase in phrases]
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def record() -> None:
    """Записывает сегодняшние ответы сценариев в golden.json."""
    data = {"этап": 133, "сценарии": []}
    for name, phrases in SCENARIOS:
        replies = _play(phrases)
        again = _play(phrases)
        if replies != again:
            print("ОТКАЗ: сценарий «{}» недетерминирован — золото "
                  "нельзя записать, пока ответы бегут.".format(name))
            sys.exit(2)
        data["сценарии"].append({
            "имя": name,
            "реплики": phrases,
            "ответы": replies,
        })
    GOLDEN_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print("Золото записано: {} сценариев, {} реплик — {}".format(
        len(SCENARIOS), sum(len(p) for _, p in SCENARIOS), GOLDEN_PATH))


def _loaded() -> Dict:
    """Читает golden.json / поднимает честную ошибку (файл — данные)."""
    if not GOLDEN_PATH.exists():
        print("ОТКАЗ: золота нет ({}). Сначала «python tools/golden.py "
              "update».".format(GOLDEN_PATH))
        sys.exit(2)
    return json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))


def verify() -> List[Tuple[bool, str, str]]:
    """Сверяет живые ответы с золотом: [(прошло, имя, пояснение)].

    Каждый сценарий проверяется трижды честно:
    1. реплики сценария те же, что записаны (изменились — золото
       перезаписывается вдумчиво, а не молча);
    2. ответы двух живых прогонов совпадают (детерминизм);
    3. ответы совпадают с записанными (стабильность поведения).
    """
    data = _loaded()
    recorded = {item["имя"]: item for item in data["сценарии"]}
    results: List[Tuple[bool, str, str]] = []
    for name, phrases in SCENARIOS:
        if name not in recorded:
            results.append((False, name, "сценарий новый — золота нет"))
            continue
        item = recorded[name]
        if item["реплики"] != phrases:
            results.append((False, name,
                            "реплики изменились — перезапишите золото"))
            continue
        replies = _play(phrases)
        again = _play(phrases)
        if replies != again:
            index = next(i for i, (one, two) in
                         enumerate(zip(replies, again), start=1)
                         if one != two)
            results.append((False, name,
                            "недетерминирован: реплика {} даёт разные "
                            "ответы".format(index)))
            continue
        if replies != item["ответы"]:
            index = next(i for i, (one, two) in
                         enumerate(zip(replies, item["ответы"]), start=1)
                         if one != two)
            results.append((
                False, name,
                "реплика {}: ответ изменился —\n  было: {}\n  стало: {}"
                .format(index, item["ответы"][index - 1][:160],
                        replies[index - 1][:160])))
            continue
        results.append((True, name, "{} реплик дословно".format(
            len(phrases))))
    return results


def main(argv=None) -> int:
    """Точка входа: сверка по умолчанию, «update» — перезапись золота."""
    mode = argv[0] if argv else None
    if mode == "update":
        record()
        return 0
    if mode is not None:
        print("Неизвестный режим: {}. Режимы: (сверка), update.".format(mode))
        return 2
    results = verify()
    for ok, name, detail in results:
        print("[{}] {}: {}".format(" OK " if ok else "FAIL", name, detail))
    broken = [name for ok, name, _ in results if not ok]
    print("Итог: {}/{} сценариев дословно.".format(
        len(results) - len(broken), len(results)))
    if broken:
        print("Изменилось поведение: " + ", ".join(broken)
              + " — проверьте правку или перезапишите золото "
                "(python tools/golden.py update).")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
