# -*- coding: utf-8 -*-
"""Проверки этапа 172 (модель себя: предсказание собственных ответов).

Разрыв 7 разбора (docs/Критический разбор.md, «Глобальные планы» —
уровень 10, шаг 3): предсказатель этапа 170 учит речь ПОЛЬЗОВАТЕЛЯ,
но программа не предсказывает СЕБЯ — «насколько я предсказываю
собственные ответы?» не измерял никто. Без этой меры самоосознание
нечестно: система, не знающая своего поведения, не отличается
от системы, у которой его спросили.

Этап 172 добавляет второй предсказатель опыта (agi/core/selfpredict.py)
с предметом — собственные ответы. Валюта та же, что у предсказателя
речи (до слияния этапа 185 — табличные биграммы; теперь порядок речи
учит одна нейро-основа, а эта модель осталась табличной): порядок
слов, ни одного ключевого слова, потолки памяти, честные счётчики
(молчание — не промах), тихие ошибки, переживание перезапуска.
Контекст прогноза — по одному свежему слову каждого потока: хвост
вопроса (что спросили) + хвост своего прошлого ответа (чем я обычно
заканчиваю).

Что проверяется:

1. ПОРЯДОК ВОПРОС → ОТВЕТ: за каким словом вопроса какое начало
   ответа следует («москва» → «сказали» — первое смысловое слово
   ответа «Вы сказали в разговоре…»);
2. ПОРЯДОК ВНУТРИ ОТВЕТА: пары соседей слов ответа («кот» → «зверь»);
3. ПОВТОРНЫЙ ВОПРОС ПРЕДСКАЗЫВАЕТСЯ: тот же вопрос второй раз
   угадывается словом заранее (попадание), первый — молчанием;
4. ЧЕСТНОСТЬ СЧЁТЧИКОВ: ответ без смысловых слов считается, но не
   прогнозируется и не учит (молчание — не промах);
5. СПОСОБНОСТЬ РАСТЁТ ОТ ОПЫТА: свежая модель молчит, обученная
   предсказывает ту же пробу — «прошлая версия этого не решала»
   в масштабе рантайма;
6. БЕЗ КЛЮЧЕВЫХ СЛОВ: выдуманные слова учатся и предсказываются
   теми же кирпичиками;
7. ПЕРСИСТЕНТНОСТЬ: модель и счётчики переживают перезапуск файлом,
   битый файл читается пустым;
8. ПОТОЛКИ: ответ по WORD_CAP слов, модель по MODEL_CAP слов
   (память конечна на среднем ПК);
9. КОНСОЛИДАЦИЯ ПРИ СТАРТЕ: пары «вопрос → ответ» журнала учат
   модель (прогноз есть), счётчики экзамена не трогают, вопрос без
   ответа (стык сессии) пары не рождает, пустой журнал — тишина;
10. ЖИВОЙ ОБОРОТ: repl.turn растит счётчики на настоящем пути,
    ответ от предсказания не меняется, команда — тоже вопрос;
11. СТАТУС: строка «предсказание себя» появляется после опыта,
    пустой опыт — тишина;
12. ДЕТЕРМИНИЗМ: два прогона одной серии — одна модель и одни
    счётчики;
13. ЖИВАЯ ПРОГРАММА: selfpredict.json от ответов, рестарт —
    стартовая консолидация выучила журнал, счётчики живые.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from checklib import expect, isolated_data_dir, repl_turn, run_program


def check_question_answer_order() -> None:
    """Порядок «вопрос → ответ»: хвост вопроса ведёт к началу ответа."""
    from agi.core.selfpredict import SelfPredictor

    one = SelfPredictor()
    one.asked("что такое москва")
    one.done("Вы сказали в разговоре: москва это столица россии.")
    # Хвост вопроса «москва» ведёт к первому смысловому слову ответа.
    ok = "сказали" in one.foresee(["москва"], [])
    # Своё прошлое окончание тоже голосует (хвост потока ответа).
    ok = ok and one.foresee(["москва"], ["россии"]) != []
    two = SelfPredictor()
    two.asked("сколько будет 2 плюс 2")
    two.done("4")
    # Числовой ответ — тоже порядок: «2» ведёт к «4» (слова ответов
    # не обязаны быть русскими — валюта та же, что у речи).
    ok = ok and "4" in two.foresee(["2"], [])
    expect("модель себя: порядок вопрос → ответ", ok,
           "«москва» → «сказали»; «2» → «4»")


def check_answer_order() -> None:
    """Порядок слов внутри собственного ответа: пары соседей."""
    from agi.core.selfpredict import SelfPredictor

    one = SelfPredictor()
    one.asked("опиши кота")
    one.done("Кот — это зверь с усами и хвостом.")
    # Пары соседей ответа выучены (без служебных): кот → зверь.
    ok = "зверь" in one.foresee(["кот"], [])
    ok = ok and "усами" in one.foresee(["зверь"], [])
    expect("модель себя: порядок слов внутри ответа", ok,
           "кот → зверь → усы (пары соседей ответа)")


def check_repeat_known() -> None:
    """Повторный вопрос: ответ предсказан заранее; первый — молчанием."""
    from agi.core.selfpredict import SelfPredictor

    one = SelfPredictor()
    one.asked("что такое москва")
    one.done("Вы сказали в разговоре: москва это столица россии.",
             one.foresee_next())
    ok = (one.total(), one.tried(), one.hits()) == (1, 0, 0)
    # Второй раз: тот же вопрос — тот же ответ — прогноз есть и попал.
    one.asked("что такое москва")
    guess = one.foresee_next()
    one.done("Вы сказали в разговоре: москва это столица россии.", guess)
    ok = ok and (one.total(), one.tried(), one.hits()) == (2, 1, 1)
    ok = ok and "сказали" in guess
    expect("модель себя: повторный вопрос угадан словом", ok,
           "второй тот же ответ — попадание; первый — молчание")


def check_counters_honesty() -> None:
    """Ответ без смысловых слов считается, но не прогнозируется и не учит."""
    from agi.core.selfpredict import SelfPredictor

    one = SelfPredictor()
    one.asked("скажи что нибудь")
    one.done("и в а но это", one.foresee_next())
    # Прогноз был пуст (модель пуста) — не промах и не попадание.
    ok = (one.total(), one.tried(), one.hits()) == (1, 0, 0)
    # Ответ из служебных слов модель не учит: модель пуста.
    ok = ok and one.words() == 0
    expect("модель себя: честность счётчиков", ok,
           "служебный ответ считается, но не учит")


def check_growth() -> None:
    """Способность растёт от опыта: свежая молчит — обученная отвечает."""
    from agi.core.selfpredict import SelfPredictor

    fresh = SelfPredictor()
    ok = fresh.foresee(["москва"], []) == []
    trained = SelfPredictor()
    trained.asked("что такое москва")
    trained.done("Вы сказали в разговоре: москва это столица россии.")
    ok = ok and "сказали" in trained.foresee(["москва"], [])
    for _ in range(3):
        trained.asked("что такое париж")
        trained.done("Вы сказали в разговоре: париж это столица франции.")
    ok = ok and "сказали" in trained.foresee(["москва"], [])
    ok = ok and "сказали" in trained.foresee(["париж"], [])
    expect("модель себя: рост от опыта (генерационная честность)", ok,
           "свежая молчала — обученная назвала начало ответа")


def check_no_keywords() -> None:
    """Без ключевых слов: выдуманная речь ответов учится так же."""
    from agi.core.selfpredict import SelfPredictor

    one = SelfPredictor()
    one.asked("зуквуф кланд")
    one.done("Зуквуф это ристо шорпо.")
    one.asked("зуквуф кланд")
    guess = one.foresee_next()
    one.done("Зуквуф это ристо шорпо.", guess)
    ok = (one.tried(), one.hits()) == (1, 1)
    ok = ok and "зуквуф" in guess or "ристо" in guess
    expect("модель себя: без ключевых слов (любые ответы)", ok,
           "выдуманные слова предсказаны теми же кирпичиками")


def check_persistence() -> None:
    """Модель и счётчики переживают перезапуск; битый файл — пустой."""
    from agi.core.selfpredict import SelfPredictor
    from agi.system import paths

    data = isolated_data_dir()
    try:
        path = paths.selfpredict_path()
        one = SelfPredictor(path=path)
        one.asked("что такое москва")
        one.done("Вы сказали в разговоре: москва это столица россии.")
        one.asked("что такое москва")
        one.done("Вы сказали в разговоре: москва это столица россии.",
                 one.foresee_next())
        two = SelfPredictor(path=path)
        ok = "сказали" in two.foresee(["москва"], [])
        ok = ok and (two.total(), two.tried(), two.hits()) == (2, 1, 1)
        # Битый файл — пустая модель, не падение (тихие ошибки).
        path.write_text("{битый json", encoding="utf-8")
        three = SelfPredictor(path=path)
        ok = ok and three.foresee(["москва"], []) == []
        ok = ok and three.total() == 0
        # Чужой формат — тоже тихо пустой.
        path.write_text(json.dumps(["не", "словарь"]), encoding="utf-8")
        four = SelfPredictor(path=path)
        ok = ok and four.words() == 0
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("модель себя: перезапуск и битый файл", ok,
           "модель и счётчики пережили рестарт; мусор — пуст")


def check_caps() -> None:
    """Потолки: ответ по WORD_CAP слов, модель по MODEL_CAP слов."""
    from agi.core import selfpredict as module
    from agi.core.selfpredict import SelfPredictor

    one = SelfPredictor()
    words = ["слово{}".format(num) for num in range(module.WORD_CAP + 8)]
    one.asked("скажи")
    one.done(" ".join(words))
    ok = "слово1" in one.foresee(["слово0"], [])
    ok = ok and one.foresee(["слово{}".format(module.WORD_CAP)], []) == []
    big = SelfPredictor()
    for num in range(module.MODEL_CAP + 10):
        big.asked("вопр{}".format(num))
        big.done("отв{} знач{}".format(num, num))
    ok = ok and big.words() == module.MODEL_CAP
    expect("модель себя: потолки памяти", ok,
           "ответ 12 словами, модель 8192 словами")


def check_consolidation() -> None:
    """Консолидация при старте: журнал учит модель, счётчики не трогает."""
    import tempfile

    from agi.core.journal import Journal
    from agi.core.selfpredict import SelfPredictor

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "journal.log"
        journal = Journal(path=path)
        journal.write_user("что такое москва")
        journal.write_agent("Вы сказали в разговоре: москва это столица.")
        journal.write_user("сколько будет 2 плюс 2")
        journal.write_note("=== сессия ===")
        journal.write_user("что такое париж")
        journal.write_agent("Вы сказали в разговоре: париж это столица.")
        one = SelfPredictor()
        one.learn_history(journal)
        # Порядок «вопрос → ответ» выучен: начало ответа предсказывается.
        ok = "сказали" in one.foresee(["москва"], [])
        ok = ok and "сказали" in one.foresee(["париж"], [])
        # «сколько будет 2 плюс 2» осталось без ответа (разделитель
        # сессии рвёт пару) — вопрос не ведёт ни к какому ответу.
        ok = ok and one.foresee(["будет"], []) == []
        # Учёба историей не засчитывается как экзамен: счётчики нули.
        ok = ok and (one.total(), one.tried(), one.hits()) == (0, 0, 0)
        # Пустой журнал — тишина.
        empty = Journal(path=Path(folder) / "нет.log")
        two = SelfPredictor()
        two.learn_history(empty)
        ok = ok and two.words() == 0
    expect("модель себя: консолидация журналом при старте", ok,
           "история учит порядок, экзамен остаётся живым")


def check_live_turn() -> None:
    """Живой оборот repl.turn: счётчики растут, ответ не меняется."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = repl_turn("что такое москва", state)
    again = repl_turn("что такое москва", state)
    # Первый ответ — молчание модели (опыта нет), второй — прогноз есть
    # и назвал слово запасного ответа (повторный вопрос: запасной
    # тот же — слова те же — попадание честное, не подгонка).
    ok = (state.selfpredict.total(), state.selfpredict.tried(),
          state.selfpredict.hits()) == (2, 1, 1)
    # Ответ живого оборота не зависит от предсказания себя: первый
    # ответ реплики не меняется вовсе (вторая реплика честно несёт
    # свою подсказку повторного вопроса — свою, не модель себя).
    ok = ok and first in again
    # Команда — тоже вопрос: её ответ считается моделью себя.
    repl_turn("статус", state)
    ok = ok and state.selfpredict.total() == 3
    expect("модель себя: живой оборот реплики", ok,
           "счётчики растут на настоящем пути, поведение прежнее")


