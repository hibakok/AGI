# -*- coding: utf-8 -*-
"""Проверки этапа 485 — нейронный взгляд «Кора» (вложения, настоящие градиенты; API Коры-2, этап 486).

Кирпичики без запуска программы (секунды): до учёбы потеря Коры по полному
словарю равна частотной базе (новое слово экзамена — с априорной частотой);
шаг весов по фиксированным соперникам уменьшает потерю на том же материале;
вид (вероятности кандидатов и масса «остального») согласован и честен для
внекандидата; запись и чтение точны, чужой размер не читается; живой поток
со слышанным текстом учит кору во сне, показывает её в «статусе» и порождает;
честная мерка на продолжении документации — Кора одним проходом точнее
частотной базы.

Запуск: selfcheck --stages 485.
"""
from __future__ import annotations

import math
import random
import tempfile
from pathlib import Path

from checklib import expect  # ROOT: путь репозитория

from agi.stream import TINY, Stream
from agi.stream.config import DEFAULT
from agi.stream.neuro import Neuro, learn, losses, quick_losses
from agi.stream.neuro import pack
from agi.stream.neuro import store as nstorage
from agi.stream.tokens import Vocab

ROOT = str(Path(__file__).resolve().parent.parent)
if ROOT not in __import__("sys").path:
    __import__("sys").path.insert(0, ROOT)
from scripts import bench_stream  # noqa: E402


def _corpus() -> str:
    """Малый корпус с закономерностью: после «а б» бывает только «в» или «г»."""
    rng = random.Random(1)
    out = []
    for _ in range(700):
        out.append("а б " + rng.choice(["в", "г"]) + " д е " + rng.choice(["ж", "з", "и"]) + " к")
    return " ".join(out)


def _ppl(values) -> float:
    return math.exp(sum(values) / max(1, len(values)))


def check_start() -> None:
    """До учёбы Кора = частотная база по полному словарю (в том числе для новых слов)."""
    cfg = TINY
    vocab = Vocab(cfg)
    train = vocab.encode(_corpus()[:9000])
    vocab.count(train)
    held = vocab.encode("а б в д е ж к а б л д е ж")      # «л» опыта не встречал
    net = Neuro(cfg.neuro.d, cfg.neuro.lr, cfg.neuro.dev_max)
    base = _ppl(bench_stream.unigram_losses(vocab, held))
    start = _ppl(losses(net, held, vocab, train[-net.span:]))
    expect("485: до учёбы Кора равна частотной базе ({:.1f} против {:.1f})".format(start, base),
           0.9 * base <= start <= 1.02 * base)   # выходные векторы нулевые: логит = частота (лучше базы лишь тем, что не тратит массу на корзины)


def check_step() -> None:
    """Шаг весов уменьшает потерю на том же материале с теми же соперниками."""
    cfg = TINY
    vocab = Vocab(cfg)
    ids = vocab.encode(_corpus()[:6000])
    vocab.count(ids)
    net = Neuro(cfg.neuro.d, cfg.neuro.lr, cfg.neuro.dev_max)
    probe = ids[:300]
    before = _ppl(losses(net, probe, vocab))
    learn(net, ids, vocab, count=cfg.neuro.negatives)
    after = _ppl(losses(net, probe, vocab))
    expect("485: после прохода потеря на материале в разы ниже ({:.2f} против {:.2f})".format(after, before),
           after < before * 0.5)
    expect("485: число шагов сосчитано", net.steps == len(ids))


def check_view() -> None:
    """Вид: вероятности кандидатов и «остальное» в сумме не больше единицы, внекандидат — по частоте."""
    cfg = TINY
    vocab = Vocab(cfg)
    ids = vocab.encode(_corpus()[:5000])
    vocab.count(ids)
    net = Neuro(cfg.neuro.d, cfg.neuro.lr, cfg.neuro.dev_max)
    learn(net, ids, vocab, count=cfg.neuro.negatives)
    words = vocab.top(6)
    view = net.view([vocab.id_of("а"), vocab.id_of("б")], words, vocab)
    total = sum(view.probs.values()) + view.rest
    expect("485: сумма вероятностей вида не больше единицы", 0.0 < total <= 1.0 + 1e-9, "{:.4f}".format(total))
    expect("485: вероятность кандидата совпадает с p_of", all(view.p_of(w) == view.probs[w] for w in words))
    other = vocab.id_of("л")        # слова «л» опыт не встречал — оно вне кандидатов
    expect("485: внекандидат получает долю массы «остального» по частоте", other not in words and view.p_of(other) > 0.0)


def check_storage() -> None:
    """Запись и чтение точны; другой размер не читается."""
    cfg = TINY
    net = Neuro(cfg.neuro.d, cfg.neuro.lr, cfg.neuro.dev_max)
    net.row(5)
    net.row(9)
    net.orow(3)
    net.bias = pack.pack([-7, 0, 5] + [0] * (net.d - 3))
    data = nstorage.dumps(net)
    twin = Neuro(cfg.neuro.d, cfg.neuro.lr, cfg.neuro.dev_max)
    expect("485: запись и чтение Коры точны", nstorage.loads(data, twin) and twin.emb == net.emb
           and twin.out == net.out and twin.bias == net.bias)
    other = Neuro(cfg.neuro.d + 1, cfg.neuro.lr, cfg.neuro.dev_max)
    expect("485: другой размер не читается (кора остаётся новой)", not nstorage.loads(data, other) and not other.emb)
    expect("485: битый файл не читается", not nstorage.loads(b"xxx", twin))


def check_stream() -> None:
    """Живой поток: сон учит кору, «статус» её называет, порождение работает, модель пишется и читается."""
    folder = Path(tempfile.mkdtemp())
    stream = Stream(TINY, folder)
    stream.text(_corpus()[:40000])
    stream.turn("а б", "в д е")
    for _ in range(30):
        stream.replay_step()
    line = stream.status_line()
    expect("485: сон научил кору (шагов > 0)", stream.neuro.steps > 0, str(stream.neuro.steps))
    expect("485: «статус» называет кору", "кора:" in line and "доля в смеси" in line, line[-120:])
    stream.nshare = 0.5
    forecast = stream.forecast(stream.context("а б"))
    expect("485: порождение со смесью Коры работает", forecast is not None and len(forecast) == 3)
    stream.save()
    again = Stream(TINY, folder)
    expect("485: модель с корой читается (шаги и векторы сохранены)",
           again.neuro.steps == stream.neuro.steps and again.neuro.emb == stream.neuro.emb
           and again.ncursor == stream.ncursor)


def check_bench() -> None:
    """Честная мерка: Кора одним проходом точнее частотной базы на продолжении документации."""
    words = bench_stream.tokenize(bench_stream.corpus())
    start = len(words) // 2
    cfg = TINY
    vocab, train, held = bench_stream.vocab_from(cfg, words[start - 3000:start], words[start:start + 400])
    base = _ppl(bench_stream.unigram_losses(vocab, held))
    cortex, _speed = bench_stream.cortex_losses(train, held, vocab, cfg, 1)
    weights = _ppl(bench_stream.weight_losses(train, held, vocab, cfg, 1))
    expect("485: Кора одним проходом точнее частотной базы ({:.0f} < {:.0f}; веса {:.0f})".format(
        _ppl(cortex), base, weights), _ppl(cortex) < base)


def run_all() -> None:
    check_start()
    check_step()
    check_view()
    check_storage()
    check_stream()
    check_bench()


if __name__ == "__main__":
    run_all()
