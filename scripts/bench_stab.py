# Устойчивость Коры: потолок отклонения и затухание на 10 и 60 тыс. токенов (1 начало).
import os, sys, math, time
ROOT = sys.argv[1]; sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from bench_stream import corpus, origins_of, vocab_from, unigram_losses, weight_losses, ppl
from agi.stream.config import DEFAULT
from agi.stream.neuro import Neuro, learn, losses
from agi.stream.tokens import tokenize
words = tokenize(corpus())
for size in (10000, 60000):
    start = origins_of(len(words), size, 600, 1)[0]
    vocab, train, held = vocab_from(DEFAULT, words[start - size:start], words[start:start + 600])
    print("опыт", size, "частота %.0f веса %.0f" % (ppl(unigram_losses(vocab, held)), ppl(weight_losses(train, held, vocab, DEFAULT, 1))))
    for name, kw, lr in (("база lr .1", {}, 0.1), ("потолок 3", {"dev_max": 3.0}, 0.1), ("потолок 3 + затухание .01", {"dev_max": 3.0, "decay": 0.01}, 0.1),
                         ("потолок 3 lr .05", {"dev_max": 3.0}, 0.05), ("затухание .02", {"decay": 0.02}, 0.1)):
        net = Neuro(32, 32, 3, lr, **kw); t = time.monotonic()
        learn(net, train, vocab, count=32)
        print("   %-28s перплексия %10.1f  (%.0f т/с)" % (name, ppl(losses(net, held, vocab, train[-3:])), len(train) / (time.monotonic() - t)))
