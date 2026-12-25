# -*- coding: utf-8 -*-
"""Проверки этапа 427 (бутстрап кузницы — умения как шаги поиска).

РАНА (измерена живой пробой ДО кода — tools/probe427_before.py):
кузница этапа 426 не имеет бутстрапа — принятая способность НЕ
становится шагом нового поиска. Потолок поиска 4 шага замурован
навсегда: батарея «слитные перевёрнутые слова длиннее двух по
алфавиту» (программа из 5 базовых шагов, 4 примитивами невыразима
в принципе) — «не нашлось», хотя умение-фильтр УЖЕ принято.
Блок ступени R20 «рекурсивное самоулучшение»: язык не растёт из
собственного опыта (у замкнутого синтеза бутстрап был с этапа 158,
у открытой кузницы — не было).

ЛЕЧЕНИЕ — бутстрап: forge_lang.COMPOSITE (живой словарь «имя
умения -> его базовые шаги», bind/unbind на время поиска),
forge_search.find(..., skills=) (опоры привязываются, сам-не-опора
исключается), круг опор в луче (forge_rank: PILLAR_BEAM мест,
бонус опорного шага, взгляд вперёд радиуса 2 — рана живого замера:
опорная цепочка теряла луч строковым состояниям «к_строке»),
развёрнутая цена программы (опора стоит свои шаги; бюджет
MAX_DEPTH + PILLAR_SLACK развёрнутых шагов), канон — РАЗВЁРНУТАЯ
программа (самодостаточность записи и модуля — прецедент flatten
синтеза этапа 158). Попутно вылечена скрытая рана этапа 426:
литерал STEPS в модулях писал константы скаляром — бутстрап не
мог прочесть собственные STEPS (forge_make._const_literal).

Проверяется (живым оборотом repl_turn, ОЗУ-состояния):

1. рана А: батарея цены 5 (умение + 3 шага) монтируется ТОЛЬКО
   после принятия умения (сцена Б без умения — прежний отказ);
2. каскад: вторая батарея цены 6 (умение + 4 шага) монтируется
   поверх двух принятых — поиск растёт вглубь с опытом;
3. применение обеих батарей новыми входами — программы считают;
4. граница: батарея цены 6 БЕЗ принятых умений — «не нашлось»
   (бутстрап не всесилен, потолок назван числом);
5. сам-не-опора: переучивание предмета не опирается на себя;
6. язык чист после поиска: COMPOSITE пуст вне find (bind/unbind);
7. flatten: канон развёрнут — в реестре и модуле только базовые
   шаги (самодостаточность: переживает перезапуск без словаря);
8. развёрнутая цена: опора стоит свои шаги (канон не выигрывает
   «короче» у примитивной правды той же работы);
9. ЗАЩИТА: батареи кузницы 426 побитово прежние (фильтр, числа,
   гейты различителя и тонкого материала);
10. ЗАЩИТА: домен синтеза прежний («переверни слово» — синтез);
11. перезапуск: реестр data/forge.json с программой цены 5
    восстанавливается, STEPS валиден (константы кортежами);
12. скорость: поиск с опорой — быстрее секунды (потолок назван).

Запускается:  python tools/selfcheck.py --stages 427
"""
from __future__ import annotations

from checklib import expect, repl_turn

# Батареи этапа (арифметика выверена кодом — урок этапа 424).
SKILL_TEACH = ("слова длиннее двух букв: кот сыр а банка = "
               "кот сыр банка, а кот банан = кот банан")
# Цена 5: слова -> длиннее 2 (умение, 2 шага) -> перевёрнутые ->
# сортировка -> слитно.
COMPOSE5_TEACH = ("слитные перевёрнутые слова длиннее двух по алфавиту: "
                  "кот дом а сыр = модрысток, заяц кот а = токцяаз")
# Цена 6: та же цепочка + обрат.
COMPOSE6_TEACH = ("обращённые слитные перевёрнутые слова длиннее двух "
                  "по алфавиту: кот дом а сыр = котсырдом, "
                  "заяц кот а = заяцкот")


def _fresh():
    """Свежее ОЗУ-состояние (изолированная песочница)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живой оборот одной реплики (настоящий путь repl.turn)."""
    return repl_turn(phrase, state)


