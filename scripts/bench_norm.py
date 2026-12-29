# Нормирование длины векторов слов против расходимости Коры (затухание, потолок отклонения) на 10 и 60 тыс.
import os, sys, time
ROOT = sys.argv[1]; sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from bench_stream import corpus, origins_of, vocab_from, unigram_losses, count_losses, weight_losses, mix, ppl, cortex_losses
from agi.stream.config import DEFAULT
from agi.stream.tokens import tokenize
words = tokenize(corpus())
for unit, decay, dev in ((1.0, 0.0, 6.0), (0.5, 0.0, 6.0)):
    cfg = DEFAULT._replace(neuro=DEFAULT.neuro._replace(decay=decay, dev_max=dev, unit=unit))
    for size, origins in ((60000, 1), (10000, 3)):
        rows = {}
        for start in origins_of(len(words), size, 600, origins):
            vocab, train, held = vocab_from(DEFAULT, words[start - size:start], words[start:start + 600])
            nc, speed = cortex_losses(train, held, vocab, cfg, 1)
            count = count_losses(train, held, cfg.order, cfg.alpha); wl = weight_losses(train, held, vocab, cfg, 1)
            for k, v in (("частота", ppl(unigram_losses(vocab, held))), ("счёт", ppl(count)), ("веса", ppl(wl)), ("кора", ppl(nc)),
                         ("счёт+веса", mix([count, wl], [0.5, 0.5])), ("трое", mix([count, wl, nc], [1/3]*3))):
                rows.setdefault(k, []).append(v)
        print("unit %.1f decay %.3f dev_max %.0f | %5d | " % (unit, decay, dev, size) + " | ".join("%s %.1f" % (k, sum(v)/len(v)) for k, v in rows.items()), flush=True)
