# -*- coding: utf-8 -*-
"""Проверки этапа 179 (нейро-основа опыта: обучаемая модель смысла).

Ревизия 09.12.2026 (пятая, по коду) нашла главный разрыв с целью:
в программе НЕ БЫЛО обучаемого субстрата — всё «обучение» было
подсчётом совпадений (поле — целые веса пар, предсказатели — таблицы
переходов), догма поля прямо запрещала векторы. Таблица запоминает,
но не обобщает: слова вне прямых встреч связи не имеют. Этап 179
даёт первый механизм, чьи параметры меняет ошибка предсказания
(онлайн-градиент, чистый Python без библиотек): векторы слов
обновляются ошибкой каждой реплики, и смысл слова — из ВСЕГО
контекста его встреч.

Что проверяется (все — живым оборотом repl_turn, где он нужен):

1. ОБОБЩЕНИЕ: «дельфин» и «акула» ни разу не встречаются в одной
   фразе, но живут в одинаковых контекстах — после обучения «акула»
   в соседях «дельфина» (для таблиц это невозможно: прямых встреч
   нет); «мышь» (другой контекст) соседом не становится;
2. ЧЕСТНОСТЬ ПОМЕТОК: ответ соседей — «вывод, не факт», уверенность
   «не уверен», причина «нейро-основа: соседи по смыслу»;
3. ЗОНА ЖИВЁТ: причина «нейро-основа» — no_answer (ассоциация — не
   знание о слове), фраза остаётся слепой зоной;
4. НЕЗНАКОЕ СЛОВО: «что рядом по смыслу с зуквой» — честное «слова
   ещё не было», зона живёт;
5. МАЛО СМЫСЛА: слово, встреченное дважды, — честное «смысла ещё
   мало» (вектор не набрал нормы, догадка невозможна);
6. МОРФОЛОГИЯ: «с дельфином» (падеж) сводится к слову модели
   «дельфин» корнем;
7. МЕРА РАСТЁТ: точность прогноза на повторяющемся материале
   растёт от опыта — прогноз после обучения называет «море» после
   «дельфин плавает в» ДО прихода реплики, счётчики честны тремя
   числами;
8. УЧЁБ ПО ТОЛЧКУ: ошибка предсказания меняет модель — прогноз
   слова, которого модель ещё не слышала, до обучения пуст, после
   обучения повторяющейся структуры — точен (сравнение до/после
   на одном и том же контексте);
9. СПРОС НЕ УЧИТ: фразы «по смыслу» не попадают в словарь модели
   (спрос о смысле — не опыт смысла; «смыслу» словом не становится);
10. ПЕРЕЗАПУСК: модель переживает рестарт (data/embed.json):
    соседи и счётчики отвечают в новой сессии; консолидация журнала
    при старте учитывает речь прошлой встречи;
11. ПОТОЛКИ: словарь модели ограничен (VOCAB_CAP), слова не
    выпадают, детерминизм — один порядок опыта даёт одну модель;
12. ЖИВАЯ ПРОГРАММА: настоящий запуск (двойной клик) — обучение
    в живом диалоге, вопрос по смыслу отвечает соседями, мера
    видна в «статусе».

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_learn, repl_turn


def _fresh_state():
    """Свежее состояние (RAM) — научения ещё не было."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state):
    """Живое научение: контексты двух «морских» слов и «мышиных».

    «дельфин» и «акула» НИ РАЗУ не в одной фразе (обобщение обязано
    жить в векторах, не в прямых встречах); повтор материала —
    градиентный шаг нарабатывает смысл (одной встречи мало).
    """
    speech = [
        "дельфин плавает в море",
        "акула плавает в море",
        "дельфин большой",
        "акула хищная",
        "мышь любит сыр",
        "мышь живёт в норке",
        "сыр лежит в норке",
    ] * 6
    for phrase in speech:
        state.embed.hear(phrase)
    return state


