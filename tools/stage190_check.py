# -*- coding: utf-8 -*-
"""Проверки этапа 190 (порождение из нейро-основы: догадка вместо тишины).

Шаг 1 перевода ветвей мышления на порождение из нейро-основы —
главный остаток столпа «Обучаемая основа» (ревизия 5 разбора,
Глобальные планы, уровень 10): обучаемый субстрат ПРЕДСКАЗЫВАЛ
(тихая мера) и ДОСТАВАЛ по смыслу (соседи), но ни одна ветвь
не ПОРОЖДАЛА ответ — фраза без знания получала статичную тишину
запасного ответа даже при выученных словах. Этап 190 открывает
порождение: вся рукописная цепочка молчит — модель сама продолжает
мысль из опыта итеративным прогнозом (embedspeak.generate),
честно помеченным догадкой.

Что проверяется (живыми пробами по коду):

1. ПОРОЖДЕНИЕ: речь без знания отвечает догадкой из векторов
   (причина «нейро-генерация», уверенность «не уверен», пометка
   «вывод, не факт»), а НЕ статичной тишиной запасного ответа;
2. СЛОВА ДОГАДКИ — только слова реальной речи (кандидаты прогноза
   живут в индексе продолжений модели: выдумывать нечего);
3. ПОВТОРОВ НЕТ: догадка не повторяет слова реплики и не ходит
   по кругу по своим словам; потолок догадки — SPEAK_CAP слов;
4. ТИШИНА ЧЕСТНА: материала нет (слова фразы не разрешаются
   в модель) — запасной ответ остаётся, выдумки без опыта нет;
5. ДЕТЕРМИНИЗМ: один и тот же опыт порождает одну и ту же догадку;
6. ЗОНА ЖИВЁТ: догадка — не знание (no_answer), фраза честно
   ждёт научения — слепая зона записана тем же кирпичиком цикла
   диалога, что и запасной ответ;
7. ВИД ОТВЕТА СВОЙ: «нейро-генерация» — статистика методов
   и модель ветвей видят ветвь своей строкой (не «прочее»
   и не «нейро-ассоциации»);
8. ЗНАНИЕ ГЛАВНЕЕ ДОГАДКИ: наученное фактом («X это Y» путь
   потока) отвечает фактом — порождение уступает знанию;
9. ЖИВАЯ ПРОГРАММА: настоящий запуск — догадка видна в диалоге,
   «статус» называет ветвь своим видом.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_learn, run_program

# Речь опыта: четыре реплики — фразовые пары (переход «реплика ->
# реплика») строят продолжения «ели -> суп -> хлебом», а «картошка»
# собирает собственный контекст. Слова шаблонов собственных ответов
# сюда не входят — догадка строится только ими не может.
SPEECH = ("мы ели рыбу с картошкой\n"
          "я люблю рыбу жареную\n"
          "мама готовит рыбу вкусно\n"
          "мы ели суп с хлебом\n")

# Речь ЖИВОЙ пробы: две реплики без повтора структуры «X ели Y» —
# повтор структуры в двух фразах выучил бы связь-глагол (этап 177),
# и вопрос перехватила бы ветвь связей ДО порождения (живая находка
# проверки): порождение честно живёт ПОСЛЕ знания.
LIVE_SPEECH = ("мы ели рыбу с картошкой\n"
               "я люблю рыбу жареную\n")


def _fed_state():
    """Состояние с речью опыта (как живой разговор без фактов)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for line in SPEECH.strip().split("\n"):
        state.embed.hear(line)
    return state


