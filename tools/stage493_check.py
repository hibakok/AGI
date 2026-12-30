# -*- coding: utf-8 -*-
"""Проверки этапа 493 — ПАМЯТЬ СОСТОЯНИЯ Коры: рекуррентное скрытое состояние.

Кирпичики в ОЗУ (секунды): по-полевой сдвиг точен для положительных и
отрицательных полей; истинная форма (signed/exact) обратна упаковке; таблица
активации несёт «чистую» производную тангенса; память выключена (memory = 0)
— поведение прежнее, состояние ноль; память включена — последовательный
проход двигает состояние, функции произвольного доступа (view, suggest)
зависят только от контекста: повтор и перезагрузка с диска дают то же
самое, матрица R переживает запись и чтение; ДАЛЬНИЙ СИГНАЛ: знак за 6
токенов до цели (дальше признаков) выучивается с памятью и не выучивается без
неё; сон несёт состояние через соседние окна истории, блок репетиции
прогревает состояние и возвращает состояние окна; обрезка истории сдвигает
курсоры сна; порождение и строка состояния работают.

Запуск: selfcheck --stages 493.
"""
from __future__ import annotations

import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from checklib import expect  # noqa: E402

os.environ.setdefault("AGI_STREAM_TINY", "1")

from agi.stream.chunkmix import HISTORY  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.neuro import Neuro, learn_cands, losses_cands, suggest  # noqa: E402
from agi.stream.neuro import pack, store  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import Vocab  # noqa: E402

FAR = 4             # глубина памяти в проверке дальнего сигнала (как в живой конфигурации)
GAP = 5             # шумовых токенов между знаком и целью


def check_arithmetic() -> None:
    """По-полевой сдвиг и истинная форма — точная арифметика упакованных векторов."""
    rng = random.Random(11)
    for d in (1, 8, 16, 64):
        for sign in (1, -1):
            lanes = [sign * rng.randint(1, 1 << 45) for _ in range(d)]
            true = sum(v << (64 * i) for i, v in enumerate(lanes))
            expect("истинная форма обратна упаковке (d=%d, знак %d)" % (d, sign), pack.signed(pack.pack(lanes), d) == true)
            raw = int.from_bytes(__import__("array").array("q", lanes).tobytes(), "little")
            expect("сырая форма -> истинная (d=%d, знак %d)" % (d, sign), pack.exact(raw, d) == true)
            got = list(pack.unpack(pack.shift(true, d), d))
            want = [(v + (1 << (pack.B - 1))) >> pack.B for v in lanes]
            expect("по-полевой сдвиг точен (d=%d, знак %d)" % (d, sign), got == want, str(got[:2]))
    tab = pack.tables(0.3, 16)
    middle = tab[pack.LIMIT]
    expect("таблица активации: тангенс нуля — ноль, производные — шаг и чистая", middle[0] == 0
           and abs(middle[1] - round(0.3 * (1 / 4) * (1 << pack.T))) <= 1 and middle[2] == 1 << pack.DERIV,
           str(middle))


def check_memory_off() -> None:
    """memory = 0 — прежняя Кора: нет ни матрицы, ни состояния; функции доступа повторяемы."""
    net = Neuro(TINY.neuro.d, TINY.neuro.lr, TINY.neuro.dev_max, rows=TINY.neuro.rows)
    vocab = Vocab(TINY)
    ids = [vocab.id_of(word) for word in "киты дышат лёгкими и живут в океане".split()]
    vocab.count(ids * 3)
    learn_cands(net, ids * 3, vocab, (), lambda ctx, goal: vocab.top(4))
    first = net.view(ids[:4], ids, vocab, None).probs
    again = net.view(ids[:4], ids, vocab, None).probs
    expect("память выключена: матрицы и состояния нет", net.rec == [] and net.memory == 0 and net.state == 0)
    expect("память выключена: view повторяем", first == again and net.state == 0)


def check_state_moves() -> None:
    """memory > 0: прогрев и последовательный шаг двигают состояние; доступ — только по контексту; R переживает диск."""
    cfg = TINY.neuro
    net = Neuro(cfg.d, cfg.lr, cfg.dev_max, rows=cfg.rows, memory=FAR)
    vocab = Vocab(TINY)
    ids = [vocab.id_of(word) for word in "киты дышат лёгкими и живут в океане".split()]
    vocab.count(ids * 3)
    expect("память включена: d строк матрицы, глубина задана", len(net.rec) == cfg.d and net.memory == FAR)
    net.warm(ids[:5], vocab, None)
    warm = net.state
    expect("прогрев двигает состояние", warm != 0)
    net.step_cands(ids[:5], ids[5], ids, 0.5, vocab, None, learn=False)
    moved = net.state
    expect("последовательный шаг двигает состояние дальше", moved != warm)
    net.reset(warm)
    net.step_cands(ids[:5], ids[5], ids, 0.5, vocab, None, learn=False)
    expect("от одного состояния шаг даёт одно состояние", net.state == moved)
    net.warm(ids[:6], vocab, None)                    # приростный прогрев: прежняя предыстория + одно слово
    grew = net.state
    net._warmed = ((), 0)
    net.warm(ids[:6], vocab, None)                    # полный прогрев — тот же результат
    expect("приростный прогрев равен полному", grew == net.state and grew != warm)
    net.step_cands(ids[:6], ids[6], ids, 0.5, vocab, None)
    expect("шаг весов сбрасывает кэш прогрева", net._warmed == ((), 0))
    ctx = ids[:6]
    first = suggest(net, ctx, vocab, None, 6)
    net.reset(0)
    again = suggest(net, ctx, vocab, None, 6)
    expect("свои слова зависят только от контекста", first == again)
    twin = Neuro(cfg.d, cfg.lr, cfg.dev_max, rows=cfg.rows)
    twin.rng.setstate(net.rng.getstate())
    expect("перезагрузка: матрица R читается с диска в сеть без памяти", store.loads(store.dumps(net), twin)
           and twin.rec == net.rec and twin.memory == FAR)
    expect("перезагрузка: свои слова одинаковы", first == suggest(twin, ctx, vocab, None, 6))


