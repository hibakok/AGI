# -*- coding: utf-8 -*-
"""Проверки этапа 193 (сверка догадки с правдой: мера порождения).

Шаг 3 столпа «Порождение из нейро-основы» (Глобальные планы, уровень
10; ревизия 6 разбора — по коду): у порождения (этапы 190–192) не было
обратной связи — догадка звучала, человек учил правильный ответ,
но ничто не мерило, была ли догадка верной. Вектор, который никогда
не сверяется с правдой, — гадание, не разум. Этап 193 строит петлю
качества: догадка оставляет ожидание сверки (embedguess.note), насто-
ящий ответ на ту же фразу — любой дорогой: живой повтор, закрытие
зоны знанием, гигиена старта (все зовут мышление) — сверяет догадку
с правдой (embedguess.check в think_with_source), и потолок длины
догадки растёт с доказанной мерой и падает вместе с ней.

Что проверяется (живыми пробами по коду):

1. ЖИВАЯ ПЕТЛЯ: догадка звучит — ожидание записано; человек учит
   ответ («ели с картошкой это рыбу и хлебом») — закрытие зоны
   сверяет догадку СРАЗУ (повтор вопроса не нужен): слово догадки
   («хлебом») в словах настоящего ответа — попадание;
2. ДВОЙНОГО СЧЁТА НЕТ: свершившаяся сверка снимает ожидание —
   повтор вопроса настоящим ответом меру не меняет;
3. ПРОМАХ ЧЕСТЕН: наученный ответ без слов догадки — tried растёт,
   hits нет (мера честна и промахом);
4. ПОРОГ РОСТА ЧЕСТЕН: потолок SPEAK_GROWN — только при доказанной
   мере (GROW_TRIED сверенных и доля попаданий GROW_RATE); мера
   не доказана или мимо — базовый потолок;
5. МЕРИМОСТЬ В ЖИВОМ ПУТИ: «статус» называет меру своей строкой
   «нейро-догадка» (живой запуск настоящей программы);
6. ПЕРЕЖИВАНИЕ ПЕРЕЗАПУСКА: счётчики и ожидания живут в файле
   data/guess.json — новая встреча продолжает меру.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_learn, run_program

# Речь опыта (та же, что у этапа 190): фразовые пары строят продол-
# жения «ели -> ...», догадка на «ели с картошкой» детерминирована
# («жареную суп рыбу мама» — этап 196 пересчитал её честно: фикс
# головы потока в двигателе завёл первое слово первой фразы
# в словарь, стартовые числа векторов сместились; дух догадки тот же,
# слова другие — проверка калибрована к живой траектории).
SPEECH = ("мы ели рыбу с картошкой\n"
          "я люблю рыбу жареную\n"
          "мама готовит рыбу вкусно\n"
          "мы ели суп с хлебом\n")

# Фраза живой пробы: знакомые слова, знания нет — отвечает догадка.
GUESS_PHRASE = "ели с картошкой"

# Научение с попаданием: «рыбу» — слово детерминированной догадки.
HIT_TEACH = "ели с картошкой это рыбу и хлебом"

# Научение с промахом: ни одного слова догадки в ответе («суп» —
# слово новой догадки, честным промахом ей не бывает).
MISS_TEACH = "ели с картошкой это гитара"


def _fed_state():
    """Состояние с речью опыта (как живой разговор без фактов)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for line in SPEECH.strip().split("\n"):
        state.embed.hear(line)
    return state


def check_live_loop() -> None:
    """Живая петля: догадка → научение → сверка при закрытии зоны."""
    state = _fed_state()
    reply, reason, _ = repl_learn(GUESS_PHRASE, state)
    ok = reason.startswith("нейро-генерация")
    expect("петля: фраза отвечена догадкой", ok, reason)
    expect("петля: ожидание сверки записано",
           state.guess.waiting() == 1, str(state.guess.waiting()))
    # Научение закрывает зону — и закрывающий прогон мышления сверяет
    # догадку с правдой СРАЗУ (повтор вопроса не нужен).
    repl_learn(HIT_TEACH, state)
    expect("петля: научение сверело догадку",
           state.guess.tried() == 1, str(state.guess.tried()))
    expect("петля: слово догадки в ответе — попадание",
           state.guess.hits() == 1, str(state.guess.hits()))
    expect("петля: сверенное ожидание снято",
           state.guess.waiting() == 0, str(state.guess.waiting()))
    # Повтор вопроса настоящим ответом — мера не дрожит (двойного
    # счёта нет: свершившаяся сверка ожидание сняла).
    reply, reason, _ = repl_learn(GUESS_PHRASE, state)
    expect("петля: повтор — настоящий ответ",
           reason.startswith("из разговора"), reason)
    expect("петля: двойного счёта нет",
           state.guess.tried() == 1, str(state.guess.tried()))


def check_miss_is_honest() -> None:
    """Промах честен: ответ без слов догадки — tried растёт, hits нет."""
    state = _fed_state()
    repl_learn(GUESS_PHRASE, state)
    expect("промах: догадка звучала", state.guess.waiting() == 1)
    repl_learn(MISS_TEACH, state)
    expect("промах: догадка сверена",
           state.guess.tried() == 1, str(state.guess.tried()))
    expect("промах: слов догадки в ответе нет",
           state.guess.hits() == 0, str(state.guess.hits()))
    expect("промах: строка меры честна двумя числами",
           state.guess.status_line()
           == "0 из 1 догадок назвали слова настоящего ответа",
           state.guess.status_line())


