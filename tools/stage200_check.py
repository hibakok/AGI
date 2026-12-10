# -*- coding: utf-8 -*-
"""Проверки этапа 200 (сверка достроек ветвей: хвост догадки в мере).

Шаг 3б столпа «Порождение» (уровень 10 «Глобальных планов», обещание
ревизии 6 разбора): догадки-достройки ответов рабочих ветвей (знакомые
слова — этап 191, знание по смыслу и сводка — этап 192) в мере
«нейро-догадка» не участвовали — свёрка жила только у самостоятельной
догадки тишины (этап 193). Хвосты — та же порождающая способность, и
их честная мера обязана расти вместе с ними.

Правила сверки хвоста (договор этапа):

- СВЕЖИЕ СЛОВА: догадка звучит ПОСЛЕ знания ветви — свёрка вычитает
  из ответа слова СТАРОГО знания (догадка главнее знания не бывает:
  слово, которое ветвь уже знала, догадке не считается — мера честно
  занижается, но не завышается);
- НЕ ЭХО СЕБЕ: строка догадки убрана из ответа до сравнения
  (embedspeak.strip_line) — повтор вопроса снова несёт строку догадки,
  и догадка не подтверждает сама себя своим продолжением;
- НЕ СВОЕМУ ОБОРОТУ: ожидание сверяется только со свежей правдой
  следующего ответа (снимок snapshot до ответа) — ветвь, чей ответ
  настоящий (сводка), не съедает своё же ожидание в тот же оборот.

Что проверяется (живыми пробами по коду):

1. КИРПИЧИК СТРОКИ: strip_line убирает строки догадки и хранит
   остальные строки ответа;
2. СВЕЖИЕ СЛОВА: попадание — свежее слово; слово только из старого
   знания — НЕ попадание (догадка главнее знания);
3. ЭХО-ЩИТ: слово догадки в ответе ТОЛЬКО строкой догадки — не
   попадание (догадка не подтверждает сама себя);
4. СВОЙ ОБОРОТ: сводка (настоящий ответ) оставляет ожидание ЖИВЫМ —
   её же ответ в тот же оборот свёрку не делает;
5. ХВОСТ ЗНАКОМЫХ СЛОВ: полный оборот жизни — догадка звучала,
   ожидание жило, факт научен, повтор вопроса сверил хвост
   (попадание / промах / слово старого знания);
6. ХВОСТ СВОДКИ: тот же оборот жизни сводки — свёрка после научения;
7. СТАРЫЙ ФОРМАТ: data/guess.json этапа 193 (список слов без старого
   знания) читается честно — мера не рвётся обновлением;
8. ЖИВАЯ ПРОГРАММА: диалог с хвостом догадки и научением — «статус»
   называет меру «нейро-догадка» честными числами.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil

from checklib import expect, isolated_data_dir, mind_reply, repl_learn

# Сколько повторов кормят модель догадкой (порог знакомости —
# прецедент MEANING_MEET: повтор не шум).
FEED_TIMES = 8


def _tail_state(guess_words: str):
    """Состояние пробы: знакомое слово с знанием + модель с догадкой.

    Факт «планета = звезда» даёт ветви знакомых слов знание; речь
    «красная планета {guess_words} сосед» кормит модель — догадка
    фразы «что такое красная планета» продолжается словами речи.
    """
    from agi.core import factkind, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "планета", "звезда", factkind.TALK)
    for _ in range(FEED_TIMES):
        state.embed.hear(
            "красная планета {} сосед".format(guess_words))
    return state


def check_strip_brick() -> None:
    """Кирпичик строки: свёрка не считает собственные слова догадки."""
    from agi.core import embedspeak

    answer = "Знание ветви.\n{}\nЗов научить.".format(
        embedspeak.line(["марс", "сосед"]))
    stripped = embedspeak.strip_line(answer)
    expect("строка: догадка убрана из ответа",
           "подсказывает продолжение" not in stripped
           and "Знание ветви." in stripped
           and "Зов научить." in stripped, stripped)
    expect("строка: ответ без догадки не тронут",
           embedspeak.strip_line("Просто знание.") == "Просто знание.",
           "Просто знание.")


def check_fresh_rule() -> None:
    """Свежие слова: старое знание догадке не считается."""
    from agi.core import embedguess

    model = embedguess.GuessModel()
    model.note("фраза", ["марс"], "старое знание звезда")
    model.check("фраза", "ответ со словом марс")
    expect("свежесть: новое слово — попадание",
           model.hits() == 1 and model.tried() == 1,
           "{}/{}".format(model.hits(), model.tried()))
    model.note("фраза два", ["звезда"], "знание звезда")
    model.check("фраза два", "ответ со словом звезда")
    expect("свежесть: слово старого знания — не попадание",
           model.hits() == 1 and model.tried() == 2,
           "{}/{}".format(model.hits(), model.tried()))
    model.note("фраза три", ["звезда"])
    model.check("фраза три", "ответ со словом звезда")
    expect("свежесть: без старого знания — прежняя честность",
           model.hits() == 2 and model.tried() == 3,
           "{}/{}".format(model.hits(), model.tried()))


def check_echo_guard() -> None:
    """Эхо-щит: догадка не подтверждает сама себя своим продолжением."""
    from agi.core import embedguess, embedspeak

    model = embedguess.GuessModel()
    model.note("фраза", ["марс"])
    echo = "Знание ветви.\n{}".format(embedspeak.line(["марс"]))
    model.check("фраза", embedspeak.strip_line(echo))
    expect("эхо: слово догадки только строкой догадки — не попадание",
           model.hits() == 0 and model.tried() == 1,
           "{}/{}".format(model.hits(), model.tried()))


def check_own_turn_guard() -> None:
    """Свой оборот: сводка не съедает своё ожидание своим ответом."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for _ in range(FEED_TIMES):
        state.embed.hear("фыба марс сосед")
    first = mind_reply(state, "что ты знаешь про фыба")
    expect("оборот: хвост сводки прозвучал",
           "подсказывает продолжение" in first, first[:200])
    expect("оборот: ожидание живёт после своего ответа",
           state.guess.waiting() == 1, str(state.guess.waiting()))
    expect("оборот: свёрка не случилась в тот же оборот",
           state.guess.tried() == 0, str(state.guess.tried()))


