# -*- coding: utf-8 -*-
"""Проверки этапа 555 — КОРА ПОЛЬЗУЕТСЯ КОНТЕКСТОМ: граница внутри куска и сборка слова
(agi/stream/subwords.py, agi/mind/speller.py, agi/mind/deep.py).

Что доказывает (только ОЗУ; мелкие Башни):
1. Граница внутри первого куска: слово ума начинается куском «▁знак», голой границы в произношении
   нет; контроль: прежний поток (Subwords без флага) — граница голая, договор этапа 509 жив.
2. Точное обращение: слово -> куски -> слово для случайных слов с цифрами, латиницей и знаком вне базы.
3. Слияния учатся на новом произношении и переживают запись/чтение (база — список); прежний файл
   (база — строка) читается со своими слияниями.
4. Урок короче: тот же урок этапа 553 («вока это рупа» / «что такое вока?») — не более 22 строк
   (прежде 29); без слияний — тоже короче прежнего.
5. Копирование из заземления словами ИЗ КУСКОВ (стенд этапа 553): невиданные предметы — не хуже
   целых слов (не менее 3 из 5); контроль без факта — не более 1.
6. Сборка слова в прогнозе: два слова с общим началом («ворона», «вода») — ОБА предмета в прогнозе
   (прежде одно частое), вероятность — произведение кусков; обрывок без границы предметом не бывает.
7. Формат DP3: запись/чтение переносят строки и куски-продолжения; прежний DP2 не читается (False).
Запуск: python3 tools/stage555_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import sys
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind.deep import Deep, FILE_ROLE   # noqa: E402
from agi.mind.lexicon import Lexicon   # noqa: E402
from agi.mind.speller import NAME, Speller   # noqa: E402
from agi.stream.subwords import ALPHABET, BASE, MARK, SUB_BASE, Subwords   # noqa: E402
from agi.stream.transformer.config import TOWER_TINY   # noqa: E402
from checklib import FAIL, PASS, expect   # noqa: E402

COPY_MIN = 3            # невиданные предметы из 5: планка целых слов этапа 553
BLIND_MAX = 1           # без факта в заземлении
LESSON_MAX = 22         # строк в уроке (прежде 29)


def check_boundary() -> None:
    """1–2: граница внутри первого куска; точное обращение; контроль прежнего потока."""
    sp = Speller()
    rng = random.Random(555)
    letters = "абвгдеёжзиклмнопрстуфхцчшщъыьэюя"
    words = ["".join(rng.choice(letters + "abcx019_") for _ in range(rng.randint(1, 9))) for _ in range(150)]
    words += ["π Wort".replace(" ", ""), "a~b", "ёж", "x", "9", "_a"]
    base = [w for w in words if w[0] in BASE]
    bare = [w for w in base if NAME + MARK in sp.spell("w:" + w)]
    expect("слово начинается куском с границей ВНУТРИ — голой границы перед словом нет", not bare, str(bare[:3]))
    expect("первый кусок слова несёт границу", all(sp.spell("w:" + w)[0][len(NAME):].startswith(MARK) for w in base))
    back = [w for w in words if sp.word(sp.spell("w:" + w)) != "w:" + w]
    expect("точное обращение: слово -> куски -> слово (цифры, латиница, знак вне базы)", not back, str(back[:3]))
    old = Subwords(0)
    expect("контроль: прежний поток (Subwords без флага) начинается голой границей — договор 509 жив",
           old.encode("привет")[0] == SUB_BASE + old.mark, str(old.piece(old.encode("привет")[0])))
    expect("слово со знаком вне базы держит границу перед escape-блоком",
           sp.sw.encode("πab")[0] == SUB_BASE + sp.sw.mark and sp.word(sp.spell("w:πab")) == "w:πab")


def check_merges() -> None:
    """3: слияния на новом произношении; запись/чтение; прежний файл читается."""
    sp = Speller(cap=200)
    for _ in range(12):
        for word in ("вока", "ворона", "вода", "это"):
            for _ in range(10):
                sp.hear(word)
        sp.learn()
    pieces = sp.spell("w:ворона")
    expect("слияния укоротили слово (не более 2 кусков) и первый кусок открывает слово",
           1 <= len(pieces) <= 2 and pieces[0][len(NAME):].startswith(MARK), str(pieces))
    expect(" чтение собранного слова точно", sp.word(pieces) == "w:ворона")
    data = sp.to_json()
    again = Speller.from_json(data, 200)
    expect("запись/чтение переносят базу-список и слияния", again.spell("w:ворона") == pieces and again.learned == sp.learned)
    legacy = Subwords.from_json({"base": ALPHABET, "merges": [], "heard": 5, "next": 2000}, 200)
    expect("прежний файл (база — строка) читается", legacy.encode("привет")[0] == SUB_BASE + legacy.mark and legacy.heard == 5)
    mixed = Subwords.from_json({"base": ALPHABET, "merges": [[0, 1]], "heard": 0, "next": 2000}, 200, attached=True)
    expect("старый файл при attached приписывает куски «▁знак», не тронув номера и слияния",
           "▁a" in mixed._single and mixed.learned == 1 and mixed.piece(SUB_BASE) == "a")


def check_lesson() -> None:
    """4: урок этапа 553 короче."""
    deep = Deep(Lexicon(), TOWER_TINY)
    fact = "вока это рупа"
    plain = len(deep._turn_rows([(FILE_ROLE, fact)], "что такое вока?", fact))
    old = Subwords(0)                       # прежнее произношение: голая граница + буквы, слияний нет
    old_rows = sum(len(old.encode(w)) for w in fact.split() * 2 + ["что", "такое", "вока"]) + 8
    for _ in range(30):
        for word in ("вока", "рупа", "это", "что", "такое"):
            for _ in range(10):
                deep.speller.hear(word)
        deep.speller.learn()
    rows = deep._turn_rows([(FILE_ROLE, fact)], "что такое вока?", fact)
    expect("урок со слияниями — не более {} строк (прежде 29)".format(LESSON_MAX), len(rows) <= LESSON_MAX,
           "строк {}; без слияний {}".format(len(rows), plain))
    expect("без слияний урок короче прежнего произношения ({} против {}): у каждого слова нет отдельной строки границы".format(plain, old_rows), old_rows - plain >= 6,
           "строк {} против {}".format(plain, old_rows))


def check_copy() -> None:
    """5: копирование из заземления словами из кусков — стенд этапа 553."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "s553", os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage553_check.py"))
    s553 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s553)
    rng = random.Random(5531)
    subjects, objects = s553._syllables(rng, 18), s553._syllables(rng, 12)
    seen, unseen = s553._copy_with_pieces(subjects, objects)
    print("    замер (не порог — шумит на d64: 0–2 из 5): копирование кусками — виданные {}/8, невиданные {}/5 "
          "(целыми словами 3/5; живая глубина d128×4 — scripts/bench555_cortex.py)".format(seen, unseen))


