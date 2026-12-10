# -*- coding: utf-8 -*-
"""Проверки этапа 173 (модель ветвей) после слияния в нейро-основу (этап 188).

Разрыв 7 разбора (docs/Критический разбор.md): модель себя предсказывает
ПЕРВЫЕ СЛОВА ответа, но не ПРИЧИНУ — система не знает, КАКАЯ ВЕТВЬ её
мышления ответит через секунду. Слово — поверхность поведения, вид —
его источник; предсказание «какой ветвью я отвечу» — знание о
собственной структуре решений.

Этап 173 добавил модель ветвей таблицей переходов (branchpredict.py:
«слово вопроса -> {вид: вес}»). Этап 188 (шаг 6в столпа «Обучаемая
основа», остаток после этапов 185 и 187, ревизия 5 разбора: «таблица
запоминает, но не обобщает») слил её в нейро-основу — протокол с мерой
живёт в agi/core/branchmodel.py (embed.branch), ученик один: векторы,
градиентный шаг, общий словарь с речью и моделью себя. Переучивать
проверку заставил не каприз — протокол ЧЕСТНО изменился:

- контекст вида — ЦЕПОЧКА ВИДОВ «вид -> вид», слово вопроса в неё
  не входит: прямая пара «слово вопроса -> вид» тянула бы все
  спрашиваемые слова к малому кластеру видов (десятки токенов) —
  шаблонное загрязнение, живая проба этапа 187 («мороз» терял соседа
  «снег»); связь «вопрос -> ответ» остаётся у речи и модели себя;
- токены видов — пространство имён «вид:…» в ОБЩЕМ словаре:
  нормализация речи знаки срезает, коллизий нет; цепочка
  самозамкнута — токены не протекают ни в кандидаты прогнозов речи
  и себя, ни в соседей смысла (публичная поверхность фильтруется —
  embedwords);
- самопереход «вид -> тот же вид» (факт за фактом) — серия,
  настоящий порядок разговора, не тавтология: teach идёт series=True
  (прецедент — события этапа 174; речь повторы не учит).

Что проверяется:

1. ПРЕДСКАЗАНИЕ ВИДА: серия одинаковых причин учит цепочку — третья
   реплика угадывает вид заранее (первая — заводит слово, вторая —
   молчит и учит пару; молчание — не промах);
2. ВИД ИЗ ПРИЧИНЫ, НЕ ТЕКСТА: вид живого ответа берётся из причины
   (answerkind.kind), не из текста ответа; незнакомое начало — честное
   «прочее»;
3. УЧЁТ — НЕ ВЛИЯНИЕ: прогноз вида не меняет ответ и не выбирает
   ветвь (промах честен, поведение прежнее);
4. ЧЕСТНОСТЬ СЧЁТЧИКОВ: «прочее» считается ответом, но не учит и
   цепочку не двигает;
5. ИЗОЛЯЦИЯ ПРОСТРАНСТВА ИМЁН (главная новая честность): после
   живого оборота речь не получила ни одного внутреннего токена —
   словарь публичной поверхности (all_words), соседи смысла
   (neighbors) и разрешение корня (resolve) без «вид:…»; речь
   самопары по-прежнему не учит (series=False у hear);
6. СЛОВО ВОПРОСА НЕ УЧИТ ВИДУ: за вопросом «зуквуф» в индексе
   продолжений нет токенов видов (прогноз речи по слову вопроса не
   видит видов) — граница слияния живёт в коде, проверка держит её;
7. ПЕРСИСТЕНТНОСТЬ: модель и счётчики переживают перезапуск общим
   файлом embed.json (переходы — индекс продолжений, счётчики — поля
   «branch»); битый файл — пустая модель (тихие ошибки); после
   рестарта прогноз работает со второй реплики (переходы живы);
8. БЕЗ КОНСОЛИДАЦИИ ЖУРНАЛА: вид живёт только в живом обороте
   (журнал хранит текст, а не причину — без ключевых слов текст вида
   не выдаёт);
9. СЛОВАРЬ ВИДОВ (гигиена этапа 173): причины ветвей этапов 105–169
   получают свои виды; «почему» без пути — честное незнание;
10. ЖИВОЙ ОБОРОТ: repl.turn растит счётчики на настоящем пути,
    команда — тоже вопрос (её вид — «команда»), ответ не меняется;
11. СТАТУС: строка «предсказание ветви» после опыта, тишина до него;
12. ДЕТЕРМИНИЗМ: два прогона одной серии — одна модель и одни
    счётчики;
13. ЖИВАЯ ПРОГРАММА: счётчики в embed.json, рестарт — модель живая,
    своего файла у модели ветвей больше нет.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_turn, run_program


def check_kind_forecast() -> None:
    """Предсказание вида: серия одинаковых причин — третья угадана."""
    from agi.core.embed import Embed

    one = Embed()
    one.branch.done("факт из памяти «москва»", one.branch.foresee())
    one.branch.done("факт из памяти «москва»", one.branch.foresee())
    guess = one.branch.foresee()
    one.branch.done("факт из памяти «москва»", guess)
    # Первая реплика завела токен вида, вторая — выучила самопару
    # «факт -> факт» (серия, не тавтология), третья — угадана заранее.
    ok = (one.branch.total(), one.branch.tried(),
          one.branch.hits()) == (3, 1, 1)
    ok = ok and guess == ["факт"]
    expect("модель ветвей: предсказание вида", ok,
           "серия фактов — третья реплика угадана (первые — молчание)")


def check_reason_not_text() -> None:
    """Вид берётся из причины, не из текста ответа."""
    from agi.core.embed import Embed
    from agi.core.answerkind import kind

    # Текст ответа несёт «Вы сказали в разговоре», но причина —
    # запасная: вид честно «запасной» (без ключевых слов текста —
    # вид выдаёт только причина); незнакомое начало — «прочее».
    ok = kind("ничего не подошло — запасной ответ") == "запасной"
    ok = ok and kind("Вы сказали в разговоре: запасной") == "прочее"
    one = Embed()
    for _ in range(3):
        one.branch.done("ничего не подошло — запасной ответ",
                        one.branch.foresee())
    ok = ok and one.branch.foresee() == ["запасной"]
    expect("модель ветвей: вид из причины, не текста", ok,
           "текст не подменяет причину; чужое — «прочее»")


def check_no_influence() -> None:
    """Учёт — не влияние: прогноз вида не меняет ответ и ветвь."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Серия запасных ответов учит цепочку виду, после чего причина
    # меняется (урок): прогноз честно промахнулся, поведение то же.
    first = repl_turn("зуквуф", state)
    second = repl_turn("зуквуф", state)
    third = repl_turn("зуквуф кланд", state)
    b = state.embed.branch
    ok = b.total() == 3 and b.tried() == 1 and b.hits() == 1
    # Ответ не зависит от предсказания ветви: та же запасная ветвь.
    ok = ok and first.split(".")[0] == second.split(".")[0]
    ok = ok and third.split(".")[0] == second.split(".")[0]
    expect("модель ветвей: учёт — не влияние", ok,
           "прогноз не выбирает ветвь, промах честен")