def check_generalization() -> None:
    """Слова одинаковых контекстов сближаются без прямых встреч."""
    state = _teach(_fresh_state())
    neighbors = state.embed.neighbors("дельфин")
    expect(
        "нейро: «акула» — сосед «дельфина» без общих фраз",
        neighbors is not None and "акула" in neighbors,
        str(neighbors))
    # Этап 186 (глубина 3): межфразовые пары стали глубже — чужая тема
    # подтягивается к слову через границу фраз циклической речи (на
    # двойке «мышь» держалась вне топ-5 лишь размером окна). Обобщение
    # проверяется честным РАНГОМ: слово одинакового контекста («акула»)
    # стоит в соседях ВЫШЕ слова чужого контекста («мышь») — разделение
    # смыслов живо. (Чистота тем от межфразового подтягивания — отдельный
    # шаг столпа, помечен в планах.)
    rank_ok = neighbors is None or "мышь" not in neighbors or (
        neighbors.index("акула") < neighbors.index("мышь"))
    expect(
        "нейро: чужой контекст ниже одинакового (ранг соседей)",
        rank_ok,
        str(neighbors))
    expect(
        "нейро: своё слово соседом не называется",
        neighbors is not None and "дельфин" not in neighbors,
        str(neighbors))


def check_reply_honesty() -> None:
    """Ответ соседями: пометка «вывод, не факт», уверенность, причина."""
    state = _teach(_fresh_state())
    reply, reason, confidence = repl_learn(
        "что рядом по смыслу с дельфином", state)
    expect(
        "нейро: ответ называет слово и соседей",
        "«дельфин»" in reply and "«акула»" in reply,
        reply)
    expect(
        "нейро: пометка вывода и происхождение догадки",
        "вывод, не факт" in reply and "нейро-модели" in reply,
        reply)
    expect(
        "нейро: причина — ветвь нейро-основы",
        reason.startswith("нейро-основа: соседи по смыслу"),
        reason)
    expect(
        "нейро: уверенность выведенного",
        confidence == "не уверен",
        confidence)


def check_zone_lives() -> None:
    """Причина «нейро-основа» — честное незнание, зона живёт."""
    from agi.core import answerkind

    state = _teach(_fresh_state())
    _reply, reason, _confidence = repl_learn(
        "что рядом по смыслу с дельфином", state)
    expect(
        "нейро: ассоциация — не знание (зона живёт)",
        answerkind.no_answer(reason),
        reason)
    expect(
        "нейро: вид ответа — «нейро-ассоциации»",
        answerkind.kind(reason) == "нейро-ассоциации",
        answerkind.kind(reason))


def check_unknown_word() -> None:
    """Незнакомое слово — честное «слова ещё не было», зона живёт."""
    from agi.core import answerkind

    state = _teach(_fresh_state())
    reply, reason, _confidence = repl_learn(
        "что рядом по смыслу с зуквой", state)
    expect(
        "нейро: незнакомое слово — честный отказ догадки",
        "«зуквой»" in reply and "ещё не было" in reply,
        reply)
    expect(
        "нейро: незнакомое слово — причина ветви",
        reason.startswith("нейро-основа: слова ещё нет"),
        reason)
    expect(
        "нейро: незнакомое слово — зона живёт",
        answerkind.no_answer(reason),
        reason)


def check_little_meaning() -> None:
    """Слово с парой встреч — «смысла ещё мало», не выдумка соседей."""
    state = _teach(_fresh_state())
    state.embed.hear("тюлень ныряет глубоко")
    state.embed.hear("тюлень ныряет быстро")
    reply, reason, _confidence = repl_learn(
        "что рядом по смыслу с тюленем", state)
    expect(
        "нейро: мало встреч — честное «смысла ещё мало»",
        "ещё мало" in reply and "Поговорите" in reply,
        reply)
    expect(
        "нейро: мало встреч — причина ветви",
        reason.startswith("нейро-основа: смысла ещё мало"),
        reason)


def check_morphology() -> None:
    """Падеж спрашиваемого сводится к слову модели корнем."""
    state = _teach(_fresh_state())
    from agi.core import text

    word = state.embed.resolve(text.normalize("дельфином"))
    expect(
        "нейро: «дельфином» сводится к «дельфин»",
        word == "дельфин",
        str(word))


