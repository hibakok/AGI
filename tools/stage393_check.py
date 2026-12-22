# -*- coding: utf-8 -*-
r"""Проверки этапа 393 — «КОНСОЛИДАЦИЯ ЖУРНАЛА ПРИ СТАРТЕ:
ПЕРЕНОС ДИАЛОГА ПЕРЕЖИВАЕТ ПЕРЕЗАПУСК» (0.383.0; шаг 6 задачи
«рекуррентный субстрат» — Наработки/ЗАДАЧА_рекуррентный_
субстрат.md; замер — tools/probe393_before.py, сцены А–Г).

Рана (проба 393): перенос диалога (h0, этап 388) — runtime;
перезапуск честно рвал шов реплик («последнее слово прошлой
реплики -> первое слово следующей»): живой перенос 4/6
попаданий первого слова ответной фразы, после рестарта 0/6;
свежие фразы (после последней записи файла) терялись вовсе —
субстрат журнал не читал (нейро-основа консолидирует с 185).

Лечение: кирпичик Recurrent.learn_history (потолок HISTORY_CAP
свежих фраз журнала живым hear, счётчики меры tried/hits НЕ
трогает — экзамен на живых репликах, прецедент embed) + вызов
в main.run рядом с embed.learn_history (одна точка старта,
«рекуррентная модель при старте»). Замер после: шов после
рестарта с консолидацией 4/6 (хвост 12 фраз — 5/6), перенос
жив (позиция 0 — цель), 1000 фраз — ~0.03 с.

Проверки:

1. ЛЕЧЕНИЕ ЖИВО: шов после рестарта с консолидацией >= 4/6
   (без неё — 0/6);
2. ПОРЯДОК ЧТЕНИЯ: журнал читается старые -> свежие (перенос
   берётся от ПОСЛЕДНЕЙ фразы);
3. ЧЕСТНОСТЬ МЕРЫ: счётчики tried/hits не меняются
   консолидацией (сравнение миров, проба Г);
4. ПОТОЛОК: читается не больше HISTORY_CAP фраз (длинный
   журнал не рвёт бюджет старта);
5. ПУСТОЙ/БИТЫЙ ЖУРНАЛ: тишина, программа не падает;
6. ПОВТОРНАЯ КОНСОЛИДАЦИЯ: вторая консолидация того же журнала
   не рушит модель (слова живы, шов жив);
7. ЖИВОЙ ОБОРОТ ЦЕЛ: hear/foresee прежние, перенос после
   консолидации жив (позиция 0 — цель), детерминизм;
8. ПРОВОД В main.run: строка «рекуррентная модель при старте»
   жива в исходе старта (исходник main.py содержит вызов).
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.journal import Journal  # noqa: E402
from agi.core.recurrent import (  # noqa: E402
    HISTORY_CAP, Recurrent)
from probe393_before import SEAMS, _seam_hit1  # noqa: E402
from tools.checklib import expect  # noqa: E402

CYCLES = 50


def _journal_with_seams(tmp: str) -> Path:
    """Журнал прошлой встречи: циклы пар реплик (файл на диске)."""
    journal = Journal(path=os.path.join(tmp, "journal.log"))
    for _ in range(CYCLES):
        for first, second in SEAMS:
            journal.write_user(first)
            journal.write_user(second)
    return journal


def seam_restored() -> None:
    """1: консолидация возвращает шов после перезапуска."""
    with tempfile.TemporaryDirectory() as tmp:
        journal = _journal_with_seams(tmp)
        # Без консолидации: свежая модель, шов мёртв (рана).
        bare = Recurrent()
        bare_hits = _seam_hit1(bare)
        expect("393-рана: без консолидации шов мёртв (0/6)",
               bare_hits == 0,
               "без консолидации {}/6 — рана не воспроизводится".format(
                   bare_hits))
        # С консолидацией: шов жив (лечение).
        model = Recurrent()
        model.learn_history(journal)
        hits = _seam_hit1(model)
        expect("393-лечение: шов после рестарта >= 4/6 ({}/6)".format(
                   hits),
               hits >= 4,
               "консолидация шов не вернула")


def order_old_to_new() -> None:
    """2: журнал читается старые -> свежие (перенос — от последней)."""
    with tempfile.TemporaryDirectory() as tmp:
        journal = Journal(path=os.path.join(tmp, "journal.log"))
        journal.write_user("кит плывёт быстро")
        journal.write_user("сом молчит тихо")
        model = Recurrent()
        seen = []
        original = model.hear

        def spy(phrase: str) -> None:
            seen.append(phrase)
            original(phrase)

        model.hear = spy
        model.learn_history(journal)
        expect("393-порядок: первой читается СТАРАЯ фраза",
               seen and seen[0] == "кит плывёт быстро",
               "порядок: {!r}".format(seen))
        expect("393-порядок: последней читается СВЕЖАЯ фраза",
               seen and seen[-1] == "сом молчит тихо",
               "порядок: {!r}".format(seen))


def measure_untouched() -> None:
    """3: счётчики tried/hits консолидация не трогает."""
    with tempfile.TemporaryDirectory() as tmp:
        journal = _journal_with_seams(tmp)
        model = Recurrent()
        tried0, hits0 = model.tried(), model.hits()
        total0 = model.total()
        model.learn_history(journal)
        expect("393-мера: tried не тронут ({} == {})".format(
                   tried0, model.tried()),
               model.tried() == tried0,
               "tried {} -> {}".format(tried0, model.tried()))
        expect("393-мера: hits не тронут ({} == {})".format(
                   hits0, model.hits()),
               model.hits() == hits0,
               "hits {} -> {}".format(hits0, model.hits()))
        expect("393-мера: реплики журнала НЕ считаются живыми ({} == {})"
               .format(total0, model.total()),
               model.total() == total0,
               "total {} -> {}".format(total0, model.total()))


def cap_respected() -> None:
    """4: читается не больше HISTORY_CAP фраз."""
    with tempfile.TemporaryDirectory() as tmp:
        journal = Journal(path=os.path.join(tmp, "journal.log"))
        for index in range(HISTORY_CAP * 3):
            journal.write_user("фраза номер {}".format(index))
        model = Recurrent()
        seen = []
        original = model.hear

        def spy(phrase: str) -> None:
            seen.append(phrase)
            original(phrase)

        model.hear = spy
        model.learn_history(journal)
        expect("393-потолок: прочитано {} <= HISTORY_CAP {}".format(
                   len(seen), HISTORY_CAP),
               len(seen) <= HISTORY_CAP,
               "прочитано {} фраз".format(len(seen)))
        expect("393-потолок: хвост — СВЕЖИЕ фразы (последняя «{}»)"
               .format(seen[-1] if seen else ""),
               seen and seen[-1] == "фраза номер {}".format(
                   HISTORY_CAP * 3 - 1),
               "последняя: {!r}".format(seen[-1] if seen else None))


def empty_and_broken_journal() -> None:
    """5: пустой и битый журнал — тишина, программа не падает."""
    with tempfile.TemporaryDirectory() as tmp:
        empty = Journal(path=os.path.join(tmp, "empty.log"))
        model = Recurrent()
        try:
            model.learn_history(empty)
            ok = True
        except Exception as error:  # noqa: BLE001 — проверка не падает
            ok = False
            print("    упала: {}".format(error))
        expect("393-пустой-журнал: тишина без падения", ok,
               "консолидация пустого журнала упала")
        broken = os.path.join(tmp, "broken.log")
        with open(broken, "w", encoding="utf-8") as handle:
            handle.write("мусор без стороны\n{{{\n")
        model2 = Recurrent()
        try:
            model2.learn_history(Journal(path=broken))
            ok2 = True
        except Exception as error:  # noqa: BLE001
            ok2 = False
            print("    упала: {}".format(error))
        expect("393-битый-журнал: тишина без падения", ok2,
               "консолидация битого журнала упала")


def repeat_consolidation_stable() -> None:
    """6: повторная консолидация того же журнала не рушит модель."""
    with tempfile.TemporaryDirectory() as tmp:
        journal = _journal_with_seams(tmp)
        model = Recurrent()
        model.learn_history(journal)
        first_hits = _seam_hit1(model)
        words_before = model.words()
        model.learn_history(journal)
        second_hits = _seam_hit1(model)
        expect("393-повтор: шов жив после второй консолидации "
               "({}/6 -> {}/6)".format(first_hits, second_hits),
               second_hits >= 4,
               "шов умер: {}/6".format(second_hits))
        expect("393-повтор: словарь не сломан ({} слов)".format(
                   model.words()),
               model.words() >= words_before,
               "словарь уменьшился: {} -> {}".format(
                   words_before, model.words()))


def live_turn_alive() -> None:
    """7: живой оборот цел — hear/foresee/перенос/детерминизм."""
    with tempfile.TemporaryDirectory() as tmp:
        journal = _journal_with_seams(tmp)
        model = Recurrent()
        model.learn_history(journal)
        # Перенос жив: hear первой реплики, прогноз первого слова
        # второй — по ПЕРЕНОСУ (позиция 0 — цель, этап 388).
        model.hear("кит плывёт быстро")
        guess = model.foresee(["быстро"], limit=3)
        expect("393-перенос: foresee('быстро') -> 'утром' ({})".format(
                   guess),
               bool(guess) and guess[0] == "утром",
               "прогноз: {!r}".format(guess))
        # Детерминизм: одна и та же история — одна модель.
        twin = Recurrent()
        twin.learn_history(journal)
        twin.hear("кит плывёт быстро")
        expect("393-детерминизм: две модели дают один прогноз",
               twin.foresee(["быстро"], limit=3) == guess,
               "{!r} против {!r}".format(
                   twin.foresee(["быстро"], limit=3), guess))
        # Прямые вызовы без журнала — прежний мир (пусто — тишина).
        fresh = Recurrent()
        expect("393-прямой-вызов: без консолидации перенос честно мёртв",
               not fresh.foresee(["быстро"]),
               "прогноз из ничего: {!r}".format(
                   fresh.foresee(["быстро"])))


def wire_in_main() -> None:
    """8: провод в main.run жив («рекуррентная модель при старте»)."""
    source = (ROOT / "agi" / "main.py").read_text(encoding="utf-8")
    expect("393-провод: main.run зовёт learn_history",
           "state.recurrent.learn_history" in source,
           "вызова нет в main.py")
    expect("393-провод: мерится часами старта",
           "рекуррентная модель при старте" in source,
           "строки slowmap нет")


def main() -> int:
    print("= Проверки этапа 393: консолидация возвращает шов =")
    seam_restored()
    order_old_to_new()
    measure_untouched()
    cap_respected()
    empty_and_broken_journal()
    repeat_consolidation_stable()
    live_turn_alive()
    wire_in_main()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 393 (машина ярусов зовёт без выхода)."""
    seam_restored()
    order_old_to_new()
    measure_untouched()
    cap_respected()
    empty_and_broken_journal()
    repeat_consolidation_stable()
    live_turn_alive()
    wire_in_main()


if __name__ == "__main__":
    sys.exit(main())