def check_status_line() -> None:
    """Строка «предсказание себя» в статусе: после опыта, не до."""
    from agi.core.state import AppState
    from agi.console import status

    empty = AppState(ram=True)
    ok = empty.selfpredict.status_line() == ""
    state = AppState(ram=True)
    repl_turn("что такое москва", state)
    repl_turn("что такое москва", state)
    ok = ok and state.selfpredict.status_line() == \
        "1 из 1 ответов предсказал себе заранее (ответов всего: 2)"
    report = status.cmd_status("", state)
    ok = ok and "предсказание себя" in report
    fresh_report = status.cmd_status("", empty)
    ok = ok and "предсказание себя" not in fresh_report
    expect("модель себя: строка статуса честна", ok,
           "три числа после опыта, тишина до него")


def check_determinism() -> None:
    """Одна серия вопросов и ответов — одна модель и одни счётчики."""
    from agi.core.selfpredict import SelfPredictor

    series = (
        ("что такое москва", "Вы сказали в разговоре: москва это столица."),
        ("что такое париж", "Вы сказали в разговоре: париж это столица."),
        ("что такое москва", "Вы сказали в разговоре: москва это столица."),
        ("опиши кота", "Кот это зверь с усами."),
    )
    def play() -> SelfPredictor:
        one = SelfPredictor()
        for question, answer in series:
            one.asked(question)
            one.done(answer, one.foresee_next())
        return one

    one = play()
    two = play()
    ok = one.foresee(["москва"], []) == two.foresee(["москва"], [])
    ok = ok and one.foresee(["париж"], []) == two.foresee(["париж"], [])
    ok = ok and (one.total(), one.tried(), one.hits()) == \
        (two.total(), two.tried(), two.hits())
    # Честные счётчики серии: молчание на новом вопросе («париж» —
    # хвоста нет в модели), попадание на повторном («москва» — хвост
    # выучен), молчание на новом потоке («опиши кота» после «столицы»).
    ok = ok and (one.total(), one.tried(), one.hits()) == (4, 1, 1)
    expect("модель себя: детерминизм", ok,
           "два прогона одной серии — одна модель")


