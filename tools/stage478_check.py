# -*- coding: utf-8 -*-
"""Проверки этапа 478 — счётная модель Потока (кирпичи, память, хранение, живой путь).

Глубокие проверки кирпичиков и живого пути (секунды): модель порядков
предсказывает по контексту, а не по частоте; смесь вероятностей суммируется
в единицу; онлайновая потеря падает по мере счёта; ленивая глубина не плодит
узлы на первой встрече; обрезка памяти держит бюджет и сохраняет частоты;
запись и чтение тождественны, битый файл читается как «нет файла»; фасад
Stream учит обороты, читает материал, меряет новизну, порождает ответ;
живой оборот и файл папки опыта доходят до счёта; «сон» в паузе делает
шаги и срезает лишнюю память. Запуск: selfcheck --stages 478.
"""
from __future__ import annotations

import os
import random
import shutil
import tempfile
import time
from math import exp
from pathlib import Path

from checklib import ROOT, expect, repl_learn  # noqa: F401 — ROOT: путь репозитория

from agi.stream import TINY, Stream
from agi.stream import cstore
from agi.stream.counter import Counter
from agi.stream.tokens import END_ID, Vocab

PATTERN = [1, 2, 3, 1, 4, 5]      # «а б в а г д»: после 1,2 -> 3; после 1,4 -> 5


def _words(stream: Stream, found) -> str:
    return " ".join(str(stream.vocab.word_of(one)) for one in found[0]) if found else "нет"


def check_bricks() -> None:
    """Контекст важнее частоты; смесь — распределение; потеря падает."""
    model = Counter(4, 8.0)
    losses = []
    for _ in range(40):
        losses.append(model.learn(PATTERN, measure=True))
    first, last = model.heads(model.hashes([1, 2]))[0], model.heads(model.hashes([1, 4]))[0]
    expect("478 контекст: после «а б» — «в»", first[0] == 3 and first[1] > 0.9, str(first))
    expect("478 контекст: после «а г» — «д»", last[0] == 5 and last[1] > 0.9, str(last))
    expect("478 частота: после «а» оба продолжения равновозможны",
           0.4 < model.heads(model.hashes([1]))[0][1] < 0.6,
           str(model.heads(model.hashes([1]))[:2]))
    total = sum(p for _, p in model.heads(model.hashes([1, 2]), limit=1000))
    expect("478 смесь: сумма вероятностей кандидатов — единица",
           abs(total - 1.0) < 0.01, "{:.4f}".format(total))
    expect("478 онлайновая потеря: первый проход дороже последнего",
           losses[0] > 5.0 * max(losses[-1], 1e-9),
           "{:.2f} -> {:.4f}".format(losses[0], losses[-1]))
    expect("478 чистый счёт без замера возвращает None",
           model.learn(PATTERN) is None)


def check_depth() -> None:
    """Ленивая глубина: первая встреча контекста детей не плодит."""
    model = Counter(4, 8.0)
    rng = random.Random(478)
    distinct = list(range(10, 3010))
    rng.shuffle(distinct)
    model.learn(distinct)
    expect("478 ленивая глубина: неповторяющиеся токены дают узлы только 1-го порядка",
           model.nodes() <= 1 + len(distinct) + model.order, str(model.nodes()))
    expect("478 нулевой порядок: все токены сосчитаны",
           model.total[0][0] == len(distinct) and len(model.kids[0][0]) == len(distinct))


def check_memory() -> None:
    """Обрезка: бюджет держится, частоты целы, предсказание работает."""
    model = Counter(4, 8.0)
    rng = random.Random(479)
    for _ in range(200):
        model.learn(PATTERN)
    model.learn([rng.randrange(5000, 500000) for _ in range(4000)])
    before = model.nodes()
    cut = model.prune(1200)
    expect("478 обрезка: узлы уложились в бюджет и что-то срезано",
           cut > 0 and model.nodes() <= 1200 and model.nodes() < before,
           "{} -> {} (срезано {})".format(before, model.nodes(), cut))
    expect("478 обрезка: частоты слов не тронуты", model.total[0][0] == 5200)
    heads = model.heads(model.hashes([1, 2]))[0]
    expect("478 обрезка: частый контекст предсказывает по-прежнему",
           heads[0] == 3 and heads[1] > 0.9, str(heads))
    expect("478 обрезка: бюджет не превышен — ничего не срезано", model.prune(1200) == 0)


def check_store() -> None:
    """Запись и чтение тождественны; битый файл — None."""
    model = Counter(4, 8.0)
    for _ in range(5):
        model.learn(PATTERN)
    data = cstore.dumps(model)
    again = cstore.loads(data)
    expect("478 хранение: счётчики и продолжения совпали после чтения",
           again is not None and again.total == model.total and again.kids == model.kids
           and again.order == model.order and again.alpha == model.alpha)
    expect("478 хранение: чужие и битые байты — None",
           cstore.loads(b"garbage") is None
           and cstore.loads(data[:-7] + b"\x00" * 7) is None)
    with tempfile.TemporaryDirectory() as tmp:
        cstore.save(Path(tmp), model)
        expect("478 хранение: файл в папке читается",
               cstore.load(Path(tmp)).nodes() == model.nodes())
        expect("478 хранение: нет папки — None", cstore.load(Path(tmp) / "нет") is None)


