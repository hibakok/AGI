#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 470 — САМ-СЕЯТЕЛЬ: контроль лечения и прежних форм.

Этап 470 (фронт «единая петля роста», шаг 7 части 15 — первый
кирпень R20 «кандидат-правка исходников»; замер раны ДО кода —
tools/probe470_before.py: 3/3 сцены КРАСНЫЕ живым оборотом на
git-stash прогоне, разведки — explore470_wounds/explore470b_
sowlive). Окно гоняется ПУЛОМ процессов вместе с экспрессом
(selfcheck --stages 470):

1. СЦЕНЫ ЛЕЧЕНИЯ (полный живой контур, валюта expect):
   - ночь сама пишет исходник примитива из «deep»-молчания и
     сажает его в словарь (грамматика тел: разборщик × предикат
     × свёртка × константа материала);
   - ночь-2 находит правду новым примитивом и монтирует
     способность (отпечаток вырос — молчание проснулось);
   - свежая батарея отвечает применением («уже есть»);
   - четыре семейства честно различны: равные-слова (константа-
     строка, позиция), начинающиеся (список), равные-слова (счёт),
     равные-символы (ord-константа).
2. ГЕЙТЫ ЧЕСТНОСТИ САМ-СЕЯТЕЛЯ (юниты):
   - спор правд (двое выживших расходятся на пробах) — посадки
     нет, «пара» принадлежит человеку;
   - свежая пара (кандидат сходит на обучении, но не на свежем
     примере) — выживших нет, посадки нет;
   - не-дубль: кандидат, чьё поведение на пробах совпадает
     с примитивом живого языка (сколько_раз), — не работа;
   - детерминизм: одно молчание — одно имя примитива;
   - молчаний нет — смена сеятеля молчит; потолки названы.