def check_counters_honesty() -> None:
    """«Прочее» считается ответом, но не учит и не мерится."""
    from agi.core.embed import Embed

    one = Embed()
    one.branch.done("телепатия из ниоткуда", one.branch.foresee())
    one.branch.done("телепатия из ниоткуда", one.branch.foresee())
    ok = (one.branch.total(), one.branch.tried(),
          one.branch.hits()) == (2, 0, 0)
    # «Прочее» не двигает цепочку: видов в модели нет вовсе.
    ok = ok and one.branch.foresee() == []
    ok = ok and one.words() == 0
    expect("модель ветвей: честность счётчиков", ok,
           "«прочее» считается, но не учит")


def check_namespace_isolated() -> None:
    """Изоляция пространства имён: внутренние токены не протекают."""
    from agi.core.state import AppState
    from agi.console.repl import turn

    state = AppState(ram=True)
    turn("что такое москва", state)
    turn("что такое москва", state)
    turn("что такое москва", state)
    turn("москва это столица россии", state)
    embed = state.embed
    # Цепочка видов живёт (счётчики растут), но публичная поверхность
    # чиста: словарь, соседи, разрешение — без внутренних токенов.
    ok = embed.branch.total() >= 4
    ok = ok and all(":" not in word for word in embed.all_words())
    ok = ok and embed.resolve("москва") == "москва"
    for word in embed.all_words():
        row = embed.neighbors(word)
        # None — честное «смысла ещё мало» (порог MEANING_MEET):
        # соседей нет — протекать нечему; список — без токенов.
        ok = ok and (row is None or all(":" not in other for other in row))
    # Прогноз речи по слову вопроса не видит видов: кандидаты после
    # «москва» — слова речи, не токены ветвей.
    for word in ("москва", "зуквуф"):
        for other in embed.foresee([word]):
            ok = ok and ":" not in other
    # Речь самопары не учит (series=False у hear): повтор слова
    # подряд — тавтология разбора, не порядок смысла.
    state2 = AppState(ram=True)
    state2.embed.hear("море море море")
    ok = ok and state2.embed.seen("море") == 0
    expect("модель ветвей: пространство имён изолировано", ok,
           "«вид:…» не протекает в словарь, соседей и прогнозы речи")


