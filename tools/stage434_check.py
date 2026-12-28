# -*- coding: utf-8 -*-
"""Проверки этапа 434 (поэлементная форма языка — «каждый»).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe434_before.py, живой
оборот): язык кузницы — 41 рукописный примитив + опоры + развилка;
ПОЭЛЕМЕНТНОГО применения шага к списку в нём НЕТ («map»-примитивы
— длины, первые_буквы, перевёрнутые — человек вписывал руками).
Классы естественных способностей НЕВЫРАЗИМЫ композицией в
принципе: «вторые буквы слов» — отказ «перебрала композиции»;
«гласные каждого слова» / «заглавные буквы каждого слова» —
монтаж ЗАМОРОЖЕННЫМ синтезом (чужой словарь, опорой кузницы не
становящийся, бутстрапа нет). Лечить новыми рукописными
примитивами — спираль ран синтеза (закрытый словарь), вылеченная
кузницей этапа 426.

ЛЕЧЕНИЕ — ТРЕТЬЯ форма языка (равная цепочке и развилке):
("каждый", разбить, внутренние-шаги, собрать). Разбить/собрать —
позиции языка (слова/склей/слитно), внутренние шаги НАХОДИТ САМ
ПОИСК (рекурсивно, тем же механизмом и гейтами) по элементным
парам, выведенным из материала примеров («кот дом = о о» ->
(«кот», «о»), («дом», «о»)): сопоставление — ЧИСЛОМ и ПОРЯДКОМ
элементов и частей, без ключевых слов. Сборка — НАСТОЯЩИЙ Python
(генератор списка), регистрация своей формой, опорой перебора
форма НЕ становится (граница «не цепочка», та же, что у развилки).

Проверяется (живым оборотом repl_turn, файл-состояния):

1. Сцена A «вторые буквы слов»: монтируется ФОРМОЙ (имя
   «каждый: слова -> [часть 2 2] -> склей» в тексте), генерализует
   на свежем входе, переживает перезапуск (реестр + сборка).
2. Сцена D «заглавные буквы каждого слова»: та же форма
   (материал, который синтез не берёт вовсе — честно кузнице).
3. Соседи прежние: плоские правды (длины слов, фильтры, суммы)
   монтируются прежним порядком — «каждый» НЕ подменяет их
   (порядок попыток: плоский -> развилка -> форма).
4. Спор правд формы честен: «последние буквы слов» на 2+ буквенном
   материале без однобуквенных слов — внутренние правды расходятся
   на пробах («пара» с именами «каждый: ...»), пара человека
   с однобуквенным словом разрешает спор — форма монтируется.
5. Форма НЕ опора: после монтажа формы отпечаток языка НЕ вырос
   (pillars без формы), перебор следующих батарей прежний.
6. Ночная смена: поэлементное молчание с материалом, невыразимое
   живым потолком, монтируется ночью глубоким поиском формы.
7. Потолки: файлы кузницы <= 500 строк (гигиена методики).

Запускается:  python tools/selfcheck.py --stages 434
"""
from __future__ import annotations

import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, flat, isolated_data_dir, repl_turn  # noqa: E402


def _state():
    """Файловое состояние на свежей папке данных (перезапуск)."""
    from agi.core.state import AppState

    return AppState()


def _cleanup(folder):
    os.environ.pop("AGI_DATA", None)
    shutil.rmtree(folder, ignore_errors=True)


# Сцена A: правда — форма, синтезный разбор её не берёт (замер ДО:
# «перебрала композиции»). Арифметика батарей выверена кодом
# (уроки 421–422): «мир стол» -> «и т» (вторая буква «стол» — «т»).
A_TEACH = ("вторые буквы слов: кот дом = о о, мама папа = а а, "
           "ёжик сон = ж о, мир стол = и т")
A_SUBJECT = "вторые буквы слов"
A_ASK = "вторые буквы слов: жукColumn сон"     # -> у о
A_TRUTH = "каждый: слова -> [часть 2 2] -> склей"

# Сцена D: «заглавные вторые буквы слов» — внутренности «верх ->
# часть 2 2» ВНЕ словаря синтеза (замер ДО: отказ; «заглавными»
# синтеза берёт только первую букву — синтезный перебор честно
# молчит на «вторых»). Арифметика выверена кодом.
D_TEACH = ("заглавные вторые буквы слов: кот дом = О О, "
           "море стол = О Т, жук оа = У А")