def check_generation_instead_of_silence() -> None:
    """Порождение: догадка из векторов вместо статичной тишины."""
    from agi.core import embedspeak, mind

    state = _fed_state()
    phrase = "а что мы ели с картошкой"
    reply, reason, confidence = mind.think_with_source(phrase, state)
    ok = reason.startswith("нейро-генерация")
    expect("порождение: причина — нейро-генерация", ok, reason)
    expect("порождение: не запасная тишина",
           "Мне пока нечего ответить" not in reply, reply[:120])
    expect("порождение: пометка честности — вывод, не факт",
           "вывод, не факт" in reply, reply[:160])
    expect("порождение: уверенность — не уверен",
           confidence == "не уверен", confidence)
    expect("порождение: зов научить жив",
           "Скажите мне правильный ответ" in reply, reply[-120:])
    # Слова догадки — только слова реальной речи (словарь модели).
    spoken = embedspeak.reply(phrase, state)
    expect("порождение: кирпичик отвечает", spoken is not None)
    if spoken is None:
        return
    quoted = spoken[0].split("«", 1)[1].split("»", 1)[0].split()
    vocab = set(state.embed.all_words())
    expect("порождение: слова догадки — из речи опыта",
           all(word in vocab for word in quoted), str(quoted))
    expect("порождение: потолок догадки честен",
           len(quoted) <= embedspeak.SPEAK_CAP, str(quoted))


def check_no_repeats() -> None:
    """Повторов нет: догадка не повторяет реплику и не ходит по кругу."""
    from agi.core import embedspeak, text

    state = _fed_state()
    phrase = "а что мы ели с картошкой"
    seed = [state.embed.resolve(word)
            for word in state.embed.content(phrase)]
    seed = [word for word in seed if word is not None]
    guessed = embedspeak.generate(seed, state)
    expect("повторы: догадка не повторяет слова реплики",
           not (set(guessed) & set(seed)), "{} против {}".format(
               guessed, seed))
    expect("повторы: внутри догадки слова не повторяются",
           len(guessed) == len(set(guessed)), str(guessed))


def check_silence_without_material() -> None:
    """Тишина честна: материала нет — запасной ответ остаётся."""
    from agi.core import embedspeak, mind

    state = _fed_state()
    expect("тишина: незнакомые слова — кирпичик молчит",
           embedspeak.reply("фыбва гжель квантовать", state) is None)
    reply, reason, _ = mind.think_with_source("фыбва гжель квантовать",
                                              state)
    expect("тишина: запасной ответ жив",
           reason.startswith("ничего не подошло"), reason)
    expect("тишина: ответ — прежний шаблон",
           "Мне пока нечего ответить" in reply, reply[:80])


def check_no_template_leak() -> None:
    """Шаблоны не протекают: слова собственных ответов — не догадка.

    Словарь модели один на все потоки (этап 187: собственные ответы —
    тоже опыт векторов), и без фильтра слова шаблонов («верного»,
    «знаю» из ответа самой ветви) становились кандидатами порождения —
    ветвь кормила бы сама себя. Решение этапа 190: догадка строится
    только словами живой речи пользователя (heard_user). Проба: пара
    «картошкой -> шаблониум» учена как ответ программы (teach, без
    книги живой речи), догадка про «картошкой» шаблониум не называет.
    """
    from agi.core import embedwords, embedspeak

    state = _fed_state()
    # Пара как от собственного ответа: публичный поток БЕЗ книги речи.
    state.embed.teach(["картошкой"], ["шаблониум"])
    expect("фильтр: пара ответа в модели есть",
           "шаблониум" in state.embed._follows.get("картошкой", {}),
           str(state.embed._follows.get("картошкой")))
    expect("фильтр: слово ответа — не слово живой речи",
           not embedwords.heard_user(state.embed, "шаблониум"))
    guessed = embedspeak.generate(["картошкой"], state)
    expect("фильтр: шаблонного слова в догадке нет",
           "шаблониум" not in guessed, str(guessed))


def check_determinism() -> None:
    """Детерминизм: один опыт — одна догадка."""
    from agi.core import embedspeak

    state = _fed_state()
    phrase = "а что мы ели с картошкой"
    first = embedspeak.reply(phrase, state)
    second = embedspeak.reply(phrase, state)
    expect("детерминизм: одна и та же догадка", first == second)