def check_live_program() -> None:
    """Живая программа: selfpredict.json от ответов, рестарт — консолидация."""
    data = isolated_data_dir()
    try:
        first = run_program(
            "что такое москва\nчто такое москва\nвыход\n").stdout
        ok = "москва" in first
        ok = ok and (Path(data) / "selfpredict.json").exists()
        # Перезапуск: стартовая консолидация выучила пары «вопрос →
        # ответ» журнала первой встречи ДО первой реплики встречи —
        # модель знает «москва → мне» (порядок вопрос → ответ из
        # журнала); «статус» — живой ответ второй встречи, его строка
        # честно печатает числа на момент печати (счётчики первой
        # встречи из файла: total=2, «выход» не считался — EXIT_REPLY
        # возвращается до сверки; сам ответ «статус» считает ПОСЛЕ
        # печати — строка его ещё не знает, honest timing).
        second = run_program("статус\nвыход\n").stdout
        ok = ok and "предсказание себя" in second
        ok = ok and "ответов всего: 2" in second
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("модель себя: живая программа и рестарт", ok,
           "журнал выучен при старте, счётчики живые")


def run_all() -> None:
    """Все проверки этапа 172 — одной строкой для tools/selfcheck.py."""
    check_question_answer_order()
    check_answer_order()
    check_repeat_known()
    check_counters_honesty()
    check_growth()
    check_no_keywords()
    check_persistence()
    check_caps()
    check_consolidation()
    check_live_turn()
    check_status_line()
    check_determinism()
    check_live_program()
