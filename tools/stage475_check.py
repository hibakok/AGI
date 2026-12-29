# -*- coding: utf-8 -*-
"""Проверки этапа 475 — Поток: единая предсказывающая модель (agi/stream/).

Глубокие проверки кирпичиков без запуска программы (ОЗУ, секунды):
токенайзер и словарь; градиент обратного хода — конечными разностями;
обучение снижает потерю и учит предсказывать; контекст различается
вниманием (а не частотой); порождение честно кончается; сохранность
переживает перезапуск; ветвь молчит без опыта; живой оборот учит
поток; консолидация журнала. Запуск: selfcheck --stages 475.
"""
from __future__ import annotations

import tempfile
import time
from pathlib import Path

from checklib import ROOT, expect, repl_learn, repl_turn

from agi.stream.tokens import BUCKET_BASE
from agi.stream import Config, Stream, TINY, turns_of
from agi.stream.train import window_grads

MICRO = Config(d=4, dff=8, layers=2, heads=2, window=8, turn_window=8,
               vocab_max=50, buckets=16, negatives=2)


def check_tokens() -> None:
    """Токенайзер: слова и знаки, нижний регистр, рост и корзины."""
    from agi.stream.tokens import END_ID, USER_ID, tokenize

    expect("475 токенайзер: слова и знаки",
           tokenize("Сколько? Будет 2+2") == ["сколько", "?", "будет", "2", "+", "2"])
    vocab = Stream(MICRO).vocab
    first = vocab.id_of("кит")
    expect("475 словарь: новое слово получает номер, повтор — тот же",
           first == vocab.id_of("кит") and vocab.word_of(first) == "кит")
    vocab.count([first, first, USER_ID, END_ID])
    expect("475 словарь: счётчики встреч", vocab.total == 4
           and first in vocab.table())
    rare = Stream(Config(vocab_max=1, buckets=16, d=4, dff=8, layers=1,
                         heads=1, window=8, turn_window=8, negatives=2)).vocab
    first = rare.id_of("а")
    ids = {rare.id_of(word) for word in ("б", "в", "г", "д")}
    expect("475 словарь: сверх предела — корзины (слово не теряется)",
           rare.word_of(first) == "а" and all(rare.word_of(one) is None for one in ids)
           and all(one >= BUCKET_BASE for one in ids))   # этап 484: корзины — дальний диапазон номеров


def check_gradient() -> None:
    """Обратный ход: аналитический градиент совпадает с конечной разностью."""
    import random

    from agi.stream.grads import Adam
    from agi.stream.model import Net

    rng = random.Random(7)
    stream = Stream(MICRO)
    stream.turn("а б", "в г")          # словарь (живой поток с этапа 478 — счёт)
    net = Net(MICRO, stream.vocab.size(), rng)   # лабораторная нейронная модель
    net.vocab_prior = stream.vocab
    opt = Adam(net.params, net.emb, MICRO.lr, MICRO.clip, net.bias)
    ids = [stream.vocab.id_of(one) for one in ("а", "б", "в", "г")]
    ids = [1] + ids[:2] + [3, 2] + ids[2:] + [3]

    positions = len(ids) - 1

    def loss_now() -> float:
        """Потеря окна с фиксированным зерном (градиенты — суммы по позициям,
        потеря — средняя; численный градиент умножается на число позиций)."""
        return window_grads(net, ids, stream.vocab, random.Random(5), 2)

    def check_grad(param, index: tuple, name: str) -> None:
        """Аналитический градиент одного веса против конечной разности."""
        opt.zero()
        loss_now()
        analytic = param.g[index[0]][index[1]]
        before = param.w[index[0]][index[1]]
        step = 1e-5
        param.w[index[0]][index[1]] = before + step
        plus = loss_now()
        param.w[index[0]][index[1]] = before - step
        minus = loss_now()
        param.w[index[0]][index[1]] = before
        numeric = (plus - minus) / (2 * step) * positions
        expect("475 градиент {}: аналитика == конечная разность".format(name),
               abs(analytic - numeric) < 1e-4 * max(1.0, abs(numeric)),
               "аналитика {:.6f}, численно {:.6f}".format(analytic, numeric))

    check_grad(net.blocks[0].wq, (1, 2), "wq")
    check_grad(net.blocks[1].wv, (0, 3), "wv")
    check_grad(net.blocks[0].wo, (2, 1), "wo")
    check_grad(net.blocks[1].w1, (3, 0), "w1")
    check_grad(net.blocks[0].w2, (1, 1), "w2")
    check_grad(net.blocks[0].b1, (0, 2), "b1")
    check_grad(net.blocks[0].g1, (0, 1), "усилитель нормы")
    check_grad(net.blocks[1].g2, (0, 3), "усилитель FFN-нормы")
    check_grad(net.gn, (0, 0), "финальная норма")
    check_grad(net.pos, (3, 1), "позиция")
    check_grad(net.pos, (6, 2), "позиция хвоста")



def check_learning() -> None:
    """Обучение: потеря падает, повторённый оборот предсказывается."""
    stream = Stream(TINY)
    first = stream.turn("два плюс два", "четыре")
    for _ in range(119):
        last = stream.turn("два плюс два", "четыре")
    ids, probs, ended = stream.forecast(stream.context("два плюс два"))
    words = [stream.vocab.word_of(one) for one in ids]
    expect("475 обучение: потеря падает", last < first * 0.4,
           "{:.2f} -> {:.2f}".format(first, last))
    expect("475 порождение: повторённый ответ предсказан с концом реплики",
           words == ["четыре"] and ended and min(probs) > 0.5,
           "«{}» {}".format(" ".join(words), [round(p, 2) for p in probs]))
    expect("475 статистика растёт", stream.steps == 120 and stream.tokens == 960)


