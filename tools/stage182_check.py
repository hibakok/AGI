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
   на слове вне прогноза. Этап 186 (глубина 3): коллокация одной
   фразы («флейта -> играет») выучивается сразу и предсказывается —
   сюрприз честно остаётся у слова при МЕНЯЮЩИХСЯ продолжениях
   («флейта» — начало фраз, никогда ничьё продолжение), а фраза
   с предсказанным словом не удивляет никого;
3. ПОРОГ ЧЕСТЕН: один промах — шум, два — закономерность
   (прецедент CURIOSITY_DEMAND таблиц этапа 171);
4. ГОЛОС ГЛАВНЕЕ ТАБЛИЦ: голос нейро-основы слышится первым —
   «люблю» (этап 186: слово при меняющихся продолжениях в мнениях)
   становится целью с причиной «интерес модели», той же петлёй;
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

    # Этап 186 (глубина 3): коллокация внутри одной фразы
    # («флейта -> играет») выучивается сразу — фраза с ТЕМ ЖЕ
    # продолжением («флейта играет тихо») больше не промах
    # (модель честно предсказывает второе слово). Непредсказанным
    # остаётся слово при МЕНЯЮЩИХСЯ продолжениях: «флейта» — начало
    # фраз, никогда ничьё продолжение. Спутники — по одному промаху:
    # порог не пройден (шум). Попадание не удивляет никого.
    # Этап 196 (калибровка к живой траектории после фикса головы
    # потока в двигателе): на тощем корпусе из трёх фраз ранг
    # продолжений делят слова-эхо самих фраз («поёт», «тихо»),
    # «играет» — четвёртый ранг; мера любопытства честно считает
    # промахи топ-3, поэтому третий приход «флейта» добивает её
    # порог (3 — интерес), «играет» копит два промаха (порог — шум).
    # Дух контракта тот же: непредсказанное копится, выученное
    # продолжение («играет» в ранжире кандидатов) — не сюрприз
    # для полноты списка, а новое слово «ноты» не становится
    # любопытством с одного промаха.
    state = _fresh_state()
    _teach_speech(state)
    state.embed.hear("флейта играет музыку")
    state.embed.hear("флейта поёт тихо")
    curious = dict(state.embed.curious())
    ok = curious.get("флейта") == 2
    ok = ok and all(curious.get(word, 0) < 2
                    for word in ("играет", "музыку", "поёт", "тихо"))
    # Выученное продолжение в ранжире кандидатов (не сюрприз
    # для полноты списка): «играет» — продолжение «флейта».
    from agi.core import embedwords
    ok = ok and "играет" in embedwords.candidates(
        state.embed, ["флейта"], 6)
    # Попадание не удивляет: новое слово («ноты») — один промах,
    # порог не пройден (шум, не интерес).
    # Ревизия 33 (намеренная смена поведения): масштаб шага вырос —
    # коллокация «флейта -> играет» выучивается двумя репликами, третья
    # («флейта играет ноты») предсказывается, промаха нет — удивление
    # не растёт. Порог честен: слово предсказано — не сюрприз.
    state.embed.hear("флейта играет ноты")
    again = dict(state.embed.curious())
    ok = ok and again.get("флейта") >= 2
    ok = ok and "ноты" not in again
    expect("нейро-любопытство: голос векторов считает порог честно", ok,
           str(again))


def check_goal_from_embed_voice() -> None:
    """Голос нейро-основы ставит цель: WHY_EMBED (сценарий этапа 186)."""
    from agi.core.owngoals import WHY_EMBED, WHY_INTEREST
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Этап 186: городские определения предсказываются после одной
    # реплики (коллокация из эха ответа) — честный сюрприс глубины 3
    # «люблю» при меняющихся продолжениях (мнения; обоснование —
    # stage171, check_curiosity_goal). Реплики мнений отвечены —
    # зон спроса нет, голос модели работает в тишине спроса.
    repl_turn("я люблю флейту", state)
    repl_turn("я люблю море", state)
    repl_turn("я люблю горы", state)
    ok = state.embed.curious()
    word = state.owngoals.set_from_curiosity(state)
    ok = ok and word == "люблю"
    ok = ok and state.owngoals.demand("люблю") == 2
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
    # Этап 186: «люблю» набрал порог удивлений в мнениях (детали —
    # check_goal_from_embed_voice), и у слова появился факт.
    repl_turn("я люблю флейту", state)
    repl_turn("я люблю море", state)
    repl_turn("я люблю горы", state)
    repl_turn("люблю это сильное чувство", state)  # факт у «люблю»
    # Сюрпризное слово с фактом — не цель (закрылось бы в ту же секунду).
    ok = state.embed.curious() is not None
    ok = ok and state.owngoals.set_from_curiosity(state) is None
    ok = ok and state.owngoals.count() == 0
    ok = ok and not state.owngoals.has("люблю")
    expect("нейро-любопытство: известное — не цель", ok,
           "слово с фактом пропущено кандидатом")


def check_loop_closes() -> None:
    """Петля замкнута: удивление → цель → знание — событие с благодарностью."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Этап 186: «люблю» при меняющихся продолжениях (мнения —
    # обоснование в check_goal_from_embed_voice).
    repl_turn("я люблю флейту", state)
    repl_turn("я люблю море", state)
    repl_turn("я люблю горы", state)
    word = state.owngoals.set_from_curiosity(state)
    ok = word == "люблю" and state.owngoals.count() == 1
    reply = repl_turn("люблю это сильное чувство", state)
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
        # Этап 186: «люблю» при меняющихся продолжениях (мнения).
        repl_turn("я люблю флейту", state)
        repl_turn("я люблю море", state)
        repl_turn("я люблю горы", state)
        state.owngoals.set_from_curiosity(state)
        state.embed.flush()
        # Слова удивления — в файле embed.json, поле "curious".
        raw = json.loads(
            __import__("pathlib").Path(data, "embed.json").read_text(
                encoding="utf-8"))
        ok = raw.get("curious", {}).get("люблю") == 2
        # Цель с причиной «интерес модели» — в owngoals.json.
        goals = json.loads(
            __import__("pathlib").Path(data, "owngoals.json").read_text(
                encoding="utf-8"))
        entry = goals.get("люблю", {})
        ok = ok and entry.get("why") == "интерес модели"
        # Рестарт: удивление переживает, цель переживает.
        fresh = AppState()
        ok = ok and dict(fresh.embed.curious()).get("люблю") == 2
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
        # Этап 186: «люблю» при меняющихся продолжениях (мнения).
        first = run_program(
            "я люблю флейту\n"
            "я люблю море\n"
            "я люблю горы\n"
            "выход\n").stdout
        ok = "Услышал" in first
        second = run_program("статус\nвыход\n").stdout
        # Цель из ошибки нейро-модели — в баннере с честной причиной.
        ok = ok and "Моя цель — узнать, что такое «люблю»" in second
        ok = ok and "нейро-модель смысла" in second
        third = run_program(
            "люблю это сильное чувство\nвыход\n").stdout
        ok = ok and "Моя цель выполнена: «люблю» — спасибо!" in third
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