3. ЭКОСИСТЕМА:
   - семьи сеятеля прежде сам-сеятеля (шов _seed_line: семья
     берёт своё молчание, сам-сеятель не вмешивается);
   - переучивание: смонтированная правда, опровергнутая живой
     правкой, снимается и замещается (контур самокоррекции жив);
   - стена маркеров яруса чиста (батареи и код программы).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры яруса 470 (стена новизны: греп в обе стороны — слов нет
# ни в чьих проверках, ни в программе; окно 470 — владелец легально).
MARKERS = ("твига", "ворс", "лунт", "кудо", "кудора", "кудол",
           "пельдо", "пельма", "твигаворс", "ворствига", "лунтус",
           "ворслунт")

# Батареи лечения: (батарея, свежая батарея, ожидаемый примитив).
HEAL_SCENES = [
    ("номер слова твига: твига ворс лунт = 1, ворс твига лунт = 2, "
     "твигаворс твига ворс = 2, ворствига твига ворс = 2, "
     "ворс ворс твига = 3",
     "номер слова твига: твига ворс твига = 1, ворс твига твига = 2, "
     "твигаворс твига твига = 2, ворс ворс твига = 3",
     "номер_слов_равных"),
    ("слова на кудо: кудора кудо кудол = кудора кудо кудол, "
     "кудора ворс = кудора, ворс кудол твига = кудол, "
     "кудо пельдо = кудо",
     "слова на кудо: кудо твига кудора = кудо кудора, кудол ворс = "
     "кудол, твига кудо = кудо, кудора кудол = кудора кудол",
     "список_слов_начинающихся"),
    ("счёт слов равных лунт: лунт ворс лунт = 2, ворс твига лунт = 1, "
     "лунтус ворс = 0, ворслунт твига = 0, лунт лунт = 2",
     "счёт слов равных лунт: лунт твига лунт = 2, ворс лунт = 1, "
     "лунтус твига = 0, ворслунт ворс = 0, лунт твига = 1",
     "счёт_слов_равных"),
    ("номер символа: о.абвг = 2, абг-о.и = 6, аб.во-иг = 3, "
     "оа-б.иг = 5",
     "номер символа: бо.аг-в = 3, аб-о.иг = 5, о.бвг = 2, "
     "га-б.ово = 5",
     "номер_символов_равных"),
]


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _grown_names() -> set:
    """Имена выращенных примитивов живого языка (факт, не файл)."""
    from agi.core import forge_lang

    return {name for name in forge_lang.PRIMITIVES
            if name not in forge_lang._SOURCE}


def scene_heal() -> None:
    """Лечение: молчание -> сама написала -> посадила -> правда ->
    способность -> применение. Четыре семейства констант честно
    различны (строка-образец, список, ord-номер)."""
    from agi.core import forge_night, forge_vocab

    for battery, fresh, prim in HEAL_SCENES:
        forge_vocab.reset()
        state = _state()
        subject = battery.split(":")[0].strip()
        repl_turn(battery, state)
        first = forge_night.practice(state)     # ночь-1: сеятель
        planted = prim in _grown_names()
        expect("470-А: сама написала исходник «{}»".format(prim),
               planted, "выращены: {}".format(sorted(_grown_names())))
        expect("470-А: баннер ночи-1 честен",
               first is not None and "написала исходник" in first,
               "баннер: {!r}".format((first or "")[:70]))
        second = forge_night.practice(state)    # ночь-2: правда
        expect("470-А: ночь-2 смонтировала «{}»".format(subject),
               subject in state.sandbox.subjects(),
               "баннер: {!r}".format((second or "")[:70]))
        reply = repl_turn(fresh, state)
        expect("470-А: свежая батарея — применением",
               "уже есть" in reply, reply[:70])
        forge_vocab.reset()


def scene_dispute_gate() -> None:
    """Гейт спора правд: двое выживших расходятся на пробах —
    посадки НЕТ (различительную пару даст человек, не тишина)."""
    from agi.core import forge_metasow

    subject = "счёт чётных цифр"
    examples = [("48", "8"), ("19", "9"), ("6", "6"), ("24", "4")]
    survivor = forge_metasow._survivor(subject, examples)
    expect("470-Б: спор правд — посадки нет",
           survivor is None, "выживший: {}".format(survivor))


def scene_fresh_gate() -> None:
    """Гейт свежей пары: кандидат сходится на обучении, но не на
    свежем примере — выживших нет, посадки нет."""
    from agi.core import forge_metasow

    subject = "счёт слов равных лунт"
    examples = [("лунт ворс", "1"), ("ворс лунт", "1"),
                ("лунт лунт", "2"), ("ворс ворс", "0"),
                ("ворс твига", "1")]
    survivor = forge_metasow._survivor(subject, examples)
    expect("470-В: свежая пара режет ложную правду",
           survivor is None, "выживший: {}".format(survivor))


def scene_dedup_gate() -> None:
    """Гейт не-дубля: поведение кандидата на пробах совпадает
    с примитивом живого языка (сколько_раз считает те же слова)
    — не работа, посадки нет."""
    from agi.core import (forge_grammar, forge_metasow, forge_vocab,
                          forge_seed)

    forge_vocab.reset()
    ok = forge_vocab.apply(forge_seed.WPRIM_NAME, "счёт",
                           forge_seed.WCOUNT_CODE, 1, "строка",
                           const="строка")
    code = arity = kind = None
    for combo in forge_grammar.combos():
        if forge_grammar.name_of(*combo) == "счёт_слов_равных":
            # ЭТАП 474: render стал 4-местным (род входа — список
            # у новых тел); окно 470 меряет поведение, не текст.
            code, arity, kind, _input = forge_grammar.render(*combo)
            break
    func = forge_metasow._compile(code, "счёт_слов_равных")
    dup = ok and forge_metasow._dedupes(
        func, ("лунт",), ("лунт ворс", "ворс лунт"),
        "счёт слов равных лунт", [("лунт ворс", "1"), ("ворс лунт", "1")])
    expect("470-Г: дубль живого языка — не работа", bool(dup),
           "сколько_раз посажен: {}".format(ok))
    forge_vocab.reset()


def scene_ordering() -> None:
    """Семьи сеятеля прежде: молчание семьи (счёт символа) берёт
    СЕМЬЯ, баннер — семейный, сам-сеятель не вмешивается."""
    from agi.core import forge_night, forge_vocab

    forge_vocab.reset()
    state = _state()
    repl_turn("сколько точек: кот.дом.ива = 2, дом.ива = 1, "
              "а.б.в = 2, кот = 0", state)
    banner = forge_night.practice(state)
    expect("470-Д: семья сеятеля прежде сам-сеятеля",
           banner is not None and "счёт символа" in banner
           and "сама написала" not in banner,
           "баннер: {!r}".format((banner or "")[:70]))
    forge_vocab.reset()


def scene_relearn() -> None:
    """Экосистема самокоррекции: смонтированная правда, опровергнутая
    живой правкой, снимается и замещается поиском (контур
    переучивания жив — посаженное сам-сеятелем честно умирает)."""
    from agi.core import forge_night, forge_vocab

    forge_vocab.reset()
    state = _state()
    subject = "счёт слов равных лунт"
    repl_turn("счёт слов равных лунт: лунт ворс лунт = 2, "
              "ворс твига лунт = 1, лунтус ворс = 0, "
              "ворслунт твига = 0, лунт лунт = 2", state)
    forge_night.practice(state)
    forge_night.practice(state)
    expect("470-Е: правда смонтирована до противоречия",
           subject in state.sandbox.subjects(), "монтажа нет")
    reply = repl_turn("счёт слов равных лунт: лунтус лунт = 2, "
                      "лунтус = 1", state)
    expect("470-Е: противоречие снимает и замещает",
           "сняла" in reply and "НАШЛА" in reply, reply[:70])
    expect("470-Е: способность жива после замещения",
           subject in state.sandbox.subjects(), "монтаж умер")
    forge_vocab.reset()


def scene_quiet_and_markers() -> None:
    """Тишина и чистота: молчаний нет — смена сеятеля молчит;
    потолки названы числами; стена маркеров яруса чиста."""
    from agi.core import forge_metasow
    from agi.core.state import AppState

    banner = forge_metasow.practice(AppState(ram=True))
    expect("470-Ж: молчаний нет — сеятель молчит",
           banner is None, "баннер: {!r}".format((banner or "")[:50]))
    expect("470-Ж: потолки смены названы числами",
           forge_metasow.SOW_MAX > 0 and forge_metasow.SOW_SECONDS > 0,
           "SOW_MAX={}, SOW_SECONDS={}".format(
               forge_metasow.SOW_MAX, forge_metasow.SOW_SECONDS))
    import exam_facts

    leaks = exam_facts.marker_leaks(MARKERS,
                                    skip=("stage470_check.py",))
    agi_leaks = exam_facts.agi_marker_leaks(MARKERS)
    expect("470-Ж: стена маркеров батарей чиста", not leaks,
           "утечки: {}".format(leaks[:3]))
    expect("470-Ж: код программы чист", not agi_leaks,
           "утечки: {}".format(agi_leaks[:3]))


def run_all() -> None:
    """Все проверки окна (детерминизм: сцены лечения прежде)."""
    scene_heal()
    scene_dispute_gate()
    scene_fresh_gate()
    scene_dedup_gate()
    scene_ordering()
    scene_relearn()
    scene_quiet_and_markers()


if __name__ == "__main__":
    run_all()
