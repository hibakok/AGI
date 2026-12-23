# -*- coding: utf-8 -*-
"""Проверки этапа 407: ПЯТЬ ПРИМИТИВОВ ПО СПИСКУ РАЗВЕДКИ 406 —
«буквы через пробел», «число заглавных», «только заглавные»,
«первые буквы местами», «средняя длина слов» (словарь 38 -> 43;
MAX_PROGRAMS 53000 -> 82000 — уровень 3 из 43 кирпичей перебирается
целиком: 81399 программ, замер молчания ~0.25 с).

Сцены (по пробе tools/probe406_before.py, сцена В — замер ДО кода:
3 из 8 звучали подгонками/совпадениями, после — 5 честных примитивов
+ 2 просьбы вопросной формой честно живёт спросом):

- А. КИРПИЧИ ЮНИТ: каждый кирпич — живая функция и код-лямбда
  сходятся ДО БУКВЫ (паритет — валюта песочницы, этап 156);
- Б. ЖИВОЙ ОБОРОТ: просьбы звучат через repl_turn (учёба),
  применение считает верно;
- В. ЧЕСТНОСТЬ ГРАНИЦ: неприменимый вход — None («только
  заглавные» без заглавных, «первые буквы местами» одного слова);
- Г. ПОТОЛОК ПЕРЕБОРА: MAX_PROGRAMS покрывает уровень 3 словаря
  из 43 кирпичей целиком (81399 < 82000), молчание мгновенно.
"""
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import checklib  # noqa: E402

from agi.core import mind, synthesis  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.core.synbricks import BRICKS  # noqa: E402


def expect(title: str, ok: bool, detail: str = "") -> None:
    """Одна проверка с честным итогом (как у всех проверок этапов)."""
    checklib.expect(title, ok, detail)


def unit() -> None:
    """А: паритет живой функции и код-лямбды ДО БУКВЫ."""
    pairs = [
        ("буквы через пробел", [("дом кот", "д о м к о т"),
                                ("лес", "л е с"), ("123", None)]),
        ("число заглавных", [("Мам Дом", "2"), ("дом кот", "0"),
                             ("АБВ", "3")]),
        ("только заглавные", [("Мам Дом", "МД"), ("дом кот", None),
                              ("АБВ", "АБВ")]),
        ("первые буквы местами", [("дом кот", "ком дот"),
                                  ("дом кот сад", "сом дот кад"),
                                  ("дом", None)]),
        ("средняя длина слов", [("дом кот", "3"), ("а бб", "1"),
                                ("дом", "3")]),
    ]
    for name, cases in pairs:
        expect("407-А: кирпич в словаре — {}".format(name),
               name in BRICKS, "строка данных жива")
        fn, code = BRICKS[name]
        compiled = eval(code)
        for given, expected in cases:
            expect("407-А: {}({!r}) = {!r}".format(name, given, expected),
                   fn(given) == expected and compiled(given) == expected,
                   "живая {!r} / лямбда {!r}".format(
                       fn(given), compiled(given)))


def live() -> None:
    """Б: просьбы звучат, применение считает."""
    teachings = [
        ("напиши буквы слов: дом кот = д о м к о т, лес = л е с",
         "буквы через пробел"),
        ("посчитай заглавные буквы: Мам Дом = 2, дом кот = 0",
         "число заглавных"),
        ("оставь только заглавные: Мам Дом = МД, Кот Сад = КС",
         "только заглавные"),
        ("поменяй местами первые буквы слов: дом кот = ком дот, "
         "лес сом = сес лом", "первые буквы местами"),
        ("посчитай среднюю длину слов: дом кот = 3, море окно = 4",
         "средняя длина слов"),
    ]
    for phrase, brick in teachings:
        answer = mind.think(phrase, AppState(ram=True))
        expect("407-Б: звучит «{}»".format(phrase.split(":")[0][:30]),
               "НАШЛА её сама поиском" in answer and brick in answer,
               answer[:70])
    state = AppState(ram=True)
    mind.think("поменяй местами первые буквы слов: дом кот = ком дот, "
               "лес сом = сес лом", state)
    applied = mind.think(
        "поменяй местами первые буквы слов: лес дом", state)
    expect("407-Б: применение считает (лес дом -> дес лом)",
           applied == "дес лом", "живой ответ: {!r}".format(applied[:40]))


def honesty() -> None:
    """В: неприменимый вход — честный None."""
    upper = BRICKS["только заглавные"][0]
    expect("407-В: «только заглавные» без заглавных — None",
           upper("дом кот") is None, "не выдумываем результат")
    swap = BRICKS["первые буквы местами"][0]
    expect("407-В: обмен одного слова — None",
           swap("дом") is None, "обмен требует двух сторон")


def ceiling() -> None:
    """Г: потолок перебора покрывает уровень 3, молчание мгновенно."""
    size = len(BRICKS)
    full = size + size ** 2 + size ** 3
    expect("407-Г: MAX_PROGRAMS ({}) покрывает уровень 3 ({} программ)"
           .format(synthesis.MAX_PROGRAMS, full),
           synthesis.MAX_PROGRAMS >= full,
           "словарь {} кирпичей".format(size))
    start = time.time()
    silent = synthesis.search([("молоко", "99"), ("вода", "98")])
    took = time.time() - start
    expect("407-Г: молчание полного уровня мгновенно ({:.2f} с)"
           .format(took),
           silent is None and took < 5.0, "честный отказ перебора")


def run_all() -> None:
    """Все проверки этапа одной функцией (протокол stages.py)."""
    unit()
    live()
    honesty()
    ceiling()


if __name__ == "__main__":
    os.environ.setdefault("AGI_DATA", checklib.isolated_data_dir())
    run_all()
