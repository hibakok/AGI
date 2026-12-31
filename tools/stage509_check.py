# -*- coding: utf-8 -*-
"""Проверка этапа 509 — ОТКРЫТЫЙ СЛОВАРЬ (agi/stream/subwords.py, tokens.py, towermix.py, config.py):
слово без своего номера режется на подслова — базовые знаки и слияния, выученные из опыта.

Быстрая (секунды). Что доказывает:
0. Без потерь: слово из любых знаков (латиница, кириллица, цифры, «_», знак вне базы — escape) ->
   куски -> то же слово (контроль: прежняя корзина crc32 текст не возвращала).
1. Словарь Потока: активное слово — один номер; слово без номера — куски (номера ≥ SUB_BASE);
   смешанный текст читается обратно дословно.
2. Выучка: частые пары кусков редких слов рождают слияния, слово режется короче, чтение точное;
   одинаковые встречи — одинаковые слияния при любом порядке подачи (детерминизм). Контроли:
   одиночные встречи и слова со знаками вне базы слияний не дают; потолок cap держится.
3. Строки Башни: слово ниже vocab_max — своя строка, кусок — строка vocab_max + номер куска,
   чужой номер — строка «неизвестное слово»; живых строк хватает на все; смещения-частоты
   покрывают все строки; окно с кусками идёт шагом Башни без аварии.
4. Хранение: словарь с кусками читается обратно с теми же слияниями; файл прежнего вида (без
   «pieces») читается как база без слияний.
Запуск: python3 tools/stage509_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream.config import TINY  # noqa: E402
from agi.stream.subwords import ESCAPE, SUB_BASE, Subwords  # noqa: E402
from agi.stream.tokens import Vocab, tokenize  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402

FAILED = []
T0 = time.time()
TOTAL = 0


def expect(name: str, cond: bool, detail: str = "") -> None:
    global TOTAL
    TOTAL += 1
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def fill(vocab: Vocab) -> None:
    """Заполнить словарь до потолка: дальше каждое новое слово — без номера."""
    for i in range(vocab.config.vocab_max + 10):
        vocab.encode("заполнитель%d" % i)


def check_lossless() -> None:
    """Куски -> слово -> куски: любое слово читается дословно, знак вне базы — escape из 7 кусков."""
    sw = Subwords(0)
    words = ["привет", "python_3", "2016", "ъё", "a", "π日", "𝕏", "ω", "x" * 40]
    ok = all(sw.text(sw.encode(w)) == w for w in words)
    expect("без потерь: слово из любых знаков читается дословно", ok, ", ".join(words[:5]))
    ids = sw.encode("π日")
    expect("слово без номера начинается границей «▁»", sw.encode("привет")[0] == SUB_BASE + sw.mark)
    expect("знак вне базы — escape: «~» + 6 цифр (7 кусков на знак)", len(ids) == 15 and SUB_BASE + sw.escape in ids,
           "%d кусков" % len(ids))
    glued = Subwords(0).encode("абы") + Subwords(0).encode("валг")
    expect("соседние редкие слова не сливаются: граница видна чтению", Subwords(0).words(glued) == ["абы", "валг"],
           str(Subwords(0).words(glued)))
    expect("все номера кусков — в пространстве подслов (≥ SUB_BASE)", all(i >= SUB_BASE for i in sw.encode("слово")))


def check_vocab() -> None:
    """Словарь Потока: активное слово — номер, редкое — куски; текст читается дословно."""
    vocab = Vocab(TINY)
    own = vocab.encode("привет мир")
    expect("активное слово — один номер ниже vocab_max", own == [vocab._ids["привет"], vocab._ids["мир"]]
           and all(i < TINY.vocab_max for i in own))
    fill(vocab)
    text = "Привет заполнитель5 абырвалг неизвестноесловоxyz π"
    ids = vocab.encode(text)
    rare = [i for i in ids if i >= SUB_BASE]
    expect("слово без номера — куски подслов", len(rare) > 10 and all(i >= SUB_BASE for i in rare), "%d кусков" % len(rare))
    expect("смешанный текст читается дословно", " ".join(vocab.decode(ids)) == " ".join(tokenize(text)),
           " ".join(vocab.decode(ids))[:60])
    expect("слово без номера остаётся кандидатом на повышение (счёт ведётся)",
           vocab._waiting["абырвалг"] == 1)
    again = vocab.encode("абырвалг")
    expect("повторное редкое слово режется так же", again == [i for i in ids if i >= SUB_BASE][:len(again)])
    expect("word_of куска — None (ответы Потока честно отказываются, а не называют обрывок)",
           vocab.word_of(SUB_BASE) is None)
    expect("size() учитывает куски", vocab.size() == 7 + TINY.vocab_max + TINY.buckets + vocab.pieces.total())


def check_learn() -> None:
    """Выучка слияний из встреч: короче, точно, детерминированно; контроли."""
    table = {w: 20 for w in ("unhappy", "unhappiness", "unhappily", "unfair", "unfairness", "unfairly")}
    plain = Subwords(0).encode("unhappily")
    sw = Subwords(200)
    made = sw.learn(table)
    expect("частые пары кусков рождают слияния", made > 0, "%d слияний" % made)
    expect("выученное слово режется короче и читается точно",
           len(sw.encode("unhappily")) < len(plain) and sw.text(sw.encode("unhappily")) == "unhappily",
           "%d -> %d кусков" % (len(plain), len(sw.encode("unhappily"))))
    other = Subwords(200)
    other.learn(dict(reversed(list(table.items()))))
    expect("детерминизм: порядок подачи встреч не меняет слияния", other._pair == sw._pair)
    expect("контроль: одиночные встречи слияний не дают", Subwords(200).learn({"ab": 1, "cd": 1, "ab": 1}) == 0)
    expect("контроль: слова со знаками вне базы слияний не дают", Subwords(200).learn({"πab": 100, "aπ": 100}) == 0)
    cap = Subwords(3)
    cap.learn(table)
    expect("потолок cap держится", cap.learned == 3 and cap.total() == cap.base + 3, "выучено %d" % cap.learned)
    grown = Subwords(200)
    grown.learn({"ab": 5})
    grew = grown.learn({"abc": 10})
    expect("слияния продолжают базу: новое слияние из выученного куска", grew >= 1
           and len(grown.encode("abc")) < len(Subwords(0).encode("abc")) and grown.text(grown.encode("abc")) == "abc",
           "%d кусков" % len(grown.encode("abc")))
    fresh = Subwords(5)
    hits = [fresh.hear() for _ in range(2000)]
    expect("порог выучки: первый проход после 2000 редких слов, не раньше", hits.count(True) == 1 and not hits[0])


def check_tower() -> None:
    """Строки Башни: слова, куски и «неизвестное слово»; окно с кусками — шаг Башни."""
    st = Stream(TINY)
    base, span = TINY.vocab_max, st.vocab.pieces.total()
    unknown = base + span
    rows = list(st._tower_rows([7, SUB_BASE + 3, SUB_BASE + span - 1, SUB_BASE + span, 1 << 30, base + 5]))
    expect("слово ниже vocab_max — своя строка; кусок — vocab_max + номер",
           rows[:3] == [7, base + 3, base + span - 1], str(rows[:3]))
    expect("чужой номер (корзина прежних версий, слово сверх потолка) — строка «неизвестное слово»",
           rows[3:] == [unknown] * 3, str(rows[3:]))
    expect("живых строк Башни хватает на слова, куски и «неизвестное слово»", st.tower.live >= unknown + 1,
           "%d живых, нужно %d" % (st.tower.live, unknown + 1))
    priors = st._tower_priors()
    expect("смещения-частоты покрывают все строки", len(priors) == unknown + 1 and priors[-1] == priors[base])
    ids = st.vocab.encode("привет абырвалг неизвестноеслово заполнитель1 абырвалг " * 4)
    expect("тестовое окно длиннее контекста", len(ids) > TINY.tower.ctx + 1, "%d токенов" % len(ids))
    windows = st._tower_windows([], ids)
    before = st.tower.loss(windows[0])
    st.tower.step(windows[0])
    expect("окно с кусками: потеря считается и шаг Башни идёт", before > 0.0, "потеря %.2f" % before)
    view = st._tower_view(ids, [SUB_BASE, SUB_BASE + 1, 7])
    expect("взгляд Башни отвечает вероятностью и для куска", len(view) == 3 and all(0.0 <= p <= 1.0 for p in view.values()))


def check_store() -> None:
    """Хранение: куски и слияния читаются обратно; файл прежнего вида — база без слияний."""
    vocab = Vocab(TINY)
    fill(vocab)
    vocab.encode("абырвалг")
    vocab.pieces.learn({"unhappily": 20, "unhappy": 20, "unfair": 20})
    data = vocab.to_json()
    back = Vocab.from_json(data, TINY)
    word = "неизвестноесловоxyz"
    expect("словарь с кусками читается обратно: те же слияния и разрезка",
           back.pieces._pair == vocab.pieces._pair and back.encode(word) == vocab.encode(word),
           "слияний %d" % back.pieces.learned)
    old = {k: v for k, v in data.items() if k != "pieces"}
    plain = Vocab.from_json(old, TINY)
    expect("файл прежнего вида (без «pieces») читается: база без слияний, текст кодируется",
           plain.pieces.learned == 0 and plain.encode(word) == [SUB_BASE + k for k in plain.pieces._split(word)])
    fresh = Vocab(TINY)
    fresh.encode("unhappily")
    fresh.pieces.learn({"unhappy": 20, "unhappily": 20})
    expect("кэш не мешает выучке: после новых слияний слово режется по-новому",
           len(fresh.encode("unhappily")) < len(Subwords(0).encode("unhappily")))


def run_all() -> None:
    for one in (check_lossless, check_vocab, check_learn, check_tower, check_store):
        print("—", one.__doc__.split(":")[0])
        one()


if __name__ == "__main__":
    run_all()
    print("ЭТАП 509: проверок %d, ошибок %d, %.1f с" % (TOTAL, len(FAILED), time.time() - T0))
    sys.exit(1 if FAILED else 0)
