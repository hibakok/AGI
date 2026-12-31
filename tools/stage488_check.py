# -*- coding: utf-8 -*-
"""Проверки этапа 488 — Репетиция: пожизненная память сна и потолки искателя.

Кирпичики без запуска программы (секунды): резервуар — приём блоков, турнир
по высшему и низшему приоритету, замена в полном, «шанс новичка», приоритет —
учебный прогресс, сохранение и чтение точны, чужой размер не читается; шов —
каждый ушедший из истории токен попадает в резервуар ровно раз (перенос
хвоста), lead блока — последние токены предыдущего; СЦЕНАРИЙ «ЗОЛОТОЙ
РЫБКИ» — уроки, вытесненные из истории потоком чужого текста, Кора сохраняет
с репетицией и теряет без неё (одинаковые зерна); живой путь — строка
«статуса» называет репетиции, перезагрузка возвращает резервуар; искатель —
потолок растёт с опытом, копии прочитанного — скользящее окно.

Запуск: selfcheck --stages 488.
"""
from __future__ import annotations

import os
import random
import sys
import tempfile
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from checklib import expect  # noqa: E402

import agi.stream.rehearse as R  # noqa: E402
import agi.stream.stream as stream_mod  # noqa: E402
from agi.core import seeker as S  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.neuro.train import losses_cands  # noqa: E402
from agi.stream.rehearse import TOP, Reservoir  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import END_ID, FILE_ID, USER_ID  # noqa: E402

LESSONS = ["киты дышат лёгкими", "вороны строят гнёзда на деревьях", "москва стоит на реке москве"]
NOUNS = ["вока", "трем", "зуль", "ноко", "пель", "рума", "свет", "дина", "клеть", "мора", "зарок", "полесь"]
VERBS = ["видит", "держит", "любит", "чует", "зовёт", "ждёт", "несёт", "рвёт"]
PLACES = ["в доме", "на столе", "у окна", "за рекой", "под кустом", "в саду"]


def _sentence(rnd) -> str:
    """Фраза синтетического языка залива (выученные слова, чужие урокам)."""
    return "{} {} {} {}".format(rnd.choice(NOUNS), rnd.choice(VERBS), rnd.choice(NOUNS), rnd.choice(PLACES))


def _lesson_loss(stream, text: str) -> float:
    """Потеря Коры на уроке (цель — в кандидатах, как в репетиции), контекст — конец истории."""
    ids = [USER_ID] + stream.vocab.encode(text) + [END_ID]
    lead = stream.history[-stream.neuro.span:]
    return sum(losses_cands(stream.neuro, ids, stream.vocab, lead, stream._rehearse_propose, stream.classes)) / len(ids)