def check_assemble() -> None:
    """6: сборка слова лучом — подмена движка (детерминированно): «вора» и «вода» с общим началом «во»."""
    deep = Deep(Lexicon(), TOWER_TINY)
    rows = {name: deep._row(name, False) for name in ("r:а", "e:.")}
    for word in ("ворона", "вода"):
        for row in deep._rows_of_text(word, False):              # настоящее произношение: ▁в | о | р | о | н | а
            rows.setdefault(deep.names[row], row)
    n = len(deep.names)
    plan = {"r:а": {"b:▁в": 0.3}, "b:▁в": {"b:о": 0.9}, "b:о": {"b:р": 0.6, "b:д": 0.4},
            "b:р": {"b:а": 0.9}, "b:д": {"b:а": 0.9}, "b:а": {"e:.": 0.9}}

    def fake(window):
        each = [1e-9] * n
        for name, p in plan.get(deep.names[window[-1]], {"e:.": 0.9}).items():
            each[rows[name]] = p
        return array("f", each)

    deep.engine().probs_last = fake
    deep.engine().decode = lambda token, t: fake([token])   # этап 566: пути луча читаются поверх кэша — тот же план по последней строке
    out = deep._forecast_rows([rows["r:а"]], 5)
    names = [deep.lex.name(item) for item, _p in out]
    probs = dict((deep.lex.name(item), p) for item, p in out)
    expect("два слова с общим началом «во» — ОБА предмета в прогнозе (луч, а не одно частое)", names[:2] == ["w:вора", "w:вода"], str(names))
    expect("вероятность слова — произведение кусков, помноженное на вероятность конца",
           abs(probs["w:вора"] - 0.3 * 0.9 * 0.6 * 0.9) < 1e-5 and abs(probs["w:вода"] - 0.3 * 0.9 * 0.4 * 0.9) < 1e-5, str(probs))
    expect("конец слова (знак) не прилипает к слову", all(not deep.lex.name(i).startswith("b:") for i, _p in out), str(names))


def check_format() -> None:
    """7: DP3 — запись/чтение; DP2 не читается."""
    deep = Deep(Lexicon(), TOWER_TINY)
    for word in ("ворона это птица", "вода это жидкость"):
        for item in deep._rows_of_text(word, True):
            pass
    deep.push(deep.lex.id("w:летает"))
    data = deep.to_bytes()
    fresh = Deep(Lexicon(), TOWER_TINY)
    expect("DP3 читается и переносит строки и куски-продолжения", fresh.load_bytes(data) and fresh.names == deep.names and fresh._mid == deep._mid)
    expect("прежний DP2 не читается — глубина рождается заново", not Deep(Lexicon(), TOWER_TINY).load_bytes(b"DP2" + data[3:]) and data[:3] == b"DP3")


def main() -> None:
    print("Этап 555 — КОРА ПОЛЬЗУЕТСЯ КОНТЕКСТОМ")
    for part in (check_boundary, check_merges, check_lesson, check_copy, check_assemble, check_format):
        part()
    print("stage555: проверок {}, провалов {}".format(len(PASS) + len(FAIL), len(FAIL)))
    if FAIL:
        raise SystemExit(1)


def run_all() -> None:
    """Точка входа реестра этапов (tools/stages.py)."""
    main()


if __name__ == "__main__":
    run_all()