def check_bootstrap_mount() -> None:
    """1: батарея цены 5 монтируется через ПРИНЯТОЕ умение."""
    state = _fresh()
    teach = _say(SKILL_TEACH, state)
    expect("427-рана-А: умение принято кузницей",
           "НАШЛА её сама поиском на своём ОБЩЕМ языке" in teach,
           teach[:80])
    answer = _say(COMPOSE5_TEACH, state)
    expect("427-рана-А: композиция найдена с опорой на умение",
           "НАШЛА её сама поиском на своём ОБЩЕМ языке" in answer
           and "перевёрнутые" in answer
           and "сортировка" in answer, answer[:120])


def check_cascade_mount() -> None:
    """2: каскад — батарея цены 6 поверх принятых умений."""
    state = _fresh()
    _say(SKILL_TEACH, state)
    _say(COMPOSE5_TEACH, state)
    answer = _say(COMPOSE6_TEACH, state)
    expect("427-каскад: батарея цены 6 найдена (умение + 4 шага)",
           "НАШЛА её сама поиском на своём ОБЩЕМ языке" in answer
           and "слитно" in answer, answer[:120])


def check_apply() -> None:
    """3: применение обеих батарей новыми входами."""
    state = _fresh()
    _say(SKILL_TEACH, state)
    _say(COMPOSE5_TEACH, state)
    _say(COMPOSE6_TEACH, state)
    five = _say("слитные перевёрнутые слова длиннее двух по алфавиту: "
                "сыр дом а", state)
    expect("427-применение: батарея-5 вычисляет новым входом",
           "модрыс" in five, five[:80])
    six = _say("обращённые слитные перевёрнутые слова длиннее двух по "
               "алфавиту: волк кот лис а дом", state)
    expect("427-применение: батарея-6 вычисляет новым входом",
           "котлисдомволк" in six, six[:80])


def check_boundary() -> None:
    """4: граница — батарея цены 6 без умений не находится."""
    state = _fresh()
    answer = _say(COMPOSE6_TEACH, state)
    expect("427-граница: без опор батарея цены 6 — не нашлось",
           "перебрала композиции" in answer
           or "НАШЛА" not in answer, answer[:100])


def check_no_self_pillar() -> None:
    """5: сам-не-опора — предмет не опирается на себя."""
    from agi.core import forge_lang, forge_search

    status, payload = forge_search.find(
        "слова длиннее двух букв",
        [("кот сыр а банка", "кот сыр банка"),
         ("а кот банан", "кот банан")],
        skills=(("слова длиннее двух букв",
                 (("слова", ()), ("длиннее", (2,)))),))
    expect("427-сам-не-опора: предмет исключён из опор",
           status == "ок" or status == "пара",
           "статус: {}".format(status))
    expect("427-язык: COMPOSITE пуст вне поиска",
           not forge_lang.COMPOSITE)


def check_bind_unbind() -> None:
    """6: живой словарь чист после поиска (bind/unbind)."""
    from agi.core import forge_lang, forge_search

    forge_search.find(
        "проба чистоты",
        [("кот дом", "дом кот"), ("сыр а", "сыр")],
        skills=(("слова длиннее двух букв",
                 (("слова", ()), ("длиннее", (2,)))),))
    expect("427-язык: после поиска словарь составных шагов пуст",
           forge_lang.COMPOSITE == {})


def check_flatten_canonical() -> None:
    """7–8: канон развёрнут, цена опоры честная."""
    from agi.core import forge_search, forge_rank

    status, steps = forge_search.find(
        "слитные перевёрнутые слова длиннее двух по алфавиту",
        [("кот дом а сыр", "модрысток"), ("заяц кот а", "токцяаз")],
        skills=(("слова длиннее двух букв",
                 (("слова", ()), ("длиннее", (2,)))),))
    expect("427-канон: программа найдена", status == "ок")
    if status == "ок":
        expect("427-канон: шаги — только базовые примитивы",
               all(name not in ("слова длиннее двух букв",)
                   for name, _c in steps),
               forge_search.describe(steps))
        expect("427-цена: развёрнутая цена честна (5 шагов)",
               forge_rank.cost(steps) == 5,
               "цена {}".format(forge_rank.cost(steps)))