def check_reservoir() -> None:
    """Механика резервуара без Потока: приём, турнир, прогресс, замена, хранение."""
    rng = random.Random(1)
    res = Reservoir(40, span=3, block=10, rng=rng)
    for at in range(6):                             # слотов 4: пятый и шестой заменяют (равный TOP)
        res.add([7, 8, 9], list(range(at * 10, at * 10 + 10)), TOP, 0)
    expect("резервуар: бюджет в слотах", res.rooms == 4 and res.size() == 4 and res.dropped == 0)
    expect("резервуар: короткое окно не принимается", res.add([1, 2, 3], [1, 2], TOP, 0) is False)
    for slot in range(4):
        res.note(slot, 5.0, 3.0, 1)                 # прогресс 2 -> приоритет 2
    res.note(2, 5.0, 5.0, 1)                        # нет прогресса: 1,0 -> 0,5 (среднее с нулём)
    expect("резервуар: приоритет — учебный прогресс",
           list(res.prio) == [2.0, 2.0, 1.0, 2.0], str(list(res.prio)))
    expect("резервуар: непомеренный — высший", R.TOP > R.CAP > max(res.prio))
    picks = {res.pick(1)[2] for _ in range(24)}     # турнир по высшему: низший не выбирается
    expect("резервуар: турнир по высшему обходит низший", picks == {0, 1, 3}, str(picks))
    expect("резервуар: турнир по низшему находит низший (24 тиража)",
           sum(res.lowest(1) == 2 for _ in range(24)) >= 20)
    for slot in (0, 1, 3):
        res.note(slot, 5.0, 3.0, 900_000)           # их репетировали недавно; слот 2 — давно
    expect("резервуар: давность догоняет", sum(res.pick(10 ** 6)[2] == 2 for _ in range(24)) >= 20)
    tie, R.TIE = R.TIE, 0.0
    try:
        res.note(2, 5.0, 5.0, 10 ** 6)              # приоритет слота 2 -> 0,5
        before = res.size()
        expect("резервуар: ниже претендента — отказ без шанса новичка",
               res.add([1, 1, 1], list(range(50, 60)), 0.1, 10 ** 6) is False and res.size() == before
               and res.dropped == 1)
    finally:
        R.TIE = tie
    keep = [slot for slot in range(4) if slot != 2]
    old_rows = [list(res.data[slot * 13:(slot + 1) * 13]) for slot in keep]
    accepted = res.add([4, 4, 4], list(range(60, 70)), TOP, 10 ** 6)
    expect("резервуар: претендент выше низшего занимает его слот",
           accepted and res.size() == before and [slot for slot in range(4) if res.prio[slot] == TOP] == [2]
           and list(res.data[2 * 13:3 * 13]) == [4, 4, 4] + list(range(60, 70))
           and [list(res.data[slot * 13:(slot + 1) * 13]) for slot in keep] == old_rows)
    twin = Reservoir.loads(res.dumps(), 3, 10, rng)
    expect("резервуар: сохранение и чтение точны",
           twin is not None and twin.data == res.data and list(twin.prio) == list(res.prio)
           and list(twin.seen) == list(res.seen) and twin.rehearsed == res.rehearsed)
    expect("резервуар: чужой размер и мусор не читаются",
           Reservoir.loads(res.dumps(), 4, 10, rng) is None and Reservoir.loads("мусор".encode("utf-8"), 3, 10, rng) is None)


def check_feed() -> None:
    """Шов: каждый ушедший из истории токен — в резервуаре ровно раз, блоки с настоящим lead."""
    old = stream_mod.HISTORY
    stream_mod.HISTORY = 2000
    try:
        stream = Stream(TINY._replace(rehearse_tokens=1_000_000, rehearse_share=0.0))
        span, block = stream.neuro.span, stream.config.neuro.batch
        heard = []
        for at in range(0, 9137, 777):
            part = [FILE_ID] + list(range(100 + at, 100 + min(at + 777, 9137)))
            heard += part
            stream._hear(part, every=0)
        gone = stream.tokens - len(stream.history)
        res = stream.rehearse
        expect("шов: ушедшие токены — блоками в резервуаре, остальное — в переносе хвоста",
               res.size() * block + len(stream.rcarry) == gone,
               "{}×{} + {} ≠ {}".format(res.size(), block, len(stream.rcarry), gone))
        fed = []
        for slot in range(res.size()):
            at = slot * (span + block)
            fed += list(res.data[at + span:at + span + block])
        expect("шов: каждый ушедший токен ровно раз, по порядку", fed + list(stream.rcarry) == heard[:gone])
        stride = span + block
        leads = all(list(res.data[k * stride:k * stride + span]) == list(res.data[k * stride - span:k * stride])
                    for k in range(1, res.size()))
        expect("шов: lead блока — последние токены предыдущего", leads)
    finally:
        stream_mod.HISTORY = old


def _goldfish(share: float, steps: int):
    """Сценарий: уроки -> залив сверх истории -> сон. -> (уроки в истории, потеря Коры на уроках)."""
    stream = Stream(TINY._replace(rehearse_tokens=4096, rehearse_share=share))
    rnd = random.Random(5)
    for lesson in LESSONS:
        stream.turn(lesson, "услышал и запомнил")
    for _ in range(30):
        stream.replay_step()
    while stream.tokens < 3 * stream_mod.HISTORY + 300:
        stream.text(" ".join(_sentence(rnd) for _ in range(60)))
    in_history = any(word in stream.history for word in stream.vocab.encode(LESSONS[0]))
    for _ in range(steps):
        stream.replay_step()
    losses = [_lesson_loss(stream, lesson) for lesson in LESSONS]
    return in_history, sum(losses) / len(losses), stream.rehearse


