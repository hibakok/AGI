# -*- coding: utf-8 -*-
"""Проверки этапа 281: развязка повторов парными преемниками.

Этап родила живая проба ДО кода (tools/probe281_before.py, заморожена
сессией этапа 280): полнота порождения (этап 280) работала — проход
сходился к правильным первым шести словам сводки, — но РАСХОДИЛСЯ
на повторах: у повторённого слова ДВЕ ветви продолжения с почти
равными встречами («слова»: мурена 10 против мурену 9), встречи
ГЛАВНЕЕ очков скрытого слоя (дизайн этапа 276), ранг ДВУХ окон
повтора был одинаков, порядок кандидатов колебался между встречами
(осцилляция скрытого слоя). Дословных было 0 из 20 — сводка с
повторами была невоспроизводима В ПРИНЦИПЕ.

Закрыто этапом 281 (0.272.0), шаг 4 столпа «Поглощение порождением»
(уровень 10): НОВЫЙ индекс ПАРНЫХ преемников субстрата (НОВЫЙ модуль
agi/core/embedpair.py; запись — тем же шагом двигателя, что продолжения
и преемники; хранение — поле «pnexts» файла embed.json) — переход
«предшественник + слово -> следующее слово»: предшественники
повторов РАЗНЫЕ («форме слова» -> мурену против «форму слова» ->
мурена), двухсловный ключ различает ветви БЕЗ очков скрытого слоя.
Проход двойника спрашивает парные ПРЕЖДЕ одиночных (twinwalk.
_chain_ranked: каскад трёх сетей — парные, преемники, продолжения;
окно из одного слова честно падает к одиночным).

Что проверяется:

1. ИНДЕКС ЗАПИСЫВАЕТСЯ: живой оборот пишет пары «предшественник +
   слово -> следующее» (встречи честны, тавтологию движок не учит).
2. КЛЮЧ РАЗЛИЧАЕТ ПОВТОРЫ: два окна одного повторённого слова
   («всё знаю» и «форме слова») дают РАЗНЫЕ ряды — развязка без
   очков скрытого слоя.
3. ОСЦИЛЛЯЦИЯ УМЕРЛА: порядок кандидатов стабилен между встречами.
4. СВОДКА ПОГЛОЩАЕТСЯ: дословные длинного ответа растут (порог
   готовности вида «сводка» достигнут) — работа длинных ответов
   ВПЕРВЫЕ отдана порождению ЦЕЛИКОМ (12 слов прохода).
5. ПЕРВЫЙ ЭТАЖ КАСКАДА НЕ МЕНЯЕТ ГРЕТИНГ: кривая приветствия
   [0,0,1,2,3,4,5,6] цела — окно хвоста кончается знаком конца,
   пары знака живут в парном индексе, поведение кратких видов
   прежнее.
6. ФОЛБЭК ЧЕСТЕН: пара не встречалась (окно из одного слова,
   свежая модель) — ранг падает к одиночным преемникам без выдумки.
7. ХРАНЕНИЕ: поле «pnexts» переживает сохранение и чтение; старый
   файл без поля читается пустым индексом (эволюция формата).
8. ДЕТЕРМИНИЗМ: одинаковый опыт — одинаковый индекс и склад.

Запуск: python tools/stage281_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _summary_state():
    """Живое состояние с двумя уроками о мурене."""
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    return state


def check_pair_index_written() -> None:
    """1: живой оборот пишет пары двухсловного ключа."""
    from agi.core import ownmodel

    state = _summary_state()
    for _ in range(3):
        repl_learn("что ты знаешь про мурену", state)
    mark = ownmodel.OwnModel.MARK
    # Окно «форме слова» повторного места ответа: цель — «мурену».
    row = state.embed._pnexts.get(mark + "форме", {}).get(mark + "слова")
    expect("281-индекс: пара «форме слова» записана живым оборотом",
           row == {mark + "мурену": 3}, str(row))
    # Семя ответа парой тоже: «конец -> всё -> знаю» — переход
    # «конец -> первое слово» живёт в ОБОИХ индексах (живой оборот
    # третьей встречи: 2 записи — первая шла от пустого хвоста).
    end = ownmodel.OwnModel.end_mark("сводка")
    seed = state.embed._pnexts.get(end, {}).get(mark + "всё")
    expect("281-индекс: семя «конец -> всё» живёт парным ключом",
           seed is not None and seed.get(mark + "знаю") == 2,
           str(seed))


def check_key_disambiguates() -> None:
    """2: два окна повтора дают РАЗНЫЕ ряды — развязка без очков."""
    from agi.core import absorbtwin, ownmodel

    state = _summary_state()
    for _ in range(9):
        repl_learn("что ты знаешь про мурену", state)
    mark = ownmodel.OwnModel.MARK
    first = absorbtwin._chain_ranked(
        state.embed, [mark + word for word in ["всё", "знаю", "мурену"]])
    second = absorbtwin._chain_ranked(
        state.embed, [mark + word for word in
                      ["форме", "слова", "мурену"]])
    expect("281-развязка: окна повтора различаются рядом",
           first[:1] != second[:1],
           "{}/{}".format(first[:2], second[:2]))
    expect("281-развязка: «всё знаю» ведёт фактами",
           "факты" in first[0], str(first[:2]))
    expect("281-развязка: «форме слова» ведёт похоже",
           "похоже" in second[0], str(second[:2]))


def check_oscillation_dead() -> None:
    """3: порядок кандидатов стабилен между встречами."""
    from agi.core import absorbtwin, ownmodel

    state = _summary_state()
    seen = []
    for meeting in range(1, 21):
        repl_learn("что ты знаешь про мурену", state)
        rank = absorbtwin._chain_ranked(
            state.embed,
            [ownmodel.OwnModel.MARK + word
             for word in ["всё", "знаю", "мурену"]])
        if rank:
            seen.append(rank[0])
    expect("281-осцилляция: порядок стабилен (один кандидат первым)",
           len(set(seen)) == 1, str(set(seen)))


def check_summary_absorbed() -> None:
    """4: сводка — дословные растут, работа отдаётся порождением."""
    state = _summary_state()
    reply = ""
    for _ in range(9):
        reply, reason, _ = repl_learn("что ты знаешь про мурену", state)
    expect("281-сводка: вид готов — порог достигнут",
           state.twin.ready("сводка"), str(state.twin.rows().get("сводка")))
    # ЭТАП 290 (намеренное обновление контракта, прецедент 263->264;
    # ПОТОЧНОСТЬ ПОГЛОЩЕНИЯ): сводка звучит порождением ЦЕЛИКОМ —
    # теперь с ФАКТОМ («сказали разговоре: мурена— рыба»): прежний
    # текст обрывался 12 словами (потолок WORD_CAP резал и валюту,
    # и цепь — живая проба tools/probe290_before.py), хвост факта
    # не звучал вовсе.
    expect("281-сводка: ответ звучит порождением ЦЕЛИКОМ",
           reply == "всё, знаю мурену:\nфакты форме слова:\n"
                    "мурену— похоже форму слова мурена, которое знаю:\n"
                    "сказали разговоре: мурена— рыба."
           and reason.startswith("поглощение порождением"),
           "{}/{}".format(reply, reason[:50]))


def check_greeting_curve_intact() -> None:
    """5: кривая приветствия цела — парный этаж кратких видов прежний."""
    state = _fresh()
    curve = []
    reply = ""
    for _ in range(8):
        reply, reason, _ = repl_learn("привет", state)
        row = state.twin.rows().get("рефлекс") or {}
        curve.append(row.get("seqs", 0))
    expect("281-приветствие: кривая дословных цела",
           curve == [0, 0, 1, 2, 3, 4, 5, 6], str(curve))
    expect("281-приветствие: 8-я встреча — проход ЦЕЛИКОМ",
           reply == "здравствуй! агни. чем могу помочь?"
           and reason.startswith("поглощение порождением"),
           "{}/{}".format(reply, reason[:40]))


def check_fallback_honest() -> None:
    """6: пара не встречалась — ранг падает к одиночным преемникам."""
    from agi.core import absorbtwin, ownmodel

    state = _fresh()
    own = state.embed.own
    own.done("море берег")
    own.done("море берег")
    # Окно из ОДНОГО слова: парного ключа нет — одиночные преемники.
    walked = absorbtwin.walk(state.embed, own.tail_words())
    expect("281-фолбэк: окно одного слова — одиночные преемники",
           walked == ["море", "берег"], str(walked))
    # Посаженный парный ряд без истории одиночных: парный главнее.
    mark = ownmodel.OwnModel.MARK
    state.embed._pnexts[mark + "море"] = {
        mark + "берег": {mark + "да": 2}}
    ranked = absorbtwin._chain_ranked(
        state.embed, [mark + "море", mark + "берег"])
    expect("281-фолбэк: парный ряд главнее одиночного",
           ranked and ranked[0] == mark + "да", str(ranked[:2]))


def check_storage_roundtrip() -> None:
    """7: поле «pnexts» переживает сохранение и чтение."""
    import tempfile

    from agi.core import embed as embedmod, ownmodel
    from agi.core.state import AppState

    folder = tempfile.mkdtemp(prefix="agi_stage281_")
    path = Path(folder) / "embed.json"
    first = AppState(ram=True)
    repl_learn("мурена — это рыба", first)
    repl_learn("что ты знаешь про мурену", first)
    mark = ownmodel.OwnModel.MARK
    row = first.embed._pnexts.get(mark + "всё", {}).get(mark + "знаю")
    # Сохранение ОЗУ-модели в файл вручную (проверка формата, не оборота).
    from agi.core import embedparts
    first.embed._path = path
    embedparts.wire_save(first.embed)
    second = embedmod.Embed(path)
    restored = second._pnexts.get(mark + "всё", {}).get(mark + "знаю")
    expect("281-хранение: пары переживают запись и чтение",
           row and restored == row,
           "{}/{}".format(row, restored))
    # Старый файл без поля: индекс читается пустым (эволюция формата).
    import json
    data = json.loads(path.read_text(encoding="utf-8"))
    data.pop("pnexts")
    path.write_text(json.dumps(data, ensure_ascii=False),
                    encoding="utf-8")
    third = embedmod.Embed(path)
    expect("281-хранение: старый файл без поля — пустой индекс",
           third._pnexts == {}, str(third._pnexts))


def check_determinism() -> None:
    """8: одинаковый опыт — одинаковый индекс и склад."""
    one = _summary_state()
    two = _summary_state()
    for state in (one, two):
        for _ in range(3):
            repl_learn("что ты знаешь про мурену", state)
    expect("281-детерминизм: одинаковый опыт — одинаковый индекс",
           one.embed._pnexts == two.embed._pnexts, "")
    expect("281-детерминизм: одинаковый опыт — одинаковый склад",
           one.twin.rows() == two.twin.rows(),
           "{}/{}".format(one.twin.rows(), two.twin.rows()))


def run_all() -> None:
    """Все проверки этапа 281 (вызывается selfcheck через stages)."""
    check_pair_index_written()
    check_key_disambiguates()
    check_oscillation_dead()
    check_summary_absorbed()
    check_greeting_curve_intact()
    check_fallback_honest()
    check_storage_roundtrip()
    check_determinism()


if __name__ == "__main__":
    run_all()
