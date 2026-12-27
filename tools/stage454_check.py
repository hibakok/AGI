#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 454 (живой корм кузницы: правка в диалоге — материал).

КОРНЕВАЯ ЛОГИКА ЭТАПА (акты критического анализа сессии 246 —
Наработки/СЕССИЯ_246/РАЗМЫШЛЕНИЯ_АКТ1/2/3.md): кузница —
единственный орган «программа пишет программы» (требование 8) —
питалась ТОЛЬКО ритуальной батареей «предмет: вход = ответ» в
одной фразе. Живой опыт (провал вопроса-вычисления + короткий
ответ человека следующей репликой) умирал в слепой зоне: правки
не становились материалом органа роста ВООБЩЕ (замер ДО кода —
tools/probe454_before.py, сцена А КРАСНАЯ: правки «хун=3,
норэ=4» умерли, новый вопрос — снова честное незнание). Обучение
главного механизма требовало знания формата начинки — нарушение
требований 2 и 3 цели (обучение скармливанием данных, без
специальных способов).

Лечение — мост agi/core/forge_feed.py: ждущий вопрос (провал
вопроса-вычисления с честным незнанием) + пара (короткий ответ
человека — материал программы под предметом-головой вопроса,
число-слово цифрой) + попытка (та же петля forge.try_subject:
гейты, монтаж, молчание — ночная смена вернётся сама). Смонтиро-
ванная способность отвечает следующий вопрос ЕСТЕСТВЕННОЙ речью
(дверь применения synapply). Ноль новых механизмов роста.

МАРКЕРЫ ОКНА — выдуманные герои (урок 453: маркер обязан быть
уникален): хун, норэ, дарк, вельт, нивру, зольд, тумбус. Оборот
«сколько … в слове …» — НЕ маркер окна: это грамматика двери
применения (семья этапа 176, задокументирована в synapply
задолго до окна; сиблинг-грамматика — прецедент 451).

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. ГЛАВНОЕ: три правки живым оборотом (хун=3, норэ=4, дарк=4) —
   гейт различителя честно просит продолжение на двух, монтаж на
   третьей; НОВОЕ слово («вельт») вычислено способностью, предмет
   смонтирован в песочнице, корм очищен.
2. ГЕЙТ РАЗЛИЧИТЕЛЯ: две правды на двух парах («длина» против
   «последняя -> гласные -> счёт -> +3») — честная просьба
   продолжения, НЕ монтаж: совпадение — не смысл; пары живут.
3. НЕ ВЫДУМКА: невыучиваемый материал (сколько лет X -> слова)
   способностью не становится, вопрос честно не отвечает
   (сцена Б пробы зелёная ДО и ПОСЛЕ).
4. РАЗБОР: split_question (голова применения, материал — последнее
   слово, короткая фраза None, материал-контейнер None, две
   головы None, без головы None); answer_of (число-слово цифрой,
   вопрос None, определение None, длинная None, слово-суждение
   None, своя голова None); teachable (запасной, нейро-догадки
   и выводы — не-авторитетные ответы; правки живут мостом 455,
   авторитетные — контуром «неправда», этап 50).
5. СКЛАД: дедупликация по материалу (вторая правка перезаписывает),
   потолок пар, переживание файла (перезапуск).
6. ЖДУЩИЙ ВОПРОС: один шанс — длинная реплика после провала
   честно убивает вопрос (пара не пишется).
7. ИЗОЛЯЦИЯ + ДЕТЕРМИНИРОВАННОСТЬ: свой ОЗУ-состояние; два
   прогона — один итог дословно.
8. ПОТОЛКИ: модуль этапа и окно не перерастают 500 строк.

