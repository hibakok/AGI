# -*- coding: utf-8 -*-
"""Проверки этапа 235 (сверка догадки с ПРЕПОДАННЫМ знанием).

Столп «Ученик мышления» (Глобальные планы, уровень 10; ревизия 39 —
по коду и живой пробе ДО правки): свёрка догадки жила ТОЛЬКО повтором
самой фразы — урок правильным ответом («акула дышит жабрами» после
догадки на «акула дышит чем») приходил ДРУГОЙ репликой и меру не
трогал: догадка звучала, правда приходила, а качество порождения
не измерялось НИКОГДА в самом живом сценарии обучения. Закрыто
кирпичиком embedlesson: корни урока находят ждущее ожидание вопроса
(общие смысловые корни) и преподают ему правду — свёркой ХВОСТА
(спрашиваемое совпадение силой не живёт).

Что проверяется (живыми пробами по коду):

1. ГЛАВНЫЙ ПУТЬ: вопрос -> догадка -> урок другой репликой —
   свёрка происходит (ДО правки tried=0);
2. ПОПАДАНИЕ ЧЕСТНО: слово догадки в хвосте урока — hits растёт
   (по корням и стволам, «океане»/«океан»);
3. ПРОМАХ ЧЕСТНЫЙ: догадка мимо урока — tried растёт, hits нет
   (мера честна и промахом);
4. ПОТОЛОК РАСТЁТ ИЗ УРОКА: попадания уроками открывают длинную
   догадку (speak_cap — той же мерой, что всегда);
5. САМОЭХО НЕ СВЕРЯЕТСЯ: догадка, зазвучавшая при закрытии зон
   ЭТОГО же оборота урока, не сверяется уроком (снимок awaited);
6. ЗОНА ВОПРОСА НЕ ТРОНУТА: урок, не отвечающий на вопрос, не
   закрывает его зону — свёрка меры и закрытие зон независимы;
7. ВИД ЧЕСТЕН: мнение не преподаёт (оценка — не правда урока),
   подтверждение вывода — преподаёт (повтор стал фактом);
8. ЛУЧШЕЕ ОЖИДАНИЕ ОДНО: урок отвечает одному вопросу — сильнейшее
   совпадение корней, при равенстве старшее ожидание;
9. СЛУЖЕБНЫЕ СЛОВА НЕ СВЯЗЫВАЮТ: «это» и вопросные слова общими
   корнями не считаются — чужие вопросы уроком не сверяются;
10. ЖИВАЯ ПРОГРАММА: настоящий запуск — вопрос, догадка, урок,
    «статус» называет меру с новой дороги правды.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, run_program  # noqa: E402

# Корм без троек: слова входят в модель, память не пишется —
# вопросу отвечает ЧИСТАЯ ветвь порождения (догадка без знания).
FEED = (
    "акула живёт в океане",
    "акула плавает в океане",
    "акула охотится в океане",
)


def _fed(corpus=FEED, repeats=1):
    """Состояние с выученным кормом (живой оборот реплики)."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    for _ in range(repeats):
        for phrase in corpus:
            repl.turn(phrase, state)
    return state


def check_main_path() -> None:
    """Главный путь: урок другой репликой сверен с догадкой вопроса."""
    from agi.console import repl
    from agi.core import embedspeak

    state = _fed()
    question = "акула живёт где"
    first = repl.turn(question, state)
    expect("235: вопрос — догадка звучит",
           embedspeak.carried(first), first[:100])
    expect("235: ожидание сверки живёт под вопросом",
           state.guess.waiting() == 1
           and question in state.guess.waiting_keys(),
           str(list(state.guess.waiting_keys())))
    # ДО правки: урок другой репликой меру не трогал (tried=0).
    lesson = "акула это океан рыб"
    repl.turn(lesson, state)
    expect("235: урок другой репликой СВЕРЕН с догадкой (ДО правки "
           "tried=0)",
           state.guess.tried() == 1, str(state.guess.tried()))
    expect("235: слово догадки в хвосте урока — ПОПАДАНИЕ",
           state.guess.hits() == 1, str(state.guess.hits()))
    expect("235: ожидание снято свёркой",
           state.guess.waiting() == 0, str(state.guess.waiting()))


