# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА ДО КОДА — этап 290, шаг 5 «ПОТОЧНОСТЬ ПОГЛОЩЕНИЯ»
(столп «Поглощение без заминок», уровень 10 планов).

Методика ревизии 87 (docs/Критический разбор.md): анализ не доверяет
документации и мерит ФАКТИЧЕСКОЕ поведение живого оборота ДО правок.
Заморожена сессией этапа 290 (папка «Наработки» пуста — сессия
16.12.2026 закрыла этап 289 целиком; проба — НОВЫЙ материал шага 5).

ЧТО МЕРИЕТ. Честный остаток столпа: «длинные ответы за WORD_CAP голос
пишут, но порождением не берутся вовсе — потолок валюты». Проба идёт
дальше заявления плана и мерит КОД: валюта двойника — content(reply),
а content срезает ответ до WORD_CAP=12 слов. Значит, ворота этапа
279 («работа берётся только ответом, который проход воспроизводит
ЦЕЛИКОМ») сверяют проход с ПЕРВЫМИ 12 СЛОВАМИ ответа — и для ответов
длиннее 12 слов «ЦЕЛИКОМ» — ЛОЖЬ: проход 12 слов равен срезанной
валюте, ворота открываются, и поглощение отдаёт пользователю ОБРЕЗОК.
Это не «работа честно держится за ветвью» — это регрессия живого
диалога: поглощённый ответ теряет факты и строки.

СЦЕНЫ ПРОБЫ (все — живой оборот repl_learn/repl_turn, никакой
симуляции):

- СЦЕНА А «5-ФАКТНАЯ СВОДКА»: мурена с пятью фактами, 8 «что ты
  знаешь о мурене» — ветвь даёт сводку в 4 строках со всеми
  фактами; замер: сколько слов и фактов теряет ПОГЛОЩЁННЫЙ ответ.
- СЦЕНА Б «МАРШРУТ СКИЛЛОВ»: 8 «что ты умеешь» (команда, 95 строк),
  потом «что умеешь» (маршрут этапа 288 без оборота); замер:
  маршрут отвечает обрезком в 12 слов.
- СЦЕНА В «РАСПРЕДЕЛЕНИЕ ДЛИН»: сколько смысловых слов несут
  настоящие ответы программы (сводка, кто ты, статус, помощь,
  умения) — материал честного потолка поточности.
- СЦЕНА Г «КОНТРОЛЬ»: 2-фактная сводка (внутри WORD_CAP) —
  поглощается ЦЕЛИКОМ и сегодня (что должно остаться живым).

Никаких правок кода: только замер. Каждый блок печатает
ПАДЕНИЕ/ЧЕСТНО, итог — замороженные числа для проверок этапа.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_learn, repl_turn  # noqa: E402

# Смысловые слова без потолка (та же чистка, что у валюты, но честная
# к длине ответа — пробе нужно знать ПОЛНУЮ длину).
from agi.core import text as textmod  # noqa: E402
from agi.core.embed import STOP  # noqa: E402


def _full_words(reply: str) -> list:
    return [w for w in textmod.normalize(reply).split() if w not in STOP]


def _fresh():
    from agi.core.state import AppState

    return AppState(ram=True)


def scene_a() -> list:
    """Сцена А: 5-фактная сводка — что теряет поглощённый ответ."""
    print("=== СЦЕНА А «5-ФАКТНАЯ СВОДКА»: 8 «что ты знаешь о мурене» ===")
    state = _fresh()
    for lesson in ("мурена — это рыба", "мурена живёт в реке",
                   "мурена умеет плавать быстро", "мурена охотится ночью",
                   "мурена любит тёплую воду"):
        repl_learn(lesson, state)
    branch = ""
    last = ""
    for meet in range(1, 9):
        reply, reason, _ = repl_learn("что ты знаешь о мурене", state)
        tag = "поглощение" if "погло" in reason else "ветвь"
        if tag == "ветвь":
            branch = reply
        last = reply
        print("  встреча {}: [{}] слов={} строк={}".format(
            meet, tag, len(_full_words(reply)), len(reply.splitlines())))
    full = _full_words(branch)
    fallen = []
    print("  эталон ветви: {} смысловых слов, {} строк".format(
        len(full), len(branch.splitlines())))
    if "погло" in (state.last_reason or "") or last != branch:
        got = _full_words(last)
        print("  поглощённый: {} смысловых слов, {} строк".format(
            len(got), len(last.splitlines())))
        if len(got) < len(full):
            fallen.append("ОБРЕЗКА: поглощённая сводка {} слов из {} "
                         "— факты потеряны".format(len(got), len(full)))
        if len(last.splitlines()) < len(branch.splitlines()):
            fallen.append("ОБРЕЗКА: строк поглощённой сводки {} из {}".format(
                len(last.splitlines()), len(branch.splitlines())))
    else:
        fallen.append("поглощение НЕ взяло 5-фактную сводку за 8 встреч")
    return fallen


