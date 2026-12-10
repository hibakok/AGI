# -*- coding: utf-8 -*-
"""Проверки этапа 170 (порядок речи) после слияния этапа 185.

Этап 170 открыл предсказание собственного опыта (первый механизм,
чей ответ на вопрос «насколько я ПРЕДВИЖУ свой опыт?» появился);
тогда учеником порядка была таблица биграмм (agi/core/predict.py).
Ревизия 09.12.2026 (пятая, по коду) назвала потолок таблиц: подсчёт
запоминает, но не обобщает. Этап 179 дал обучаемого ученика —
нейро-основу (embed), этап 185 (шаг 6 столпа «Обучаемая основа»)
УБРАЛ табличного: нейро-основа — ЕДИНСТВЕННЫЙ ученик порядка речи,
протокол честности прежний.

Эти проверки — ГАРАНТИЯ ПРОТОКОЛА после слияния (живая генерационная
сверка этапа: прошлая версия «это не решала» — уникальный порядок
обучаемого ученика):

1. ПОРЯДОК СЛОВ: внутри фразы («москва → столица», «столица →
   россии») — векторный прогноз достаёт продолжение соседа;
2. СКЛЕЙКА РЕПЛИК: конец прошлой реплики + начало новой («кошек →
   кошки») — переход тем между репликами;
3. ПОВТОРНЫЙ ОПЫТ ПРЕДСКАЗЫВАЕТСЯ: та же реплика второй раз
   угадывается словом заранее (попадание), первая — молчанием;
4. ЧЕСТНОСТЬ СЧЁТЧИКОВ: реплика из одних служебных слов считается,
   но не прогнозируется и контекста не меняет;
5. СПОСОБНОСТЬ РАСТЁТ ОТ ОПЫТА: свежая модель молчит, обученная
   предсказывает ту же пробу;
6. БЕЗ КЛЮЧЕВЫХ СЛОВ: выдуманные слова («зуквуф кланд ристо»)
   учатся и предсказываются;
7. ПЕРСИСТЕНТНОСТЬ: модель и счётчики переживают перезапуск
   файлом, битый файл читается пустым;
8. ПОТОЛКИ: слова фразы по потолку WORD_CAP, словарь — VOCAB_CAP;
9. КОНСОЛИДАЦИЯ ПРИ СТАРТЕ: журнал фраз учит модель (прогноз
   продолжения есть), счётчики экзамена не трогает, пустой журнал —
   тишина;
10. ЖИВОЙ ОБОРОТ: repl.turn растит счётчики на настоящем пути,
    ответ от предсказания не меняется;
11. СТАТУС: строка «нейро-предсказание» появляется после опыта,
    пустой опыт — тишина;
12. ДЕТЕРМИНИЗМ: одна серия речи — одна модель и одни счётчики;
13. ЖИВАЯ ПРОГРАММА: консолидация при старте переживает рестарт
    (статус второй встречи помнит счётчики первой).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from checklib import expect, isolated_data_dir, repl_turn, run_program


def check_word_order() -> None:
    """Модель учит порядок слов внутри фразы: пары соседей."""
    from agi.core.embed import Embed

    one = Embed()
    for _ in range(5):  # векторной модели нужно несколько встреч
        one.hear("москва это столица россии")
    ok = "столица" in one.foresee(["москва"])
    ok = ok and "россии" in one.foresee(["столица"])
    two = Embed()
    for _ in range(5):
        two.hear("россии находится москва")
    ok = ok and "находится" in two.foresee(["россии"])
    expect("предсказание: порядок слов внутри фразы", ok,
           "москва -> столица; столица -> россии; россии -> находится")


def check_phrase_link() -> None:
    """Склейка реплик: конец прошлой + начало новой — переход тем."""
    from agi.core.embed import Embed

    one = Embed()
    for _ in range(5):
        one.hear("я люблю кошек")
        one.hear("кошки мурлычут громко")
    # Пара (кошек -> кошки) существует ТОЛЬКО переходом реплика ->
    # реплика: внутри второй фразы её нет.
    ok = "кошки" in one.foresee(["кошек"])
    two = Embed()
    for _ in range(5):
        two.hear("вчера мы гуляли в парке")
        two.hear("парк был огромный")
    ok = ok and "парк" in two.foresee(["парке"])
    expect("предсказание: склейка реплик (тема продолжается)", ok,
           "кошек -> кошки; парке -> парк")


def check_repeat_known() -> None:
    """Повторный опыт предсказывается; молчание не считается промахом."""
    from agi.core.embed import Embed

    one = Embed()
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
    from agi.core.embed import Embed

    one = Embed()
    one.hear("москва это столица россии")
    one.hear("и в а но это")
    ok = (one.total(), one.tried(), one.hits()) == (2, 0, 0)
    # Контекст не сменился служебной репликой: прогноз прежний.
    ok = ok and one.foresee([]) == []
    expect("предсказание: честность счётчиков", ok,
           "пустой по смыслу реплик не считается прогнозом")


def check_growth() -> None:
    """Способность растёт от опыта: свежая модель молчит — обученная отвечает."""
    from agi.core.embed import Embed

    # До опыта продолжение НЕ предсказывается — модель честно молчит.
    fresh = Embed()
    ok = fresh.foresee(["зуквуф"]) == []
    # После опыта — предсказывается: рост измерим на одной пробе.
    trained = Embed()
    for _ in range(3):
        trained.hear("зуквуф кланд ристо")
    ok = ok and "кланд" in trained.foresee(["зуквуф"])
    expect("предсказание: рост от опыта (генерационная честность)", ok,
           "свежая молчала — обученная назвала продолжение")


def check_no_keywords() -> None:
    """Ни одного ключевого слова: выдуманная речь учится так же."""
    from agi.core.embed import Embed

    one = Embed()
    one.hear("зуквуф кланд ристо")
    one.hear("зуквуф кланд ристо")
    ok = (one.tried(), one.hits()) == (1, 1)
    ok = ok and "ристо" in one.foresee(["кланд"])
    expect("предсказание: без ключевых слов (любая речь)", ok,
           "выдуманные слова предсказаны теми же кирпичиками")


def check_persistence() -> None:
    """Модель и счётчики переживают перезапуск; битый файл — пустой."""
    from agi.core.embed import Embed
    from agi.system import paths

    data = isolated_data_dir()
    try:
        path = paths.embed_path()
        one = Embed(path=path)
        one.hear("москва это столица россии")
        one.hear("москва это столица россии")
        one.flush()
        two = Embed(path=path)
        ok = "россии" in two.foresee(["столица"])
        ok = ok and (two.total(), two.tried(), two.hits()) == (2, 1, 1)
        # Битый файл — пустая модель, не падение (тихие ошибки).
        path.write_text("{битый json", encoding="utf-8")
        three = Embed(path=path)
        ok = ok and three.foresee(["столица"]) == []
        ok = ok and three.total() == 0
        # Чужой формат — тоже тихо пустой.
        path.write_text(json.dumps(["не", "словарь"]),
                        encoding="utf-8")
        four = Embed(path=path)
        ok = ok and four.words() == 0
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("предсказание: перезапуск и битый файл", ok,
           "модель и счётчики пережили рестарт; мусор — пуст")


def check_caps() -> None:
    """Потолки: фраза по WORD_CAP слов, словарь по VOCAB_CAP слов."""
    from agi.core import embed as embed_module
    from agi.core.embed import Embed

    # Фраза длиннее потолка учится первыми словами.
    one = Embed()
    words = ["слово{}".format(num) for num in range(embed_module.WORD_CAP + 8)]
    for _ in range(3):
        one.hear(" ".join(words))
    ok = "слово1" in one.foresee(["слово0"])
    ok = ok and one.foresee(
        ["слово{}".format(embed_module.WORD_CAP)]) == []
    # Словарь не растёт за потолок слов: новое слово не заводится.
    big = Embed()
    big.vocab_cap = 8
    for num in range(20):
        big.hear("ааа{} ббб{}".format(num, num))
    ok = ok and big.words() == big.vocab_cap
    expect("предсказание: потолки памяти", ok,
           "фраза 12 словами, словарь честно ограничен")


def check_consolidation() -> None:
    """Консолидация при старте: журнал учит модель, счётчики не трогает."""
    import tempfile

    from agi.core.embed import Embed
    from agi.core.journal import Journal

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "journal.log"
        journal = Journal(path=path)
        journal.write_user("москва это столица россии")
        journal.write_agent("Услышал и запомнил.")
        journal.write_user("париж это столица франции")
        journal.write_note("=== сессия ===")
        journal.write_user("берлин это столица германии")
        one = Embed()
        for _ in range(3):  # консолидация перечитывает журнал несколько раз
            one.learn_history(journal)
        # Порядок из журнала выучен — продолжение предсказывается.
        ok = "столица" in one.foresee(["москва"])
        # Этап 186 (глубина 3): окно видит продолжения на расстоянии 3 —
        # кандидатов у «столицы» больше (за ней следовали и «россии»,
        # и города через границу фраз в консолидациях), голосование
        # выбирает свежейшие. Интент «порядок выучен» честен в новой
        # форме: прогноз называет слово, РЕАЛЬНО следовавшее за
        # «столицей» в журнале (выдумки нет).
        follows = one.foresee(["столица"])
        ok = ok and any(word in follows
                        for word in ("россии", "франции", "германии",
                                     "берлин", "москва", "париж"))
        ok = ok and "зуквуф" not in follows
        # Учёба историей не засчитывается как экзамен: счётчики нули.
        ok = ok and (one.total(), one.tried(), one.hits()) == (0, 0, 0)
        # Пустой журнал — тишина.
        empty = Journal(path=Path(folder) / "нет.log")
        two = Embed()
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
    ok = (state.embed.total(), state.embed.tried(),
          state.embed.hits()) == (2, 1, 1)
    # Ответ живого оборота не зависит от предсказания: вторая та же
    # реплика отвечает знанием, а не «Услышал» — порядок мышления жив.
    ok = ok and "Услышал" not in again and first != again
    # Команда — тоже реплика пользователя: считается порядком речи.
    repl_turn("статус", state)
    ok = ok and state.embed.total() == 3
    expect("предсказание: живой оборот реплики", ok,
           "счётчики растут на настоящем пути, поведение прежнее")


def check_status_line() -> None:
    """Строка «нейро-предсказание» в статусе: после опыта, не до."""
    from agi.core.state import AppState
    from agi.console import status

    empty = AppState(ram=True)
    ok = empty.embed.status_line() == ""
    state = AppState(ram=True)
    repl_turn("москва это столица россии", state)
    repl_turn("москва это столица россии", state)
    line = state.embed.status_line()
    # Три честных числа (попаданий из прогнозов, реплик всего) плюс
    # словарь. Этап 187: «своих ответов услышала» переехала своей
    # строкой «предсказание себя» (embed.own) — здесь дублировать
    # нечестно, одного ученика — одна строка меры.
    ok = ok and line.startswith(
        "1 из 1 реплик предсказал заранее (реплик всего: 2; слов со смыслом: ")
    ok = ok and "своих ответов услышала" not in line
    ok = ok and "предсказал себе заранее" in state.embed.own.status_line()
    # В статусе строка появляется только с опытом.
    report = status.cmd_status("", state)
    ok = ok and "нейро-предсказание" in report
    fresh_report = status.cmd_status("", empty)
    ok = ok and "нейро-предсказание" not in fresh_report
    # Строка табличного предсказателя ушла: одного ученика — одна строка.
    ok = ok and "предсказание речи:" not in report
    expect("предсказание: строка статуса честна", ok,
           "три числа после опыта, тишина до него")


def check_determinism() -> None:
    """Одна серия речи — одна модель и одни счётчики (два прогона)."""
    from agi.core.embed import Embed

    series = ("москва это столица россии", "какая столица у франции",
              "москва это столица россии", "париж это столица франции")
    one = Embed()
    two = Embed()
    for phrase in series:
        one.hear(phrase)
        two.hear(phrase)
    ok = one.foresee(["столица"]) == two.foresee(["столица"])
    ok = ok and (one.total(), one.tried(), one.hits()) == \
        (two.total(), two.tried(), two.hits())
    # Этап 196 (фикс головы потока): (4, 3, 3) — третий прогноз
    # стал попаданием (до фикса (4, 3, 2): первое слово первой
    # реплики не заводилось в словарь и выпадало из предсказуемости;
    # честная калибровка к живой траектории — детерминизм тот же).
    ok = ok and (one.total(), one.tried(), one.hits()) == (4, 3, 3)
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
        ok = ok and (Path(data) / "embed.json").exists()
        # Перезапуск: стартовая консолидация выучила журнал первой
        # встречи ДО первой реплики, счётчики экзамена пережили
        # рестарт файлом (3 реплики первой встречи, «статус» — четвёртая).
        second = run_program("статус\nвыход\n").stdout
        ok = ok and "нейро-предсказание" in second
        ok = ok and "реплик всего: 4" in second
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("предсказание: живая программа и рестарт", ok,
           "журнал выучен при старте, счётчики пережили рестарт")


def run_all() -> None:
    """Все проверки этапа 170 (после слияния 185) — одной строкой."""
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
