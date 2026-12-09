# -*- coding: utf-8 -*-
"""Проверки этапа 182 (ошибка предсказания как голос любопытства).

Шаг 4 столпа «Обучаемая основа» (Глобальные планы, уровень 10):
любопытство имело один голос — сюрприз таблиц предсказателя (этап 171:
промах ЛЮБОГО слова непредвиденной реплики). Нейро-основа (этап 179,
первый обучаемый субстрат) оценивает встречу каждого слова СМЫСЛОМ —
её промах информативнее промаха таблиц: слово, чью встречу векторы
предсказывали плохо при живом опыте, — материал собственной цели.
Этап 182 даёт цели второй голос: Embed._note_surprise копит удивление
нейро-модели (тот же честный протокол двух порогов — прогноз был
и промахнулся), Embed.curious отдаёт кандидатов с порогом
EMBED_CURIOUS_DEMAND, owngoals.set_from_curiosity слышит голос
нейро-основы ПЕРВЫМ (обучаемый субстрат точнее), причина WHY_EMBED
честно живёт в файле и называется баннером своим текстом.

Что проверяется (живыми пробами по коду):

1. УДИВЛЕНИЕ КОПИТСЯ НА ПРОМАХАХ: слово непредсказанной реплики —
   кандидат; угаданное и молчание — не удивление;
2. ТОЧНОСТЬ ВЕКТОРНОГО ГОЛОСА: промах НЕ на любом слове — только
   на слове, чью встречу модель оценила хуже всего (прогноз называл
   других, а пришло это слово); пример ниже — «музыка»/«флейта»
   в контексте речевых связей, где «дельфин» предсказан хорошо;
3. ПОРОГ ЧЕСТЕН: один промах — шум, два — закономерность
   (прецедент CURIOSITY_DEMAND таблиц этапа 171);
4. ГОЛОС ГЛАВНЕЕ ТАБЛИЦ: голос нейро-основы слышится первым —
   «столица» становится целью с причиной «интерес модели», когда
   таблицы удивились тем же словом (живой сценарий этапа 171
   отвечает НОВОЙ причиной, той же петлёй);
5. ПРИЧИНА ЧЕСТНА: баннер называет свою причину («моя нейро-модель
   смысла N раз ошибалась в этом слове»), не подменяя речь;
   причина у цели одна и не переименовывается; чужая причина
   не принимается;
6. СПРОС ГЛАВНЕЕ ОБОИХ ГОЛОСОВ: спрашиваемый пробел жив — цель
   из любопытства не ставится (прецедент этапа 171 сохранён);
7. ИЗВЕСТНОЕ — НЕ ЦЕЛЬ: слово с фактом не становится целью
   (закрылось бы в ту же секунду);
8. ПЕТЛЯ ЗАМЫКАЕТСЯ: удивление → цель → знание — факт закрывает
   цель событием с благодарностью (та же петля, что у этапа 171,
   новый двигатель);
9. ПЕРЕЗАПУСК: слова удивления нейро-основы переживают рестарт
   (файл embed.json, поле "curious"; старый файл без поля читается
   пустым) и цель с причиной «интерес модели» переживает рестарт
   (файл owngoals.json);
10. ЖИВАЯ ПРОГРАММА: настоящий запуск (двойной клик) — цель
    из ошибки нейро-модели видна в баннере второй встречи,
    знание закрывает её третьей.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil

from checklib import expect, isolated_data_dir, repl_turn


def _fresh_state():
    """Свежее состояние (RAM) — научения ещё не было."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach_speech(state):
    """Живое научение: морская речь — модель предсказывает её хорошо."""
    for phrase in ("дельфин плавает в море", "акула плавает в море") * 4:
        state.embed.hear(phrase)
    return state


def check_surprise_on_miss() -> None:
    """Удивление копится на промахах и молчит на угаданном/молчании."""
    from agi.core import embed

    state = _fresh_state()
    # Молчание: опыта нет — не удивление.
    state.embed.hear("дельфин плавает в море")
    ok = state.embed.curious() == []
    # Промах: прогноз был (после морской речи), но слова другие.
    _teach_speech(state)
    guess = state.embed.foresee(["дельфин", "плавает"])
    ok = ok and "море" in guess  # модель действительно предсказывает
    state.embed.hear("мышь любит сыр")
    ok = ok and state.embed.curious() == []  # один промах — шум
    state.embed.hear("мышь боится сыра")
    curious = dict(state.embed.curious())
    ok = ok and curious.get("мышь") == 2  # порог пройден
    # Попадание не удивляет: предсказанная реплика — знакомая.
    fresh = _fresh_state()
    _teach_speech(fresh)
    fresh.embed.hear("дельфин плавает в море")  # попадание
    ok = ok and fresh.embed.curious() == []
    expect("нейро-любопытство: удивление копится на промахах", ok,
           "дважды непредсказанное слово — кандидат; угаданное — нет")