def check_stream() -> None:
    """Фасад: обороты, материал, новизна, порождение, журнал, строка состояния."""
    stream = Stream(TINY)
    expect("478 фасад: без опыта порождение молчит", stream.forecast(stream.context("а")) is None)
    first = stream.turn("два плюс два", "четыре")
    for _ in range(119):
        last = stream.turn("два плюс два", "четыре")
    found = stream.forecast(stream.context("два плюс два"))
    expect("478 фасад: повторённый ответ предсказан с концом реплики",
           found is not None and _words(stream, found) == "четыре" and found[2]
           and min(found[1]) > 0.5, str(found))
    expect("478 фасад: потеря оборота падает", last < first * 0.1,
           "{:.3f} -> {:.4f}".format(first, last))
    expect("478 фасад: статистика оборотов", stream.steps == 120 and stream.tokens == 960)
    known = stream.surprise("два плюс два")
    fresh = stream.surprise("жираф летит на луну")
    expect("478 новизна: знакомая фраза дешевле незнакомой",
           known is not None and fresh is not None and fresh > known + 2.0,
           "{} против {}".format(known, fresh))
    stream.text("москва — столица россии. париж — столица франции.")
    expect("478 материал: файл кормит счёт без потери",
           stream.tokens == 960 + 10 + 1, str(stream.tokens))
    done, fed = stream.consolidate([("как дела", "хорошо")] * 3, 0.0)
    expect("478 журнал: обороты входят целиком без бюджета", done == fed == 3)
    line = stream.status_line()
    expect("478 строка состояния: потеря, перплексия и узлы памяти",
           "потеря" in line and "перплексия" in line and "узлы памяти" in line, line)
    with tempfile.TemporaryDirectory() as tmp:
        stream.folder = Path(tmp)
        stream.save()
        again = Stream(TINY, Path(tmp))
        expect("478 сохранность: опыт и предсказание пережили перезапуск",
               again.tokens == stream.tokens and again.steps == stream.steps
               and again.counter.nodes() == stream.counter.nodes()
               and again.forecast(again.context("два плюс два"))[0] == found[0])


def check_speed() -> None:
    """Скорость: 20 тысяч токенов с замером — меньше трёх секунд."""
    stream = Stream(TINY)
    rng = random.Random(478)
    began = time.monotonic()
    stream.turn("начало", " ".join(str(rng.randrange(50)) for _ in range(20000)))
    spent = time.monotonic() - began
    expect("478 скорость: 20 тысяч токенов с замером за < 3 с", spent < 3.0,
           "{:.2f} с, {:.0f} т/с".format(spent, 20000 / max(spent, 1e-9)))


def check_live() -> None:
    """Живой путь: оборот через цикл диалога и файл папки опыта доходят до счёта."""
    from agi.core import filefeed, streammind
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("два плюс два", state)
    expect("478 живой оборот: счёт услышал реплику", state.stream.tokens > 0,
           str(state.stream.tokens))
    for _ in range(12):
        streammind.learn_turn("два плюс два", "четыре", state)
    reply = streammind.reply("два плюс два", state)
    expect("478 живой оборот: после повторов ветвь «поток» отвечает предсказанием",
           reply is not None and reply[0].startswith("четыре")
           and "по предсказанию потока" in reply[1], str(reply))
    folder = tempfile.mkdtemp(prefix="agi_478_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        (Path(folder) / "опыт").mkdir()
        (Path(folder) / "опыт" / "города.txt").write_text(
            "москва — столица россии. париж — столица франции.", encoding="utf-8")
        state = AppState(ram=True)
        filefeed.read_new(state)
        expect("478 файл опыта: текст папки услышан счётом",
               state.stream.tokens >= 9, str(state.stream.tokens))
        expect("478 файл опыта: слова файла в словаре потока",
               "москва" in state.stream.vocab._ids)
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_sleep() -> None:
    """Сон в паузе: шаги удержания идут в темпе, лишняя память срезается."""
    stream = Stream(TINY)
    expect("478 сон без опыта: шаг молчит", stream.replay_step() is None)
    rng = random.Random(478)
    stream.text(" ".join(str(rng.randrange(100000)) for _ in range(24000)))
    over = stream.counter.nodes()
    worker = stream.background
    worker.resume()
    deadline = time.monotonic() + 3.0
    while worker.steps < 2 and time.monotonic() < deadline:
        time.sleep(0.02)
    worker.pause()
    expect("478 сон: шаги сделаны и сошлись со счётчиком потока",
           worker.steps >= 2 and stream.background_steps == worker.steps
           and stream.retention is not None and worker.error is None, worker.error or "")
    expect("478 сон: память сверх бюджета срезана до него",
           over > TINY.nodes and stream.pruned > 0 and stream.counter.nodes() <= TINY.nodes,
           "{} -> {} (срезано {})".format(over, stream.counter.nodes(), stream.pruned))
    worker.stop()
    expect("478 сон: строка состояния называет фоновые шаги",
           "в паузах между репликами {}".format(worker.steps) in stream.status_line())


def run_all() -> None:
    """Все проверки этапа 478 (от кирпичиков к живому пути)."""
    check_bricks()
    check_depth()
    check_memory()
    check_store()
    check_stream()
    check_speed()
    check_live()
    check_sleep()


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    run_all()
    from checklib import FAIL
    print("провалено: {}".format(len(FAIL)))
