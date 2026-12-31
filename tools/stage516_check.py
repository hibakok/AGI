# -*- coding: utf-8 -*-
"""Проверка этапа 516 — ОБДУМЫВАНИЕ: судья исхода, который обобщает
(agi/core/outcomejudge.py), и выбор из кандидатов в диалоге (streamtalk) и мирах
(streamplay).

Быстрая (секунды, профиль TINY). Что доказывает:
0. БЕЗ ОПЫТА судья молчит: узла глубже общего «<к> исход» нет — оценка пуста.
1. СУДЬЯ ОБОБЩАЕТ: ответ, который в ДРУГИХ фразах вёл к переспросу, оценивается
   низко во встреченной впервые фразе; ответ без переспроса — высоко.
2. ЧЕСТНОСТЬ: ответ, не судимый ни в одной фразе, — без оценки; общий конец всех
   записей «<к> исход» знанием про действие не считается.
3. ВЫБОР ИЗ КАНДИДАТОВ (диалог): жадное предложение — ответ с переспросами, среди
   альтернатив есть ответ без них — звучит второй (оценка выше).
4. ОТРИЦАТЕЛЬНЫЙ КОНТРОЛЬ: поток одних неудач не выдвигает хорошего ответа
   (оценка любого предложения ниже 0,3) и голос не звучит.
5. МИРЫ: шаги с исходом пишутся в Поток; ход выбирает судья — действие с большей
   долей побед, а не первое из равных; условие «проигрыш» переворачивает выбор;
   без опыта — прежнее правило и судья не считался.
6. КИРПИЧКИ: forecast с заданным первым словом продолжает от него; step_scores
   даёт вероятности кандидатов одного шага (без опыта — пусто).
Запуск: python3 tools/stage516_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("AGI_STREAM_TINY", "1")   # малая модель: проверка — секунды

from agi.core import outcomejudge, streammind  # noqa: E402
from agi.core.apprentice import words  # noqa: E402
from agi.core.streamplay import StreamPlay, step_head, step_tail  # noqa: E402
from agi.core.streamtalk import BAD, GOOD, REASON, StreamTalk  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import EVENT_ID  # noqa: E402
from agi.worlds import world  # noqa: E402

FAILED = []
PHRASES = ("что такое кит", "где живёт кит", "чем дышит кит")   # три фразы одного опыта
NEW = "что ест кит"                                             # фраза, которой в опыте не было
MISS, HIT = "не знаю", "кит это зверь"                          # ответ с переспросом и без
ASK, OTHER = "кто это", "кит живёт в океане"                     # фраза без слов ответов и второй ответ выбора


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def judged(talk: StreamTalk, phrase: str, reply: str, outcome: str) -> None:
    """Закрыть оборот «фраза -> ответ» исходом: BAD — человек повторил фразу, GOOD — сказал новое."""
    talk.shown(phrase, reply)
    talk.arrive(phrase if outcome == BAD else "а " + phrase)


def run_all() -> int:
    """Все проверки этапа; возврат — число провалов (0 — зелёный)."""
    del FAILED[:]
    began = time.monotonic()

    # 0. Без опыта
    fresh = Stream(TINY)
    check("без опыта судья молчит", outcomejudge.verdict(
        fresh, outcomejudge.record(fresh, "фраза а ответ б", "исход"), GOOD, BAD, depth=1) is None)
    check("без опыта кандидатов одного шага нет", fresh.step_scores(fresh.context("привет")) == {})
    check("без опыта узла нет", fresh.counter.node_counts([1, 2, 3], 1) is None)

    # 1–2. Судья обобщает и честен
    stream = Stream(TINY)
    talk = StreamTalk(stream)
    for phrase in PHRASES:
        judged(talk, phrase, MISS, BAD)
        judged(talk, phrase, HIT, GOOD)
    low = talk.value(NEW, MISS)
    high = talk.value(NEW, HIT)
    check("судья обобщает: ответ с переспросами в других фразах низок во встреченной впервые",
          low is not None and low < 0.3, "{:.2f}".format(low) if low is not None else "None")
    check("судья обобщает: ответ без переспросов в других фразах высок во встреченной впервые",
          high is not None and high > 0.7, "{:.2f}".format(high) if high is not None else "None")
    check("точная оценка пары по-прежнему точна: 3 неудачных исхода -> 0",
          talk.value(PHRASES[0], MISS) == 0.0 and talk.value(PHRASES[0], HIT) == 1.0)
    check("честность: ответ, не судимый ни в одной фразе, — без оценки",
          talk.value(NEW, "синий трактор") is None)
    check("честность: общий конец записей «<к> исход» — не знание про действие",
          outcomejudge.verdict(stream, outcomejudge.record(stream, "фраза ответ", "исход"), GOOD, BAD,
                               depth=outcomejudge.TAIL) is None)
    check("безключевая запись исхода пишется в Поток (6 оборотов -> 6 записей сверх прежних)",
          stream.history.count(EVENT_ID) >= 18, "событий: {}".format(stream.history.count(EVENT_ID)))

    # 3. Выбор из кандидатов: ответ low — 3 удачи и 3 переспроса (0,5), ответ high — 2 удачи (1,0);
    #    low — тот, что модель выбирает жадно при равном опыте, и его удачного опыта больше
    pick = StreamTalk(Stream(TINY))
    judged(pick, ASK, HIT, GOOD)
    judged(pick, ASK, OTHER, GOOD)
    first = pick.propose(ASK)
    top = words(streammind.speak(first[0])) if first and first[0] else []
    low, high = (OTHER, HIT) if top == words(HIT) else (HIT, OTHER)   # low — жадный путь
    for _ in range(2):
        judged(pick, ASK, low, GOOD)
    judged(pick, ASK, high, GOOD)
    for _ in range(3):
        judged(pick, ASK, low, BAD)
    check("оценки: точный узел ключа держит всю историю пары — жадный ответ 0,5, второй 1,0",
          pick.value(ASK, low) == 0.5 and pick.value(ASK, high) == 1.0,
          "{}/{}".format(pick.value(ASK, low), pick.value(ASK, high)))
    greedy = pick.propose(ASK)
    spoken = streammind.speak(greedy[0]) if greedy and greedy[0] else ""
    alts = pick.alternatives(ASK, spoken)
    vocab = pick.stream.vocab
    scores = sorted(pick.stream.step_scores(pick._ask(ASK), vocab.encode(spoken.split()[0])[:1]).items(),
                    key=lambda item: -item[1])[:3]
    check("кандидаты: жадное предложение — ответ low, альтернатива расходится с ним вторым словом",
          words(spoken) == words(low) and any(words(streammind.speak(one[0][0])) == words(high) for one in alts),
          "жадное: {}; альтернативы: {}; шаг 2: {}".format(
              spoken, [streammind.speak(one[0][0]) for one in alts],
              [(vocab.word_of(sym), round(prob, 2)) for sym, prob in scores]))
    voice = pick.voice(ASK, greedy, low)
    check("выбор: звучит ответ без переспросов, а не жадный с переспросами",
          voice is not None and words(voice[0]) == words(high) and REASON in voice[1],
          "голос: {}".format(voice[0] if voice else None))
    check("числа «статуса»: альтернативы рождены и оценены",
          pick.alt_made >= 1 and pick.alt_valued >= 1 and pick.spoke == 1, pick.lines()[0])

    # 3б. Правило золота «приветствие и прощание»: вовсе не судимый ответ учителя подменяется
    #     только ТОЧНЫМ опытом пары; оценка по одному хвосту ответа для этого не годится
    guard = StreamTalk(Stream(TINY))
    judged(guard, "как дела", "нормально", GOOD)   # первая запись исхода: рождает общий узел «<к> исход»
    judged(guard, PHRASES[0], HIT, GOOD)
    mimic = (words(HIT), [0.9] * len(words(HIT)), True)   # предложение с тем же хвостом, что у удачного ответа
    check("правило: во встреченной впервые фразе хвост удачного ответа оценивает предложение (1,0), но не точно",
          guard._value(NEW, HIT) == (1.0, False))
    check("правило: не судимый вовсе ответ учителя не подменяется голосом с оценкой лишь по хвосту",
          guard.voice(NEW, mimic, "до встречи") is None and guard.spoke == 0)
    check("правило: тот же голос перекрывает учителя, чей хвост ответа судим неудачей",
          guard.shown(PHRASES[1], MISS) is None and guard.arrive(PHRASES[1]) == BAD
          and guard.voice(PHRASES[1], (words(MISS), [0.9] * len(words(MISS)), True), MISS) is None)
    judged(guard, PHRASES[1], OTHER, GOOD)
    voice = guard.voice(PHRASES[2], mimic, MISS)
    check("правило: учитель с хвостом неудачных ответов уступает точному удачному опыту пары",
          voice is not None and words(voice[0]) == words(HIT) and guard.spoke == 1,
          "голос: {}".format(voice[0] if voice else None))

    # 4. Контроль: только неудачные обороты
    control = StreamTalk(Stream(TINY))
    for phrase, miss in ((PHRASES[0], MISS), (PHRASES[1], "не умею")):
        judged(control, phrase, miss, BAD)
    found = control.propose(PHRASES[0])
    offered = streammind.speak(found[0]) if found and found[0] else None
    rate = None if offered is None else control.value(PHRASES[0], offered)
    check("контроль: поток одних неудач не выдвигает хорошего ответа (оценка < 0,3 или пуста)",
          rate is None or rate < 0.3, "предложение: {}, оценка: {}".format(offered, rate))
    check("контроль: там же голос модели не звучит",
          control.voice(PHRASES[0], found, MISS) is None)

    # 5. Миры
    play = StreamPlay(Stream(TINY))
    state, other = "позиция (0, 0), ключ нет", "позиция (9, 9), ключ нет"
    lose, win = world.ACTIONS[0], world.ACTIONS[1]
    for _ in range(3):   # проигрышное действие: 3 проигрыша и 3 победы; победное: 3 победы
        play.note([(state, lose), (other, world.ACTIONS[2])], False, 2)
        play.note([(state, lose), (other, world.ACTIONS[2])], True, 2)
    for _ in range(3):
        play.note([(state, win), (other, world.ACTIONS[2])], True, 2)
    def rate(action: str):
        return outcomejudge.verdict(play.stream, outcomejudge.record(
            play.stream, step_head(state, action), step_tail(state, action)), "победа", "проигрыш", depth=1)
    weak, strong = rate(lose), rate(win)
    check("миры: шаги с исходом пишутся в Поток (9 партий -> 18 записей шагов сверх записей партий)",
          play.stream.history.count(EVENT_ID) >= 27, "событий: {}".format(play.stream.history.count(EVENT_ID)))
    check("миры: судья оценивает действие по доле побед (3 из 6 против 3 из 3)",
          weak is not None and strong is not None and weak == 0.5 and strong == 1.0,
          "{:.2f} / {:.2f}".format(weak, strong) if weak is not None and strong is not None else "None")
    check("миры: выбор из кандидатов — действие с большей долей побед", play.move(state, []) == win)
    check("миры: при условии «проигрыш» — действие проигрышей", play.move(state, [], won=False) == lose)
    check("миры: судья считался (счётчик «статуса»)", play.weighed >= 2 and "оценено судьёй" in play.lines()[0])
    silent = StreamPlay(Stream(TINY))
    check("миры: без опыта судья не считался и модель молчит",
          silent.move(state, []) is None and silent.weighed == 0)
    check("миры: состояние, которого в опыте не было, — судья молчит (действие без доски — не знание)",
          outcomejudge.verdict(play.stream, outcomejudge.record(
              play.stream, step_head("позиция (7, 7), ключ нет", win),
              step_tail("позиция (7, 7), ключ нет", win)), "победа", "проигрыш", depth=1) is None)

    # 6. Кирпички Потока
    taught = Stream(TINY)
    taught.text("привет мир привет мир привет мир")
    ctx = taught.context("привет")
    scores = taught.step_scores(ctx)
    target = taught.vocab.id_of("мир")
    check("step_scores: кандидат «мир» после «привет» имеет вероятность",
          scores.get(target, 0.0) > 0.0, "{:.2f}".format(scores.get(target, 0.0)))
    forced = taught.forecast(ctx, max_len=1, lead=[target])
    check("forecast с заданными первыми словами продолжает от них",
          forced is not None and forced[0][:1] == [target])
    greedy = taught.forecast(ctx, max_len=1)
    check("жадкий прогноз не изменился: первое слово — лучший кандидат step_scores",
          greedy is not None and greedy[0][:1] == [max(scores, key=scores.get)],
          "жадный: {}".format(taught.vocab.word_of(greedy[0][0]) if greedy and greedy[0] else None))

    print("время: {:.1f} с".format(time.monotonic() - began))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