def check_vector_voice_honest() -> None:
    """Голос векторов слышит СВОЮ ошибку: промах на слове, не на реплике."""
    from agi.core import embed

    # Модель знает морскую речь; сюрпризные реплики про флейту.
    state = _fresh_state()
    _teach_speech(state)
    # Первая сюрпризная реплика: прогноз называл «море» — пришла «флейта».
    state.embed.hear("флейта играет музыку")
    state.embed.hear("флейта играет тихо")
    curious = dict(state.embed.curious())
    ok = curious.get("флейта") == 2
    # Слово «играет» тоже дважды непредсказано — оно кандидат тоже
    # (голос честен по каждому слову промаха; отличие от таблиц —
    # не «любое слово реплики», а «слово вне прогноза»).
    ok = ok and curious.get("играет") == 2
    # «музыку» и «тихо» — по одному промаху: шум, порог не пройден.
    ok = ok and "музыку" not in curious and "тихо" not in curious
    expect("нейро-любопытство: голос векторов считает порог честно", ok,
           str(curious))


def check_goal_from_embed_voice() -> None:
    """Голос нейро-основы главнее таблиц: цель ставится с WHY_EMBED."""
    from agi.core.owngoals import WHY_EMBED, WHY_INTEREST
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Живой сценарий этапа 171: определения отвечены (спроса нет),
    # речь вокруг «столица» непредвиденна — удивился ОДИН ученик
    # (этап 185: голос таблиц ушёл вместе с предсказателем 170).
    repl_turn("москва это столица россии", state)
    repl_turn("париж это столица франции", state)
    repl_turn("берлин это столица германии", state)
    ok = state.embed.curious()
    word = state.owngoals.set_from_curiosity(state)
    ok = ok and word == "столица"
    ok = ok and state.owngoals.demand("столица") == 2
    # Причина — интерес обучаемого субстрата (голос слышан первым).
    line = state.owngoals.line(state)
    ok = ok and "нейро-модель смысла 2 раза ошибалась" in line
    ok = ok and "речь" not in line.split("\n")[0]
    expect("нейро-любопытство: голос модели ставит цель с честной причиной",
           ok, line.split("\n")[0])


def check_reason_kept_one() -> None:
    """Причина у цели одна: повторная постановка не переименовывает."""
    from agi.core.owngoals import WHY_EMBED, WHY_INTEREST
    from agi.core.state import AppState

    state = AppState(ram=True)
    ok = state.owngoals.set_goal("коралл", 2, why=WHY_EMBED)
    # Прежний голос таблиц удивился бы сильнее — причина НЕ меняется
    # (обязательство этапа 182; WHY_INTEREST с этапа 185 — лишь
    # легаси старых файлов, новых целей не ставит).
    state.owngoals.set_goal("коралл", 5, why=WHY_INTEREST)
    line = state.owngoals.line(state)
    ok = ok and "нейро-модель" in line and "речь" not in line.split("\n")[0]
    # Чужая причина не принимается вовсе.
    odd = AppState(ram=True)
    ok = ok and not odd.owngoals.set_goal("риф", 3, why="прихоть")
    expect("нейро-любопытство: причина одна и не переименовывается", ok,
           line.split("\n")[0])