def check_word_tail_life() -> None:
    """Хвост знакомых слов: полный оборот жизни — три честных исхода."""
    # Попадание: догадка назвала свежее слово факта.
    hit = _tail_state("марс")
    first = mind_reply(hit, "что такое красная планета")
    expect("хвост: догадка знакомых слов прозвучала",
           "подсказывает продолжение" in first
           and hit.guess.waiting() == 1, first[-120:])
    repl_learn("красная планета это марс", hit)
    mind_reply(hit, "что такое красная планета")
    expect("хвост: свежее слово — попадание",
           hit.guess.hits() == 1 and hit.guess.tried() == 1,
           "{}/{}".format(hit.guess.hits(), hit.guess.tried()))
    # Промах: догадка назвала слово мимо факта — мера честна промахом.
    miss = _tail_state("венера")
    mind_reply(miss, "что такое красная планета")
    repl_learn("красная планета это марс", miss)
    mind_reply(miss, "что такое красная планета")
    expect("хвост: промах честен",
           miss.guess.hits() == 0 and miss.guess.tried() == 1,
           "{}/{}".format(miss.guess.hits(), miss.guess.tried()))
    # Слово старого знания: звучит в ответе, но ветвь его ЗНАЛА —
    # догадке не считается (догадка главнее знания не бывает).
    stale = _tail_state("звезда")
    mind_reply(stale, "что такое красная планета")
    repl_learn("красная планета это звезда", stale)
    mind_reply(stale, "что такое красная планета")
    expect("хвост: слово старого знания — не попадание",
           stale.guess.hits() == 0 and stale.guess.tried() == 1,
           "{}/{}".format(stale.guess.hits(), stale.guess.tried()))


def check_summary_tail_life() -> None:
    """Хвост сводки: оборот жизни — ожидание, наука, свежая сверка."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Корма три раза: follows живы (догадка продолжается словами
    # речи), а СМЫСЛА слова ещё мало (меньше MEANING_MEET встреч —
    # соседей сводка не показывает: known пуст, свёрка чиста).
    for _ in range(3):
        state.embed.hear("фыба омлет сосед")
    first = mind_reply(state, "что ты знаешь про фыба")
    expect("сводка: хвост прозвучал, ожидание живёт",
           "подсказывает продолжение" in first
           and state.guess.waiting() == 1, first[-120:])
    repl_learn("фыба это омлет", state)
    second = mind_reply(state, "что ты знаешь про фыба")
    expect("сводка: наука отвечена фактом",
           "омлет" in second, second[:120])
    expect("сводка: свежая сверка случилась",
           state.guess.tried() == 1 and state.guess.waiting() == 0,
           "tried {} waiting {}".format(state.guess.tried(),
                                        state.guess.waiting()))
    expect("сводка: догадка назвала свежее слово знания — попадание",
           state.guess.hits() == 1,
           "{}/{}".format(state.guess.hits(), state.guess.tried()))


def check_old_format() -> None:
    """Старый формат файла: мера этапа 193 читается без старого знания."""
    data = isolated_data_dir()
    try:
        from agi.system import files, paths

        files.write_text(
            paths.guess_path(),
            json.dumps({"hits": 3, "tried": 4,
                        "wait": {"старая фраза": ["правда"]}},
                       ensure_ascii=False, sort_keys=True))
        from agi.core.state import AppState

        state = AppState()
        expect("формат: старое ожидание читается",
               state.guess.waiting() == 1, str(state.guess.waiting()))
        state.guess.check("старая фраза", "ответ со словом правда")
        expect("формат: старая свёрка — по всему ответу (знания нет)",
               state.guess.hits() == 4 and state.guess.tried() == 5,
               "{}/{}".format(state.guess.hits(), state.guess.tried()))
        # Новый формат переживает перезапуск целиком.
        state.guess.note("новая фраза", ["слово"], "старое знание")
        restarted = AppState()
        expect("формат: новое ожидание со старым знанием живёт",
               restarted.guess.waiting() == 1,
               str(restarted.guess.waiting()))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_live_program() -> None:
    """Живая программа: хвост догадки в диалоге — мера растёт честно."""
    data = isolated_data_dir()
    try:
        from checklib import run_program

        speech = "планета это звезда\n" \
            + "красная планета марс сосед\n" * FEED_TIMES
        talk = (speech + "что такое красная планета\n"
                + "красная планета это марс\n"
                + "что такое красная планета\n"
                + "статус\nвыход\n")
        live = run_program(talk).stdout
        ok = "нейро-догадка" in live and "1 из 1" in live
        expect("живой запуск: статус называет меру хвоста", ok,
               live[-400:] if not ok else "")
        expect("живой запуск: хвост догадки звучал в диалоге",
               "подсказывает продолжение" in live, live[-600:])
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 200 одной командой."""
    check_strip_brick()
    check_fresh_rule()
    check_echo_guard()
    check_own_turn_guard()
    check_word_tail_life()
    check_summary_tail_life()
    check_old_format()
    check_live_program()


if __name__ == "__main__":
    run_all()
