# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА ДО КОДА — этап 293, «СЛОВАРНАЯ ЦЕНА ЦЕПИ»
(столп «Поглощение без заминок», уровень 10 планов; честный
остаток № 1 ревизии 90 «Критического разбора»).

Методика ревизий разбора: анализ не доверяет документации и мерит
ФАКТИЧЕСКОЕ поведение живого оборота ДО правок. Заморожена сессией
этапа 293 (папка «Наработки» пуста — сессия 16.12.2026 закрыла
этапы 291–292 целиком; дефект назван остатком в планах этапа 291
и ревизией 90).

ЧТО МЕРИЕТ. Потолок цепи модели себя — CHAIN_CAP=60 — ВЕЧНАЯ
КОНСТАНТА (ownchain.py): сколько бы опыта ни копилось, цепь учит
только первые 60 смысловых слов ответа, а ворота двойника
(twinwalk.reply_words — полный ответ) честно проваливают всё, что
длиннее. Живой итог: «статус» (168 слов), «помощь» (217) и список
умений (3309) НЕ ПОГЛОЩАЮТСЯ НИКОГДА — не потому, что порождение
не способно, а потому, что цепь этих слов никогда не учила
(обрезалась на 60-м слове, знак конца не приписывался, проход
не мог завершиться). Петля R20 упирается в жёстянный потолок
В ДАННЫХ, который не растёт от опыта, — противоположность
требованию 6 цели (саморазвитие) и духу этапа 290 («одна правда:
сколько учу — столько могу пройти»).

СЦЕНЫ ПРОБЫ (живой оборот repl_turn, никакой симуляции):

- СЦЕНА А «ПОТОЛОК»: «статус» ×20 (вид «команда «статус»» богат
  встречами) — замер: сколько смысловых слов в полном ответе
  (reply_words без потолка), учит ли цепь столько же (CHAIN_CAP),
  есть ли у ответа знак конца (ownchain.teach приписывает знак
  только поместившемуся), готов ли вид двойника, звучит ли
  20-я «статус» поглощением. Прогноз по коду: ответ длиннее
  потолка, знака конца нет, поглощения нет — «никогда».
- СЦЕНА Б «ЦЕНА»: словарь после 20 «статус» — сколько УНИКАЛЬНЫХ
  слов добавила цепь (прирост словаря «отв:»-пространства против
  полного словаря): замер реальной словарной цены длинного ответа
  (сколько слов из 168 — новые для «отв:»-пространства, сколько
  уже знала живая речь).
- СЦЕНА В «КОНТРОЛЬ»: сводка (укороченный диалог, ответ до 60
  слов) поглощается как прежде — рост потолка не должен ломать
  прежний класс (кривая приветствия жива, если короткие ответы
  не тронуты).

Никаких правок кода: только замер. Итог — замороженные числа
для проверок этапа.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_turn  # noqa: E402


def _fresh():
    from agi.core.state import AppState
    return AppState(ram=True)


def _status_words(state) -> list:
    """Полный список смысловых слов ответа «статус» (валюта двойника)."""
    from agi.core import twinwalk
    reply = repl_turn("статус", state)
    return twinwalk.reply_words(state.embed, reply)


