# -*- coding: utf-8 -*-
"""Проверки этапа 191 (порождение в знакомых словах: пробел закрывается
догадкой).

Шаг 2 столпа «Порождение» (Глобальные планы, уровень 10; ревизия 5
разбора — главный остаток «Обучаемой основы»): этап 190 дал порождение
только на место полной тишины цепочки, а ветвь «знакомые слова» —
рабочая ветвь с ЧАСТИЧНЫМ знанием — отвечала знанием и честным
«не знаю», не используя продолжение из нейро-модели даже при живом
материале (догадка жила только последним шансом). Этап 191 достраивает
ответ по знакомым словам догадкой продолжения: знание — главное,
догадка звучит после него.

Что проверяется (живыми пробами по коду):

1. ДОСТРОЙКА: при частичном знании и живом материале модели ответ
   ветви содержит И знание («Про «X» я знаю…»), И догадку
   («нейро-модель опыта подсказывает продолжение» с пометкой
   «вывод, не факт»), И зов научить ПРАВИЛЬНОМУ ответу;
2. ПОРЯДОК ЧЕСТЕН: строка знания стоит РАНЬШЕ строки догадки —
   знание главное, догадка после него;
3. БЕЗ МАТЕРИАЛА — ТЕКСТ ПРЕЖНИЙ ДО БУКВЫ: тишина догадки честна
   (нет речи опыта — прежний ответ, без догадки и со старым зовом
   «Скажите мне ответ целиком»);
4. СЛОВА ДОГАДКИ — ТОЛЬКО СЛОВА ЖИВОЙ РЕЧИ пользователя (heard_user,
   книга происхождения слов этапа 190): шаблоны собственных ответов
   в достройку не протекают;
5. КИРПИЧИК ОДИН: embedspeak.guess возвращает те же слова, что
   звучат в самостоятельной догадке embedspeak.reply (порождение —
   один кирпичик на все ветви);
6. ДЕТЕРМИНИЗМ: один и тот же опыт — одна и та же достройка;
7. ВИД ВЕТВИ ПРЕЖНИЙ: причина «знакомые слова фразы» — статистика
   методов и модель ветвей видят ветвь своей строкой (достройка —
   внутри ветви, прецедент — сводка с рядом нейро-модели, этап 180);
8. ЗОНА ЖИВЁТ: догадка — не знание (no_answer), фраза честно ждёт
   научения слепой зоной, научение закрывает её фактом;
9. ЖИВАЯ ПРОГРАММА: настоящий запуск — достройка видна в диалоге,
   переживает перезапуск (модель в embed.json, знание в memory.json).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_learn, run_program

# Речь опыта — та же, что у этапа 190 (проверки одной семьи честно
# сравнимы): фразовые пары строят продолжения «ели -> суп -> хлебом»,
# слова шаблонов собственных ответов сюда не входят.
SPEECH = ("мы ели рыбу с картошкой\n"
          "я люблю рыбу жареную\n"
          "мама готовит рыбу вкусно\n"
          "мы ели суп с хлебом\n")

# Речь ЖИВОЙ пробы: две реплики без повтора структуры «X ели Y» —
# повтор структуры в двух фразах выучил бы связь-глагол (этап 177),
# и вопрос перехватила бы ветвь связей ДО порождения (находка живой
# пробы этапа 190): порождение честно живёт ПОСЛЕ знания.
LIVE_SPEECH = ("мы ели рыбу с картошкой\n"
               "я люблю рыбу жареную\n")

# Фраза живой пробы: знакомое слово («картошкой» — форма факта
# «картошка») делится знанием, модель имеет продолжение — достройка
# звучит; «ели» короче MIN_WORD_LEN, знанием не считается.
PHRASE = "а что мы ели с картошкой"


def _fed_state():
    """Состояние с речью опыта и фактом о знакомом слове фразы."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for line in SPEECH.strip().split("\n"):
        state.embed.hear(line)
    # Знание о слове фразы — сказанное определение (путь потока).
    state.memory.set_fact("картошка", "гарнир к рыбе", "из разговора")
    return state


def check_completion_by_generation() -> None:
    """Достройка: знание + догадка + зов правильному ответу."""
    from agi.core import mind

    state = _fed_state()
    reply, reason, confidence = mind.think_with_source(PHRASE, state)
    expect("достройка: причина — знакомые слова (ветвь прежняя)",
           reason.startswith("знакомые слова"), reason)
    expect("достройка: знание прозвучало",
           "Про «картошкой» я знаю" in reply, reply[:160])
    expect("достройка: догадка прозвучала",
           "нейро-модель опыта подсказывает продолжение" in reply, reply)
    expect("достройка: пометка честности — вывод, не факт",
           "вывод, не факт" in reply, reply)
    expect("достройка: зов зовёт ПРАВИЛЬНЫЙ ответ",
           "Скажите мне правильный ответ целиком" in reply, reply[-120:])
    expect("достройка: уверенность ветви прежняя",
           confidence == "не уверен", confidence)
    # Порядок честен: знание — раньше догадки (главное — первым).
    know_at = reply.index("Про «картошкой» я знаю")
    guess_at = reply.index("нейро-модель опыта подсказывает")
    expect("порядок: знание раньше догадки", know_at < guess_at,
           "{} против {}".format(know_at, guess_at))