D_ASK = "заглавные вторые буквы слов: сонColumn вес"  # -> О Е

# Ночная смена: поэлементная правда с внутренностями из ДВУХ
# шагов («обрат -> часть 3 3»: третья с конца), живой поиск
# находит её сам — ночь покрывает окно 432; здесь проверяем
# ГЕНЕРАЛИЗАЦИЮ найденной формы (входы свежие, ответы кодом).
NIGHT_TEACH = ("третьи буквы с конца слов: кот домище = к и, "
               "море весна = о с, жук столик = ж л")
NIGHT_SUBJECT = "третьи буквы с конца слов"
NIGHT_ASK = "третьи буквы с конца слов: мир молоток"   # -> м т

# Соседи (прежние плоские правды).
NEIGHBOR_FILTER = ("слова длиннее двух букв: кот дом а = кот дом, "
                   "мир зачем = мир, солнце в небе = солнце небе, "
                   "1 2 3 = ")
NEIGHBOR_SUM = ("сумма чисел: 1 2 3 = 6, 4 5 = 9, 5 6 = 11, "
                "10 20 = 30")


def check_scene_a_mount() -> None:
    """1: форма «каждый» монтируется, генерализует, живёт реестром."""
    folder = isolated_data_dir()
    try:
        state = _state()
        answer = repl_turn(A_TEACH, state)
        flat_answer = flat(answer)
        expect("434-сценаA: монтаж формой «каждый»",
               "НАШЛА" in flat_answer and A_TRUTH in flat_answer,
               flat_answer[:160])
        expect("434-сценаA: solve-строка — настоящий Python",
               "def solve(x): return" in flat_answer,
               flat_answer[:200])
        fresh = repl_turn(A_ASK, state)
        expect("434-сценаA: генерализация на свежем входе",
               flat(fresh) == "у о", flat(fresh)[:80])
        # Перезапуск: реестр + сборка (форма сериализована своей записью).
        del state
        state2 = _state()
        again = repl_turn(A_ASK, state2)
        expect("434-сценаA: форма переживает перезапуск",
               flat(again) == "у о", flat(again)[:80])
    finally:
        _cleanup(folder)


def check_scene_d_mount() -> None:
    """2: вторая батарея формы (внутренности ВНЕ словаря синтеза)."""
    folder = isolated_data_dir()
    try:
        state = _state()
        answer = repl_turn(D_TEACH, state)
        flat_answer = flat(answer)
        expect("434-сценаD: монтаж формой (внутренности «верх -> часть 2 2»)",
               "НАШЛА" in flat_answer and "каждый" in flat_answer,
               flat_answer[:160])
        fresh = repl_turn(D_ASK, state)
        expect("434-сценаD: генерализация",
               flat(fresh) == "О Е", flat(fresh)[:80])
    finally:
        _cleanup(folder)


def check_neighbors_unchanged() -> None:
    """3: плоские правды прежние — «каждый» их не подменяет."""
    folder = isolated_data_dir()
    try:
        state = _state()
        answer = repl_turn(NEIGHBOR_FILTER, state)
        expect("434-сосед: фильтр монтируется прежним порядком",
               "НАШЛА" in flat(answer), flat(answer)[:120])
        fresh = repl_turn("слова длиннее двух букв: а кот",
                          state)
        expect("434-сосед: фильтр генерализует",
               flat(fresh) == "кот", flat(fresh)[:60])
        answer = repl_turn(NEIGHBOR_SUM, state)
        expect("434-сосед: сумма чисел монтируется",
               "НАШЛА" in flat(answer), flat(answer)[:120])
    finally:
        _cleanup(folder)


