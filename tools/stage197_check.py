# -*- coding: utf-8 -*-
"""Проверки этапа 197 (порождение видит обобщение субстрата).

Ревизия 10 «Критического разбора» (10.12.2026, пятьдесят третья сессия,
по КОДУ и живым пробам): кандидаты порождения были ТОЛЬКО прямым
индексом продолжений слов контекста (embedwords.candidates) — таблицей
совпадений внутри нейро-эры. Слово, ни разу не шедшее ЗА словом
контекста, кандидатом стать не могло, хотя субстрат ЗНАЛ окрестность
смысла (neighbors: «акула» ≈ «дельфин» по общим контекстам встреч —
обобщение, ради которого субстрат строился). Тот же корневой разрыв,
что ревизия 5 нашла у предсказателей (таблица вместо обучаемого
субстрата), жил внутри порождения. Этап 197 закрывает его кирпичиком
embedwords.generation_candidates: прямые продолжения + продолжения
ближайших соседей смысла (прыжок через пространство смысла), ранжиро-
вание прежним счётом.

Корпус пробы (блоки речи, как живой разговор): «дельфин ловит рыбу»,
«дельфин плавает в море очень глубоко и быстро», «акула плавает
в море» — у акулы и дельфина общий контекст (плавает, море), опыт
дельфина (ловит, рыбу) ни разу не шёл за «акула».

Что проверяется (живыми пробами по коду):

1. СУБСТРАТ ОБОБЩАЕТ: «дельфин» — сосед «акулы» по смыслу без общих
   фраз (пороги смысла пройдены);
2. СЛЕПОТА ПРЕЖНЕГО СПИСКА: candidates(['акула']) не держит ни
   «ловит», ни «рыбу» — генерационный разрыв в миниатюре: прежний
   список кандидатов материал соседа не видит;
3. ПРЫЖОК ВИДИТ: generation_candidates(['акула']) держит оба слова
   опыта дельфина;
4. РАНЖИРОВАНИЕ ЧЕСТНО: прямое продолжение (учённое с «акула»
   напрямую: «море») ранжируется ВЫШЕ прыжкового («ловит») —
   встреча сильнее догадки по смыслу, честность обучения сохранена
   (этап 232: мера на естественном двухсловном хвосте — дистанция
   слов стала честной, немедленное прямое главнее дальнего);
5. ПРЫЖОК ЗАЗЕМЛЁН: прыжковые кандидаты — настоящие продолжения
   настоящего соседа («ловит» ∈ follows['дельфин']), не выдумка;
6. ЖИВОЙ ОБОРОТ: «акула» без знания отвечает догадкой из векторов
   (причина «нейро-генерация», слова — живая речь пользователя);
7. ФИЛЬТР ШАБЛОНОВ ЖИВ: пара «ответа программы» (без книги живой
   речи) в догадку не протекает и при прыжке;
8. ДЕТЕРМИНИЗМ: один опыт — одна догадка;
9. ЖИВАЯ ПРОГРАММА: настоящий запуск — догадка видна в диалоге,
   «статус» называет ветвь, перезапуск догадку переживает.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, run_program

# Опыт ТОЛЬКО дельфина: эти слова ни разу не шли за «акула».
DOLPHIN_OWN = "дельфин ловит рыбу"

# Мост смысла: общий контекст с акулой (плавает, море). Хвост фразы
# (очень, глубоко, быстро) не делит слов с акулиными фразами —
# имя «дельфин» заводится только через поздние слова (маршрут длиннее
# бюджета догадки), прямой прыжок по смыслу короче маршрута.
DOLPHIN_BRIDGE = "дельфин плавает в море очень глубоко и быстро"

# Собственный опыт акулы: слова плавает и море.
SHARK_OWN = "акула плавает в море"

# Сколько повторов нужно слову темы, чтобы смысл набрался
# (порог meaning_meet — тот же, что у соседей смысла).
REPEATS = 9


def _fed_state():
    """Состояние с речью опыта (блоки живого разговора)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for _ in range(REPEATS):
        state.embed.hear(DOLPHIN_OWN)
    for _ in range(REPEATS):
        state.embed.hear(DOLPHIN_BRIDGE)
    for _ in range(REPEATS):
        state.embed.hear(SHARK_OWN)
    return state