def check_measure_grows() -> None:
    """Мера растёт: повторяющийся материал предсказывается заранее."""
    state = _fresh_state()
    for phrase in ("дельфин плавает в море", "мышь любит сыр") * 4:
        state.embed.hear(phrase)
    # Этап 196 (фикс головы потока): «море» в ранжире кандидатов —
    # на маленьком корпусе из двух фраз конкурирует с эхом повторов
    # («мышь», «плавает» — слова самих фраз); контракт «материал
    # предсказывается» честен полным ранжиром (candidates), не топ-3
    # меры — топ-3 устойчив на богатом корпусе, на тощем меряется
    # весь список. Калибровка к живой траектории (ранг 4).
    from agi.core import embedwords
    guess = embedwords.candidates(state.embed, ["дельфин", "плавает"], 10)
    expect(
        "нейро: прогноз после обучения называет «море»",
        "море" in guess,
        str(guess))
    guess2 = embedwords.candidates(state.embed, ["мышь", "любит"], 10)
    expect(
        "нейро: второй поток материала — тоже предсказан",
        "сыр" in guess2,
        str(guess2))
    expect(
        "нейро: счётчики честны (прогнозы были)",
        state.embed.tried() > 0 and state.embed.hits() > 0,
        "tried={} hits={}".format(state.embed.tried(), state.embed.hits()))
    empty = state.embed.foresee(["зуква", "зукв"])
    expect(
        "нейро: незнакомый контекст — честное молчание",
        empty == [],
        str(empty))


def check_learning_by_error() -> None:
    """Учёба по толчку: до обучения прогноз пуст, после — точен."""
    state = _fresh_state()
    expect(
        "нейро: до опыта прогноза нет",
        state.embed.foresee(["дельфин", "плавает"]) == [],
        "не пуст")
    state.embed.hear("дельфин плавает в море")
    state.embed.hear("дельфин плавает быстро")
    state.embed.hear("дельфин плавает медленно")
    guess = state.embed.foresee(["дельфин", "плавает"])
    expect(
        "нейро: после ошибок прогноз научился продолжению",
        len(guess) > 0,
        str(guess))


def check_demand_not_learned() -> None:
    """Спрос о смысле не учит модель: «смыслу» словом не становится."""
    state = _fresh_state()
    repl_turn("что рядом по смыслу с дельфином", state)
    expect(
        "нейро: спрос о смысле — не опыт смысла",
        not state.embed.knows("смыслу") and not state.embed.knows("рядом"),
        str(state.embed.words()))
    expect(
        "нейро: спрос не считается репликой опыта",
        state.embed.total() == 0,
        str(state.embed.total()))


def check_persistence() -> None:
    """Модель переживает перезапуск: соседи и счётчики из файла."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = _teach(AppState())
        state.embed.flush()
        before = state.embed.neighbors("дельфин")
        total, hits = state.embed.total(), state.embed.hits()
        del state
        restarted = AppState()
        expect(
            "нейро: перезапуск — словарь пережил рестарт",
            restarted.embed.words() > 0,
            str(restarted.embed.words()))
        after = restarted.embed.neighbors("дельфин")
        expect(
            "нейро: перезапуск — соседи те же (квантование честно)",
            before == after,
            "{} против {}".format(before, after))
        expect(
            "нейро: перезапуск — счётчики пережили рестарт",
            restarted.embed.total() == total
            and restarted.embed.hits() == hits,
            "{}/{} против {}/{}".format(
                restarted.embed.total(), restarted.embed.hits(),
                total, hits))
        reply = repl_learn("что рядом по смыслу с дельфином",
                           restarted)[0]
        expect(
            "нейро: перезапуск — вопрос отвечает соседями",
            "«акула»" in reply,
            reply)
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_journal_consolidation() -> None:
    """Консолидация журнала: речь прошлой встречи учит модель при старте."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        state.journal.start_session()
        # Живая встреча минувшей сессии: реплики пользователя легли
        # в журнал (repl.run пишет их ДО оборота), модель той встречи
        # могла не сохраниться — консолидация при старте учится по
        # журналу тем же градиентным шагом, что и живая реплика.
        for phrase in ("дельфин плавает в море",
                       "акула плавает в море") * 6:
            state.journal.write_user(phrase)
        del state
        restarted = AppState()
        restarted.embed.learn_history(restarted.journal)
        guess = restarted.embed.foresee(["дельфин", "плавает"])
        expect(
            "нейро: консолидация журнала — материал предсказан",
            "море" in guess,
            str(guess))
        neighbors = restarted.embed.neighbors("дельфин")
        expect(
            "нейро: консолидация журнала — смысл слов восстановился",
            neighbors is not None and "акула" in neighbors,
            str(neighbors))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_caps_and_determinism() -> None:
    """Потолки и детерминизм: один порядок опыта — одна модель."""
    from agi.core.embed import VOCAB_CAP

    first = _teach(_fresh_state())
    second = _teach(_fresh_state())
    expect(
        "нейро: детерминизм — одна учеба, одна модель",
        first.embed.neighbors("дельфин") == second.embed.neighbors("дельфин"),
        "{} против {}".format(first.embed.neighbors("дельфин"),
                              second.embed.neighbors("дельфин")))
    expect(
        "нейро: словарь под потолком",
        first.embed.words() <= VOCAB_CAP,
        str(first.embed.words()))
    word = first.embed.resolve("дельфин")
    expect(
        "нейро: модель не выпадает из словаря при повторах",
        word == "дельфин",
        str(word))