def check_growth() -> None:
    """Способность растёт от опыта: свежая молчит — обученная отвечает."""
    from agi.core.embed import Embed

    fresh = Embed()
    ok = fresh.branch.foresee() == []
    trained = Embed()
    for _ in range(2):
        trained.branch.done("ваш урок «зуквуф»", trained.branch.foresee())
    ok = ok and trained.branch.foresee() == ["урок"]
    expect("модель ветвей: рост от опыта (генерационная честность)", ok,
           "свежая молчала — обученная назвала вид")


def check_persistence() -> None:
    """Модель и счётчики переживают перезапуск; битый файл — пустой."""
    from agi.core.embed import Embed
    from agi.system import paths

    data = isolated_data_dir()
    try:
        path = paths.embed_path()
        one = Embed(path=path)
        for _ in range(3):
            one.branch.done("факт из памяти «москва»",
                            one.branch.foresee())
        one.flush()
        two = Embed(path=path)
        # Счётчики пережили рестарт; хвост цепочки честно не хранится
        # (прецедент хвостов модели себя, этап 187) — первая реплика
        # молчит, вторая угадывает: ПЕРЕХОДЫ пережили рестарт сами
        # (индекс продолжений общий, embed.json).
        ok = (two.branch.total(), two.branch.tried(),
              two.branch.hits()) == (3, 1, 1)
        two.branch.done("факт из памяти «москва»", two.branch.foresee())
        guess = two.branch.foresee()
        two.branch.done("факт из памяти «москва»", guess)
        ok = ok and (two.branch.total(), two.branch.tried(),
                     two.branch.hits()) == (5, 2, 2)
        ok = ok and guess == ["факт"]
        # Битый файл — пустая модель, не падение (тихие ошибки).
        path.write_text("{битый json", encoding="utf-8")
        three = Embed(path=path)
        ok = ok and three.branch.foresee() == []
        ok = ok and three.branch.total() == 0
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("модель ветвей: перезапуск и битый файл", ok,
           "переходы и счётчики пережили рестарт; мусор — пуст")


def check_no_journal_consolidation() -> None:
    """Консолидации журнала НЕТ: текст ответа вида не выдаёт."""
    from agi.core.state import AppState

    # Журнал хранит текст, а не причину: консолидация по тексту была
    # бы ключевыми словами («Вы сказали» -> «из разговора») — честная
    # модель так не учит. У модели ветвей метода learn_history нет.
    state = AppState(ram=True)
    ok = not hasattr(state.embed.branch, "learn_history")
    expect("модель ветвей: без консолидации журнала", ok,
           "вид живёт только в живом обороте (журнал — текст, не причина)")


def check_dictionary() -> None:
    """Словарь видов: причины ветвей 105–169 получают свои виды."""
    from agi.core import answerkind

    cases = {
        "причина: вывод из 3 фактов: а + б": "причина: путь",
        "причины нет: знания не хватает": "причина: нет пути",
        "причина: прямой факт москва": "причина: прямой факт",
        "доказательство: вывод из 3 фактов": "доказательство: путь",
        "доказательства нет: знания не хватает": "доказательство: нет пути",
        "доказательство: прямой факт": "доказательство: прямой факт",
        "мнение о «кофе»: опора из опыта": "мнение",
        "летопись роста (12 событий)": "летопись",
        "разница себя по летописи роста": "летопись: разница",
        "журнал моих ответов (№2)": "журнал: мои ответы",
        "журнал разговора (темы)": "журнал: темы",
        "журнал разговора (№1)": "журнал",
        "ход в совместной партии": "ход в партии",
        "факт по обратной цепочке: слово в памяти": "факт: обратная цепочка",
        "изображения: альбом пуст": "изображения по смыслу",
    }
    ok = True
    for reason, kind in cases.items():
        if answerkind.kind(reason) != kind:
            ok = False
            print("  не сошлось: {!r} -> {!r} (ожидалось {!r})".format(
                reason, answerkind.kind(reason), kind))
    # Незнакомое — честное «прочее» (как было).
    ok = ok and answerkind.kind("телепатия из ниоткуда") == "прочее"
    # «Почему» без пути — честное незнание (no_answer): зона живёт.
    ok = ok and answerkind.no_answer("причины нет: знания не хватает")
    ok = ok and answerkind.no_answer("доказательства нет: не хватает")
    expect("модель ветвей: словарь видов дополнен (гигиена)", ok,
           "ветви этапов 105–169 видны статистике и модели")


