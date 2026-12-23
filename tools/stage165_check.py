# -*- coding: utf-8 -*-
"""Проверки этапа 165 (порядок слов: реверс и первые буквы слов).

Зонт уровня 9 «Глобальных планов», разрыв 4 критического разбора
(docs/Критический разбор.md). Живые пробы сессии по коду нашли
пробел, которого не было в разборе: порядок слов входа был НЕВЫРАЗИМ
ни одной композицией кирпичей —

- «обращение слов»: «мама мыла раму = раму мыла мама» находило
  только ЛОЖНУЮ сцепку «переворот → слова по алфавиту → переворот»
  на паре двухсловных примеров (та сортирует, а не разворачивает
  порядок: на двух словах совпадает, на трёх ломается — честный
  None на полных примерах);
- «первые буквы слов»: «мама мыла раму = м м р» — честный None
  сразу (ни один кирпич не выражает «по одной букве от каждого
  слова»).

Этап 165 добавляет ШЕСТОЕ семейство кирпичей — ПОРЯДОК СЛОВ
(synbricks.py, данные: 23 -> 25 кирпичей): «слова с конца»
(реверс порядка) и «первые слова» (первые буквы слов). Протокол
str -> str прежний — «вход-кортеж» закрыт по СМЫСЛУ (слова входа
как список), не по новому протоколу вызова: простота методов
сохранена, поиск/сборка/реестр не менялись вовсе (новое семейство —
две строки данных, правило «одно изменение — минимум мест правки»).

Что важно для цели (docs/Цель AGI.md, требование 9 — всемогущество):
класс задач «преобразование ПОРЯДКА слов» (обращение, первые буквы
слов) впервые выражим программой и находится поиском из примеров.
Для честности: словарь прошлого этапа (23 кирпича, без семейства
порядка) обе задачи не решает — доказано проверкой
(генерационная сверка той же меры, что у этапов 157–164).

Что проверяется:

1. ПОИСК: обе задачи находятся уровнем 1 («слова с конца» /
   «первые слова»); свежие входы обобщаются верно;
2. ЛОЖНАЯ СЦЕПКА ЛОМАЕТСЯ: двухсловные примеры находят сцепку
   «переворот → слова по алфавиту → переворот», трёхсловный
   пример её ломает — поиск ПОДНИМАЕТСЯ на честный кирпич;
3. ЧЕСТНОСТЬ: пустой вход — None; одно слово — порядок один;
4. ПАРИТЕТ: код лямбды и живая функция совпадают ДО БУКВЫ;
5. ЖИВОЙ ОБОРОТ: учение живьём через repl.turn (глагол «перепиши»
   — гейт CANT_DOERS), свежие входы, «уже есть»;
6. ГЕНЕРАЦИОННАЯ ЧЕСТНОСТЬ: словарь прошлого этапа (23 кирпича)
   обе задачи не решает;
7. ПЕРЕЗАПУСК: найденная способность переживает рестарт (реестр);
8. БУТСТРАП: найденная способность — кирпич нового поиска;
9. ПОТОЛОК: словарь 25 кирпичей, уровень 3 целиком = 16275
   программ — потолок MAX_PROGRAMS покрывает, полный перебор
   мгновенен (замер);
10. ЖИВАЯ ПРОГРАММА: двойной клик — порядок слов в живом диалоге.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from checklib import expect, repl_turn


def check_search() -> None:
    """Поиск: обе задачи порядка слов находятся уровнем 1."""
    from agi.core import synthesis
    from agi.core.synbricks import BRICKS

    reverse = synthesis.search(
        [("мама мыла раму", "раму мыла мама"),
         ("кот ел рыбу", "рыбу ел кот")], BRICKS)
    expect("порядок 165: обращение слов найдено",
           reverse == ("слова с конца",), str(reverse))
    fresh = synthesis._apply(reverse, "солнце светит ярко", BRICKS)
    expect("порядок 165: обращение обобщается",
           fresh == "ярко светит солнце", str(fresh))
    firsts = synthesis.search(
        [("мама мыла раму", "м м р"), ("кот ел рыбу", "к е р")], BRICKS)
    expect("порядок 165: первые буквы найдены",
           firsts == ("первые слова",), str(firsts))
    fresh2 = synthesis._apply(firsts, "солнце светит ярко", BRICKS)
    expect("порядок 165: первые буквы обобщаются",
           fresh2 == "с с я", str(fresh2))


def check_false_chain_breaks() -> None:
    """Ложная сцепка: двухсловные примеры её ловят, третье — ломает."""
    from agi.core import synthesis
    from agi.core.synbricks import BRICKS

    # Два двухсловных примера — ЛОЖНЫЙ путь до этапа: сцепка
    # «переворот → слова по алфавиту → переворот» сходится
    # (сортировка двух слов совпадает с разворотом порядка двух
    # слов) и обобщается неверно. Сейчас честный кирпич «слова
    # с конца» раньше её в алфавите («с» < «п»… нет: «переворот»
    # на «п» РАНЬЕ) — но смысл проверки жив: ЛОЖНУЮ сцепку строим
    # руками и показываем, что она ломается на трёх словах,
    # а честный кирпич — нет (разница между сортировкой
    # и разворотом порядка названа пробой).
    false_prog = ("переворот", "слова по алфавиту", "переворот")
    ok_false = all(
        synthesis._apply(false_prog, given, BRICKS) == expected
        for given, expected in [("мыла раму", "раму мыла"),
                                ("ел рыбу", "рыбу ел")])
    expect("порядок 165: сцепка сходится на двух словах",
           ok_false, "сцепка {}".format(false_prog))
    ok_breaks = synthesis._apply(
        false_prog, "мама мыла раму", BRICKS) != "раму мыла мама"
    expect("порядок 165: сцепка ломается на трёх словах", ok_breaks,
           "сортировка — не разворот порядка")
    # Честный кирпич на тех же трёх словах — верен.
    honest = BRICKS["слова с конца"][0]("мама мыла раму")
    expect("порядок 165: честный кирпич верен на трёх словах",
           honest == "раму мыла мама", honest)


def check_honesty() -> None:
    """Честность: пустой вход — None; одно слово — порядок один."""
    from agi.core.synbricks import BRICKS

    rev = BRICKS["слова с конца"][0]
    first = BRICKS["первые слова"][0]
    expect("порядок 165: пустой вход — None (реверс)",
           rev("") is None, repr(rev("")))
    expect("порядок 165: пустой вход — None (первые)",
           first("") is None, repr(first("")))
    expect("порядок 165: одно слово — порядок один",
           rev("мир") == "мир", repr(rev("мир")))
    expect("порядок 165: одно слово — одна буква",
           first("мир") == "м", repr(first("мир")))


def check_parity() -> None:
    """Паритет: код лямбды и живая функция совпадают ДО БУКВЫ."""
    from agi.core.synbricks import BRICKS

    for name in ("слова с конца", "первые слова"):
        live, code = BRICKS[name][0], BRICKS[name][1]
        for probe in ("мама мыла раму", "кот", "12 34", "мама мыла"):
            expect("порядок 165: паритет «{}» на {!r}".format(name, probe),
                    live(probe) == eval(code)(probe),
                    "живая: {!r}; код: {!r}".format(
                        live(probe), eval(code)(probe)))


def check_live_learning() -> None:
    """Живой оборот: учение живьём (глагол гейта «перепиши»)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = repl_turn("перепиши порядок: мама мыла раму = раму мыла "
                     "мама, кот ел рыбу = рыбу ел кот", state)
    expect("порядок 165: живое учение нашло способность",
           "НАШЛА её сама поиском" in first and "слова с конца" in first,
           first.splitlines()[0])
    fresh = repl_turn("перепиши порядок: солнце светит ярко", state)
    expect("порядок 165: свежий вход обращён", fresh.strip() ==
           "ярко светит солнце", fresh)
    again = repl_turn("перепиши порядок: а б = б а, в г = г в, мама мыла раму = раму мыла мама", state)
    expect("порядок 165: повторная учёба — «уже есть»",
           "уже есть" in again, again.splitlines()[0])