def scene_a() -> dict:
    """А: «статус» за потолком — поглощение невозможно НИКОГДА."""
    from agi.core import ownmodel, twinwalk
    from agi.core.state import AppState
    print("=== СЦЕНА А: «статус» — 20 встреч, потолок цепи ===")
    state = _fresh()
    words = _status_words(state)
    print("  смысловых слов полного «статус»: {}".format(len(words)))
    print("  потолок цепи CHAIN_CAP: {}".format(ownmodel.CHAIN_CAP))
    print("  потолок прохода TWIN_STEPS: {}".format(
        __import__("agi.core.absorbtwin", fromlist=["TWIN_STEPS"]).TWIN_STEPS))
    # 20 встреч команды (командный путь учит цепь тем же оборотом)
    for _ in range(20):
        repl_turn("статус", state)
    kind = "команда «статус»"
    print("  склад вида «{}»: seqs={} totals={}".format(
        kind, state.twin.seqs(kind), state.twin.totals(kind)))
    print("  готов ли вид (ready): {}".format(state.twin.ready(kind)))
    last = repl_turn("статус", state)
    absorbed = state.last_reason.startswith("поглощение")
    print("  21-я «статус» поглощена: {}".format(absorbed))
    print("  ответ (первые 80 знаков): {}".format(last[:80]))
    # знак конца: есть ли в словаре «отв:конец:команда «статус»»
    end = ownmodel.OwnModel.end_mark(kind)
    print("  знак конца «{}» в словаре: {}".format(
        end, state.embed.knows(end)))
    # сколько слов «статус» живёт в «отв:»-пространстве
    marked = [ownmodel.OwnModel.MARK + word for word in words]
    known = [word for word in marked if state.embed.knows(word)]
    print("  слов ответа в «отв:»-пространстве: {} из {}".format(
        len(known), len(marked)))
    return {
        "full": len(words), "cap": ownmodel.CHAIN_CAP,
        "ready": state.twin.ready(kind), "absorbed": absorbed,
        "end_known": state.embed.knows(end),
        "marked_known": len(known), "marked_total": len(marked),
    }


def scene_b(state=None) -> dict:
    """Б: словарная цена — прирост «отв:»-пространства от «статус»."""
    from agi.core import ownmodel
    print("=== СЦЕНА Б: словарная цена длинного ответа ===")
    state = state or _fresh()
    mark = ownmodel.OwnModel.MARK

    def own_count(st):
        return sum(1 for word in st.embed._words if word.startswith(mark))

    before_total = len(state.embed._words)
    before_own = own_count(state)
    for _ in range(20):
        repl_turn("статус", state)
    after_total = len(state.embed._words)
    after_own = own_count(state)
    print("  словарь всего: {} -> {} (прирост {})".format(
        before_total, after_total, after_total - before_total))
    print("  «отв:»-пространство: {} -> {} (прирост {})".format(
        before_own, after_own, after_own - before_own))
    print("  VOCAB_CAP: {}".format(state.embed.vocab_cap))
    return {"total": after_total, "own": after_own,
            "own_growth": after_own - before_own,
            "vocab_cap": state.embed.vocab_cap}


def scene_c() -> dict:
    """В: контроль — сводка до потолка поглощается как прежде."""
    print("=== СЦЕНА В: контроль (сводка до потолка) ===")
    state = _fresh()
    repl_turn("мурена это рыба", state)
    repl_turn("мурена живёт в море", state)
    repl_turn("мурена хищница", state)
    seqs = []
    kind = "сводка"
    for _ in range(10):
        reply = repl_turn("что ты знаешь про мурену", state)
        seqs.append(state.twin.seqs(kind))
    last_reason = state.last_reason
    print("  кривая seqs сводки: {}".format(seqs))
    print("  последняя причина: {}".format(last_reason[:80]))
    absorbed = last_reason.startswith("поглощение")
    print("  10-й вопрос поглощён: {}".format(absorbed))
    return {"curve": seqs, "absorbed": absorbed}


def main() -> int:
    print("ПРОБА 293 ДО КОДА — словарная цена цепи\n")
    a = scene_a()
    print()
    b = scene_b()
    print()
    c = scene_c()
    print("\n=== ИТОГ ПРОБЫ ===")
    print("А: полный «статус» {} слов > потолка {}: {} ; готовность: "
          "{} ; поглощение: {} ; знак конца живёт: {}".format(
              a["full"], a["cap"], a["full"] > a["cap"], a["ready"],
              a["absorbed"], a["end_known"]))
    print("Б: «отв:»-прирост от 20 «статус»: {} слов (словарь {}/{})"
          .format(b["own_growth"], b["total"], b["vocab_cap"]))
    print("В: контроль сводки — поглощение: {}".format(c["absorbed"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