def check_goldfish() -> None:
    """Сценарий «золотой рыбки»: с репетицией урок сохранён, без неё — потерян."""
    old = stream_mod.HISTORY
    stream_mod.HISTORY = 2000
    try:
        kept, off, empty = _goldfish(0.0, 200)
        kept_too, on, res = _goldfish(0.5, 200)
    finally:
        stream_mod.HISTORY = old
    expect("рыбка: уроки вытеснены из истории", not kept and not kept_too)
    expect("рыбка: без репетиции резервуар не работает", empty.rehearsed == 0)
    expect("рыбка: с репетицией блоки повторяются", res.size() > 0 and res.rehearsed >= 50,
           "{} блоков, {} репетиций".format(res.size(), res.rehearsed))
    expect("рыбка: потеря Коры на уроках с репетицией ниже на нат и более (было {:.2f}, стало {:.2f})".format(off, on),
           on < off - 1.0)


def check_live() -> None:
    """Живой путь: статус называет репетиции; сохранение и перезагрузка возвращают резервуар."""
    with tempfile.TemporaryDirectory() as tmp:
        stream = Stream(TINY._replace(rehearse_tokens=4096), Path(tmp))
        rnd = random.Random(9)
        for lesson in LESSONS:
            stream.turn(lesson, "услышал и запомнил")
        while stream.tokens < 3 * stream_mod.HISTORY + 300:
            stream.text(" ".join(_sentence(rnd) for _ in range(60)))
        for _ in range(60):
            stream.replay_step()
        line = stream.status_line()
        expect("живой путь: статус называет репетиции и резервуар",
               "репетиций {}, в резервуаре {} блоков".format(stream.rehearse.rehearsed, stream.rehearse.size()) in line,
               line[-120:])
        stream.save()
        again = Stream(TINY, Path(tmp))
        expect("живой путь: перезагрузка возвращает резервуар",
               again.rehearse.size() == stream.rehearse.size() and again.rehearse.data == stream.rehearse.data
               and list(again.rehearse.prio) == list(stream.rehearse.prio))


def check_seeker() -> None:
    """Искатель: потолки растут с опытом, копии — скользящее окно."""
    state = AppState(ram=True)
    seeker = state.seeker
    seeker.articles, seeker.chars = 6000, 40_000_000
    state.stream.wqueue = []
    expect("искатель: прежние потолки (5000 статей, 30 МБ) не закрывают рост", not seeker.full())
    state.stream.tokens = 200_000_000
    expect("искатель: потолок знаков растёт с опытом",
           seeker.ceiling() == S.GROW * state.stream.tokens and seeker.ceiling() > S.MAX_BYTES)
    seeker.articles = seeker.article_ceiling()
    expect("искатель: потолок статей — есть и растёт с опытом (этап 504)", seeker.full() and seeker.article_ceiling() > S.MAX_ARTICLES)
    with tempfile.TemporaryDirectory() as tmp:
        seeker.articles = 0
        seeker.folder = Path(tmp)                   # копии — во временную папку, не в данные программы
        for number in range(S.KEEP_FILES + 1):      # копий больше окна: самая старая удалена
            seeker._store("порция %d" % number)
            seeker.articles += S.BATCH
        files = sorted(path.name for path in Path(tmp).iterdir())
        expect("искатель: копии прочитанного — скользящее окно (диск не растёт)",
               files[0] == "0001.txt" and files[-1] == "%04d.txt" % S.KEEP_FILES and len(files) == S.KEEP_FILES,
               str(files[:3]))


def run_all() -> None:
    check_reservoir()
    check_feed()
    check_goldfish()
    check_live()
    check_seeker()


if __name__ == "__main__":
    run_all()
