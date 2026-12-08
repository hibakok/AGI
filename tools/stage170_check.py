# -*- coding: utf-8 -*-
"""Проверки этапа 170 (предсказатель опыта: способность, растущая от опыта).

Ревизия 08.12.2026 (тридцатая сессия, по коду): главный механизм,
которого в программе не было, — предсказание собственного опыта.
Весь разум — фиксированная цепочка рукописных ветвей (mind), опыт
кладёт строки и веса, но ни один механизм не отвечает на вопрос
«насколько я ПРЕДВИЖУ свой опыт?» и не растёт от ошибки предсказания.
Развитие с этапа 150 шло волнами новых рукописных ветвей — мера R20
(генерационная сверка) мерила работу разработчика между версиями,
а не рост программы в рантайме. Разрыв 7 разбора (docs/Критический
разбор.md).

Этап 170 закрывает начало разрыва (новый модуль agi/core/predict.py):

- ПЕРЕД репликой — честный прогноз её смысловых слов из контекста
  прошлой речи (порядок слов, выученный биграммами, включая переход
  «реплика → реплика»);
- ПОСЛЕ — сверка с пришедшей репликой, счётчики трёх честных чисел
  (реплик всего, прогнозов, попаданий);
- при старте — консолидация: журнал прошлых встреч учит модель тем же
  кирпичиком порядка, что и живая реплика (прошлая речь — учёба,
  не экзамен);
- ни одного ключевого слова: модель учит ЛЮБОЙ речи — выдуманные
  слова учатся так же, как русские (проверка есть ниже);
- ответ реплики прогноз не меняет: мера растёт тихо, поведение
  прежнее (золото и фаззинг живут без правок).

Что проверяется:

1. ПОРЯДОК СЛОВ: внутри фразы пары соседей («москва → столица»);
2. СКЛЕЙКА РЕПЛИК: конец прошлой реплики + начало новой («кошек →
   кошки») — переход тем между репликами;
3. ПОВТОРНЫЙ ОПЫТ ПРЕДСКАЗЫВАЕТСЯ: та же реплика второй раз
   угадывается словом заранее (попадание), первая — молчанием
   (пустой прогноз не считается ни попаданием, ни промахом);
4. ЧЕСТНОСТЬ СЧЁТЧИКОВ: реплика из одних служебных слов считается,
   но не прогнозируется и контекста не меняет;
5. СПОСОБНОСТЬ РАСТЁТ ОТ ОПЫТА (генерационная честность): свежая
   модель молчит, обученная предсказывает ту же пробу — «прошлая
   версия этого не решала» в масштабе рантайма;
6. БЕЗ КЛЮЧЕВЫХ СЛОВ: выдуманные слова («зуквуф кланд ристо»)
   учатся и предсказываются теми же кирпичиками;
7. ПЕРСИСТЕНТНОСТЬ: модель и счётчики переживают перезапуск
   файлом, битый файл читается пустым;
8. ПОТОЛКИ: слова фразы по потолку WORD_CAP, модель — MODEL_CAP
   (память конечна на среднем ПК);
9. КОНСОЛИДАЦИЯ ПРИ СТАРТЕ: журнал фраз учит модель (прогноз
   продолжения есть), счётчики экзамена не трогает, пустой журнал —
   тишина;
10. ЖИВОЙ ОБОРОТ: repl.turn растит счётчики на настоящем пути,
    ответ от предсказания не меняется;
11. СТАТУС: строка «предсказание речи» появляется после опыта,
    пустой опыт — тишина;
12. ДЕТЕРМИНИЗМ: одна серия речи — одна модель и одни счётчики.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from checklib import expect, isolated_data_dir, repl_turn, run_program


def check_word_order() -> None:
    """Модель учит порядок слов внутри фразы: пары соседей."""
    from agi.core.predict import Predictor

    one = Predictor()
    one.hear("москва это столица россии")
    ok = one.foresee(["москва"]) == ["столица"]
    ok = ok and one.foresee(["столица"]) == ["россии"]
    two = Predictor()
    two.hear("россии находится москва")
    ok = ok and two.foresee(["россии"]) == ["находится"]
    expect("предсказание: порядок слов внутри фразы", ok,
           "москва -> столица; столица -> россии; россии -> находится")


def check_phrase_link() -> None:
    """Склейка реплик: конец прошлой + начало новой — переход тем."""
    from agi.core.predict import Predictor

    one = Predictor()
    one.hear("я люблю кошек")
    one.hear("кошки мурлычут громко")
    # Пара (кошек -> кошки) существует ТОЛЬКО переходом реплика ->
    # реплика: внутри второй фразы её нет.
    ok = one.foresee(["кошек"]) == ["кошки"]
    two = Predictor()
    two.hear("вчера мы гуляли в парке")
    two.hear("парк был огромный")
    ok = ok and two.foresee(["парке"]) == ["парк"]
    expect("предсказание: склейка реплик (тема продолжается)", ok,
           "кошек -> кошки; парке -> парк")


def check_repeat_known() -> None:
    """Повторный опыт предсказывается; молчание не считается промахом."""
    from agi.core.predict import Predictor

    one = Predictor()
    one.hear("москва это столица россии")
    ok = (one.total(), one.tried(), one.hits()) == (1, 0, 0)
    one.hear("москва это столица россии")
    ok = ok and (one.total(), one.tried(), one.hits()) == (2, 1, 1)
    # Та же проба через чистый foresee: слово известно заранее.
    ok = ok and "россии" in one.foresee(["столица"])
    expect("предсказание: повторная реплика угадана словом", ok,
           "вторая та же реплика — попадание; первая — молчание")


def check_counters_honesty() -> None:
    """Служебная реплика считается, но не прогнозируется и не учит."""
    from agi.core.predict import Predictor

    one = Predictor()
    one.hear("москва это столица россии")
    one.hear("и в а но это")
    ok = (one.total(), one.tried(), one.hits()) == (2, 0, 0)
    # Контекст не сменился служебной репликой: прогноз прежний.
    ok = ok and one.foresee(["столица"]) == ["россии"]
    ok = ok and one.foresee([]) == []
    expect("предсказание: честность счётчиков", ok,
           "пустой по смыслу реплик не считается прогнозом")


def check_growth() -> None:
    """Способность растёт от опыта: свежая модель молчит — обученная отвечает."""
    from agi.core.predict import Predictor

    # До опыта продолжение НЕ предсказывается — модель честно молчит.
    fresh = Predictor()
    ok = fresh.foresee(["зуквуф"]) == []
    # После опыта — предсказывается: рост измерим на одной пробе.
    trained = Predictor()
    trained.hear("зуквуф кланд ристо")
    ok = ok and trained.foresee(["зуквуф"]) == ["кланд"]
    # И на серии: чем больше повторов опыта, тем твёрже прогноз.
    for _ in range(3):
        trained.hear("зуквуф кланд ристо")
    ok = ok and trained.foresee(["зуквуф"]) == ["кланд"]
    expect("предсказание: рост от опыта (генерационная честность)", ok,
           "свежая молчала — обученная назвала продолжение")


def check_no_keywords() -> None:
    """Ни одного ключевого слова: выдуманная речь учится так же."""
    from agi.core.predict import Predictor

    one = Predictor()
    one.hear("зуквуф кланд ристо")
    one.hear("зуквуф кланд ристо")
    ok = (one.tried(), one.hits()) == (1, 1)
    ok = ok and one.foresee(["кланд"]) == ["ристо"]
    expect("предсказание: без ключевых слов (любая речь)", ok,
           "выдуманные слова предсказаны теми же кирпичиками")


def check_persistence() -> None:
    """Модель и счётчики переживают перезапуск; битый файл — пустой."""
    from agi.core.predict import Predictor
    from agi.system import paths

    data = isolated_data_dir()
    try:
        path = paths.predict_path()
        one = Predictor(path=path)
        one.hear("москва это столица россии")
        one.hear("москва это столица россии")
        two = Predictor(path=path)
        ok = two.foresee(["столица"]) == ["россии"]
        ok = ok and (two.total(), two.tried(), two.hits()) == (2, 1, 1)
        # Битый файл — пустая модель, не падение (тихие ошибки).
        path.write_text("{битый json", encoding="utf-8")
        three = Predictor(path=path)
        ok = ok and three.foresee(["столица"]) == []
        ok = ok and three.total() == 0
        # Чужой формат — тоже тихо пустой.
        path.write_text(json.dumps(["не", "словарь"]),
                         encoding="utf-8")
        four = Predictor(path=path)
        ok = ok and four.words() == 0
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("предсказание: перезапуск и битый файл", ok,
           "модель и счётчики пережили рестарт; мусор — пуст")


def check_caps() -> None:
    """Потолки: фраза по WORD_CAP слов, модель по MODEL_CAP слов."""
    from agi.core import predict as predict_module
    from agi.core.predict import Predictor

    # Фраза длиннее потолка учится первыми словами.
    one = Predictor()
    words = ["слово{}".format(num) for num in range(predict_module.WORD_CAP + 8)]
    one.hear(" ".join(words))
    ok = one.foresee(["слово0"]) == ["слово1"]
    ok = ok and one.foresee(["слово{}".format(predict_module.WORD_CAP)]) == []
    # Модель не растёт за потолок слов: новое слово не заводится.
    big = Predictor()
    first = "ааа0 ббб0"
    for num in range(predict_module.MODEL_CAP + 10):
        big.hear("ааа{} ббб{}".format(num, num))
    ok = ok and big.words() == predict_module.MODEL_CAP
    expect("предсказание: потолки памяти", ok,
           "фраза 12 словами, модель 8192 словами")


def check_consolidation() -> None:
    """Консолидация при старте: журнал учит модель, счётчики не трогает."""
    import tempfile

    from agi.core.journal import Journal
    from agi.core.predict import Predictor

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "journal.log"
        journal = Journal(path=path)
        journal.write_user("москва это столица россии")
        journal.write_agent("Услышал и запомнил.")
        journal.write_user("париж это столица франции")
        journal.write_note("=== сессия ===")
        journal.write_user("берлин это столица германии")
        one = Predictor()
        one.learn_history(journal)
        # Порядок из журнала выучен — продолжения предсказываются
        # (равные веса — алфавит, детерминизм).
        ok = one.foresee(["столица"]) == ["германии", "россии", "франции"]
        ok = ok and one.foresee(["москва"]) == ["столица"]
        # Учёба историей не засчитывается как экзамен: счётчики нули.
        ok = ok and (one.total(), one.tried(), one.hits()) == (0, 0, 0)
        # Пустой журнал — тишина.
        empty = Journal(path=Path(folder) / "нет.log")
        two = Predictor()
        two.learn_history(empty)
        ok = ok and two.foresee(["столица"]) == []
    expect("предсказание: консолидация журналом при старте", ok,
           "история учит порядок, экзамен остаётся живым")


def check_live_turn() -> None:
    """Живой оборот repl.turn: счётчики растут, ответ не меняется."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = repl_turn("москва это столица россии", state)
    again = repl_turn("москва это столица россии", state)
    ok = (state.predict.total(), state.predict.tried(),
          state.predict.hits()) == (2, 1, 1)
    # Ответ живого оборота не зависит от предсказания: вторая та же
    # реплика отвечает знанием, а не «Услышал» — порядок мышления жив.
    ok = ok and "Услышал" not in again and first != again
    # Команда — тоже реплика пользователя: считается порядком речи.
    repl_turn("статус", state)
    ok = ok and state.predict.total() == 3
    expect("предсказание: живой оборот реплики", ok,
           "счётчики растут на настоящем пути, поведение прежнее")