def scene_b() -> list:
    """Сцена Б: маршрут умений — обрезок вместо списка."""
    print("=== СЦЕНА Б «МАРШРУТ СКИЛЛОВ»: 8 «что ты умеешь» + «что умеешь» ===")
    state = _fresh()
    for _ in range(8):
        repl_turn("что ты умеешь", state)
    reply = repl_turn("что умеешь", state)
    branch_lines = 95  # эталон ветви — замер сцены В
    got = len(_full_words(reply))
    print("  маршрут: {} смысловых слов, {} строк (ветвь — {} строк)".format(
        got, len(reply.splitlines()), branch_lines))
    fallen = []
    if "погло" in (state.last_reason or ""):
        if len(reply.splitlines()) < branch_lines:
            fallen.append("ОБРЕЗКА МАРШРУТА: «что умеешь» звучит {} строками "
                         "из {} — список умений обрезан потолком валюты".format(
                             len(reply.splitlines()), branch_lines))
    else:
        fallen.append("маршрут НЕ взял работу (готовности нет)")
    return fallen


def scene_c() -> list:
    """Сцена В: распределение длин настоящих ответов программы."""
    print("=== СЦЕНА В «РАСПРЕДЕЛЕНИЕ ДЛИН» ===")
    from agi.core import identity

    state = _fresh()
    facts = 0
    for lesson in ("мурена — это рыба", "мурена живёт в реке",
                   "мурена умеет плавать быстро", "мурена охотится ночью",
                   "мурена любит тёплую воду"):
        repl_learn(lesson, state)
        facts += 1
    reply, _, _ = repl_learn("что ты знаешь о мурене", state)
    measured = {
        "сводка (5 фактов)": reply,
        "кто ты": repl_turn("кто ты", state),
        "статус": repl_turn("статус", state),
        "помощь": repl_turn("помощь", state),
        "что ты умеешь": identity.skills_text(),
    }
    fallen = []
    for name, text in measured.items():
        words = _full_words(text)
        print("  {:<18} {:>5} слов {:>4} строк {:>5} уникальных".format(
            name, len(words), len(text.splitlines()), len(set(words))))
    cap = 12
    for name, text in measured.items():
        full = len(_full_words(text))
        if full > cap:
            print("  ответ «{}» за потолком валюты {}: {} слов — "
                  "поглощение невозможно, ворота должны держать".format(
                      name, cap, full))
    return fallen


def scene_d() -> list:
    """Сцена Г (контроль): 2-фактная сводка поглощается ЦЕЛИКОМ."""
    print("=== СЦЕНА Г «КОНТРОЛЬ»: 2-фактная сводка (внутри WORD_CAP) ===")
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    branch = ""
    taken = False
    for meet in range(1, 9):
        reply, reason, _ = repl_learn("что ты знаешь о мурене", state)
        if "погло" in reason:
            taken = True
            if meet == 8:
                branch_words = _full_words(branch)
                got = _full_words(reply)
                print("  встреча {}: [поглощение] {} слов из {} эталона".format(
                    meet, len(got), len(branch_words)))
                if len(got) >= len(branch_words):
                    print("  КОНТРОЛЬ ЧЕСТЕН: короткая сводка целиком")
                    return []
                return ["КОНТРОЛЬ: даже короткая сводка обрезана"]
        else:
            branch = reply
        print("  встреча {}: [{}]".format(
            meet, "поглощение" if "погло" in reason else "ветвь"))
    if not taken:
        return ["КОНТРОЛЬ: 2-фактная сводка не поглощена (регрессия)"]
    return []


def main() -> int:
    fallen = []
    fallen += scene_a()
    fallen += scene_b()
    fallen += scene_c()
    fallen += scene_d()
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