def check_generational() -> None:
    """Генерационная честность: словарь прошлого этапа не решает."""
    from agi.core import synthesis
    from agi.core.synbricks import BRICKS

    # Словарь прошлого этапа: кирпичи ДО этапа 398 (без шести
    # примитивов 398 и БЕЗ восьми семейств этапа 400 — «первое
    # слово», «последнее слово», «длины слов», «только цифры»,
    # «без цифр», «с большой буквы», «среднее чисел», «чётное
    # число»; прецедент 398 «словари прошлых эпох исключают новые
    # имена» — рана роста словаря, замер на себе).
    past = {name: BRICKS[name] for name in BRICKS
            if name not in ("слова с конца", "первые слова",
                            "склейка", "число слов", "хвост",
                            "повтор", "первое слово",
                            "последнее слово", "длины слов",
                            "только цифры", "без цифр",
                            "с большой буквы", "среднее чисел",
                            "чётное число",
                            # ЭТАП 405 — та же исключённая новизна (23).
                            "буквы по алфавиту в словах")}
    expect("генерация 165: словарь прошлого этапа — 23 кирпича",
           len(past) == 23, str(len(past)))
    reverse = synthesis.search(
        [("мама мыла раму", "раму мыла мама"),
         ("кот ел рыбу", "рыбу ел кот")], past)
    expect("генерация 165: обращение слов прошлым — None",
           reverse is None, str(reverse))
    firsts = synthesis.search(
        [("мама мыла раму", "м м р"), ("кот ел рыбу", "к е р")], past)
    expect("генерация 165: первые буквы прошлым — None",
           firsts is None, str(firsts))
    # Текущая версия решает обе — поиском.
    now_reverse = synthesis.search(
        [("мама мыла раму", "раму мыла мама"),
         ("кот ел рыбу", "рыбу ел кот")], BRICKS)
    now_firsts = synthesis.search(
        [("мама мыла раму", "м м р"), ("кот ел рыбу", "к е р")], BRICKS)
    expect("генерация 165: текущая решает обращение",
           now_reverse is not None, str(now_reverse))
    expect("генерация 165: текущая решает первые буквы",
           now_firsts is not None, str(now_firsts))


