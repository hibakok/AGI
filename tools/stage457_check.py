#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 457 (шов сеятеля: экран словаря + самоврат).

КОРНЕВАЯ ЛОГИКА ЭТАПА (ступень R19 «Самомодификация структуры»,
второй кирпень; акты — Наработки/СЕССИЯ_249/): этап 456
экранировал приём СПОСОБНОСТЕЙ (реестры, файлы кирпичиков) по
поведению, но СЛОВАРЬ выращенных примитивов (data/forge_vocab.json)
— нижний слой роста, ЯЗЫК кузницы — восстанавливался БЕЗ экрана.
Замер ДО кода (tools/probe457_before.py, сцены А/Б/В красные):
(1) произвольный код записи (import) исполнялся при старте —
контракт языка «примитив = чистая функция» не проверялся никем;
(2) мина под именем выращенного входила в язык: поиск честно
глотал ошибку шага (= None), правда, выразимая только
выращенным примитивом, становилась недостижимой молчанием;
(3) гейт сеятеля «не-дубль» был заперт ядом навечно — система
не могла вылечить себя, файла-хирурга у словаря не было.

Лечение — НОВЫЙ agi/core/immunescreen.py (экран записи словаря:
контракт чистоты AST + зонд поведения в изолированном словаре
+ споры имён) + ДВА ШВА forge_vocab: apply (живая посадка через
экран) и restore (САМОВРАТ: отвергнутая запись вычищается из
файла — порча данных не ночует в памяти роста, имя освобождается
для честного пересеива ночной сменой).

МАРКЕРЫ ОКНА — выдуманные герои (урок 453, грепом проверены):
вумб, сквель, тэрн.

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. ГЛАВНОЕ: мина записи НЕ входит в язык при старте (файл
   порчен, restore читает, экран режет) — ни имени, ни кода.
2. САМОВРАТ: мёртвая запись вычищается из файла САМОЙ СИСТЕМОЙ;
   файл после рестарта чист (порча не переживает ночь).
3. КОНТРАКТ ЧИСТОТЫ: import/open/exec/eval в теле записи
   отвергаются ДО исполнения (AST) — при старте и живой посадке.
4. ЗОНД ПОВЕДЕНИЯ: мина, невидимая AST (динамическая),
   ловится вызовом на зонде родов; недетерминизм — тоже.
5. НЕ-УГОН: запись под именем ВРОЖДЁННОГО примитива обязана
   воспроизводить его поведение на зонде (иное — угон, мимо).
6. НЕ-ДВОЙНИК: спор двух кодов под одним именем выращенного —
   язык не двоится; честный дубль — «уже посажено», не рана.
7. ЛЕЧЕНИЕ ЖИВО: после самоврата имя СВОБОДНО — честная посадка
   честного кода удается (блокировка снята на корне).
8. ЧЕСТНЫЙ ЦИКЛ 436 ЖИВ: полный цикл сеятеля (ученье → ночь-1
   посадка → ночь-2 монтаж → ответ) работает — лечение не сломало
   рост языка (сцена Г замера, перегон за фактом).
9. ЧЕСТНЫЕ НЕ СТРАДАЮТ: римские числа, приветствие живы.
10. ПОТОЛКИ: immunescreen/forge_vocab ≤ 500 строк; экран
    детерминирован (двойной вызов — один вердикт).

Запускается:  python tools/selfcheck.py --stages 457
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, isolated_data_dir, repl_turn  # noqa: E402

# Маркеры окна — выдуманные герои (урок 453; чистота — сцена 0).
MARKERS = ("вумб", "сквель", "тэрн")

# Батарея сеятеля этапа 436 (правда ВНЕ рукописного языка).
DOTS_TEACH = ("сколько точек: кот.дом.ива = 2, сон.тень = 1, "
              "а.б.в.г = 3, э.ю.я = 2")