def check_zone_stays() -> None:
    """Зона живёт: догадка — не знание, фраза ждёт научения."""
    from agi.core import answerkind, gaps, mind
    from agi.core.state import AppState

    state = _fed_state()
    reply, reason, _confidence = repl_learn(
        "а что мы ели с картошкой", state)
    ok = (reason.startswith("нейро-генерация")
          and answerkind.no_answer(reason))
    expect("зона: причина — генерация и не закрывает фразу", ok, reason)
    stored = [phrase for phrase, _count in state.gaps.items()]
    expect("зона: фраза записана слепой зоной",
           any("ели" in phrase and "картошкой" in phrase
               for phrase in stored), str(stored))
    expect("зона: гигиена не считает догадку ответом",
           not gaps.answered("а что мы ели с картошкой", state))
    # Научение закрывает: после факта та же фраза — знанием.
    state2 = _fed_state()
    repl_learn("картошкой это гарнир", state2)
    reply2, reason2, _ = repl_learn("а что мы ели с картошкой", state2)
    expect("зона: наученное закрывает фразу",
           reason2.startswith("знакомые слова"), reason2)


def check_kind_and_priority() -> None:
    """Вид свой и знание главнее: статистика и приоритет ветвей."""
    from agi.core import answerkind, mind
    from agi.core.state import AppState

    state = _fed_state()
    _reply, reason, _confidence = mind.think_with_source(
        "а что мы ели с картошкой", state)
    expect("вид: статистика видит нейро-генерацию",
           answerkind.kind(reason) == "нейро-генерация",
           answerkind.kind(reason))
    # Урок пользователя главнее догадки: наученное отвечало всегда.
    state2 = AppState(ram=True)
    for line in SPEECH.strip().split("\n"):
        state2.embed.hear(line)
    reply, reason, _ = repl_learn("картошка это гарнир к рыбе", state2)
    expect("приоритет: сказанное определение — знанием",
           reason.startswith("из разговора"), reason)
    _r, fact_reason, _c = mind.think_with_source(
        "а что мы ели с картошкой", state2)
    expect("приоритет: знание главнее догадки",
           not fact_reason.startswith("нейро-генерация"), fact_reason)


def check_live_program() -> None:
    """Живая программа: догадка в диалоге и «статус» видит ветвь."""
    data = isolated_data_dir()
    try:
        first = run_program(LIVE_SPEECH
                            + "а что мы ели с картошкой\nвыход\n").stdout
        ok = "нейро-модель опыта подсказывает продолжение" in first
        expect("живой запуск: догадка видна в диалоге", ok,
               first[-400:] if not ok else "")
        second = run_program("статус\nвыход\n").stdout
        expect("живой запуск: статус называет ветвь порождения",
               "нейро-генерация" in second)
        # Рестарт: модель пережила перезапуск — догадка жива на НОВОЙ
        # формулировке. Этап 233 (столп «Ученик мышления»): повтор ТОЙ ЖЕ
        # фразы после ответа с догадкой — исход «прошлый ответ не помог»,
        # догадка той фразы отступает (умолкает порождение, звучит зов
        # научить); суть проверки — живость МОДЕЛИ, а не повтор текста,
        # поэтому после рестарта спрашивается переформулировка.
        third = run_program("что мы ели с картошкой\nвыход\n").stdout
        same = ("нейро-модель опыта подсказывает продолжение" in third)
        expect("живой запуск: догадка пережила перезапуск "
               "(новая формулировка — повтор той же фразы теперь "
               "исход этапа 233)", same)
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 190 одной командой."""
    check_generation_instead_of_silence()
    check_no_repeats()
    check_silence_without_material()
    check_no_template_leak()
    check_determinism()
    check_zone_stays()
    check_kind_and_priority()
    check_live_program()


if __name__ == "__main__":
    run_all()