def check_status_line() -> None:
    """Строка «предсказание речи» в статусе: после опыта, не до."""
    from agi.core.state import AppState
    from agi.console import status

    empty = AppState(ram=True)
    ok = empty.predict.status_line() == ""
    state = AppState(ram=True)
    repl_turn("москва это столица россии", state)
    repl_turn("москва это столица россии", state)
    ok = ok and state.predict.status_line() == \
        "1 из 1 реплик предсказал заранее (реплик всего: 2)"
    # В статусе строка появляется только с опытом.
    report = status.cmd_status("", state)
    ok = ok and "предсказание речи" in report
    fresh_report = status.cmd_status("", empty)
    ok = ok and "предсказание речи" not in fresh_report
    expect("предсказание: строка статуса честна", ok,
           "три числа после опыта, тишина до него")


def check_determinism() -> None:
    """Одна серия речи — одна модель и одни счётчики (два прогона)."""
    from agi.core.predict import Predictor

    series = ("москва это столица россии", "какая столица у франции",
              "москва это столица россии", "париж это столица франции")
    one = Predictor()
    two = Predictor()
    for phrase in series:
        one.hear(phrase)
        two.hear(phrase)
    ok = one.foresee(["столица"]) == two.foresee(["столица"])
    ok = ok and (one.total(), one.tried(), one.hits()) == \
        (two.total(), two.tried(), two.hits())
    ok = ok and (one.total(), one.tried(), one.hits()) == (4, 3, 2)
    expect("предсказание: детерминизм", ok,
           "два прогона одной серии — один ответ")


def check_live_program() -> None:
    """Живая программа: консолидация при старте переживает рестарт."""
    data = isolated_data_dir()
    try:
        first = run_program(
            "москва это столица россии\nмосква это столица россии\n"
            "выход\n").stdout
        ok = "Услышал" in first
        ok = ok and (Path(data) / "predict.json").exists()
        # Перезапуск: стартовая консолидация выучила журнал первой
        # встречи ДО первой реплики, счётчики экзамена пережили
        # рестарт файлом (3 реплики первой встречи, «статус» — четвёртая).
        second = run_program("статус\nвыход\n").stdout
        ok = ok and "предсказание речи" in second
        ok = ok and "реплик всего: 4" in second
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("предсказание: живая программа и рестарт", ok,
           "журнал выучен при старте, счётчики пережили рестарт")


def run_all() -> None:
    """Все проверки этапа 170 — одной строкой для tools/selfcheck.py."""
    check_word_order()
    check_phrase_link()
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
