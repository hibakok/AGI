# -*- coding: utf-8 -*-
"""Живая проба этапа 246 (ДО кода — измеряет разрыв, ПОСЛЕ — закрытие).

Разрыв (столп «Ученик мышления», планы после шага 5): склад исходов
читает сигнал «не помогло» только на своей фразе (outcome.muted
глушит ВСЁ порождение фразы) и не различает, КАКАЯ ветвь несла
догадку. Промахи копятся по видам (row[kind]), но НИКТО их не читает:
ветвь, чьи догадки-достройки не помогали на многих фразах, продолжает
достраивать ответы следующей встречи — повтор бесполезной догадки
для вида ветви не существует.

Проба измеряет на живом обороте (настоящий AppState, repl.turn):
1. ветвь «знакомые слова» достраивает догадку;
2. повтор — сигнал «не помогло» (промах копится по виду);
3. НО достройка той же ветви звучит и дальше на НОВЫХ фразах —
   промахи вида нигде не читаются (разрыв ДО кода);
4. вердикт пробы по живым числам.

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/probe246_cooling.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.console import repl  # noqa: E402
from agi.core import answerkind  # noqa: E402
from agi.core.state import AppState  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ (пробы не трогают файлы)."""
    return AppState(ram=True)


def _kind(reply, reason):
    return answerkind.kind(reason)


def _carried(reply):
    return "нейро-модель опыта подсказывает продолжение" in reply.lower()


def _seed_speech(state):
    """Кормит живую речь: слова для словаря и продолжений."""
    for phrase in [
        "море это большое соленая вода",
        "море шумит волнами",
        "река это большая пресная вода",
        "река шумит камнями",
        "щука плавает в реке",
        "мы ели уху из щуки на море",
        "ветер гонит волны на море",
        "лодка плывет по реке",
    ]:
        repl.turn(phrase, state)


def main() -> int:
    state = _fresh()
    _seed_speech(state)

    print("=== 1. ДОГАДКА-ДОСТРОЙКА ВЕТВИ «ЗНАКОМЫЕ СЛОВА» ===")
    # Фраза незнакома целиком, но слово «щука» знакомо — ветвь
    # отвечает знанием о щуке и ДОСТРАИВАЕТ догадкой продолжения.
    p1 = "щука где плавает"
    r1 = repl.turn(p1, state)
    print("фраза: «{}»".format(p1))
    print("ответ: {}".format(r1.strip().splitlines()[0][:100]))
    print("несёт догадку: {}".format(_carried(r1)))

    print()
    print("=== 2. ПОВТОР — СИГНАЛ «НЕ ПОМОГЛО» ===")
    r2 = repl.turn(p1, state)
    misses = state.outcome.misses(p1)
    print("повтор той же фразы: {}".format(r2.strip().splitlines()[0][:100]))
    print("несёт догадку: {} | промахи на фразе: {}".format(
        _carried(r2), misses))
    muted = state.outcome.muted(p1)
    print("muted (догадка фразы отступила): {}".format(muted))

    print()
    print("=== 3. ЗАКОНОМЕРНОСТЬ: ТРИ РАЗНЫЕ ФРАЗЫ С ПРОМАХОМ ВИДА ===")
    # Остывание требует COOL_PHRASES разных фраз: одна — случайность.
    # Фразы подбираются туда, где отвечает само порождение (слова
    # фразы не имеют фактов — ветвь «знакомые слова» молчит):
    # спрашивали — звучала догадка вида «нейро-генерация» —
    # повторяли (человек повторяет, когда ответ не помог).
    q1 = "куда уплывает щука"
    q2 = "что шумит на волнах"
    q3 = "где лежит лодка"
    r3 = repl.turn(q1, state)
    print("фраза 1 «{}»: догадка {}".format(q1, _carried(r3)))
    repl.turn(q1, state)  # повтор — промах вида
    r_q2 = repl.turn(q2, state)
    print("фраза 2 «{}»: догадка {}".format(q2, _carried(r_q2)))
    repl.turn(q2, state)
    r_q3 = repl.turn(q3, state)
    print("фраза 3 «{}»: догадка {}".format(q3, _carried(r_q3)))
    repl.turn(q3, state)
    print("промахи по видам: {}".format(state.outcome.kind_misses()))
    print("фраз с догадкой (spoken): {}".format(state.outcome.phrases_of()))
    cooled = state.outcome.cooled("нейро-генерация")
    print("вид «нейро-генерация» остыл: {}".format(cooled))

    print()
    print("=== 4. ЗАКРЫТИЕ: ОСТЫВШИЙ ВИД МОЛЧИТ НА НОВОЙ ФРАЗЕ ===")
    p4 = "лодка куда плывет"
    r5 = repl.turn(p4, state)
    print("совершенно новая фраза «{}»: {}".format(
        p4, r5.strip().splitlines()[0][:100]))
    print("несёт догадку: {} — остывший вид умолкает ВЕЗДЕ".format(
        _carried(r5)))
    line = state.outcome.status_line()
    print("строка статуса: {}".format(line))

    print()
    ok_closed = _carried(r1) and muted and not _carried(r5) and cooled
    ok_honest = state.outcome.cooled("мнение") is False
    print("итог пробы: остывание вида закрыло разрыв — {} "
          "(догадка звучала до сигнала, на новой фразе после "
          "остывания — молчит; чужие виды не остыли: {})".format(
              ok_closed, ok_honest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
