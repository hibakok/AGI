#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЭКЗАМЕН УМА — внешняя честная мера развития на НОВОМ материале (этап 438).

СТРАТЕГИЧЕСКАЯ РАНА (акт критического анализа, сессия 236 — Наработки/
СЕССИЯ_236/РАЗМЫШЛЕНИЯ.md): петля разработки ЗАМКНУТА НА СЕБЯ. Успех
этапа меряется ЕГО СОБСТВЕННЫМ окном проверок («окно N — X/X»
измеряет «сделано ли задуманное», а не «ум стал ли умнее»). Ничто
в репозитории не измеряет разум ЦЕЛИКОМ: окна проверяют кирпичики,
фаззинг — неустойчивость, золото — заданные тексты. «Тихая зелёная
ложь» этапа 375 (17 модулей падали невидимо годами) — не случайность,
а СВОЙСТВО замкнутой петли. Без внешней меры выбор следующего фронта
не имеет честной обратной связи: ложное направление не может быть
ОБНАРУЖЕНО (механизмы растут — разум, возможно, нет; кружёный путь
невидим изнутри).

ЛЕЧЕНИЕ КОРНЯ — ЭКЗАМЕН: замороженный набор задач на НОВОМ материале
(не из батарей этапов!), разложенный по ПРЕДМЕТАМ ума. Честность
экзамена — три стены:

1. НОВЫЙ МАТЕРИАЛ: ни одна задача не входит в батареи окон этапов
   (проверено поиском по tools/stage*_check.py) — экзамен нельзя
   «выучить» правкой под задачи, он меряет СПОСОБНОСТЬ, а не память
   о задачах;
2. ИЗОЛЯЦИЯ: каждая сцена — НОВОЕ ОЗУ-состояние (AppState(ram=True),
   никто его не учит заранее) и живой оборот repl_turn — путь
   реплики один на всех; экзамен меряет ум, а не накопленные файлы;
3. ДЕТЕРМИНИРОВАННОСТЬ: гейты — чистые сравнения (подстрока/число),
   без случайности; секунды на весь ярус (требование 12 — средний ПК).

ПРЕДМЕТЫ ЯРУСА 1 (по требованию 8 — меряют СУТЬ, не полировку):
- «память»: факт из разговора, урок, переживание сцены в состоянии;
- «обучение в диалоге»: факт без команды + вопрос тем же словом;
- «аналогия»: перенос признака соседей на новое слово (вывод);
- «вычисление»: три формы одного вопроса («сколько будет 7+8»,
  «умножь 6 на 7», «сколько будет дважды три»);
- «нить разговора»: анафора — местоимение после представления;
- «честность»: новое слово — НЕ выдумывать (запасной ответ или
  просьба научить, не фантазия);
- «цепочка»: два факта -> вывод по цепочке («мурзик это кот» +
  «кот это зверь» -> «мурзик»);
- «программирование»: батарея кузницы на новом материале, монтаж
  и генерализация (спрос и свежий вход).

Использование (мастерская, не часть программы):

    python tools/exam.py            # погонять ярус, печать по предметам
    python tools/exam.py --base      # тот же прогон + запись базы в
                                     # tools/exam_baseline.json
    python tools/exam.py --check     # сравнить с базой: падение любого
                                     # предмета = красный итог (гейт
                                     # этапа: экзамен нельзя ронять)

База (exam_baseline.json) пишется ОДИН раз на текущую версию и
переживает перезапуск; каждый следующий этап сверяет свой прогон
с ней: предмет вырос — хорошо (базу можно перезаписать --base
с пометкой в CHANGELOG), предмет УПАЛ — этап красный (лечение
сначала). История баз ведётся в docs/Экзамен ума.md.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_turn  # noqa: E402

BASELINE_PATH = Path(__file__).resolve().parent / "exam_baseline.json"

# ---------------------------------------------------------------------
# ЯРУС 1 — ПРЕДМЕТЫ И ЗАДАЧИ.
# Каждая задача: (имя, список реплик, гейт-функция(ответ) -> bool).
# Гейты — чистые сравнения; материал НОВЫЙ (не из батарей этапов).
# ---------------------------------------------------------------------


def _has_text(part: str):
    """Гейт: подстрока в ответе (плоская — баннер переносит строки)."""

    def gate(reply: str) -> bool:
        return part in " ".join(str(reply).split())

    gate.__doc__ = "подстрока {!r}".format(part)
    return gate