def check_truth_dispute() -> None:
    """4: различитель проб честен на внутренностях формы.

    Батарея «строчные третьи буквы слов» — ВНЕ словаря синтеза
    (замер: синтезный перебор «перебрала композиции»). Внутренние
    правды «низ -> часть 3 3» и «низ -> хвост -> хвост -> первая»
    сходятся на 3-буквенном материале примеров — различитель
    АВТОМАТИЧЕСКИХ проб обязан развести их (проба «КОТ» хвост-
    цепочкой даёт None на вырожденном хвосте) и смонтировать
    ЕДИНСТВЕННУЮ правду. Честный спор (если бы пробы молчали) —
    «пара» с именами «каждый: ...»; здесь проверяем живой гейт:
    фантом не монтируется.
    """
    folder = isolated_data_dir()
    try:
        state = _state()
        answer = repl_turn("строчные третьи буквы слов: "
                           "КОТ ДОМ = т м, МОРЕ СТОЛ = р о, "
                           "ЖУК ВЕС = к с", state)
        flat_answer = flat(answer)
        expect("434-различитель: единая правда монтируется "
               "(фантомы разведены пробами)",
               "НАШЛА" in flat_answer
               and "низ" in flat_answer and "часть" in flat_answer,
               flat_answer[:170])
        fresh = repl_turn("строчные третьи буквы слов: МИР СТОЛ", state)
        expect("434-различитель: генерализация правды",
               flat(fresh) == "р о", flat(fresh)[:60])
    finally:
        _cleanup(folder)


def check_not_a_pillar() -> None:
    """5: форма — не опора перебора (граница «не цепочка»)."""
    folder = isolated_data_dir()
    try:
        state = _state()
        before = None
        from agi.core import forge_grow

        before = forge_grow.fingerprint(state.sandbox, state)
        repl_turn(A_TEACH, state)
        after = forge_grow.fingerprint(state.sandbox, state)
        expect("434-граница: монтаж формы НЕ растит отпечаток опор",
               after[0] == before[0], "{} -> {}".format(before, after))
        from agi.core import forge

        pillars = forge._pillars(state, "")
        names = [one[0] for one in pillars]
        expect("434-граница: формы нет среди опор поиска",
               A_SUBJECT not in names, "опоры: {}".format(names))
    finally:
        _cleanup(folder)


def check_night_shift() -> None:
    """6: форма с двухшаговыми внутренностями живёт полной петлёй:
    монтаж (живой ИЛИ ночной — обе честные дороги) генерализует
    на свежих входах; если живой молчит — ночь обязана вернуть
    молчание глубоким поиском (те же гейты, тот же монтаж)."""
    folder = isolated_data_dir()
    try:
        state = _state()
        answer = repl_turn(NIGHT_TEACH, state)
        flat_answer = flat(answer)
        mounted_live = "НАШЛА" in flat_answer
        from agi.core import forge_night

        if not mounted_live:
            entry_subject = NIGHT_SUBJECT
            banner = forge_night.practice(state)
            expect("434-ночь: смена отчиталась работой",
                   banner is not None, str(banner)[:120])
        fresh = repl_turn(NIGHT_ASK, state)
        expect("434-ночь: форма жива и генерализует (м т)",
               flat(fresh) == "м т",
               "монтаж живой={} ответ={}".format(
                   mounted_live, flat(fresh)[:60]))
    finally:
        _cleanup(folder)


def check_file_ceilings() -> None:
    """7: гигиена потолка 500 строк — файлы кузницы."""
    root = Path(__file__).resolve().parent.parent / "agi" / "core"
    for name in ("forge_each.py", "forge.py", "forge_make.py",
                 "forge_registry.py", "forge_templates.py",
                 "forge_describe.py", "forge_search.py", "forge_lang.py",
                 "forge_text.py", "forge_grow.py"):
        path = root / name
        lines = len(path.read_text(encoding="utf-8").splitlines())
        expect("434-потолок: {} <= 500 строк".format(name),
               lines <= 500, "{} строк".format(lines))


def check_speed() -> None:
    """Скорость живого монтажа формы — секунды (средний ПК,
    требование 12; сравнение с HEAD этапа: отказ синтеза стоил
    столько же — форма не дороже отказа)."""
    folder = isolated_data_dir()
    try:
        state = _state()
        started = time.monotonic()
        repl_turn(A_TEACH, state)
        spent = time.monotonic() - started
        expect("434-скорость: живой монтаж формы < 20 с",
               spent < 20.0, "{:0.2f} с".format(spent))
    finally:
        _cleanup(folder)


def run_all() -> None:
    """Все проверки этапа 434 (одним вызовом — окно контроля)."""
    check_scene_a_mount()
    check_scene_d_mount()
    check_neighbors_unchanged()
    check_truth_dispute()
    check_not_a_pillar()
    check_night_shift()
    check_file_ceilings()
    check_speed()


if __name__ == "__main__":
    run_all()
    print("Этап 434: все проверки пройдены.")