def check_ask_still_first() -> None:
    """Спрос главнее обоих голосов: пробел жив — любопытство молчит."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("что такое зуквуф", state)     # зона спроса
    repl_turn("что такое зуквуф", state)     # спрос вырос
    repl_turn("москва это столица россии", state)
    repl_turn("зуквуф кланд ристо", state)  # сюрпризы копятся
    repl_turn("зуквуф шорпо дан", state)
    asked = state.owngoals.set_from_map(state)
    ok = asked is not None                   # цель спроса поставлена
    ok = ok and state.owngoals.set_from_curiosity(state) is None
    # Спроса-цели нет, но спрашиваемый пробел жив — тоже тишина.
    fresh = AppState(ram=True)
    repl_turn("что такое зуквуф", fresh)     # зона есть, спрос мал
    repl_turn("москва это столица россии", fresh)
    repl_turn("париж это столица франции", fresh)
    ok = ok and fresh.owngoals.set_from_curiosity(fresh) is None
    expect("нейро-любопытство: спрос главнее обоих голосов", ok,
           "цель и пробел спрашиваются раньше интереса модели")


def check_known_not_goal() -> None:
    """Известное слово (с фактом) целью не становится — кандидат пропущен."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("москва это столица россии", state)
    repl_turn("париж это столица франции", state)
    repl_turn("берлин это столица германии", state)
    repl_turn("столица это главный город", state)  # факт о «столице»
    # Сюрпризное слово с фактом — не цель (закрылось бы в ту же секунду).
    ok = state.owngoals.set_from_curiosity(state) is None
    expect("нейро-любопытство: известное — не цель", ok,
           "слово с фактом пропущено кандидатом")


def check_loop_closes() -> None:
    """Петля замкнута: удивление → цель → знание — событие с благодарностью."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("москва это столица россии", state)
    repl_turn("париж это столица франции", state)
    repl_turn("берлин это столица германии", state)
    word = state.owngoals.set_from_curiosity(state)
    ok = word == "столица" and state.owngoals.count() == 1
    reply = repl_turn("столица это главный город", state)
    ok = ok and "Моя цель выполнена" in reply
    ok = ok and state.owngoals.count() == 0
    expect("нейро-любопытство: петля «ошибка → цель → знание» замкнута",
           ok, "закрытие с событием, как у этапа 171")


def check_persistence() -> None:
    """Слова удивления и цель с причиной переживают перезапуск."""
    from agi.core import embedstore
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        repl_turn("москва это столица россии", state)
        repl_turn("париж это столица франции", state)
        repl_turn("берлин это столица германии", state)
        state.owngoals.set_from_curiosity(state)
        state.embed.flush()
        # Слова удивления — в файле embed.json, поле "curious".
        raw = json.loads(
            __import__("pathlib").Path(data, "embed.json").read_text(
                encoding="utf-8"))
        ok = raw.get("curious", {}).get("столица") == 2
        # Цель с причиной «интерес модели» — в owngoals.json.
        goals = json.loads(
            __import__("pathlib").Path(data, "owngoals.json").read_text(
                encoding="utf-8"))
        entry = goals.get("столица", {})
        ok = ok and entry.get("why") == "интерес модели"
        # Рестарт: удивление переживает, цель переживает.
        fresh = AppState()
        ok = ok and dict(fresh.embed.curious()).get("столица") == 2
        ok = ok and fresh.owngoals.count() == 1
        line = fresh.owngoals.line(fresh)
        ok = ok and "нейро-модель смысла 2 раза ошибалась" in line
        # Старый файл без поля "curious" читается пустым (не слом).
        legacy = dict(raw)
        legacy.pop("curious")
        import pathlib

        pathlib.Path(data, "embed.json").write_text(
            json.dumps(legacy, ensure_ascii=False, sort_keys=True),
            encoding="utf-8")
        again = AppState()
        ok = ok and again.embed.curious() == []
        expect("нейро-любопытство: перезапуск пережит честно", ok,
               "curious в embed.json, причина в owngoals.json, старый файл — пусто")
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_live_program() -> None:
    """Живая программа: цель из ошибки модели — баннер, знание — закрытие."""
    from checklib import run_program

    data = isolated_data_dir()
    try:
        first = run_program(
            "москва это столица россии\n"
            "париж это столица франции\n"
            "берлин это столица германии\n"
            "выход\n").stdout
        ok = "Услышал" in first
        second = run_program("статус\nвыход\n").stdout
        # Цель из ошибки нейро-модели — в баннере с честной причиной.
        ok = ok and "Моя цель — узнать, что такое «столица»" in second
        ok = ok and "нейро-модель смысла" in second
        third = run_program(
            "столица это главный город\nвыход\n").stdout
        ok = ok and "Моя цель выполнена: «столица» — спасибо!" in third
        expect("нейро-любопытство: живая петля трёх встреч", ok,
               "ошибка модели → цель → знание живой программой")
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 182 одной командой."""
    check_surprise_on_miss()
    check_vector_voice_honest()
    check_goal_from_embed_voice()
    check_reason_kept_one()
    check_ask_still_first()
    check_known_not_goal()
    check_loop_closes()
    check_persistence()
    check_live_program()


if __name__ == "__main__":
    run_all()