def check_substrate_generalizes() -> None:
    """Субстрат обобщает: дельфин — сосед акулы без общих фраз."""
    from agi.core import embedwords

    state = _fed_state()
    near = state.embed.neighbors("акула")
    expect("обобщение: субстрат знает окрестность акулы",
           near is not None, str(near))
    if near is None:
        return
    expect("обобщение: «дельфин» — сосед «акулы» по смыслу",
           "дельфин" in near, str(near))
    expect("обобщение: смысл акулы набрал порог встреч",
           embedwords.seen(state.embed, "акула")
           >= state.embed.meaning_meet,
           str(embedwords.seen(state.embed, "акула")))


def check_old_list_is_blind() -> None:
    """Слепота прежнего списка: продолжения соседа не видны."""
    from agi.core import embedwords

    state = _fed_state()
    listed = embedwords.candidates(state.embed, ["акула"])
    expect("слепота: прежний список кандидатов не держит «ловит»",
           "ловит" not in listed, str(listed))
    expect("слепота: прежний список кандидатов не держит «рыбу»",
           "рыбу" not in listed, str(listed))
    # Слова опыта дельфина ни разу не шли за «акула» — их нет
    # в индексе продолжений акулы ВООБЩЕ (генерационный разрыв
    # в миниатюре: не ранг плох — материала в списке нет).
    follows = state.embed._follows.get("акула", {})
    expect("слепота: индекс продолжений акулы их не держит",
           "ловит" not in follows and "рыбу" not in follows,
           str(follows))


def check_hop_sees_neighbors() -> None:
    """Прыжок видит: продолжения соседа смысла — в списке."""
    from agi.core import embedwords

    state = _fed_state()
    listed = embedwords.generation_candidates(state.embed, ["акула"])
    expect("прыжок: новый список держит «ловит»",
           "ловит" in listed, str(listed))
    expect("прыжок: новый список держит «рыбу»",
           "рыбу" in listed, str(listed))


def check_ranking_honest() -> None:
    """Ранжирование честно: прямая встреча сильнее догадки по смыслу."""
    from agi.core import embedwords

    state = _fed_state()
    # Этап 232 (веса позиций скрытого слоя) сделал ДИСТАНЦИЮ честной:
    # прямое продолжение меряется на ЕСТЕСТВЕННОМ хвосте контекста
    # (два слова — как живой догадке: «акула плавает …»), где
    # прямое «море» (учено сразу за «плавает») сильнее прыжкового
    # «ловит» (через дельфина). Однословный запрос «акула» больше
    # не смешивает дистанции: немедленное прямое «плавает» всё
    # равно честно выше прыжка — но далёкое для акулы «море»
    # (конец фразы, позиция 2) может уступить чужому продолжению
    # соседа: до этапа 232 оба весили одинаково — плоское среднее.
    listed = embedwords.generation_candidates(state.embed,
                                               ["акула", "плавает"])
    direct = listed.index("море")   # учено с «акула» напрямую
    hopped = listed.index("ловит")  # прыжок через дельфина
    expect("ранжир: прямое продолжение выше прыжкового",
           direct < hopped, "{} против {} в {}".format(
               direct, hopped, listed))
    single = embedwords.generation_candidates(state.embed, ["акула"])
    expect("ранжир: немедленное прямое выше прыжка (одним словом)",
           single.index("плавает") < single.index("ловит"),
           "{} в {}".format(single.index("плавает"), single))


def check_sources_grounded() -> None:
    """Прыжок заземлён: кандидаты — настоящие продолжения соседа."""
    state = _fed_state()
    follows = state.embed._follows.get("дельфин", {})
    expect("заземление: «ловит» — продолжение дельфина",
           "ловит" in follows, str(follows))
    expect("заземление: «рыбу» — продолжение дельфина",
           "рыбу" in follows, str(follows))


