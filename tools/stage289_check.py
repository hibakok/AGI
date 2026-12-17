# -*- coding: utf-8 -*-
"""Проверки этапа 289: голос ветви — пунктуация поглощённого ответа.

Шаг 4 столпа «Поглощение без заминок» (уровень 10 «Глобальных
планов»): поглощённый ответ обязан звучать ВЕТВЬЮ — знаками
и строками её последнего ответа, не сухими словами. Живая проба
ДО кода — tools/probe289_before.py (заморожена той же сессией):
поглощённое приветствие звучало «здравствуй агни чем могу помочь»
(знаки ветви «!», «—», «.» — потеряны), перезапуск сухость
переживал.

ЭТАП 297 (намеренное обновление контракта, прецедент 263->264):
склад хранит голоса КОПИЛКОЙ ПО ПРЕДМЕТАМ (ключ «вид :: корень
вопроса» — tools/probe297_before.py, сцена Е) — прямые вызовы
note_voice несут предмет вторым аргументом (пустой — прежний
ключ вида), голос вида читается прежним поведением (предмет
по умолчанию пуст).

Закрыто этапом 289 (0.280.0) НОВОЙ семьёй ГОЛОС ВЕТВИ:

- НОВЫЙ модуль agi/core/twinvoice.py — карточка звучания ответа
  ветви: знаки по позициям смысловых слов (С ФОРМОЙ слова — знак
  вешается только на слово той же формы: покорневое поглощение
  этапа 286 воспроизводит предмет любой формой, знак чужой формы
  был бы навешиванием) + разрезы строк;
- склад (twinstorage) хранит ГОЛОСА ПО ВИДАМ (поле «voices» файла
  twin.json; старый файл без поля читается пустыми голосами —
  эволюция формата, не слом);
- absorbtwin.note_voice — карточку пишет ТОЛЬКО ветвь (живой
  оборот до замены поглощением: эхо не источник происхождения,
  анти-самоэхо этапа 200 жив);
- taken/routed_taken применяют голос к проходу ПОЗИЦИЯМИ
  (twinvoice.apply): поглощённый ответ несёт знаки и строки
  последнего ответа ветви того же вида.

Что проверяется:

1. КАРТОЧКА ЗНАКОВ: hear слышит знаки по позициям («Здравствуй!»
   -> позиция 0 «!»), тире между словами — после-знак предыдущего,
   знак-скобка шапки — последним знаком чанка (двоеточие, не скобка).
2. ПРИМЕНЕНИЕ: apply возвращает текст со знаками и строками
   карточки; короткий проход срезает поздние позиции (навешивания
   нет); пустая карточка — прежний сухой ответ.
3. ФОРМА-ЧЕСТНОСТЬ: знак «мурене» НЕ вешается на слово «мурену»
   (форма хранится со знаком), разрезы живут при смене формы.
4. ЖИВОЙ ГОЛОС: 8 «привет» — 8-я встреча звучит «здравствуй!
   агни. чем могу помочь?» (знаки ветви, не сухие слова).
5. АНТИ-САМОЭХО: карточку пишет ВЕТВЬ — поглощённый ответ не
   источник: после поглощения карточка не меняется от эха.
6. ГОЛОС ПЕРЕЗАПУСКА: карточка переживает рестарт файлом склада
   («voices» twin.json), первое «привет» новой сессии звучит
   со знаками.
7. ХРАНЕНИЕ ЧЕСТНО: старый файл без «voices» — пустые голоса;
   битая карточка — пустой голос (выдумки нет).
8. СКЛАД ЗНАЕТ ВИДЫ: голос «команды» жив отдельно от «рефлекса»
   (многострочный список против однострочного приветствия).
9. СУХАЯ ВЕТВЬ: ветвь без знаков — голос молчит, поглощённый
   ответ прежний (чистые слова, выдумки нет).

Запуск: python tools/stage289_check.py (или из selfcheck).
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, repl_learn, repl_turn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def check_hear_signs() -> None:
    """1: карточка слышит знаки по позициям и разрезы строк."""
    from agi.core import twinvoice

    reply = "Здравствуй! Я — Агни. Чем могу помочь?"
    words = ["здравствуй", "агни", "чем", "могу", "помочь"]
    card = twinvoice.hear(reply, words)
    expect("289-карточка: знаки приветствия по позициям",
           card["signs"] == {"0": {"sign": "!", "word": "здравствуй"},
                             "1": {"sign": ".", "word": "агни"},
                             "4": {"sign": "?", "word": "помочь"}},
           str(card))
    expect("289-карточка: одна строка — разрезов нет",
           card["breaks"] == [], str(card))
    multi = "Что я уже умею (93):\n— вести диалог"
    words2 = ["уже", "умею", "93", "вести", "диалог"]
    card2 = twinvoice.hear(multi, words2)
    expect("289-карточка: двоеточие шапки — последний знак чанка",
           card2["signs"].get("2") == {"sign": ":", "word": "93"},
           str(card2))
    expect("289-карточка: разрез строки после шапки",
           card2["breaks"] == [3], str(card2))
    expect("289-карточка: тире начала строки — НЕ после-знак",
           "3" not in card2["signs"] or
           card2["signs"]["3"] != {"sign": "—", "word": "вести"},
           str(card2))


def check_apply_shapes() -> None:
    """2: применение — знаки и строки карточки на словах прохода."""
    from agi.core import twinvoice

    card = {"signs": {"0": {"sign": "!", "word": "здравствуй"},
                      "1": {"sign": ".", "word": "агни"},
                      "4": {"sign": "?", "word": "помочь"}},
            "breaks": []}
    expect("289-применение: поглощённый ответ несёт знаки ветви",
           twinvoice.apply(card, ["здравствуй", "агни", "чем",
                                  "могу", "помочь"])
           == "здравствуй! агни. чем могу помочь?",
           repr(twinvoice.apply(card, ["здравствуй", "агни", "чем",
                                       "могу", "помочь"])))
    # Короткий проход: поздние позиции срезаны, навешивания нет.
    expect("289-применение: короткий проход — поздние знаки срезаны",
           twinvoice.apply(card, ["здравствуй", "агни"])
           == "здравствуй! агни.",
           repr(twinvoice.apply(card, ["здравствуй", "агни"])))
    # Пустая карточка — прежний сухой ответ.
    empty = {"signs": {}, "breaks": []}
    expect("289-применение: пустая карточка — сухой ответ",
           twinvoice.apply(empty, ["здравствуй", "агни"])
           == "здравствуй агни",
           repr(twinvoice.apply(empty, ["здравствуй", "агни"])))


def check_form_honesty() -> None:
    """3: знак чужого КОРНЯ не вешается — покорневая честность (296)."""
    from agi.core import twinvoice

    # ЭТАП 296 (ЗНАК ПО КОРНЮ, намеренное обновление контракта
    # этапа 289, прецедент 263->264): язык сверки знака совпал
    # с языком сверки прохода (морфология поглощения этапа 286):
    # знак «мурену» карточки звучит и на «мурене» прохода — одна
    # корзина корня. ЧУЖОЙ корень по-прежнему молчит.
    card = {"signs": {"2": {"sign": ":", "word": "мурену"}},
            "breaks": [3]}
    walked = ["всё", "знаю", "мурене", "факты"]
    text = twinvoice.apply(card, walked)
    expect("289-форма: знак той же корзины корня звучит (296)",
           text == "всё знаю мурене:\nфакты", repr(text))
    same = twinvoice.apply(card, ["всё", "знаю", "мурену", "факты"])
    expect("289-форма: своя форма несёт знак",
           same == "всё знаю мурену:\nфакты", repr(same))
    # Чужой корень — молчание (навешивания нет)
    foreign = {"signs": {"2": {"sign": ":", "word": "осётра"}},
               "breaks": [3]}
    out = twinvoice.apply(foreign, ["всё", "знаю", "мурене", "факты"])
    expect("289-форма: чужой корень знака не несёт",
           out == "всё знаю мурене\nфакты", repr(out))


def check_live_voice() -> None:
    """4: живой оборот — поглощённое приветствие со знаками ветви."""
    state = _fresh()
    for _ in range(7):
        repl_turn("привет", state)
    reply = repl_turn("привет", state)
    expect("289-живой: 8-я встреча — поглощение СО ЗНАКАМИ",
           reply == "здравствуй! агни. чем могу помочь?",
           repr(reply))
    state2 = _fresh()
    for _ in range(8):
        repl_turn("что ты умеешь", state2)
    # Команда умений — честная граница WORD_CAP (95 строк > 12 слов):
    # ворота этапа 279 держат работу за ветвью, голос лишь пишет
    # карточку для будущих шагов (когда потолок подрастёт).
    # ЭТАП 291 (намеренное обновление контракта, прецедент 263->264;
    # ВИД ПО КОМАНДЕ): голос читается ГРАНУЛЯРНЫМ видом —
    # «команда «умеешь»» (каноническое имя реестра).
    from agi.core import twinvoice

    voice = state2.twin.voice("команда «умеешь»")
    expect("289-живой: голос команды жив (шапка и строки)",
           twinvoice.carries_signs(voice)
           and voice["breaks"], str(voice)[:80])


def check_voice_from_branch_only() -> None:
    """5: анти-самоэхо — карточку пишет ВЕТВЬ, не поглощённый ответ."""
    state = _fresh()
    for _ in range(8):
        repl_turn("привет", state)
    before = state.twin.voice("рефлекс")
    for _ in range(3):
        repl_turn("привет", state)  # поглощённые встречи
    after = state.twin.voice("рефлекс")
    expect("289-анти-самоэхо: поглощённые ответы карточку НЕ пишут",
           before == after, "{}/{}".format(str(before)[:50],
                                           str(after)[:50]))


def check_voice_survives_restart() -> None:
    """6: голос переживает перезапуск файлом склада."""
    folder = tempfile.mkdtemp(prefix="agi_stage289_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        from agi.core.state import AppState

        first = AppState()
        for _ in range(8):
            repl_learn("привет", first)
        first.embed.flush()
        voice = first.twin.voice("рефлекс")
        second = AppState()
        expect("289-перезапуск: голос прочитан из файла",
               second.twin.voice("рефлекс") == voice,
               "{}/{}".format(str(second.twin.voice("рефлекс"))[:60],
                              str(voice)[:60]))
        reply, reason, _ = repl_learn("привет", second)
        expect("289-перезапуск: первое приветствие — со знаками",
               reply == "здравствуй! агни. чем могу помочь?"
               and reason.startswith("поглощение порождением"),
               "{}/{}".format(repr(reply)[:40], reason[:40]))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_storage_honest() -> None:
    """7: старый файл без голосов — пустые; битая карточка — пустая."""
    from agi.core import absorbtwin, twinvoice

    import json

    with tempfile.TemporaryDirectory() as room:
        path = Path(room) / "twin.json"
        # Старый формат (этапов 275–278): голосов нет.
        path.write_text(json.dumps(
            {"kinds": {"рефлекс": {"seqs": 6, "totals": 8}}},
            ensure_ascii=False), encoding="utf-8")
        old = absorbtwin.TwinStore(path=path)
        expect("289-хранение: старый файл — голос пуст",
               old.voice("рефлекс") == {"signs": {}, "breaks": []},
               str(old.voice("рефлекс")))
        # Новый формат: голос пишется и читается.
        old.note_voice("рефлекс", "", twinvoice.hear(
            "Здравствуй! Я — Агни.", ["здравствуй", "агни"]))
        reread = absorbtwin.TwinStore(path=path)
        expect("289-хранение: голос переживает перезапуск файла",
               reread.voice("рефлекс") == old.voice("рефлекс"),
               "{}/{}".format(str(reread.voice("рефлекс"))[:60],
                              str(old.voice("рефлекс"))[:60]))
        # Битая карточка — пустой голос (выдумки нет).
        path.write_text(json.dumps(
            {"kinds": {}, "voices": {"рефлекс": {"signs": "мусор",
                                                "breaks": "мусор"}}},
            ensure_ascii=False), encoding="utf-8")
        broken = absorbtwin.TwinStore(path=path)
        expect("289-хранение: битая карточка — пустой голос",
               broken.voice("рефлекс") == {"signs": {}, "breaks": []},
               str(broken.voice("рефлекс")))


def check_kinds_separate() -> None:
    """8: голоса видов живут раздельно (рефлекс против команды)."""
    from agi.core import absorbtwin, twinvoice

    with tempfile.TemporaryDirectory() as room:
        store = absorbtwin.TwinStore(path=Path(room) / "twin.json")
        store.note_voice("рефлекс", "", twinvoice.hear(
            "Здравствуй! Агни.", ["здравствуй", "агни"]))
        store.note_voice("команда", "", twinvoice.hear(
            "Что умею (2):\n— считать\n— писать",
            ["умею", "2", "считать", "писать"]))
        expect("289-виды: голоса раздельны (уточка не смешана)",
               store.voice("рефлекс") != store.voice("команда")
               and "breaks" in store.voice("команда")
               and store.voice("команда")["breaks"]
               and not store.voice("рефлекс")["breaks"],
               "{}/{}".format(str(store.voice("рефлекс"))[:40],
                              str(store.voice("команда"))[:40]))
        expect("289-виды: пустая карточка затирает голос честно",
               (store.note_voice("рефлекс", "", {"signs": {}, "breaks": []}),
                store.voice("рефлекс") == {"signs": {}, "breaks": []})[1],
               str(store.voice("рефлекс")))


def check_dry_branch() -> None:
    """9: ветвь без знаков — голос молчит, ответ прежний сухой."""
    from agi.core import twinvoice

    card = twinvoice.hear("привет агни", ["привет", "агни"])
    expect("289-сухая ветвь: карточка молчит",
           not twinvoice.carries_signs(card), str(card))
    expect("289-сухая ветвь: поглощённый ответ — чистые слова",
           twinvoice.apply(card, ["привет", "агни"]) == "привет агни",
           repr(twinvoice.apply(card, ["привет", "агни"])))


def run_all() -> None:
    """Все проверки этапа 289 (порядок — как в докстринге)."""
    check_hear_signs()
    check_apply_shapes()
    check_form_honesty()
    check_live_voice()
    check_voice_from_branch_only()
    check_voice_survives_restart()
    check_storage_honest()
    check_kinds_separate()
    check_dry_branch()


if __name__ == "__main__":
    run_all()
