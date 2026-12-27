#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 455 (корм кузницы во всю ширину).

КОРНЕВАЯ ЛОГИКА ЭТАПА (шаг 8 фронта живого корма — часть 11
«Глобальных планов»; акты критического анализа сессии 247 —
Наработки/СЕССИЯ_247/РАЗМЫШЛЕНИЯ_АКТ1/2/3.md): петля «опыт ->
рост» этапа 454 была КАПИЛЛЯРОМ — (1) материал — только последнее
слово вопроса: «сколько сумма у 7 и 8» резалось в предмет «сколько
сумма у 7 и» + материал «8», пары многословных вопросов НЕ
накапливались под одним предметом ВООБЩЕ; (2) захват — только
чистый провал: правки догадок и выводов («нет, восемь» после
нейро-догадки, «неправда, две» после вывода) умирали мимо органа
роста; (3) составной вопрос резал «и» ВНУТРИ материала
вопроса-вычисления ДО мышления (правило материала этапа 129
защищало только глагольные просьбы); (4) таблица чисел-слов до
десяти рвала живую правку («тридцать» писалась словом). Замер
ДО кода — tools/probe455_before.py: сцены А/Б/В красные, Г
(честность) зелёная; после лечения — все зелёные.

Лечение (мост 454 растёт вширь, ноль новых механизмов роста):
контейнерный разрез (один источник с дверью применения — synapply.
CONTAINERS/MATERIAL_CAP), teachable = answerkind.no_answer (один
источник правила «не авторитетно»), ворота ответа принимают
правку (зачин «нет»/«неправда» снят, смежные числа-слова сливаются),
составной вопрос не рвёт материал вычисления (_ask_head — та же
голова применения), ночь чистит корм говорящего предмета.

МАРКЕРЫ ОКНА — выдуманные герои (урок 453: маркер обязан быть
уникален; грепом проверены): норв, шорк, зордк, кэмп, мивра, тульб.

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. ГЛАВНОЕ: три многословные правки живым оборотом — монтаж,
   НОВОЕ вычисление («5 и 7» -> 12), корм очищен.
2. РАЗЛИЧИТЕЛЬ на многословном материале: двух пар мало —
   честная просьба продолжения, пары живут.
3. ПРАВКИ ДОГАДОК И ВЫВОДОВ: после нейро-догадки «нет, восемь»,
   после вывода «неправда, две», после знакомых слов «шесть» —
   пары записаны; голое «нет»/«неправда»/«не знаю» — НЕ ответы.
4. РАЗБОР: контейнерный разрез (многословный материал; однословный
   — побитово этап 454; None: короткая, контейнер, две головы,
   без головы, хвост-связка, потолок материала) и ворота ответа
   (правки цифрой, «двадцать три» -> 23, «тридцать» -> 30,
   вопрос/суждение/свои головы — None).
5. СОСТАВНОЙ ВОПРОС: «и» в материале вычисления не делит фразу,
   два вычисления делятся, родной оборот «сколько будет …»
   соединяет уравнения и делится как прежде (граница найдена
   полным ярусом: окна 247/249), просьба этапа 129 и вопросные
   обороты этапа 9 — прежнее поведение.
6. НОЧЬ: молчание многословного корма раскрывается ночной сменой
   (пятишаговая правда), корм говорящего предмета очищен.
7. НЕ ВЫДУМКА: невыучиваемый материал способностью не становится.
8. СКЛАД: правка многословного материала перезаписывает пару.
9. ДЕТЕРМИНИРОВАННОСТЬ: два прогона — один итог дословно.
10. ПОТОЛКИ: модули этапа и окно не перерастают 500 строк.

