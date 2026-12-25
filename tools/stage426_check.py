# -*- coding: utf-8 -*-
"""Проверки этапа 426 (кузница — общий язык программ способностей).

КОРЕННАЯ РАНА (измерена живой пробой ДО кода — tools/probe426_
before.py): единственный орган «программа пишет программы» (синтез,
этапы 156–425) — ЗАМКНУТЫЙ мир строк (47 готовых кирпичей):
- фильтры («слова длиннее двух букв») — отказ «перебрала композиции»;
- числовые батареи с именным предметом («числа больше двух: 1 2 3 4
  = 3 4») — ГЛУХОТА запасного ответа: разбор синтеза их не брал
  вовсе.

ЛЕЧЕНИЕ — кузница: общий язык (forge_lang: строка/число/список,
38 ортогональных примитивов, единый источник кода — живая функция
исполняется из той же строки, что едет в модуль), поиск с ЧЕТЫРЬМЯ
универсальными гейтами честности (forge_search: точность, свежая
пара, «тождество — не работа», различитель на автоматических пробах),
сборка НАСТОЯЩЕГО Python-модуля (forge_make: solve-цепочка видна
человеку — требование 9 цели) и приятие той же петлёй песочницы
(forge: реестр data/forge.json, монтаж ветвью опыта, летопись,
снятие не-умений — БЕЗ новых механизмов, мост этапа 425 работает
для кузницы даром).

Проверяется (живым оборотом repl_turn, ОЗУ-состояния; файловые —
в изолированной AGI_DATA):

1. РАНА А (шов «поиск не нашёл»): фильтр слов монтируется поиском
   на общем языке, ответ называет программу и Python-код solve;
2. применение форматом учения — «дом сыр а» -> «дом сыр»;
3. РАНА Б (шов «разбор не взял»): числовая батарея монтируется;
4. применение чисел — «5 6 1» -> «5 6»;
5. голая форма «предмет вход» — та же просьба;
6. свободное применение естественной речью (synapply -> forge_apply);
7. гейт различителя: две правды на пробах — честная просьба пары
   с ИМЕН АМИ догадок (та же валюта, что гейт 399 синтеза);
8. гейт тонкого материала (одна правда) — «мало»;
9. гейт тождества — «не нашлось»;
10. ЗАЩИТА: домен синтеза побитово прежний («переверни слово»
    отвечает синтез, не кузница);
11. ЗАЩИТА: отказ синтеза прежним текстом («переведи на язык звёзд»
    — кузница не нашлась, отказ не подменён);
12. ветвь опыта в составе мышления (mount.names);
13. методстат копит способность РАЗДЕЛЬНО («кирпичик: предмет» —
    наследие этапа 425);
14. перезапуск: файлы + реестр data/forge.json переживают старт,
    реестр синтеза не тронут;
15. повторная батарея — честное «уже есть»;
16. скорость поиска — меньше секунды (потолки названы числами).

Запускается:  python tools/selfcheck.py --stages 426
"""
from __future__ import annotations

from checklib import expect, repl_turn

# Батареи этапа (арифметика выверена кодом — урок этапа 424).
FILTER_TEACH = ("слова длиннее двух букв: кот сыр а банка = "
                "кот сыр банка, а кот банан = кот банан")
# ЭТАП 431 (различитель судит все правды — перегон за живым
# фактом): прежняя батарея (2 пары) монтировала первую дешёвую
# правду молча (18 правд спорили, спор был невиден). Разведённый
# материал: «5 3 4» (несортированный фильтр убивает сортировку и
# хвосты), «10 2 3» (многозначное число убивает буквы-двойника),
# «9 8 7 6» (ответ длиннее 5 символов убивает срез «часть 1 5»),
# «1 5 7 2» — held-out свежая пара.
NUMERIC_TEACH = ("числа больше двух: 1 2 3 4 = 3 4, 9 1 2 = 9, "
                 "5 3 4 = 5 3 4, 10 2 3 = 10 3, 9 8 7 6 = 9 8 7 6")
# ЭТАП 429 (перегон за живым фактом, урок 424): прежняя батарея
# «произведение чисел больше двух» монтируется «ок» с мягкими пробами
# (обрезки-пробы больше не убивают «больше 3» — спор был артефактом
# жёстких проб). Честный спор после мягких проб — «хвосты слов»
# (5 правд: последнее слово, хвост → буквы, …).
AMBIGUOUS_TEACH = "хвосты слов: а кот = кот, и ты = ты"
STARS_TEACH = "переведи на язык звёзд: краб = ряк, рыба = абры"


def _fresh():
    """Свежее ОЗУ-состояние (изолированная песочница)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живой оборот одной реплики (настоящий путь repl.turn)."""
    return repl_turn(phrase, state)


def check_filter_mount() -> None:
    """1: фильтр слов — монтаж поиском на общем языке + Python-код."""
    state = _fresh()
    answer = _say(FILTER_TEACH, state)
    expect("426-рана-А: фильтр найден на общем языке",
           "НАШЛА её сама поиском на своём ОБЩЕМ языке" in answer
           and "длиннее 2" in answer, answer[:120])
    expect("426-рана-А: программа — настоящий Python (solve)",
           "def solve(x): return" in answer)


def check_filter_apply() -> None:
    """2: применение форматом учения — «дом сыр а» -> «дом сыр»."""
    state = _fresh()
    _say(FILTER_TEACH, state)
    answer = _say("слова длиннее двух букв: дом сыр а", state)
    expect("426-применение: фильтр применён форматом учения",
           "дом сыр" in answer, answer[:80])


