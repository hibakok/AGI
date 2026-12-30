# -*- coding: utf-8 -*-
"""Проверки этапа 487 — Каркас: классы смысла и искатель опыта.

Кирпичики без запуска программы (секунды): чистка викитекста; своя
документация одним текстом; классы смысла на синтетическом языке
различают две группы предметов по контекстам (соседи по смыслу — свои);
предсказатель классов предлагает слова; сохранение и чтение точны;
чужая (преждевременно LSH) таблица не читается; веса принимают кандидатов
извне; живой путь — обороты и файл, сон пересчитывает классы, перезагрузка
возвращает векторы; искатель в режиме проверок себя не читает, но очередь
в поток отдаёт; честная мерка (2 начала, 10 тыс. токенов): веса с классами
смысла не хуже весов с LSH-подписями.

Запуск: selfcheck --stages 487.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from checklib import expect  # noqa: E402

from agi.core import seeker as S  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.stream.classes import Classes  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.counter import Counter  # noqa: E402
from agi.stream.meaning import Meaning  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import tokenize  # noqa: E402
from agi.stream.weights import Weights  # noqa: E402
from bench_stream import corpus, origins_of, ppl, vocab_from  # noqa: E402
from agi.stream.config import DEFAULT  # noqa: E402

ANIMALS = ["киты", "дельфины", "собаки", "вороны", "лягушки"]
THINGS = ["столы", "стулья", "шкафы", "диваны", "табуреты"]
SEA = ["плавают", "дышат", "едят", "спят", "прыгают"]
WOOD = ["стоят", "скрипят", "пачкаются", "падают", "стояли"]


def _synthetic() -> str:
    """Синтетический язык: животные — с «морскими» глаголами, мебель — с «комнатными»."""
    out = []
    for a, v in zip(ANIMALS, SEA):
        out.append("%s %s в воде. %s %s весь день." % (a, v, a, SEA[(SEA.index(v) + 1) % 5]))
    for t, v in zip(THINGS, WOOD):
        out.append("%s %s в комнате. %s %s весь день." % (t, v, THINGS[(THINGS.index(t) + 1) % 5], WOOD[(WOOD.index(v) + 2) % 5]))
    return " ".join(out) * 6


def check_plain() -> None:
    text = S.plain("== Заголовок ==\nТекст '''жирный''' {{ref|a}} про [[Москва|Москву]] <ref>x</ref>\n* пункт | ячейка\n[[Файл:A.jpg|мини]]")
    expect("чистка викитекста: без шаблонов и тегов", "{{" not in text and "<ref" not in text and "[[" not in text)
    expect("чистка викитекста: текст и ссылка сохранены", "Москву" in text and "Заголовок" in text and "пункт" in text)


def check_own() -> None:
    text = S.own_text(Path(ROOT))
    expect("корень программы найден", (S.root() / "README.md").is_file())
    expect("своя документация непуста", len(text) > 100000, str(len(text)))
    expect("начинается с README", text.startswith("# Агни"), text[:20])


def _mean(text: str):
    from agi.stream.tokens import Vocab
    vocab = Vocab(TINY)
    ids = vocab.encode(text.lower())
    vocab.count(ids)
    counter = Counter(TINY.order, TINY.alpha)
    counter.learn(ids)
    m = Meaning(8, 32)
    m.rebuild(vocab, counter, ids)
    return vocab, m


def check_meaning() -> None:
    vocab, m = _mean(_synthetic())
    whale, dolphin, table = vocab.id_of("киты"), vocab.id_of("дельфины"), vocab.id_of("столы")
    near = [w for w, _c in m.near(whale, 4)]
    expect("классы смысла: слова получили классы", m.words() >= 15, str(m.words()))
    expect("соседи китов — животные", sum(1 for w in near if w in [vocab.id_of(a) for a in ANIMALS]) >= 2,
           ", ".join(vocab.word_of(w) for w in near))
    expect("смысл сближает китов с дельфинами сильнее, чем со столами",
           dict(m.near(whale, 50)).get(dolphin, -1) > dict(m.near(whale, 50)).get(table, -1))
    expect("предсказатель классов предлагает слова", len(m.propose([whale])) > 0)
    data = m.pack()
    again = Meaning(8, 32)
    expect("pack/unpack читается", again.unpack(data))
    expect("pack/unpack: предсказатели те же", again.pair == m.pair and again.single == m.single)
    expect("pack/unpack: векторы те же (до кванта)",
           all(abs(a - b) < 1e-4 for k in list(m.vecs)[:20] for a, b in zip(m.vecs[k], again.vecs[k])))
    foreign = Meaning.from_json({"bits": 10, "kinds": 5, "table": {"7": 1}})
    expect("преждевременная таблица LSH не читается как смысл", foreign.words() == 0)


def check_weights() -> None:
    vocab, m = _mean(_synthetic())
    weights = Weights(TINY.w_lr, TINY.w_cands)
    ids = vocab.encode(_synthetic().lower())
    weights.learn(ids, vocab, m)
    ctx = [vocab.id_of("киты"), vocab.id_of("плавают")]
    _c, cset = weights.candidates([], vocab, m.propose(ctx))
    expect("веса берут кандидатов из классов смысла", len(cset) > 0 and all(isinstance(c, int) for c in cset))


def check_live() -> None:
    state = AppState()
    stream = state.stream
    for line in ["киты дышат лёгкими", "акулы дышат жабрами", "кто дышит жабрами?"]:
        stream.turn(line, "услышал")
    stream.text(_synthetic())
    while stream.background_steps < 2 * TINY.w_every and stream.background_steps < 400:
        stream.replay_step()
    expect("сон пересчитал классы смысла", stream.classes.words() > 0, str(stream.classes.words()))
    state.seeker.ready.append("дельфины плавают в океане")
    expect("искатель отдаёт очередь в поток", state.seeker.drain() == 1)
    os.environ["AGI_STREAM_TINY"] = "1"          # режим проверок — явно, как у сквозных запусков (рана этапа 487: ждали флага, которого в процессе нет)
    try:
        expect("в режиме проверок себя не читает", state.seeker.read_own(Path(ROOT)) == 0)
    finally:
        os.environ.pop("AGI_STREAM_TINY", None)
    folder = Path(tempfile.mkdtemp())
    stream.folder = folder
    stream.save()
    again = Stream(TINY, folder)
    expect("перезагрузка вернула векторы смысла", len(again.classes.vecs) == len(stream.classes.vecs)
           and again.classes.table == stream.classes.table)


def check_quality() -> None:
    words = tokenize(corpus())
    cfg = DEFAULT
    better = 0
    for origin in origins_of(len(words), 10000, 600, 2):
        vocab, train, held = vocab_from(cfg, words[origin - 10000:origin], words[origin:origin + 600])
        counter = Counter(cfg.order, cfg.alpha)
        counter.learn(train)
        lsh = Classes(cfg.w_bits)
        lsh.rebuild(vocab, counter)
        meaning = Meaning(cfg.m_clusters)
        meaning.rebuild(vocab, counter, train)
        a = Weights(cfg.w_lr, cfg.w_cands)
        a.learn(train, vocab, lsh)
        b = Weights(cfg.w_lr, cfg.w_cands)
        b.learn(train, vocab, meaning)
        better += ppl(b.losses(held, vocab, meaning, train[-32:])) <= ppl(a.losses(held, vocab, lsh, train[-32:])) * 1.05
    expect("честная мерка: классы смысла не хуже LSH (2 начала)", better == 2, "%d/2" % better)


def run_all() -> None:
    check_plain()
    check_own()
    check_meaning()
    check_weights()
    check_live()
    check_quality()


if __name__ == "__main__":
    run_all()