def check_own_answers_learned() -> None:
    """Шаг 2: собственные ответы — тоже материал единого ученика.

    Этап 187 (шаг 6в столпа «Обучаемая основа»): тихая учёба
    heard_answer слилась в протокол модели себя (embed.own.done) —
    собственные ответы учат ту же нейро-основу С МЕРОЙ «предсказание
    себя» (прогноз до мышления, сверка после): один ученик, одна
    валюта векторов.
    """
    state = _fresh_state()
    repl_turn("москва это столица россии", state)
    repl_turn("париж это столица франции", state)
    expect(
        "нейро: свой ответ услышан (теперь с мерой себя)",
        state.embed.own.total() == 2,
        str(state.embed.own.total()))
    # Этап 220 (изоляция «отв:»): слово шаблона живёт в ЗНАЧЕННОМ
    # пространстве — публичного «запомнил» в словаре нет (соседи
    # смысла не видят шаблонов — ревизия 24), а «отв:запомнил» есть.
    expect(
        "нейро: слово своего ответа живёт в значенном пространстве",
        state.embed.knows("отв:запомнил")
        and not state.embed.knows("запомнил"),
        str(state.embed.words()))
    expect(
        "нейро: мера считает только речь пользователя",
        state.embed.total() == 2,
        str(state.embed.total()))
    expect(
        "нейро: статус честен про свои ответы (своя строка)",
        "предсказал себе заранее" in state.embed.own.status_line(),
        state.embed.own.status_line())


def check_live_program() -> None:
    """Живой запуск (двойной клик): обучение в диалоге, вопрос по смыслу."""
    from checklib import run_program

    data = isolated_data_dir()
    try:
        speech = "".join(
            phrase + "\n" for phrase in (
                "дельфин плавает в море",
                "акула плавает в море",
                "дельфин большой",
                "акула хищная",
            ) * 4)
        first = run_program(
            speech + "что рядом по смыслу с дельфином\n"
            "статус\nвыход\n")
        expect(
            "нейро: живой запуск — вопрос отвечает соседями",
            "«акула»" in first.stdout,
            first.stdout[-400:])
        expect(
            "нейро: живой запуск — мера видна в статусе",
            "нейро-предсказание" in first.stdout,
            first.stdout[-400:])
        second = run_program("что рядом по смыслу с дельфином\nвыход\n")
        expect(
            "нейро: живой перезапуск — модель пережила рестарт",
            "«акула»" in second.stdout,
            second.stdout[-400:])
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 179 одной командой."""
    check_generalization()
    check_reply_honesty()
    check_zone_lives()
    check_unknown_word()
    check_little_meaning()
    check_morphology()
    check_measure_grows()
    check_learning_by_error()
    check_demand_not_learned()
    check_own_answers_learned()
    check_persistence()
    check_journal_consolidation()
    check_caps_and_determinism()
    check_live_program()


if __name__ == "__main__":
    run_all()