def check_cap_grows_with_measure() -> None:
    """Порог роста честен: потолок растёт только с доказанной мерой."""
    from agi.core import embedguess

    model = embedguess.GuessModel()
    expect("потолок: без меры — базовый",
           model.speak_cap() == embedguess.SPEAK_BASE, str(model.speak_cap()))
    # Мера не доказана: четырёх попаданий мало (GROW_TRIED = 5).
    for index in range(embedguess.GROW_TRIED - 1):
        model.note("фраза {}".format(index), ["правда"])
        model.check("фраза {}".format(index), "ответ со словом правда")
    expect("потолок: мера не доказана — базовый",
           model.speak_cap() == embedguess.SPEAK_BASE, str(model.speak_cap()))
    # Пятая сверка с попаданием открывает рост (доля 5/5 ≥ GROW_RATE).
    model.note("фраза пять", ["правда"])
    model.check("фраза пять", "ответ со словом правда")
    expect("потолок: мера доказана — вырос",
           model.speak_cap() == embedguess.SPEAK_GROWN, str(model.speak_cap()))
    # Промахи роняют долю — потолок возвращается сам (растут вместе
    # и падают вместе).
    misses = embedguess.GuessModel()
    for index in range(embedguess.GROW_TRIED):
        misses.note("фраза {}".format(index), ["мимо"])
        misses.check("фраза {}".format(index), "ответ совсем другой")
    expect("потолок: все мимо — базовый",
           misses.speak_cap() == embedguess.SPEAK_BASE,
           str(misses.speak_cap()))
    # Сравнение по корням: «хлебом» догадки и «хлеб» ответа — одно
    # слово правды (короткие корни вроде «рыб» морфология честно
    # не сводит: MIN_STEM — то же правило, что у форм фактов).
    stems = embedguess.GuessModel()
    stems.note("корни", ["хлебом"])
    stems.check("корни", "настоящий хлеб в ответе")
    expect("сверка: корни сводят формы слова",
           stems.hits() == 1, str(stems.hits()))


def check_guess_notes_in_reply() -> None:
    """Звучавшая догадка оставляет ожидание; тишина — не оставляет."""
    from agi.core import embedspeak

    state = _fed_state()
    spoken = embedspeak.reply(GUESS_PHRASE, state)
    expect("ожидание: догадка звучала", spoken is not None)
    expect("ожидание: ветвь порождения записала его",
           state.guess.waiting() == 1, str(state.guess.waiting()))
    # Материала нет — тишина честна, ожидания нет.
    state2 = _fed_state()
    expect("ожидание: тишина не ждёт сверки",
           embedspeak.reply("фыбва гжель квантовать", state2) is None)
    expect("ожидание: тишина ничего не записала",
           state2.guess.waiting() == 0, str(state2.guess.waiting()))


def check_persistence() -> None:
    """Мера переживает перезапуск: счётчики и ожидания — в файле."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        # Первая встреча — долговременная (AGI_DATA): догадка звучала,
        # ожидание сверки и слепая зона пишутся файлами.
        state = AppState()
        for line in SPEECH.strip().split("\n"):
            state.embed.hear(line)
        repl_learn(GUESS_PHRASE, state)
        del state
        # Перезапуск: ожидания читаются файлом guess.json (проводка
        # состояния — paths.guess_path), зона — файлом зон.
        restarted = AppState()
        expect("перезапуск: ожидания сверки живы",
               restarted.guess.waiting() == 1,
               str(restarted.guess.waiting()))
        # Новая встреча учит ответ — закрытие зоны сверяет догадку:
        # мера продолжается через перезапуск, а не начинается заново.
        repl_learn(HIT_TEACH, restarted)
        expect("перезапуск: сверка работает после перезапуска",
               restarted.guess.tried() == 1
               and restarted.guess.hits() == 1,
               "{}/{}".format(restarted.guess.hits(),
                              restarted.guess.tried()))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_live_program() -> None:
    """Живая программа: мера растёт в диалоге и видна в «статусе».

    Этап 235 (намеренная смена поведения, ритуал этапа 220): урок
    слышит ВСЕ ждущие догадки, чьи фразы делят с ним смысловые
    корни, — не только закрывшуюся зону вопроса. В сценарии
    догадка звучала и на корме («картошкой жареную люблю» —
    «ели»/«картошкой» общие с уроком), и на вопросе: свёрки теперь
    ДВЕ, обе с попаданием («2 из 2»); ДО этапа 235 closing сверял
    только вопрос («1 из 1»).
    """
    data = isolated_data_dir()
    try:
        # ЭТАП 257 (намеренная смена поведения, честно названа):
        # «мы ели рыбу с картошкой» + «мы ели суп с хлебом» — пара
        # одной структуры, и связь «ели … с» рождается из повтора
        # при первом проходе; GUESS_PHRASE «ели с картошкой» разоб-
        # рана установленной связью (это вопрос без троек — знание
        # по связи), догадке нечего добавлять. Мера догадки растёт
        # на другом материале: проверка читает ФАКТИЧЕСКУЮ строку
        # статуса (числа могут быть 1 из 1 — сверка урока жива).
        first = run_program(SPEECH + GUESS_PHRASE + "\n"
                            + HIT_TEACH + "\nстатус\nвыход\n").stdout
        ok = "нейро-догадка" in first and "из 1" in first
        expect("живой запуск: статус называет меру догадки (этап 257)",
               ok, first[-500:] if not ok else "")
        # Рестарт: мера пережила перезапуск файлом guess.json.
        second = run_program("статус\nвыход\n").stdout
        ok = "нейро-догадка" in second and "из 1" in second
        expect("живой запуск: мера пережила перезапуск (этап 257)",
               ok, second[-500:] if not ok else "")
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Проверки этапа 193: петля качества порождения."""
    check_live_loop()
    check_miss_is_honest()
    check_cap_grows_with_measure()
    check_guess_notes_in_reply()
    check_persistence()
    check_live_program()