def check_guess_alive() -> None:
    """Живой оборот: акула без знания отвечает догадкой из векторов."""
    from agi.core import embedspeak, embedwords, mind

    state = _fed_state()
    reply, reason, confidence = mind.think_with_source("акула", state)
    expect("оборот: причина — нейро-генерация",
           reason.startswith("нейро-генерация"), reason)
    expect("оборот: пометка честности — вывод, не факт",
           "вывод, не факт" in reply, reply[:160])
    expect("оборот: уверенность — не уверен",
           confidence == "не уверен", confidence)
    guessed = embedspeak.guess("акула", state)
    expect("оборот: кирпичик догадки ответил", guessed is not None)
    if guessed is None:
        return
    vocab = set(state.embed.all_words())
    expect("оборот: слова догадки — из речи опыта",
           all(word in vocab for word in guessed), str(guessed))
    expect("оборот: слова догадки — живая речь пользователя",
           all(embedwords.heard_user(state.embed, word)
               for word in guessed), str(guessed))


def check_no_template_leak() -> None:
    """Фильтр шаблонов жив при прыжке: слова ответов — не догадка."""
    from agi.core import embedspeak, embedwords

    state = _fed_state()
    state.embed.teach(["акула"], ["шаблониум"])
    expect("фильтр: пара ответа в модели есть",
           "шаблониум" in state.embed._follows.get("акула", {}),
           str(state.embed._follows.get("акула")))
    expect("фильтр: слово ответа — не слово живой речи",
           not embedwords.heard_user(state.embed, "шаблониум"))
    guessed = embedspeak.generate(["акула"], state)
    expect("фильтр: шаблонного слова в догадке нет",
           "шаблониум" not in guessed, str(guessed))


def check_determinism() -> None:
    """Детерминизм: один опыт — одна догадка."""
    from agi.core import embedspeak

    state = _fed_state()
    first = embedspeak.guess("акула", state)
    second = embedspeak.guess("акула", state)
    expect("детерминизм: одна и та же догадка", first == second)


def check_live_program() -> None:
    """Живая программа: догадка в диалоге, статус и перезапуск."""
    speech = [DOLPHIN_OWN] * REPEATS + [DOLPHIN_BRIDGE] * REPEATS \
        + [SHARK_OWN] * REPEATS
    data = isolated_data_dir()
    try:
        first = run_program("\n".join(speech + ["акула", "выход"])
                            + "\n").stdout
        # Последняя реплика — «акула»: ответ на неё — хвост вывода
        # (эхо ввода не пишется; прецедент хвоста — этап 190).
        tail = first[-600:]
        ok = ("нейро-модель опыта подсказывает продолжение" in tail)
        expect("живой запуск: догадка видна в диалоге", ok,
               tail if not ok else "")
        second = run_program("статус\nвыход\n").stdout
        expect("живой запуск: статус называет ветвь порождения",
               "нейро-генерация" in second, second[-300:])
        # Рестарт: модель пережила перезапуск — догадка жива на НОВОМ
        # слове той же речи («дельфин»). Этап 233 (столп «Ученик
        # мышления»): повтор ТОГО ЖЕ слова после ответа с догадкой —
        # исход «прошлый ответ не помог», его догадка отступает; суть
        # проверки — живость модели, а не повтор текста.
        third = run_program("дельфин\nвыход\n").stdout
        same = ("нейро-модель опыта подсказывает продолжение" in third)
        expect("живой запуск: догадка пережила перезапуск "
               "(новое слово — повтор того же теперь исход этапа 233)",
               same)
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 197 одной командой."""
    check_substrate_generalizes()
    check_old_list_is_blind()
    check_hop_sees_neighbors()
    check_ranking_honest()
    check_sources_grounded()
    check_guess_alive()
    check_no_template_leak()
    check_determinism()
    check_live_program()


if __name__ == "__main__":
    run_all()