def check_miss() -> None:
    """Промах честен: догадка мимо урока — tried растёт, hits нет."""
    from agi.console import repl
    from agi.core import embedspeak

    state = _fed()
    question = "акула дышит чем"
    first = repl.turn(question, state)
    expect("235: промах-сценарий — догадка звучит",
           embedspeak.carried(first), first[:80])
    lesson = "акула это хищница"
    repl.turn(lesson, state)
    expect("235: догадка мимо урока — свёрка честна ПРОМАХОМ",
           state.guess.tried() == 1 and state.guess.hits() == 0,
           "tried={}, hits={}".format(state.guess.tried(),
                                      state.guess.hits()))


def check_cap_grows() -> None:
    """Потолок растёт из уроков: попадения открывают длинную догадку."""
    from agi.core import embedguess

    model = embedguess.GuessModel()
    expect("235: до сверок потолок базовый",
           model.speak_cap() == embedguess.SPEAK_BASE,
           str(model.speak_cap()))
    model._hits = 3
    model._tried = 5  # 3/5 = 0.6 — порог GROW_RATE
    expect("235: доля доказана — потолок вырос той же мерой",
           model.speak_cap() == embedguess.SPEAK_GROWN,
           str(model.speak_cap()))


def check_self_echo() -> None:
    """Самоэхо урока не сверяется: снимок ожиданий ДО оборота."""
    from agi.console import repl
    from agi.core import embedlesson

    # Прямой кирпичик: ожидание, НЕ жившее ДО оборота, — не кандидат.
    model = None
    from agi.core import embedguess

    model = embedguess.GuessModel()
    model.note("акула дышит чем", ["жабры"])
    # снимок БЕЗ этого ожидания (жило только чужое)
    awaited = {"волк дышит чем"}
    taught = embedlesson.taught("акула дышит жабрами", model,
                                version=1, awaited=awaited)
    expect("235: ожидание вне снимка — самоэхо, не сверяется",
           taught == 0 and model.waiting() == 1,
           "taught={}, wait={}".format(taught, model.waiting()))
    # тот же урок, ожидание В снимке — сверяется
    awaited = {"акула дышит чем"}
    taught = embedlesson.taught("акула дышит жабрами", model,
                                version=1, awaited=awaited)
    expect("235: ожидание в снимке — урок сверяет",
           taught == 1 and model.waiting() == 0,
           "taught={}".format(taught))

    # Живой оборот: урок «X это Y» закрывает зону СВОЕГО вопроса —
    # closing сам сверяет, taught не добавляет второго счёта.
    state = _fed()
    question = "акула это что"
    repl.turn(question, state)
    zones = [item[0] for item in state.gaps.items()]
    expect("235: зона вопроса жива до урока",
           question in zones, str(zones[:3]))
    repl.turn("акула это хищница", state)
    expect("235: урок закрыл зону — ОДИН счёт сверки (closing), "
           "без двойного",
           state.guess.tried() == 1, str(state.guess.tried()))


def check_zone_untouched() -> None:
    """Зона вопроса не тронута уроком: свёрка меры независима."""
    from agi.console import repl

    state = _fed()
    question = "акула дышит чем"
    repl.turn(question, state)
    lesson = "акула это хищница"
    repl.turn(lesson, state)
    zones = [item[0] for item in state.gaps.items()]
    expect("235: урок мимо вопроса — зона вопроса живёт (закрытие "
           "зон и мера независимы)",
           question in zones, str(zones[:4]))
    expect("235: но догадка вопроса сверена мерой",
           state.guess.tried() == 1, str(state.guess.tried()))


