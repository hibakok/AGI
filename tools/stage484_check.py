# -*- coding: utf-8 -*-
"""Проверки этапа 484 — честная мерка, словарь на всю жизнь, веса учат токен один раз.

Кирпичики без запуска программы (секунды): доверие счёта по разнообразию
контекста (шаблон уверен, разнообразный контекст не душит новое слово);
словарь растёт — слово-кандидат,
повторившееся чаще редчайшего активного, получает свой номер, редчайшее
уступает место (счёт — в корзину, номера не переиспользуются, сумма счётов
равна total); слово, встреченное один раз, остаётся корзиной; запись и
чтение словаря (включая кандидатов) и старый формат; очередь учёбы весов —
обороты и файлы попадают в неё, «сон» учит каждый токен ровно один раз
(после слива очереди веса не меняются); запись и чтение очереди; честная
мерка на продолжении документации — веса одним проходом точнее частотной
базы (и вторая эпоха им вредит).

Запуск: selfcheck --stages 484.
"""
from __future__ import annotations

import math
import os
import sys

from checklib import expect  # ROOT: путь репозитория

from agi.stream import TINY, Stream
from agi.stream.config import DEFAULT
from agi.stream.tokens import Vocab

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0,ROOT)
from scripts import bench_stream  # noqa: E402


def _small_vocab() -> Vocab:
    """Словарь на 5 активных слов и 4 корзины."""
    return Vocab(DEFAULT._replace(vocab_max=5, buckets=4))


def check_promotion() -> None:
    """Повторяющееся слово вне словаря получает номер; редчайшее уступает место."""
    vocab = _small_vocab()
    text = " ".join(["а"] * 10 + ["б"] * 8 + ["в"] * 6 + ["г"] * 4 + ["д"] * 2
                    + ["е"] + ["ж"] * 3 + ["з"] * 5 + ["и"] * 7)
    vocab.count(vocab.encode(text))
    active = {vocab.word_of(i): n for i, n in vocab.counts().items() if vocab.word_of(i)}
    expect("484: словарь полон активными словами", vocab.words() == 5, str(active))
    expect("484: повторявшиеся слова получили номера",
           all(word in active for word in ("а", "б", "в", "з", "и")), str(active))
    expect("484: редчайшие уступили место (их номера свободны)",
           all(word not in active for word in ("г", "д", "е", "ж")), str(active))
    expect("484: одиночное слово осталось корзиной", "е" not in vocab._ids)
    expect("484: счёт уступившего перешёл в корзину (сумма = total)",
           sum(vocab.counts().values()) == vocab.total == len(text.split()), str(vocab.total))
    expect("484: номера не переиспользуются", vocab.next_id == len(active) + vocab.promoted + 7,
           str(vocab.next_id))


def check_storage() -> None:
    """Запись и чтение словаря: активные слова, счёты, кандидаты; старый формат читается."""
    vocab = _small_vocab()
    vocab.count(vocab.encode(" ".join(["а"] * 10 + ["б"] * 8 + ["в"] * 6 + ["г"] * 4 + ["д"] * 2 + ["ж"] * 3 + ["з"] * 5)))
    again = Vocab.from_json(vocab.to_json(), vocab.config)
    expect("484: словарь переживает запись (слова, счёты, следующий номер)",
           again._words == vocab._words and again._counts == vocab._counts and again.next_id == vocab.next_id)
    expect("484: кандидаты переживают запись", again._waiting == vocab._waiting, str(again._waiting))
    old = Vocab.from_json({"words": ["а", "б"], "counts": {"7": 3}, "total": 3}, vocab.config)
    expect("484: старый формат словаря читается (слова по порядку)",
           old.words() == 2 and old.word_of(7) == "а" and old.word_of(8) == "б" and old.next_id == 9)


def check_queue() -> None:
    """Очередь учёбы: обороты и файлы входят, сон учит каждый токен один раз."""
    stream = Stream(TINY)
    stream.turn("киты дышат лёгкими", "хорошо")
    stream.text("акула это рыба. дельфин это зверь.")
    queued = len(stream.wqueue)
    expect("484: обороты и файлы попадают в очередь весов", queued > 10, str(queued))
    learned = 0
    while len(stream.wqueue) >= TINY.window:
        stream.replay_step()
        learned += 1
    expect("484: сон слил очередь весов", len(stream.wqueue) < TINY.window, str(len(stream.wqueue)))
    nodes, steps = stream.weights.nodes(), stream.weights.steps
    for _ in range(5):
        stream.replay_step()
    expect("484: после слива очереди веса не переучиваются (нет эпох)",
           stream.weights.nodes() == nodes and stream.weights.steps == steps,
           "{}/{} {}".format(stream.weights.nodes(), nodes, stream.weights.steps - steps))


def check_queue_storage() -> None:
    """Запись и чтение: не выученное весами до выхода остаётся в очереди."""
    import tempfile
    from pathlib import Path
    stream = Stream(TINY)
    stream.turn("киты дышат лёгкими", "хорошо")
    with tempfile.TemporaryDirectory() as folder:
        stream.folder = Path(folder)
        stream.save()
        again = Stream(TINY, Path(folder))
    expect("484: очередь весов переживает запись (хвост истории)",
           len(again.wqueue) > 0 and again.wqueue == stream.wqueue
           and again.wqueue == again.history[-len(again.wqueue):],
           "{} / {}".format(len(again.wqueue), len(stream.wqueue)))


def check_trust() -> None:
    """Доверие счёта: частый, но разнообразный контекст не душит новое слово."""
    from agi.stream.counter import Counter, trust
    expect("484: слабость доверия — число разных продолжений (не меньше 1)",
           trust(300, 200, 8.0) == 200 and trust(5, 1, 8.0) == 1)
    counter = Counter(3, 8.0)
    counter.learn([7] + [x for _ in range(50) for x in (10, 11)])   # 10 -> 11, 11 -> 10
    p_template = counter.probs(counter.hashes([10]), [11])[0]
    expect("484: шаблонный контекст уверен", p_template > 0.9, "{:.3f}".format(p_template))
    words = list(range(20, 60))
    counter.learn([7] + [x for w in words for x in (9, w)])   # контекст 9: 40 разных продолжений
    diverse = counter.probs(counter.hashes([9]), words)[0]
    expect("484: разнообразный контекст оставляет новому слову долю частоты (не почти нуль)",
           diverse > 0.005, "{:.4f}".format(diverse))


def check_bench() -> None:
    """Честная мерка: веса одним проходом точнее частотной базы на продолжении."""
    words = bench_stream.tokenize(bench_stream.corpus())
    start = len(words) // 2
    cfg = TINY
    vocab, train, held = bench_stream.vocab_from(cfg, words[start - 3000:start], words[start:start + 400])
    base = math.exp(sum(bench_stream.unigram_losses(vocab, held)) / len(held))
    once = math.exp(sum(bench_stream.weight_losses(train, held, vocab, cfg, 1)) / len(held))
    twice = math.exp(sum(bench_stream.weight_losses(train, held, vocab, cfg, 2)) / len(held))
    expect("484: веса одним проходом точнее частотной базы ({:.0f} < {:.0f})".format(once, base), once < base)
    expect("484: второй проход весам вредит ({:.0f} > {:.0f})".format(twice, once), twice > once)


def run_all() -> None:
    check_promotion()
    check_storage()
    check_queue()
    check_queue_storage()
    check_trust()
    check_bench()
