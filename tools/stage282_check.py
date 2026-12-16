# -*- coding: utf-8 -*-
"""Проверки этапа 282: связь прохода с вопросом (вопросные преемники).

Этап родила живая проба ДО кода (tools/probe282_before.py, заморожена
сессией этапа 281): сводка о мурене поглощалась порождением (порог
взят, 10 из 12), но сводка об осётре — теми же 12 словами шаблона
и предметом на местах повторов — НЕТ (0 дословных из 9 живых встреч).
Проход двойника не развязывал ОДИН И ТОТ ЖЕ шаблон ответа между
предметами: узел pnexts['всё']['знаю'] держит {мурену: 12, осётра: 9}
— встречи главнее, а ПРЕДМЕТ ВОПРОСА голоса не имел вовсе; слова
вопроса не входили в проход НИГДЕ (семя — чистый хвост ответа вида).

Закрыто этапом 282 (0.273.0), шаг 4 столпа «Поглощение порождением»
(уровень 10): НОВЫЙ индекс ВОПРОСНЫХ преемников субстрата (НОВЫЙ
модуль agi/core/embedq.py; запись — ownmodel.done теми же словами
цепи, хранение — поле «tnexts» файла embed.json) — переход «слово
вопроса + предшественник + слово -> следующее слово»: ключ
ЗЕРКАЛИТ окно прохода (вопрос — первый слот: twinwalk спрашивает
ровно этим ключом), потому узел «всё знаю» с муреной и осётром
развеян вопросом БЕЗ очков скрытого слоя. Проход двойника спрашивает
вопросные ПРЕЖДЕ парных (twinwalk._chain_ranked: каскад четырёх
сетей — вопросные, парные, преемники, продолжения); вопрос берётся
из ownmodel.ask_words (хвост вопроса в «отв:»-валюте — слово
прогноза).

Что проверяется:

1. ИНДЕКС ЗАПИСЫВАЕТСЯ: живой оборот пишет пары «вопрос + «всё
   знаю» -> предмет» (встречи честны, ключи зеркалят окно прохода).
2. ПРЕДМЕТ РАЗВЯЗАН ВОПРОСОМ: два предмета — сводка об осётре
   поглощается порождением ЦЕЛИКОМ при живом узле {мурену: 12,
   осётра: 9} (прежде — 0 дословных из 9, проход шёл в мурену).
3. ПАМЯТЬ ПРЕЖДЕГО ПРЕДМЕТА ЦЕЛА: мурена отвечает муреной после
   осётра (вопрос «про мурену» выбирает свою ветвь шаблона).
4. ВОПРОС НЕ ПОРТИТ КРАТКИЕ ВИДЫ: кривая приветствия [0,0,1,2,3,
   4,5,6] цела — вопроса-слова в «отв:»-пространстве нет (привет
   звучал в ответах), спрос молчит, парный каскад прежний.
5. ФОЛБЭК ЧЕСТЕН: вопроса нет (прямой вызов walk без ask) — ранг
   падает к парным преемникам без выдумки; слово вопроса вне
   словаря — индекс молчит.
6. ХРАНЕНИЕ: поле «tnexts» переживает сохранение и чтение; старый
   файл без поля читается пустым индексом (эволюция формата).
7. ДЕТЕРМИНИЗМ: одинаковый опыт — одинаковый индекс и склад.

Запуск: python tools/stage282_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, repl_learn  # noqa: E402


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


def _two_subjects():
    """Живое состояние: мурена выучена и поглощена, осётр выучен."""
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    for _ in range(12):
        repl_learn("что ты знаешь про мурену", state)
    repl_learn("осётр — это рыба", state)
    repl_learn("осётр живёт в реке", state)
    return state


def check_question_index_written() -> None:
    """1: живой оборот пишет пары трёхсловного ключа с вопросом."""
    from agi.core import ownmodel

    state = _summary_state()
    for _ in range(4):
        repl_learn("что ты знаешь про мурену", state)
    mark = ownmodel.OwnModel.MARK
    # Ключ зеркалит окно прохода: «мурену + всё знаю -> мурену».
    row = state.embed._tnexts.get(mark + "мурену", {})
    clash = row.get(mark + "всё", {}).get(mark + "знаю")
    expect("282-индекс: вопросный ключ «всё знаю» записан живым оборотом",
           clash == {mark + "мурену": 4}, str(clash))
    # Слово вопроса пишется ключом с ПЕРВОЙ встречи (этап 284: хвост
    # вопроса пересчитывается ПОСЛЕ учёбы цепи; прежде — со второй).
    ask = state.embed.own.ask_words()
    expect("282-индекс: хвост вопроса живёт в «отв:»-валюте",
           ask == [mark + "мурену"], str(ask))


def check_subject_disambiguated() -> None:
    """2: сводка об осётре поглощается при живом узле мурены."""
    state = _two_subjects()
    reply = ""
    for _ in range(9):
        reply, reason, _ = repl_learn("что ты знаешь про осётра", state)
    row = state.twin.rows().get("сводка") or {}
    expect("282-осётр: дословные растут (порог на 2-й встрече — этап 284)",
           row.get("seqs", 0) >= 6 and state.twin.ready("сводка"),
           str(row))
    # ЭТАП 290 (намеренное обновление контракта, прецедент 263->264;
    # ПОТОЧНОСТЬ ПОГЛОЩЕНИЯ): сводка звучит ЦЕЛИКОМ — с хвостом
    # факта («сказали разговоре: …»), который прежде срезал WORD_CAP.
    expect("282-осётр: ответ звучит порождением с ПРЕДМЕТОМ вопроса",
           reply == "всё, знаю осётра:\nфакты форме слова:\n"
                    "осётра— похоже форму слова осётр, которое знаю:\n"
                    "сказали разговоре: осётр— рыба."
           and reason.startswith("поглощение порождением"),
           "{}/{}".format(reply, reason[:50]))
    from agi.core import ownmodel

    mark = ownmodel.OwnModel.MARK
    clash = state.embed._pnexts.get(mark + "всё", {}).get(mark + "знаю")
    expect("282-осётр: узел-столкновение жив (мурену и осётра вместе)",
           clash is not None and mark + "мурену" in clash
           and mark + "осётра" in clash, str(clash))


def check_first_subject_intact() -> None:
    """3: мурена отвечает муреной после осётра."""
    state = _two_subjects()
    for _ in range(9):
        repl_learn("что ты знаешь про осётра", state)
    reply, reason, _ = repl_learn("что ты знаешь про мурену", state)
    expect("282-мурена: прежний предмет отвечает собой",
           reply == "всё, знаю мурену:\nфакты форме слова:\n"
                    "мурену— похоже форму слова мурена, которое знаю:\n"
                    "сказали разговоре: мурена— рыба."
           and reason.startswith("поглощение порождением"),
           "{}/{}".format(reply, reason[:50]))


def check_greeting_curve_intact() -> None:
    """4: кривая приветствия цела — вопросный этаж кратких видов
    молчит (слова «привет» в «отв:»-пространстве нет со старта)."""
    state = _fresh()
    curve = []
    reply = ""
    for _ in range(8):
        reply, reason, _ = repl_learn("привет", state)
        row = state.twin.rows().get("рефлекс") or {}
        curve.append(row.get("seqs", 0))
    expect("282-приветствие: кривая дословных цела",
           curve == [0, 0, 1, 2, 3, 4, 5, 6], str(curve))
    expect("282-приветствие: 8-я встреча — проход ЦЕЛИКОМ",
           reply == "здравствуй! агни. чем могу помочь?"
           and reason.startswith("поглощение порождением"),
           "{}/{}".format(reply, reason[:40]))


def check_fallback_honest() -> None:
    """5: вопроса нет — парный каскад прежний; слово вне словаря
    молчит."""
    from agi.core import absorbtwin, ownmodel

    state = _fresh()
    own = state.embed.own
    own.done("море берег")
    own.done("море берег")
    # Прямой вызов БЕЗ ask: парный каскад как до этапа 282.
    walked = absorbtwin.walk(state.embed, own.tail_words())
    expect("282-фолбэк: без вопроса — прежний парный проход",
           walked == ["море", "берег"], str(walked))
    # Посаженный вопросный ряд без парной истории: вопросный главнее.
    # Форма: _tnexts[ask][prev][last] -> цель; окно [отв:море,
    # отв:берег]: ask=отв:море, prev=отв:море, last=отв:берег.
    mark = ownmodel.OwnModel.MARK
    state.embed._tnexts[mark + "море"] = {
        mark + "море": {mark + "берег": {mark + "да": 2}}}
    ranked = absorbtwin._chain_ranked(
        state.embed, [mark + "море", mark + "берег"],
        [mark + "море"])
    expect("282-фолбэк: вопросный ряд главнее парного",
           ranked and ranked[0] == mark + "да", str(ranked[:2]))
    # Вопроса нет — тот же ранг парным каскадом.
    ranked_plain = absorbtwin._chain_ranked(
        state.embed, [mark + "море", mark + "берег"])
    expect("282-фолбэк: пустой ask — парный ранг прежний",
           ranked_plain and ranked_plain[0] != mark + "да",
           str(ranked_plain[:2]))


def check_storage_roundtrip() -> None:
    """6: поле «tnexts» переживает сохранение и чтение."""
    import tempfile

    from agi.core import embed as embedmod, ownmodel
    from agi.core.state import AppState

    folder = tempfile.mkdtemp(prefix="agi_stage282_")
    path = Path(folder) / "embed.json"
    first = AppState(ram=True)
    repl_learn("мурена — это рыба", first)
    for _ in range(2):
        repl_learn("что ты знаешь про мурену", first)
    mark = ownmodel.OwnModel.MARK
    row = first.embed._tnexts.get(mark + "мурену", {}).get(
        mark + "всё", {}).get(mark + "знаю")
    # Сохранение ОЗУ-модели в файл вручную (проверка формата, не оборота).
    from agi.core import embedparts
    first.embed._path = path
    embedparts.wire_save(first.embed)
    second = embedmod.Embed(path)
    restored = second._tnexts.get(mark + "мурену", {}).get(
        mark + "всё", {}).get(mark + "знаю")
    expect("282-хранение: вопросные пары переживают запись и чтение",
           row is not None and restored == row,
           "{}/{}".format(row, restored))
    # Старый файл без поля: индекс читается пустым (эволюция формата).
    import json
    data = json.loads(path.read_text(encoding="utf-8"))
    data.pop("tnexts")
    path.write_text(json.dumps(data, ensure_ascii=False),
                    encoding="utf-8")
    third = embedmod.Embed(path)
    expect("282-хранение: старый файл без поля — пустой индекс",
           third._tnexts == {}, str(third._tnexts))


def check_determinism() -> None:
    """7: одинаковый опыт — одинаковый индекс и склад."""
    one = _two_subjects()
    two = _two_subjects()
    for state in (one, two):
        for _ in range(3):
            repl_learn("что ты знаешь про осётра", state)
    expect("282-детерминизм: одинаковый опыт — одинаковый индекс",
           one.embed._tnexts == two.embed._tnexts, "")
    expect("282-детерминизм: одинаковый опыт — одинаковый склад",
           one.twin.rows() == two.twin.rows(),
           "{}/{}".format(one.twin.rows(), two.twin.rows()))


def run_all() -> None:
    """Все проверки этапа 282 (вызывается selfcheck через stages)."""
    check_question_index_written()
    check_subject_disambiguated()
    check_first_subject_intact()
    check_greeting_curve_intact()
    check_fallback_honest()
    check_storage_roundtrip()
    check_determinism()


if __name__ == "__main__":
    run_all()