def _far(memory: int) -> float:
    """Средняя потеря ЦЕЛИ на свежих цепочках «знак + шум + цель» (цель зависит только от знака)."""
    rng = random.Random(5)
    vocab = Vocab(TINY)
    signs = [vocab.id_of("знак%d" % i) for i in range(2)]
    goals = [vocab.id_of("цель%d" % i) for i in range(2)]
    noise = [vocab.id_of("шум%d" % i) for i in range(12)]

    def chain() -> list:
        pick = rng.randrange(2)
        return [signs[pick]] + [rng.choice(noise) for _ in range(GAP)] + [goals[pick]]

    train = [chain() for _ in range(240)]
    vocab.count([sym for row in train for sym in row])
    net = Neuro(TINY.neuro.d, TINY.neuro.lr, TINY.neuro.dev_max, rows=TINY.neuro.rows, memory=memory)
    propose = lambda ctx, goal: goals
    for row in train:
        learn_cands(net, row, vocab, (), propose)
    fresh = [chain() for _ in range(60)]
    return sum(losses_cands(net, row, vocab, (), propose)[-1] for row in fresh) / len(fresh)


def check_far_signal() -> None:
    """Знак за GAP+1 шагов до цели (дальше признаков): с памятью выучивается, без памяти — нет."""
    plain, memory = _far(0), _far(FAR)
    expect("дальний сигнал: без памяти цель не выучивается (≈ ln 2)", plain > 0.6, "%.3f" % plain)
    expect("дальний сигнал: с памятью цель выучивается лучше (≥ 10 %)", memory < 0.9 * plain,
           "без памяти %.3f, с памятью %.3f" % (plain, memory))


def check_sleep_carries() -> None:
    """Сон несёт состояние через соседние окна истории; репетиция прогревает своё и возвращает чужое."""
    stream = Stream(TINY)
    stream.config = stream.config._replace(rehearse_share=0.0)
    for n in range(40):
        stream.turn("расскажи про китов %d" % n, "киты дышат лёгкими и живут в океане номер %d" % n)
    while len(stream.history) < 3 * TINY.neuro.batch:
        stream.text("киты дышат лёгкими и живут в океане ")
    stream.background_steps = 1
    before = stream.ncursor
    stream._neuro_sleep(3.0, 2.0)
    carried = stream.nstate
    expect("сон: окно истории оставляет состояние", carried != 0 and carried == stream.neuro.state
           and stream.ncursor == before + TINY.neuro.batch)
    stream._neuro_sleep(3.0, 2.0)
    expect("сон: соседнее окно несёт состояние дальше", stream.nstate != carried
           and stream.ncursor == before + 2 * TINY.neuro.batch)
    keep = stream.nstate
    stream._rehearse_feed(list(stream.history[:600]))      # блоки в резервуар — сон выбирает репетицию
    stream.config = stream.config._replace(rehearse_share=1.0)
    for _ in range(3):
        stream._neuro_sleep(3.0, 2.0)
    expect("репетиция: состояние окна истории не тронуто", stream.nstate == keep)


def check_trim_moves_cursors() -> None:
    """Обрезка истории сна сдвигает курсоры весов и Коры вместе с историей."""
    stream = Stream(TINY)
    stream.history = list(range(2 * HISTORY + 10))
    stream.wcursor, stream.ncursor, stream.nstate = 100000, 90000, 7
    stream._remember([1])
    cut = 2 * HISTORY + 10 + 1 - HISTORY
    expect("обрезка: история урезана до HISTORY", len(stream.history) == HISTORY)
    expect("обрезка: курсоры сдвинуты на величину обрезки",
           stream.wcursor == 100000 - cut and stream.ncursor == 90000 - cut and stream.nstate == 7)
    stream.ncursor = 10
    stream._remember(list(range(HISTORY + 1)))
    expect("обрезка: окно Коры, ушедшее в резервуар, начинает память заново", stream.ncursor == 0 and stream.nstate == 0)


def check_forecast() -> None:
    """Порождение и строка состояния работают с памятью состояния."""
    stream = Stream(TINY)
    for n in range(6):
        stream.turn("привет %d" % n, "привет, я агни, номер %d" % n)
    for _ in range(3):
        stream.replay_step()
    stream.nshare = 0.5
    out = stream.forecast(stream.context("привет"))
    expect("порождение с памятью состояния работает", out is not None and out[0], str(out))
    expect("строка состояния называет кору", "кора" in stream._neuro_line(), stream._neuro_line())


def run_all() -> None:
    check_arithmetic()
    check_memory_off()
    check_state_moves()
    check_far_signal()
    check_sleep_carries()
    check_trim_moves_cursors()
    check_forecast()


if __name__ == "__main__":
    run_all()
    print("stage493_check: все проверки пройдены")