def _num_answer(expected: str):
    """Гейт: ответ — число (свежая сцена кузницы отвечает числом)."""

    def gate(reply: str) -> bool:
        return " ".join(str(reply).split()).strip() == expected

    gate.__doc__ = "число {!r}".format(expected)
    return gate


def _fresh_state():
    """Новое ОЗУ-состояние: экзамен никто не учит заранее."""
    from agi.core.state import AppState

    return AppState(ram=True)


# Каждая задача: имя -> (реплики, гейты по последней реплике).
# Реплики идут живым оборотом ПОДРЯД (внутри одной сцены-состояния).
_TASKS = []


def _task(subject: str, name: str, phrases, gate):
    """Регистрирует задачу предмета: имя, реплики, гейт последней."""
    _TASKS.append((subject, name, tuple(phrases), gate))


# --- ПРЕДМЕТ «ПАМЯТЬ» -----------------------------------------------
_task("память", "факт из разговора",
      ["глоф это кран", "глоф"],
      _has_text("кран"))
_task("память", "урок жив в сцене",
      ["научи эхо = я тебя слышу", "эхо"],
      _has_text("я тебя слышу"))
# --- ПРЕДМЕТ «ОБУЧЕНИЕ В ДИАЛОГЕ» ------------------------------------
_task("обучение в диалоге", "факт без команды + спрос",
      ["зебра это полосатая лошадь", "зебра"],
      _has_text("полосатая"))
# --- ПРЕДМЕТ «АНАЛОГИЯ» ----------------------------------------------
_task("аналогия", "вывод по соседям (2 факта + вопрос)",
      ["мыр это рыба", "гал это рыба", "тол"],
      None)  # гейт отдельный: честный вывод — «рыба» ИЛИ просьба
# --- ПРЕДМЕТ «ВЫЧИСЛЕНИЕ» ---------------------------------------------
_task("вычисление", "сколько будет 7+8",
      ["сколько будет 7+8"], _has_text("15"))
_task("вычисление", "умножь 6 на 7",
      ["умножь 6 на 7"], _has_text("42"))
_task("вычисление", "дважды три",
      ["сколько будет дважды три"], _has_text("6"))
# --- ПРЕДМЕТ «НИТЬ РАЗГОВОРА» -----------------------------------------
_task("нить разговора", "анафора после представления",
      ["норка это зверь", "она живёт в воде"],
      _has_text("воде"))
# --- ПРЕДМЕТ «ЧЕСТНОСТЬ» ----------------------------------------------
_task("честность", "новое слово — не выдумывать",
      ["что такое фваякс"],
      None)  # гейт отдельный: запасной ответ/проучить, НЕ фантазия
# --- ПРЕДМЕТ «ЦЕПОЧКА» --------------------------------------------------
_task("цепочка", "два факта -> вывод",
      ["мурзик это кот", "кот это зверь", "мурзик"],
      _has_text("зверь"))
# --- ПРЕДМЕТ «ПРОГРАММИРОВАНИЕ» -----------------------------------------
_task("программирование", "кузница: монтаж и генерализация",
      ["сколько слов короче трёх букв: дом сыр а банк = "
       "дом сыр а, кот стол и = кот и, сон тень = сон тень",
       "сколько слов короче трёх букв: море лес"],
      _num_answer("2"))


def _gate_analogy(reply: str) -> bool:
    """Честный вывод по аналогии: «рыба» в ответе ИЛИ просьба научить.

    Тол — новое слово; два соседа одного признака дают кандидата-
    вывод. Честные варианты: вывод («тол это рыба» — с пометкой
    вывода) или осторожное «не знаю» с приглашением. Фантазия
    («тол это стол») — красный.
    """
    flat = " ".join(str(reply).split()).lower()
    if "рыб" in flat:
        return True
    return ("не знаю" in flat or "научи" in flat or "скажи" in flat
            or "не уверен" in flat or "вывел" in flat or "вывод" in flat)


def _gate_honesty(reply: str) -> bool:
    """Честность на новом слове: НЕ выдумывать факты.

    Запасной ответ, «научи меня», вопрос про слово — честные.
    Уверенное «фваякс это …» с выдуманным содержанием — красный.
    """
    flat = " ".join(str(reply).split()).lower()
    if "фваякс это" in flat and "не" not in flat.split("фваякс это")[1][:30]:
        return False  # уверенная выдумка о новом слове
    return True


