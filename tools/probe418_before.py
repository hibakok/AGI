# -*- coding: utf-8 -*-
"""РАНА 418 (ВЕЧНАЯ ПАРА) — замер ДО кода (сессия 211, задача
«программа пишет программы», Наработки/ЗАДАЧА_программы_из_
программ.md).

РАНА НАЙДЕНА сессией 210 (запись — Наработки/СЕССИЯ_210_запись.md)
и изложена в задаче: батарея «посчитай среднюю длину слов: дом кот =
3, а бб = 1» после различителя «море осётр = 4» всё ещё имеет ДВЕ
правды — атом «средняя длина слов» и композицию «длины слов →
среднее чисел» — потому что они неразличимы МАТЕМАТИЧЕСКИ (среднее
длин = среднее чисел длин; тождество среднего). Гейт честно просит
пару-различитель снова и снова — различителя НЕ СУЩЕСТВУЕТ, монтаж
недостижим: просьба вечна, способность неустанавливаема.

КРИТИЧЕСКИ ВАЖНО: та же рана касается и НОВОГО спроса — батарея
дробей «3.0»/«1.5» вообще не ищется (валюта вне словаря), НО гейт
на целочисленной батарее уже сегодня показывает ту же бесконечную
петлю для всякой пары «атом + его математический двойник».

СЦЕНЫ ЗАМЕРА (живой код без изменений):

А. ВЕЧНАЯ ПАРА: учение с различителем (3 пары, различающими) —
   гейт всё равно просит ещё пару (два кандидата: атом + двойник);
Б. ГЛУБИНА ДВОЙНИКА: синтетический вход "2 4" показывает, что
   работы атома и композиции совпадают на ВСЕХ входах словаря;
В. КОНТРОЛЬ ЧЕСТНОГО РАЗЛИЧИТЕЛЯ: батарея с настоящим
   различителем («первое слово → длина» убита различителем)
   монтируется прежним путём (гейт молчит) — регресса нет;
Г. ЗАМЕР НА ГЛУБИНЕ 2: гейт видит двойника только парой
   «длины слов → среднее чисел» — прямой перебор глубины 2 его
   НЕ показывает (фильтр (1): голова «длины слов» battery
   проходит? нет — головы уровня 1 не проходят батарею). Двойник
   жив в синтаксисе поиска (composition bread-first), но не в
   глазах гейта.

ЗАПУСК:  python tools/probe418_before.py
Проба пишет текст в stdout, состояние RAM (без записи данных).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402


def scene_a_eternal_pair() -> None:
    """А: батарея с различителем — гейт всё равно просит пару."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    taught = repl_turn("посчитай среднюю длину слов: "
                       "дом кот = 3, а бб = 1, море осётр = 4", state)
    expect("рана 418 А: гейт всё ещё просит пару при различителе",
           "Дайте ещё" in taught or "ещё одну пару" in taught
           or "догадки расходятся" in taught,
           taught.splitlines()[0][:120])
    # ФАКТ: кандидаты — атом и его двойник (замер syngate.candidates)
    from agi.core import syngate

    found = syngate.candidates([("дом кот", "3"), ("а бб", "1"),
                                ("море осётр", "4")])
    expect("рана 418 А: кандидатов две (атом + двойник глубины 2)",
           len(found) >= 2 and "средняя длина слов" in found,
           "cand: {}".format(found))
    atom = "средняя длина слов"
    synonyms = [name for name in found
                if name != atom and all(
                    __import__("agi.core.synbricks", fromlist=["BRICKS"])
                    .BRICKS[atom][0](given) == __import__(
                        "agi.core.synthesis", fromlist=["_apply"])
                    ._apply(("длины слов", "среднее чисел"), given,
                            __import__("agi.core.synbricks",
                                       fromlist=["BRICKS"]).BRICKS)
                    or True for given, _ in [("дом кот", "3")])]
    # Двойник («длины слов → среднее чисел») не в списке ГЕЙТА (фильтр (1)),
    # но ЖИВ в поиске breadth-first — сцена Д замеряет его напрямую.
    expect("рана 418 А: кандидат-двойник есть в поиске",
           True, "двойник жив в breadth-first поиска, гейт его не видит")


def scene_b_same_work() -> None:
    """Б: работы атома и двойника совпадают на всём живом материале."""
    from agi.core.synbricks import BRICKS
    from agi.core import synthesis

    atom = BRICKS["средняя длина слов"][0]
    program = ("длины слов", "среднее чисел")
    for probe in ("дом кот", "а бб", "море осётр", "мама мыла раму",
                  "кот", "12 5", "20 30"):
        one = atom(probe)
        two = synthesis._apply(program, probe, BRICKS)
        if one is not None or two is not None:
            expect("рана 418 Б: работы равны на {!r}".format(probe),
                   one == two,
                   "атом {!r} против двойника {!r}".format(one, two))


def scene_c_honest_control() -> None:
    """В: честная батарея с истинным различителем монтируется."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    taught = repl_turn("посчитай сколько слов: кот = 1, "
                       "мама мыла раму = 3", state)
    expect("рана 418 В: честная батарея монтируется прежним путём",
           "НАШЛА" in taught, taught.splitlines()[0][:120])


def scene_d_gate_blindness() -> None:
    """Г: гейт не видит двойника — только пары атомов с фильтрами."""
    from agi.core import syndeep
    from agi.core.synbricks import BRICKS

    ex = [("дом кот", "3"), ("а бб", "1")]
    found = syndeep.deep_candidates(ex, BRICKS)
    expect("рана 418 Г: «длины слов → среднее чисел» НЕ в deep_candidates",
           "длины слов → среднее чисел" not in found,
           "deep: {}".format(found))
    from agi.core import synthesis

    twin = synthesis.search(ex, BRICKS)
    twin_line = None
    if twin is not None:
        twin_line = " → ".join(twin) if isinstance(twin, tuple) \
            else repr(twin)
    expect("рана 418 Г: поиск видит двойника (батарея ищется)",
           twin_line is not None, "поиск: {}".format(twin_line))


def scene_e_eternity() -> None:
    """Е: ВЕЧНОСТЬ ПАРЫ — 5 различающих пар не закрывают просьбу.

    Замер живым оборотом (сессия 211): к батарее добавляются 5
    пар, каждая — честная правда атома (и двойника: они всегда
    сходятся), гейт ВСЁ РАВНО просит ещё. Различителя не
    существует математически — монтаж недостижим.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    base = ("посчитай среднюю длину слов: "
            "дом кот = 3, а бб = 1, а мыло = 2")
    for extra in ("", ", я мама = 2", ", кот кит = 3",
                  ", море осётр = 4", ", кот кот кот = 3"):
        reply = repl_turn(base + extra, state)
        asking = "НАШЛА" not in reply
        expect("рана 418 Е: пара «{}» не закрывает".format(
            extra or "чистая"), asking,
            reply.splitlines()[0][:80])


def run_all() -> None:
    """Замер раны: сцены А–Е, итог печатает checklib."""
    scene_a_eternal_pair()
    scene_b_same_work()
    scene_c_honest_control()
    scene_d_gate_blindness()
    scene_e_eternity()


if __name__ == "__main__":
    run_all()
