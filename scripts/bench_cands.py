# Кора с softmax по настоящим кандидатам (счёт + веса + частые) против прежней сэмплированной.
import os, sys, math, time
ROOT = sys.argv[1]; sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from bench_stream import corpus, origins_of, vocab_from, unigram_losses, count_losses, weight_losses, mix, ppl
from agi.stream.config import DEFAULT
from agi.stream.counter import Counter
from agi.stream.classes import Classes
from agi.stream.features import featurize
from agi.stream.neuro import Neuro
from agi.stream.neuro.train import learn_cands, losses_cands
from agi.stream.tokens import tokenize
from agi.stream.weights import Weights
words = tokenize(corpus())
lr = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1
for size, origins in ((10000, 3), (60000, 1)):
    rows = {}
    for start in origins_of(len(words), size, 600, origins):
        vocab, train, held = vocab_from(DEFAULT, words[start - size:start], words[start:start + 600])
        counter = Counter(DEFAULT.order, DEFAULT.alpha); counter.learn(train)
        classes = Classes(DEFAULT.w_bits); classes.rebuild(vocab, counter)
        weights = Weights(DEFAULT.w_lr, DEFAULT.w_cands); weights.learn(train, vocab, classes)
        def propose(ctx, target, counter=counter, weights=weights, classes=classes, vocab=vocab):
            heads = [s for s, _ in counter.heads(counter.hashes(ctx[-DEFAULT.order:]), limit=16)]
            cands, _ = weights.candidates(featurize(ctx[-32:], vocab, classes), vocab)
            return heads + cands + vocab.top(16)
        net = Neuro(32, 32, 3, lr); t = time.monotonic()
        learn_cands(net, train, vocab, train[:0], propose)
        speed = len(train) / (time.monotonic() - t)
        nc = losses_cands(net, held, vocab, train[-3:], propose)
        base = unigram_losses(vocab, held); count = count_losses(train, held, DEFAULT.order, DEFAULT.alpha)
        wl = weight_losses(train, held, vocab, DEFAULT, 1)
        for k, v in (("частота", ppl(base)), ("счёт", ppl(count)), ("веса", ppl(wl)), ("кора-кандидаты", ppl(nc)),
                     ("веса+кора", mix([wl, nc], [0.5, 0.5])), ("счёт+веса+кора", mix([count, wl, nc], [1/3]*3))):
            rows.setdefault(k, []).append(v)
        rows.setdefault("т/с", []).append(speed)
    print("опыт", size, " | ".join("%s %.1f" % (k, sum(v)/len(v)) for k, v in rows.items()))