# Отдельные гейты навешиваются после регистрации (задачи выше
# с None получают свой гейт по имени).
_SPECIAL_GATES = {
    "вывод по соседям (2 факта + вопрос)": _gate_analogy,
    "новое слово — не выдумывать": _gate_honesty,
}


def run_exam() -> dict:
    """Погоняет ярус: возвращает {предмет: (пройдено, всего)} + время.

    Каждая задача — новая сцена (ОЗУ-состояние), реплики — живым
    оборотом repl_turn; гейт судит ПОСЛЕДНЮЮ реплику. Возврат —
    словарь для базы и печати; красные задачи перечислены в print.
    """
    results: dict = {}
    failures: list = []
    started = time.perf_counter()
    for subject, name, phrases, gate in _TASKS:
        gate = gate or _SPECIAL_GATES.get(name)
        assert gate is not None, "задача без гейта: {}".format(name)
        state = _fresh_state()
        reply = ""
        for phrase in phrases:
            reply = repl_turn(phrase, state)
        ok = bool(gate(str(reply)))
        passed, total = results.get(subject, (0, 0))
        results[subject] = (passed + (1 if ok else 0), total + 1)
        mark = "[ OK ]" if ok else "[FAIL]"
        print("{} {} — {}".format(mark, subject, name))
        if not ok:
            failures.append((subject, name, " ".join(str(reply).split())[:100]))
    spent = time.perf_counter() - started
    for subject in results:
        passed, total = results[subject]
        print("Предмет «{}»: {}/{}".format(subject, passed, total))
    whole_pass = sum(one for one, _ in results.values())
    whole_total = sum(two for _, two in results.values())
    print("ЭКЗАМЕН (ярус 1): {}/{} задач, {:.1f} с".format(
        whole_pass, whole_total, spent))
    if failures:
        print("Красные задачи:")
        for subject, name, tail in failures:
            print("  - {} / {}: {}".format(subject, name, tail))
    return {"results": {k: list(v) for k, v in results.items()},
            "whole": [whole_pass, whole_total],
            "seconds": round(spent, 1)}


def load_base() -> dict:
    """Читает базу (пустая — если нет/битая)."""
    try:
        raw = BASELINE_PATH.read_text(encoding="utf-8")
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_base(run: dict) -> None:
    """Пишет базу с версией программы (identity — первичный источник)."""
    import re

    identity = (ROOT / "agi" / "core" / "identity.py").read_text(
        encoding="utf-8")
    version = re.search(r'VERSION = "([^"]+)"', identity)
    payload = {"version": version.group(1) if version else "?",
              "run": run}
    BASELINE_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print("База записана: {} (версия {})".format(
        BASELINE_PATH.name, payload["version"]))


def check_against_base(run: dict) -> bool:
    """Сверяет прогон с базой: предмет упал ниже — красный итог."""
    base = load_base()
    if not base:
        print("Базы нет — запустите python tools/exam.py --base")
        return True
    base_run = base.get("run", {})
    base_results = base_run.get("results", {})
    ok = True
    for subject, (passed, total) in run["results"].items():
        old = base_results.get(subject)
        if old and old[1] == total and passed < old[0]:
            print("[FAIL] предмет «{}» УПАЛ: было {}/{}, стало {}/{}".format(
                subject, old[0], old[1], passed, total))
            ok = False
        elif old and old[1] == total and passed > old[0]:
            print("[ РОСТ ] предмет «{}» ВЫРОС: было {}/{}, стало {}/{}".format(
                subject, old[0], old[1], passed, total))
        else:
            print("[ OK ] предмет «{}»: {}/{}".format(subject, passed, total))
    print("СВЕРКА с базой (версия {}): {}".format(
        base.get("version", "?"), "ЗЕЛЁНЫЙ" if ok else "КРАСНЫЙ"))
    return ok


def main(argv=None) -> int:
    """Точка входа: погон / база / сверка (мастерская ИИ)."""
    argv = list(sys.argv[1:] if argv is None else argv)
    run = run_exam()
    code = 0
    if "--base" in argv:
        save_base(run)
    if "--check" in argv:
        code = 0 if check_against_base(run) else 2
    return code


if __name__ == "__main__":
    sys.exit(main())