def check_context() -> None:
    """Внимание: после «а б» — «в», после «а г» — «д» (не частота слов)."""
    stream = Stream(TINY)
    for _ in range(120):
        stream.text("а б в а г д")
    first = stream.forecast([4] + stream.vocab.encode("а б"))
    second = stream.forecast([4] + stream.vocab.encode("а г"))
    expect("475 контекст: «а б» -> «в»", first is not None
           and [stream.vocab.word_of(one) for one in first[0]][:1] == ["в"],
           str([stream.vocab.word_of(one) for one in first[0]]) if first else "нет")
    expect("475 контекст: «а г» -> «д»", second is not None
           and [stream.vocab.word_of(one) for one in second[0]][:1] == ["д"],
           str([stream.vocab.word_of(one) for one in second[0]]) if second else "нет")


def check_persist() -> None:
    """Сохранность: та же модель после перезапуска отвечает так же."""
    with tempfile.TemporaryDirectory() as tmp:
        stream = Stream(TINY, Path(tmp))
        for _ in range(40):
            stream.turn("как тебя зовут", "агни")
        before = stream.forecast(stream.context("как тебя зовут"))
        stream.save()
        again = Stream(TINY, Path(tmp))
        after = again.forecast(again.context("как тебя зовут"))
        expect("475 сохранность: шаги и токены пережили перезапуск",
               again.steps == stream.steps and again.tokens == stream.tokens,
               "{} против {}".format(again.steps, stream.steps))
        expect("475 сохранность: предсказание то же до и после записи",
               before is not None and after is not None and before[0] == after[0])
        other = Stream(TINY, Path(tmp) / "никуда")
        expect("475 сохранность: без файлов — пустая модель", other.steps == 0)


def check_reply_gate() -> None:
    """Ветвь «по предсказанию»: молчит без опыта, отвечает с опытом."""
    from agi.core import streammind
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("475 ветвь: без опыта молчит", streammind.reply("два плюс два", state) is None)
    for _ in range(120):
        state.stream.turn("два плюс два", "четыре")
    found = streammind.reply("два плюс два", state)
    expect("475 ветвь: с опытом отвечает предсказанием, не знанием",
           found is not None and found[0] == "четыре"
           and found[3] == "поток" and "по предсказанию потока" in found[1],
           str(found))
    from agi.core import answerkind
    expect("475 вид ответа: предсказание — не ответ на суть (зона живёт)",
           answerkind.no_answer(found[1]) and answerkind.kind(found[1]) == "поток")
    expect("475 знаки: прилипают к слову",
           streammind.speak(["привет", "!", "как", "дела", "?"]) == "привет! как дела?")
    expect("475 речь: строка состояния называет модель",
           "потеря" in state.stream.status_line())


def check_live_turn() -> None:
    """Живой оборот: реплика через настоящий цикл учит поток (путь один)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("два плюс два", state)
    expect("475 живой оборот: поток услышал реплику", state.stream.tokens > 0,
           str(state.stream.tokens))
    repl_turn("два плюс два", state)
    expect("475 живой оборот: второй оборот — два шага обучения",
           state.stream.steps >= 2, str(state.stream.steps))


def check_consolidate() -> None:
    """Консолидация: строки журнала — обороты; бюджет режет время."""
    lines = ["[10:00:00] П: два плюс два", "[10:00:01] А: четыре",
             "[10:00:00] === сессия x ===", "[10:00:05] П: как дела"]
    expect("475 журнал: обороты читаются парами, хвост ждёт",
           turns_of(lines) == [("два плюс два", "четыре")]
           and turns_of(lines + ["[10:00:09] П: статус", "[10:00:10] А: отчёт"],
                        frozenset({"статус"})) == [("два плюс два", "четыре")])
    stream = Stream(TINY)
    began = time.monotonic()
    done, fed = stream.consolidate(turns_of(lines * 40), 0.5)
    spent = time.monotonic() - began
    expect("475 консолидация: шаги в бюджет времени",
           done >= 1 and spent < 1.5 and fed <= 40,
           "{} шагов, {} оборотов за {:.2f} с".format(done, fed, spent))
    expect("475 консолидация: пустой список — ноль шагов",
           stream.consolidate([], 1.0) == (0, 0))
    stream.heard_lines = 4
    expect("475 статистика: перечитанные строки переживают запись",
           stream._stats()["heard_lines"] == 4)


def check_speed() -> None:
    """Скорость малой и полной модели — печатается (порог мягкий)."""
    tiny = Stream(TINY)
    began = time.monotonic()
    for _ in range(20):
        tiny.turn("привет", "привет! как дела?")
    tiny_spent = time.monotonic() - began
    full = Stream()
    began = time.monotonic()
    for _ in range(5):
        full.turn("привет", "привет! как дела?")
    full_spent = time.monotonic() - began
    print("    скорость: малая {:.0f} т/с, полная {:.0f} т/с".format(
        200 / tiny_spent, 50 / full_spent))
    expect("475 скорость: малая модель учит оборот быстрее 20 мс",
           tiny_spent / 20 < 0.02, "{:.1f} мс/оборот".format(tiny_spent / 20 * 1000))


def run_all() -> None:
    """Все проверки этапа 475 (порядок — от кирпичиков к живому обороту)."""
    check_tokens()
    check_gradient()
    check_learning()
    check_context()
    check_persist()
    check_reply_gate()
    check_live_turn()
    check_consolidate()
    check_speed()