def check_numeric_mount() -> None:
    """3: числовая батарея монтируется (разбор синтеза её не брал)."""
    state = _fresh()
    answer = _say(NUMERIC_TEACH, state)
    expect("426-рана-Б: числа найдены на общем языке",
           "НАШЛА её сама поиском на своём ОБЩЕМ языке" in answer
           and "больше 2" in answer, answer[:120])


def check_numeric_apply() -> None:
    """4–5: применение чисел — двоеточием и голой формой."""
    state = _fresh()
    _say(NUMERIC_TEACH, state)
    by_colon = _say("числа больше двух: 5 6 1", state)
    expect("426-применение: числа форматом учения",
           "5 6" in by_colon, by_colon[:80])
    bare = _say("числа больше двух 7 1 2", state)
    expect("426-применение: числа голой формой",
           bare.strip().endswith("7"), bare[:80])


def check_free_apply() -> None:
    """6: свободное применение естественной речью (synapply)."""
    state = _fresh()
    _say(NUMERIC_TEACH, state)
    answer = _say("какие числа больше двух у 1 5 7", state)
    expect("426-применение: свободный вопрос естественной речью",
           "применён к «1 5 7»: 5 7" in answer, answer[:120])


def check_ambiguity_gate() -> None:
    """7: две правды на пробах — просьба пары с именами догадок."""
    state = _fresh()
    answer = _say(AMBIGUOUS_TEACH, state)
    expect("426-гейт: различитель просит пару с именами",
           "не одной моей догадке" in answer
           and "хвост" in answer, answer[:140])


def check_thin_gate() -> None:
    """8: тонкий материал (одна правда) — «мало»."""
    from agi.core import forge_search

    status, _payload = forge_search.find(
        "одна правда", [("8 3", "2"), ("12 5", "2")])
    expect("426-гейт: одна правда — материал тонок", status == "мало")


def check_identity_gate() -> None:
    """9: тождество — не работа: «не нашлось»."""
    from agi.core import forge_search

    status, _payload = forge_search.find(
        "повтори вход", [("кот", "кот"), ("дом", "дом")])
    expect("426-гейт: тождество не работа", status == "не нашлось")


def check_syn_guard() -> None:
    """10: домен синтеза побитово прежний — отвечает синтез."""
    state = _fresh()
    answer = _say("переверни слово: дом = мод, кот = ток", state)
    expect("426-защита: синтез отвечает прежним текстом",
           "НАШЛА её сама поиском: «переверни слово» = переворот"
           in answer, answer[:120])


def check_refusal_guard() -> None:
    """11: отказ синтеза прежним текстом (кузница не нашлась)."""
    state = _fresh()
    answer = _say(STARS_TEACH, state)
    expect("426-защита: отказ синтеза не подменён",
           "перебрала композиции" in answer, answer[:120])


def check_branch_and_stats() -> None:
    """12–13: ветвь опыта в составе + методстат раздельно."""
    from agi.core import mount

    state = _fresh()
    _say(NUMERIC_TEACH, state)
    _say("числа больше двух: 5 6 1", state)
    expect("426-состав: способность — ветвь опыта",
           "числа больше двух" in mount.names(state))
    expect("426-методстат: вид «кирпичик: предмет» раздельно",
           state.stats.count("кирпичик: числа больше двух") >= 1)


def check_already() -> None:
    """15: повторная батарея — честное «уже есть»."""
    state = _fresh()
    _say(NUMERIC_TEACH, state)
    answer = _say(NUMERIC_TEACH, state)
    expect("426-уже-есть: повторная батарея не перемонтируется",
           "уже есть" in answer, answer[:120])


def check_speed() -> None:
    """16: скорость поиска — меньше секунды (потолки названы)."""
    import time

    from agi.core import forge_search

    started = time.time()
    forge_search.find(
        "первые буквы слов длиннее трёх букв",
        [("мама папа сын", "м п"), ("стол стул", "с с"),
         ("мама сын", "м")])
    spent = time.time() - started
    expect("426-скорость: поиск быстрее секунды",
           spent < 1.0, "{:.3f} с".format(spent))


def check_restart() -> None:
    """14: перезапуск — файлы и реестр data/forge.json переживают старт."""
    import os
    import tempfile
    from pathlib import Path

    from agi.core.state import AppState

    previous = os.environ.get("AGI_DATA")
    folder = tempfile.mkdtemp(prefix="agi426_")
    os.environ["AGI_DATA"] = folder
    try:
        state = AppState()
        _say(NUMERIC_TEACH, state)
        registry = Path(folder) / "forge.json"
        expect("426-перезапуск: реестр кузницы записан",
               registry.exists())
        if registry.exists():
            import json

            data = json.loads(registry.read_text(encoding="utf-8"))
            expect("426-перезапуск: запись с программой и примерами",
                   "числа больше двух" in data
                   and data["числа больше двух"]["steps"]
                   and len(data["числа больше двух"]["examples"]) >= 2)
        expect("426-перезапуск: реестр синтеза не тронут",
               not (Path(folder) / "synthesis.json").exists()
               or (Path(folder) / "synthesis.json").stat().st_size == 0)
        second = AppState()
        answer = _say("числа больше двух: 8 1 3", second)
        expect("426-перезапуск: способность жива после старта",
               "8 3" in answer, answer[:80])
    finally:
        if previous is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = previous


def run_all() -> None:
    """Все проверки этапа 426 (одним вызовом — окно контроля)."""
    check_filter_mount()
    check_filter_apply()
    check_numeric_mount()
    check_numeric_apply()
    check_free_apply()
    check_ambiguity_gate()
    check_thin_gate()
    check_identity_gate()
    check_syn_guard()
    check_refusal_guard()
    check_branch_and_stats()
    check_already()
    check_speed()
    check_restart()