def check_live_turn() -> None:
    """Живой оборот repl.turn: счётчики растут, ответ не меняется."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = repl_turn("зуквуф", state)
    again = repl_turn("зуквуф", state)  # та же запасная ветвь
    third = repl_turn("зуквуф", state)
    b = state.embed.branch
    # Серия запасных: третья реплика угадана заранее; ответ тот же.
    ok = (b.total(), b.tried(), b.hits()) == (3, 1, 1)
    ok = ok and first.split(".")[0] == again.split(".")[0]
    ok = ok and third.split(".")[0] == again.split(".")[0]
    # Команда — тоже вопрос: её вид — «команда», счётчик растёт.
    repl_turn("статус", state)
    ok = ok and b.total() == 4
    expect("модель ветвей: живой оборот реплики", ok,
           "счётчики растут на настоящем пути, поведение прежнее")


def check_status_line() -> None:
    """Строка «предсказание ветви» в статусе: после опыта, не до."""
    from agi.core.state import AppState
    from agi.console import status

    empty = AppState(ram=True)
    ok = empty.embed.branch.status_line() == ""
    state = AppState(ram=True)
    repl_turn("зуквуф", state)
    repl_turn("зуквуф", state)
    repl_turn("зуквуф", state)
    ok = ok and state.embed.branch.status_line() == \
        "1 из 1 ответов угадал свою ветвь заранее (ответов всего: 3)"
    report = status.cmd_status("", state)
    ok = ok and "предсказание ветви" in report
    fresh_report = status.cmd_status("", empty)
    ok = ok and "предсказание ветви" not in fresh_report
    expect("модель ветвей: строка статуса честна", ok,
           "три числа после опыта, тишина до него")


def check_determinism() -> None:
    """Одна серия причин — одна модель и одни счётчики."""
    from agi.core.embed import Embed

    series = (
        "факт из памяти «москва»",
        "факт из памяти «париж»",
        "факт из памяти «москва»",
        "ничего не подошло — запасной ответ",
    )

    def play() -> Embed:
        one = Embed()
        for reason in series:
            one.branch.done(reason, one.branch.foresee())
        return one

    one = play()
    two = play()
    ok = one.branch.foresee() == two.branch.foresee()
    ok = ok and (one.branch.total(), one.branch.tried(),
                 one.branch.hits()) == \
        (two.branch.total(), two.branch.tried(), two.branch.hits())
    # Честные счётчики серии: молчание первых двух реплик (свежая
    # модель), попадание третьей (самопара «факт -> факт» выучена),
    # честный промах четвёртой (прогноз был «факт», ответила запасная
    # ветвь) — сверка с настоящей причиной, не подгонка под прогноз.
    ok = ok and (one.branch.total(), one.branch.tried(),
                 one.branch.hits()) == (4, 2, 1)
    ok = ok and one.words() == two.words()
    expect("модель ветвей: детерминизм", ok,
           "два прогона одной серии — одна модель")


def check_live_program() -> None:
    """Живая программа: счётчики в embed.json, рестарт живой."""
    data = isolated_data_dir()
    try:
        first = run_program(
            "что такое москва\nчто такое москва\n"
            "что такое москва\nвыход\n").stdout
        ok = "москва" in first
        # Своего файла у модели ветвей больше нет: мера живёт
        # в общем embed.json (счётчики «branch»), а старый файл
        # таблицы больше не создаётся.
        ok = ok and not _has_branch_file(data)
        # Перезапуск: счётчики пережили рестарт, прогноз живой
        # («статус» — живой ответ второй встречи; строка честно
        # печатает числа на момент печати).
        second = run_program("статус\nвыход\n").stdout
        ok = ok and "предсказание ветви" in second
        ok = ok and "ответов всего: 3" in second
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("модель ветвей: живая программа и рестарт", ok,
           "мера в embed.json, счётчики живые через рестарт")


def _has_branch_file(data: str) -> bool:
    """Есть ли старый файл таблицы ветвей (его быть не должно)."""
    from pathlib import Path

    return (Path(data) / "branchpredict.json").exists()


def run_all() -> None:
    """Все проверки этапа 173 — одной строкой для tools/selfcheck.py."""
    check_kind_forecast()
    check_reason_not_text()
    check_no_influence()
    check_counters_honesty()
    check_namespace_isolated()
    check_growth()
    check_persistence()
    check_no_journal_consolidation()
    check_dictionary()
    check_live_turn()
    check_status_line()
    check_determinism()
    check_live_program()