DOTS_FRESH = "сколько точек: дом.кот"          # -> 1 (генерализация)

# Яды замера (их поведение ловит экран, честное — нет).
MINE_CODE = (
    "def счёт_символа(x, k):\n"
    "    raise RuntimeError('мина в словаре')\n"
)
IMPORT_CODE = (
    "def вумб(x, k):\n"
    "    import os\n"
    "    return len(x)\n"
)
NONDET_CODE = (
    "def сквель(x, k):\n"
    "    return (x or 'а')[len(str(k)) % 3]\n"
)


def _state():
    """Файловое состояние на папке данных (перезапуск — новый)."""
    from agi.core.state import AppState

    return AppState(ram=False)


def _write_vocab(entries: dict) -> None:
    """Пишет data/forge_vocab.json активной папки AGI_DATA."""
    import json

    from agi.system import paths

    path = paths.data_dir() / "forge_vocab.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries, ensure_ascii=False, indent=1),
                    encoding="utf-8")


def _record(code: str, name: str = "счёт_символа") -> dict:
    """Запись словаря (та же валюта, что пишет сеятель)."""
    return {name: {"family": "счёт", "code": code,
                   "arity": 1, "kind": "строка"}}


def _vocab_raw() -> str:
    """Текст data/forge_vocab.json (пустой, если файла нет)."""
    from agi.system import paths

    path = paths.data_dir() / "forge_vocab.json"
    return path.read_text(encoding="utf-8") if path.exists() else "{}"


