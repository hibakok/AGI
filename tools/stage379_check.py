# -*- coding: utf-8 -*-
r"""Проверки этапа 379 — «СВОЯ ВЕТВЬ МНЕНИЙ» (0.369.0).

Фронт (5) планов части 11 («вынос дороги мнений из выслушивания —
прецедент statetalk/relationlisten»), граница названа этапом 376
(«одна строка вида на ветвь — предел карты»: вид «мнение» не
принадлежал никому, поглощение мнений молчало).

Живая проба ДО кода — tools/probe379_before.py (сцены А–Г):
вид «мнение» накопил 4 ответа в методстате, absorb.absorbed —
пусто (мнения не кредитуют никого); дорога мнений жила внутри
ветви «выслушивание» (stateways), вопрос о мнении — в «сводке»
(selfask).

ЛЕЧЕНИЕ — своя ветвь (НОВЫЙ модуль agi/core/opinionbranch.py):

- РЕЕСТР: ветвь «мнение» в skillreg.BRANCHES перед «выслушиванием»
  (слышание opinion.heard + вопрос opinion.reply одним домом);
- КАРТА РОУТЕРА: «мнение»: ярус 1 (спрос и выслушивание), вид
  «мнение» — своя строка вида на ветвь;
- ВЫНОС: opinion.heard выехал из stateways.ways (ворота
  verb_led/evidence переехали вместе с ним — дословно);
- ГИГИЕНА потолка 500: обёртки реестра вынесены в skillbranch.py
  (skillreg 509 -> 131, перенос дословный).

Проверки:

1. ВЕТВЬ ЖИВА: вид «мнение» принадлежит ветви (карта роутера,
   ярус 1), позиция в реестре — перед выслушиванием.
2. КРЕДИТ ЧЕСТЕН: попадания «мнение» поглощают ВЕТВЬ МНЕНИЙ
   (граница 376 снята); тройки по-прежнему кредитуют выслушивание.
3. ЖИВОЙ ОБОРОТ: «кофе вкусный» — мнение (текст побитово прежний),
   методстат копит «мнение»; вопрос «что ты думаешь про кофе» —
   ветвью мнений (вид «мнение», не «сводка»).
4. ВОРОТА ЦЕЛЫ: свидетель подлежащего глушит хрупкое мнение
   (связь о знакомом предмете не умирает); сильное мнение глаголом
   живо; причина главнее мнения («море красивое потому что волны»).
5. КОНТРОЛИ: свежая память нейтральна (порядок побитово прежний);
   ветвь опыта не тронута; тексты opinion побитово прежние.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import absorb, answerkind, router, skillreg  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402


def branch_alive() -> None:
    """1: ветвь «мнение» жива в реестре и карте роутера."""
    names = [name for name, _ in skillreg.BRANCHES]
    expect("379-ветвь: «мнение» в реестре", "мнение" in names,
           "ветвей: {}".format(len(names)))
    expect("379-ветвь: «мнение» перед «выслушиванием»",
           names.index("мнение") < names.index("выслушивание"),
           "позиции: {} < {}".format(names.index("мнение"),
                                     names.index("выслушивание")))
    expect("379-ветвь: вид ветви — «мнение»",
           router._kind_of("мнение") == "мнение",
           router._kind_of("мнение"))
    expect("379-ветвь: ярус ветви — 1 (спрос и выслушивание)",
           router.tier_of("мнение") == 1, str(router.tier_of("мнение")))


def _store_with_hits(kind: str, count: int) -> absorb.PredictStore:
    """Склад предсказуемости с `count` попаданиями вида."""
    store = absorb.PredictStore()
    for _ in range(count):
        store.check([kind], kind)
    return store


def credit_honest() -> None:
    """2: мнения кредитуют свою ветвь; тройки — выслушивание."""
    state = AppState(ram=True)
    taken = absorb.absorbed(_store_with_hits("мнение", 4), state)
    expect("379-кредит: попадания «мнение» поглощают ветвь мнений",
           taken == ["мнение"], "поглощены: {}".format(taken))
    taken2 = absorb.absorbed(_store_with_hits("выслушивание", 4), state)
    expect("379-кредит: тройки по-прежнему кредитуют выслушивание",
           "выслушивание" in taken2, "поглощены: {}".format(taken2))
    expect("379-кредит: «выслушивание» видом «мнение» не тронуто",
           router._kind_of("выслушивание") == "выслушивание",
           router._kind_of("выслушивание"))


def live_turns() -> None:
    """3: живой оборот — слышание и вопрос одной ветвью."""
    state = AppState(ram=True)
    reply = repl_turn("кофе вкусный", state)
    expect("379-живой: мнение услышано (текст прежний)",
           reply.startswith("Услышал ваше мнение: «кофе — вкусный»"),
           reply[:60])
    families = router._families(state)
    expect("379-живой: методстат копит «мнение» ветвью",
           families.get("мнение", (0, 0, False))[0] >= 1,
           "мнение: {}".format(families.get("мнение")))
    asked = repl_turn("что ты думаешь про кофе", state)
    expect("379-живой: вопрос о мнении звучит",
           "Ваше мнение о «кофе»" in asked, asked[:60])
    families = router._families(state)
    expect("379-живой: вопрос мнения копит «мнение» (не сводку)",
           families.get("мнение", (0, 0, False))[0] >= 2,
           "мнение: {}".format(families.get("мнение")))
    expect("379-живой: причина мнения — видом «мнение»",
           answerkind.kind("ваше мнение: вы сказали «кофе — вкусный»")
           == "мнение",
           answerkind.kind("ваше мнение: вы сказали «кофе — вкусный»"))


def gates_whole() -> None:
    """4: ворота выслушивания целы после выноса."""
    state = AppState(ram=True)
    # Свидетель подлежащего: знакомый предмет + хрупкий хвост —
    # мнение молчит, фраза живёт кандидатом связи.
    repl_turn("кит это зверь", state)
    gate = repl_turn("кит дышит лёгкими", state)
    expect("379-ворота: свидетель глушит хрупкое мнение (связь жива)",
           "мнение" not in gate.lower(), gate[:60])
    # Сильное мнение глаголом — несмешиваемый сигнал, слышится.
    verb = repl_turn("я люблю мурену", state)
    expect("379-ворота: сильное мнение глаголом слышится",
           "Услышал ваше мнение" in verb, verb[:60])
    # Причина главнее мнения (этап 253 порядок жив).
    cause = repl_turn("море красивое потому что волны", state)
    expect("379-ворота: причина главнее мнения",
           "Услышала причину" in cause, cause[:60])
    # Вопрос-мнение («почему море красивое» без порции) — не
    # перехвачен причиной: hearing жил ДО причин в stateways,
    # вынос сохранил порядок (мнение ветвью ПОСЛЕ причин).
    st2 = AppState(ram=True)
    question = repl_turn("почему море красивое", st2)
    expect("379-ворота: вопрос-оценка без порции — мнением (порядок жив)",
           "мнение" in question.lower(), question[:60])


def controls() -> None:
    """5: контроли — нейтральность и целость текстов."""
    state = AppState(ram=True)
    expect("379-контроль: свежая память — порядок побитово прежний",
           router.order(state) == router.order(AppState(ram=True)),
           "порядок стабилен")
    # Ветви опыта не тронуты: монтаж жив.
    expect("379-контроль: имена врождённого реестра прежние",
           len(skillreg.names_innate()) == len(skillreg.BRANCHES),
           "врождённых: {}".format(len(skillreg.names_innate())))
    # Тексты opinion не менялись: перемена мнения прежним текстом.
    state2 = AppState(ram=True)
    repl_turn("мёд скучный", state2)
    change = repl_turn("передумал: мёд вкусный", state2)
    expect("379-контроль: перемена мнения — текст прежний",
           "Понял, вы передумали" in change, change[:60])


def main() -> int:
    print("= Проверки этапа 379: своя ветвь мнений =")
    branch_alive()
    credit_honest()
    live_turns()
    gates_whole()
    controls()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
        return 1
    return 0


def run_all() -> None:
    """Все проверки этапа 379 (машина ярусов зовёт без выхода)."""
    branch_alive()
    credit_honest()
    live_turns()
    gates_whole()
    controls()


if __name__ == "__main__":
    sys.exit(main())
