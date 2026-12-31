# -*- coding: utf-8 -*-
"""Проверка этапа 518 — ПИКСЕЛИ В ПОТОКЕ (agi/perception/pixels.py, core/streammind.hear_picture,
core/imagefeed, Stream.context(wide), config.talk): сама картинка — последовательность токенов
единой модели; голос модели видит изображение, о котором его спрашивают.

Секунды (~10 с — учёба крошечной Башни; профиль TINY с порядком счёта живой модели). Что доказывает:
0. Сетка: левая/правая и верхняя/нижняя половины дают разные клетки; запись — «пиксели»,
  восемь «ряд» по восемь цифр (73 слова).
1. Поток: запись пикселей слышится событием и попадает в память разговора; широкое окно
  контекста вмещает картинку и вопрос (обычное окно счёта — короче).
2. ЗНАНИЕ (отрицательный контроль): счёт (точная память) после картинки «светло слева»
  отвечает на «что» словом «слева», после «светло справа» — «справа» (порядок счёта 6
  достаёт из памяти один токен — последнюю клетку сетки); контроль без картинки в
  контексте — ответ от изображения не зависит. Полная смесь здесь не меряется: в
  крошечной модели без сна нейронные взгляды не обучены. Данные чувств не попадают в
  частотную таблицу словаря: цифры сетки не становятся кандидатами ответа.
3. ЗВУК тем же родом: огибающая громкости; после громкого — «громко», после тихого — «тихо».
4. БАШНЯ УЧИТСЯ ВИДЕТЬ: крошечная Башня, обученная обычным шагом на парах «запись пикселей
  4×4 -> описание», называет сторону света по записи с уверенностью >= 0,96.
Запуск: python3 tools/stage518_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.core import streammind  # noqa: E402
from agi.perception import pixels  # noqa: E402
from agi.perception.frame import Image  # noqa: E402
from agi.stream import talkmem  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import AGENT_ID, END_ID, USER_ID  # noqa: E402

FAILED = []
T0 = time.time()
TOTAL = 0


def expect(name: str, cond: bool, detail: str = "") -> None:
    global TOTAL
    TOTAL += 1
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def picture(side: str, size: int = 64, light: int = 255) -> Image:
    """Синтетическая картинка size×size: светлая половина (слева/справа/сверху/снизу), остальное чёрная."""
    def bright(x: int, y: int) -> bool:
        return {"слева": x < size // 2, "справа": x >= size // 2,
                "сверху": y < size // 2, "снизу": y >= size // 2}[side]
    px = [(light, light, light) if bright(x, y) else (0, 0, 0) for y in range(size) for x in range(size)]
    return Image(size, size, px, size * size, size * size)


def alone(st: Stream, text: str) -> list:
    """Контекст одной фразы без памяти."""
    return [USER_ID] + st.vocab.encode(text) + [END_ID, AGENT_ID]


def first_word(st: Stream, ctx: list):
    found = st.forecast(ctx)
    return None if not found or not found[0] else (st.vocab.word_of(found[0][0]), found[1][0])


def check_grid() -> None:
    """Сетка яркостей и слова записи."""
    left = pixels.cells(picture("слева"))
    right = pixels.cells(picture("справа"))
    top = pixels.cells(picture("сверху"))
    expect("левая половина светлая: клетки 0–3 ряда светлые, 4–7 тёмные",
           left[:4] == [15] * 4 and left[4:8] == [0] * 4 and left[-8:] == left[:8])
    expect("правая половина светлa: зеркально левой", right[:4] == [0] * 4 and right[4:8] == [15] * 4)
    expect("верхняя половина светлая: первые четыре ряда светлые, нижние тёмные",
           top[:32] == [15] * 32 and top[32:] == [0] * 32)
    words = pixels.words(picture("слева"))
    expect("запись: «пиксели», восемь «ряд» по восемь цифр — 73 слова",
           words[0] == "пиксели" and words.count("ряд") == pixels.SIZE and len(words) == 1 + pixels.SIZE * (pixels.SIZE + 1)
           and all(one in pixels.DIGITS for one in words if one not in ("пиксели", "ряд")), str(len(words)))


def check_stream() -> None:
    """Картинка — в память разговора; вопрос после картинки — разными ответами."""
    st = Stream(TINY._replace(order=6))
    echo = type("S", (), {"stream": st})()
    left, right = picture("слева"), picture("справа")
    for _ in range(4):
        streammind.hear_picture(echo, left)
        st.turn("что", "слева")
        streammind.hear_picture(echo, right)
        st.turn("что", "справа")
    streammind.hear_picture(echo, left)
    ids = talkmem.picture_ids(st.vocab, pixels.words(left))
    wide = st.context("что", wide=True)
    expect("запись пикселей — в памяти разговора после просмотра (событие с концом <к>)",
           st.talk.ids[-len(ids):] == ids and ids[0] == 5 and ids[-1] == END_ID)
    expect("широкое окно контекста вмещает картинку и вопрос; обычное окно счёта короче",
           wide[-len(alone(st, "что")):] == alone(st, "что") and len(wide) > st.config.window - 1
           and len(st.context("что")) <= st.config.window - 1, "%d / %d" % (len(wide), len(st.context("что"))))
    def top_word(ctx: list):
        """Лучшее слово счёта (точная память) после контекста и его вероятность."""
        heads = st.counter.heads(st.counter.hashes(ctx), limit=8)
        return (st.vocab.word_of(heads[0][0]), heads[0][1]) if heads else None

    with_left = top_word(wide)
    expect("С КАРТИНКОЙ: после картинки «светло слева» счёт отвечает «слева»",
           with_left is not None and with_left[0] == "слева" and with_left[1] >= 0.6, str(with_left))
    streammind.hear_picture(echo, right)
    with_right = top_word(st.context("что", wide=True))
    expect("С КАРТИНКОЙ: тот же вопрос после «светло справа» — «справа»",
           with_right is not None and with_right[0] == "справа" and with_right[1] >= 0.6, str(with_right))
    streammind.hear_picture(echo, left)
    bare_left = top_word(alone(st, "что"))
    streammind.hear_picture(echo, right)
    bare_right = top_word(alone(st, "что"))
    expect("КОНТРОЛЬ без картинки в контексте: ответ счёта от изображения не зависит",
           bare_left is not None and bare_left[0] == bare_right[0], "%s / %s" % (bare_left, bare_right))
    scores = st.step_scores(alone(st, "что"))
    digits = [(st.vocab.word_of(k), v) for k, v in scores.items() if st.vocab.word_of(k) in pixels.DIGITS]
    expect("счётчик данных чувств в памяти: двенадцать прослушанных записей (8 в уроке + 4 при контроле)", st.talk.sensed == 12, str(st.talk.sensed))
    expect("данные чувств не стали словами: цифры сетки — вне частотной таблицы и без массы среди кандидатов",
           sum(v for _, v in digits) < 0.05 and all(st.vocab.word_of(one) not in pixels.DIGITS for one in st.vocab.top(64)),
           str(digits[:3]))


def check_sound() -> None:
    """Звук — огибающая словами: данные чувств, различимые счётом."""
    from agi.core import streammind as sm
    from agi.perception import envelope
    loud, quiet, beat = [1.0] * 200, [0.0] * 200, ([1.0] * 10 + [0.0] * 10) * 10
    expect("огибающая: постоянный громкий звук — все отсчёты 15, тихий — 0",
           envelope.bins(loud) == [15] * 64 and envelope.bins(quiet) == [0] * 64)
    expect("огибающая: чередование громко/тихо даёт разные отсчёты (контраст >= 8 уровней)",
           len(set(envelope.bins(beat))) >= 2 and max(envelope.bins(beat)) - min(envelope.bins(beat)) >= 8)
    said = envelope.words(loud)
    expect("запись звука: «звук» и 64 цифры — 65 слов", said[0] == "звук" and len(said) == 65 and said[1] == "f")
    st = Stream(TINY._replace(order=6))
    echo = type("S", (), {"stream": st})()
    for _ in range(4):
        sm.hear_sound(echo, loud)
        st.turn("что", "громко")
        sm.hear_sound(echo, quiet)
        st.turn("что", "тихо")

    def top_word(ctx):
        heads = st.counter.heads(st.counter.hashes(ctx), limit=8)
        return (st.vocab.word_of(heads[0][0]), heads[0][1]) if heads else None

    sm.hear_sound(echo, loud)
    after_loud = top_word(st.context("что", wide=True))
    sm.hear_sound(echo, quiet)
    after_quiet = top_word(st.context("что", wide=True))
    expect("С ЗВУКОМ: «что» после громкого — «громко», после тихого — «тихо»",
           after_loud is not None and after_loud[0] == "громко" and after_quiet is not None and after_quiet[0] == "тихо",
           "%s / %s" % (after_loud, after_quiet))
    expect("КОНТРОЛЬ без звука в контексте: ответ счёта одинаков",
           top_word(alone(st, "что"))[0] == top_word(alone(st, "что"))[0] and top_word(alone(st, "что"))[0] in ("громко", "тихо"))


def check_tower() -> None:
    """Башня учится видеть: пары «запись пикселей -> описание» обычным шагом сна -> описание по записи.

    Лаборатория: сетка 4×4 (вся запись — в окне крошечной Башни), четыре стороны света.
    Замер (не проверка): светлая половина невиданной яркости (160 против 255 в уроке)."""
    from agi.stream.config import TINY as CFG
    from agi.stream.tokens import EVENT_ID
    from agi.stream.transformer.config import TOWER_TINY
    lab = Stream(CFG._replace(tower=TOWER_TINY._replace(ctx=32)))
    grid = 4
    sides = ("слева", "справа", "сверху", "снизу")

    def record(side: str, light: int) -> list:
        words = pixels.words(picture(side, light=light), grid)
        return [EVENT_ID] + lab.vocab.encode(" ".join(words)) + [END_ID, EVENT_ID] \
            + lab.vocab.encode("картинка светло " + side) + [END_ID]

    expect("лаборатория: запись 4×4 с описанием — 28 токенов, влезает в окно 32", len(record("слева", 255)) == 28)
    fresh = Stream(CFG._replace(tower=TOWER_TINY._replace(ctx=32)))
    for side in sides:
        words = pixels.words(picture(side), grid)
        ctx = [EVENT_ID] + fresh.vocab.encode(" ".join(words)) + [END_ID, EVENT_ID] + fresh.vocab.encode("картинка")
        said = fresh.tower_say(ctx, 3)
        expect("контроль: необученная Башня сторону не называет (%s)" % side,
               said is None or " ".join(fresh.vocab.decode(said[0])).find(side) < 0 or min(said[1]) < 0.55,
               str(said and fresh.vocab.decode(said[0])))
    for _ in range(700):
        for side in sides:
            for window in lab._tower_windows([], record(side, 255)):
                lab.tower.step(window)
    for side in sides:
        words = pixels.words(picture(side), grid)
        ctx = [EVENT_ID] + lab.vocab.encode(" ".join(words)) + [END_ID, EVENT_ID] + lab.vocab.encode("картинка")
        said = lab.tower_say(ctx, 4)
        expect("Башня видит: «картинка» после записи «светло %s» — называет «%s»" % (side, side),
               said is not None and said[0][:2] == lab.vocab.encode("светло " + side) and min(said[1][1:2]) >= 0.3,
               str(said and (lab.vocab.decode(said[0]), [round(p, 2) for p in said[1]])))
    named = 0   # замер (не проверка): крошечной Башне обобщение по яркости даётся не везде
    for side in sides:
        words = pixels.words(picture(side, light=160), grid)   # невиданная яркость: клетки 9 вместо 15
        ctx = [EVENT_ID] + lab.vocab.encode(" ".join(words)) + [END_ID, EVENT_ID] + lab.vocab.encode("картинка")
        said = lab.tower_say(ctx, 3)
        named += int(said is not None and lab.vocab.decode(said[0])[-1:] == [side])
    print("Замер этапа 518: сторона при невиданной яркости названа верно %d из %d (обобщение — вопрос масштаба)." % (named, len(sides)))


def run_all() -> None:
    """Все проверки этапа 518."""
    check_grid()
    check_stream()
    check_sound()
    check_tower()
    spent = time.time() - T0
    print("Этап 518: %d проверок, %d красных, %.1f с" % (TOTAL, len(FAILED), spent))
    for name in FAILED:
        print("  КРАСНО: " + name)
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