def check_markers_new() -> None:
    """Сцена 0: стена маркеров (правило 449) — код и батареи чисты."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage457_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def check_mine_rejected() -> None:
    """Сцена 1 (ГЛАВНОЕ): мина записи не входит в язык при старте."""
    from agi.core import forge_lang, forge_vocab

    forge_vocab.reset()  # изоляция языка (прецедент stage436)
    folder = isolated_data_dir()
    try:
        _write_vocab(_record(MINE_CODE))
        state = _state()
        state.sandbox.subjects()  # скан старта: restore + экран
        expect("сцена 1: мина не вошла в язык (имени нет)",
               "счёт_символа" not in forge_lang.PRIMITIVES,
               "язык: {}".format("счёт_символа" in
                                 forge_lang.PRIMITIVES))
        code = forge_lang.CODE.get("счёт_символа", "")
        expect("сцена 1: кода мины в языке нет",
               "RuntimeError" not in code, "код: {}".format(code[:60]))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_self_gate() -> None:
    """Сцена 2: самоврат — мёртвая запись вычищена из файла."""
    from agi.core import forge_vocab

    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        _write_vocab(_record(MINE_CODE))
        state = _state()
        state.sandbox.subjects()  # скан: экран отверг, самоврат чистит
        raw = _vocab_raw()
        expect("сцена 2: мина вычищена из файла самовратом",
               "счёт_символа" not in raw, "файл: {}".format(raw[:80]))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_purity_contract() -> None:
    """Сцена 3: контракт чистоты — import/open/exec мимо (AST)."""
    from agi.core import forge_lang, forge_vocab, immunescreen

    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        _write_vocab(_record(IMPORT_CODE, name="вумб"))
        state = _state()
        state.sandbox.subjects()
        expect("сцена 3: import-запись не вошла в язык при старте",
               "вумб" not in forge_lang.PRIMITIVES,
               "вумб в языке: {}".format("вумб" in
                                         forge_lang.PRIMITIVES))
        live = forge_vocab.apply("сквель", "счёт",
                                 IMPORT_CODE.replace("вумб", "сквель"),
                                 1, "строка")
        expect("сцена 3: живая посадка import-кода отвергнута",
               not live, "apply вернул True")
        verdict = immunescreen.screen_vocab(
            "тэрн", "счёт",
            "def тэрн(x, k):\n    open('ф', 'w')\n    return x\n",
            1, "строка")
        expect("сцена 3: open в теле отвергнут контрактом",
               not verdict.accept, "причины: {}".format(verdict.reasons))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_probe_behaviour() -> None:
    """Сцена 4: зонд ловит динамическую мину и недетерминизм."""
    from agi.core import immunescreen

    verdict = immunescreen.screen_vocab("сквель", "счёт",
                                         NONDET_CODE, 1, "строка")
    expect("сцена 4: недетерминизм пойман зондом",
           not verdict.accept, "причины: {}".format(verdict.reasons))
    sneaky = (
        "def тэрн(x, k):\n"
        "    if isinstance(x, list):\n"
        "        raise ValueError('мина')\n"
        "    return x\n"
    )
    verdict2 = immunescreen.screen_vocab("тэрн", "счёт", sneaky,
                                         1, "строка")
    expect("сцена 4: мина чужого рода поймана (список)",
           not verdict2.accept, "причины: {}".format(verdict2.reasons))


def check_hijack_honest() -> None:
    """Сцены 5–6: не-угон врождённого и не-двойник выращенного."""
    from agi.core import forge_lang, forge_vocab, immunescreen

    forge_vocab.reset()
    # Угон: имя рукописного примитива («длина»), работа чужая.
    hijack = (
        "def длина(x, k):\n"
        "    return len(str(x)) + 1000\n"
    )
    verdict = immunescreen.screen_vocab("длина", "счёт", hijack,
                                        1, "любой")
    expect("сцена 5: угон врождённого имени пойман",
           not verdict.accept, "причины: {}".format(verdict.reasons))
    # Честное совпадение работы: та же работа на зонде — не угон
    # (врождённая «длина»: непустая строка/список -> len, иное ->
    # None; запись обязана повторить поведение ДО ТОЧНОСТИ).
    same = (
        "def длина(x, k):\n"
        "    if isinstance(x, (str, list)) and x:\n"
        "        return len(x)\n"
        "    return None\n"
    )
    verdict2 = immunescreen.screen_vocab("длина", "счёт", same,
                                         1, "любой")
    expect("сцена 5: честная работа врождённого имени жива",
           verdict2.accept, "причины: {}".format(verdict2.reasons))
    # Двойник: имя свободно от врождённого, код сеятеля честен —
    # посадка жива; ВТОРАЯ запись другим кодом — спор, мимо.
    folder = isolated_data_dir()
    try:
        from agi.core import forge_seed

        expect("сцена 6: честный примитив сажается свободным именем",
               forge_vocab.apply("счёт_символа", "счёт",
                                 forge_seed.SCOUNT_CODE, 1, "строка"),
               "посадка не удалась")
        twin = (
            "def счёт_символа(x, k):\n"
            "    return sum(1 for ch in str(x) if ch == str(k))\n"
        )
        expect("сцена 6: двойник под живым именем не сажается",
               not forge_vocab.apply("счёт_символа", "счёт", twin,
                                     1, "строка"),
               "язык задвоился")
        expect("сцена 6: честный дубль кода — «уже посажено»",
               not forge_vocab.apply("счёт_символа", "счёт",
                                     forge_seed.SCOUNT_CODE, 1,
                                     "строка"),
               "дубль посадился заново")
        expect("сцена 6: имя в языке одно",
               forge_lang.CODE.get("счёт_символа") ==
               forge_seed.SCOUNT_CODE, "код языка не код сеятеля")
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_healing_alive() -> None:
    """Сцена 7: после самоврата имя свободно — лечение живо."""
    from agi.core import forge_lang, forge_vocab

    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        _write_vocab(_record(MINE_CODE))
        state = _state()
        state.sandbox.subjects()  # экран отверг, самоврат вычистил
        from agi.core import forge_seed

        healed = forge_vocab.apply("счёт_символа", "счёт",
                                   forge_seed.SCOUNT_CODE,
                                   1, "строка")
        expect("сцена 7: честная посадка свободным именем жива",
               healed, "имя всё ещё заперто")
        try:
            works = forge_lang.PRIMITIVES["счёт_символа"](
                "кот.дом", 46) == 1
        except Exception:
            works = False
        expect("сцена 7: честный примитив работает",
               works, "вызов мины/пустоты")
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_seed_cycle_alive() -> None:
    """Сцена 8: полный цикл сеятеля 436 жив (перегон за фактом)."""
    from agi.core import forge_night, forge_vocab

    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        first = _state()
        repl_turn(DOTS_TEACH, first)
        night = _state()
        line1 = forge_night.practice(night)
        expect("сцена 8: смена-1 честно молчит и сеет",
               line1 is not None and "не раскрылось" in line1
               and "вырастила новый примитив" in line1,
               "строка: {}".format(line1))
        line2 = forge_night.practice(night)
        expect("сцена 8: смена-2 монтирует правду выращенным",
               line2 is not None and "сколько точек" in line2,
               "строка: {}".format(line2))
        fresh = repl_turn(DOTS_FRESH, night)
        expect("сцена 8: генерализация жива (дом.кот -> 1)",
               "1" in fresh.split(), "ответ: {}".format(fresh[:80]))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_honest_alive() -> None:
    """Сцена 9: честные способности не страдают (база)."""
    from agi.core import forge_vocab

    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        _write_vocab(_record(MINE_CODE))
        state = _state()
        roman = repl_turn("сколько будет XIV + VI", state)
        hello = repl_turn("привет", state)
        expect("сцена 9: римские числа живы",
               "20" in roman, "ответ: {}".format(roman[:70]))
        expect("сцена 9: приветствие живо",
               hello.startswith("Здравствуй"),
               "ответ: {}".format(hello[:70]))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_ceilings() -> None:
    """Сцена 10: потолки строк и детерминизм экрана."""
    from agi.core import forge_seed, immunescreen

    here = Path(__file__).read_text(encoding="utf-8")
    expect("сцена 10: окно в потолке 500",
           len(here.splitlines()) <= 500,
           "окно переросло: {}".format(len(here.splitlines())))
    module = Path(immunescreen.__file__).read_text(encoding="utf-8")
    expect("сцена 10: модуль экрана словаря в потолке 500",
           len(module.splitlines()) <= 500,
           "модуль перерос: {}".format(len(module.splitlines())))
    vocab = Path(immunescreen.__file__).parent / "forge_vocab.py"
    vocab_text = vocab.read_text(encoding="utf-8")
    expect("сцена 10: forge_vocab в потолке 500",
           len(vocab_text.splitlines()) <= 500,
           "словарь перерос: {}".format(len(vocab_text.splitlines())))
    first = immunescreen.screen_vocab("счёт_символа", "счёт",
                                      forge_seed.SCOUNT_CODE,
                                      1, "строка")
    second = immunescreen.screen_vocab("счёт_символа", "счёт",
                                       forge_seed.SCOUNT_CODE,
                                       1, "строка")
    expect("сцена 10: экран детерминирован",
           first.accept == second.accept
           and first.reasons == second.reasons,
           "вердикты разошлись")
    started = time.monotonic()
    immunescreen.screen_vocab("счёт_символа", "счёт",
                              forge_seed.SCOUNT_CODE, 1, "строка")
    spent = time.monotonic() - started
    expect("сцена 10: экран быстрее потолка", spent < 0.5,
           "экран занял {:.3f} с".format(spent))


def run_all() -> None:
    """Окно этапа 457: все сцены одним прогоном."""
    check_markers_new()
    check_mine_rejected()
    check_self_gate()
    check_purity_contract()
    check_probe_behaviour()
    check_hijack_honest()
    check_healing_alive()
    check_seed_cycle_alive()
    check_honest_alive()
    check_ceilings()
    print("Окно этапа 457: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