def check_silence_without_material() -> None:
    """Без материала текст прежний до буквы: тишина догадки честна."""
    from agi.core import embedspeak, mind
    from agi.core.state import AppState

    # Тот же факт о знакомом слове, но НИ ОДНОЙ реплики опыта: модель
    # пуста — догадке нечего продолжать.
    state = AppState(ram=True)
    state.memory.set_fact("картошка", "гарнир к рыбе", "из разговора")
    expect("тишина: кирпичик догадки молчит",
           embedspeak.guess(PHRASE, state) is None)
    reply, reason, _confidence = mind.think_with_source(PHRASE, state)
    expect("тишина: причина — знакомые слова (ветвь прежняя)",
           reason.startswith("знакомые слова"), reason)
    expect("тишина: догадки в ответе нет",
           "нейро-модель опыта подсказывает" not in reply, reply)
    expect("тишина: зов прежний — ответ целиком",
           "Скажите мне ответ целиком" in reply, reply[-120:])
    expect("тишина: зова правильного ответа нет (догадки не было)",
           "правильный ответ целиком" not in reply, reply[-120:])


def check_guess_words_are_user_speech() -> None:
    """Слова догадки — только слова живой речи пользователя."""
    from agi.core import embedspeak, embedwords

    state = _fed_state()
    guessed = embedspeak.guess(PHRASE, state)
    expect("слова: кирпичик догадки ответил", guessed is not None)
    if guessed is None:
        return
    expect("слова: все — живая речь пользователя",
           all(embedwords.heard_user(state.embed, word) for word in guessed),
           str(guessed))
    vocab = set(state.embed.all_words())
    expect("слова: все — словарь модели",
           all(word in vocab for word in guessed), str(guessed))


def check_same_brick_as_stage190() -> None:
    """Кирпичик один: guess даёт те же слова, что reply этапа 190."""
    from agi.core import embedspeak

    state = _fed_state()
    guessed = embedspeak.guess(PHRASE, state)
    spoken = embedspeak.reply(PHRASE, state)
    expect("кирпичик: самостоятельная догадка жива", spoken is not None)
    if spoken is None or guessed is None:
        return
    quoted = spoken[0].split("«", 1)[1].split("»", 1)[0].split()
    expect("кирпичик: слова догадки совпадают", quoted == guessed,
           "{} против {}".format(quoted, guessed))


def check_determinism() -> None:
    """Детерминизм: один опыт — одна достройка."""
    from agi.core import mind

    first = mind.think_with_source(PHRASE, _fed_state())
    second = mind.think_with_source(PHRASE, _fed_state())
    expect("детерминизм: достройка одна и та же", first == second)


def check_kind_and_zone() -> None:
    """Вид ветви прежний, зона живёт (догадка — не знание)."""
    from agi.core import answerkind

    state = _fed_state()
    _reply, reason, _confidence = mind_reply(PHRASE, state)
    expect("вид: статистика видит знакомые слова",
           answerkind.kind(reason) == "знакомые слова",
           answerkind.kind(reason))
    expect("зона: догадка не закрывает фразу",
           answerkind.no_answer(reason), reason)
    # Зоны пишет цикл диалога (repl.note_gap) — тот же путь, что
    # у живой реплики (прецедент — этап 190).
    state = _fed_state()
    repl_learn(PHRASE, state)
    stored = [phrase for phrase, _count in state.gaps.items()]
    expect("зона: фраза записана слепой зоной",
           any("ели" in phrase and "картошкой" in phrase
               for phrase in stored), str(stored))


def mind_reply(phrase: str, state):
    """Ответ мышления на фразу без записи зоны (для проверки вида)."""
    from agi.core import mind

    return mind.think_with_source(phrase, state)


def check_live_program() -> None:
    """Живая программа: достройка в диалоге и переживает перезапуск."""
    data = isolated_data_dir()
    try:
        first = run_program(LIVE_SPEECH
                            + "картошка это гарнир к рыбе\n"
                            + PHRASE + "\nвыход\n").stdout
        ok = ("Про «картошкой» я знаю" in first
              and "нейро-модель опыта подсказывает продолжение" in first)
        expect("живой запуск: знание и догадка в одном ответе", ok,
               first[-500:] if not ok else "")
        # Перезапуск: модель (embed.json) и знание (memory.json) живы —
        # НОВАЯ формулировка фразы достраивается догадкой. Этап 233
        # (столп «Ученик мышления»): повтор ТОЙ ЖЕ фразы после ответа
        # с догадкой — исход «прошлый ответ не помог», достройка той
        # фразы отступает (знание ветви остаётся); суть проверки —
        # живость модели и знания, а не повтор текста.
        second = run_program("что мы ели с картошкой\nвыход\n").stdout
        ok = ("Про «картошкой» я знаю" in second
              and "нейро-модель опыта подсказывает продолжение" in second)
        expect("живой запуск: достройка пережила перезапуск "
               "(новая формулировка — повтор той же фразы теперь "
               "исход этапа 233)", ok,
               second[-500:] if not ok else "")
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 191 одной командой."""
    check_completion_by_generation()
    check_silence_without_material()
    check_guess_words_are_user_speech()
    check_same_brick_as_stage190()
    check_determinism()
    check_kind_and_zone()
    check_live_program()


if __name__ == "__main__":
    run_all()
