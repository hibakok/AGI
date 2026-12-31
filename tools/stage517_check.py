# -*- coding: utf-8 -*-
"""Проверка этапа 517 — ПАМЯТЬ РАЗГОВОРА (agi/stream/talkmem.py, Stream.context/turn/school,
core/streammind.startup): голос обучаемой модели отвечает по разговору, а не по одной фразе.

Быстрая (секунды, профиль TINY). Что доказывает:
0. Обратная совместимость: свежий Поток строит контекст одной фразой — как до этапа.
1. Память: оборот пишется токенами потока учёбы; контекст следующей фразы начинается
   памятью и кончается маркерами ответа; память обрезается слева (хвост); фраза длиннее
   окна сохраняет маркеры ответа в конце.
2. ПОВЕДЕНИЕ (отрицательный контроль): одна и та же короткая фраза после разных
   оборотов получает разные ответы; без памяти (старый контекст — одна фраза) ответ
   от истории не зависит.
3. Старт: память прошлой встречи восстанавливается из уже услышанных строк журнала
   без учёбы (шагов модели не прибавляется); слышится только услышанное.
Запуск: python3 tools/stage517_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream import talkmem  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import AGENT_ID, END_ID, USER_ID  # noqa: E402

LIVE_ORDER = TINY._replace(order=6)   # порядок счёта живой модели: контекст достаёт до истории (в TINY он 4)

FAILED = []
T0 = time.time()
TOTAL = 0


def expect(name: str, cond: bool, detail: str = "") -> None:
    global TOTAL
    TOTAL += 1
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def alone(st: Stream, text: str) -> list:
    """Старый контекст (до этапа): одна фраза с маркерами, без памяти."""
    return [USER_ID] + st.vocab.encode(text) + [END_ID, AGENT_ID]


def first_word(st: Stream, ctx: list):
    """Первое слово продолжения и его вероятность (или None)."""
    found = st.forecast(ctx)
    if not found or not found[0]:
        return None
    return st.vocab.word_of(found[0][0]), found[1][0]


def check_memory() -> None:
    """Память разговора: запись, контекст, усечение."""
    st = Stream(TINY)
    expect("свежий Поток: контекст — только фраза (как до этапа)", st.context("привет") == alone(st, "привет"))
    st.turn("это кот", "барсик")
    ids = talkmem.turn_ids(st.vocab, "это кот", "барсик")
    expect("оборот записан в память токенами потока учёбы (<п> … <к> <а> … <к>)",
           st.talk.ids == ids and ids[0] == USER_ID and ids[-1] == END_ID and AGENT_ID in ids)
    expect("контекст следующей фразы: память, затем фраза с маркерами ответа",
           st.context("как его зовут") == ids + alone(st, "как его зовут"))
    expect("школьная пара пишется той же формой оборота (единый источник)",
           talkmem.turn_ids(st.vocab, "а", "б") == [USER_ID] + st.vocab.encode("а") + [END_ID, AGENT_ID]
           + st.vocab.encode("б") + [END_ID])
    for i in range(12):
        st.turn("расскажи про день %d" % i, "день номер %d был хорош" % i)
    ctx = st.context("а теперь")
    limit = st.config.window - 1
    expect("память заполняет окно и обрезается слева: длина окно − 1, в конце — маркеры ответа",
           len(ctx) == limit and ctx[-2:] == [END_ID, AGENT_ID] and ctx != alone(st, "а теперь"),
           "длина %d из %d" % (len(ctx), limit))
    every = ids[:]
    for i in range(12):
        every += talkmem.turn_ids(st.vocab, "расскажи про день %d" % i, "день номер %d был хорош" % i)
    expect("в памяти — только хвост: предел — окно памяти разговора", st.talk.ids == every[-(st.config.talk - 1):] and ids not in st.talk.ids)
    ctx = st.context(" ".join("слово%d" % i for i in range(100)))
    expect("фраза длиннее окна: контекст — её хвост, маркеры ответа живы",
           len(ctx) == limit and ctx[-2:] == [END_ID, AGENT_ID])


def check_behaviour() -> None:
    """Одна фраза — разные ответы по разговору; без памяти ответ от истории не зависит."""
    st = Stream(LIVE_ORDER)
    for _ in range(5):
        st.turn("кто это", "кот")
        st.turn("цвет", "рыжий")
        st.turn("кто это", "пёс")
        st.turn("цвет", "чёрный")
    st.turn("кто это", "кот")
    with_cat = first_word(st, st.context("цвет"))
    alone_cat = first_word(st, alone(st, "цвет"))
    st.turn("кто это", "пёс")
    with_dog = first_word(st, st.context("цвет"))
    alone_dog = first_word(st, alone(st, "цвет"))
    ok = with_cat is not None and with_dog is not None
    expect("С ПАМЯТЬЮ: «цвет» после «кот» — рыжий", ok and with_cat[0] == "рыжий" and with_cat[1] >= 0.55, str(with_cat))
    expect("С ПАМЯТЬЮ: та же фраза после «пёс» — чёрный", ok and with_dog[0] == "чёрный" and with_dog[1] >= 0.55, str(with_dog))
    expect("КОНТРОЛЬ без памяти: ответ одной фразе от истории не зависит",
           alone_cat is not None and alone_cat[0] == alone_dog[0], "%s / %s" % (alone_cat, alone_dog))
    expect("КОНТРОЛЬ без памяти: уверенность заметно ниже (истории нет — выбор двусмыслен)",
           ok and alone_cat is not None and max(with_cat[1], with_dog[1]) > alone_cat[1] + 0.2, str(alone_cat))


def check_restore() -> None:
    """Старт: память прошлой встречи из журнала без учёбы."""
    lines = ["[21:00:01] === сессия 31.12.2026 21:00:01 ===",
             "[21:00:02] П: привет",
             "[21:00:03] А: привет, друг",
             "[21:00:05] П: как дела",
             "[21:00:06] А: хорошо"]
    st = Stream(TINY)
    done = talkmem.restore(st, lines, len(lines))
    want = talkmem.turn_ids(st.vocab, "привет", "привет, друг") + talkmem.turn_ids(st.vocab, "как дела", "хорошо")
    expect("оборот прошлей встречи вспомнен из журнала (два оборота)", done == 2, str(done))
    expect("память равна оборотам токенами потока учёбы; модель не училась", st.talk.ids == want and st.steps == 0 and st.tokens == 0)
    expect("первая фраза новой встречи видит прошлую", st.context("а что дальше") == want + alone(st, "а что дальше"))
    st2 = Stream(TINY)
    talkmem.restore(st2, lines, 3)
    expect("вспоминается только услышанное (3 строки — один оборот)",
           st2.talk.ids == talkmem.turn_ids(st2.vocab, "привет", "привет, друг"))
    st3 = Stream(TINY)
    talkmem.restore(st3, lines, 0)
    expect("ничего не услышано — память пуста", st3.talk.ids == [])


def check_measure() -> None:
    """Живая мера: предложение ученика с памятью против порождения без памяти; строка «статуса»."""
    from agi.core import apprentice
    from agi.core.apprenticestore import ApprenticeStore
    st = Stream(LIVE_ORDER)
    for _ in range(5):
        st.turn("кто это", "кот")
        st.turn("цвет", "рыжий")
        st.turn("кто это", "пёс")
        st.turn("цвет", "чёрный")
    st.turn("кто это", "кот")
    echo = type("S", (), {"stream": st, "apprentice": ApprenticeStore()})()
    one = apprentice.propose("цвет", echo)
    st.turn("кто это", "пёс")
    two = apprentice.propose("цвет", echo)
    expect("мера: два предложения с памятью посчитаны", st.talk.asked == 2, str(st.talk.asked))
    expect("мера: изменившееся предложение одно — где память дала «рыжий» вместо «чёрный»",
           st.talk.changed == 1 and one is not None and two is not None
           and " ".join(one[0]) == "рыжий" and " ".join(two[0]) == "чёрный", "%s / %s" % (one and one[0], two and two[0]))
    expect("строка «статуса» называет меру памяти", "память разговора изменила 1 из 2 предложений" in apprentice.status_line(echo),
           apprentice.status_line(echo))


def check_features() -> None:
    """Веса (взгляд, обобщающий по признакам) видят память разговора: признаки прошлого ответа и прошлой фразы."""
    from agi.stream.features import _key, featurize
    st = Stream(LIVE_ORDER)
    for _ in range(6):
        st.turn("кто это", "кот")
        st.turn("цвет", "рыжий")
        st.turn("кто это", "пёс")
        st.turn("цвет", "чёрный")
    cat, dog, red, black = (st.vocab.id_of(one) for one in ("кот", "пёс", "рыжий", "чёрный"))
    ask, who = st.vocab.id_of("цвет"), st.vocab.id_of("кто")
    st.turn("кто это", "кот")
    keys = featurize(st.context("цвет"), st.vocab, st.classes)
    expect("признаки с памятью: прошлое слово ответа «кот», голова прошлой фразы «кто», пара с головой вопроса",
           _key(21, cat) in keys and _key(22, who) in keys and _key(24, cat, ask) in keys, str(len(keys)))
    how = st.vocab.id_of("как")
    keys = featurize(st.context("как цвет"), st.vocab, st.classes)
    expect("пара «прошлое слово + голова вопроса» — у фразы с головой («как цвет»)",
           _key(21, cat) in keys and _key(24, cat, how) in keys, str(len(keys)))
    bare = featurize(alone(st, "как цвет"), st.vocab, st.classes)
    expect("контроль: контекст одной фразы признаков памяти не имеет",
           not any(one in bare for one in (_key(21, cat), _key(22, who), _key(24, cat, how))))
    st.turn("кто это", "пёс")
    keys = featurize(st.context("цвет"), st.vocab, st.classes)
    expect("после «пёс» признак прошлого слова — «пёс»", _key(21, dog) in keys and _key(21, cat) not in keys)


def run_all() -> None:
    """Все проверки этапа 517."""
    check_memory()
    check_behaviour()
    check_restore()
    check_measure()
    check_features()
    spent = time.time() - T0
    print("Этап 517: %d проверок, %d красных, %.1f с" % (TOTAL, len(FAILED), spent))
    for name in FAILED:
        print("  КРАСНО: " + name)
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