Запускается:  python tools/selfcheck.py --stages 454
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры окна — выдуманные герои (урок 453: «сова» жила в 22
# батареях; герои обязаны быть уникальны). Проверка чистоты —
# сцена 0: ни в чужих батареях, ни в коде программы.
MARKERS = ("хун", "норэ", "дарк", "вельт", "нивру", "зольд", "тумбус")


def _fresh_state():
    """Своё ОЗУ-состояние (изоляция проверок, прецедент 448)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _correct(state, pairs):
    """Живой поток правок: вопрос-провал + ответ человека."""
    for question, answer in pairs:
        repl_turn(question, state)
        repl_turn(answer, state)


def _computed(reply: str) -> bool:
    """Ответ — вычисление программой (5 букв «вельт»), не незнание."""
    return "5" in reply.split() and "догадка" not in reply.lower()


def check_markers_new() -> None:
    """Сцена 0: стена маркеров (правило 449) — код и батареи чисты."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage454_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def check_feed_mounts() -> None:
    """Сцена 1 (ГЛАВНОЕ): правки живого диалога рождают способность."""
    state = _fresh_state()
    _correct(state, [("сколько букв в слове хун", "три"),
                     ("сколько букв в слове норэ", "четыре"),
                     ("сколько букв в слове дарк", "четыре")])
    probe = repl_turn("сколько букв в слове вельт", state)
    expect("главное: способность смонтирована из правок",
           "сколько букв в слове" in state.sandbox.subjects(),
           str(state.sandbox.subjects()))
    expect("главное: новое слово вычислено программой",
           _computed(probe), probe[:120])
    expect("главное: корм очищен монтажом (говорящий предмет)",
           not state.forgefeed.pairs_of("сколько букв в слове"),
           str(state.forgefeed.pairs_of("сколько букв в слове")))


def check_discriminator() -> None:
    """Сцена 2: две правды на двух парах — просьба продолжения, не монтаж.

    Живой замер: на парах «хун=3, норэ=4» сходятся ДВЕ программы
    («длина» и «последняя -> гласные -> счёт -> прибавить 3») —
    гейт различителя просит продолжение; третья правка («дарк=4»)
    различает правды, и монтаж случается (сцена 1).
    """
    state = _fresh_state()
    _correct(state, [("сколько букв в слове хун", "три"),
                     ("сколько букв в слове норэ", "четыре")])
    expect("различитель: двух пар мало — способности нет",
           "сколько букв в слове" not in state.sandbox.subjects(),
           str(state.sandbox.subjects()))
    pairs = state.forgefeed.pairs_of("сколько букв в слове")
    expect("различитель: пары живут (спор просит продолжения)",
           len(pairs) == 2, str(pairs))


def check_not_fabricated() -> None:
    """Сцена 3: невыучиваемый материал — честность, не выдумка."""
    state = _fresh_state()
    _correct(state, [("сколько лет нивру", "семь"),
                     ("сколько лет зольд", "два")])
    probe = repl_turn("сколько лет тумбус", state)
    expect("не выдумка: способности нет",
           "сколько лет" not in state.sandbox.subjects(),
           str(state.sandbox.subjects()))
    expect("не выдумка: вопрос честно не отвечает",
           not _computed(probe), probe[:120])


def check_split() -> None:
    """Сцена 4: разбор вопроса-вычисления и ворота ответа."""
    from agi.core import forge_feed

    expect("разбор: голова и материал",
           forge_feed.split_question("сколько букв в слове хун")
           == ("сколько букв в слове", "хун"))
    expect("разбор: короткая фраза — None",
           forge_feed.split_question("сколько букв") is None)
    expect("разбор: материал-контейнер — None",
           forge_feed.split_question("сколько букв в слове") is None)
    expect("разбор: две головы — None",
           forge_feed.split_question("сколько покажи хун") is None)
    expect("разбор: без головы применения — None",
           forge_feed.split_question("буквы в слове хун") is None)
    expect("ответ: число-слово — цифрой",
           forge_feed.answer_of("три") == "3")
    expect("ответ: два слова — собой",
           forge_feed.answer_of("мама папа") == "мама папа")
    expect("ответ: вопрос — None", forge_feed.answer_of("три?") is None)
    expect("ответ: определение — None",
           forge_feed.answer_of("кот это зверь") is None)
    expect("ответ: длинная — None",
           forge_feed.answer_of("я думаю что это очень сложно") is None)
    expect("ответ: слово-суждение — None",
           forge_feed.answer_of("да") is None)
    expect("ответ: своя голова — None",
           forge_feed.answer_of("сколько хун") is None)
    expect("незнание: запасной ответ — да",
           forge_feed.teachable("ничего не подошло — запасной ответ"))
    expect("незнание: нейро-догадка — да",
           forge_feed.teachable("нейро-генерация: продолжение"))
    # ЭТАП 455 (перегон за фактом, прецедент 424 «проверка ждала
    # прошлое»): мост правок догадок и выводов (шаг 8 фронта живого
    # корма) снял границу 454 «выводы — нет» — teachable теперь
    # всякий не-авторитетный ответ (answerkind.no_answer, один
    # источник). Смысл сцены жив: правка мнения без значения
    # («неправда») парой по-прежнему не становится.
    expect("незнание: вывод по аналогии — да (мост 455)",
           forge_feed.teachable("мой вывод по аналогии: кот"))
    expect("незнание: авторитетный факт — нет",
           not forge_feed.teachable("факт из памяти: кот"))


def check_store() -> None:
    """Сцена 5: склад пар — правка, потолок, перезапуск."""
    from agi.core import forge_feed

    store = forge_feed.ForgeFeed()
    store.note_pair("предмет", "хун", "3")
    store.note_pair("предмет", "хун", "4")  # вторая правка главнее
    expect("склад: правка перезаписывает пару",
           store.pairs_of("предмет") == [("хун", "4")],
           str(store.pairs_of("предмет")))
    for index in range(forge_feed.MAX_PAIRS + 3):
        store.note_pair("предмет", "слово{}".format(index), "1")
    expect("склад: потолок пар честен",
           len(store.pairs_of("предмет")) == forge_feed.MAX_PAIRS,
           str(len(store.pairs_of("предмет"))))
    # Переживание файла: изолированная папка данных (AGI_DATA)
    old = os.environ.get("AGI_DATA")
    folder = None
    try:
        import tempfile

        folder = tempfile.mkdtemp(prefix="agi_stage454_")
        os.environ["AGI_DATA"] = folder
        from agi.core.state import AppState

        live = AppState(ram=False)
        live.forgefeed.note_pair("предмет файла", "хун", "3")
        reboot = AppState(ram=False)
        expect("склад: пары переживают перезапуск",
               reboot.forgefeed.pairs_of("предмет файла") == [("хун", "3")],
               str(reboot.forgefeed.pairs_of("предмет файла")))
    finally:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
        if old is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = old


def check_one_chance() -> None:
    """Сцена 6: ждущий вопрос — один шанс спариться.

    Длинная реплика после провала — не ответ (ворота answer_of):
    ждущий вопрос честно умирает, позднее «три» парой не станет.
    """
    state = _fresh_state()
    repl_turn("сколько букв в слове хун", state)  # провал -> ждущий
    repl_turn("я думаю это очень непросто сказать", state)  # не ответ
    repl_turn("три", state)  # поздно: вопрос умер
    expect("один шанс: пара не записана после длинной реплики",
           state.forgefeed.pairs_of("сколько букв в слове") == [],
           str(state.forgefeed.pairs_of("сколько букв в слове")))


def check_determinism() -> None:
    """Сцена 7: два прогона — один итог дословно."""

    def _run() -> str:
        state = _fresh_state()
        _correct(state, [("сколько букв в слове хун", "три"),
                         ("сколько букв в слове норэ", "четыре"),
                         ("сколько букв в слове дарк", "четыре")])
        return repl_turn("сколько букв в слове вельт", state)

    first = _run()
    second = _run()
    expect("детерминированность: два прогона — один итог",
           first == second and _computed(first),
           first[:80])


def check_ceilings() -> None:
    """Сцена 8: потолок 500 строк методики."""
    root = Path(__file__).resolve().parent.parent
    lines = (root / "agi/core/forge_feed.py").read_text(
        encoding="utf-8").splitlines()
    expect("потолок: forge_feed.py <= 500 строк",
           len(lines) <= 500, "сейчас {}".format(len(lines)))
    own = Path(__file__).resolve().read_text(encoding="utf-8")
    expect("потолок: окно этапа <= 500 строк",
           len(own.splitlines()) <= 500,
           "сейчас {}".format(len(own.splitlines())))


def run_all() -> None:
    """Окно этапа 454: все сцены одним прогоном."""
    check_markers_new()
    check_feed_mounts()
    check_discriminator()
    check_not_fabricated()
    check_split()
    check_store()
    check_one_chance()
    check_determinism()
    check_ceilings()
    print("Окно этапа 454: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