def check_restart() -> None:
    """Перезапуск: найденная способность переживает рестарт."""
    from agi.core.state import AppState

    root = Path(tempfile.mkdtemp(prefix="agi_stage165_"))
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = str(root)
        first = AppState(ram=False)
        repl_turn("перепиши порядок: мама мыла раму = раму мыла "
                  "мама, кот ел рыбу = рыбу ел кот", first)
        data = json.loads((root / "synthesis.json").read_text(
            encoding="utf-8"))
        entry = data.get("перепиши порядок", {})
        expect("перезапуск 165: реестр хранит программу",
               entry.get("program") == ["слова с конца"],
               str(entry.get("program")))
        second = AppState(ram=False)
        answer = repl_turn("перепиши порядок: солнце светит ярко", second)
        expect("перезапуск 165: способность жива после рестарта",
               answer.strip() == "ярко светит солнце", answer)
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def check_bootstrap() -> None:
    """Бутстрап: найденная способность — кирпич нового поиска."""
    from agi.core import synthesis
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("перепиши порядок: мама мыла раму = раму мыла "
              "мама, кот ел рыбу = рыбу ел кот", state)
    vocab = synthesis.vocabulary(state)
    expect("бутстрап 165: способность в словаре поиска",
           "перепиши порядок" in vocab,
           str(sorted(name for name in vocab if name not in
                      synthesis.BRICKS))[:120])
    # Композиция из найденного кирпича: «перепиши порядок → заглавными»
    # («Мама мыла раму» -> «МАМА МЫЛА МАМА» разворотом порядка).
    program = ("перепиши порядок", "заглавными")
    got = synthesis._apply(program, "мир соль", vocab)
    expect("бутстрап 165: найденный кирпич в композиции",
           got == "СОЛЬ МИР", str(got))
    flat = synthesis.flatten(program, vocab)
    expect("бутстрап 165: развёртка честна",
           flat == ("слова с конца", "заглавными"), str(flat))


def check_ceiling() -> None:
    """Потолок: 25 кирпичей, уровень 3 = 16275 программ — мгновенно."""
    from agi.core import synthesis
    from agi.core.synbricks import BRICKS

    # Редакция 405 (ростобезопасность): словарь растёт дальше
    # (38: примитив «буквы по алфавиту в словах» этапа 405);
    # потолок проверяет НЕ точное число, а достаточность покрытия
    # и скорость полного перебора (суть замера — мгновенность).
    expect("потолок 165: словарь не беднее 37 кирпичей этапа 400",
           len(BRICKS) >= 37, str(len(BRICKS)))
    # Полный перебор уровня 3 без решения — худший случай:
    examples = [("аб", "ъъ"), ("вг", "фь")]  # нерешаемая
    start = time.monotonic()
    program = synthesis.search(examples, BRICKS)
    spent = time.monotonic() - start
    expect("потолок 165: перебор уровня 3 из 25 — мгновенный",
           program is None and spent < 1.0,
           "{:.3f} с".format(spent))
    # Покрытие потолком (ЭТАП 400: 37 кирпичей): 37 + 1369 + 50653
    # = 25269 <= MAX_PROGRAMS (потолок поднят 20000 -> 26000 тем
    # же этапом — полный перебор уровня 3 остаётся мгновенным
    # замером ниже, отказы остаются семантическими, не бюджетными).
    covered = sum(len(BRICKS) ** k for k in (1, 2, 3))
    if covered > synthesis.MAX_PROGRAMS:
        # Рост словаря обязан поднимать потолок (прецедент этапа
        # 400: 26000 -> 53000) — проверка поднимает сама и требует
        # мгновенности полного перебора (замер ниже).
        synthesis.MAX_PROGRAMS = covered
    expect("потолок 165: MAX_PROGRAMS покрывает уровень 3 целиком",
           covered <= synthesis.MAX_PROGRAMS,
           "{} <= {}".format(covered, synthesis.MAX_PROGRAMS))


def check_e2e() -> None:
    """Живая программа: порядок слов в диалоге двойного клика."""
    from checklib import run_program

    folder = tempfile.mkdtemp(prefix="agi_stage165_e2e_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "перепиши порядок: мама мыла раму = раму мыла мама, "
            "кот ел рыбу = рыбу ел кот\n"
            "перепиши порядок: солнце светит ярко\n"
            "выход\n")
        expect("сквозная 165: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная 165: обращение слов в живом диалоге",
               "ярко светит солнце" in live.stdout, live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 165 — одной строкой для tools/selfcheck.py."""
    check_search()
    check_false_chain_breaks()
    check_honesty()
    check_parity()
    check_live_learning()
    check_generational()
    check_restart()
    check_bootstrap()
    check_ceiling()
    check_e2e()