Запускается:  python tools/selfcheck.py --stages 455
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры окна — выдуманные герои (урок 453; проверка чистоты —
# сцена 0: ни в чужих батареях, ни в коде программы).
MARKERS = ("норв", "шорк", "зордк", "кэмп", "мивра", "тульб")

# Сцена 6: пятишаговая правда (батарея этапа 432 формой живого
# вопроса) — живым бюджетом честно молчит, ночью монтируется.
NIGHT_TEACH = (("сколько шорк у 1 2 3 4", "три"),
               ("сколько шорк у 5 2 7 1", "три"),
               ("сколько шорк у 9 8 6 4", "десять"),
               ("сколько шорк у 10 3 6 2", "пять"),
               ("сколько шорк у 7 4 3 5", "семь"))
NIGHT_SUBJECT = "сколько шорк у"
NIGHT_PROBE = "сколько шорк у 4 8 15"  # свежий вход -> 12


def _fresh_state():
    """Своё ОЗУ-состояние (изоляция проверок, прецедент 448)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _correct(state, pairs):
    """Живой поток правок: вопрос-провал + ответ человека."""
    for question, answer in pairs:
        repl_turn(question, state)
        repl_turn(answer, state)


def _computed(reply: str, expect_number: str) -> bool:
    """Ответ — вычисление программой, не незнание/факт/догадка."""
    return (expect_number in reply.split()
            and "догадка" not in reply.lower())


def check_markers_new() -> None:
    """Сцена 0: стена маркеров (правило 449) — код и батареи чисты."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage455_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def check_feed_mounts() -> None:
    """Сцена 1 (ГЛАВНОЕ): многословные правки рождают способность."""
    state = _fresh_state()
    _correct(state, (("сколько норв у 2 и 3", "пять"),
                     ("сколько норв у 4 и 6", "десять"),
                     ("сколько норв у 10 и 20", "тридцать")))
    probe = repl_turn("сколько норв у 5 и 7", state)
    expect("главное: многословная способность смонтирована из правок",
           "сколько норв у" in state.sandbox.subjects(),
           str(state.sandbox.subjects()))
    expect("главное: новое слово вычислено программой",
           _computed(probe, "12"), probe[:120])
    expect("главное: корм очищен монтажом (говорящий предмет)",
           not state.forgefeed.pairs_of("сколько норв у"),
           str(state.forgefeed.pairs_of("сколько норв у")))


def check_discriminator() -> None:
    """Сцена 2: две правды на многословном материале — пара живёт."""
    state = _fresh_state()
    _correct(state, (("сколько норв у 2 и 3", "пять"),
                     ("сколько норв у 4 и 6", "десять")))
    expect("различитель: двух пар мало — способности нет",
           "сколько норв у" not in state.sandbox.subjects(),
           str(state.sandbox.subjects()))
    pairs = state.forgefeed.pairs_of("сколько норв у")
    expect("различитель: многословные пары живут (спор просит "
           "продолжения)", pairs == [("2 и 3", "5"), ("4 и 6", "10")],
           str(pairs))


def check_corrections() -> None:
    """Сцена 3: правки догадок и выводов пишутся в корм (механизм)."""
    from agi.core import forge_feed

    guess_state = _fresh_state()
    forge_feed.note_failure("сколько зордк у 5",
                            "нейро-генерация: продолжение из опыта",
                            guess_state)
    forge_feed.pair("нет, восемь", guess_state)
    expect("правки: «нет, восемь» после догадки — пара",
           guess_state.forgefeed.pairs_of("сколько зордк у")
           == [("5", "8")],
           str(guess_state.forgefeed.pairs_of("сколько зордк у")))
    derived_state = _fresh_state()
    forge_feed.note_failure("сколько кэмп у тульб",
                            "мой вывод по аналогии: сосед по классу",
                            derived_state)
    forge_feed.pair("неправда, две", derived_state)
    expect("правки: «неправда, две» после вывода — пара",
           derived_state.forgefeed.pairs_of("сколько кэмп у")
           == [("тульб", "2")],
           str(derived_state.forgefeed.pairs_of("сколько кэмп у")))
    known_state = _fresh_state()
    forge_feed.note_failure("сколько кэмп у 5",
                            "знакомые слова: помню слово про это",
                            known_state)
    forge_feed.pair("шесть", known_state)
    expect("правки: ответ после знакомых слов — пара",
           known_state.forgefeed.pairs_of("сколько кэмп у")
           == [("5", "6")],
           str(known_state.forgefeed.pairs_of("сколько кэмп у")))
    # Правка без значения — НЕ ответ: пара не пишется, контур
    # «неправда» (этап 50) работает своим путём.
    for phrase in ("нет", "неправда", "не знаю"):
        bare_state = _fresh_state()
        forge_feed.note_failure("сколько зордк у 7",
                                "нейро-генерация: продолжение", bare_state)
        forge_feed.pair(phrase, bare_state)
        expect("правки: голое {!r} — пара НЕ пишется".format(phrase),
               bare_state.forgefeed.pairs_of("сколько зордк у") == [],
               str(bare_state.forgefeed.pairs_of("сколько зордк у")))


def check_split() -> None:
    """Сцена 4: контейнерный разрез и ворота ответа."""
    from agi.core import forge_feed

    expect("разбор: многословный материал — контейнерный разрез",
           forge_feed.split_question("сколько сумма у 7 и 8")
           == ("сколько сумма у", "7 и 8"),
           str(forge_feed.split_question("сколько сумма у 7 и 8")))
    expect("разбор: однословный материал — побитово этап 454",
           forge_feed.split_question("сколько букв в слове стол")
           == ("сколько букв в слове", "стол"))
    expect("разбор: короткая фраза — None",
           forge_feed.split_question("сколько букв") is None)
    expect("разбор: материал-контейнер — None",
           forge_feed.split_question("сколько букв в слове") is None)
    expect("разбор: две головы — None",
           forge_feed.split_question("сколько покажи стол") is None)
    expect("разбор: без головы применения — None",
           forge_feed.split_question("буквы в слове стол") is None)
    expect("разбор: хвост-связка — None",
           forge_feed.split_question("сколько сумма у 7 и") is None)
    expect("разбор: материал длиннее MATERIAL_CAP — None",
           forge_feed.split_question("сколько сумма у 1 2 3 4 5") is None)
    expect("ответ: правка «нет, три» — цифрой",
           forge_feed.answer_of("нет, три") == "3")
    expect("ответ: правка «неправда, две» — цифрой",
           forge_feed.answer_of("неправда, две") == "2")
    expect("ответ: «двадцать три» — смежные числа слиты",
           forge_feed.answer_of("двадцать три") == "23")
    expect("ответ: «тридцать» — 30 (таблица расширена)",
           forge_feed.answer_of("тридцать") == "30")
    expect("ответ: число-слово — цифрой",
           forge_feed.answer_of("три") == "3")
    expect("ответ: два слова — собой",
           forge_feed.answer_of("мама папа") == "мама папа")
    expect("ответ: вопрос — None", forge_feed.answer_of("три?") is None)
    expect("ответ: слово-суждение — None",
           forge_feed.answer_of("да") is None)
    expect("ответ: своя голова — None",
           forge_feed.answer_of("сколько стол") is None)
    expect("незнание: вывод по аналогии — учимо правкой (мост 455)",
           forge_feed.teachable("мой вывод по аналогии: кот"))
    expect("незнание: авторитетный факт — не учимо",
           not forge_feed.teachable("факт из памяти: кот"))


def check_composite() -> None:
    """Сцена 5: составной вопрос не рвёт материал вычисления."""
    from agi.core import composite

    expect("составной: «и» в материале вычисления — НЕ делится",
           composite.split("сколько сумма у 7 и 8")
           == ["сколько сумма у 7 и 8"],
           str(composite.split("сколько сумма у 7 и 8")))
    expect("составной: два вычисления — делятся",
           len(composite.split("сколько сумма у 2 3 и сколько сумма у 4 5"))
           == 2)
    # ГРАНИЦА (регрессия, найденная полным ярусом и вылеченная
    # исключением numbers.QUESTION): родной оборот вычисления
    # «сколько будет …» соединяет УРАВНЕНИЯ, а не операнды —
    # «сколько будет 2+2 и 3+3» делится на части как прежде
    # (прецедент этапа 249), защитой материала не пользуется.
    expect("составной: родное вычисление «сколько будет» — делится",
           len(composite.split("сколько будет 2+2 и 3+3")) == 2)
    expect("составной: просьба с материалом — прежнее (этап 129)",
           composite.split("посчитай буквы в слове кот и пёс")
           == ["посчитай буквы в слове кот и пёс"])
    expect("составной: два вопросных оборота — прежнее (этап 9)",
           len(composite.split("что такое москва и что такое париж")) == 2)


def check_night() -> None:
    """Сцена 6: молчание корма раскрывается ночной сменой."""
    state = _fresh_state()
    _correct(state, NIGHT_TEACH)
    live = repl_turn(NIGHT_PROBE, state)
    expect("ночь: живой бюджет честно молчит (глубина правды 5)",
           not _computed(live, "12"), live[:120])
    from agi.core import forge_night

    forge_night.practice(state)
    probe = repl_turn(NIGHT_PROBE, state)
    expect("ночь: молчание многословного корма раскрыто сменой",
           "сколько шорк у" in state.sandbox.subjects()
           and _computed(probe, "12"), probe[:120])
    expect("ночь: корм говорящего предмета очищен сменой",
           not state.forgefeed.pairs_of(NIGHT_SUBJECT),
           str(state.forgefeed.pairs_of(NIGHT_SUBJECT)))


def check_not_fabricated() -> None:
    """Сцена 7: невыучиваемый материал — честность, не выдумка."""
    state = _fresh_state()
    _correct(state, (("сколько мивра у тульб", "три"),
                     ("сколько мивра у норв", "семь")))
    probe = repl_turn("сколько мивра у шорк", state)
    expect("не выдумка: способности нет",
           "сколько мивра у" not in state.sandbox.subjects(),
           str(state.sandbox.subjects()))
    expect("не выдумка: вопрос честно не отвечает",
           not _computed(probe, "0"), probe[:120])


def check_store() -> None:
    """Сцена 8: правка многословного материала перезаписывает пару."""
    from agi.core import forge_feed

    store = forge_feed.ForgeFeed()
    store.note_pair("сколько норв у", "2 и 3", "5")
    store.note_pair("сколько норв у", "2 и 3", "6")  # правка главнее
    expect("склад: правка многословного материала перезаписывает",
           store.pairs_of("сколько норв у") == [("2 и 3", "6")],
           str(store.pairs_of("сколько норв у")))
    store.note_pair("сколько норв у", "4 и 6", "10")
    expect("склад: разные материалы живут рядом",
           store.pairs_of("сколько норв у") == [("2 и 3", "6"),
                                                ("4 и 6", "10")],
           str(store.pairs_of("сколько норв у")))


def check_determinism() -> None:
    """Сцена 9: два прогона — один итог дословно."""

    def _run() -> str:
        state = _fresh_state()
        _correct(state, (("сколько норв у 2 и 3", "пять"),
                         ("сколько норв у 4 и 6", "десять"),
                         ("сколько норв у 10 и 20", "тридцать")))
        return repl_turn("сколько норв у 5 и 7", state)

    first = _run()
    second = _run()
    expect("детерминированность: два прогона — один итог",
           first == second and _computed(first, "12"), first[:80])


def check_ceilings() -> None:
    """Сцена 10: потолок 500 строк методики."""
    root = Path(__file__).resolve().parent.parent
    for name in ("agi/core/forge_feed.py", "agi/core/composite.py",
                 "agi/core/forge_consts.py"):
        lines = (root / name).read_text(encoding="utf-8").splitlines()
        expect("потолок: {} <= 500 строк".format(name),
               len(lines) <= 500, "сейчас {}".format(len(lines)))
    own = Path(__file__).resolve().read_text(encoding="utf-8")
    expect("потолок: окно этапа <= 500 строк",
           len(own.splitlines()) <= 500,
           "сейчас {}".format(len(own.splitlines())))


def run_all() -> None:
    """Окно этапа 455: все сцены одним прогоном."""
    check_markers_new()
    check_feed_mounts()
    check_discriminator()
    check_corrections()
    check_split()
    check_composite()
    check_night()
    check_not_fabricated()
    check_store()
    check_determinism()
    check_ceilings()
    print("Окно этапа 455: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
