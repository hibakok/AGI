# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА ДО КОДА — этап 289, шаг 4 «ПУНКТУАЦИЯ ПОГЛОЩЁННОГО
ОТВЕТА» (столп «Поглощение без заминок», уровень 10 планов).

Методика ревизии 87 (docs/Критический разбор.md): анализ не доверяет
документации и мерит ФАКТИЧЕСКОЕ поведение живого оборота ДО правок.
Заморожена сессией этапа 289 (папка «Наработки» пуста — сессия
16.12.2026 закрыла шаг 3в целиком, проба — НОВЫЙ материал шага 4).

ЧТО МЕРИЕТ. Поглощение (absorbtwin.taken / routed_taken) отдаёт
работу порождению строкой " ".join(walked) — ЧИСТЫЕ слова опыта.
Настоящий ответ ветви несёт ЗНАКИ И СТРОКИ: приветствие — «Здравствуй!
Я — Агни.» (восклицание, тире, точка), команда «что ты умеешь» —
шапку «Что я уже умею (N):» и построчный список умений. План части 10
(«Глобальные планы», шаг 4) называет сухость честной ценой валюты
сверок: слова учатся чистыми (content срезает знаки), потому
поглощённый ответ звучит «здравствуй агни чем могу помочь» без
знаков и строк.

СЦЕНЫ ПРОБЫ (все — живой оборот repl_turn/repl_learn, никакой
симуляции):

- СЦЕНА А «ПРИВЕТСТВИЕ»: 8 «привет» — на 8-й встрече вид «рефлекс»
  готов и поглощение берёт работу. Замер: знаки ответа ветви
  (эталон) против знаков поглощённого ответа.
- СЦЕНА Б «КОМАНДА УМЕНИЙ»: 8 «что ты умеешь» — вид «команда»
  (учтён этапом 288) готов, ответ ветви — МНОГОСТРОЧНЫЙ список
  с шапкой. Замер: строки и шапка поглощённого ответа.
- СЦЕНА В «ПЕРЕЗАПУСК»: после поглощения — новый запуск на том же
  data-каталоге, первое «привет» звучит порождением. Замер: знаки
  переживают ли рестарт.

Никаких правок кода: только замер. Каждый блок печатает
ПАДЕНИЕ/ЧЕСТНО, итог — замороженные числа для проверок этапа.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_learn, repl_turn  # noqa: E402

# Знаки, которые несёт ответ ветви (пунктуация и строки).
SIGNS = "!.,—:;?"


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _reason(state) -> str:
    """Причина последнего ответа живого оборота."""
    return state.last_reason or ""


def scene_a() -> list:
    """Сцена А: поглощённое приветствие против ветви — знаки."""
    print("=== СЦЕНА А «ПРИВЕТСТВИЕ»: 8 «привет» до готовности вида ===")
    state = _fresh()
    branch = ""
    last = ""
    for meet in range(1, 9):
        last = repl_turn("привет", state)
        tag = "поглощение" if "погло" in _reason(state) else "ветвь"
        if tag == "ветвь":
            branch = last
        print("  встреча {}: [{}] {!r}".format(meet, tag, last[:74]))
    fallen = []
    print("  эталон ветви: {!r}".format(branch[:74]))
    print("  знаки ветви: {}".format(sorted({z for z in branch if z in SIGNS})))
    if "погло" in _reason(state):
        marks = sorted({z for z in last if z in SIGNS})
        print("  знаки поглощённого: {}".format(marks))
        if not marks:
            fallen.append("СУХОСТЬ: поглощённое приветствие без знаков "
                         "(ветвь несёт «!», «—», «.»)")
    else:
        fallen.append("поглощение НЕ взяло приветствие за 8 встреч")
    return fallen


def scene_b() -> list:
    """Сцена Б: поглощённая команда умений — шапка и строки."""
    print("=== СЦЕНА Б «КОМАНДА УМЕНИЙ»: 8 «что ты умеешь» ===")
    state = _fresh()
    branch = ""
    last = ""
    for meet in range(1, 9):
        last = repl_turn("что ты умеешь", state)
        tag = "поглощение" if "погло" in _reason(state) else "ветвь"
        if tag == "ветвь":
            branch = last
        print("  встреча {}: [{}] строк={} {!r}".format(
            meet, tag, len(last.splitlines()), last[:64]))
    fallen = []
    branch_lines = len(branch.splitlines())
    branch_hat = "Что я уже умею" in branch
    print("  эталон ветви: строк={}, шапка={}".format(branch_lines, branch_hat))
    if "погло" in _reason(state):
        got_lines = len(last.splitlines())
        got_hat = "Что я уже умею" in last
        print("  поглощённый: строк={}, шапка={}".format(got_lines, got_hat))
        if got_lines < branch_lines:
            fallen.append("СУХОСТЬ: поглощённая команда однострочна "
                          "(ветвь давала {} строк)".format(branch_lines))
        if not got_hat:
            fallen.append("СУХОСТЬ: шапка списка умений потеряна")
    else:
        fallen.append("поглощение НЕ взяло команду за 8 встреч")
    return fallen


def scene_c() -> list:
    """Сцена В: перезапуск — знаки переживают рестарт?"""
    print("=== СЦЕНА В «ПЕРЕЗАПУСК»: новый запуск, первое «привет» ===")
    folder = tempfile.mkdtemp(prefix="agi_probe289_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        from agi.core.state import AppState

        first = AppState()
        for _ in range(8):
            repl_learn("привет", first)
        first.embed.flush()
        second = AppState()
        reply, reason, _ = repl_learn("привет", second)
        print("  причина: {!r}".format(reason[:56]))
        print("  ответ:   {!r}".format(reply[:74]))
        fallen = []
        if "погло" in reason and not any(z in reply for z in SIGNS):
            fallen.append("ПЕРЕЗАПУСК: поглощённый ответ без знаков")
        return fallen
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def main() -> int:
    fallen = []
    fallen += scene_a()
    fallen += scene_b()
    fallen += scene_c()
    print("")
    print("=== ИТОГ ПРОБЫ (заморожено ДО правок) ===")
    if fallen:
        for one in fallen:
            print("ПАДЕНИЕ:", one)
    else:
        print("ЧЕСТНО: падений нет")
    return len(fallen)


if __name__ == "__main__":
    sys.exit(main())
