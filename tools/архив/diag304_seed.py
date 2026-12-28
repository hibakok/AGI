# -*- coding: utf-8 -*-
"""Диагностика сессии этапа 304: живой ли монтаж 1 этапа 303.

Вопрос (не доверяем документации — мерим код): embedtail.finish
начинается сторожем «resolve(обрезок) is not None -> None (слово
целое)». Но живой оборот слышит фразу embed.hear-ом ДО мышления:
обрезок «плыв» ЗАВОДИТСЯ в словарь модели слов СВЕЖИМ словом
(0 встреч) и resolve возвращает его САМОГО — сторож видит «целое»
и снимает достройку. Если так, монтаж 1 НИКОГДА не звучал в живом
обороте (проверки этапа 303 учили состояние иначе — обрезок не
заводился в словарь перед finish).

Второй вопрос: эхо-фильтр finish получает spoken=resolved семени;
в живом обороте свежий «плыв» резолвится собой и попадает в spoken
— достроенное «плывёт» родственно «плыв» (morph.alike) и умирает
на эхе. Проверяем оба стража живым запуском.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.core import embedspeak, embedwords  # noqa: E402

TEACH = [
    "мурена это морская рыба",
    "мурена живёт в океане",
    "кит плывёт быстро",
    "щука плывёт тихо",
    "осётр живёт на глубине",
]


def main():
    state = AppState(ram=True)
    for _ in range(20):
        for phrase in TEACH:
            repl.turn(phrase, state)
    print("MEANING_MEET =", state.embed.meaning_meet)
    # Свежий оборот-обрезок: что видит семя ДО и ПОСЛЕ него.
    seed_before = embedspeak._seed("щука плыв", state)
    print("семя ДО оборота:", seed_before)
    answer = repl.turn("щука плыв", state)
    print("ответ оборота:", answer.replace("\n", " | ")[:110])
    seed_after = embedspeak._seed("щука плыв", state)
    print("семя ПОСЛЕ оборота:", seed_after)
    print("resolve('плыв') =", repr(state.embed.resolve("плыв")))
    print("seen('плыв') =", embedwords.seen(state.embed, "плыв"))
    print("«плывёт» в семени?",
          any(word == "плывёт" for word in seed_after))
    # Рост «смысла» обрезка: сколько ещё фраз надо, чтобы
    # resolve('плыв') стал «смыслом» (видит родню/себя со смыслом).
    for i in range(4):
        repl.turn(TEACH[i % len(TEACH)], state)
        print("после {} фраз: seen('плыв')={}, resolve={}".format(
            i + 1, embedwords.seen(state.embed, "плыв"),
            repr(state.embed.resolve("плыв"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