def check_kind() -> None:
    """Вид честен: мнение не преподаёт, подтверждение вывода — да."""
    from agi.core import embedguess, embedlesson

    model = embedguess.GuessModel()
    model.note("акула дышит чем", ["жабры"])
    expect("235: мнение не преподаёт (оценка — не правда)",
           embedlesson.taught("акула вкусная", model, version=1,
                              kind="мнение") == 0
           and model.waiting() == 1,
           "waiting={}".format(model.waiting()))
    expect("235: выслушанное определение преподаёт",
           embedlesson.taught("акула дышит жабрами", model,
                              version=1, kind="из разговора",
                              awaited=dict(model.waiting_keys())) == 1,
           "waiting={}".format(model.waiting()))
    model.note("акула ест что", ["рыбу"])
    expect("235: подтверждение вывода преподаёт (повтор стал "
           "фактом)",
           embedlesson.taught("акула ест рыб", model, version=1,
                              kind="подтверждение вывода",
                              awaited=dict(model.waiting_keys())) == 1,
           "waiting={}".format(model.waiting()))


def check_best_one() -> None:
    """Лучшее ожидание одно: сильнейшее совпадение, старшее при тьме."""
    from agi.core import embedguess, embedlesson

    model = embedguess.GuessModel()
    model.note("акула дышит чем", ["жабры"])       # 2 общих корня
    model.note("акула плавает где", ["океане"])    # 1 общий корень
    taught = embedlesson.taught("акула дышит жабрами", model,
                                version=1,
                                awaited=dict(model.waiting_keys()))
    expect("235: урок сверил СИЛЬНЕЙШЕЕ ожидание (общих корней "
           "больше)",
           taught == 1 and "акула дышит чем" not in model.waiting_keys()
           and "акула плавает где" in model.waiting_keys(),
           str(list(model.waiting_keys())))
    # При равенстве — старшее ожидание (вставлено раньше).
    model2 = embedguess.GuessModel()
    model2.note("акула дышит чем", ["жабры"])      # старшее
    model2.note("акула дышит как", ["жабрами"])    # младшее, те же корни
    before = list(model2.waiting_keys())
    embedlesson.taught("акула дышит жабрами", model2,
                       version=1, awaited=dict(model2.waiting_keys()))
    after = list(model2.waiting_keys())
    expect("235: при равенстве сверено СТАРШЕЕ ожидание",
           before[0] not in after and after == before[1:],
           "до={}, после={}".format(before, after))


def check_stop_words() -> None:
    """Служебные слова не связывают: чужой вопрос уроком не сверен."""
    from agi.core import embedguess, embedlesson

    model = embedguess.GuessModel()
    model.note("акула дышит чем", ["жабры"])
    # Урок «это»-словами не сходится с чужим вопросом: общих
    # смысловых корней нет — «это» и «чем» служебные.
    expect("235: служебные корни не связывают урок с вопросом",
           embedlesson.taught("кит это зверь", model, version=1) == 0
           and model.waiting() == 1,
           "waiting={}".format(model.waiting()))
    # Хвост «жабрами» — смысловой: сверка жива.
    expect("235: смысловой хвост урока находит вопрос",
           embedlesson.taught("акула дышит жабрами", model, version=1,
                              awaited=dict(model.waiting_keys())) == 1,
           "waiting={}".format(model.waiting()))


def check_live() -> None:
    """Живая программа: вопрос -> догадка -> урок -> «статус».

    Папка данных изолируется проверкой (isolated_data_dir): мера
    догадки обязана быть «1 из 1» — чужие данные прошлых прогонов
    не должны ни разбавлять её, ни гасить догадку промахами.
    Тема — свежие слова (правило методики).
    """
    import os
    import shutil

    from checklib import isolated_data_dir

    saved = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        result = run_program(
            "тритон живёт в пруду\n"
            "тритон плавает в пруду\n"
            "тритон охотится в пруду\n"
            "тритон живёт где\n"
            "тритон это пруд зверёк\n"
            "статус\n"
            "выход\n")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
    text = flat(result.stdout)
    ok = (result.returncode == 0
          and "1 из 1 догадок" in text)
    expect("235: живой запуск — урок сверен, статус называет меру",
           ok, text[-220:] if result.returncode else result.stderr[-220:])


def run_all() -> None:
    """Все проверки этапа 235 (запускается из selfcheck)."""
    check_main_path()
    check_miss()
    check_cap_grows()
    check_self_echo()
    check_zone_untouched()
    check_kind()
    check_best_one()
    check_stop_words()
    check_live()
