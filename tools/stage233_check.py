# -*- coding: utf-8 -*-
"""Проверки этапа 233 (исходы догадки: сигнал «прошлый ответ не помог»).

Столп «Ученик мышления» (Глобальные планы, уровень 10; ревизия 37
docs/Критический разбор.md — по коду и живым пробам ДО правки):
контроль мышления не учился — повтор вопроса после ответа с догадкой
не менял НИЧЕГО: догадка звучала дословно при каждом повторе
(живая проба ДО правки: «акула дышит чем» трижды — «жабрами плавает
море рыба» все три раза), сигнал повтора никем не читался. Этап 233
даёт повтору силу исхода: склад data/outcome.json копит промах по
ветвям (повтор после ответа с догадкой), и догадка УЧИТСЯ ОТСТУПАТЬ
(умолкает порождение, знание ветви и зов научить остаются).

Что проверяется (живыми пробами по коду):

1. ПЕТЛЯ ЗАКРЫТА: повтор вопроса — догадка умолкает, знание ветви
   («про акула знаю...») и зов научить живут;
2. ЧИСТАЯ ГЕНЕРАЦИЯ: ветвь порождения отступает — звучит запасной
   ответ с точной подсказкой повтора («уже 2 раза — скажите ответ»);
3. СИГНАЛ ЧЕСТЕН: повтор после факта — не промах; повтор после
   ответа БЕЗ догадки — не промах; чужая фраза не muted;
4. ВЫВОДЫ НЕ ТРОГАЮТСЯ: повтор цепного вывода — подтверждение
   (pending, этап 178), промах не пишется;
5. КИРПИЧИК carried(): обе формы строки догадки узнаются
   (ответ ветви и достройка), чужой текст — нет;
6. ПЕРЕЗАПУСК: промахи и контекст переживают файл (isolated dir);
7. ПОТОЛОК: склад не растёт бесконечно (MAX_ITEMS);
8. МЕРА: status_line честна (сигналы и отступления);
9. ЖИВАЯ ПРОГРАММА: настоящий запуск с повтором вопроса работает.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil

from checklib import expect, isolated_data_dir  # noqa: E402

# Корпус пробы этапа 230 (тот же протокол: два прогона живым оборотом):
# знакомые слова отвечают знанием + достройкой догадки.
SPEECH = (
    "акула дышит жабрами", "акула плавает в море", "акула это рыба",
    "волк дышит лёгкими", "волк живёт в лесу", "волк это зверь",
    "воробей дышит лёгкими", "воробей летает в небе",
    "воробей это птица",
    "москва это столица", "париж это столица",
    "москва больше парижа", "париж красивее москвы",
)

# Корм без троек: слова входят в модель, память не пишется —
# отвечает ЧИСТАЯ ветвь порождения (embedspeak.reply).
FLOW = (
    "акула быстро плавает ночью",
    "акула охотится в темноте часто",
    "акула скользит у дна тихо",
)


def _fed(corpus, repeats=2):
    """Состояние с выученным корпусом (живой оборот реплики).

    Этап 233: повтор скармливаемого материала — тоже честный исход
    (догадка, прозвучавшая на первый спрос фразы, при повторе корма
    получает промах — поведение живое, его предмет отдельная проверка
    check_feeding); для проб ВОПРОСОВ склад обнуляется здесь, чтобы
    мера этапа видела только спрашиваемое, а не артефакты корма.
    """
    from agi.core.state import AppState
    from agi.console import repl

    state = AppState(ram=True)
    for _ in range(repeats):
        for phrase in corpus:
            repl.turn(phrase, state)
    from agi.core.outcome import Outcome

    state.outcome = Outcome()  # ОЗУ: мера пробы — только вопросы
    return state


def check_feeding() -> None:
    """Повтор скармливаемого материала — тоже исход (честность охвата).

    Корм повторяет фразы: если первый спрос фразы ответил догадкой,
    повтор корма честно пишет промах — механизм не различает «учат»
    и «спрашивают» (и не должен: ключевых слов нет, сигнал читается
    из самого диалога). Этап 234 (расширение набора догадочных
    видов): промахов теперь ЧЕТЫРЕ — к «нейро-генерации» («акула
    плавает в море») и «знакомым словам» («париж красивее москвы»)
    добавились «мнения»: «волк дышит лёгкими» и «воробей дышит
    лёгкими» — слух мнений слышит оценку «лёгкими» (корень «лёгкий»),
    ответ ветви мнений нёс догадку-достройку, и ДО этапа 234 её
    промах складом не читался ВООБЩЕ (вид падал в «прочее»).
    """
    from agi.core.state import AppState
    from agi.console import repl

    state = AppState(ram=True)
    for _ in range(2):
        for phrase in SPEECH:
            repl.turn(phrase, state)
    expect("233: повтор корма — четыре честных промаха (этап 234: "
           "мнения читаются складом)",
           state.outcome.signals() == 4, str(state.outcome.signals()))
    expect("233: повтор корма — «акула плавает в море» отступила",
           state.outcome.muted("акула плавает в море"))
    expect("233: повтор корма — «париж красивее москвы» отступила",
           state.outcome.muted("париж красивее москвы"))
    expect("234 (проба корма): «волк дышит лёгкими» — промах виду "
           "«мнение»",
           state.outcome.misses("волк дышит лёгкими") == {"мнение": 1},
           str(state.outcome.misses("волк дышит лёгкими")))
    expect("234 (проба корма): «воробей дышит лёгкими» — промах виду "
           "«мнение»",
           state.outcome.misses("воробей дышит лёгкими") == {"мнение": 1},
           str(state.outcome.misses("воробей дышит лёгкими")))


def check_loop() -> None:
    """Петля закрыта: повтор — догадка умолкает, знание ветви живёт."""
    from agi.console import repl
    from agi.core import embedspeak

    state = _fed(SPEECH)
    question = "акула дышит чем"
    first = repl.turn(question, state)
    expect("233: первый спрос — догадка звучит (петля ДО правки)",
           embedspeak.carried(first), first.replace("\n", " | ")[:120])
    expect("233: первый спрос — сигнал ещё пуст",
           state.outcome.signals() == 0, str(state.outcome.signals()))
    second = repl.turn(question, state)
    expect("233: повтор — догадка ОТСТУПИЛА (ДО правки звучала "
           "дословно снова)",
           not embedspeak.carried(second),
           second.replace("\n", " | ")[:160])
    expect("233: повтор — знание ветви живо («про акула я знаю»)",
           "я знаю" in second and "акула это рыба" in second,
           second[:160])
    expect("233: повтор — зов научить жив",
           "скажите" in second.lower(), second[:160])
    expect("233: сигнал записан (один промах вида «знакомые слова»)",
           state.outcome.misses(question) == {"знакомые слова": 1},
           str(state.outcome.misses(question)))
    third = repl.turn(question, state)
    expect("233: третий спрос — отступание стабильно (без новых "
           "промахов: догадки не было)",
           state.outcome.signals() == 1 and not embedspeak.carried(third),
           str(state.outcome.signals()))
    # Изоляция: ДРУГОЙ вопрос — свежая догадка (промах не тоталитарен)
    other = repl.turn("волк дышит чем", state)
    expect("233: другая фраза — догадка жива (отступание только "
           "у промахавшейся)",
           embedspeak.carried(other), other.replace("\n", " | ")[:120])


def check_generation() -> None:
    """Чистая ветвь порождения: отступление зовёт научить."""
    from agi.console import repl
    from agi.core import embedspeak

    state = _fed(FLOW)
    question = "акула плавает куда"
    first = repl.turn(question, state)
    expect("233: чистая генерация — догадка звучит",
           embedspeak.carried(first), first[:120])
    second = repl.turn(question, state)
    expect("233: чистая генерация — отступила к запасному "
           "с ТОЧНОЙ подсказкой повтора",
           "уже 2 раза" in second and "скажите" in second.lower(),
           second.replace("\n", " | ")[:200])
    expect("233: промах записан виду «нейро-генерация»",
           state.outcome.misses(question) == {"нейро-генерация": 1},
           str(state.outcome.misses(question)))


def check_honesty() -> None:
    """Сигнал честен: факты, ответы без догадки и выводы не считаются."""
    from agi.console import repl

    # Повтор после ФАКТА — не промах: знание не виновато в повторе.
    state = _fed(SPEECH)
    repl.turn("акула это рыба", state)   # факт отвечает (вид «факт»)
    repl.turn("акула это рыба", state)   # повтор факта
    expect("233: повтор после факта — промаха нет",
           state.outcome.signals() == 0, str(state.outcome.signals()))

    # Повтор после ответа БЕЗ догадки — не промах: догадки не было
    # (правило склада проверяется напрямую — детерминизм пробы).
    from agi.core.outcome import Outcome

    store = Outcome()
    store.note("воробей летает", "знакомые слова", False)
    store.arrive("воробей летает")
    expect("233: повтор после ответа без догадки — промаха нет",
           store.misses("воробей летает") == {},
           str(store.misses("воробей летает")))

    # Выводы: повтор цепного вывода — ПОДТВЕРЖДЕНИЕ (pending, этап 178),
    # не промах (механизм этапа выводы не трогает — у них свой протокол).
    state = _fed(SPEECH)
    for phrase in ("медведь это зверь", "зверь это животное",
                   "животное это живое"):
        repl.turn(phrase, state)
    inference = repl.turn("медведь это живое", state)
    expect("233: цепной вывод отвечает (до повтора)",
           "вывод из 3 фактов" in inference, inference[:120])
    confirmed = repl.turn("медведь это живое", state)
    expect("233: повтор вывода — ПОДТВЕРЖДЕНИЕ (стал фактом), "
           "промах не пишется",
           "подтверждаю" in confirmed and state.outcome.signals() == 0
           and state.outcome.misses("медведь это живое") == {},
           confirmed.replace("\n", " | ")[:160])


def check_brick() -> None:
    """Кирпичик carried(): обе формы строки догадки узнаются."""
    from agi.core import embedspeak

    supplement_form = embedspeak.line(["жабрами", "плавает"])
    expect("233: carried видит достройку (line)",
           embedspeak.carried("Про акула знаю.\n" + supplement_form),
           supplement_form[:80])
    expect("233: carried видит ответ ветви порождения (малая буква)",
           embedspeak.carried(
               "Верного ответа не знаю, но моя нейро-модель опыта "
               "подсказывает продолжение: «ночью»."),
           "форма «но моя нейро-модель…»")
    expect("233: carried молчит на чужом тексте",
           not embedspeak.carried("Про акула я знаю: акула это рыба."),
           "знание без догадки")


def check_storage() -> None:
    """Перезапуск и потолок: склад исходов жив файлом, не растёт."""
    from agi.core.outcome import MAX_ITEMS, Outcome

    folder = isolated_data_dir()
    try:
        path = os.path.join(folder, "outcome.json")
        store = Outcome(path=path)
        store.note("акула дышит чем", "знакомые слова", True)
        revived = Outcome(path=path)
        expect("233: перезапуск — контекст прошлого ответа жив",
               revived.misses("акула дышит чем") == {},
               str(revived.misses("акула дышит чем")))
        revived.arrive("акула дышит чем")
        expect("233: перезапуск — сигнал пережил файл",
               revived.misses("акула дышит чем") == {"знакомые слова": 1},
               str(revived.misses("акула дышит чем")))
        expect("233: перезапуск — отступание живо",
               revived.muted("акула дышит чем"))
        expect("233: чужая фраза не отступает",
               not revived.muted("другой вопрос"))
        # Потолок: MAX_ITEMS фраз — старшие вытесняются, свежие живут.
        big = Outcome()  # ОЗУ
        for index in range(MAX_ITEMS + 50):
            big.note("фраза {}".format(index), "нейро-генерация", True)
        last = "фраза {}".format(MAX_ITEMS + 49)
        big.arrive(last)  # свежая фраза в складе — её промах живёт
        expect("233: потолок — свежая фраза промах пишется",
               big.misses(last) == {"нейро-генерация": 1},
               str(big.misses(last)))
        big.arrive("фраза 0")  # старшая вытеснена — контекста нет
        expect("233: потолок — старшая фраза вытеснена (промаха нет)",
               big.misses("фраза 0") == {}, str(big.misses("фраза 0")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_measure() -> None:
    """Мера честна: статус молчит без сигналов, говорит с ними."""
    from agi.core.outcome import Outcome

    empty = Outcome()
    expect("233: статус молчит без сигналов",
           empty.status_line() == "", empty.status_line())
    store = Outcome()
    store.note("акула дышит чем", "знакомые слова", True)
    store.arrive("акула дышит чем")
    line = store.status_line()
    expect("233: статус называет сигнал и отступание",
           "1" in line and "отступила" in line, line)


def check_live() -> None:
    """Живая программа: настоящий запуск с повтором вопроса."""
    from checklib import run_program, flat

    result = run_program(
        "акула быстро плавает ночью\n"
        "акула охотится в темноте часто\n"
        "акула скользит у дна тихо\n"
        "акула плавает куда\n"
        "акула плавает куда\n"
        "статус\n"
        "выход\n")
    text = flat(result.stdout)
    expect("233: живой запуск — повтор сменил ответ (не та же "
           "догадка дословно)",
           result.returncode == 0 and "уже 2 раза" in text,
           text[-200:] if result.returncode else result.stderr[-200:])


def run_all() -> None:
    """Все проверки этапа 233 (запускается из selfcheck)."""
    check_feeding()
    check_loop()
    check_generation()
    check_honesty()
    check_brick()
    check_storage()
    check_measure()
    check_live()