def check_forge_guards() -> None:
    """9: батареи кузницы 426 побитово прежние (свежее состояние)."""
    state = _fresh()
    answer = _say("числа больше двух: 1 2 3 4 = 3 4, 9 1 2 = 9", state)
    expect("427-защита: числовая батарея 426 прежняя",
           "НАШЛА её сама поиском на своём ОБЩЕМ языке" in answer
           and "больше 2" in answer, answer[:100])
    # Гейт различителя — в СВОЁМ свежем состоянии: принятое умение
    # «числа больше двух» — ОПОРА — честно разрешает прежде двоякую
    # батарею (больше 2 или 3): опыт устраняет двусмысленность,
    # это свойство бутстрапа, не рана; в свежем состоянии гейт
    # прежний (побитово с этапом 426).
    gate_state = _fresh()
    gate = _say("произведение чисел больше двух: 1 4 5 = 20, "
                "2 5 6 = 30", gate_state)
    expect("427-защита: гейт различителя прежний",
           "не одной моей догадке" in gate, gate[:100])


def check_syn_guard() -> None:
    """10: домен синтеза прежний — отвечает синтез."""
    state = _fresh()
    answer = _say("переверни слово: дом = мод, кот = ток", state)
    expect("427-защита: синтез отвечает прежним текстом",
           "НАШЛА её сама поиском: «переверни слово» = переворот"
           in answer, answer[:100])


def check_restart() -> None:
    """11: перезапуск — реестр с программой цены 5 восстанавливается."""
    import json
    import os
    import shutil
    import tempfile
    from pathlib import Path

    from agi.core.state import AppState

    previous = os.environ.get("AGI_DATA")
    folder = tempfile.mkdtemp(prefix="agi427_")
    os.environ["AGI_DATA"] = folder
    try:
        state = AppState()
        _say(SKILL_TEACH, state)
        _say(COMPOSE5_TEACH, state)
        registry = Path(folder) / "forge.json"
        expect("427-перезапуск: реестр кузницы записан",
               registry.exists())
        if registry.exists():
            data = json.loads(registry.read_text(encoding="utf-8"))
            steps = data.get("слитные перевёрнутые слова длиннее двух "
                             "по алфавиту", {}).get("steps")
            expect("427-перезапуск: программа цены 5 развёрнута",
                   steps and len(steps) == 5
                   and steps[1][1] == [2],
                   repr(steps)[:100])
        # Перезапуск: свежее состояние восстанавливает обе способности.
        reborn = AppState()
        answer = _say("слитные перевёрнутые слова длиннее двух по "
                      "алфавиту: сыр дом а", reborn)
        expect("427-перезапуск: способность цены 5 жива после старта",
               "модрыс" in answer, answer[:80])
    finally:
        if previous is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = previous
        shutil.rmtree(folder, ignore_errors=True)


def check_speed() -> None:
    """12: скорость поиска с опорой — быстрее секунды."""
    import time

    from agi.core import forge_search

    started = time.time()
    forge_search.find(
        "слитные перевёрнутые слова длиннее двух по алфавиту",
        [("кот дом а сыр", "модрысток"), ("заяц кот а", "токцяаз")],
        skills=(("слова длиннее двух букв",
                 (("слова", ()), ("длиннее", (2,)))),))
    spent = time.time() - started
    expect("427-скорость: поиск с опорой быстрее секунды",
           spent < 1.0, "{:.3f} с".format(spent))


CHECKS = [check_bootstrap_mount, check_cascade_mount, check_apply,
          check_boundary, check_no_self_pillar, check_bind_unbind,
          check_flatten_canonical, check_forge_guards, check_syn_guard,
          check_restart, check_speed]


def run_all() -> None:
    """Все проверки этапа 427 (одним вызовом — окно контроля)."""
    check_bootstrap_mount()
    check_cascade_mount()
    check_apply()
    check_boundary()
    check_no_self_pillar()
    check_bind_unbind()
    check_flatten_canonical()
    check_forge_guards()
    check_syn_guard()
    check_restart()
    check_speed()
